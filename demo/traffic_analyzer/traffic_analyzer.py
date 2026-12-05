"""
traffic_analyzer.py — 通用 HTTP 流量自动分析工具
==============================================
用法:
  1. 分析单个 HAR:    python traffic_analyzer.py capture.har
  2. 对比两次 HAR:    python traffic_analyzer.py round1.har round2.har
  3. 录制+分析:       python traffic_analyzer.py record https://example.com
  4. 录制多轮对比:    python traffic_analyzer.py record https://example.com --rounds 2
  5. 实时 mitmproxy:  mitmdump -s traffic_analyzer.py

功能:
  - 启动无痕浏览器自动录制 HAR 流量
  - 自动过滤静态资源，提取 API 请求
  - 多次 HAR 对比找出动态参数
  - Cookie 链追踪 (Set-Cookie → 使用)
  - 请求间数据依赖分析 (响应值 → 后续请求)
  - 签名/加密参数检测 (MD5/SHA/Base64/JWT/时间戳)
  - 生成 Python 骨架代码

依赖:
  pip install playwright && playwright install chromium
"""

import json
import os
import re
import sys
import time
from collections import defaultdict
from urllib.parse import urlparse, parse_qs


# =================== HAR 解析 ===================


STATIC_EXT = {
    ".js", ".css", ".png", ".jpg", ".jpeg", ".gif", ".svg",
    ".ico", ".woff", ".woff2", ".ttf", ".eot", ".map", ".webp",
}

NOISE_DOMAINS = {
    "google-analytics.com", "googletagmanager.com", "doubleclick.net",
    "facebook.com", "facebook.net", "hotjar.com", "sentry.io",
    "newrelic.com", "segment.io", "mixpanel.com", "amplitude.com",
    "browser-intake-datadoghq.com", "datadoghq.com",
    "accounts.google.com",
}

# 噪音路径前缀 (埋点/遥测/监控)
NOISE_PATHS = {
    "/v1/rgstr",
    "/ces/v1/t",
    "/ces/v1/p",
    "/ces/v1/m",
    "/ces/statsc/",
}


def parse_har(path, exclude_domains=None):
    """解析 HAR 文件，返回结构化 API 请求列表"""
    exclude = (exclude_domains or set()) | NOISE_DOMAINS

    with open(path, "r", encoding="utf-8") as f:
        har = json.load(f)

    results = []
    for entry in har["log"]["entries"]:
        req = entry["request"]
        resp = entry["response"]
        url = req["url"]
        parsed = urlparse(url)

        # 过滤静态资源
        if any(parsed.path.endswith(ext) for ext in STATIC_EXT):
            continue
        # 过滤噪音域名
        if any(d in parsed.netloc for d in exclude):
            continue
        # 过滤噪音路径 (埋点/遥测)
        if any(parsed.path.startswith(np) or parsed.path.endswith(np) for np in NOISE_PATHS):
            continue

        headers = {h["name"].lower(): h["value"] for h in req["headers"]}

        # 请求体
        body = None
        body_raw = None
        if req.get("postData"):
            body_raw = req["postData"].get("text", "")
            try:
                body = json.loads(body_raw)
            except (json.JSONDecodeError, TypeError):
                # form-urlencoded 或其他格式
                if body_raw and "=" in body_raw:
                    body = dict(
                        pair.split("=", 1)
                        for pair in body_raw.split("&")
                        if "=" in pair
                    )
                else:
                    body = body_raw

        # 响应体
        resp_body = None
        resp_text = resp.get("content", {}).get("text", "")
        if resp_text:
            try:
                resp_body = json.loads(resp_text)
            except (json.JSONDecodeError, TypeError):
                resp_body = resp_text[:500] if len(resp_text) > 500 else resp_text

        # Cookie
        req_cookies = {c["name"]: c["value"] for c in req.get("cookies", [])}
        resp_cookies = {}
        for h in resp.get("headers", []):
            if h["name"].lower() == "set-cookie":
                parts = h["value"].split(";")[0]
                if "=" in parts:
                    name, value = parts.split("=", 1)
                    resp_cookies[name.strip()] = value.strip()

        results.append({
            "method": req["method"],
            "url": url,
            "path": parsed.path,
            "host": parsed.netloc,
            "status": resp["status"],
            "headers": headers,
            "body": body,
            "body_raw": body_raw,
            "query": parse_qs(parsed.query),
            "cookies_sent": req_cookies,
            "cookies_set": resp_cookies,
            "response": resp_body,
            "time_ms": entry.get("time", 0),
        })

    return results


# =================== 动态参数识别 ===================


def find_dynamic_params(sessions):
    """对比多次录制，找出每次值都不同的参数"""
    if len(sessions) < 2:
        return []

    s1, s2 = sessions[0], sessions[1]
    dynamics = []

    for r1, r2 in zip(s1, s2):
        if r1["path"] != r2["path"] or r1["method"] != r2["method"]:
            continue

        entry = {
            "method": r1["method"],
            "path": r1["path"],
            "dynamic_headers": {},
            "dynamic_body": {},
            "dynamic_query": {},
            "dynamic_cookies": {},
        }

        # 忽略的 header (每次必然不同但无意义)
        skip_headers = {"date", "age", "x-request-id", "x-amz-request-id",
                        "cf-ray", "x-trace-id", "etag", "content-length"}

        # 对比 Header
        all_keys = set(r1["headers"]) | set(r2["headers"])
        for key in all_keys:
            if key in skip_headers:
                continue
            v1 = r1["headers"].get(key, "")
            v2 = r2["headers"].get(key, "")
            if v1 and v2 and v1 != v2:
                entry["dynamic_headers"][key] = {"round1": v1[:80], "round2": v2[:80]}

        # 对比请求体
        if isinstance(r1["body"], dict) and isinstance(r2["body"], dict):
            all_keys = set(r1["body"]) | set(r2["body"])
            for key in all_keys:
                v1 = str(r1["body"].get(key, ""))
                v2 = str(r2["body"].get(key, ""))
                if v1 and v2 and v1 != v2:
                    entry["dynamic_body"][key] = {"round1": v1[:80], "round2": v2[:80]}

        # 对比 Query
        all_keys = set(r1["query"]) | set(r2["query"])
        for key in all_keys:
            v1 = str(r1["query"].get(key, ""))
            v2 = str(r2["query"].get(key, ""))
            if v1 != v2:
                entry["dynamic_query"][key] = {"round1": v1[:80], "round2": v2[:80]}

        # 对比 Cookie
        all_keys = set(r1["cookies_sent"]) | set(r2["cookies_sent"])
        for key in all_keys:
            v1 = r1["cookies_sent"].get(key, "")
            v2 = r2["cookies_sent"].get(key, "")
            if v1 and v2 and v1 != v2:
                entry["dynamic_cookies"][key] = True

        has_dynamic = any([
            entry["dynamic_headers"], entry["dynamic_body"],
            entry["dynamic_query"], entry["dynamic_cookies"],
        ])
        if has_dynamic:
            dynamics.append(entry)

    return dynamics


