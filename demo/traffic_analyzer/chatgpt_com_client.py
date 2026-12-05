"""
自动生成 — chatgpt.com 协议脚本
=============================================
基于 HAR 流量分析自动生成
特性:
  - 请求间数据依赖自动提取与注入
  - 疑似签名/加密参数已标记 TODO
  - Cookie 链自动管理 (session 处理)
"""

# ─── JS 加密算法提示 (来自 HAR 中 JS 文件扫描) ───
# [PoW/Challenge] 04a8820c-lo4n4s9vrwi6o69m.js:1 → opView":"桌面视图","cot.listView":"活动","cot.proofofwork.tombstone":"已使用浏览器","cot.sto
# [Base64编码] 4813494d-oi34phuno24zfb6v.js:2 → nction Bne(e){return decodeURIComponent(atob(e).replace(/(.)/g,(t,n)=>{let r=n.c
# [FNV哈希] 4813494d-oi34phuno24zfb6v.js:2 → st Uoe="~oai~s1~";function Goe(e){let t=2166136261;for(let n=0,r=e.length;n<r;n+
# [WebCrypto] 4813494d-oi34phuno24zfb6v.js:2 → calStorage.getItem(Nv);return e==null?e:crypto.subtle.importKey("jwk",JSON.parse
# [SHA-256/SHA-1] 1a7ebd5f-osvup1ov991cr2hy.js:2 → ().encode(t);return await crypto.subtle.digest("SHA-256",n).then(s=>Array.from(n

from curl_cffi import requests as curl_requests
import json
import uuid


