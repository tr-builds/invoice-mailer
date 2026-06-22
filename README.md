# invoice-mailer

請求書PDFを **Gmail API** でクライアントに添付送信するスクリプト。

- 宛先・本文は `MAIL_TARGETS`（**同梱は架空サンプル**）
- Gmail API の OAuth 認証情報 `credentials.json` は**リポジトリに含めない**（各自で取得）。初回認証で `token.pickle` を生成（非コミット）

```bash
pip install -r requirements.txt
# credentials.json を配置し、generated/ に請求書PDFを置いてから:
python3 send_invoice_mail.py 2026 4
```

> 顧客の実メール・認証情報は含みません。`credentials.json`/`token.pickle` は `.gitignore` 済み。