# =================== Cookie 链追踪 ===================


def trace_cookie_chain(requests):
    """追踪每个 Cookie 从哪个请求 Set，被哪些请求使用"""
    chain = {}

    for i, req in enumerate(requests):
        step = f"[{i}] {req['method']} {req['path']}"

        for name in req["cookies_set"]:
            if name not in chain:
                chain[name] = {"set_by": step, "used_by": []}

        for name in req["cookies_sent"]:
            if name in chain:
                chain[name]["used_by"].append(step)
            else:
                chain[name] = {"set_by": "(预设/浏览器)", "used_by": [step]}

    return chain


# =================== 请求依赖分析 ===================


def _extract_values(obj, prefix, result, depth=0):
    """递归提取 JSON 中所有字符串值"""
    if depth > 5:
        return
    if isinstance(obj, dict):
        for k, v in obj.items():
            _extract_values(v, f"{prefix}.{k}", result, depth + 1)
    elif isinstance(obj, list):
        for idx, v in enumerate(obj):
            _extract_values(v, f"{prefix}[{idx}]", result, depth + 1)
    elif isinstance(obj, str) and 8 < len(obj) < 2000:
        result[obj] = prefix


def build_dependency_graph(requests):
    """分析请求间的数据依赖: 前序响应的值 → 后续请求中使用"""
    # 收集所有响应中的值
    resp_values = {}
    for i, req in enumerate(requests):
        if isinstance(req["response"], dict):
            _extract_values(req["response"], f"resp[{i}]({req['path']})", resp_values)

    deps = []
    for i, req in enumerate(requests):
        # 检查请求体
        if isinstance(req["body"], dict):
            for key, value in req["body"].items():
                val_str = str(value)
                if val_str in resp_values:
                    deps.append({
                        "from": resp_values[val_str],
                        "to": f"req[{i}]({req['path']}).body.{key}",
                        "value": val_str[:60],
                    })

        # 检查请求头
        for key, value in req["headers"].items():
            if value in resp_values:
                deps.append({
                    "from": resp_values[value],
                    "to": f"req[{i}]({req['path']}).header.{key}",
                    "value": value[:60],
                })

        # 检查 URL query
        for key, values in req["query"].items():
            for value in values:
                if value in resp_values:
                    deps.append({
                        "from": resp_values[value],
                        "to": f"req[{i}]({req['path']}).query.{key}",
                        "value": value[:60],
                    })

    return deps


# =================== 核心请求筛选 ===================


# 保留关键词 — 路径的最后一段命中才保留 (避免 /accounts/check 误匹配)
AUTH_KEYWORDS = {
    "auth", "login", "signin", "sign-in", "signup", "sign-up",
    "register", "token", "oauth", "callback", "csrf",
    "captcha", "verify", "otp", "password", "authorize",
    "sso", "2fa", "mfa", "create-account", "create_account",
}

# 去除关键词 — 功能性接口，非注册核心 (优先级高于依赖图)
SKIP_KEYWORDS = {
    "settings", "config", "pricing", "models", "hints", "voices",
    "passkey", "feature", "experiment", "analytics", "telemetry",
    "notification", "preference", "theme", "locale", "countries",
    "system_hints", "redeemed", "checkout", "conversation",
    "sentinel", "challenge-platform", "cdn-cgi",
}


def filter_core_requests(requests, deps, cookie_chain):
    """筛选核心协议请求，去掉页面渲染和非必要请求

    策略: 先用 SKIP 去除明显无关的，再用保留规则筛选核心步骤。
    目标是从 20+ 请求中筛出 5-10 个核心协议步骤。
    """
    # 构建依赖图涉及的请求索引
    dep_indices = set()
    for d in deps:
        m_from = re.match(r"resp\[(\d+)\]", d["from"])
        m_to = re.match(r"req\[(\d+)\]", d["to"])
        if m_from:
            dep_indices.add(int(m_from.group(1)))
        if m_to:
            dep_indices.add(int(m_to.group(1)))

    # 找出关键 Cookie (被 5+ 请求使用)
    important_cookie_setters = set()
    for name, info in cookie_chain.items():
        if len(info["used_by"]) >= 5:
            m = re.match(r"\[(\d+)\]", info["set_by"])
            if m:
                important_cookie_setters.add(int(m.group(1)))

    seen_paths = set()
    core_indices = []

    for i, req in enumerate(requests):
        path_lower = req["path"].lower()
        # 取路径最后一段用于关键词匹配
        last_segment = path_lower.rstrip("/").rsplit("/", 1)[-1] if "/" in path_lower else path_lower

        # 去重: 同一路径只保留第一个
        path_key = (req["method"], req["path"])
        if path_key in seen_paths:
            continue

        # 第一步: SKIP 规则 — 命中即跳过 (除非是 302 重定向)
        if req["status"] not in (301, 302, 303, 307, 308):
            if any(kw in path_lower for kw in SKIP_KEYWORDS):
                seen_paths.add(path_key)
                continue

        # 第二步: 保留规则
        keep = False

        # 首页 (初始化 Cookie)
        if req["path"] == "/" and i == 0:
            keep = True
        # 302 重定向 (OAuth 跳转)
        elif req["status"] in (301, 302, 303, 307, 308):
            keep = True
        # 路径最后一段包含 auth 关键词
        elif any(kw in last_segment for kw in AUTH_KEYWORDS):
            keep = True
        # 路径中间段包含 auth 关键词 (如 /api/auth/csrf)
        elif any(f"/{kw}/" in path_lower or path_lower.startswith(f"/{kw}/") for kw in AUTH_KEYWORDS):
            keep = True
        # POST 且在依赖图中 (有数据流动的 POST 才重要)
        elif req["method"] == "POST" and i in dep_indices:
            keep = True
        # 被依赖图引用为数据源 (响应值被后续请求使用)
        elif i in dep_indices and any(
            re.match(rf"resp\[{i}\]", d["from"]) for d in deps
        ):
            keep = True
        # 设置关键 Cookie
        elif i in important_cookie_setters:
            keep = True

        if keep:
            seen_paths.add(path_key)
            core_indices.append(i)

    core_requests = [requests[i] for i in core_indices]
    return core_requests, core_indices


# =================== 签名/加密检测 ===================


SIGN_PATTERNS = {
    "md5":       re.compile(r"^[a-f0-9]{32}$"),
    "sha1":      re.compile(r"^[a-f0-9]{40}$"),
    "sha256":    re.compile(r"^[a-f0-9]{64}$"),
    "base64":    re.compile(r"^[A-Za-z0-9+/]{20,}={0,2}$"),
    "jwt":       re.compile(r"^eyJ[A-Za-z0-9_-]+\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+$"),
    "uuid":      re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.I),
    "timestamp": re.compile(r"^1[0-9]{9,12}$"),
}