class ChatgptClient:
    """协议客户端 — chatgpt.com"""

    def __init__(self, proxy=None):
        self.session = curl_requests.Session(impersonate="chrome131")
        if proxy:
            self.session.proxies = {"https": proxy, "http": proxy}
        self.device_id = str(uuid.uuid4())

        # 前向依赖预声明
        # TODO: self.stable_id 在步骤 3 使用，但在步骤 6 才提取
        self.stable_id = self.device_id

    def step_0_visit_homepage(self):
        """GET chatgpt.com/"""
        # Cookie 设置: __Host-next-auth.csrf-token, __Secure-next-auth.callback-url, oai-chat-web-route, oai-did, __cf_bm, __cflb, _cfuvid (session 自动管理)
        headers = {
            "priority": "u=0, i",
            "sec-fetch-user": "?1",
            "upgrade-insecure-requests": "1",
        }
        resp = self.session.get("https://chatgpt.com/", headers=headers)
        print(f'[0] {resp.status_code} GET /')
        return resp

    def step_1_get_auth_providers(self):
        """GET chatgpt.com/api/auth/providers"""
        # Cookie 设置: cf_clearance (session 自动管理)
        headers = {
            "priority": "u=1, i",
            "referer": "https://chatgpt.com/",
        }
        resp = self.session.get("https://chatgpt.com/api/auth/providers", headers=headers)
        print(f'[1] {resp.status_code} GET /api/auth/providers')
        # 提取: callback_url → 用于步骤 4
        try:
            self.callback_url = resp.json()["openai"]["callbackUrl"]
        except (KeyError, TypeError, json.JSONDecodeError):
            self.callback_url = ""
            print(f"[!] 提取 callback_url 失败")
        return resp

    def step_2_get_auth_csrf(self):
        """GET chatgpt.com/api/auth/csrf"""
        headers = {
            "priority": "u=1, i",
            "referer": "https://chatgpt.com/",
        }
        resp = self.session.get("https://chatgpt.com/api/auth/csrf", headers=headers)
        print(f'[2] {resp.status_code} GET /api/auth/csrf')
        # 提取: csrf_token → 用于步骤 3
        try:
            self.csrf_token = resp.json()["csrfToken"]
        except (KeyError, TypeError, json.JSONDecodeError):
            self.csrf_token = ""
            print(f"[!] 提取 csrf_token 失败")
        return resp

    def step_3_signin_openai(self):
        """POST chatgpt.com/api/auth/signin/openai"""
        # Cookie 设置: __Secure-next-auth.state (session 自动管理)
        headers = {
            "origin": "https://chatgpt.com",
            "priority": "u=1, i",
            "referer": "https://chatgpt.com/",
        }
        resp = self.session.post(
            "https://chatgpt.com/api/auth/signin/openai?prompt=login&ext-oai-did=4c5f7bfc-94f5-44b2-a8f8-ca7523e1696f&auth_session_logging_id=14c1ccf0-3534-488b-b960-598db08add9c&ext-passkey-client-capabilities=1111&screen_hint=login_or_signup&login_hint=1157287320%40qq.com",
            headers=headers,
            json={
                "callbackUrl": "https%3A%2F%2Fchatgpt.com%2F",
                "csrfToken": self.csrf_token,
                "json": "true",
            },
        )
        print(f'[3] {resp.status_code} POST /api/auth/signin/openai')
        return resp

    def step_4_get_accounts_authorize(self):
        """GET auth.openai.com/api/accounts/authorize"""
        # Cookie 设置: oai-sc, oai-login-csrf_dev_3772291445, rg_context, iss_context, auth_provider, login_session, hydra_redirect, oai-client-auth-session, unified_session_manifest, auth-session-minimized (session 自动管理)
        headers = {
            "priority": "u=0, i",
            "referer": "https://chatgpt.com/",
            "sec-fetch-user": "?1",
            "upgrade-insecure-requests": "1",
        }
        resp = self.session.get("https://auth.openai.com/api/accounts/authorize?client_id=app_X8zY6vW2pQ9tR3dE7nK1jL5gH&scope=openid%20email%20profile%20offline_access%20model.request%20model.read%20organization.read%20organization.write&response_type=code&redirect_uri=https%3A%2F%2Fchatgpt.com%2Fapi%2Fauth%2Fcallback%2Fopenai&audience=https%3A%2F%2Fapi.openai.com%2Fv1&device_id=4c5f7bfc-94f5-44b2-a8f8-ca7523e1696f&prompt=login&ext-oai-did=4c5f7bfc-94f5-44b2-a8f8-ca7523e1696f&auth_session_logging_id=14c1ccf0-3534-488b-b960-598db08add9c&ext-passkey-client-capabilities=1111&screen_hint=login_or_signup&login_hint=1157287320%40qq.com&state=5rRs1JeAtvy7WoWIrcd2Sce7IDSuipUML3KLFNbLvxM", headers=headers)
        print(f'[4] {resp.status_code} GET /api/accounts/authorize')
        return resp

    def step_5_get_create_account_password(self):
        """GET auth.openai.com/create-account/password"""
        headers = {
            "priority": "u=0, i",
            "referer": "https://chatgpt.com/",
            "sec-fetch-user": "?1",
            "upgrade-insecure-requests": "1",
        }
        resp = self.session.get("https://auth.openai.com/create-account/password", headers=headers)
        print(f'[5] {resp.status_code} GET /create-account/password')
        return resp

    def step_6_initialize(self):
        """POST featureassets.org/v1/initialize"""
        # Cookie 设置: GCLB (session 自动管理)
        headers = {
            "origin": "https://auth.openai.com",
            "priority": "u=1, i",
            "referer": "https://auth.openai.com/",
        }
        # TODO: body. 疑似 base64，可能需要动态计算
        resp = self.session.post(
            "https://featureassets.org/v1/initialize?k=client-tN5GMyzpIPKXd3KNv7ANIfiqjRSvNNTTWbZdbdabF58&st=javascript-client&sv=3.16.1&t=1773592323046&sid=ea9e9c64-8e2a-4804-93a3-a011a250d130&se=1",
            headers=headers,
            json={
                "": "0XfsxWdupjIsJXVrNWYixGbhZmIsICMzEDZwUjMhFTMwEWLzE2M50CNwgDNtEmMlhTL0YzY5UWOhVmI6ICRJ52bpN3clNnIsIiZ2kjNxU2MyUzNhNWL4YGOh1iMiRDNtUjZ0kTLjZmY3YWNjRjI6ICRJVGbiFGdzJCLiQnbllGbj1CdwlmcjNXY2FmaiojIlBXeUtGZzJCLiEjL2EjLzIiOi42bpNnclZ1akNnI7pjIhRXYkFGdl10ZpNHdhR3ciwCbsVnb6ISb1N3ajVGaj9FbsVnZiwSZzxWYmpjIkVGdzVWdxVmUlNnbvB3clJ1chRHblRmIsIiMipGZiojIoNXYoJCL91nIu9Wa0NWdk9mcwJiOiIXZpRnI7pjI05WZt52bylmduV0ZpNHdhR3ciwSfiIWZ3JiOiUGc5R3X05WZpx2YiwiIjlDZkFGOwIGZ4kTNtAjN5IWLihDO00CNzUzMtAjZjNWMjRTMiojIkl0Zul2Zn9GTu9WazNXZThGd1FkIsIiI6IicvRXYul2ZpJ3biwiI0FGajJiOi0WduV2Xl1WYu9FcwFmIsICSnVDTqFzSudTRkNjU0lTUwJzV2ZTW6hDWfBHchJiOiQWafRnbllGbjJye6ISbvR3c1NmIs0nImZTO2ETZzITN3E2YtgjZ4EWLyIGN00SNmRTOtMmZidjZ1MGNiojIElUZsJWY0NnIsIiZ2kjNxU2MyUzNhNWL4YGOh1iMiRDNtUjZ0kTLjZmY3YWNjRjI6ICZJV2YpZXZEJCLiYmN5YTMlNjM1cTYj1COmhTYtIjY0QTL1YGN50yYmJ2NmVzY0IiOiQUSll2av92QzV3btlnbv5WQiV2VisnOiMHRJ12b0NXdjJCLiYzMuczM18SayFmZhNFIw4CMuAjLxMTMvUWbvJHaDBSKvt2YldEIltWasBCLM1EVItEKgYzMuczM18CdptkYldVZsBHcBBSK38VNx8FMxACWgM1TgMWYNBCblRnbJByOoN3b05WajFWToACMuUzLhxGbpp3bNJiOiQnbldWQyV2c1JCLiEWZiJDN1QDN2MmN5UTNxMTZ1EWO5MjM3czYjRjYwUDZiR2YkVjZ0kjI6Iibvl2cyVmVwBXYiwiIONULopnI6ISZsF2YvxmI7pjIyV2c1Jye",
            },
        )
        print(f'[6] {resp.status_code} POST /v1/initialize')
        # 提取: stable_id → 用于步骤 3, 4
        try:
            self.stable_id = resp.json()["evaluated_keys"]["customIDs"]["stableID"]
        except (KeyError, TypeError, json.JSONDecodeError):
            self.stable_id = ""
            print(f"[!] 提取 stable_id 失败")
        return resp

    # ─── 以下步骤在 HAR 中未捕获，需要手动补充 ───

    # def step_7_callback(self):
    #     """TODO: callback (OAuth 回调)"""
    #     pass

    # def step_8_otp_verify(self):
    #     """TODO: otp_verify (验证码验证)"""
    #     pass

    def run(self):
        """执行完整流程"""
        self.step_0_visit_homepage()
        self.step_1_get_auth_providers()
        self.step_2_get_auth_csrf()
        self.step_3_signin_openai()
        self.step_4_get_accounts_authorize()
        self.step_5_get_create_account_password()
        self.step_6_initialize()
        # TODO: callback (OAuth 回调)
        # TODO: otp_verify (验证码验证)
        print("\n[+] 全部完成")


# Auth 流程类型: oauth2

if __name__ == "__main__":
    client = ChatgptClient()
    # client = ChatgptClient(proxy="http://127.0.0.1:7890")
    client.run()