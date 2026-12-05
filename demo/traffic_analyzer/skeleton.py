"""
自动生成的智能骨架代码 — 基于 HAR 流量分析
=============================================
特性:
  - 请求间数据依赖自动提取与注入
  - 疑似签名/加密参数已标记 TODO
  - Cookie 链自动管理 (session 处理)
  - 需要手动处理的部分已用 TODO 标注
"""

from curl_cffi import requests as curl_requests
import json
import uuid


# ─── 会话初始化 ───
session = curl_requests.Session(impersonate="chrome131")
device_id = str(uuid.uuid4())

# ─── 前向依赖: 以下变量在提取前就被使用，需要调整请求顺序 ───
# TODO: stable_id 在步骤 1 使用，但在步骤 20 才提取
#       建议: 将步骤 20 的提取逻辑移到步骤 1 之前
stable_id = device_id  # 临时值，需要先执行步骤 20 获取

# ══════════════════════════════════════════════════
# 步骤 0: GET chatgpt.com/
# ══════════════════════════════════════════════════
# Cookie 设置: __Host-next-auth.csrf-token, __Secure-next-auth.callback-url, oai-chat-web-route, oai-did, __cf_bm, __cflb, _cfuvid (session 自动管理)
headers = {
    "priority": "u=0, i",
    "sec-fetch-user": "?1",
    "upgrade-insecure-requests": "1",
}
resp_0 = session.get("https://chatgpt.com/", headers=headers)
print(f'[0] {resp_0.status_code} GET /')

# ══════════════════════════════════════════════════
# 步骤 1: GET chatgpt.com/backend-anon/accounts/check/v4-2023-04-27
# ══════════════════════════════════════════════════
headers = {
    "oai-client-build-number": "5298191",
    "oai-client-version": "prod-fde562d53dfdac6c97aa00416b6c30fe21b1b8ec",
    "oai-device-id": stable_id,
    "oai-language": "zh-CN",
    "priority": "u=1, i",
    "referer": "https://chatgpt.com/",
    "x-openai-target-path": "/backend-anon/accounts/check/v4-2023-04-27",
    "x-openai-target-route": "/backend-anon/accounts/check/{version}",
}
resp_1 = session.get("https://chatgpt.com/backend-anon/accounts/check/v4-2023-04-27?timezone_offset_min=-480", headers=headers)
print(f'[1] {resp_1.status_code} GET /backend-anon/accounts/check/v4-2023-04-27')

# ══════════════════════════════════════════════════
# 步骤 2: GET chatgpt.com/backend-anon/me
# ══════════════════════════════════════════════════
headers = {
    "oai-client-build-number": "5298191",
    "oai-client-version": "prod-fde562d53dfdac6c97aa00416b6c30fe21b1b8ec",
    "oai-device-id": stable_id,
    "oai-language": "zh-CN",
    "priority": "u=1, i",
    "referer": "https://chatgpt.com/",
    "x-openai-target-path": "/backend-anon/me",
}
resp_2 = session.get("https://chatgpt.com/backend-anon/me", headers=headers)
print(f'[2] {resp_2.status_code} GET /backend-anon/me')

# ══════════════════════════════════════════════════
# 步骤 3: POST chatgpt.com/backend-anon/sentinel/chat-requirements/prepare
# ══════════════════════════════════════════════════
# Cookie 设置: oai-sc (session 自动管理)
headers = {
    "oai-client-build-number": "5298191",
    "oai-client-version": "prod-fde562d53dfdac6c97aa00416b6c30fe21b1b8ec",
    "oai-device-id": stable_id,
    "oai-language": "zh-CN",
    "origin": "https://chatgpt.com",
    "priority": "u=1, i",
    "referer": "https://chatgpt.com/",
    "x-openai-target-path": "/backend-anon/sentinel/chat-requirements/prepare",
}
resp_3 = session.post("https://chatgpt.com/backend-anon/sentinel/chat-requirements/prepare", headers=headers)
print(f'[3] {resp_3.status_code} POST /backend-anon/sentinel/chat-requirements/prepare')

