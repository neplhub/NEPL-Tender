"""Google Drive I/O: the only module that calls the Drive API.

Two jobs the Sheets API cannot do on its own:
  - create a spreadsheet INSIDE a given Drive folder (gspread's create() drops it
    in the service account's own root, where nobody can find it)
  - list and download the client's files from the folder they were dropped into

Everything else in the pipeline is pure and never imports this.
"""
import io
import os
import re

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]

_FOLDER_ID_RE = re.compile(r"/folders/([\w-]+)")

SHEET_MIME = "application/vnd.google-apps.spreadsheet"
GDOC_MIMES = {
    "application/vnd.google-apps.document",
    "application/vnd.google-apps.presentation",
}


def _creds(service_account=None):
    from google.oauth2.service_account import Credentials

    tried = []
    for cand in (
        service_account,
        os.environ.get("GOOGLE_APPLICATION_CREDENTIALS"),
        # scripts/ -> <skill>/ -> skills/ -> .claude/ -> <project root>/
        os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            *([os.pardir] * 4), "config", "service-account.json"),
    ):
        if not cand:
            continue
        cand = os.path.abspath(cand)
        tried.append(cand)
        if os.path.exists(cand):
            return Credentials.from_service_account_file(cand, scopes=SCOPES)
    raise FileNotFoundError(
        "No service-account credentials found. Tried:\n  "
        + "\n  ".join(tried)
        + "\nShare the Drive folder with the service account as Editor."
    )


def get_drive(service_account=None):
    from googleapiclient.discovery import build
    return build("drive", "v3", credentials=_creds(service_account),
                 cache_discovery=False)


def folder_id(url_or_id):
    """Accept a full Drive folder URL or a bare id."""
    m = _FOLDER_ID_RE.search(url_or_id or "")
    return m.group(1) if m else (url_or_id or "").strip()


def list_folder(drive, fid):
    """Every non-trashed file directly inside `fid`."""
    out, token = [], None
    while True:
        resp = drive.files().list(
            q=f"'{fid}' in parents and trashed=false",
            fields="nextPageToken, files(id,name,mimeType,size)",
            supportsAllDrives=True, includeItemsFromAllDrives=True,
            pageToken=token,
        ).execute()
        out.extend(resp.get("files", []))
        token = resp.get("nextPageToken")
        if not token:
            return out


def download(drive, file_meta, dest_dir):
    """Download one Drive file to dest_dir. Returns the local path.

    Google-native files (Docs/Slides) are exported to PDF; native Sheets are
    exported to .xlsx so openpyxl can read them. Binary files come down as-is.
    """
    from googleapiclient.http import MediaIoBaseDownload

    os.makedirs(dest_dir, exist_ok=True)
    fid, name, mime = file_meta["id"], file_meta["name"], file_meta["mimeType"]

    if mime == SHEET_MIME:
        req = drive.files().export_media(
            fileId=fid,
            mimeType="application/vnd.openxmlformats-officedocument"
                     ".spreadsheetml.sheet")
        name = name + ".xlsx"
    elif mime in GDOC_MIMES:
        req = drive.files().export_media(fileId=fid, mimeType="application/pdf")
        name = name + ".pdf"
    else:
        req = drive.files().get_media(fileId=fid, supportsAllDrives=True)

    path = os.path.join(dest_dir, name)
    with io.FileIO(path, "wb") as fh:
        dl = MediaIoBaseDownload(fh, req)
        done = False
        while not done:
            _, done = dl.next_chunk()
    return path


class NeedsHumanCreatedSheet(RuntimeError):
    """The service account cannot own a new Drive file."""


def create_sheet_in_folder(drive, title, fid):
    """Create a spreadsheet inside `fid` and return its id.

    Done through the Drive API on purpose: gspread's create() puts the file in
    the service account's own My Drive, where the team cannot see it.

    A service account has NO Drive storage quota of its own, so it cannot be the
    OWNER of a file in an ordinary (non-Shared) Drive folder -- Google rejects
    the create with 'storage quota exceeded' even though the folder belongs to a
    human with plenty of space. It can edit files it is given, just not make
    them. So we surface the one action that actually fixes it instead of a stack
    trace. (In a Shared Drive the file is owned by the drive and this works.)
    """
    from googleapiclient.errors import HttpError
    meta = {"name": title, "mimeType": SHEET_MIME, "parents": [fid]}
    try:
        f = drive.files().create(body=meta, fields="id",
                                 supportsAllDrives=True).execute()
        return f["id"]
    except HttpError as e:
        if "storageQuota" not in str(e):
            raise
        raise NeedsHumanCreatedSheet(
            f"The service account cannot create files in this folder -- a "
            f"service account has no Drive storage of its own, so it cannot own "
            f"a file outside a Shared Drive.\n\n"
            f"Create it once by hand, and everything after that is automatic:\n"
            f"  1. Open the Drive folder\n"
            f"  2. New > Google Sheets, name it exactly:  {title}\n"
            f"  3. Re-run this command -- it will find that sheet and fill it.\n\n"
            f"The folder is already shared with the service account, so the new "
            f"sheet inherits access and no extra sharing step is needed."
        ) from e


def find_in_folder(drive, name, fid):
    """Id of a file called `name` in `fid`, or None. Lets a re-run update in
    place instead of littering the folder with duplicates."""
    safe = name.replace("'", "\\'")
    resp = drive.files().list(
        q=f"'{fid}' in parents and name='{safe}' and trashed=false",
        fields="files(id,name)", supportsAllDrives=True,
        includeItemsFromAllDrives=True,
    ).execute()
    files = resp.get("files", [])
    return files[0]["id"] if files else None
