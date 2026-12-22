"""
Small helper for polite SEC EDGAR requests (used by scripts 02-04).

SEC fair-access rules: identify yourself in the User-Agent and stay under
10 requests per second. We sleep 0.15 s between calls (about 6-7 per second)
and back off if SEC answers 429 (too many requests) or 5xx.
"""
import time
import requests
from config import SEC_USER_AGENT

HEADERS = {"User-Agent": SEC_USER_AGENT, "Accept-Encoding": "gzip, deflate"}
PAUSE_SECONDS = 0.15


def get(url, as_json=True, tries=5):
    wait = 2
    for attempt in range(tries):
        time.sleep(PAUSE_SECONDS)
        response = requests.get(url, headers=HEADERS, timeout=60)
        if response.status_code == 200:
            if as_json:
                return response.json()
            return response.content
        if response.status_code == 404:
            return None
        # 429 or 5xx: wait and try again, doubling the wait each time
        print(f"  SEC answered {response.status_code} for {url}; waiting {wait}s")
        time.sleep(wait)
        wait = wait * 2
    raise RuntimeError(f"Gave up on {url}")


def cik10(cik):
    """SEC URLs need the CIK as a 10-digit, zero-padded string."""
    return str(int(cik)).zfill(10)
