"""Nationwide job boards: Bundesagentur fuer Arbeit (public API), XING, StepStone, Indeed DE, and LinkedIn (opt-in).

Every reader returns a list of job dicts (see job()) and reports progress through log(). XING, StepStone and Indeed are
read as public search pages through curl, slowly (1.5-3 s between pages); each stops on repeated refusals so one
blocked board never stalls the run. LinkedIn is read only with --linkedin, logged out (no account, no cookies),
slowly, and it stops at the first sign of throttling.
"""
import base64, html, json, random, re, time, urllib.parse

from .net import Gone, curl, get_json, qs


def job(source, company, title, url, location="", posted="", **extra):
    return {"source": source, "company": (company or "").strip(), "title": re.sub(r"\s+", " ", title or "").strip(),
            "url": url, "location": (location or "").strip(), "posted": (posted or "")[:10], **extra}


def unesc(s):
    try:
        return json.loads('"' + s + '"')
    except Exception:
        return s


# ----------------------------------------------------------------------------- Bundesagentur fuer Arbeit
AA_LIST = "https://rest.arbeitsagentur.de/jobboerse/jobsuche-service/pc/v6/jobs"
AA_DETAIL = "https://rest.arbeitsagentur.de/jobboerse/jobsuche-service/pc/v4/jobdetails/"
AA_PAGE = "https://www.arbeitsagentur.de/jobsuche/jobdetail/"
AA_KEY = {"X-API-Key": "jobboerse-jobsuche"}


def arbeitsagentur(cfg, log, max_pages=20):
    """Public Jobsuche API. Internship terms are searched as offer type 34 (Praktikum/Trainee), Werkstudent and thesis
    terms as any offer type. Germany only; no location filter, so every city is covered."""
    out = {}
    intern = re.compile(r"praktik|praxis|intern", re.I)
    terms = cfg["terms_internship"] + cfg["terms_werkstudent"] + cfg["terms_thesis"] + cfg["terms_field"]
    searches = [({"was": t, "angebotsart": 34} if intern.search(t) else {"was": t}, t) for t in terms]
    for params, label in searches:
        n_new = total = 0
        for page in range(1, max_pages + 1):
            d = get_json(AA_LIST + "?" + qs({**params, "veroeffentlichtseit": cfg["max_age_days"], "size": 100,
                                             "page": page}), headers=AA_KEY) or {}
            batch = d.get("ergebnisliste") or []
            total = d.get("maxErgebnisse") or total
            for j in batch:
                ref = j.get("referenznummer")
                if not ref or ref in out or j.get("stellenangebotsart") == "AUSBILDUNG":
                    continue
                lk = (j.get("stellenlokationen") or [{}])[0].get("adresse") or {}
                if (lk.get("land") or "DEUTSCHLAND") != "DEUTSCHLAND":
                    continue
                von = ((j.get("eintrittszeitraum") or {}).get("von") or "")[:10]
                posted = ((j.get("veroeffentlichungszeitraum") or {}).get("von") or j.get("datumErsteVeroeffentlichung") or "")
                out[ref] = job("arbeitsagentur", j.get("firma"), j.get("stellenangebotsTitel"), AA_PAGE + ref,
                               lk.get("ort") or "", posted, ref=ref, aa_start=von,
                               aa_months=j.get("befristungInMonaten"), aa_fulltime=j.get("arbeitszeitVollzeit"),
                               aa_type=j.get("stellenangebotsart"), aa_occupation=j.get("hauptberuf") or "")
                n_new += 1
            if len(batch) < 100:
                break
            time.sleep(0.15)
        log(f"Arbeitsagentur {label:32s} total={total} new={n_new} cum={len(out)}")
    return list(out.values())


def arbeitsagentur_text(ref):
    """(text, external_url) of one BA posting. Raises Gone when it was taken down."""
    d = get_json(AA_DETAIL + base64.b64encode(ref.encode()).decode(), headers=AA_KEY, tries=2)
    if not d:
        return None, ""
    return d.get("stellenangebotsBeschreibung") or "", d.get("externeUrl") or d.get("allianzpartnerUrl") or ""


# ----------------------------------------------------------------------------- XING
XING_KEY = re.compile(r'"VisibleJob:[^"]+":\{')


def _xing_objects(page):
    out = []
    for m in XING_KEY.finditer(page):
        i, depth, in_str, esc = m.end() - 1, 0, False, False
        for j in range(i, len(page)):
            ch = page[j]
            if in_str:
                if esc:
                    esc = False
                elif ch == "\\":
                    esc = True
                elif ch == '"':
                    in_str = False
            elif ch == '"':
                in_str = True
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    try:
                        out.append(json.loads(page[i:j + 1]))
                    except Exception:
                        pass
                    break
    return out