KNOWN_SIGN_HEADERS = {
    "authorization", "x-sign", "x-signature", "x-token", "x-api-key",
    "x-timestamp", "x-nonce", "openai-sentinel-token", "x-csrf-token",
}


def detect_signatures(requests):
    """检测可能的签名/加密/动态 Token 参数"""
    suspects = []

    for i, req in enumerate(requests):
        step = f"[{i}] {req['method']} {req['path']}"

        # 检查 Header
        for key, value in req["headers"].items():
            if key in KNOWN_SIGN_HEADERS:
                suspects.append({
                    "step": step, "location": f"header.{key}",
                    "value": value[:100], "type": "known_sign_header",
                })
                continue
            for pname, pattern in SIGN_PATTERNS.items():
                if pattern.match(value):
                    suspects.append({
                        "step": step, "location": f"header.{key}",
                        "value": value[:100], "type": pname,
                    })
                    break

        # 检查请求体
        if isinstance(req["body"], dict):
            for key, value in req["body"].items():
                val_str = str(value)
                for pname, pattern in SIGN_PATTERNS.items():
                    if pattern.match(val_str):
                        suspects.append({
                            "step": step, "location": f"body.{key}",
                            "value": val_str[:100], "type": pname,
                        })
                        break

    return suspects


# =================== JS 加密扫描 ===================


JS_CRYPTO_PATTERNS = {
    # 只匹配实际代码调用，不匹配字符串字面量中的关键词
    "SHA-256/SHA-1":  re.compile(r"""(?:createHash\s*\(\s*["']sha|digest\s*\(\s*["']SHA-(?:256|1|512)|\.sha256\s*\()"""),
    "MD5":            re.compile(r"""(?:createHash\s*\(\s*["']md5|\.md5\s*\()"""),
    "HMAC":           re.compile(r"""(?:createHmac|HMAC|hmac)\s*[\(,{]"""),
    "AES/DES":        re.compile(r"""(?:AES-(?:CBC|GCM|CTR)|aes-(?:cbc|gcm|ctr)|\.encrypt\s*\(|\.decrypt\s*\()"""),
    "RSA":            re.compile(r"""(?:RSA-OAEP|RSASSA-PKCS|rsaSign|rsa-oaep)"""),
    "Base64编码":     re.compile(r"""(?:btoa|atob)\s*\("""),
    "FNV哈希":       re.compile(r"""(?:0x811c9dc5|2166136261|fnv1a|fnv32)"""),
    "CryptoJS":       re.compile(r"""CryptoJS\.\w+"""),
    "WebCrypto":      re.compile(r"""crypto\.subtle\.\w+"""),
    "PoW/Challenge":  re.compile(r"""(?:proofofwork|proof_of_work|difficulty\s*[=:]\s*\d)""", re.I),
}


def scan_js_crypto(har_path):
    """扫描 HAR 中 JS 文件的加密/签名相关代码片段

    直接从 HAR 的 response.content.text 中搜索 JS 源码，
    不需要额外下载文件。跳过翻译/本地化文件以减少误报。
    """
    with open(har_path, "r", encoding="utf-8") as f:
        har = json.load(f)

    results = []
    for entry in har["log"]["entries"]:
        url = entry["request"]["url"]
        parsed = urlparse(url)
        # 只扫描 JS 文件
        if not parsed.path.endswith(".js"):
            continue

        content = entry.get("response", {}).get("content", {})
        text = content.get("text", "")
        if not text or len(text) < 50:
            continue

        # 从 URL 提取文件名
        filename = parsed.path.rsplit("/", 1)[-1]

        # 跳过翻译/本地化文件 (大量字符串字面量，容易误报)
        # 启发式: 如果文件中 ":" 出现频率极高且几乎没有 function/const/let，大概率是翻译文件
        sample = text[:5000]
        if sample.count('":"') > 50 and sample.count("function") < 3:
            continue

        for crypto_name, pattern in JS_CRYPTO_PATTERNS.items():
            for m in pattern.finditer(text):
                # 计算近似行号
                line_no = text[:m.start()].count("\n") + 1
                # 提取上下文 (前后 60 字符)
                start = max(0, m.start() - 40)
                end = min(len(text), m.end() + 40)
                snippet = text[start:end].replace("\n", " ").strip()

                # 跳过出现在字符串字面量中的匹配 (简单启发式)
                ctx = text[max(0, m.start() - 5):m.start()]
                if ctx.endswith((':"', ":'", ',"', ",'")):
                    continue

                results.append({
                    "type": crypto_name,
                    "file": filename,
                    "line": line_no,
                    "snippet": snippet,
                })

    # 去重: 同一文件同一类型只保留前 3 个
    seen = defaultdict(int)
    deduped = []
    for r in results:
        key = (r["file"], r["type"])
        if seen[key] < 3:
            deduped.append(r)
            seen[key] += 1

    return deduped


# =================== Auth 流程识别 ===================


def detect_auth_flow(requests):
    """识别认证流程类型和关键步骤

    返回:
        {
            "type": "oauth2" | "csrf_form" | "bearer" | "session_cookie" | "unknown",
            "steps": [{"role": str, "index": int, "desc": str}, ...],
            "missing": [str, ...],
            "notes": str,
        }
    """
    flow = {
        "type": "unknown",
        "steps": [],
        "missing": [],
        "notes": "",
    }

    has_csrf = False
    has_authorize = False
    has_callback = False
    has_signin = False
    has_register = False
    has_otp = False
    has_pkce = False
    has_bearer = False

    for i, req in enumerate(requests):
        path_lower = req["path"].lower()
        method = req["method"]

        # CSRF
        if "csrf" in path_lower and not has_csrf:
            has_csrf = True
            flow["steps"].append({"role": "csrf", "index": i, "desc": f"{method} {req['path']} — 获取 CSRF token"})

        # Signin / Login
        if any(kw in path_lower for kw in ("signin", "login", "sign-in")) and method == "POST":
            has_signin = True
            flow["steps"].append({"role": "signin", "index": i, "desc": f"{method} {req['path']} — 发起登录"})

        # OAuth authorize
        if "authorize" in path_lower:
            has_authorize = True
            flow["steps"].append({"role": "authorize", "index": i, "desc": f"{method} {req['path']} — OAuth 授权"})
            # 检查 PKCE
            query_str = str(req.get("query", {}))
            if "code_challenge" in query_str:
                has_pkce = True

        # Callback
        if "callback" in path_lower:
            has_callback = True
            flow["steps"].append({"role": "callback", "index": i, "desc": f"{method} {req['path']} — OAuth 回调"})

        # Register
        if any(kw in path_lower for kw in ("register", "signup", "sign-up", "create-account", "create_account")):
            has_register = True
            flow["steps"].append({"role": "register", "index": i, "desc": f"{method} {req['path']} — 注册"})

        # OTP / Verify
        if any(kw in path_lower for kw in ("otp", "verify", "verification", "confirm")):
            has_otp = True
            flow["steps"].append({"role": "verify", "index": i, "desc": f"{method} {req['path']} — 验证"})

        # Bearer token
        auth_header = req["headers"].get("authorization", "")
        if auth_header.lower().startswith("bearer "):
            has_bearer = True

    # 判断流程类型
    if has_authorize:
        flow["type"] = "oauth2_pkce" if has_pkce else "oauth2"
        if not has_callback:
            flow["missing"].append("callback (OAuth 回调)")
        if not has_register:
            flow["missing"].append("register (注册接口)")
        if not has_otp:
            flow["missing"].append("otp_verify (验证码验证)")
        if has_pkce:
            flow["notes"] = "检测到 PKCE 参数，需要 generate_pkce() 生成 code_verifier/code_challenge"
    elif has_csrf and has_signin:
        flow["type"] = "csrf_form"
        if not has_register:
            flow["missing"].append("register (注册接口)")
    elif has_bearer:
        flow["type"] = "bearer"
    elif has_signin:
        flow["type"] = "session_cookie"
        if not has_register:
            flow["missing"].append("register (注册接口)")

    return flow


