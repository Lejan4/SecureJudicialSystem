import threading
import requests
import urllib3
import time

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

BASE_URL = "https://localhost:5001"
ENDPOINTS = [
    "/",
    "/Auth/Login",
    "/Cases",
    "/Cases/Details/1",
]

THREADS = 50
REQUESTS_PER_THREAD = 200
COOLDOWN_MS = 10

results = {"success": 0, "blocked": 0, "redirect": 0, "other": 0, "errors": 0}
lock = threading.Lock()

def worker(thread_id: int):
    session = requests.Session()
    session.verify = False

    for i in range(REQUESTS_PER_THREAD):
        url = f"{BASE_URL}{ENDPOINTS[i % len(ENDPOINTS)]}"

        try:
            r = session.get(url, timeout=5, allow_redirects=False)
            with lock:
                if r.status_code == 200:
                    results["success"] += 1
                elif r.status_code in (302, 303, 307, 308):
                    results["redirect"] += 1
                elif r.status_code in (429, 403):
                    results["blocked"] += 1
                else:
                    results["other"] += 1

                if "sqlite" in r.text.lower() and "busy" in r.text.lower():
                    print(f"[T{thread_id}] SQLite busy!")

        except requests.exceptions.RequestException:
            with lock:
                results["errors"] += 1

        if COOLDOWN_MS > 0:
            time.sleep(COOLDOWN_MS / 1000.0)

    print(f"[Thread {thread_id}] Zavrsio.")

def main():
    print("=== Pokrecem stress test ===")
    print(f"Cilj: {BASE_URL}")
    print(f"Niti: {THREADS}, Zahtjeva po niti: {REQUESTS_PER_THREAD}\n")

    start = time.time()
    threads = []

    for i in range(THREADS):
        t = threading.Thread(target=worker, args=(i,))
        threads.append(t)
        t.start()

    for t in threads:
        t.join()

    duration = time.time() - start
    total = THREADS * REQUESTS_PER_THREAD

    print("\n=== REZULTATI ===")
    print(f"Trajanje: {duration:.2f}s")
    print(f"Ukupno zahtjeva: {total}")
    print(f"Uspjesno (200): {results['success']}")
    print(f"Redirect (302/307): {results['redirect']}")
    print(f"Blokirano (429/403): {results['blocked']}")
    print(f"Ostali statusi: {results['other']}")
    print(f"Greske mreze/timeout: {results['errors']}")
    print(f"RPS (zahtjeva/sec): {total / duration:.2f}")

if __name__ == "__main__":
    main()
