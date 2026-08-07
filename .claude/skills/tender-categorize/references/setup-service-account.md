# Setting up a Service Account for the tender-categorize skill

This is a one-time step performed by the system administrator.  After setup, the
skill runs entirely unattended — no browser, no MCP, no cloud credits consumed.

---

## 1  Enable Google APIs

In [console.cloud.google.com](https://console.cloud.google.com) → select project **ne-electrical**:

1. **APIs & Services → Library**
2. Search for and **Enable** both:
   - Google Sheets API
   - Google Drive API

---

## 2  Create a service account

1. **IAM & Admin → Service Accounts → Create Service Account**
2. Name: `tender-categorize-sa` (or any name you prefer)
3. **No project role required** — access is controlled by Drive sharing, not IAM.
4. Click through to the service account detail page.
5. **Keys → Add Key → Create new key → JSON** → Download the file.
6. Save it as:
   ```
   d:\Agentic AI Tools\Demos\NE Electrical\config\service-account.json
   ```

> **Security:** This file contains a private key.  Never commit it to git.
> If the project is ever git-tracked, add `config/service-account.json` to `.gitignore`.

The service-account email looks like:
`tender-categorize-sa@ne-electrical.iam.gserviceaccount.com`

Copy that email — you need it in step 3.

---

## 3  Share the Google resources with the service account

### Master rulebook (Viewer is sufficient — the script only reads it)

1. Open the **Tender Category Master** sheet:
   `https://docs.google.com/spreadsheets/d/1gDlUWG0KjpXGXzqMONUMwL_3Q-ia4S3uk0pAuAfvLcw`
2. Share → paste the SA email → **Viewer** → Send.

### Tenders Drive folder (Editor — the script adds tabs to tender sheets)

1. Open Drive folder id `1YW8wo4symftnhCYvBHkPEKq5YRMTRfNv`.
2. Right-click → Share → paste SA email → **Editor** → Send.
3. This cascades to all tender sheets inside the folder so each new tender
   is automatically accessible.

---

## 4  Smoke test

```bash
cd "d:\Agentic AI Tools\Demos\NE Electrical\.claude\skills\tender-categorize\scripts"
python categorize_tender.py "https://docs.google.com/spreadsheets/d/1uuAd98I4V05ceUH6ylqPb0sp0jHO2-j0JIMm4XyEto4"
```

Expected output (no error, ends with anchor-check results).

---

## 5  Credential lookup order

The script resolves the service-account JSON in this order:

| Priority | Source |
|----------|--------|
| 1 | `--service-account "<path>"` CLI argument |
| 2 | `GOOGLE_APPLICATION_CREDENTIALS` environment variable |
| 3 | `config/service-account.json` (default — two levels above `scripts/`) |

---

## Notes

- `config/gcp-oauth.keys.json` is the **OAuth client credentials** for the MCP
  integration.  It **cannot** be reused for the service account — they are different
  credential types.
- If you rotate the service-account key, download a new JSON and replace the file
  at step 2.  The SA email stays the same; no re-sharing needed.
