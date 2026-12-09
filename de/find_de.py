"""Find current internships and Werkstudent jobs in Germany that fit one student's dates and field, from several sources, and
write a ranked list.

    py -3.12 find_de.py                 full run (about 20-40 minutes)
    py -3.12 find_de.py --quick         fewer pages per search (about 8-15 minutes)
    py -3.12 find_de.py --only aa,portals --no-ads
    py -3.12 find_de.py --linkedin      also read LinkedIn's logged-out search (opt-in, slow, read-only)
    py -3.12 find_de.py --rank-only     re-rank the last raw results (after editing config_de.json or rules_de.py)

Sources: Bundesagentur fuer Arbeit (public API), XING, StepStone, Indeed DE, company portals (employers_de.json), and
LinkedIn only with --linkedin.
Output in ..\\out: internships_DE_<date>.csv (all matches, best first), top_DE_<date>.md (the best 60, one line each),
report_DE_<date>.txt (what each source returned or why it failed), jobs_de.txt (ranked links for the skill).

It never applies, sends or submits anything. It only reads public job listings.
"""
import argparse, collections, concurrent.futures as cf, csv, io, json, os, re, sys, threading, time
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)

from de_sources import boards, portals  # noqa: E402
import adtext, rules_de  # noqa: E402

OUT = os.path.join(os.path.dirname(HERE), "out")
CACHE = os.path.join(OUT, "cache")
# Your own files stay out of git: config_de.local.json (your dates and terms, falls back to config_de.json) and
# local_de.json ({"trackers": [csv tracker, career-ops applications.md]}, both optional).
def _local(name, default):
    p = os.path.join(HERE, name)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else default


TRACKERS = (_local("local_de.json", {}).get("trackers") or []) + ["", ""]
PREF = {"portal": 0, "xing": 1, "stepstone": 2, "indeed": 3, "arbeitsagentur": 4, "linkedin": 5}
_lock = threading.Lock()
_logf = None


def log(msg):
    line = f"{time.strftime('%H:%M:%S')} {msg}"
    with _lock:
        print(line)
        if _logf:
            _logf.write(line + "\n")
            _logf.flush()


# ----------------------------------------------------------------------------- collect
def run_portals(cfg, emps, report):
    out = []

    def one(e):
        t0 = time.time()
        jobs, err = portals.read_employer(e, cfg["terms_portal"])
        return e, jobs, err, time.time() - t0

    with cf.ThreadPoolExecutor(8) as ex:
        for e, jobs, err, dt in ex.map(one, emps):
            report["portals"].append({"company": e["company"], "platform": e["platform"], "jobs": len(jobs),
                                      "error": err, "seconds": round(dt)})
            log(f"portal {e['company'][:40]:40s} {e['platform']:15s} " + (f"FAILED {err}" if err else f"{len(jobs)} student postings"))
            out += jobs
    return out


def collect(cfg, emps, only, quick):
    report = {"sources": {}, "portals": []}
    q = 0.4 if quick else 1.0
    pages = lambda n: max(1, int(n * q))  # noqa: E731
    tasks = {
        "aa": lambda: boards.arbeitsagentur(cfg, log, max_pages=pages(20)),
        "xing": lambda: boards.xing(cfg, log, pages_generic=pages(15), pages_field=pages(4)),
        "stepstone": lambda: boards.stepstone(cfg, log, pages_generic=pages(15), pages_field=pages(4)),
        "indeed": lambda: boards.indeed(cfg, log, pages_generic=1, pages_field=1),   # page 2 gets a bot check
        "linkedin": lambda: boards.linkedin(cfg, log, pages=1),
        "portals": lambda: run_portals(cfg, emps, report),
    }
    results = []
    with cf.ThreadPoolExecutor(len(tasks)) as ex:
        futs = {ex.submit(fn): name for name, fn in tasks.items() if name in only}
        for f in cf.as_completed(futs):
            name = futs[f]
            try:
                got = f.result()
                report["sources"][name] = {"jobs": len(got), "error": ""}
                results += got
            except Exception as e:
                report["sources"][name] = {"jobs": 0, "error": f"{type(e).__name__}: {str(e)[:120]}"}
                log(f"SOURCE {name} FAILED: {type(e).__name__} {e}")
            log(f"== {name} done: {report['sources'][name]}")
    return results, report