# ══════════════════════════════════════════════════
# 步骤 4: GET chatgpt.com/backend-anon/system_hints
# ══════════════════════════════════════════════════
headers = {
    "oai-client-build-number": "5298191",
    "oai-client-version": "prod-fde562d53dfdac6c97aa00416b6c30fe21b1b8ec",
    "oai-device-id": stable_id,
    "oai-language": "zh-CN",
    "priority": "u=1, i",
    "referer": "https://chatgpt.com/",
    "x-openai-target-path": "/backend-anon/system_hints",
}
resp_4 = session.get("https://chatgpt.com/backend-anon/system_hints?mode=basic", headers=headers)
print(f'[4] {resp_4.status_code} GET /backend-anon/system_hints')

# ══════════════════════════════════════════════════
# 步骤 5: GET chatgpt.com/backend-anon/system_hints
# ══════════════════════════════════════════════════
headers = {
    "oai-client-build-number": "5298191",
    "oai-client-version": "prod-fde562d53dfdac6c97aa00416b6c30fe21b1b8ec",
    "oai-device-id": stable_id,
    "oai-language": "zh-CN",
    "priority": "u=1, i",
    "referer": "https://chatgpt.com/",
    "x-openai-target-path": "/backend-anon/system_hints",
}
resp_5 = session.get("https://chatgpt.com/backend-anon/system_hints?mode=connectors", headers=headers)
print(f'[5] {resp_5.status_code} GET /backend-anon/system_hints')

# ══════════════════════════════════════════════════
# 步骤 6: GET chatgpt.com/backend-anon/models
# ══════════════════════════════════════════════════
headers = {
    "oai-client-build-number": "5298191",
    "oai-client-version": "prod-fde562d53dfdac6c97aa00416b6c30fe21b1b8ec",
    "oai-device-id": stable_id,
    "oai-language": "zh-CN",
    "priority": "u=1, i",
    "referer": "https://chatgpt.com/",
    "x-openai-target-path": "/backend-anon/models",
}
resp_6 = session.get("https://chatgpt.com/backend-anon/models?iim=false&is_gizmo=false", headers=headers)
print(f'[6] {resp_6.status_code} GET /backend-anon/models')

# ══════════════════════════════════════════════════
# 步骤 7: POST chatgpt.com/cdn-cgi/challenge-platform/h/g/jsd/oneshot/ea2d291c0fdc/0.8271438102270416:1773588666:AH0ZJ7TsQA9srsZLEDSZd-CwJp7RpU2t54GO-CRBNxM/9dccde85aa252b9f
# ══════════════════════════════════════════════════
# Cookie 设置: cf_clearance (session 自动管理)
headers = {
    "origin": "https://chatgpt.com",
    "priority": "u=1, i",
}
resp_7 = session.post(
    "https://chatgpt.com/cdn-cgi/challenge-platform/h/g/jsd/oneshot/ea2d291c0fdc/0.8271438102270416:1773588666:AH0ZJ7TsQA9srsZLEDSZd-CwJp7RpU2t54GO-CRBNxM/9dccde85aa252b9f",
    headers=headers,
    data="""W74Fv3plZsjhh89ZhpafRaqgRd4RYRtFm+yFZ8RCFD9Z59XtrIR6FW93+XRaR11R8IXMRIxZS5Rs9ZH9LtA4pDDtc4RczzRRsQRWP+CARaIFZJmjYkWCCRaVw0-hifOmRme-E8ZmKs41meDjxRjcW+yBtFFJ1ubombmjMRV4pWsv441-37dygRtypCRtXRpg3R-ypplP""",
)
print(f'[7] {resp_7.status_code} POST /cdn-cgi/challenge-platform/h/g/jsd/oneshot/ea2d291c0fdc/0.8271438102270416:1773588666:AH0ZJ7TsQA9srsZLEDSZd-CwJp7RpU2t54GO-CRBNxM/9dccde85aa252b9f')

