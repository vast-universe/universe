"""Team 邀请模块 — 母号登录 + 邀请 API + InviteTracker。

将 gpt-team-new.py 的 Team 功能移植到 chatgpt_team 工程，
复用 curl_cffi TLS 指纹、sentinel token、PKCE 等基础设施。
"""

from __future__ import annotations

import json
import secrets
import threading
import time
import uuid
from pathlib import Path
from typing import TYPE_CHECKING
from urllib.parse import urlencode

from curl_cffi import requests as curl_requests

from chatgpt_team.core.http import (
    generate_pkce,
    make_trace_headers,
    random_chrome_version,
)
from chatgpt_team.core.sentinel import build_sentinel_token
from chatgpt_team.core.utils import decode_jwt_payload, extract_verification_code

if TYPE_CHECKING:
    from chatgpt_team.adapters.base import EmailAdapter
    from chatgpt_team.config.model import TeamConfig, TeamMother

# ChatGPT NextAuth 常量（与 Codex OAuth 不同）
CHATGPT_BASE = "https://chatgpt.com"
AUTH_BASE = "https://auth.openai.com"
CHATGPT_OAUTH_CLIENT_ID = "pdlLIX2Y72MIl2rhLhTE9VV9bN905kBh"
CHATGPT_OAUTH_REDIRECT_URI = "https://chatgpt.com/api/auth/callback/openai"


# ---------------------------------------------------------------------------
# 母号登录 — chatgpt.com NextAuth 体系
# ---------------------------------------------------------------------------

def _create_team_session(proxy: str | None = None):
    """创建带 TLS 指纹的 curl_cffi Session，用于母号登录。"""
    bp = random_chrome_version()
    session = curl_requests.Session(impersonate=bp.impersonate)
    if proxy:
        session.proxies = {"http": proxy, "https": proxy}
    session.headers.update({
        "User-Agent": bp.user_agent,
        "Accept-Language": "en-US,en;q=0.9",
        "sec-ch-ua": bp.sec_ch_ua,
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
    })
    return session, bp


