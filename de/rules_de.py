"""Which postings fit, and how well. Title rules decide the field; ad-text rules read start, German level, duration
and skills. Dates and limits come from config_de.json (or config_de.local.json): the internship window and minimum
length, and the most hours a week for Werkstudent jobs."""
import re
from datetime import date, timedelta

# ----------------------------------------------------------------------------- student level
STUDENT = re.compile(r"werkstudent|werkstudierende|working[ -]?student|student worker|student assistant|praktik|"
                     r"\b[il]ntern\b|\binterns\b|[il]nternship|praxissemester|praxisphase|abschlussarbeit|bachelorarbeit|"
                     r"bachelor ?thesis|bachelorand|thesis|studentische|\bhiwi\b|"
                     r"\bstudent(in|en)?\b|\bstudents\b|studierende", re.I)
NOT_STUDENT = re.compile(r"schülerpraktik|schuelerpraktik|schnupperpraktik|\bfos\b|fos-|ausbildung|azubi|duales studium|"
                         r"dual(er|e|es)? stud|\btrainee\b|vorpraktikum|orientierungspraktikum|berufsorientierung|"
                         r"freiwilliges soziales|bundesfreiwilligen|\bfsj\b|famulatur|pj-|praktisches jahr|"
                         r"referendar|anerkennungsjahr|berufspraktikum|- intern\b|\(intern\)|intern/extern|"
                         r"international sales|personaldisponent|studentenwerk|junior|senior|specialist|"
                         r"umschulung|quereinsteiger|pharmazeut|\bphd\b|doktorand|promotion|postdoc|doctoral|"
                         r"talent pool|talentpool|initiativbewerbung|speculative|unsolicited|für einen tag|schnupper|"
                         r"girls.?day|boys.?day|ferienjob|ferienarbeit|ferialpraktikum|schüler|schueler|technikerarbeit|"
                         r"volontär|volontariat|traineeprogramm", re.I)
AGENCY = re.compile(r"borgen project|jobvalley|jobster|studentpartout|bnn \| jobportal|studitemps|zenjob|simunich|"
                    r"active abroad|praktikumsstellen|campusjäger|univativ|academic work|carpediem", re.I)
MASTER_ONLY = re.compile(r"masterarbeit|masterand|master ?thesis|master student|master's thesis|masterthesis", re.I)
BACHELOR = re.compile(r"bachelor|abschlussarbeit|studienarbeit", re.I)
GRAD = re.compile(r"(?<!under)graduate intern|\bphd\b|doktorand", re.I)

# ----------------------------------------------------------------------------- the field
HIGH = re.compile(r"c\+\+|\bcpp\b|c/c\+\+|software|softwareentwickl|entwickler|developer|\bdev\b|programmier|coding|"
                  r"(?<!wirtschafts)informatik|computer science|\bswe\b|algorithm|"
                  r"\btest|testing|tester\b|\bqa\b|quality assurance|validierung|validation|absicherung|verifikation|"
                  r"verification|simulation|simulink|matlab|\bhil\b|\bsil\b|virtual test|virtuelle|"
                  r"autonom|\badas\b|automated driving|self-driving|fahrerassistenz|fahrfunktion|"
                  r"lidar|perception|sensor ?fusion|sensordatenfusion|requirements|anforderung|"
                  r"model-based|modellbasiert|\bmbse\b|\buml\b|sysml|compiler|toolentwicklung|tool development|"
                  r"automatisiert\w* fahren|sensorverbund|anwendungsentwicklung", re.I)
MEDIUM = re.compile(r"embedded|firmware|mikrocontroller|microcontroller|robot|\bros\b|"
                    r"\bki\b|\bai\b|k\.i\.|künstliche intelligenz|artificial intelligence|machine learning|\bml\b|"
                    r"deep learning|\bllm|genai|gen ai|data|daten|analytics|python|\bsql\b|database|datenbank|"
                    r"cloud|devops|automatisierung|automation|systems? engineering|systementwicklung|"
                    r"system development|computer vision|bildverarbeitung|sensor|radar|kamera|camera|tooling|\btool|"
                    r"scripting|e/e|connectivity|infotainment|\bhmi\b|funktionsentwickl|regelung|\bcontrols?\b|"
                    r"full[- ]?stack|fullstack|backend|back-end|frontend|front-end|android|\bqt\b|"
                    r"\b3d\b|3d-|rekonstruktion|reconstruction|vision|\bslam\b|neural|reinforcement|\bc#|\.net\b|"
                    r"autosar|vehicle software|fahrzeugsoftware|steuergerät|\becu\b", re.I)