# ----------------------------------------------------------------------------- tracker
def load_tracker():
    urls, keys = {}, {}
    p = TRACKERS[0]
    if p and os.path.exists(p):
        for r in csv.DictReader(open(p, encoding="utf-8-sig"), delimiter=";"):
            st = (r.get("Status") or "").strip() or "listed"
            st = f"{st} {r.get('Applied on') or ''}".strip()
            if r.get("Link"):
                urls[r["Link"].strip().rstrip("/")] = "bewerbungen.csv: " + st
            keys.setdefault(rules_de.company_key(r.get("Company")), []).append((r.get("Role") or "", "bewerbungen.csv: " + st))
    p = TRACKERS[1]
    if p and os.path.exists(p):
        for line in open(p, encoding="utf-8"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) < 10 or not cells[0].isdigit():
                continue
            st = f"career-ops: {cells[5]} {cells[1]}"
            m = re.search(r"\((https?://[^)]+)\)", cells[-1])
            if m:
                urls[m.group(1).rstrip("/")] = st
            keys.setdefault(rules_de.company_key(cells[2]), []).append((cells[3], st))
    return urls, keys


# ----------------------------------------------------------------------------- filter, merge, rank
def keep_and_merge(raw, cfg, today):
    why = collections.Counter()
    kept = []
    oldest = date.fromordinal(today.toordinal() - cfg["max_age_days"] - 30).isoformat()
    for j in raw:
        if not j.get("title") or not j.get("url"):
            continue
        ok, reason = rules_de.classify(j)
        if not ok:
            why[reason] += 1
            continue
        if j.get("posted") and j["posted"][:10] < oldest:
            why["posted too long ago"] += 1
            continue
        kept.append(j)
    best = {}
    for j in kept:
        key = (rules_de.company_key(j["company"]), " ".join(sorted(rules_de.title_words(j["title"]))) or rules_de.norm_title(j["title"]))
        cur = best.get(key)
        if cur is None:
            j["found_on"] = {j["source"]}
            j["cities"] = [j["location"]] if j["location"] else []
            best[key] = j
            continue
        a, b = (j, cur) if PREF[j["source"]] < PREF[cur["source"]] else (cur, j)
        a["found_on"] = cur["found_on"] | {j["source"]}
        a["cities"] = cur["cities"] + ([j["location"]] if j["location"] and j["location"] not in cur["cities"] else [])
        for k in ("ref", "aa_start", "aa_months", "aa_type", "aa_occupation", "apply_url"):
            if b.get(k) and not a.get(k):
                a[k] = b[k]
        if (b.get("posted") or "") > (a.get("posted") or ""):
            a["posted"] = b["posted"]
        best[key] = a
    return list(best.values()), why


def city(j):
    cs = [re.sub(r"^\d{5}\s+", "", c).split(",")[0].strip() for c in j.get("cities") or [j.get("location") or ""]]
    cs = list(dict.fromkeys(c for c in cs if c))
    return ", ".join(cs[:3]) + (f" +{len(cs) - 3}" if len(cs) > 3 else "")


def write_outputs(rows, report, why, today, raw_n):
    d = today.isoformat()
    os.makedirs(OUT, exist_ok=True)
    cols = ["Rank", "Score", "Verdict", "Type", "Company", "Title", "City", "Start", "Length", "German", "Ad language",
            "Posted", "Found on", "Link", "Apply link", "In tracker"]
    path = os.path.join(OUT, f"internships_DE_{d}.csv")
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(cols)
        for i, j in enumerate(rows, 1):
            w.writerow([i, j["score"], j["verdict"], j["role"], j["company"], j["title"], city(j), j.get("start", ""),
                        j.get("duration", ""), j.get("german", ""), j.get("lang", ""), (j.get("posted") or "")[:10],
                        ", ".join(sorted(j["found_on"])), j["url"], j.get("apply_url", ""), j.get("tracker", "")])
    top = [j for j in rows if not j.get("tracker") and j["score"] >= 38][:60]
    with open(os.path.join(OUT, f"top_DE_{d}.md"), "w", encoding="utf-8") as f:
        f.write(f"# Top internships and Werkstudent jobs in Germany, {d}\n\n"
                f"{len(rows)} matches from {raw_n} postings read; the full list is internships_DE_{d}.csv. "
                f"Rows already in a tracker are left out here.\n\n")
        for i, j in enumerate(top, 1):
            f.write(f"{i}. **{j['company']}** - {j['title']} ({city(j)})  \n   {j['verdict']}  \n   {j['url']}\n")
    with open(os.path.join(OUT, "jobs_de.txt"), "w", encoding="utf-8") as f:
        f.write(f"# ranked by find_de.py on {d}; text after # is a note\n")
        for j in top:
            f.write(f"{j['url']}  # {j['company']} - {j['title']} | {j['verdict']}\n")
    with open(os.path.join(OUT, f"report_DE_{d}.txt"), "w", encoding="utf-8") as f:
        f.write(f"Run {d}: {raw_n} postings read, {len(rows)} kept after filters and de-duplication.\n\nSources:\n")
        for k, v in report["sources"].items():
            f.write(f"  {k:12s} {v['jobs']:6d}  {v['error'] or 'ok'}\n")
        f.write("\nCompany portals:\n")
        for p in sorted(report["portals"], key=lambda x: (bool(not x["error"]), x["company"])):
            f.write(f"  {p['company'][:50]:50s} {p['platform']:15s} {p['jobs']:4d}  {p['error'] or 'ok'}\n")
        f.write("\nDropped by the filters:\n")
        for k, v in why.most_common():
            f.write(f"  {v:6d}  {k}\n")
        by = collections.Counter(s for j in rows for s in j["found_on"])
        f.write("\nKept rows found on: " + ", ".join(f"{k} {v}" for k, v in by.most_common()) + "\n")
        f.write("Verdicts: " + ", ".join(f"{k} {v}" for k, v in
                                         collections.Counter(j["verdict"].split(":")[0] for j in rows).most_common()) + "\n")
    return path