# =================== 报告生成 ===================


def generate_report(sessions):
    """生成完整分析报告"""
    reqs = sessions[0]
    lines = []

    lines.append("=" * 64)
    lines.append("  HTTP 流量自动分析报告")
    lines.append("=" * 64)

    # 1. API 端点
    lines.append(f"\n{'─'*64}")
    lines.append("  API 端点")
    lines.append(f"{'─'*64}\n")
    for i, req in enumerate(reqs):
        mark = "✓" if req["status"] < 400 else "✗"
        body_hint = ""
        if req["body"]:
            if isinstance(req["body"], dict):
                body_hint = f"  keys: {', '.join(list(req['body'])[:5])}"
            else:
                body_hint = f"  body: {str(req['body'])[:40]}"
        lines.append(
            f"  [{i:2d}] {mark} {req['method']:6s} {req['host']}{req['path'][:55]:55s} "
            f"→ {req['status']}{body_hint}"
        )

    # 2. Cookie 链
    chain = trace_cookie_chain(reqs)
    if chain:
        lines.append(f"\n{'─'*64}")
        lines.append("  Cookie 链 (Set-Cookie → 使用)")
        lines.append(f"{'─'*64}\n")
        for name, info in chain.items():
            used = info["used_by"]
            unique_used = list(dict.fromkeys(used))[:4]
            lines.append(f"  {name}:")
            lines.append(f"    设置: {info['set_by']}")
            if unique_used:
                lines.append(f"    使用: {', '.join(unique_used)}")
                if len(used) > 4:
                    lines.append(f"          ... 共 {len(used)} 次")

    # 3. 动态参数
    if len(sessions) >= 2:
        dynamics = find_dynamic_params(sessions)
        if dynamics:
            lines.append(f"\n{'─'*64}")
            lines.append("  动态参数 (两次录制值不同)")
            lines.append(f"{'─'*64}\n")
            for d in dynamics:
                lines.append(f"  {d['method']} {d['path']}:")
                for loc_key, loc_name in [
                    ("dynamic_headers", "header"),
                    ("dynamic_body", "body"),
                    ("dynamic_query", "query"),
                    ("dynamic_cookies", "cookie"),
                ]:
                    for key, info in d[loc_key].items():
                        if isinstance(info, dict):
                            lines.append(f"    [{loc_name:6s}] {key}")
                            lines.append(f"             R1: {info['round1']}")
                            lines.append(f"             R2: {info['round2']}")
                        else:
                            lines.append(f"    [{loc_name:6s}] {key} ← 每次不同")

    # 4. 签名检测
    sigs = detect_signatures(reqs)
    if sigs:
        lines.append(f"\n{'─'*64}")
        lines.append("  疑似签名/加密参数")
        lines.append(f"{'─'*64}\n")
        for s in sigs:
            lines.append(f"  {s['step']}")
            lines.append(f"    {s['location']} ({s['type']})")
            lines.append(f"    值: {s['value']}")

    # 5. 数据依赖
    deps = build_dependency_graph(reqs)
    if deps:
        lines.append(f"\n{'─'*64}")
        lines.append("  请求间数据依赖 (响应值 → 后续请求)")
        lines.append(f"{'─'*64}\n")
        for d in deps:
            lines.append(f"  {d['from']}")
            lines.append(f"    └→ {d['to']}")
            lines.append(f"       值: {d['value']}")

    # 6. 统计
    lines.append(f"\n{'─'*64}")
    lines.append("  统计")
    lines.append(f"{'─'*64}\n")
    lines.append(f"  总请求数: {len(reqs)}")
    hosts = set(r["host"] for r in reqs)
    lines.append(f"  涉及域名: {', '.join(sorted(hosts))}")
    methods = defaultdict(int)
    for r in reqs:
        methods[r["method"]] += 1
    lines.append(f"  方法分布: {dict(methods)}")
    status_dist = defaultdict(int)
    for r in reqs:
        status_dist[r["status"]] += 1
    lines.append(f"  状态码:   {dict(status_dist)}")
    total_time = sum(r["time_ms"] for r in reqs)
    lines.append(f"  总耗时:   {total_time:.0f}ms")

    return "\n".join(lines)


# =================== 骨架代码生成 ===================


def _parse_dep_from(s):
    """解析依赖图 from 字段 → (resp_index, json_access_chain)
    例: "resp[20](/v1/initialize).evaluated_keys.customIDs.stableID"
      → (20, '["evaluated_keys"]["customIDs"]["stableID"]')
    """
    m = re.match(r"resp\[(\d+)\]\([^)]*\)(.*)", s)
    if not m:
        return None, None
    idx = int(m.group(1))
    path = m.group(2)  # ".field1.field2[0].field3"
    if not path:
        return idx, ""
    # 拆分路径，处理 .key 和 [n] 两种格式
    chain = ""
    for part in re.findall(r"\.([^.\[]+)|\[(\d+)\]", path):
        if part[0]:  # .key
            chain += f'["{part[0]}"]'
        elif part[1]:  # [n]
            chain += f"[{part[1]}]"
    return idx, chain


def _parse_dep_to(s):
    """解析依赖图 to 字段 → (req_index, location, key)
    例: "req[17](/api/auth/signin/openai).body.csrfToken"
      → (17, "body", "csrfToken")
    """
    m = re.match(r"req\[(\d+)\]\([^)]*\)\.(body|header|query)\.(.+)", s)
    if not m:
        return None, None, None
    return int(m.group(1)), m.group(2), m.group(3)