NEVER_PM = re.compile(r"produktmanag|product ?manag|product owner|ownership|product portfolio|projektmanag|"
                      r"project manag|projektleitung|projektunterstützung|projektcontrolling|projektkoordination|"
                      r"project coordination", re.I)
NEVER = re.compile(r"support|helpdesk|help desk|administrat|\bsales\b|vertrieb|marketing|\bseo\b|\bsea\b|social media|"
                   r"consult|beratung|banking|lending|payments|einkauf|procurement|purchasing|controll|datenschutz|"
                   r"it-sicherheit|informationssicherheit|cyber|pentest|it security|security|\bsap\b|\berp\b|regulatory|"
                   r"zertifizier|managementsystem|reporting|e-commerce|live-commerce|learning & development|content|"
                   r"scouting|venture|m&a|recruit|\bhr\b|personal|business|operations|change management|transformation|"
                   r"governance|ux research|user & ux|ux/ui|user experience|audience|it-asset|endgeräte|"
                   r"berechtigungsmanagement|nc-programm|kfz-mechatroniker|fahrzeuglackierer|assistenz der|"
                   r"unternehmensentwicklung|fördermanagement|anlaufmanagement|innovationsmanagement|selling|"
                   r"schweiß|schweiss|welding|kommunikation|communications?\b|\bpr\b|finance|finanz|accounting|"
                   r"buchhaltung|steuer|\btax\b|audit|legal|recht|compliance|logistik|logistics|supply chain|"
                   r"werbeagentur|agentur|agency|webdesign|wordpress|shopify|grafik|mediengestalt|redaktion|journalis|"
                   r"customer success|kundenservice|customer service|strategy|strategie|nachhaltigkeit|sustainability|"
                   r"immobilien|facility|real estate|event|breeding|züchtung|pharma|clinical|klinisch|"
                   r"lebensmittel|\bfood|chemie|chemistry|biolog|agrar|agricultur|crop science|leadership|people analytics|"
                   r"behavioral|game artist|3d artist|modeler|master data|customer account", re.I)
HARD = re.compile(r"hardware|elektronik|electronic|elektrotechnik|electrical|hochfrequenz|optoelektronik|"
                  r"signalübertragung|radar|bordnetz|mechanic|mechanik|konstruktion|\bcad\b|\bplm\b|kunststoff|material|"
                  r"additive|composite|metallbau|maschinenbau|batterie|battery|hochvolt|fertigung|manufacturing|"
                  r"produktion|production|montage|assembly|karosserie|verpackung|packaging|lackier|mechatroni|"
                  r"prüfstand|thermo|propulsion|piping|avionics|satellite|launch vehicle|antrieb|powertrain|"
                  r"industrial engineering|arbeitsvorbereitung|lean|prozess|process|environmental|\blca\b|energy|"
                  r"energie|photovoltaik|qualität|quality(?! assurance)|homologation|typprüfung|typzulassung|"
                  r"dokumentation|documentation|\bgis\b|digitalisierung|digitalization|digital transformation|\bit\b|"
                  r"it-|edv|infrastruktur|infrastructure|engineering support|solution engineering|field engineering|"
                  r"ergonomie|forschung|datenmanagement|versicherung|insurance|shopfloor|instandhaltung|prototypenbau|"
                  r"produktentwicklung|product development(?! ?&)|optik\b|optics|einkauf|werkstoff|thermal", re.I)
STRONG_SW = re.compile(r"softwareentwickl|software|c\+\+|c#|\.net\b|programmier|developer|entwickler\b|"
                       r"anwendungsentwicklung|webentwicklung|web development|full-stack|fullstack|backend|frontend|"
                       r"devops|machine learning|data scien|ai engineer|data engineer|computer vision|autonom|\badas\b|"
                       r"fahrerassistenz|automated driving|automatisiert\w* fahren|sensor ?fusion|sensorverbund|"
                       r"perception|simulink|(?<!wirtschafts)informatik|compiler|toolentwicklung|tool development|"
                       r"robot|embedded|firmware|autosar|\bki\b|\bai\b|künstliche intelligenz", re.I)
