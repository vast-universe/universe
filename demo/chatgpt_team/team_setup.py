#!/usr/bin/env python3
"""team_setup.py — 一键 Team 组建：注册母号 → 浏览器绑卡 → 批量注册子号 → 自动邀请。

用法:
    python team_setup.py --children 3

流程:
    1. 用 Mail.tm 注册一个母号（协议注册）
    2. Playwright 打开 Chrome，自动登录母号，跳转到 billing 页面
    3. 你手动填写信用卡信息并提交
    4. 终端确认绑卡完成后，批量注册子号并自动邀请到母号 Team
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

# 确保项目在 path 中
sys.path.insert(0, str(Path(__file__).resolve().parent))

from chatgpt_team.config.model import (
    EmailConfig,
    MailTmConfig,
    OAuthConfig,
    RegConfig,
    RegisterConfig,
    TeamConfig,
    TeamMother,
)
from chatgpt_team.core.batch import run_batch
from chatgpt_team.core.register import ChatGPTRegister
from chatgpt_team.core.utils import generate_password, random_birthdate, random_name

def register_mother_account(proxy: str | None = None) -> dict:
    """协议注册一个母号，返回 {email, password, email_pwd, mail_token}。"""
    config = RegisterConfig(
        email=EmailConfig(provider="mailtm", mailtm=MailTmConfig()),
        registration=RegConfig(total_accounts=1, workers=1, proxy=proxy or ""),
        oauth=OAuthConfig(enabled=False),
    )

    import threading
    reg = ChatGPTRegister(
        config=config,
        proxy=proxy,
        tag="母号",
        print_lock=threading.Lock(),
        file_lock=threading.Lock(),
    )

    print("\n" + "=" * 60)
    print("  Step 1: 注册母号")
    print("=" * 60)

    print("[母号] 创建临时邮箱...")
    email, email_pwd, mail_token = reg.create_temp_email()
    print(f"[母号] 邮箱: {email}")

    password = generate_password()
    name = random_name()
    birthdate = random_birthdate()
    print(f"[母号] 密码: {password}")
    print(f"[母号] 姓名: {name} | 生日: {birthdate}")

    reg.run_register(email, password, name, birthdate, mail_token)
    print(f"[母号] 注册成功: {email}")

    return {
        "email": email,
        "password": password,
        "email_pwd": email_pwd,
        "mail_token": mail_token,
    }


def open_browser_for_bindcard(email: str, password: str, mail_token: str = "") -> bool:
    """打开浏览器到 ChatGPT 登录页，显示账号密码让用户手动登录并绑卡。"""
    from playwright.sync_api import sync_playwright

    print("\n" + "=" * 60)
    print("  Step 2: 浏览器绑卡")
    print("=" * 60)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, args=["--start-maximized"])
        context = browser.new_context(no_viewport=True)
        page = context.new_page()

        # 直接打开登录页
        page.goto("https://chatgpt.com/auth/login", wait_until="networkidle", timeout=30000)

        print()
        print("=" * 60)
        print("  浏览器已打开，请手动操作：")
        print()
        print(f"    1. 登录账号:")
        print(f"       邮箱: {email}")
        print(f"       密码: {password}")
        print()
        print(f"    2. 登录后点击左下角头像 → Settings → Billing")
        print(f"    3. 添加信用卡完成绑卡")
        print()
        print("  完成后回到终端按 Enter 继续注册子号...")
        print("=" * 60)

        input("\n>>> 按 Enter 确认绑卡已完成...")
        browser.close()

    return True


def run_children_batch(
    mother_email: str,
    mother_password: str,
    mother_mail_token: str,
    children_count: int,
    workers: int = 3,
    proxy: str | None = None,
):
    """批量注册子号并自动邀请到母号 Team。"""
    print("\n" + "=" * 60)
    print(f"  Step 3: 批量注册 {children_count} 个子号")
    print("=" * 60)

    mother = TeamMother(
        name="母号",
        email=mother_email,
        password=mother_password,
        mail_token=mother_mail_token,
        max_invites=children_count + 5,  # 留余量
    )

    config = RegisterConfig(
        email=EmailConfig(provider="mailtm", mailtm=MailTmConfig()),
        registration=RegConfig(
            total_accounts=children_count,
            workers=min(workers, children_count),
            proxy=proxy or "",
        ),
        oauth=OAuthConfig(enabled=True, required=True),
        team=TeamConfig(
            enabled=True,
            required=False,
            mothers=[mother],
        ),
    )

    run_batch(config)


def main():
    parser = argparse.ArgumentParser(
        description="一键 Team 组建：注册母号 → 绑卡 → 批量注册子号 → 自动邀请",
    )
    parser.add_argument("--children", type=int, default=3, help="子号数量（默认 3）")
    parser.add_argument("--workers", type=int, default=3, help="并发数（默认 3）")
    parser.add_argument("--proxy", type=str, default="", help="代理地址")
    parser.add_argument(
        "--mother-email", type=str, default="",
        help="跳过母号注册，直接用已有母号（需同时提供 --mother-password）",
    )
    parser.add_argument("--mother-password", type=str, default="")
    parser.add_argument(
        "--skip-bindcard", action="store_true",
        help="跳过绑卡步骤（母号已绑卡时使用）",
    )
    args = parser.parse_args()

    proxy = args.proxy or None

    # Step 1: 注册或使用已有母号
    if args.mother_email and args.mother_password:
        mother = {
            "email": args.mother_email,
            "password": args.mother_password,
            "email_pwd": "",
            "mail_token": "",
        }
        print(f"[母号] 使用已有母号: {args.mother_email}")
    else:
        mother = register_mother_account(proxy=proxy)

    # 保存母号信息
    mother_file = Path("mother_account.json")
    mother_file.write_text(json.dumps(mother, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[母号] 信息已保存到 {mother_file}")

    # Step 2: 浏览器绑卡
    if not args.skip_bindcard:
        ok = open_browser_for_bindcard(mother["email"], mother["password"], mother.get("mail_token", ""))
        if not ok:
            print("[绑卡] 绑卡流程异常，退出")
            return 1

    # Step 3: 批量注册子号
    run_children_batch(
        mother_email=mother["email"],
        mother_password=mother["password"],
        mother_mail_token=mother.get("mail_token", ""),
        children_count=args.children,
        workers=args.workers,
        proxy=proxy,
    )

    print("\n" + "=" * 60)
    print("  Team 组建完成!")
    print(f"  母号: {mother['email']}")
    print(f"  子号数量: {args.children}")
    print("=" * 60)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
