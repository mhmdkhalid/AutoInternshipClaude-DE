"""Company career portals, read through the public feeds their job pages use.

One reader per system: Workday, SAP SuccessFactors career sites, SmartRecruiters, Eightfold (Infineon), Avature
(Siemens), BeeSite (Mercedes-Benz), Personio, Greenhouse, Lever, Ashby, Recruitee, Workable, softgarden, d.vinci.
Employers and their portal addresses live in employers_de.json. Readers return the same job dicts as boards.py.
"""
import html, re, time, urllib.parse

from .boards import job
from .net import Gone, curl, get_json, qs

STUDENT = re.compile(r"werkstudent|werkstudierende|working[ -]?student|student|praktik|\bintern\b|internship|"
                     r"praxissemester|abschlussarbeit|bachelorarbeit|thesis|studentische|praxisphase", re.I)
# Germany: country words, the German state codes SuccessFactors puts in its locations, and the cities where the
# target employers have sites. A location naming another country is never taken as German.
GERMANY = re.compile(
    r"germany|deutschland|münchen|munich|muenchen|berlin|hamburg|stuttgart|frankfurt|köln|cologne|"
    r"düsseldorf|dusseldorf|hannover|hanover|leipzig|dresden|karlsruhe|nürnberg|nuremberg|nuernberg|ingolstadt|"
    r"regensburg|augsburg|wolfsburg|braunschweig|\bulm\b|darmstadt|mannheim|aachen|bremen|\bbonn\b|erlangen|"
    r"heilbronn|sindelfingen|böblingen|boeblingen|weissach|friedrichshafen|garching|ottobrunn|taufkirchen|hildesheim|"
    r"lindau|bietigheim|wetzlar|herzogenaurach|schweinfurt|lippstadt|paderborn|bielefeld|dortmund|\bessen\b|bochum|"
    r"duisburg|münster|\bkiel\b|lübeck|rostock|magdeburg|\bjena\b|chemnitz|kassel|göttingen|freiburg|tübingen|"
    r"reutlingen|esslingen|ludwigsburg|pforzheim|kaiserslautern|saarbrücken|mainz|wiesbaden|würzburg|bamberg|"
    r"bayreuth|passau|landshut|rosenheim|kempten|gilching|oberpfaffenhofen|neubiberg|unterschleißheim|gaimersheim|"
    r"neckarsulm|zuffenhausen|rastatt|untertürkheim|immendingen|gifhorn|salzgitter|emden|zwickau|eisenach|dingolfing|"
    r"waldkirch|künzelsau|niedernhall|röthenbach|überlingen|gerlingen|renningen|abstatt|leonberg|schwieberdingen|"
    r"feuerbach|babenhausen|fürth|amberg|\bbühl\b|\bhomburg\b", re.I)
# country and state codes as SuccessFactors writes them ("Friedrichshafen, BW, DE, 88046"): case-sensitive
GERMANY_CODES = re.compile(r"\b(DE|DEU|BW|BY|NI|NW|HE|SN|TH|RP|SL|SH|MV|ST|BB|HB|HH)\b")
NOT_GERMANY = re.compile(r"austria|österreich|\bwien\b|vienna|graz|linz|salzburg|steyr|switzerland|schweiz|zürich|"
                         r"zurich|czech|tschech|poland|polen|hungary|ungarn|romania|rumänien|france|frankreich|spain|"
                         r"italy|portugal|india|china|usa|united states|mexico|brazil|japan|korea", re.I)
FOREIGN_CODES = re.compile(r", (AT|CZ|HU|RO|PL|CH|US|IN|CN|FR|ES|IT|PT|MX|BR|JP|KR|SK|SI|RS|HR|GB|UK|NL|BE)\b")


def in_germany(loc, default=False):
    if not loc:
        return default
    if re.search(r"germany|deutschland", loc, re.I):
        return True
    if NOT_GERMANY.search(loc) or FOREIGN_CODES.search(loc):
        return False
    return bool(GERMANY.search(loc) or GERMANY_CODES.search(loc))


def text(fragment):
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", fragment or ""))).strip()


