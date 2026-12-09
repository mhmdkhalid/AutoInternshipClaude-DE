"""HTTP helpers. urllib for JSON APIs, curl for the job boards that refuse Python's TLS fingerprint (XING, StepStone,
Indeed). No cookies, no logins, no personal data in any request."""
import json, os, subprocess, time, urllib.error, urllib.parse, urllib.request

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
CURL = next((p for p in (r"C:\Program Files\Git\mingw64\bin\curl.exe", r"C:\Windows\System32\curl.exe", "curl")
             if p == "curl" or os.path.exists(p)), "curl")
MARK = "\n@@STATUS@@"


class Gone(Exception):
    """The posting or board no longer exists (HTTP 404/410)."""


def get_json(url, body=None, headers=None, tries=3, timeout=30):
    """GET (or POST when body is given) and parse JSON. Returns None after repeated failures; raises Gone on 404/410."""
    h = {"User-Agent": UA, "Accept": "application/json"}
    h.update(headers or {})
    data = None
    if body is not None:
        h["Content-Type"] = "application/json"
        data = json.dumps(body).encode()
    for k in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers=h)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode("utf-8", "replace"))
        except urllib.error.HTTPError as e:
            if e.code in (404, 410):
                raise Gone(url)
            if e.code in (400, 401, 403):
                return None
            time.sleep(2 + 3 * k)
        except Exception:
            time.sleep(2 + 3 * k)
    return None


def curl(url, timeout=30, lang="de-DE,de;q=0.9,en;q=0.8"):
    """(status, body) through curl. Status 0 means curl itself failed."""
    try:
        p = subprocess.run([CURL, "-s", "-L", "--compressed", "--max-time", str(timeout), "-A", UA,
                            "-H", "Accept-Language: " + lang, "-w", MARK + "%{http_code}", url],
                           capture_output=True, timeout=timeout + 15)
    except Exception:
        return 0, ""
    out = p.stdout.decode("utf-8", "replace")
    body, _, code = out.rpartition(MARK)
    try:
        return int(code.strip() or 0), body
    except ValueError:
        return 0, out


def qs(params):
    return urllib.parse.urlencode(params, doseq=True)
