#!/usr/bin/env python3
"""
請求書メール送信スクリプト（Gmail API）

使い方: python3 send_invoice_mail.py 2026 4
  → 指定年月の請求書PDFを、対象クライアントにメール送信する。

前提:
  - Google Cloud で Gmail API を有効化し、OAuth クライアントの認証情報を
    credentials.json としてこのスクリプトと同じ場所に置く（リポジトリには含めない）。
  - 初回実行時にブラウザ認証が走り、token.pickle が生成される（これも非コミット）。
  - 送信する請求書PDFは generated/ に置く。

※ 下の MAIL_TARGETS はすべて架空のサンプル。実運用では自分の宛先に置き換える。
"""

import sys
import os
import base64
import pickle
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication

from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CREDENTIALS_FILE = os.path.join(SCRIPT_DIR, "credentials.json")
TOKEN_FILE = os.path.join(SCRIPT_DIR, "token.pickle")
GENERATED_DIR = os.path.join(SCRIPT_DIR, "generated")

SCOPES = ["https://www.googleapis.com/auth/gmail.send"]

# 送信元の表示名（自分の名前に置き換える）
SENDER_NAME = "（送信者名）"

# メール送信対象クライアントの設定（すべて架空のサンプル）
MAIL_TARGETS = {
    "サンプル商事株式会社": {
        "to": "billing@example.com",
        "cc": "accounting@example.com",
        "greeting": "ご担当者様",
        "body": (
            "お世話になっております。\n"
            "表題の件でご連絡いたしました。\n"
            "本メールに請求書を添付しておりますので、"
            "お手数ですが、ご確認いただけますと幸いです。\n"
            "引き続き、よろしくお願いいたします。\n"
            f"\n{SENDER_NAME}"
        ),
    },
    "デモ物産株式会社": {
        "to": "keiri@example.org",
        "cc": None,
        "greeting": "ご担当者様",
        "body": (
            "いつもお世話になっております。\n"
            "表題の件でご連絡いたしました。\n"
            "お手数ですが、ご確認いただけますと幸いです。\n"
            f"\n{SENDER_NAME}"
        ),
    },
}


def get_gmail_service():
    """Gmail APIサービスを取得（初回はブラウザ認証）"""
    creds = None
    if os.path.exists(TOKEN_FILE):
        with open(TOKEN_FILE, "rb") as f:
            creds = pickle.load(f)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_FILE, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(TOKEN_FILE, "wb") as f:
            pickle.dump(creds, f)

    return build("gmail", "v1", credentials=creds)


def create_message(to, cc, subject, body_text, pdf_path):
    """添付ファイル付きメールを作成"""
    msg = MIMEMultipart()
    msg["To"] = to
    if cc:
        msg["Cc"] = cc
    msg["Subject"] = subject
    msg.attach(MIMEText(body_text, "plain", "utf-8"))

    with open(pdf_path, "rb") as f:
        attachment = MIMEApplication(f.read(), _subtype="pdf")
        attachment.add_header(
            "Content-Disposition",
            "attachment",
            filename=os.path.basename(pdf_path),
        )
        msg.attach(attachment)

    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode("utf-8")
    return {"raw": raw}


def send_invoice_email(service, client_name, year, month):
    """1クライアント分の請求書メールを送信"""
    target = MAIL_TARGETS.get(client_name)
    if not target:
        return None

    pdf_name = f"請求書_{client_name}_{year}年{month}月.pdf"
    pdf_path = os.path.join(GENERATED_DIR, pdf_name)

    if not os.path.exists(pdf_path):
        raise FileNotFoundError(f"PDFが見つかりません: {pdf_name}")

    subject = f"{month}月分の請求書をお送りいたします（{SENDER_NAME}）"
    body = f"{target['greeting']}\n\n{target['body']}"

    message = create_message(target["to"], target["cc"], subject, body, pdf_path)
    result = service.users().messages().send(userId="me", body=message).execute()
    return result


def main():
    if len(sys.argv) != 3:
        print("使い方: python3 send_invoice_mail.py <年> <月>")
        print("例:     python3 send_invoice_mail.py 2026 4")
        sys.exit(1)

    year = int(sys.argv[1])
    month = int(sys.argv[2])

    print(f"=== {year}年{month}月分 請求書メール送信 ===\n")

    print("Gmail認証中...")
    service = get_gmail_service()
    print("認証OK\n")

    for client_name in MAIL_TARGETS:
        try:
            result = send_invoice_email(service, client_name, year, month)
            if result:
                print(f"  ✔ {client_name} → {MAIL_TARGETS[client_name]['to']} 送信完了")
        except Exception as e:
            print(f"  ✘ {client_name}: {e}")

    print("\n送信完了")


if __name__ == "__main__":
    main()
