from pathlib import Path

DOCS = {
    "plans": "AcmeCloud offers three plans: Starter, Pro and Enterprise. Starter costs 5 dollars a month and includes 5 GB of storage and email support. Pro costs 20 dollars a month and includes 100 GB of storage and chat support. Enterprise pricing is custom and includes a dedicated account manager and a 99.9 percent uptime guarantee.",
    "refunds": "Refunds are available within 14 days of purchase. To request one, email billing@acmecloud.example with your order number. Refunds are issued to the original payment method within 5 to 7 business days. Annual plans are refunded in full during the first 14 days and are not refundable after that.",
    "security": "All data stored on AcmeCloud is encrypted at rest with AES-256 and in transit with TLS 1.3. Servers are hosted in Mumbai and Frankfurt. Two-factor authentication is available on every plan. Security audits are performed every year by an independent firm and the reports are available to Enterprise customers.",
    "troubleshooting": "If you see error 504 gateway timeout, wait one minute and retry, because the server may be restarting. Error 429 means you have sent too many requests and must slow down. If uploads fail, check that the file is smaller than 2 GB. For any other problem contact support through the chat widget.",
    "account": "To reset your password, click Forgot password on the login page and follow the email link. To change your email address, open Settings and choose Profile. To delete your account, contact support; deletion removes all stored files after 30 days.",
}

folder = Path("data/source_docs")
folder.mkdir(parents=True, exist_ok=True)
for name, text in DOCS.items():
    (folder / f"{name}.txt").write_text(text, encoding="utf-8")
print("wrote", len(DOCS), "files")