# ══════════════════════════════════════════════════
# 步骤 8: POST chatgpt.com/backend-anon/conversation/init
# ══════════════════════════════════════════════════
headers = {
    "oai-client-build-number": "5298191",
    "oai-client-version": "prod-fde562d53dfdac6c97aa00416b6c30fe21b1b8ec",
    "oai-device-id": stable_id,
    "oai-language": "zh-CN",
    "origin": "https://chatgpt.com",
    "priority": "u=1, i",
    "referer": "https://chatgpt.com/",
    "x-openai-target-path": "/backend-anon/conversation/init",
}
resp_8 = session.post("https://chatgpt.com/backend-anon/conversation/init", headers=headers)
print(f'[8] {resp_8.status_code} POST /backend-anon/conversation/init')

# ══════════════════════════════════════════════════
# 步骤 9: GET chatgpt.com/backend-anon/settings/redeemed_free_trial_on_device
# ══════════════════════════════════════════════════
headers = {
    "oai-client-build-number": "5298191",
    "oai-client-version": "prod-fde562d53dfdac6c97aa00416b6c30fe21b1b8ec",
    "oai-device-id": stable_id,
    "oai-language": "zh-CN",
    "priority": "u=1, i",
    "referer": "https://chatgpt.com/",
    "x-openai-target-path": "/backend-anon/settings/redeemed_free_trial_on_device",
}
resp_9 = session.get("https://chatgpt.com/backend-anon/settings/redeemed_free_trial_on_device", headers=headers)
print(f'[9] {resp_9.status_code} GET /backend-anon/settings/redeemed_free_trial_on_device')

# ══════════════════════════════════════════════════
# 步骤 10: GET chatgpt.com/backend-anon/settings/voices
# ══════════════════════════════════════════════════
headers = {
    "oai-client-build-number": "5298191",
    "oai-client-version": "prod-fde562d53dfdac6c97aa00416b6c30fe21b1b8ec",
    "oai-device-id": stable_id,
    "oai-language": "zh-CN",
    "priority": "u=1, i",
    "referer": "https://chatgpt.com/",
    "x-openai-target-path": "/backend-anon/settings/voices",
}
resp_10 = session.get("https://chatgpt.com/backend-anon/settings/voices", headers=headers)
print(f'[10] {resp_10.status_code} GET /backend-anon/settings/voices')

# ══════════════════════════════════════════════════
# 步骤 11: GET chatgpt.com/backend-anon/accounts/passkey/challenge
# ══════════════════════════════════════════════════
headers = {
    "oai-client-build-number": "5298191",
    "oai-client-version": "prod-fde562d53dfdac6c97aa00416b6c30fe21b1b8ec",
    "oai-device-id": stable_id,
    "oai-language": "zh-CN",
    "priority": "u=1, i",
    "referer": "https://chatgpt.com/",
    "x-openai-target-path": "/backend-anon/accounts/passkey/challenge",
}
resp_11 = session.get("https://chatgpt.com/backend-anon/accounts/passkey/challenge", headers=headers)
print(f'[11] {resp_11.status_code} GET /backend-anon/accounts/passkey/challenge')

# ══════════════════════════════════════════════════
# 步骤 12: POST chatgpt.com/backend-anon/sentinel/chat-requirements/finalize
# ══════════════════════════════════════════════════
headers = {
    "oai-client-build-number": "5298191",
    "oai-client-version": "prod-fde562d53dfdac6c97aa00416b6c30fe21b1b8ec",
    "oai-device-id": stable_id,
    "oai-language": "zh-CN",
    "origin": "https://chatgpt.com",
    "priority": "u=1, i",
    "referer": "https://chatgpt.com/",
    "x-openai-target-path": "/backend-anon/sentinel/chat-requirements/finalize",
}
resp_12 = session.post("https://chatgpt.com/backend-anon/sentinel/chat-requirements/finalize", headers=headers)
print(f'[12] {resp_12.status_code} POST /backend-anon/sentinel/chat-requirements/finalize')

