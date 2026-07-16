import re
import time
import requests
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

BASE = "https://localhost:5001"
LOGIN_GET = f"{BASE}/Auth/Login"
LOGIN_POST = f"{BASE}/Auth/Login"
CREATE_GET = f"{BASE}/Cases/Create"
CREATE_POST = f"{BASE}/Cases/Create"
CASES_INDEX = f"{BASE}/Cases"

PAYLOADS = [
    "<script>alert('XSS-STORED')</script>",
    "<img src=x onerror=alert('XSS-IMG')>",
    "\"><script>alert('XSS-BREAKOUT')</script>",
    "'-alert(1)-'",
    "<body onload=alert('XSS-BODY')>",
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

def get_create_token(session: requests.Session) -> str:
    r = session.get(CREATE_GET, verify=False, timeout=10)
    if r.status_code != 200:
        print(f"[WARN] Create forma vratila status {r.status_code}")
    return extract_token(r.text)

def test_stored_xss(session: requests.Session):
    print("\n=== Stored XSS test - Kreiranje predmeta ===")

    for idx, payload in enumerate(PAYLOADS, start=1):
        token = get_create_token(session)
        case_number = f"XSS-{int(time.time())}-{idx}"
        data = {
            "caseNumber": case_number,
            "courtName": "Testni sud",
            "title": payload,
            "description": f"Opis {payload}",
            "__RequestVerificationToken": token,
        }

        r = session.post(CREATE_POST, data=data, verify=False, allow_redirects=True, timeout=10)
        r2 = session.get(CASES_INDEX, verify=False, timeout=10)

        if payload in r2.text:
            print(f"  [!!!] RANJIVOST: payload se prikazuje kao sirovi HTML: {payload[:45]}")
        elif payload.replace("<", "&lt;").replace(">", "&gt;") in r2.text or "&lt;script&gt;" in r2.text:
            print(f"  [OK] Payload je HTML-enkodiran: {payload[:45]}")
        elif r.status_code in (400, 403):
            print(f"  [OK] Payload odbijen statusom {r.status_code}: {payload[:45]}")
        else:
            print(f"  [?] Nema traga payloadu ili nije sacuvan: {payload[:45]} | create status {r.status_code}")

def test_reflected_xss(session: requests.Session):
    print("\n=== Reflected XSS test - URL parametri ===")
    encoded_script = requests.utils.quote("<script>alert(1)</script>")
    test_urls = [
        f"{BASE}/Cases?msg={encoded_script}",
        f"{BASE}/Cases/Details/1?msg={encoded_script}",
    ]
    for url in test_urls:
        r = session.get(url, verify=False, timeout=10)
        if "<script>alert(1)</script>" in r.text and "&lt;script&gt;" not in r.text:
            print(f"  [!!!] Reflected XSS moguc na: {url}")
        else:
            print(f"  [OK] Nema reflektovanog sirovog payload-a: {url}")

if __name__ == "__main__":
    session = login()
    if session:
        test_stored_xss(session)
        test_reflected_xss(session)