def xing(cfg, log, pages_generic=15, pages_field=5):
    out, fails = {}, 0
    generic = cfg["terms_internship"] + cfg["terms_werkstudent"]
    for kw in generic + cfg["terms_field"]:
        n_new = 0
        for page in range(1, (pages_generic if kw in generic else pages_field) + 1):
            q = {"keywords": kw, "location": "Deutschland"}
            if page > 1:
                q["page"] = page
            code, body = curl("https://www.xing.com/jobs/search?" + qs(q))
            time.sleep(1.5 + random.random())
            if code != 200:
                fails += 1
                log(f"   XING HTTP {code} {kw} p{page}")
                if fails >= 5:
                    log("XING keeps refusing - stopped early")
                    return list(out.values())
                time.sleep(15)
                break
            fails = 0
            items = _xing_objects(body)
            added = 0
            for j in items:
                jid = (j.get("id") or "").split(".")[0]
                if not jid or jid in out:
                    continue
                locs = [l.get("city") for l in (j.get("locations") or []) if l.get("city")]
                out[jid] = job("xing", (j.get("companyInfo") or {}).get("companyNameOverride"), j.get("title"),
                               j.get("url") or f"https://www.xing.com/jobs/{jid}",
                               ", ".join(locs) or ((j.get("location") or {}).get("city") or ""),
                               j.get("refreshedAt") or "", apply_url=(j.get("application") or {}).get("applyUrl") or "",
                               until=(j.get("activeUntil") or "")[:10])
                added += 1
            n_new += added
            if not items or added == 0:
                break
        log(f"XING {kw:32s} new={n_new} cum={len(out)}")
    return list(out.values())


XING_DESC = re.compile(r'"__typename":"HtmlDescription","content":("(?:[^"\\]|\\.)*")')


def xing_text(url):
    code, body = curl(url)
    if code in (404, 410):
        raise Gone(url)
    if code != 200:
        return None
    m = XING_DESC.search(body)
    return json.loads(m.group(1)) if m else None


# ----------------------------------------------------------------------------- StepStone
SS_ITEM = re.compile(r'"title":"((?:[^"\\]|\\.)*)","url":"(https://www\.stepstone\.de/stellenangebote--[^"?]+)')


def _slug(s):
    s = s.lower().replace("ä", "ae").replace("ö", "oe").replace("ü", "ue").replace("ß", "ss").replace("c++", "c")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def stepstone(cfg, log, pages_generic=15, pages_field=5):
    out, fails = {}, 0
    generic = cfg["terms_internship"] + cfg["terms_werkstudent"]
    for kw in generic + cfg["terms_field"]:
        n_new = 0
        for page in range(1, (pages_generic if kw in generic else pages_field) + 1):
            # age filter: StepStone's "ag" parameter (age_7 / age_30); without it old ads stay listed for months
            url = f"https://www.stepstone.de/jobs/{_slug(kw)}?" + qs({"ag": "age_30", **({"page": page} if page > 1 else {})})
            code, body = curl(url, timeout=40)
            time.sleep(2.0 + random.random() * 1.5)
            if code != 200:
                fails += 1
                log(f"   StepStone HTTP {code} {kw} p{page}")
                if fails >= 5:
                    log("StepStone keeps refusing - stopped early")
                    return list(out.values())
                break
            fails = 0
            added = 0
            for m in SS_ITEM.finditer(body):
                u = m.group(2)
                if u in out:
                    continue
                win = body[m.end():m.end() + 2500]
                comp = re.search(r'"companyName":"((?:[^"\\]|\\.)*)"', win)
                posted = re.search(r'"datePosted":"([0-9-]{10})', win)
                # an item's location comes before its title in the page data
                lpos = body.rfind('"location":"', max(0, m.start() - 6000), m.start())
                loc = re.match(r'"location":"((?:[^"\\]|\\.)*)"', body[lpos:]) if lpos >= 0 else None
                out[u] = job("stepstone", unesc(comp.group(1)) if comp else "", unesc(m.group(1)), u,
                             unesc(loc.group(1)) if loc else "", posted.group(1) if posted else "")
                added += 1
            n_new += added
            if added == 0:
                break
        log(f"StepStone {kw:32s} new={n_new} cum={len(out)}")
    return list(out.values())


# ----------------------------------------------------------------------------- Indeed DE
INDEED_DATA = re.compile(r'window\.mosaic\.providerData\["mosaic-provider-jobcards"\]=(\{.*?\});\s*window\.mosaic', re.S)