# ----------------------------------------------------------------------------- the big systems, searched by term
def workday(emp, terms, log):
    host, tenant, site = emp["host"], emp["tenant"], emp["site"]
    seen = {}
    for q in terms:
        offset = 0
        while offset < 400:
            d = get_json(f"https://{host}/wday/cxs/{tenant}/{site}/jobs",
                         {"appliedFacets": {}, "limit": 20, "offset": offset, "searchText": q}) or {}
            posts = d.get("jobPostings") or []
            for p in posts:
                if p.get("externalPath"):
                    seen.setdefault(p["externalPath"], p)
            offset += 20
            if len(posts) < 20 or offset >= (d.get("total") or 0):
                break
            time.sleep(0.2)
    out = []
    for path, p in seen.items():
        if not STUDENT.search(p.get("title") or ""):
            continue
        loc = p.get("locationsText") or ""
        if re.search(r"\d+ (locations|standorte)", loc, re.I):
            try:
                info = (get_json(f"https://{host}/wday/cxs/{tenant}/{site}{path}") or {}).get("jobPostingInfo") or {}
            except Gone:
                continue
            loc = "; ".join([info.get("location") or ""] + (info.get("additionalLocations") or []))
        if in_germany(loc + " " + path):
            out.append(job("portal", emp["company"], p.get("title"), f"https://{host}/{site}{path}", loc,
                           "", portal="workday", posted_text=p.get("postedOn") or ""))
    return out


def successfactors(emp, terms, log):
    """SAP SuccessFactors career sites (jobs.<company>.com/search/?q=...). 25 or 50 rows a page."""
    base = emp["url"].rstrip("/")
    root = re.match(r"https?://[^/]+", base).group(0)
    out = {}
    for q in terms:
        start = 0
        for _ in range(20):
            params = {"q": q, "startrow": start, "locale": emp.get("locale", "de_DE")}
            if emp.get("country_param"):
                params.update(emp["country_param"])
            code, page = curl(f"{base}/search/?" + qs(params))
            if code != 200:
                break
            # two layouts: a results table (rows with a jobLocation cell) and tiles (city and country fields)
            links = list(re.finditer(r'<a\b([^>]*class="jobTitle-link[^"]*"[^>]*)>\s*([^<]+?)\s*<', page))
            rows = {}
            for k, m in enumerate(links):
                h = re.search(r'href="([^"]+)"', m.group(1))
                if not h:
                    continue
                url = urllib.parse.urljoin(root, html.unescape(h.group(1)))
                if url in rows and rows[url][1]:
                    continue
                win = page[m.end():links[k + 1].start() if k + 1 < len(links) else m.end() + 5000]
                loc = re.search(r'class="jobLocation"[^>]*>(.*?)</span>', win, re.S)
                if loc:
                    loc = text(loc.group(1))
                else:
                    loc = ", ".join(text(v) for v in re.findall(
                        r'section-(?:city|location|state|country)-value">(.*?)</div>', win, re.S))
                date = re.search(r'class="jobDate"[^>]*>(.*?)</span>', win, re.S)
                rows[url] = (text(m.group(2)), loc, text(date.group(1)) if date else "")
            added = 0
            for url, (title, loc, posted) in rows.items():
                if url in out:
                    continue
                out[url] = job("portal", emp["company"], title, url, loc, "", portal="successfactors",
                               posted_text=posted)
                added += 1
            start += len(rows) or 25
            if added == 0 or len(rows) < 10:
                break
            time.sleep(0.4)
    return [j for j in out.values() if STUDENT.search(j["title"]) and in_germany(j["location"] + " " + j["url"])]


def smartrecruiters(emp, terms, log):
    out, offset = [], 0
    slug = emp["slug"]
    while offset < 3000:
        d = get_json(f"https://api.smartrecruiters.com/v1/companies/{slug}/postings?limit=100&offset={offset}&country=de") or {}
        batch = d.get("content") or []
        for j in batch:
            if not STUDENT.search(j.get("name") or ""):
                continue
            loc = j.get("location") or {}
            out.append(job("portal", emp["company"], j.get("name"), f"https://jobs.smartrecruiters.com/{slug}/{j.get('id')}",
                           ", ".join(x for x in (loc.get("city"), loc.get("region")) if x) + ", Germany",
                           j.get("releasedDate") or "", portal="smartrecruiters"))
        offset += 100
        if len(batch) < 100 or offset >= (d.get("totalFound") or 0):
            break
        time.sleep(0.3)
    return out