def main():
    global _logf
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true", help="fewer result pages per search")
    ap.add_argument("--only", default="aa,xing,stepstone,indeed,portals", help="comma list of sources")
    ap.add_argument("--linkedin", action="store_true", help="also read LinkedIn's logged-out job search")
    ap.add_argument("--no-ads", action="store_true", help="do not read the ads (no start/German/length)")
    ap.add_argument("--read", type=int, default=None, help="how many top postings to read the ads of")
    ap.add_argument("--rank-only", action="store_true", help="re-rank out/cache/raw_latest.json without fetching")
    a = ap.parse_args()
    today = date.today()
    os.makedirs(CACHE, exist_ok=True)
    _logf = open(os.path.join(OUT, f"run_DE_{today.isoformat()}.log"), "a", encoding="utf-8")
    cfg = _local("config_de.local.json", None) or json.load(open(os.path.join(HERE, "config_de.json"), encoding="utf-8"))
    emps = json.load(open(os.path.join(HERE, "employers_de.json"), encoding="utf-8"))["employers"]
    raw_path = os.path.join(CACHE, "raw_latest.json")
    if a.rank_only:
        saved = json.load(open(raw_path, encoding="utf-8"))
        raw, report = saved["raw"], saved["report"]
    else:
        log(f"collecting from {a.only}{',linkedin' if a.linkedin else ''} ({'quick' if a.quick else 'full'} run)")
        only = set(a.only.split(",")) | ({"linkedin"} if a.linkedin else set())
        raw, report = collect(cfg, emps, only, a.quick)
        json.dump({"raw": raw, "report": report}, open(raw_path, "w", encoding="utf-8"), ensure_ascii=False)
    log(f"{len(raw)} postings collected")
    rows, why = keep_and_merge(raw, cfg, today)
    log(f"{len(rows)} in the field after filters and de-duplication")
    for j in rows:
        rules_de.judge(j, cfg, today)
    rows.sort(key=lambda j: -j["score"])
    if not a.no_ads:
        n = a.read if a.read is not None else cfg["read_ads"]
        adtext.read_all(rows[:n], os.path.join(CACHE, "ads.json"), log)
        for j in rows:
            rules_de.judge(j, cfg, today)
    urls, keys = load_tracker()
    for j in rows:
        same = [st for t, st in keys.get(rules_de.company_key(j["company"]), []) if rules_de.same_title(t, j["title"])]
        j["tracker"] = urls.get(j["url"].rstrip("/")) or urls.get((j.get("apply_url") or "-").rstrip("/")) or \
            (same[0] if same else "")
    rows.sort(key=lambda j: (-j["score"], j["company"]))
    path = write_outputs(rows, report, why, today, len(raw))
    log(f"DONE: {len(rows)} ranked rows -> {path}")
    for k, v in report["sources"].items():
        log(f"   {k:10s} {v['jobs']:6d} {v['error'] or 'ok'}")
    failed = [p for p in report["portals"] if p["error"]]
    if failed:
        log("   portals that failed: " + ", ".join(f"{p['company']} ({p['error']})" for p in failed))


if __name__ == "__main__":
    main()