def _to_var_name(json_chain):
    """从 JSON 访问链生成 Python 变量名
    例: '["evaluated_keys"]["customIDs"]["stableID"]' → "stable_id"
    """
    # 提取最后一个 key
    keys = re.findall(r'\["([^"]+)"\]', json_chain)
    if not keys:
        return "value"
    last = keys[-1]
    # camelCase → snake_case (处理连续大写如 stableID → stable_id)
    name = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", last)
    name = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name).lower()
    # 清理非法字符
    name = re.sub(r"[^a-z0-9_]", "_", name)
    return name or "value"


def _path_to_method_name(method, path):
    """从 HTTP 方法和路径生成 Python 方法名
    例: GET /api/auth/csrf → get_csrf
        POST /api/auth/signin/openai → signin_openai
        GET / → visit_homepage
    """
    if path == "/":
        return "visit_homepage"
    # 取路径最后 1-2 段
    parts = [p for p in path.strip("/").split("/") if p]
    # 跳过通用前缀
    skip = {"api", "backend-anon", "backend-api", "v1", "v2", "v3", "v4"}
    meaningful = [p for p in parts if p.lower() not in skip]
    if not meaningful:
        meaningful = parts[-1:] or ["request"]
    # 取最后 2 个有意义的段
    tail = meaningful[-2:] if len(meaningful) >= 2 else meaningful
    name = "_".join(tail)
    # 清理: 去掉版本号后缀、特殊字符
    name = re.sub(r"[^a-zA-Z0-9_]", "_", name)
    name = re.sub(r"_+", "_", name).strip("_").lower()
    # POST 不加前缀 (动作本身就是方法名)，GET 加 get_
    if method == "GET":
        name = f"get_{name}"
    return name or "request"