TEST_SIM = re.compile(r"\btest|testing|tester\b|\bqa\b|quality assurance|qualitätssicherung|validierung|validation|"
                      r"absicherung|verifikation|verification|simulation|digital.twin|matlab|\bhil\b|\bsil\b", re.I)
HW_DOMAIN = re.compile(r"batterie|battery|hochvolt|zelle|cell\b|mechanik|mechanic|motor\b|konstruktion|"
                       r"produktentwicklung|radiation|prüfstand|crash|werkstoff|material|mems|equipment|"
                       r"field testing|feldversuch|druck|pump|hydraul|fluid|ventil|valve|akusti|acoustic|vibration|"
                       r"schwingung|lebensdauer|durability|homologation|kalibrier", re.I)
NONSW_SIM = re.compile(r"fe-simulation|\bfem\b|thermo|machining|mehrkörper|multibody|\bcfd\b|strömung|crash|festigkeit|"
                       r"druckpuls|pulsation|hydraul|pumpe|heat pump|wärmepumpe|fluid|akusti|schwingung|spritzguss|umform|"
                       r"umweltsimulation|oberflächenprüfung|prozesssimulation|fertigungssimulation|logistiksimulation|"
                       r"materialflusssimulation", re.I)
# the focus areas: a title naming one ranks higher
FOCUS = re.compile(r"autonom|\badas\b|automated driving|fahrerassistenz|fahrfunktion|automatisiert\w* fahren|"
                   r"simulation|simulink|carla|\btest|validier|validation|absicherung|verifikation|c\+\+|perception|"
                   r"lidar|sensor ?fusion|embedded|robot|\bros\b|software-in-the-loop|\bsil\b|\bhil\b|"
                   r"machine learning|\bki\b|\bai\b|computer vision", re.I)


def in_field(t):
    """(fit, reason): fit is "High" / "Medium", or None with why the title is outside the field."""
    if NEVER.search(t) and not re.search(r"software ?test|testautomat", t, re.I):
        return None, "not in the field (sales, marketing, HR, business, security, support ...)"
    if NEVER_PM.search(t) and not re.search(r"\btest", t, re.I):
        return None, "product / project management"
    sw = STRONG_SW.search(t)
    if NONSW_SIM.search(t) and not sw:
        return None, "mechanical / thermal / process simulation"
    ts = TEST_SIM.search(t) and not HW_DOMAIN.search(t)
    if HARD.search(t) and not (sw or ts):
        return None, "hardware, mechanical, production or other non-software domain"
    if HIGH.search(t) and (sw or ts or not HARD.search(t)):
        return "High", ""
    if MEDIUM.search(t) or sw:
        return "Medium", ""
    return None, "no technical keyword in the title"


def role_type(t):
    w = re.search(r"werkstudent|werkstudierende|working[ -]?student|student worker|student assistant|studentische|"
                  r"\bhiwi\b", t, re.I)
    p = re.search(r"praktik|\b[il]ntern\b|\binterns\b|[il]nternship|praxissemester|praxisphase", t, re.I)
    th = re.search(r"abschlussarbeit|bachelorarbeit|thesis|bachelorand|masterarbeit|masterand", t, re.I)
    if w and p:
        return "Werkstudent/Praktikum"
    if p:
        return "Praktikum"
    if w:
        return "Werkstudent"
    if th:
        return "Thesis"
    return "Werkstudent"


MANDATORY_TITLE = re.compile(r"pflichtpraktik|praxissemester|praxisphase|mandatory|compulsory|curricular", re.I)


def norm_company(c):
    c = (c or "").lower()
    c = re.sub(r"\b(gmbh|ag|se|kg|kgaa|mbh|co|inc|ltd|llc|group|gruppe|holding|deutschland|germany|europe|"
               r"international|technologies|dienstleistung)\b", " ", c)
    return re.sub(r"[^a-z0-9äöüß]+", "", c)


COMPANY_PREFIX = re.compile(r"^(robert|dr\.? ing\.? h\.?\s?c\.? f\.?|the|firma)\s+", re.I)


def company_key(c):
    c = COMPANY_PREFIX.sub("", (c or "").strip())
    first = re.split(r"[^a-z0-9äöüß]+", c.lower())[0]
    return first if len(first) >= 4 else norm_company(c)