def eightfold(emp, terms, log):
    """Eightfold PCSX (Infineon): 10 positions a page."""
    host, domain = emp["host"], emp["domain"]
    out = {}
    for q in terms:
        start = 0
        while start < 500:
            d = (get_json(f"https://{host}/api/pcsx/search?" + qs({"domain": domain, "query": q, "location": "Germany",
                                                                     "start": start})) or {}).get("data") or {}
            pos = d.get("positions") or []
            for p in pos:
                locs = "; ".join(p.get("standardizedLocations") or p.get("locations") or [])
                url = f"https://{host}" + (p.get("positionUrl") or f"/careers/job/{p.get('id')}")
                if url in out or not re.search(r", DE\b|germany|deutschland", locs, re.I):
                    continue
                ts = p.get("postedTs")
                out[url] = job("portal", emp["company"], p.get("name"), url, locs,
                               time.strftime("%Y-%m-%d", time.gmtime(ts)) if ts else "", portal="eightfold")
            start += 10
            if len(pos) < 10 or start >= (d.get("count") or 0):
                break
            time.sleep(0.3)
    return [j for j in out.values() if STUDENT.search(j["title"])]


def avature(emp, terms, log):
    """Avature (Siemens): HTML result pages, six results each."""
    base = emp["url"].rstrip("/")
    out = {}
    for q in terms:
        offset = 0
        for _ in range(emp.get("max_pages", 15)):
            code, page = curl(f"{base}/SearchJobs/?" + qs({"search": q, "jobRecordsPerPage": 50, "jobOffset": offset}))
            if code != 200:
                break
            arts = page.split('class="article article--result')[1:]
            for a in arts:
                m = re.search(r'href="(https://[^"]+/JobDetail/[^"]+)"[^>]*>\s*([^<]+?)\s*</a>', a)
                if not m:
                    continue
                loc = " ".join(text(x) for x in re.findall(r'list-item-job(?:City|State|Country)">(.*?)</span>', a))
                out.setdefault(m.group(1), job("portal", emp["company"], text(m.group(2)), m.group(1), loc, "",
                                               portal="avature"))
            offset += len(arts)
            if len(arts) == 0 or not any(m.group(1) not in out for a in arts
                                         for m in [re.search(r'href="(https://[^"]+/JobDetail/[^"]+)"', a)] if m):
                break
            time.sleep(0.4)
    return [j for j in out.values() if STUDENT.search(j["title"]) and in_germany(j["location"])]


def beesite(emp, terms, log):
    """BeeSite global job board API (Mercedes-Benz): every German posting, filtered here by title."""
    import json
    api = emp["api"]
    out, first = [], 1
    while first < 6000:
        data = {"LanguageCode": "DE",
                "SearchParameters": {"FirstItem": first, "CountItem": 100,
                                     "MatchedObjectDescriptor": ["PositionTitle", "PositionURI", "PositionLocation.CityName",
                                                                 "PublicationStartDate", "PositionID"]},
                "SearchCriteria": [{"CriterionName": "PositionLocation.Country", "CriterionValue": ["DE"]}]}
        d = get_json(f"{api}/search/?" + qs({"data": json.dumps(data)})) or {}
        res = d.get("SearchResult") or {}
        items = res.get("SearchResultItems") or []
        for it in items:
            o = it.get("MatchedObjectDescriptor") or {}
            if not STUDENT.search(o.get("PositionTitle") or ""):
                continue
            city = ", ".join(l.get("CityName") or "" for l in o.get("PositionLocation") or [])
            out.append(job("portal", emp["company"], o.get("PositionTitle"), o.get("PositionURI"), city,
                           o.get("PublicationStartDate") or "", portal="beesite"))
        first += 100
        if len(items) < 100 or first > (res.get("SearchResultCountAll") or 0):
            break
        time.sleep(0.3)
    # the same posting is often published once per location: keep one per title and city
    return list({(j["title"], j["location"]): j for j in out}.values())


# ----------------------------------------------------------------------------- small boards: the whole board at once
def personio(emp, terms, log):
    for host in ("de", "com"):
        try:
            d = get_json(f"https://{emp['slug']}.jobs.personio.{host}/search.json")
        except Gone:
            continue
        if isinstance(d, list):
            # Personio answers unknown slugs with a fake three-job board starting "SEO Marketing Manager"
            if d and (d[0].get("name") or "").startswith("SEO Marketing Manager") and len(d) <= 3:
                return []
            return [job("portal", emp["company"], j.get("name"), f"https://{emp['slug']}.jobs.personio.{host}/job/{j.get('id')}",
                        j.get("office", ""), j.get("createdAt") or "", portal="personio") for j in d]
    return []