def generate_smart_skeleton(requests, deps, signatures, cookie_chain,
                            core_only=True, auth_flow=None, js_crypto=None):
    """根据分析结果生成智能骨架代码 — 类封装 + 自动提取依赖值 + 标记签名参数

    Args:
        requests: 请求列表 (如果 core_only=True，应传入筛选后的核心请求)
        deps: 依赖图
        signatures: 签名检测结果
        cookie_chain: Cookie 链
        core_only: 是否已经过核心筛选
        auth_flow: detect_auth_flow() 的结果
        js_crypto: scan_js_crypto() 的结果
    """

    # ── 预处理: 构建查找表 ──

    # 如果是核心筛选后的请求，需要建立原始索引映射
    # requests 中每个 req 保留了原始的 host/path 等信息

    # extractions[resp_idx] = [(var_name, json_chain, used_by_steps)]
    extractions = defaultdict(list)
    # injections[req_idx] = [(location, key, var_name)]
    injections = defaultdict(list)
    seen_from = {}

    # 构建当前请求的 path→step_idx 映射 (用于匹配依赖图中的原始索引)
    orig_idx_map = {}  # original_index → current_index
    for ci, req in enumerate(requests):
        # 从依赖图中匹配
        for dep in deps:
            m_from = re.match(r"resp\[(\d+)\]\(([^)]*)\)", dep["from"])
            m_to = re.match(r"req\[(\d+)\]\(([^)]*)\)", dep["to"])
            if m_from and m_from.group(2) == req["path"]:
                orig_idx_map[int(m_from.group(1))] = ci
            if m_to and m_to.group(2) == req["path"]:
                orig_idx_map[int(m_to.group(1))] = ci

    for dep in deps:
        resp_idx, chain = _parse_dep_from(dep["from"])
        req_idx, location, key = _parse_dep_to(dep["to"])
        if resp_idx is None or req_idx is None:
            continue
        # 映射到当前索引
        ci_from = orig_idx_map.get(resp_idx)
        ci_to = orig_idx_map.get(req_idx)
        if ci_from is None or ci_to is None:
            continue

        from_key = dep["from"]
        if from_key not in seen_from:
            var_name = _to_var_name(chain)
            existing_names = {v[0] for v in extractions[ci_from]}
            if var_name in existing_names:
                var_name = f"{var_name}_from_{ci_from}"
            seen_from[from_key] = var_name
            extractions[ci_from].append((var_name, chain, []))

        var_name = seen_from[from_key]
        injections[ci_to].append((location, key, var_name))
        for ext in extractions[ci_from]:
            if ext[0] == var_name:
                ext[2].append(ci_to)

    # sig_marks[(orig_step_idx, location_str)] = type → 映射到当前索引
    sig_marks = {}
    for sig in signatures:
        m = re.match(r"\[(\d+)\]", sig["step"])
        if m:
            orig_idx = int(m.group(1))
            ci = orig_idx_map.get(orig_idx, orig_idx)
            sig_marks[(ci, sig["location"])] = sig["type"]

    # cookie_notes
    cookie_notes = defaultdict(list)
    for name, info in cookie_chain.items():
        m = re.match(r"\[(\d+)\]", info["set_by"])
        if m:
            orig_idx = int(m.group(1))
            ci = orig_idx_map.get(orig_idx, orig_idx)
            cookie_notes[ci].append(name)

    # 前向依赖检测
    extraction_step = {}
    first_use_step = {}
    for ci, exts in extractions.items():
        for var_name, chain, used_steps in exts:
            extraction_step[var_name] = ci
            if used_steps:
                first_use_step[var_name] = min(used_steps)

    forward_deps = {}
    for var_name, ext_step in extraction_step.items():
        use_step = first_use_step.get(var_name)
        if use_step is not None and use_step <= ext_step:
            forward_deps[var_name] = (ext_step, use_step)

    # 获取主域名
    domain = requests[0]["host"] if requests else "example.com"
    class_name = re.sub(r"[^a-zA-Z0-9]", "", domain.split(".")[0]).capitalize() + "Client"

    # ── 代码生成 ──
    lines = []
    lines.append('"""')
    lines.append(f"自动生成 — {domain} 协议脚本")
    lines.append("=" * 45)
    lines.append("基于 HAR 流量分析自动生成")
    lines.append("特性:")
    lines.append("  - 请求间数据依赖自动提取与注入")
    lines.append("  - 疑似签名/加密参数已标记 TODO")
    lines.append("  - Cookie 链自动管理 (session 处理)")
    lines.append('"""')
    lines.append("")

    # JS 加密提示
    if js_crypto:
        lines.append("# ─── JS 加密算法提示 (来自 HAR 中 JS 文件扫描) ───")
        seen_types = set()
        for item in js_crypto:
            if item["type"] not in seen_types:
                seen_types.add(item["type"])
                lines.append(f"# [{item['type']}] {item['file']}:{item['line']} → {item['snippet'][:80]}")
        lines.append("")

    lines.append("from curl_cffi import requests as curl_requests")
    lines.append("import json")
    lines.append("import uuid")
    lines.append("")
    lines.append("")
    lines.append(f"class {class_name}:")
    lines.append(f'    """协议客户端 — {domain}"""')
    lines.append("")
    lines.append("    def __init__(self, proxy=None):")
    lines.append('        self.session = curl_requests.Session(impersonate="chrome131")')
    lines.append("        if proxy:")
    lines.append('            self.session.proxies = {"https": proxy, "http": proxy}')
    lines.append("        self.device_id = str(uuid.uuid4())")

    # 前向依赖: 在 __init__ 中预声明
    if forward_deps:
        lines.append("")
        lines.append("        # 前向依赖预声明")
        for var_name, (ext_step, use_step) in forward_deps.items():
            lines.append(f"        # TODO: self.{var_name} 在步骤 {use_step} 使用，但在步骤 {ext_step} 才提取")
            lines.append(f"        self.{var_name} = self.device_id")

    lines.append("")

    # 生成每个步骤的方法
    skip_headers = {
        "accept", "accept-encoding", "accept-language", "connection",
        "host", "user-agent", "sec-ch-ua", "sec-ch-ua-mobile",
        "sec-ch-ua-platform", "sec-fetch-dest", "sec-fetch-mode",
        "sec-fetch-site", "cookie", "content-length", "content-type",
        ":method", ":path", ":scheme", ":authority",
    }

    method_names = []  # 收集方法名，用于生成 run()

    for i, req in enumerate(requests):
        method_name = _path_to_method_name(req["method"], req["path"])
        # 避免方法名重复
        if method_name in [m[1] for m in method_names]:
            method_name = f"{method_name}_{i}"
        method_names.append((i, method_name))

        lines.append(f"    def step_{i}_{method_name}(self):")
        lines.append(f'        """{req["method"]} {req["host"]}{req["path"]}"""')

        # Cookie 设置提示
        if i in cookie_notes:
            names = ", ".join(cookie_notes[i])
            lines.append(f"        # Cookie 设置: {names} (session 自动管理)")

        # 注入映射
        inject_map = {}
        for location, key, var_name in injections.get(i, []):
            inject_map[(location, key)] = var_name

        # 构造 headers
        custom_headers = {}
        for hk, hv in req["headers"].items():
            if hk.lower() in skip_headers:
                continue
            if ("header", hk) in inject_map:
                custom_headers[hk] = f"_VAR_{inject_map[('header', hk)]}"
            else:
                custom_headers[hk] = hv

        # 签名标记
        for hk in list(custom_headers.keys()):
            sig_type = sig_marks.get((i, f"header.{hk}"))
            if sig_type and ("header", hk) not in inject_map:
                lines.append(f"        # TODO: header.{hk} 疑似 {sig_type}，可能需要动态计算")

        has_headers = bool(custom_headers)
        if has_headers:
            lines.append("        headers = {")
            for hk, hv in custom_headers.items():
                if hv.startswith("_VAR_"):
                    var = hv[5:]
                    lines.append(f'            "{hk}": self.{var},')
                else:
                    lines.append(f'            "{hk}": "{hv[:120]}",')
            lines.append("        }")

        # 生成请求
        method = req["method"].lower()
        url = req["url"]
        hdr_arg = ", headers=headers" if has_headers else ""

        if req["method"] == "GET":
            lines.append(f'        resp = self.session.get("{url}"{hdr_arg})')

        elif req["method"] in ("POST", "PUT", "PATCH", "DELETE"):
            if isinstance(req["body"], dict):
                body_parts = []
                for bk, bv in req["body"].items():
                    sig_type = sig_marks.get((i, f"body.{bk}"))
                    if sig_type and ("body", bk) not in inject_map:
                        lines.append(f"        # TODO: body.{bk} 疑似 {sig_type}，可能需要动态计算")
                    if ("body", bk) in inject_map:
                        var = inject_map[("body", bk)]
                        body_parts.append(f'                "{bk}": self.{var},')
                    else:
                        val = json.dumps(bv, ensure_ascii=False)
                        body_parts.append(f'                "{bk}": {val},')

                lines.append(f"        resp = self.session.{method}(")
                lines.append(f'            "{url}",')
                if has_headers:
                    lines.append("            headers=headers,")
                lines.append("            json={")
                lines.extend(body_parts)
                lines.append("            },")
                lines.append("        )")
            elif req.get("body_raw"):
                lines.append(f"        resp = self.session.{method}(")
                lines.append(f'            "{url}",')
                if has_headers:
                    lines.append("            headers=headers,")
                raw = req["body_raw"][:200].replace('"""', "'''")
                lines.append(f'            data="""{raw}""",')
                lines.append("        )")
            else:
                lines.append(f'        resp = self.session.{method}("{url}"{hdr_arg})')
        else:
            lines.append(f'        resp = self.session.request("{req["method"]}", "{url}")')

        method_str = req["method"]
        path_str = req["path"]
        lines.append(f"        print(f'[{i}] {{resp.status_code}} {method_str} {path_str}')")

        # 提取响应值
        if i in extractions:
            for var_name, chain, used_steps in extractions[i]:
                used = ", ".join(str(s) for s in sorted(set(used_steps))[:5])
                lines.append(f"        # 提取: {var_name} → 用于步骤 {used}")
                lines.append(f"        try:")
                lines.append(f"            self.{var_name} = resp.json(){chain}")
                lines.append(f"        except (KeyError, TypeError, json.JSONDecodeError):")
                lines.append(f'            self.{var_name} = ""')
                lines.append(f'            print(f"[!] 提取 {var_name} 失败")')

        lines.append("        return resp")
        lines.append("")

    # 生成 TODO 占位方法 (auth_flow 中缺失的步骤)
    if auth_flow and auth_flow.get("missing"):
        lines.append("    # ─── 以下步骤在 HAR 中未捕获，需要手动补充 ───")
        lines.append("")
        next_step = len(requests)
        for missing in auth_flow["missing"]:
            role = missing.split(" ")[0].lower()
            lines.append(f"    # def step_{next_step}_{role}(self):")
            lines.append(f'    #     """TODO: {missing}"""')
            lines.append(f"    #     pass")
            lines.append("")
            next_step += 1

    # 生成 run() 方法
    lines.append("    def run(self):")
    lines.append('        """执行完整流程"""')
    for i, method_name in method_names:
        lines.append(f"        self.step_{i}_{method_name}()")
    if auth_flow and auth_flow.get("missing"):
        for missing in auth_flow["missing"]:
            lines.append(f"        # TODO: {missing}")
    lines.append('        print("\\n[+] 全部完成")')
    lines.append("")
    lines.append("")

    # Auth 流程注释
    if auth_flow and auth_flow["type"] != "unknown":
        lines.append(f"# Auth 流程类型: {auth_flow['type']}")
        if auth_flow.get("notes"):
            lines.append(f"# {auth_flow['notes']}")
        lines.append("")

    lines.append('if __name__ == "__main__":')
    lines.append(f"    client = {class_name}()")
    lines.append("    # client = " + class_name + '(proxy="http://127.0.0.1:7890")')
    lines.append("    client.run()")

    return "\n".join(lines)


