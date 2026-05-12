import os
import io
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload, MediaIoBaseDownload
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request

# GitHub Secrets se data uthana
CLIENT_ID = os.environ.get('CLIENT_ID')
CLIENT_SECRET = os.environ.get('CLIENT_SECRET')
REFRESH_TOKEN = os.environ.get('REFRESH_TOKEN')

# Drive Folder IDs
SOURCE_ID = "16MBcH_bVzlo3K4X-YigrGfmW7alGrTjj"
DONE_ID = "1Z4Je7R1tU9KCqpWmiUe-P7pQt2sFJBvI"

def get_creds():
    info = {
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "refresh_token": REFRESH_TOKEN,
    }
    creds = Credentials.from_authorized_user_info(info, [
        "https://www.googleapis.com/auth/drive", 
        "https://www.googleapis.com/auth/youtube.upload"
    ])
    if creds.expired:
        creds.refresh(Request())
    return creds

def main():
    try:
        creds = get_creds()
        drive = build("drive", "v3", credentials=creds)
        youtube = build("youtube", "v3", credentials=creds)

        # 1. Drive check karein
        res = drive.files().list(q=f"'{SOURCE_ID}' in parents and mimeType contains 'video/'", pageSize=1).execute()
        files = res.get('files', [])
        if not files:
            print("No videos found.")
            return

        fid, fname = files[0]['id'], files[0]['name']
        temp_file = "video.mp4"

        # 2. Download
        print(f"Downloading {fname}...")
        req = drive.files().get_media(fileId=fid)
        with io.FileIO(temp_file, 'wb') as f:
            downloader = MediaIoBaseDownload(f, req)
            done = False
            while not done:
                _, done = downloader.next_chunk()

        # 3. YouTube Upload
        print("Uploading...")
        body = {"snippet": {"title": fname.replace(".mp4",""), "categoryId": "22"}, "status": {"privacyStatus": "public"}}
        media = MediaFileUpload(temp_file, resumable=True)
        youtube.videos().insert(part="snippet,status", body=body, media_body=media).execute()
        print("Upload Successful!")

        # 4. Move to Done
        file_meta = drive.files().get(fileId=fid, fields='parents').execute()
        drive.files().update(fileId=fid, addParents=DONE_ID, removeParents=",".join(file_meta.get('parents'))).execute()
        
        if os.path.exists(temp_file): os.remove(temp_file)
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main()
  