def greenhouse(emp, terms, log):
    d = get_json(f"https://boards-api.greenhouse.io/v1/boards/{emp['slug']}/jobs") or {}
    return [job("portal", emp["company"], j.get("title"), j.get("absolute_url", ""), (j.get("location") or {}).get("name", ""),
                j.get("updated_at") or "", portal="greenhouse") for j in d.get("jobs") or []]


def lever(emp, terms, log):
    for host in ("api.lever.co", "api.eu.lever.co"):
        try:
            d = get_json(f"https://{host}/v0/postings/{emp['slug']}?mode=json")
        except Gone:
            continue
        if d:
            return [job("portal", emp["company"], j.get("text"), j.get("hostedUrl", ""),
                        (j.get("categories") or {}).get("location", ""),
                        time.strftime("%Y-%m-%d", time.gmtime(j["createdAt"] / 1000)) if j.get("createdAt") else "",
                        portal="lever") for j in d]
    return []


def ashby(emp, terms, log):
    d = get_json(f"https://api.ashbyhq.com/posting-api/job-board/{emp['slug']}") or {}
    return [job("portal", emp["company"], j.get("title"), j.get("jobUrl", ""), j.get("location", ""),
                j.get("publishedAt") or "", portal="ashby", text=j.get("descriptionPlain") or "") for j in d.get("jobs") or []]


def recruitee(emp, terms, log):
    d = get_json(f"https://{emp['slug']}.recruitee.com/api/offers/") or {}
    return [job("portal", emp["company"], j.get("title"), j.get("careers_url", ""), j.get("location", ""),
                j.get("published_at") or "", portal="recruitee") for j in d.get("offers") or []]


def workable(emp, terms, log):
    d = get_json(f"https://apply.workable.com/api/v1/widget/accounts/{emp['slug']}?details=true") or {}
    return [job("portal", emp["company"], j.get("title"), j.get("url", ""), j.get("location", "") or j.get("city", ""),
                j.get("published_on") or "", portal="workable") for j in d.get("jobs") or []]


def softgarden(emp, terms, log):
    code, p = curl(f"https://{emp['slug']}.softgarden.io/de/vacancies")
    out = {}
    if code == 200:
        for href, inner in re.findall(r'<a\b[^>]*href="([^"#]*/job/\d+[^"]*)"[^>]*>(.*?)</a>', p, re.S | re.I):
            t = text(inner)
            if 6 <= len(t) <= 200:
                u = urllib.parse.urljoin(f"https://{emp['slug']}.softgarden.io/", html.unescape(href))
                out.setdefault(u.split("?")[0], job("portal", emp["company"], t, u, emp.get("location", ""), "",
                                                    portal="softgarden"))
    return list(out.values())


def dvinci(emp, terms, log):
    d = get_json(f"https://{emp['slug']}.dvinci-hr.com/jobPublication/list.json") or []
    out = []
    for j in d if isinstance(d, list) else []:
        locs = j.get("locations") or j.get("location") or ""
        if isinstance(locs, list):
            locs = ", ".join((l.get("city") or l.get("name") or "") if isinstance(l, dict) else str(l) for l in locs)
        out.append(job("portal", emp["company"], j.get("position") or j.get("jobTitle") or j.get("title"),
                       j.get("jobPublicationURL") or j.get("url") or f"https://{emp['slug']}.dvinci-hr.com/", locs,
                       j.get("publishedAt") or "", portal="dvinci"))
    return out


READERS = {"workday": workday, "successfactors": successfactors, "smartrecruiters": smartrecruiters,
           "eightfold": eightfold, "avature": avature, "beesite": beesite, "personio": personio,
           "greenhouse": greenhouse, "lever": lever, "ashby": ashby, "recruitee": recruitee, "workable": workable,
           "softgarden": softgarden, "dvinci": dvinci}
SEARCHED = {"workday", "successfactors", "eightfold", "avature"}


def read_employer(emp, terms):
    """(jobs, error). Small boards return all postings; only student roles in Germany are kept."""
    fn = READERS.get(emp["platform"])
    if not fn:
        return [], f"no reader for {emp['platform']}"
    try:
        jobs = fn(emp, emp.get("terms") or terms, None)
    except Gone:
        return [], "board not found (404)"
    except Exception as e:
        return [], f"{type(e).__name__}: {str(e)[:80]}"
    keep = [j for j in jobs if j["title"] and STUDENT.search(j["title"])
            and (emp["platform"] in ("smartrecruiters", "beesite", "eightfold") or emp.get("germany_only")
                 or in_germany(j["location"] + " " + j["url"], default=not j["location"]))]
    return keep, ""