def norm_title(t):
    t = (t or "").lower()
    t = re.sub(r"\(?\b[mwfdx]\s*/\s*[mwfdx]\s*(/\s*[mwfdx*]+)?\)?|\(all genders\)|\(gn\)|all genders?|\(d\)", " ", t)
    t = re.sub(r"ref\w*\d+\w*|\b\d{5,}\b|\(?[mwdfx]\*?in\)?", " ", t)
    return re.sub(r"[^a-z0-9äöüß+]+", "", t)


STOP = set("im in der die das den dem des für fuer und mit zur zum bei von als of the and for in at with to on a an "
           "bereich area field praktikum praktikant praktikantin pflichtpraktikum internship intern werkstudent "
           "werkstudentin working student mwd wmd mfd fmd dmw all genders".split())


def title_words(t):
    t = re.sub(r"\([^)]*\)", " ", (t or "").lower())
    return {w for w in re.findall(r"[a-z0-9äöüß+#]+", t) if w not in STOP and len(w) > 1}


def same_title(a, b):
    """True when two titles name the same role (their word sets overlap by 75 % or more)."""
    x, y = title_words(a), title_words(b)
    return bool(x and y) and len(x & y) / min(len(x), len(y)) >= 0.75


def classify(j):
    """Title-level decision. Returns (keep, reason). On keep it sets j['fit'] and j['role']."""
    t = j["title"]
    if AGENCY.search(j.get("company") or ""):
        return False, "staffing agency / repost"
    student = STUDENT.search(t) or j.get("aa_type") == "PRAKTIKUM_TRAINEE"
    if not student:
        return False, "not a student role"
    if NOT_STUDENT.search(t):
        return False, "school, apprenticeship, trainee, PhD or senior role"
    if MASTER_ONLY.search(t) and not BACHELOR.search(t) and not re.search(r"praktik|intern", t, re.I):
        return False, "master's thesis only"
    if GRAD.search(t):
        return False, "graduate / PhD level"
    fit, reason = in_field(t)
    if not fit and j.get("aa_occupation") and re.search(r"softwareentwickl|informatik|programmier", j["aa_occupation"], re.I) \
            and not NEVER.search(t):
        fit = "Medium"
    if not fit:
        return False, reason
    j["fit"] = fit
    j["role"] = role_type(t) if STUDENT.search(t) else "Praktikum"
    return True, ""


# ----------------------------------------------------------------------------- ad text
DE_WORDS = set("und der die das mit für wir sie ist bei ein eine zur zum im oder dein deine unser unsere du dich ihr ihre "
               "sowie auch als von den dem nicht sich auf werden wird sind hast bist kenntnisse aufgaben profil bieten".split())
EN_WORDS = set("the and you with for our are will your of to in is on as we an be or that this have has from at by team "
               "skills experience work role about what who join looking responsibilities requirements".split())


def language(text):
    words = re.findall(r"[a-zäöüß]+", (text or "").lower())
    de = sum(1 for w in words if w in DE_WORDS)
    en = sum(1 for w in words if w in EN_WORDS)
    if de + en < 12:
        return ""
    share = en / (de + en)
    return "EN" if share >= 0.75 else "DE" if share <= 0.30 else "DE/EN"


def title_language(t):
    low = t.lower()
    de = len(re.findall(r"werkstudent|praktik|abschlussarbeit|studentische|bereich| für | und | im | zur |"
                        r"entwicklung|\(m/w/d\)|\(w/m/d\)|\(w/m/x\)|\(d/m/w\)|unterstützung|schwerpunkt", low))
    en = len(re.findall(r"working student|\bintern\b|internship|thesis| for | and | in the | of |development|"
                        r"\(m/f/d\)|\(f/m/d\)|\(f/m/x\)|\(d/f/m\)|engineer|all genders", low))
    return "EN" if en > de else "DE"


MONTHS = {"januar": 1, "january": 1, "jan": 1, "februar": 2, "february": 2, "feb": 2, "märz": 3, "maerz": 3, "march": 3,
          "mär": 3, "mar": 3, "april": 4, "apr": 4, "mai": 5, "may": 5, "juni": 6, "june": 6, "jun": 6, "juli": 7,
          "july": 7, "jul": 7, "august": 8, "aug": 8, "september": 9, "sept": 9, "sep": 9, "oktober": 10, "october": 10,
          "okt": 10, "oct": 10, "november": 11, "nov": 11, "dezember": 12, "december": 12, "dez": 12, "dec": 12}
