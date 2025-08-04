import os
import io
import pandas as pd
from dotenv import load_dotenv
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload
from google.oauth2 import service_account

# === CONFIG ===
SERVICE_ACCOUNT_FILE = 'google_api.json'
CSV_FILENAME = 'dmc_responses.csv'
EMAILS_FILENAME = 'emails.csv'
SCOPES = ['https://www.googleapis.com/auth/drive.readonly']

# === LOAD ENV VARS ===
load_dotenv()
FOLDER_ID = os.getenv('DRIVE_FOLDER_ID')
if not FOLDER_ID:
    raise ValueError("❌ DRIVE_FOLDER_ID is not set in environment variables.")
print(f"📁 Folder ID: {FOLDER_ID}")

# === AUTH DRIVE ===
drive_creds = service_account.Credentials.from_service_account_file(
    SERVICE_ACCOUNT_FILE, scopes=SCOPES
)
drive_service = build('drive', 'v3', credentials=drive_creds)

# === DOWNLOAD CSV FROM GOOGLE DRIVE ===
query = f"'{FOLDER_ID}' in parents and name = '{CSV_FILENAME}' and mimeType = 'text/csv'"
results = drive_service.files().list(q=query, spaces='drive', fields='files(id, name)').execute()
items = results.get('files', [])

if not items:
    raise FileNotFoundError("❌ CSV file not found in Drive folder.")
file_id = items[0]['id']
request = drive_service.files().get_media(fileId=file_id)

with io.FileIO(CSV_FILENAME, 'wb') as fh:
    downloader = MediaIoBaseDownload(fh, request)
    done = False
    while not done:
        status, done = downloader.next_chunk()
        print(f"✅ Download {int(status.progress() * 100)}%.")

# === LOAD REMINDER CSV INTO DATAFRAME ===
df = pd.read_csv(CSV_FILENAME)
df.columns = df.columns.str.strip()

df['Weekdays From Requested to Today Avg'] = pd.to_numeric(
    df['Weekdays From Requested to Today Avg'], errors='coerce'
)

df_filtered = df[
    (df['Stage Name'] == 'Confirmed - Supply Pending') &
    (df['Weekdays From Requested to Today Avg'] > 2)
][['Supplier Name', 'Weekdays From Requested to Today Avg']]

# === LOAD EMAIL CSV AND MATCH ===
df_emails = pd.read_csv(EMAILS_FILENAME, encoding='ISO-8859-1')
df_emails.columns = df_emails.columns.str.strip()

df_merged = df_filtered.merge(
    df_emails[['Account Name', 'Email']],
    left_on='Supplier Name',
    right_on='Account Name',
    how='left'
).drop(columns=['Account Name'])

# Drop rows with no matched email
df_merged = df_merged[df_merged['Email'].notna()]

# === OUTPUT ===
print("\n📋 Merged Supplier Data with Emails:")
print(df_merged.head())

# Optional: Save result
df_merged.to_csv("merged_reminder_suppliers.csv", index=False)
print("✅ Saved as merged_reminder_suppliers.csv")