# =================== 浏览器录制 ===================


def record_har(url, har_path="capture.har", headless=False, wait_time=0):
    """启动无痕浏览器，录制 HAR 流量

    Args:
        url: 目标网址
        har_path: HAR 保存路径
        headless: 是否无头模式
        wait_time: 自动等待秒数 (0 = 手动模式，等用户关闭浏览器)
    """
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("[!] 需要安装 playwright:", file=sys.stderr)
        print("    pip install playwright && playwright install chromium", file=sys.stderr)
        sys.exit(1)

    print(f"[+] 启动无痕浏览器 → {url}", file=sys.stderr)
    print(f"[+] HAR 保存路径: {har_path}", file=sys.stderr)

    with sync_playwright() as p:
        # 优先使用系统 Chrome (没有 test 标识)，fallback 到 Playwright 自带 Chromium
        chrome_paths = [
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",  # macOS
            "/usr/bin/google-chrome",  # Linux
            "/usr/bin/google-chrome-stable",  # Linux
        ]
        chrome_path = None
        for cp in chrome_paths:
            if os.path.exists(cp):
                chrome_path = cp
                break

        launch_args = {
            "headless": headless,
            "args": [
                "--disable-blink-features=AutomationControlled",
                "--disable-infobars",
                "--no-first-run",
                "--no-default-browser-check",
                "--disable-extensions",
            ],
        }
        if chrome_path:
            launch_args["executable_path"] = chrome_path
            print(f"[+] 使用系统 Chrome: {chrome_path}", file=sys.stderr)
        else:
            print("[+] 使用 Playwright 内置 Chromium", file=sys.stderr)

        browser = p.chromium.launch(**launch_args)
        context = browser.new_context(
            record_har_path=har_path,
            record_har_url_filter="**/*",
            ignore_https_errors=True,
            user_agent=(
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/131.0.0.0 Safari/537.36"
            ),
            viewport={"width": 1440, "height": 900},
        )

        page = context.new_page()

        # 去除 webdriver 自动化标识
        page.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
            delete window.__playwright;
            delete window.__pw_manual;
        """)

        try:
            page.goto(url, wait_until="domcontentloaded", timeout=60000)
        except Exception as e:
            # 超时也没关系，页面可能部分加载了，继续录制
            print(f"[!] 页面加载超时，继续录制: {e}", file=sys.stderr)

        if wait_time > 0:
            # 自动模式: 等待指定秒数
            print(f"[+] 自动录制 {wait_time} 秒...", file=sys.stderr)
            time.sleep(wait_time)
        else:
            # 手动模式: 等用户操作完关闭浏览器
            print("[+] 手动模式 — 在浏览器中操作，完成后关闭浏览器窗口", file=sys.stderr)
            try:
                page.wait_for_event("close", timeout=0)
            except Exception:
                # 浏览器被关闭或超时
                pass

        context.close()
        browser.close()

    print(f"[+] HAR 已保存: {har_path}", file=sys.stderr)
    return har_path


# =================== CLI 入口 ===================


def _run_full_analysis(har_path, sessions):
    """运行完整分析流程，返回所有分析结果"""
    reqs = sessions[0]
    deps = build_dependency_graph(reqs)
    sigs = detect_signatures(reqs)
    chain = trace_cookie_chain(reqs)
    auth = detect_auth_flow(reqs)
    crypto = scan_js_crypto(har_path)
    core_reqs, core_idx = filter_core_requests(reqs, deps, chain)
    return {
        "deps": deps, "sigs": sigs, "chain": chain,
        "auth": auth, "crypto": crypto,
        "core_reqs": core_reqs, "core_idx": core_idx,
    }


def _print_summary(reqs, analysis):
    """打印分析摘要到 stderr"""
    core = analysis["core_reqs"]
    auth = analysis["auth"]
    crypto = analysis["crypto"]
    sigs = analysis["sigs"]
    deps = analysis["deps"]

    print(f"\n{'═' * 40}", file=sys.stderr)
    print(f"  分析结果", file=sys.stderr)
    print(f"{'═' * 40}", file=sys.stderr)
    print(f"  核心步骤: {len(core)}/{len(reqs)} (自动筛选)", file=sys.stderr)
    if auth["type"] != "unknown":
        print(f"  Auth 流程: {auth['type']}", file=sys.stderr)
    print(f"  数据依赖: {len(deps)} 条链路", file=sys.stderr)
    print(f"  签名参数: {len(sigs)} 个", file=sys.stderr)
    if crypto:
        types = sorted(set(c["type"] for c in crypto))
        print(f"  JS 加密: 发现 {', '.join(types)}", file=sys.stderr)
    if auth.get("missing"):
        print(f"\n[!] 注意: 检测到 {len(auth['missing'])} 个未捕获步骤", file=sys.stderr)
        for m in auth["missing"]:
            print(f"    - {m}", file=sys.stderr)
        print(f"    建议: 重新录制并完成完整注册流程", file=sys.stderr)


def main():
    if len(sys.argv) < 2:
        print("用法:")
        print("  python traffic_analyzer.py <har_file>              # 分析单个 HAR")
        print("  python traffic_analyzer.py <har1> <har2>           # 对比两个 HAR")
        print("  python traffic_analyzer.py <har_file> --skeleton   # 生成骨架代码")
        print("  python traffic_analyzer.py <har_file> --js-scan    # JS 加密扫描")
        print("  python traffic_analyzer.py <har_file> --full       # 完整分析+生成脚本")
        print("  python traffic_analyzer.py <har_file> --json       # JSON 输出")
        print()
        print("  python traffic_analyzer.py record <url>            # 录制+分析")
        print("  python traffic_analyzer.py record <url> --rounds 2 # 录制多轮对比")
        print("  python traffic_analyzer.py record <url> --wait 30  # 自动录制30秒")
        print("  python traffic_analyzer.py record <url> --headless # 无头模式")
        print("  python traffic_analyzer.py record <url> --skeleton # 录制后生成骨架")
        print("  python traffic_analyzer.py record <url> --full     # 录制+完整分析+生成脚本")
        sys.exit(1)

    # ── record 子命令 ──
    if sys.argv[1] == "record":
        if len(sys.argv) < 3:
            print("[!] 用法: python traffic_analyzer.py record <url>", file=sys.stderr)
            sys.exit(1)

        url = sys.argv[2]
        flags = {p for p in sys.argv[3:] if p.startswith("--")}
        flag_args = sys.argv[3:]

        # 解析 --rounds N
        rounds = 1
        for i, arg in enumerate(flag_args):
            if arg == "--rounds" and i + 1 < len(flag_args):
                rounds = int(flag_args[i + 1])

        # 解析 --wait N
        wait_time = 0
        for i, arg in enumerate(flag_args):
            if arg == "--wait" and i + 1 < len(flag_args):
                wait_time = int(flag_args[i + 1])

        headless = "--headless" in flags

        # 录制
        har_files = []
        for r in range(rounds):
            ts = int(time.time())
            har_path = f"capture_round{r+1}_{ts}.har"
            if rounds > 1:
                print(f"\n[+] === 第 {r+1}/{rounds} 轮录制 ===", file=sys.stderr)
            record_har(url, har_path, headless=headless, wait_time=wait_time)
            har_files.append(har_path)

        # 解析录制结果
        sessions = []
        for path in har_files:
            reqs = parse_har(path)
            sessions.append(reqs)
            print(f"[+] 解析 {path}: {len(reqs)} 个 API 请求", file=sys.stderr)

        if not sessions or not sessions[0]:
            print("[!] 未捕获到 API 请求", file=sys.stderr)
            sys.exit(1)

        # 输出
        if "--full" in flags:
            a = _run_full_analysis(har_files[0], sessions)
            _print_summary(sessions[0], a)

            # 生成骨架脚本
            skeleton = generate_smart_skeleton(
                a["core_reqs"], a["deps"], a["sigs"], a["chain"],
                core_only=True, auth_flow=a["auth"], js_crypto=a["crypto"],
            )
            domain = urlparse(url).netloc.replace(".", "_").replace(":", "_")
            script_path = f"{domain}_client.py"
            with open(script_path, "w", encoding="utf-8") as f:
                f.write(skeleton)
            print(f"\n{'═' * 40}", file=sys.stderr)
            print(f"  生成文件", file=sys.stderr)
            print(f"{'═' * 40}", file=sys.stderr)
            print(f"  {script_path}   ← 协议脚本骨架", file=sys.stderr)

            # 生成分析报告
            report = generate_report(sessions)
            report_path = f"{domain}_analysis.txt"
            with open(report_path, "w", encoding="utf-8") as f:
                f.write(report)
            print(f"  {report_path} ← 完整分析报告", file=sys.stderr)

        elif "--skeleton" in flags:
            a = _run_full_analysis(har_files[0], sessions)
            skeleton = generate_smart_skeleton(
                a["core_reqs"], a["deps"], a["sigs"], a["chain"],
                core_only=True, auth_flow=a["auth"], js_crypto=a["crypto"],
            )
            print(skeleton)

        elif "--js-scan" in flags:
            crypto = scan_js_crypto(har_files[0])
            if crypto:
                print("JS 加密扫描结果:")
                for item in crypto:
                    print(f"  [{item['type']}] {item['file']}:{item['line']}")
                    print(f"    → {item['snippet'][:100]}")
            else:
                print("未发现 JS 加密相关代码")

        elif "--json" in flags:
            output = {
                "requests": [
                    {"method": r["method"], "url": r["url"], "status": r["status"]}
                    for r in sessions[0]
                ],
                "cookie_chain": trace_cookie_chain(sessions[0]),
                "signatures": detect_signatures(sessions[0]),
                "dependencies": build_dependency_graph(sessions[0]),
            }
            if len(sessions) >= 2:
                output["dynamic_params"] = find_dynamic_params(sessions)
            print(json.dumps(output, indent=2, ensure_ascii=False))
        else:
            report = generate_report(sessions)
            print(report)
            report_path = f"analysis_report_{int(time.time())}.txt"
            with open(report_path, "w", encoding="utf-8") as f:
                f.write(report)
            print(f"\n[+] 报告已保存: {report_path}", file=sys.stderr)

        return

    # ── 直接分析 HAR 文件 ──
    har_paths = [p for p in sys.argv[1:] if not p.startswith("--")]
    flags = {p for p in sys.argv[1:] if p.startswith("--")}

    sessions = []
    for path in har_paths:
        reqs = parse_har(path)
        sessions.append(reqs)
        print(f"[+] 解析 {path}: {len(reqs)} 个 API 请求", file=sys.stderr)

    if "--full" in flags:
        a = _run_full_analysis(har_paths[0], sessions)
        _print_summary(sessions[0], a)

        skeleton = generate_smart_skeleton(
            a["core_reqs"], a["deps"], a["sigs"], a["chain"],
            core_only=True, auth_flow=a["auth"], js_crypto=a["crypto"],
        )
        domain = sessions[0][0]["host"].replace(".", "_") if sessions[0] else "output"
        script_path = f"{domain}_client.py"
        with open(script_path, "w", encoding="utf-8") as f:
            f.write(skeleton)

        report = generate_report(sessions)
        report_path = f"{domain}_analysis.txt"
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(report)

        print(f"\n{'═' * 40}", file=sys.stderr)
        print(f"  生成文件", file=sys.stderr)
        print(f"{'═' * 40}", file=sys.stderr)
        print(f"  {script_path}   ← 协议脚本骨架", file=sys.stderr)
        print(f"  {report_path} ← 完整分析报告", file=sys.stderr)

    elif "--js-scan" in flags:
        crypto = scan_js_crypto(har_paths[0])
        if crypto:
            print("JS 加密扫描结果:")
            for item in crypto:
                print(f"  [{item['type']}] {item['file']}:{item['line']}")
                print(f"    → {item['snippet'][:100]}")
        else:
            print("未发现 JS 加密相关代码")

    elif "--json" in flags:
        output = {
            "requests": [
                {"method": r["method"], "url": r["url"], "status": r["status"]}
                for r in sessions[0]
            ],
            "cookie_chain": trace_cookie_chain(sessions[0]),
            "signatures": detect_signatures(sessions[0]),
            "dependencies": build_dependency_graph(sessions[0]),
        }
        if len(sessions) >= 2:
            output["dynamic_params"] = find_dynamic_params(sessions)
        print(json.dumps(output, indent=2, ensure_ascii=False))

    elif "--skeleton" in flags:
        a = _run_full_analysis(har_paths[0], sessions)
        skeleton = generate_smart_skeleton(
            a["core_reqs"], a["deps"], a["sigs"], a["chain"],
            core_only=True, auth_flow=a["auth"], js_crypto=a["crypto"],
        )
        print(skeleton)

    else:
        report = generate_report(sessions)
        print(report)

        report_path = f"analysis_report_{int(time.time())}.txt"
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(report)
        print(f"\n[+] 报告已保存: {report_path}", file=sys.stderr)


if __name__ == "__main__":
    main()