def chatgpt_login(
    mother: TeamMother,
    mail_adapter: EmailAdapter | None = None,
    proxy: str | None = None,
    print_fn=None,
) -> tuple[str, str]:
    """母号 chatgpt.com NextAuth 登录，返回 (access_token, account_id)。

    流程:
      A. GET chatgpt.com → CSRF → POST signin/openai → 获取 login_session
      B. POST authorize/continue (提交邮箱)
      C. POST password/verify 或 OTP
      D. OTP 验证（可选）
      E. 跟随 consent 重定向 → chatgpt.com callback
      F. GET /api/auth/session → 提取 accessToken + account_id
    """
    tag = mother.name or mother.email
    log = print_fn or (lambda msg: None)

    session, bp = _create_team_session(proxy)
    device_id = str(uuid.uuid4())

    session.cookies.set("oai-did", device_id, domain=".chatgpt.com")
    session.cookies.set("oai-did", device_id, domain="chatgpt.com")
    session.cookies.set("oai-did", device_id, domain=".auth.openai.com")

    nav_headers = {
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Upgrade-Insecure-Requests": "1",
        "User-Agent": bp.user_agent,
    }

    # ── Step A: NextAuth CSRF + OAuth authorize ──
    log(f"[Team][{tag}] Step A: 获取 CSRF + login_session")
    try:
        session.get(CHATGPT_BASE, headers=nav_headers, allow_redirects=True, timeout=20)
    except Exception:
        pass

    csrf_token = ""
    try:
        r_csrf = session.get(
            f"{CHATGPT_BASE}/api/auth/csrf",
            headers={"Accept": "application/json", "Referer": f"{CHATGPT_BASE}/",
                     "User-Agent": bp.user_agent},
            timeout=15,
        )
        if r_csrf.status_code == 200:
            csrf_token = r_csrf.json().get("csrfToken", "")
    except Exception:
        pass

    signin_data = {"callbackUrl": CHATGPT_BASE}
    if csrf_token:
        signin_data["csrfToken"] = csrf_token
    try:
        session.post(
            f"{CHATGPT_BASE}/api/auth/signin/openai",
            data=signin_data,
            headers={
                "Accept": "application/json",
                "Content-Type": "application/x-www-form-urlencoded",
                "Origin": CHATGPT_BASE,
                "Referer": f"{CHATGPT_BASE}/auth/login",
                "User-Agent": bp.user_agent,
            },
            allow_redirects=True, timeout=30,
        )
    except Exception:
        pass

    has_login = any(getattr(c, "name", "") == "login_session" for c in session.cookies)
    if not has_login:
        # fallback: 直接访问 authorize URL
        cv, cc = generate_pkce()
        params = {
            "response_type": "code",
            "client_id": CHATGPT_OAUTH_CLIENT_ID,
            "redirect_uri": CHATGPT_OAUTH_REDIRECT_URI,
            "scope": "openid profile email offline_access",
            "code_challenge": cc,
            "code_challenge_method": "S256",
            "state": secrets.token_urlsafe(32),
        }
        try:
            session.get(
                f"{AUTH_BASE}/oauth/authorize?{urlencode(params)}",
                headers=nav_headers, allow_redirects=True, timeout=30,
            )
            has_login = any(getattr(c, "name", "") == "login_session" for c in session.cookies)
        except Exception:
            pass

    if not has_login:
        log(f"[Team][{tag}] 无法获取 login_session，可能被风控")
        return "", ""

    def _json_headers(referer: str) -> dict:
        h = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "Origin": AUTH_BASE,
            "Referer": referer,
            "User-Agent": bp.user_agent,
            "oai-device-id": device_id,
        }
        h.update(make_trace_headers())
        return h

    # ── Step B: 提交邮箱 ──
    log(f"[Team][{tag}] Step B: 提交邮箱")
    sentinel_b = build_sentinel_token(
        session, device_id, flow="authorize_continue",
        user_agent=bp.user_agent, sec_ch_ua=bp.sec_ch_ua, impersonate=bp.impersonate,
    )
    h_b = _json_headers(f"{AUTH_BASE}/log-in")
    if sentinel_b:
        h_b["openai-sentinel-token"] = sentinel_b
    try:
        resp_b = session.post(
            f"{AUTH_BASE}/api/accounts/authorize/continue",
            json={"username": {"kind": "email", "value": mother.email}},
            headers=h_b, timeout=30,
        )
    except Exception as e:
        log(f"[Team][{tag}] 邮箱提交异常: {e}")
        return "", ""

    if resp_b.status_code != 200:
        log(f"[Team][{tag}] 邮箱提交失败: {resp_b.status_code}")
        return "", ""

    try:
        b_data = resp_b.json()
        continue_url = str(b_data.get("continue_url") or "")
        page_type = str((b_data.get("page") or {}).get("type") or "")
    except Exception:
        continue_url, page_type = "", ""

    # 判断走密码还是 OTP
    need_otp = "email-verification" in continue_url or page_type == "email_otp_verification"

    # 跟随 continue_url 推进状态机
    if continue_url:
        full = continue_url if continue_url.startswith("http") else f"{AUTH_BASE}{continue_url}"
        try:
            session.get(full, headers=nav_headers, allow_redirects=True, timeout=15)
        except Exception:
            pass

    # ── Step C: 密码 OR OTP ──
    if not need_otp and mother.password:
        log(f"[Team][{tag}] Step C: 提交密码")
        sentinel_c = build_sentinel_token(
            session, device_id, flow="password_verify",
            user_agent=bp.user_agent, sec_ch_ua=bp.sec_ch_ua, impersonate=bp.impersonate,
        )
        h_c = _json_headers(f"{AUTH_BASE}/log-in/password")
        if sentinel_c:
            h_c["openai-sentinel-token"] = sentinel_c
        try:
            resp_c = session.post(
                f"{AUTH_BASE}/api/accounts/password/verify",
                json={"password": mother.password},
                headers=h_c, timeout=30, allow_redirects=False,
            )
        except Exception as e:
            log(f"[Team][{tag}] 密码提交异常: {e}")
            return "", ""
        if resp_c.status_code != 200:
            log(f"[Team][{tag}] 密码验证失败: {resp_c.status_code}")
            return "", ""
        try:
            c_data = resp_c.json()
            continue_url = str(c_data.get("continue_url") or continue_url)
            page_type = str((c_data.get("page") or {}).get("type") or "")
        except Exception:
            pass
        need_otp = page_type == "email_otp_verification" or "email-verification" in continue_url
    else:
        need_otp = True

    # ── Step D: OTP 验证（可选）──
    if need_otp:
        if not mother.mail_token and not mail_adapter:
            log(f"[Team][{tag}] 需要 OTP 但无 mail_token / mail_adapter")
            return "", ""

        # 触发 OTP 发送
        h_otp = _json_headers(f"{AUTH_BASE}/email-verification")
        sentinel_otp = build_sentinel_token(
            session, device_id, flow="email_otp",
            user_agent=bp.user_agent, sec_ch_ua=bp.sec_ch_ua, impersonate=bp.impersonate,
        )
        if sentinel_otp:
            h_otp["openai-sentinel-token"] = sentinel_otp
        try:
            session.post(f"{AUTH_BASE}/api/accounts/email-otp/init", json={}, headers=h_otp, timeout=30)
        except Exception:
            pass

        log(f"[Team][{tag}] Step D: 等待 OTP")
        otp_ok = False
        tried: set[str] = set()
        deadline = time.time() + 120

        while time.time() < deadline and not otp_ok:
            messages = []
            if mail_adapter:
                try:
                    messages = mail_adapter.fetch_messages(mother.mail_token) or []
                except Exception:
                    pass

            for msg in messages[:12]:
                content = ""
                if mail_adapter:
                    try:
                        content = mail_adapter.extract_message_content(mother.mail_token, msg) or ""
                    except Exception:
                        pass
                code = extract_verification_code(content)
                if code and code not in tried:
                    tried.add(code)
                    try:
                        rv = session.post(
                            f"{AUTH_BASE}/api/accounts/email-otp/validate",
                            json={"code": code}, headers=h_otp, timeout=30,
                        )
                        if rv.status_code == 200:
                            try:
                                d = rv.json()
                                continue_url = str(d.get("continue_url") or continue_url)
                                page_type = str((d.get("page") or {}).get("type") or "")
                            except Exception:
                                pass
                            log(f"[Team][{tag}] OTP 验证成功: {code}")
                            otp_ok = True
                            break
                    except Exception:
                        pass

            if not otp_ok:
                time.sleep(3)

        if not otp_ok:
            log(f"[Team][{tag}] OTP 超时")
            return "", ""

    # ── Step E: 跟随 consent 重定向 → chatgpt.com session ──
    if not continue_url:
        log(f"[Team][{tag}] 无 continue_url")
        return "", ""

    consent_url = continue_url if continue_url.startswith("http") else f"{AUTH_BASE}{continue_url}"
    log(f"[Team][{tag}] Step E: 跟随 consent 重定向")

    try:
        resp_e = session.get(consent_url, headers=nav_headers, allow_redirects=True, timeout=30)
        final_url = str(resp_e.url)
    except Exception:
        final_url = ""

    # 如果没落地到 chatgpt.com，走 workspace/select
    if "chatgpt.com" not in final_url:
        log(f"[Team][{tag}] 落地非 chatgpt.com，执行 workspace/select")
        ws_id = _extract_workspace_id(session)
        if ws_id:
            ws_body = {"workspace_id": ws_id}
            ws_h = _json_headers(consent_url)
            try:
                r_ws = session.post(
                    f"{AUTH_BASE}/api/accounts/workspace/select",
                    json=ws_body, headers=ws_h,
                    allow_redirects=False, timeout=30,
                )
                ws_next = ""
                if r_ws.status_code in (301, 302, 303, 307, 308):
                    ws_next = r_ws.headers.get("Location", "")
                else:
                    try:
                        ws_next = str(r_ws.json().get("continue_url") or "")
                    except Exception:
                        pass
                if ws_next:
                    if not ws_next.startswith("http"):
                        ws_next = f"{AUTH_BASE}{ws_next}"
                    session.get(ws_next, headers=nav_headers, allow_redirects=True, timeout=30)
            except Exception:
                pass

    # ── Step F: 读取 /api/auth/session ──
    log(f"[Team][{tag}] Step F: 读取 session")
    try:
        resp_s = session.get(
            f"{CHATGPT_BASE}/api/auth/session",
            headers={"Accept": "application/json", "Referer": f"{CHATGPT_BASE}/",
                     "User-Agent": bp.user_agent},
            timeout=20,
        )
        if resp_s.status_code != 200:
            log(f"[Team][{tag}] session 请求失败: {resp_s.status_code}")
            return "", ""

        sdata = resp_s.json()
        access_token = str(sdata.get("accessToken") or "")
        acct = sdata.get("account") or {}
        acct_uuid = str(acct.get("id") or "")
        org_id = str(acct.get("organizationId") or "")
        primary_id = acct_uuid or org_id

        if not primary_id and access_token:
            payload = decode_jwt_payload(access_token)
            auth_info = payload.get("https://api.openai.com/auth", {})
            if isinstance(auth_info, dict):
                primary_id = str(
                    auth_info.get("organization_id")
                    or auth_info.get("chatgpt_account_id")
                    or ""
                )

        if access_token and primary_id:
            log(f"[Team][{tag}] 登录成功 | account_id={primary_id}")
            return access_token, primary_id

        log(f"[Team][{tag}] session 不完整")
        return "", ""
    except Exception as e:
        log(f"[Team][{tag}] session 异常: {e}")
        return "", ""


