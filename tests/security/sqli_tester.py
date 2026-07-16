import re
import requests
import urllib3
from time import sleep

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

BASE_URL = "https://localhost:5001"
LOGIN_GET = f"{BASE_URL}/Auth/Login"
LOGIN_POST = f"{BASE_URL}/Auth/Login"

PAYLOADS = [
    "' OR '1'='1' --",
    "' OR '1'='1' /*",
    "admin'--",
    "admin'/*",
    "' OR 1=1--",
    "' OR 1=1#",
    "'=0--",
    "' OR 'x'='x",
    "1' AND 1=1--",
    "1' AND 1=2--",
    "'; DROP TABLE Users--",
    "' UNION SELECT null,null,null--",
]

HEADERS = {
    "Content-Type": "application/x-www-form-urlencoded",
    "User-Agent": "Mozilla/5.0 (Security-Test)"
}

def extract_token(html: str) -> str:
    match = re.search(r'name="__RequestVerificationToken"[^>]*value="([^"]+)"', html)
    return match.group(1) if match else ""

def get_login_token(session: requests.Session) -> str:
    r = session.get(LOGIN_GET, verify=False, timeout=10)
    if r.status_code != 200:
        print(f"[WARN] GET login forma vratila status {r.status_code}")
    token = extract_token(r.text)
    if not token:
        print("[WARN] Anti-forgery token nije pronadjen na login formi")
    return token

def login_valid_user() -> requests.Session | None:
    session = requests.Session()
    session.verify = False
    token = get_login_token(session)
    data = {
        "username": "glavni",
        "password": "Glavni123!",
        "__RequestVerificationToken": token,
    }
    r = session.post(LOGIN_POST, data=data, headers=HEADERS, verify=False, allow_redirects=False, timeout=10)
    if r.status_code in (302, 303) and "Dashboard" in r.headers.get("Location", ""):
        return session
    print(f"[WARN] Login validnog korisnika nije prosao za URL testove. Status: {r.status_code}")
    return None

def test_login_sqli():
    print("=== SQL Injection test - Login forma ===\n")

    for payload in PAYLOADS:
        session = requests.Session()
        session.verify = False
        token = get_login_token(session)
        data = {
            "username": payload,
            "password": "test123",
            "__RequestVerificationToken": token,
        }

        try:
            r = session.post(
                LOGIN_POST,
                data=data,
                headers=HEADERS,
                verify=False,
                allow_redirects=False,
                timeout=10,
            )

            indicator = ""
            location = r.headers.get("Location", "")
            text_lower = r.text.lower()

            if r.status_code in (302, 303) and "Dashboard" in location:
                indicator = ">>> MOGUCI BYPASS LOGIN-A"
            elif any(x in text_lower for x in ["dashboard", "logout", "predmeti", "dobrodosli", "dobrodošli"]):
                indicator = ">>> MOGUCI BYPASS (kljucna rijec u odgovoru)"
            elif any(x in text_lower for x in ["sqlite", "sql", "syntax", "exception", "stack trace"]):
                indicator = ">>> MOGUCA DETALJNA GRESKA BAZE"
            else:
                indicator = "OK - login nije zaobidjen"

            print(f"[{r.status_code}] Username: {payload[:50]:<50} | Len: {len(r.text):<6} {indicator}")

        except Exception as e:
            print(f"[ERR] Payload: {payload} | Greska: {e}")

        sleep(0.2)

def test_url_parameters():
    print("\n=== SQL Injection test - rute sa ID parametrima ===\n")

    session = login_valid_user()
    if session is None:
        print("[STOP] URL test preskocen jer login nije prosao.")
        return

    test_urls = [
        f"{BASE_URL}/Cases/Details/1",
        f"{BASE_URL}/Cases/Details/1'",
        f"{BASE_URL}/Cases/Details/1%20AND%201=1",
        f"{BASE_URL}/Cases/Details/1%20AND%201=2",
        f"{BASE_URL}/Cases/Details/999999",
    ]

    for url in test_urls:
        try:
            r = session.get(url, verify=False, allow_redirects=False, timeout=10)
            indicator = ""
            text_lower = r.text.lower()
            if any(x in text_lower for x in ["sqlite", "syntax", "exception", "stack trace"]):
                indicator = ">>> MOGUCA GRESKA BAZE"
            elif r.status_code in (400, 404):
                indicator = "OK - neispravan ID nije prihvacen"
            elif r.status_code == 200:
                indicator = "OK - validna ruta dostupna"
            print(f"[{r.status_code}] {url:<75} | Len: {len(r.text):<6} {indicator}")
        except Exception as e:
            print(f"[ERR] {url} | {e}")

if __name__ == "__main__":
    test_login_sqli()
    test_url_parameters()
    print("\nTestiranje zavrseno. Pregledaj output i statusne kodove.")