# ══════════════════════════════════════════════════
# 步骤 13: GET chatgpt.com/backend-anon/checkout_pricing_config/countries
# ══════════════════════════════════════════════════
headers = {
    "oai-client-build-number": "5298191",
    "oai-client-version": "prod-fde562d53dfdac6c97aa00416b6c30fe21b1b8ec",
    "oai-device-id": stable_id,
    "oai-language": "zh-CN",
    "priority": "u=1, i",
    "referer": "https://chatgpt.com/",
    "x-openai-target-path": "/backend-anon/checkout_pricing_config/countries",
}
resp_13 = session.get("https://chatgpt.com/backend-anon/checkout_pricing_config/countries", headers=headers)
print(f'[13] {resp_13.status_code} GET /backend-anon/checkout_pricing_config/countries')

# ══════════════════════════════════════════════════
# 步骤 14: GET chatgpt.com/backend-anon/checkout_pricing_config/configs/US
# ══════════════════════════════════════════════════
headers = {
    "oai-client-build-number": "5298191",
    "oai-client-version": "prod-fde562d53dfdac6c97aa00416b6c30fe21b1b8ec",
    "oai-device-id": stable_id,
    "oai-language": "zh-CN",
    "priority": "u=1, i",
    "referer": "https://chatgpt.com/",
    "x-openai-target-path": "/backend-anon/checkout_pricing_config/configs/US",
    "x-openai-target-route": "/backend-anon/checkout_pricing_config/configs/{country_code}",
}
resp_14 = session.get("https://chatgpt.com/backend-anon/checkout_pricing_config/configs/US", headers=headers)
print(f'[14] {resp_14.status_code} GET /backend-anon/checkout_pricing_config/configs/US')

# ══════════════════════════════════════════════════
# 步骤 15: GET chatgpt.com/api/auth/providers
# ══════════════════════════════════════════════════
headers = {
    "priority": "u=1, i",
    "referer": "https://chatgpt.com/",
}
resp_15 = session.get("https://chatgpt.com/api/auth/providers", headers=headers)
print(f'[15] {resp_15.status_code} GET /api/auth/providers')
# 提取: callback_url → 用于步骤 18
try:
    callback_url = resp_15.json()["openai"]["callbackUrl"]
except (KeyError, TypeError, json.JSONDecodeError):
    callback_url = ""
    print(f"[!] 提取 callback_url 失败")

# ══════════════════════════════════════════════════
# 步骤 16: GET chatgpt.com/api/auth/csrf
# ══════════════════════════════════════════════════
headers = {
    "priority": "u=1, i",
    "referer": "https://chatgpt.com/",
}
resp_16 = session.get("https://chatgpt.com/api/auth/csrf", headers=headers)
print(f'[16] {resp_16.status_code} GET /api/auth/csrf')
# 提取: csrf_token → 用于步骤 17
try:
    csrf_token = resp_16.json()["csrfToken"]
except (KeyError, TypeError, json.JSONDecodeError):
    csrf_token = ""
    print(f"[!] 提取 csrf_token 失败")

# ══════════════════════════════════════════════════
# 步骤 17: POST chatgpt.com/api/auth/signin/openai
# ══════════════════════════════════════════════════
# Cookie 设置: __Secure-next-auth.state (session 自动管理)
headers = {
    "origin": "https://chatgpt.com",
    "priority": "u=1, i",
    "referer": "https://chatgpt.com/",
}
resp_17 = session.post(
    "https://chatgpt.com/api/auth/signin/openai?prompt=login&ext-oai-did=3033caaf-66d6-45e9-9266-81d5e53f5eb8&auth_session_logging_id=b0c52954-67ab-4dc4-974b-833fe7cad0d7&ext-passkey-client-capabilities=1111&screen_hint=login_or_signup&login_hint=1157287320%40qq.com",
    headers=headers,
    json={
    "callbackUrl": "https%3A%2F%2Fchatgpt.com%2F",
    "csrfToken": csrf_token,
    "json": "true",
    },
)
print(f'[17] {resp_17.status_code} POST /api/auth/signin/openai')

