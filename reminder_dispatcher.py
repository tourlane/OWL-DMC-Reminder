import os
import time
import json
import base64
import pickle
import pandas as pd
from email.mime.text import MIMEText
from dotenv import load_dotenv
from googleapiclient.discovery import build
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow

# === CONFIG ===
CLIENT_SECRET_FILE = 'client_secret.json'
TOKEN_FILE = 'gmail_token.pkl'
MERGED_CSV = 'merged_reminder_suppliers - dummy.csv'
REMINDER_TEMPLATE_FILE = 'reminder_template.txt'
REMINDER_SUBJECT_PREFIX = "Gentle Reminder: Q3 2025 Rates"
APPROVAL_STORE_FILE = 'approved_suppliers.json'
REMINDER_LOG_FILE = 'reminder_log.json'
USER_EMAIL = 'negar.sakhipoor@tourlane.com'

# === UTILS ===
def load_json(path):
    return json.load(open(path)) if os.path.exists(path) else {}

def save_json(path, data):
    with open(path, 'w') as f:
        json.dump(data, f, indent=2)

def get_gmail_service():
    SCOPES = ['https://www.googleapis.com/auth/gmail.send']
    creds = None
    if os.path.exists(TOKEN_FILE):
        with open(TOKEN_FILE, 'rb') as token:
            creds = pickle.load(token)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(CLIENT_SECRET_FILE, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(TOKEN_FILE, 'wb') as token:
            pickle.dump(creds, token)
    return build('gmail', 'v1', credentials=creds)

def create_email(to, subject, body):
    msg = MIMEText(body)
    msg['to'] = to
    msg['from'] = USER_EMAIL
    msg['subject'] = subject
    return {'raw': base64.urlsafe_b64encode(msg.as_bytes()).decode()}

def send_message(service, message):
    return service.users().messages().send(userId='me', body=message).execute()

def clean_supplier_name(name):
    return name.strip().split(" (")[0]

# === MAIN LOOP ===
def main():
    gmail_service = get_gmail_service()
    reminder_template = open(REMINDER_TEMPLATE_FILE, 'r', encoding='utf-8').read()

    while True:
        print("🔁 Checking for approved suppliers...")
        df = pd.read_csv(MERGED_CSV)
        df.columns = df.columns.str.strip()
        df = df[df['Email'].notna()]

        approvals = load_json(APPROVAL_STORE_FILE)
        log = load_json(REMINDER_LOG_FILE)

        for _, row in df.iterrows():
            supplier_name = clean_supplier_name(row['Supplier Name'])
            supplier_email = row['Email']

            # Skip if not approved
            if not approvals.get(supplier_name, {}).get('approved'):
                continue

            # Skip if already reminded
            if log.get(supplier_name) == 'sent':
                continue

            body = reminder_template.format(supplier_name=supplier_name)
            subject = f"{REMINDER_SUBJECT_PREFIX} {supplier_name}"
            message = create_email(supplier_email, subject, body)

            try:
                send_message(gmail_service, message)
                print(f"✅ Reminder sent to {supplier_name}")
                log[supplier_name] = 'sent'
                save_json(REMINDER_LOG_FILE, log)
            except Exception as e:
                print(f"❌ Failed to send to {supplier_name}: {e}")

        print("⏳ Waiting 3 minutes before next check...\n")
        time.sleep(180)  # 3 minutes

if __name__ == '__main__':
    main()
