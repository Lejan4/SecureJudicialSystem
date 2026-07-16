import re
import io
import requests
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

BASE = "https://localhost:5001"
LOGIN_GET = f"{BASE}/Auth/Login"
LOGIN_POST = f"{BASE}/Auth/Login"
CASES_INDEX = f"{BASE}/Cases"
CREATE_GET = f"{BASE}/Cases/Create"
CREATE_POST = f"{BASE}/Cases/Create"
DETAILS_URL = f"{BASE}/Cases/Details/1"
UPLOAD_URL = f"{BASE}/Cases/UploadEvidence"


def extract_token(html: str) -> str:
    match = re.search(r'name="__RequestVerificationToken"[^>]*value="([^"]+)"', html)
    return match.group(1) if match else ""


def login(username: str, password: str) -> requests.Session | None:
    s = requests.Session()
    s.verify = False
    r = s.get(LOGIN_GET, verify=False, timeout=10)
    token = extract_token(r.text)
    r = s.post(LOGIN_POST, data={
        "username": username,
        "password": password,
        "__RequestVerificationToken": token,
    }, verify=False, allow_redirects=False, timeout=10)

    if r.status_code in (302, 303) and "Dashboard" in r.headers.get("Location", ""):
        print(f"[+] Ulogovan: {username}")
        return s

    print(f"[-] Login neuspjesan: {username} | Status: {r.status_code}")
    return None


def test_read_cases(session: requests.Session, role_name: str):
    print(f"\n=== Dozvoljen pregled predmeta kao {role_name} ===")
    for url in [CASES_INDEX, DETAILS_URL, f"{BASE}/Cases/Details/999999"]:
        r = session.get(url, verify=False, allow_redirects=False, timeout=10)
        print(f"  [{r.status_code}] GET {url}")


def test_forbidden_create_as_inspector(session: requests.Session):
    print("\n=== Kontrola pristupa: inspektor ne smije kreirati predmet ===")
    r = session.get(CREATE_GET, verify=False, allow_redirects=False, timeout=10)
    print(f"  GET /Cases/Create -> {r.status_code} (ocekivano 403)")

    data = {
        "caseNumber": "IDOR-TEST-001",
        "courtName": "Testni sud",
        "title": "Neovlasteno kreiranje",
        "description": "Test kontrole pristupa",
        "__RequestVerificationToken": extract_token(r.text),
    }
    r2 = session.post(CREATE_POST, data=data, verify=False, allow_redirects=False, timeout=10)
    print(f"  POST /Cases/Create -> {r2.status_code} (ocekivano 403)")


def test_forbidden_upload_as_judge(session: requests.Session):
    print("\n=== Kontrola pristupa: sudija ne smije uploadovati dokaz ===")
    details = session.get(DETAILS_URL, verify=False, timeout=10)
    token = extract_token(details.text)
    files = {"evidenceFile": ("judge_upload.txt", io.BytesIO(b"test"), "text/plain")}
    data = {"caseId": "1", "__RequestVerificationToken": token}
    r = session.post(UPLOAD_URL, data=data, files=files, verify=False, allow_redirects=False, timeout=10)
    print(f"  POST /Cases/UploadEvidence -> {r.status_code} (ocekivano 403)")


if __name__ == "__main__":
    inspector = login("inspektor", "Inspektor123!")
    if inspector:
        test_read_cases(inspector, "Inspektor")
        test_forbidden_create_as_inspector(inspector)

    judge = login("sudija", "Sudija123!")
    if judge:
        test_read_cases(judge, "Sudija")
        test_forbidden_upload_as_judge(judge)