MONTH_YEAR = re.compile(r"\b(" + "|".join(sorted(MONTHS, key=len, reverse=True)) + r")\.?\s*(20)?(26|27)\b")
NUM_DATE = re.compile(r"\b(\d{1,2}\.)?\s?(0?[1-9]|1[0-2])[./]\s?(20)?(26|27)\b")
SEMESTER = re.compile(r"\b(sommersemester|sose|summer semester|summer term|ss)\s?(20)?(26|27)\b|"
                      r"\b(wintersemester|wise|winter semester|winter term|ws)\s?(20)?(26)\s?/\s?(20)?(27)\b")
NOW = re.compile(r"ab sofort|nächstmöglich|naechstmoeglich|as soon as possible|\basap\b|immediately|starting now|"
                 r"start now", re.I)
FLEX = re.compile(r"flexibler (start|einstieg|beginn)|flexible start|start(ing)? date (is )?flexible|"
                  r"start(termin|datum|zeitpunkt)? (ist )?flexibel|nach absprache|by arrangement|nach vereinbarung", re.I)
START_CTX = re.compile(r"(ab|from|start|beginn|einstieg|eintritt|starting|beginning|zum|by|ab dem|im|in)\W", re.I)


def start_of(text):
    """(label, first_day or None). label: 'Mar 2027', 'SS 2027', 'now', 'flexible' or ''."""
    low = (text or "").lower()
    found = []
    for m in SEMESTER.finditer(low):
        if m.group(1):
            y = 2000 + int(m.group(3))
            found.append((m.start(), f"SS {y}", date(y, 3, 1)))
        else:
            found.append((m.start(), "WS 2026/27", date(2026, 10, 1)))
    for m in MONTH_YEAR.finditer(low):
        if START_CTX.search(low[max(0, m.start() - 25):m.start()]):
            mo, y = MONTHS[m.group(1)], 2000 + int(m.group(3))
            found.append((m.start(), date(y, mo, 1).strftime("%b %Y"), date(y, mo, 1)))
    for m in NUM_DATE.finditer(low):
        if START_CTX.search(low[max(0, m.start() - 25):m.start()]):
            mo, y = int(m.group(2)), 2000 + int(m.group(4))
            found.append((m.start(), date(y, mo, 1).strftime("%b %Y"), date(y, mo, 1)))
    if found:
        _, label, d = sorted(found)[0]
        return label, d
    if FLEX.search(low):
        return "flexible", None
    return ("now", None) if NOW.search(low) else ("", None)


DURATION = re.compile(r"(?:(?:für|for|dauer|duration|zeitraum|von|of|mindestens|minimum|min\.?|at least)\s*(?:von\s*)?)?"
                      r"(\d{1,2})\s*(?:(?:-|–|bis|to|oder|or)\s*(\d{1,2})\s*)?(monate?n?|months?|wochen|weeks)\b", re.I)


def duration_of(text):
    """(label, min_weeks, max_weeks) of the first internship length the ad names, or ('', None, None)."""
    for m in DURATION.finditer(text or ""):
        a, b, unit = int(m.group(1)), m.group(2), m.group(3).lower()
        weeks = unit.startswith(("woch", "week"))
        if weeks and not 6 <= a <= 40:
            continue
        if not weeks and not 2 <= a <= 12:
            continue
        hi = int(b) if b and int(b) > a else a
        f = 1 if weeks else 4.33
        u = "weeks" if weeks else "months"
        return (f"{a}-{hi} {u}" if hi > a else f"{a} {u}"), a * f, hi * f
    return "", None, None


HOURS = re.compile(r"(\d{1,2})\s*(?:(?:-|–|bis|to)\s*(\d{1,2})\s*)?(?:stunden|std\.?|h|hours)\s*(?:/|pro|per|in der|a|je)\s*"
                   r"(?:woche|week|wk)", re.I)


def hours_of(text):
    """(min, max) weekly hours the ad names, or None."""
    m = HOURS.search(text or "")
    if not m:
        return None
    a = int(m.group(1))
    b = int(m.group(2)) if m.group(2) else a
    return (a, b) if 4 <= a <= 45 else None


