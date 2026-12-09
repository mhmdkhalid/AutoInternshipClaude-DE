# AutoInternshipClaude-DE

A German version of [AutoInternshipClaude](https://github.com/pqthangv/AutoInternshipClaude) by Thang Phung (MIT).
It finds student jobs in Germany and ranks them against your dates and field:

- a **Pflichtpraktikum / Praxissemester** in a time window you set, with a minimum length;
- **Werkstudent** jobs, up to the hours a week you set;
- **Abschlussarbeit / Bachelorarbeit** postings;
- anywhere in Germany, in the fields the search terms and title rules cover (out of the box: software, testing,
  simulation, ADAS / automated driving, embedded / automotive software and technical AI).

## Setup

1. Copy `de/config_de.json` to `de/config_de.local.json` and set your dates, hours and search terms.
2. Optional: copy `de/local_de.example.json` to `de/local_de.json` and name your tracker files, so postings you
   already applied to are marked.
3. Optional, for the application skill: copy `internship-application/local.example.md` to
   `internship-application/local.md` with your CV masters and tracker.

These local files are in `.gitignore`, so your own details never end up in the repository.

## Find postings: one command

```powershell
cd de
py -3.12 find_de.py
```

`--quick` reads fewer result pages (about 10 minutes instead of 20-40). `--rank-only` re-ranks the last results
after you change your config. `--only aa,portals` limits the sources. `--no-ads` skips reading the ads.
`--linkedin` adds LinkedIn's logged-out search (off by default, adds about 10 minutes; see Sources).

Results are written to `out\`:

| File | What it is |
|---|---|
| `internships_DE_<date>.csv` | every match, best first (opens in Excel; `;` separated): verdict, type, company, title, city, start, length, German level, ad language, posted, sources, link, apply link, already in a tracker |
| `top_DE_<date>.md` | the best 60 not yet in a tracker, one line each |
| `report_DE_<date>.txt` | what each source and portal returned, which failed and why, what the filters dropped |
| `jobs_de.txt` | ranked links for the skill's batch mode |

### Sources

| Source | How | Notes |
|---|---|---|
| Bundesagentur für Arbeit | public Jobsuche API | all of Germany; offer type Praktikum for internship terms; ad text, start and length read from the API |
| XING | public search pages | slow on purpose (1.5-2.5 s per page) |
| StepStone | public search pages | slow on purpose |
| Indeed DE | public search pages | refused scripts in November 2026, answered again in December; ad pages are not read |
| LinkedIn (only with `--linkedin`) | the logged-out search page anyone sees without signing in | no account or cookies; 14 field searches (`terms_linkedin` in the config), one page each, 12-18 s apart; LinkedIn refuses some requests (HTTP 429), and after three refusals the reader stops and keeps what it has. Ads are not opened, so start, length and German level stay empty for LinkedIn-only rows; apply through the company's own site |
| Company portals | the feeds their job pages use | `de/employers_de.json`: Mercedes-Benz (BeeSite), Volkswagen Group incl. CARIAD/Audi/MAN (SuccessFactors), ZF, Schaeffler, AVL, Festo (SuccessFactors), Infineon (Eightfold), Siemens (Avature), Bosch, Continental, AUMOVIO, ALTEN (SmartRecruiters), Valeo, Airbus, NXP, Magna, Intel, NVIDIA (Workday), and about 40 smaller tech firms (Personio, Greenhouse, Lever, Ashby, Recruitee, Workable) |

Left out, with the reason:

- **LinkedIn by default**: it throttles scripts (HTTP 429 after one or two quick requests) and its terms ban
  automated tools, so it runs only when you add `--linkedin`. Its postings are mostly reposts of ads the other
  sources already carry; a test found 20 postings from 3 searches, one search refused.
  Easy Apply is never used.
- **BMW** (bmwgroup.jobs refuses the connection from scripts), **Audi's own site** and **Elektrobit** (JavaScript
  apps without a public feed), **Porsche AG** (rexx portal that loads results by script), **MAHLE, Würth Elektronik,
  Diehl, SEG Automotive, IAV, Bertrandt, EDAG** (no readable feed found), **Siemens Healthineers** (its Workday board
  is US-only). Their postings still come in through the Arbeitsagentur, XING, StepStone and Indeed.
- **Siemens**: its search ignores paging, so it is searched with 40 narrow terms (six hits each).

### Ranking

`de/rules_de.py` keeps student roles in the field (title rules from the earlier job lists) and drops marketing, SEO,
sales, HR, consulting, security, project management, hardware/mechanical-only and pure web-agency roles. For the best
600 it reads the ad and scores: field and focus area (ADAS, simulation, testing, C++, embedded, AI), role type
(Pflichtpraktikum first), start (inside your window?), length (long enough?), Werkstudent hours, German level
("sehr gute/verhandlungssichere Deutschkenntnisse" is flagged and costs points, never dropped), freshness and
target employers. Verdicts: **Strong**, **Good**, **Check**, **Weak**.

## Applying

The `internship-application` skill (adapted, for Claude Code) tailors a CV from your masters (named in
`internship-application/local.md`), writes a letter only where the form takes one, fills the form, and
**submits only after you say yes to that one application** (`internship-application/references/submitting.md`).
There is no automatic or blanket submission: the original Fill all / Submit / auto modes are switched off. It never
creates accounts, types passwords, solves CAPTCHAs or uses LinkedIn.

The AutoInternship Chrome extension (`autointernship/`) is unchanged; it fills predictable fields and never clicks
Submit itself.

## Requirements

Python 3.12 (`py -3.12`), standard library only for the finder; curl (Git for Windows or Windows' own). The application
skill runs in [Claude Code](https://claude.com/claude-code).
