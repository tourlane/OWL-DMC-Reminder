import os
import base64
import pickle
import pandas as pd
from dotenv import load_dotenv
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
import json

# === CONFIG ===
CLIENT_SECRET_FILE = 'client_secret.json'
TOKEN_FILE = 'gmail_token.pkl'
MERGED_CSV = 'merged_reminder_suppliers - dummy.csv'
REMINDER_TEMPLATE_FILE = 'reminder_template.txt'
REMINDER_SUBJECT_PREFIX = "Gentle Reminder: Q3 2025 Rates"
APPROVAL_SUBJECT_PREFIX = "Approval Needed: Reminder to"
APPROVAL_URL_BASE = "http://localhost:5000/approve"  # Flask server running locally
APPROVAL_STORE_FILE = 'approved_suppliers.json'
USER_EMAIL = 'negar.sakhipoor@tourlane.com'

# === LOAD ENV ===
load_dotenv()

# === UTILS ===
def read_template(path):
    with open(path, 'r', encoding='utf-8') as f:
        return f.read()

def clean_supplier_name(name):
    return name.strip().split(" (")[0]

def create_email(to, subject, body, html_body=None):
    msg = MIMEMultipart('alternative')
    msg['to'] = to
    msg['from'] = USER_EMAIL
    msg['subject'] = subject

    part1 = MIMEText(body, 'plain')
    msg.attach(part1)
    if html_body:
        part2 = MIMEText(html_body, 'html')
        msg.attach(part2)

    return {'raw': base64.urlsafe_b64encode(msg.as_bytes()).decode()}

def send_message(service, message):
    return service.users().messages().send(userId='me', body=message).execute()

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

def send_approval_request(service, supplier_name, supplier_email, reminder_body):
    subject = f"{APPROVAL_SUBJECT_PREFIX} {supplier_name}"
    approval_link = f"{APPROVAL_URL_BASE}?supplier={supplier_name.replace(' ', '%20')}&email={supplier_email}"

    plain_body = (
        f"Hi Negar,\n\nPlease approve sending a reminder to {supplier_name} at {supplier_email}.\n"
        f"Here is the message that would be sent:\n\n"
        f"{reminder_body}\n\n"
        f"Click the button below to approve."
    )

    html_body = f"""
    <html>
        <body>
            <p>Hi Negar,<br><br>
            Please approve sending a reminder to <strong>{supplier_name}</strong> at <a href='mailto:{supplier_email}'>{supplier_email}</a>.<br><br>
            Here is the message that would be sent:<br><pre>{reminder_body}</pre><br>
            <a href="{approval_link}" style="background-color:#4CAF50;border:none;color:white;padding:10px 20px;text-align:center;text-decoration:none;display:inline-block;font-size:16px;border-radius:5px;">✅ Approve</a>
            </p>
        </body>
    </html>
    """

    email = create_email(USER_EMAIL, subject, plain_body, html_body)
    send_message(service, email)

# === MAIN ===
def main():
    df = pd.read_csv(MERGED_CSV)
    df.columns = df.columns.str.strip()
    df = df[df['Email'].notna()]

    reminder_template = read_template(REMINDER_TEMPLATE_FILE)
    gmail_service = get_gmail_service()

    if os.path.exists(APPROVAL_STORE_FILE):
        with open(APPROVAL_STORE_FILE, 'r') as f:
            approvals = json.load(f)
    else:
        approvals = {}

    for _, row in df.iterrows():
        supplier_name = clean_supplier_name(row['Supplier Name'])
        supplier_email = row['Email']

        if approvals.get(supplier_name, {}).get("approved"):
            print(f"⏭️ {supplier_name} already approved.")
            continue

        reminder_body = reminder_template.format(supplier_name=supplier_name)
        send_approval_request(gmail_service, supplier_name, supplier_email, reminder_body)
        print(f"📨 Approval request sent for {supplier_name}.")

if __name__ == '__main__':
    main()