GERMAN_FLUENT = re.compile(
    r"(sehr gut\w*|verhandlungssicher\w*|fließend\w*|fliessend\w*|exzellent\w*|hervorragend\w*|ausgezeichnet\w*|"
    r"perfekt\w*|muttersprachlich\w*|stilsicher\w*)\s+(deutsch|kenntnisse der deutschen|kenntnisse in deutsch|"
    r"sprachkenntnisse in deutsch|beherrschung der deutschen)|"
    r"deutsch\w*\s*(:|-|–|\(|auf|in wort und schrift)?\s*(c1|c2|muttersprach|fließend|fliessend|verhandlungssicher|sehr gut)|"
    r"deutsch\w*\s+(und|&|sowie)\s+englisch\w*[^.]{0,40}(fließend|fliessend|verhandlungssicher|sehr gut|c1)|"
    r"(fluent|excellent|very good|business[- ]fluent|native|proficient|full professional)\s+(command of\s+|knowledge of\s+|"
    r"skills in\s+)?(the\s+)?german|german\s*(and english\s*)?(language\s*)?(skills\s*)?(\(|:|-|at|level)?\s*(c1|c2|native|fluent)|"
    r"fluency in (both )?german", re.I)
GERMAN_GOOD = re.compile(r"gute\w*\s+(deutsch|kenntnisse in deutsch|deutschkenntnisse)|deutsch\w*\s*(\(|:|-|auf)?\s*b[12]|"
                         r"good (command of |knowledge of )?(the )?german|german\s*(\(|:|-|at|level)?\s*b[12]|"
                         r"deutsch\w*\s+(und|&)\s+englisch\w*[^.]{0,30}gut", re.I)
GERMAN_PLUS = re.compile(r"(deutsch\w*|german)[^.]{0,60}(von vorteil|wünschenswert|ein plus|nice to have|is a plus|"
                         r"an advantage|advantageous|not required|not mandatory|beneficial|preferred)|"
                         r"(no|not required)[^.]{0,20}german", re.I)


def german_of(text, lang):
    if GERMAN_PLUS.search(text or ""):
        return "German a plus only"
    if GERMAN_FLUENT.search(text or ""):
        return "asks very good/fluent German"
    if GERMAN_GOOD.search(text or ""):
        return "asks good German (B1/B2)"
    if lang == "EN":
        return "English ad, German not named"
    return ""


MANDATORY = re.compile(r"pflichtpraktik|praxissemester|praktisches studiensemester|praxisphase|mandatory internship|"
                       r"compulsory internship|required internship|curricular internship|obligatory internship|"
                       r"im rahmen (deines|ihres|des) studiums", re.I)
LACK = [("CAN/CANoe", r"\bCAN\b|CANoe|CANalyzer"), ("AUTOSAR", r"(?i)autosar"), ("Linux", r"(?i)\blinux\b"),
        ("ROS", r"(?i)\bros2?\b"), ("C#", r"(?i)c#|\.net\b"), ("Docker/K8s", r"(?i)docker|kubernetes"),
        ("dSPACE", r"(?i)dspace"), ("Führerschein", r"(?i)führerschein|driver'?s licen")]


def read_text(text):
    """Everything the ranking needs from an ad's text."""
    lang = language(text)
    start, start_day = start_of(text)
    dur, wmin, wmax = duration_of(text)
    return {"lang": lang, "start": start, "start_day": start_day.isoformat() if start_day else "",
            "duration": dur, "weeks_min": wmin, "weeks_max": wmax, "hours": hours_of(text),
            "german": german_of(text, lang), "mandatory": bool(MANDATORY.search(text or "")),
            "lack": [n for n, p in LACK if re.search(p, text or "")]}