# ══════════════════════════════════════════════════
# 步骤 18: GET auth.openai.com/api/accounts/authorize
# ══════════════════════════════════════════════════
# Cookie 设置: oai-login-csrf_dev_3772291445, rg_context, iss_context, auth_provider, login_session, hydra_redirect, oai-client-auth-session, unified_session_manifest, auth-session-minimized (session 自动管理)
headers = {
    "priority": "u=0, i",
    "referer": "https://chatgpt.com/",
    "sec-fetch-user": "?1",
    "upgrade-insecure-requests": "1",
}
resp_18 = session.get("https://auth.openai.com/api/accounts/authorize?client_id=app_X8zY6vW2pQ9tR3dE7nK1jL5gH&scope=openid%20email%20profile%20offline_access%20model.request%20model.read%20organization.read%20organization.write&response_type=code&redirect_uri=https%3A%2F%2Fchatgpt.com%2Fapi%2Fauth%2Fcallback%2Fopenai&audience=https%3A%2F%2Fapi.openai.com%2Fv1&device_id=3033caaf-66d6-45e9-9266-81d5e53f5eb8&prompt=login&ext-oai-did=3033caaf-66d6-45e9-9266-81d5e53f5eb8&auth_session_logging_id=b0c52954-67ab-4dc4-974b-833fe7cad0d7&ext-passkey-client-capabilities=1111&screen_hint=login_or_signup&login_hint=1157287320%40qq.com&state=um6nZelGzMC2MvTwL07t2B300lEFXHF-EmvyvpBpYVA", headers=headers)
print(f'[18] {resp_18.status_code} GET /api/accounts/authorize')

# ══════════════════════════════════════════════════
# 步骤 19: GET auth.openai.com/create-account/password
# ══════════════════════════════════════════════════
headers = {
    "priority": "u=0, i",
    "referer": "https://chatgpt.com/",
    "sec-fetch-user": "?1",
    "upgrade-insecure-requests": "1",
}
resp_19 = session.get("https://auth.openai.com/create-account/password", headers=headers)
print(f'[19] {resp_19.status_code} GET /create-account/password')