def indeed(cfg, log, pages_generic=8, pages_field=3):
    """Indeed's public search page (15 cards a page). It refused scripts in Nov 2026 and answered again in Dec; when it
    refuses, the run says so and goes on without it."""
    out, fails = {}, 0
    generic = cfg["terms_internship"] + cfg["terms_werkstudent"]
    for kw in generic + cfg["terms_field"]:
        n_new = 0
        for page in range(0, pages_generic if kw in generic else pages_field):
            # no "fromage" (age) parameter: Indeed answers it with HTTP 403; old ads are dropped later by date
            url = "https://de.indeed.com/jobs?" + qs({"q": kw, "l": "Deutschland", "sort": "date", **({"start": page * 10} if page else {})})
            code, body = curl(url, timeout=40)
            time.sleep(2.5 + random.random() * 2)
            m = INDEED_DATA.search(body or "") if code == 200 else None
            if not m:
                fails += 1
                log(f"   Indeed HTTP {code} {kw} p{page + 1}" + ("" if code != 200 else " (no job data - likely a bot check)"))
                if fails >= 4:
                    log("Indeed keeps refusing - stopped early")
                    return list(out.values())
                break
            fails = 0
            try:
                res = json.loads(m.group(1))["metaData"]["mosaicProviderJobCardsModel"]["results"]
            except Exception:
                break
            added = 0
            for r in res:
                jk = r.get("jobkey")
                if not jk or jk in out:
                    continue
                ts = r.get("pubDate")
                posted = time.strftime("%Y-%m-%d", time.gmtime(ts / 1000)) if ts else ""
                out[jk] = job("indeed", r.get("company"), r.get("displayTitle") or r.get("title"),
                              f"https://de.indeed.com/viewjob?jk={jk}", r.get("formattedLocation") or "", posted)
                added += 1
            n_new += added
            if added == 0 or len(res) < 10:
                break
        log(f"Indeed {kw:32s} new={n_new} cum={len(out)}")
    return list(out.values())


# ----------------------------------------------------------------------------- LinkedIn (opt-in, read-only)
LI_SEARCH = "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search"


def _li_strip(s):
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s or ""))).strip()


def linkedin(cfg, log, pages=1):
    """LinkedIn's logged-out job search (the page anyone sees without signing in), 10 cards a page, posted in the last
    30 days. No account, cookies or apply actions: it only reads search results. LinkedIn throttles scripts hard
    (HTTP 429 after one or two quick requests), so only the field searches are run, 12-18 s apart; a refusal gets one
    retry after a minute, and after three refusals the reader stops and keeps what it has. Ads are not opened; the
    application goes through the company's own site."""
    out, refusals = {}, 0
    for kw in cfg.get("terms_linkedin") or cfg["terms_field"]:
        n_new = 0
        for page in range(pages):
            url = LI_SEARCH + "?" + qs({"keywords": kw, "location": "Germany", "f_TPR": "r2592000", "start": page * 10})
            code, body = curl(url, lang="de-DE,de;q=0.9,en;q=0.8")
            if code != 200:
                time.sleep(60)
                code, body = curl(url, lang="de-DE,de;q=0.9,en;q=0.8")
            time.sleep(12 + random.random() * 6)
            if code != 200:
                refusals += 1
                log(f"   LinkedIn HTTP {code} {kw} p{page + 1}")
                if refusals >= 3:
                    log(f"LinkedIn is throttling - stopped early with {len(out)} postings")
                    return list(out.values())
                break
            cards = re.split(r"<li>", body)[1:]
            added = 0
            for c in cards:
                m = re.search(r"urn:li:jobPosting:(\d+)", c)
                if not m or m.group(1) in out:
                    continue
                t = re.search(r'base-search-card__title[^>]*>(.*?)</h3>', c, re.S)
                co = re.search(r'base-search-card__subtitle[^>]*>(.*?)</h4>', c, re.S)
                lo = re.search(r'job-search-card__location[^>]*>(.*?)</span>', c, re.S)
                dt = re.search(r'<time[^>]*datetime="([^"]+)"', c)
                out[m.group(1)] = job("linkedin", _li_strip(co.group(1)) if co else "", _li_strip(t.group(1)) if t else "",
                                      f"https://www.linkedin.com/jobs/view/{m.group(1)}",
                                      _li_strip(lo.group(1)) if lo else "", dt.group(1) if dt else "")
                added += 1
            n_new += added
            if len(cards) < 10 or added == 0:
                break
        log(f"LinkedIn {kw:32s} new={n_new} cum={len(out)}")
    return list(out.values())