# ----------------------------------------------------------------------------- ranking
def judge(j, cfg, today):
    """Score (higher is better), one-line verdict and flags for one kept posting."""
    t, role = j["title"], j["role"]
    frm = date.fromisoformat(cfg["internship_from"])
    until = date.fromisoformat(cfg["internship_until"])
    min_w = cfg["internship_min_weeks"]
    latest_start = until - timedelta(weeks=min_w)
    ad = j.get("ad") or {}
    score, notes, flags = 0, [], []

    score += 30 if j["fit"] == "High" else 18
    focus = FOCUS.findall(t)
    if focus:
        score += 10
    mandatory = MANDATORY_TITLE.search(t) or ad.get("mandatory")
    internship = role in ("Praktikum", "Werkstudent/Praktikum")
    if role == "Praktikum":
        score += 22 if mandatory else 16
    elif role == "Werkstudent/Praktikum":
        score += 18
    elif role == "Werkstudent":
        score += 12
    else:
        score += 2
        flags.append("thesis - for later, not the Praxissemester")

    # start (internships only: a Werkstudent job can start now)
    start_label, sday = ad.get("start") or "", ad.get("start_day")
    if not start_label and j.get("aa_start") and j.get("posted") and j["aa_start"] > j["posted"][:10]:
        d = date.fromisoformat(j["aa_start"])
        if (d - date.fromisoformat(j["posted"][:10])).days > 21:
            start_label, sday = d.strftime("%b %Y"), d.isoformat()
    j["start"] = start_label
    if internship:
        if sday:
            d = date.fromisoformat(sday)
            if frm - timedelta(days=20) <= d <= latest_start:
                score += 15
                notes.append(f"starts {start_label}")
            elif d < frm - timedelta(days=20):
                score -= 8
                flags.append(f"starts {start_label} - ask if mid-Feb 2027 works")
            else:
                score -= 25
                flags.append(f"starts {start_label} - too late for 20 weeks by Oct")
        elif start_label in ("now",):
            score -= 4
            flags.append("starts now - ask if mid-Feb 2027 works")
        elif start_label == "flexible":
            score += 8
            notes.append("flexible start")
        else:
            flags.append("start not stated")

    # length (internships only)
    wmin, wmax = ad.get("weeks_min"), ad.get("weeks_max")
    if wmin is None and j.get("aa_months"):
        wmin = wmax = j["aa_months"] * 4.33
        ad.setdefault("duration", f"{j['aa_months']} months")
    j["duration"] = ad.get("duration") or (f"{j['aa_months']} months" if j.get("aa_months") else "")
    if internship and wmin is not None:
        stay = (until - frm).days / 7
        if wmax < min_w - 0.5:
            score -= 14
            flags.append(f"only {j['duration']} - you need {min_w} weeks")
        elif wmin > stay + 1:
            score -= 6
            flags.append(f"{j['duration']} - longer than you can stay (to Oct 2027)")
        else:
            score += 5

    # Werkstudent hours
    hrs = ad.get("hours")
    if role in ("Werkstudent", "Werkstudent/Praktikum") and hrs and hrs[0] > cfg["werkstudent_max_hours"]:
        score -= 10
        flags.append(f"asks {hrs[0]}+ h/week")

    # language
    g = ad.get("german") or ""
    lang = ad.get("lang") or title_language(t)
    j["lang"] = lang
    if g == "asks very good/fluent German":
        score -= 10
        flags.append("asks sehr gute/verhandlungssichere German")
    elif g in ("German a plus only", "English ad, German not named"):
        score += 8
    elif g == "asks good German (B1/B2)":
        score += 2
    elif lang == "EN":
        score += 5
    j["german"] = g or ("German ad, level not read" if lang == "DE" and not ad else "")

    # freshness and employer
    if j.get("posted"):
        try:
            age = (today - date.fromisoformat(j["posted"][:10])).days
            score += 5 if age <= 14 else 2 if age <= 30 else -6 if age > 90 else 0
        except ValueError:
            pass
    if any(k in (j.get("company") or "").lower() for k in cfg["target_employers"]):
        score += 5
    if ad.get("closed"):
        score -= 50
        flags.insert(0, "posting looks closed")
    if ad.get("lack"):
        notes.append("asks " + "/".join(ad["lack"][:3]))

    area = "; ".join(sorted({f.lower() for f in focus})[:2]) if focus else ("software" if j["fit"] == "High" else "tech")
    kind = {"Praktikum": "Pflichtpraktikum" if mandatory else "Praktikum", "Werkstudent/Praktikum": "WS/Praktikum",
            "Werkstudent": "Werkstudent", "Thesis": "Thesis"}[role]
    label = "Strong" if score >= 70 else "Good" if score >= 52 else "Check" if score >= 38 else "Weak"
    j["score"] = score
    j["flags"] = flags
    j["verdict"] = f"{label}: {kind}, {area}" + ("; " + "; ".join(notes) if notes else "") + \
                   ("; " + "; ".join(flags) if flags else "")
    return j
