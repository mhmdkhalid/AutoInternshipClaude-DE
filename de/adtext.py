"""Read the ads of the best-ranked postings once: start, length, German level, hours, closed.

Results are cached in out/cache/ads.json for 7 days, keyed by link, so a second run the same week only reads new ads.
Only the facts are cached, not the ad text.
"""
import concurrent.futures as cf
import html, json, os, re, threading, time
from datetime import date

from de_sources import boards
from de_sources.net import Gone, curl, get_json
import rules_de

TTL_DAYS = 7


def text_of(h):
    h = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", h or "", flags=re.S | re.I)
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h))).strip()


def _page_text(url):
    code, body = curl(url, timeout=30)
    if code in (404, 410):
        raise Gone(url)
    if code != 200:
        return None
    # many career pages carry the ad as JSON-LD JobPosting; prefer it to the whole page (menus, cookie text)
    for m in re.finditer(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', body, re.S | re.I):
        try:
            d = json.loads(m.group(1))
        except Exception:
            continue
        for o in d if isinstance(d, list) else [d]:
            if isinstance(o, dict) and o.get("@type") == "JobPosting" and o.get("description"):
                return text_of(o["description"])
    return text_of(body)


def fetch(j):
    """Ad text of one posting, or None when it cannot be read. Raises Gone when the posting no longer exists."""
    url, src = j["url"], j["source"]
    if j.get("text"):
        return j["text"]
    if src == "arbeitsagentur":
        txt, ext = boards.arbeitsagentur_text(j["ref"])
        if ext and not j.get("apply_url"):
            j["apply_url"] = ext
        return txt
    if src == "xing":
        return text_of(boards.xing_text(url) or "") or (_page_text(j["apply_url"]) if j.get("apply_url") else None)
    if src in ("indeed", "linkedin"):
        return None          # not opened: Indeed refuses scripts, LinkedIn is only searched, never browsed per ad
    m = re.match(r"https://jobs\.smartrecruiters\.com/([^/]+)/([^/?]+)", url)
    if m:
        d = get_json(f"https://api.smartrecruiters.com/v1/companies/{m.group(1)}/postings/{m.group(2)}")
        if not d:
            return None
        return " ".join(text_of((v or {}).get("text")) for v in ((d.get("jobAd") or {}).get("sections") or {}).values()
                        if isinstance(v, dict))
    m = re.match(r"https://([a-z0-9-]+)\.(wd\d+)\.myworkdayjobs\.com/([^/]+)(/job/.+)", url)
    if m:
        d = get_json(f"https://{m.group(1)}.{m.group(2)}.myworkdayjobs.com/wday/cxs/{m.group(1)}/{m.group(3)}{m.group(4)}")
        return text_of(((d or {}).get("jobPostingInfo") or {}).get("jobDescription")) if d else None
    return _page_text(url)


# polite parallel reading: a few threads per site
LIMITS = {"arbeitsagentur": 6, "xing": 2, "stepstone": 2, "portal": 4}


def read_all(jobs, cache_path, log):
    cache = json.load(open(cache_path, encoding="utf-8")) if os.path.exists(cache_path) else {}
    today = date.today().isoformat()
    todo = []
    for j in jobs:
        c = cache.get(j["url"])
        if c and c.get("day", "") >= (date.fromordinal(date.today().toordinal() - TTL_DAYS)).isoformat():
            j["ad"] = c
        elif j["source"] not in ("indeed", "linkedin"):
            todo.append(j)
    log(f"ads: {len(jobs) - len(todo)} from cache, {len(todo)} to read")
    sems = {k: threading.Semaphore(v) for k, v in LIMITS.items()}
    lock = threading.Lock()
    done = [0]

    def one(j):
        sem = sems.get(j["source"], sems["portal"])
        with sem:
            rec = {"day": today}
            try:
                txt = fetch(j)
                if not txt and j.get("ref") and j["source"] != "arbeitsagentur":
                    txt = boards.arbeitsagentur_text(j["ref"])[0]      # same job, also posted at the Arbeitsagentur
                if txt:
                    rec.update(rules_de.read_text(txt))
                    rec["read"] = True
            except Gone:
                rec["closed"] = True
            except Exception as e:
                rec["error"] = type(e).__name__
            if j["source"] in ("xing", "stepstone"):
                time.sleep(1.0)
        j["ad"] = rec
        with lock:
            cache[j["url"]] = rec
            done[0] += 1
            if done[0] % 50 == 0:
                log(f"   read {done[0]}/{len(todo)}")
                json.dump(cache, open(cache_path, "w", encoding="utf-8"), ensure_ascii=False)

    with cf.ThreadPoolExecutor(14) as ex:
        list(ex.map(one, todo))
    json.dump(cache, open(cache_path, "w", encoding="utf-8"), ensure_ascii=False)