# ══════════════════════════════════════════════════
# 步骤 20: POST featureassets.org/v1/initialize
# ══════════════════════════════════════════════════
# Cookie 设置: GCLB (session 自动管理)
headers = {
    "origin": "https://auth.openai.com",
    "priority": "u=1, i",
    "referer": "https://auth.openai.com/",
}
# TODO: body. 疑似 base64，可能需要动态计算
resp_20 = session.post(
    "https://featureassets.org/v1/initialize?k=client-tN5GMyzpIPKXd3KNv7ANIfiqjRSvNNTTWbZdbdabF58&st=javascript-client&sv=3.16.1&t=1773591926132&sid=bb48fecf-c875-4052-b356-5cc0a55ba421&se=1",
    headers=headers,
    json={
    "": "0XfsxWdupjIsJXVrNWYixGbhZmIsISMyQTYiVTNhBzYjVTL2UzMi1iM1ADNtUzN4MWLmNWZmhDNiJmI6ICRJ52bpN3clNnIsICOiVWNmNTNlVDZxgTL2YjM50SOlVDNtYDZ2YTLmFWYjNzMwMjI6ICRJVGbiFGdzJCLiQnbllGbj1CdwlmcjNXY2FmaiojIlBXeUtGZzJCLiEjL2EjLzIiOi42bpNnclZ1akNnI7pjIhRXYkFGdl10ZpNHdhR3ciwCbsVnb6ISb1N3ajVGaj9FbsVnZiwSZzxWYmpjIkVGdzVWdxVmUlNnbvB3clJ1chRHblRmIsIiMipGZiojIoNXYoJCL91nIu9Wa0NWdk9mcwJiOiIXZpRnI7pjI05WZt52bylmduV0ZpNHdhR3ciwSfiIWZ3JiOiUGc5R3X05WZpx2YiwiI3QGMkF2Y3UmZzMDOtIGN3kTL0MGZ00iYhdjNtQTN5ITNjBjYiojIkl0Zul2Zn9GTu9WazNXZThGd1FkIsIiI6IicvRXYul2ZpJ3biwiI0FGajJiOi0WduV2Xl1WYu9FcwFmIsICSnVDTqFzSudTRkNjU0lTUwJzV2ZTW6hDWfBHchJiOiQWafRnbllGbjJye6ISbvR3c1NmIs0nI4IWZ1Y2M1UWNkFDOtYjNykTL5UWN00iNkZjNtYWYhN2MzAzMiojIElUZsJWY0NnIsICOiVWNmNTNlVDZxgTL2YjM50SOlVDNtYDZ2YTLmFWYjNzMwMjI6ICZJV2YpZXZEJCLigjYlVjZzUTZ1QWM40iN2ITOtkTZ1QTL2QmN20iZhF2YzMDMzIiOiQUSll2av92QzV3btlnbv5WQiV2VisnOiMHRJ12b0NXdjJCLiYzMuczM18SayFmZhNFIw4CMuAjLxMTMvUWbvJHaDBSKvt2YldEIltWasBCLM1EVItEKgYzMuczM18CdptkYldVZsBHcBBSK38VNx8FMxACWgM1TgMWYNBCblRnbJByOoN3b05WajFWToACMuUzLhxGbpp3bNJiOiQnbldWQyV2c1JCLiEWZiJDN1QDN2MmN5UTNxMTZ1EWO5MjM3czYjRjYwUDZiR2YkVjZ0kjI6Iibvl2cyVmVwBXYiwiIONULopnI6ISZsF2YvxmI7pjIyV2c1Jye",
    },
)
print(f'[20] {resp_20.status_code} POST /v1/initialize')
# 提取: stable_id → 用于步骤 1, 2, 3, 4, 5
try:
    stable_id = resp_20.json()["evaluated_keys"]["customIDs"]["stableID"]
except (KeyError, TypeError, json.JSONDecodeError):
    stable_id = ""
    print(f"[!] 提取 stable_id 失败")

# ══════════════════════════════════════════════════
# 步骤 21: POST auth.openai.com/cdn-cgi/challenge-platform/h/g/jsd/oneshot/ea2d291c0fdc/0.8271438102270416:1773588666:AH0ZJ7TsQA9srsZLEDSZd-CwJp7RpU2t54GO-CRBNxM/9dccdfb4ec36c64b
# ══════════════════════════════════════════════════
headers = {
    "origin": "https://auth.openai.com",
    "priority": "u=1, i",
}
resp_21 = session.post(
    "https://auth.openai.com/cdn-cgi/challenge-platform/h/g/jsd/oneshot/ea2d291c0fdc/0.8271438102270416:1773588666:AH0ZJ7TsQA9srsZLEDSZd-CwJp7RpU2t54GO-CRBNxM/9dccdfb4ec36c64b",
    headers=headers,
    data="""W74Fv3plZsjhh89ZhpafzpsRqRWZRWFp9paQ4RHFm9jYRPS--b5yJ9jq4r+RjF-IyRAlUFjaRQAxpoylDt+5+R-N+e+RZICyRp3FpORS-9pAs4Q7HrvtSa4pBKSOD2vB7FRXiU47yH7CX7SnMbRRWlxQosCZRrympl0MybdjFFmBxMXoQYD3iC4R0RtmRqyRtf4R1Rmm""",
)
print(f'[21] {resp_21.status_code} POST /cdn-cgi/challenge-platform/h/g/jsd/oneshot/ea2d291c0fdc/0.8271438102270416:1773588666:AH0ZJ7TsQA9srsZLEDSZd-CwJp7RpU2t54GO-CRBNxM/9dccdfb4ec36c64b')

print("\n[+] 全部完成")