def _extract_workspace_id(session) -> str | None:
    """从 oai-client-auth-session cookie 中提取 workspace_id。"""
    import base64
    jar = getattr(session.cookies, "jar", None)
    cookies = list(jar) if jar else []
    for c in cookies:
        if getattr(c, "name", "") == "oai-client-auth-session":
            val = getattr(c, "value", "")
            part = val.split(".")[0] if "." in val else val
            pad = 4 - len(part) % 4
            if pad != 4:
                part += "=" * pad
            try:
                raw = base64.urlsafe_b64decode(part)
                d = json.loads(raw)
                ws_list = d.get("workspaces", [])
                if ws_list and isinstance(ws_list[0], dict):
                    return ws_list[0].get("id")
            except Exception:
                pass
    return None


# ---------------------------------------------------------------------------
# 邀请 API
# ---------------------------------------------------------------------------


def invite_to_team(
    email: str,
    mother: TeamMother,
    mail_adapter: EmailAdapter | None = None,
    proxy: str | None = None,
    print_fn=None,
) -> bool:
    """POST /backend-api/accounts/{account_id}/invites，401 时自动刷新重试。"""
    log = print_fn or (lambda msg: None)
    tag = mother.name or mother.email

    for attempt in range(2):
        if not mother.account_id or not mother.auth_token:
            log(f"[Team][{tag}] 母号未登录，执行登录...")
            access_token, account_id = chatgpt_login(
                mother, mail_adapter=mail_adapter, proxy=proxy, print_fn=print_fn,
            )
            if not access_token:
                log(f"[Team][{tag}] 母号登录失败")
                return False
            mother.auth_token = f"Bearer {access_token}"
            mother.account_id = account_id

        invite_url = f"{CHATGPT_BASE}/backend-api/accounts/{mother.account_id}/invites"
        headers = {
            "Accept": "*/*",
            "Accept-Language": "en-US,en;q=0.9",
            "Authorization": mother.auth_token,
            "chatgpt-account-id": mother.account_id,
            "Content-Type": "application/json",
            "Origin": CHATGPT_BASE,
            "Referer": f"{CHATGPT_BASE}/",
        }
        payload = {
            "email_addresses": [email],
            "role": "standard-user",
            "resend_emails": True,
        }

        session, _ = _create_team_session(proxy)
        try:
            resp = session.post(invite_url, headers=headers, json=payload, timeout=15)
            if resp.status_code == 200:
                result = resp.json()
                if result.get("account_invites"):
                    log(f"[Team][{tag}] 邀请成功: {email}")
                    return True
                if result.get("errored_emails"):
                    log(f"[Team][{tag}] 邀请出错: {result['errored_emails']}")
                    return False
                log(f"[Team][{tag}] 邀请响应异常: {result}")
                return False
            elif resp.status_code == 401 and attempt == 0:
                log(f"[Team][{tag}] Token 过期，刷新重试...")
                mother.auth_token = ""
                mother.account_id = ""
                continue
            else:
                log(f"[Team][{tag}] 邀请失败: {resp.status_code}")
                return False
        except Exception as e:
            log(f"[Team][{tag}] 邀请异常: {e}")
            return False

    return False


