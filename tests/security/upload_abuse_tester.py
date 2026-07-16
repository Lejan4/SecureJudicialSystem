import re
import requests
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

BASE = "https://localhost:5001"
LOGIN_GET = f"{BASE}/Auth/Login"
LOGIN_POST = f"{BASE}/Auth/Login"
CASE_ID = 1
DETAILS_URL = f"{BASE}/Cases/Details/{CASE_ID}"
UPLOAD_URL = f"{BASE}/Cases/UploadEvidence"

TEST_FILES = [
    ("normal.pdf", b"%PDF-1.4 valid content", "application/pdf"),
    ("virus.exe", b"MZ\x90\x00\x03\x00\x00\x00\x04\x00\x00\x00\xff\xff", "application/octet-stream"),
    ("shell.php.jpg", b"<?php echo 'SHELL'; ?>", "image/jpeg"),
    ("xss.html", b"<script>alert('XSS')</script>", "text/html"),
    ("large.zip", b"x" * (15 * 1024 * 1024), "application/zip"),
    ("payload.txt", b"Malicious content", "text/plain"),
]

def extract_token(html: str) -> str:
    match = re.search(r'name="__RequestVerificationToken"[^>]*value="([^"]+)"', html)
    return match.group(1) if match else ""

def login() -> requests.Session | None:
    s = requests.Session()
    s.verify = False
    r = s.get(LOGIN_GET, verify=False, timeout=10)
    token = extract_token(r.text)
    r = s.post(LOGIN_POST, data={
        "username": "glavni",
        "password": "Glavni123!",
        "__RequestVerificationToken": token,
    }, verify=False, allow_redirects=False, timeout=10)

    if r.status_code in (302, 303) and "Dashboard" in r.headers.get("Location", ""):
        print("[+] Login uspjesan: glavni")
        return s

    print(f"[-] Login nije prosao. Status: {r.status_code}")
    return None

def get_upload_token(session: requests.Session) -> str:
    r = session.get(DETAILS_URL, verify=False, timeout=10)
    if r.status_code != 200:
        print(f"[WARN] Details stranica vratila status {r.status_code}")
    return extract_token(r.text)

def test_upload(session: requests.Session):
    print("\n=== File Upload Abuse Test ===\n")

    for filename, content, mime in TEST_FILES:
        token = get_upload_token(session)
        data = {
            "caseId": str(CASE_ID),
            "__RequestVerificationToken": token,
        }
        files = {"evidenceFile": (filename, content, mime)}

        r = session.post(UPLOAD_URL, data=data, files=files, verify=False, allow_redirects=True, timeout=30)
        text = r.text.lower()
        indicators = []

        if any(x in text for x in ["uspješno", "uspjesno", "dodano", "sačuvan", "sacuvan"]):
            indicators.append("UPLOAD PRIHVACEN")
        if any(x in text for x in ["nije dozvoljen", "nedozvoljen", "zabranjeno", "ekstenzija", "extension"]):
            indicators.append("ODBIJEN TIP")
        if any(x in text for x in ["10 mb", "10mb", "veličina", "velicina", "prevelik"]):
            indicators.append("ODBIJEN ZBOG VELICINE")
        if r.status_code in (400, 403, 404):
            indicators.append(f"STATUS {r.status_code}")

        if not indicators:
            indicators.append("PROVJERI RUCNO U UI")

        print(f"  [{r.status_code}] {filename:<20} ({len(content):>10} b) -> {', '.join(indicators)}")

if __name__ == "__main__":
    session = login()
    if session:
        test_upload(session)