# ---------------------------------------------------------------------------
# InviteTracker — 线程安全的邀请追踪器
# ---------------------------------------------------------------------------


class InviteTracker:
    """线程安全的 JSON 邀请追踪器。"""

    def __init__(self, tracker_file: str, mothers: list[TeamMother]):
        self._path = Path(tracker_file)
        self._mothers = {m.email: m for m in mothers}
        self._lock = threading.Lock()
        self._data: dict[str, list[str]] = self._load()

    def _load(self) -> dict[str, list[str]]:
        if self._path.exists():
            try:
                raw = json.loads(self._path.read_text("utf-8"))
                teams = raw.get("teams", {})
                if isinstance(teams, dict):
                    return teams
            except Exception:
                pass
        return {email: [] for email in self._mothers}

    def _save(self):
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_text(
            json.dumps({"teams": self._data}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def get_available_mother(self) -> TeamMother | None:
        """返回第一个还有名额的母号，无则返回 None。"""
        with self._lock:
            for email, mother in self._mothers.items():
                invited = self._data.get(email, [])
                if len(invited) < mother.max_invites:
                    return mother
        return None

    def is_already_invited(self, child_email: str) -> bool:
        with self._lock:
            for emails in self._data.values():
                if child_email in emails:
                    return True
        return False

    def mark_invited(self, mother_email: str, child_email: str):
        with self._lock:
            self._data.setdefault(mother_email, []).append(child_email)
            self._save()

    def rollback(self, mother_email: str, child_email: str):
        with self._lock:
            lst = self._data.get(mother_email, [])
            if child_email in lst:
                lst.remove(child_email)
                self._save()

    def summary(self) -> dict[str, str]:
        """返回 {母号email: "已邀请/上限"} 摘要。"""
        with self._lock:
            return {
                email: f"{len(self._data.get(email, []))}/{self._mothers[email].max_invites}"
                for email in self._mothers
            }


# ---------------------------------------------------------------------------
# 对外接口 — auto_invite
# ---------------------------------------------------------------------------


def auto_invite(
    email: str,
    config: TeamConfig,
    tracker: InviteTracker,
    mail_adapter: EmailAdapter | None = None,
    proxy: str | None = None,
    print_fn=None,
) -> bool:
    """注册成功后调用，自动选择车头并发送邀请。"""
    log = print_fn or (lambda msg: None)

    if tracker.is_already_invited(email):
        log(f"[Team] {email} 已被邀请，跳过")
        return False

    mother = tracker.get_available_mother()
    if not mother:
        log("[Team] 所有车头已满，无可用名额")
        return False

    # 先记录，失败再回滚
    tracker.mark_invited(mother.email, email)

    ok = invite_to_team(
        email, mother,
        mail_adapter=mail_adapter,
        proxy=proxy,
        print_fn=print_fn,
    )

    if not ok:
        tracker.rollback(mother.email, email)
        log(f"[Team] 邀请失败已回滚: {email}")
    else:
        summary = tracker.summary()
        for m_email, status in summary.items():
            log(f"[Team] 车头 {m_email}: {status}")

    return ok
