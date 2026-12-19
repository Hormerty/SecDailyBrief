# SecDailyBrief

[![tests](https://github.com/Hormerty/SecDailyBrief/actions/workflows/tests.yml/badge.svg)](https://github.com/Hormerty/SecDailyBrief/actions/workflows/tests.yml)
[![release](https://img.shields.io/github/v/release/Hormerty/SecDailyBrief)](https://github.com/Hormerty/SecDailyBrief/releases/latest)
[![license](https://img.shields.io/github/license/Hormerty/SecDailyBrief)](LICENSE)
[![platforms](https://img.shields.io/badge/platform-Windows%20%7C%20Linux-informational)](#installation)
[![languages](https://img.shields.io/badge/interface-9%20languages-informational)](#what-it-does)

**199 sources in, one e-mail out. Every line traced to its source.**

![The control panel](docs/panel.png)

## Contents

- [What it does](#what-it-does)
- [Why not an RSS reader?](#why-not-an-rss-reader)
- [Connecting the alert channels](docs/ALERTES.md)
- [Editions : plusieurs vues, une seule mécanique](docs/EDITIONS.md)
- [Archive locale datée et vue tendances](docs/ARCHIVE.md)
- [Coûts et exploitation](docs/COUTS-EXPLOITATION.md)
- [Installation](#installation)
- [Principles](#principles)
- [Development](#development): [packaging](#packaging), [versioning](#versioning),
  [continuous integration](#continuous-integration), [encoding](#encoding)
- [Licence](#licence)

## What it does

- **199 sources** (188 feeds and 11 API collectors), including **23 CERT and public-authority advisory feeds**: CERT-FR,
  CERT-EU, NCSC, BSI, CSIRT Italia, INCIBE, CERT.at, NSM, NCSC-FI, NKI, DNSC, SK-CERT and more.
  Foreign advisory titles are **translated to English** by tables written from real titles, not
  guessed vocabulary.
- **Exposure, not just severity**: every CISA KEV entry carries its **remediation deadline**,
  and the forty highest-scoring CVEs of a run are enriched with the **CISA SSVC decision**
  (exploitation, automatable, technical impact) before ranking.
- **Your stack first**: the products you list drive the ranking. A flaw in your firewall
  outranks a theoretical one elsewhere. While you type a product name, a **local clickable
  catalogue** proposes its usual keywords (156 products plus 14 vetted listed companies;
  no network, no model) without overwriting what you typed. Click adds a term to the field;
  “Add / update” still decides what is saved. See [docs/SUGGESTIONS-STACK.md](docs/SUGGESTIONS-STACK.md).
- **Cross-checked, not merely aggregated.** When three independent sources report the same CVE,
  the brief says so (`3 sources`) and raises its rank; a CVE carried by one feed alone is not
  presented as if three outlets had confirmed it. A source that stops answering is counted and
  named in the report rather than silently dropped.
- **Alerts within three hours**, by e-mail, Slack, Discord or Telegram, on top of the daily
  report, and each channel is a checkbox. Each address field explains itself: hover for one
  sentence, click for the step-by-step guide in [docs/ALERTES.md](docs/ALERTES.md).
- **Nine interface languages**: French, English, Dutch, German, Spanish, Italian, Portuguese,
  Hindi, Chinese.
- **Windows and Linux**, both built and tested in CI, and the Linux build verified by hand.
- **Daily e-mail in the formats you tick**: Text, HTML, PDF and JPG are independent checkboxes.
  Text and HTML are alternative bodies; PDF and JPG are attachments. Text + HTML remains the
  default. A JPG report is a numbered set of images; since JPEG cannot carry links, ticking JPG
  also adds the clickable HTML body. If PDF or JPG generation fails, the chosen body format(s)
  still go out without that attachment. Immediate alerts stay in text.
- **The essentials first**: the PDF opens on an “At a glance” strip with the run's counters and
  top three priorities. The local HTML preview gets a compact, escaped version of the same
  overview under a clear “LOCAL PREVIEW — NOTHING SENT” banner; the HTML e-mail keeps the
  engine's original rendering.
- **Preview before any sending setup**: `--preview` or **Voir un aperçu** works with an empty
  sender address, no password and no SMTP settings. It writes `preview.html` and
  `preview.txt`, changes no state and shows that nothing was sent.
- **Several editions, one engine**: an optional `editions.json` names profiles with their own
  recipient, window, format, title or perimeter. `--run --edition direction` and
  `--preview --edition direction` reuse the same verified engine; a named run keeps its own
  state. See [docs/EDITIONS.md](docs/EDITIONS.md); there is no secret in a profile.
- **A dated local archive, seven days**: the reports actually sent are copied under the data
  folder's `archive/` — one JSON per day is the source of truth, and its dated HTML page, the
  text and the index page are rebuilt from it without the engine or a server. The **Archive**
  button opens a date picker checked against the archived dates, a month list that works
  without JavaScript, and previous/next links on every page. Retention is seven dates and
  **Effacer toutes les données locales** removes the archive. See [docs/ARCHIVE.md](docs/ARCHIVE.md).
- **A trends view**: the **Tendances** button draws the seven full days before today (volume,
  critical share in red), the critical share and median, and the top sources — from the
  engine's own `weekly_stats`, `trend_line` and `sources_line`, with the daily series read
  from `stats.db` on the same seven-day window and threshold.
- **Exposure of your versions**: the **My versions** panel records the vendor, product and
  version you run and asks NVD for the CVE that affect that exact CPE, with KEV, SSVC, fixed
  version, end-of-life date and patch lag.

The engine itself lives in [`Sec_Daily_report-`](https://github.com/Hormerty/Sec_Daily_report-)
and is used here **without modifying it**: fetched at a pinned commit, checksummed, and
configured from the outside. [`SOURCES.md`](https://github.com/Hormerty/Sec_Daily_report-/blob/90bd07b0e3277db2dd03a143f30a9736e32d767f/SOURCES.md)
lists every source, and every candidate examined and refused with its measurements.

The program does not run continuously: it wakes up, works for three to six minutes, then
stops. No account, no intermediary server, no telemetry. What it needs in disk, time, network
and optional API keys is listed in [docs/COUTS-EXPLOITATION.md](docs/COUTS-EXPLOITATION.md).

### Exposure of your versions

The **My versions** button opens an inventory of vendor, product and version. The check
resolves the NVD CPE for the version (`cpeName`), lists the CVE that affect it, reads the
CISA KEV and SSVC fields, derives the fixed version from the CPE ranges, and asks
endoflife.date for the latest version of the cycle, the end-of-life date and the patch lag.
It gives a reasoned exposure level, a short summary, actions, the top 15 CVE with the total,
and the request behind each result. The inventory is kept in `actifs.json` in the data
folder; the same check runs as `python -m secdailybrief --exposition`.

If NVD returns no CPE for the product, the check falls back to a 90-day NVD keyword search.
That result is marked approximate, gives no exposure level, and is never presented as a
verdict.

## Why not an RSS reader?

You could follow the same feeds in Inoreader or FreshRSS. Three things would be missing.

- **The titles stay in their original language.** A CERT-FR advisory arrives in French, a
  SI-CERT one in Slovenian, a SK-CERT one in Slovak. A reader shows them as published; this
  program rewrites the advisory formulas from tables written on real titles, so a product name
  survives, and translates the dates inside the title too.
- **"Known exploited" is not a date.** Every CISA KEV entry carries its remediation deadline, and
  the ranking uses the CISA SSVC decision (exploitation, automatable, technical impact) rather
  than publication order.
- **A feed does not know your stack.** The products you list decide what rises to the first
  screen, and an advisory touching one of them triggers an alert within three hours instead of
  waiting for the morning.

A reader shows you everything and lets you decide. This program decides what deserves the first
screen and says why.

## API keys (all optional)

The brief works without any account. Four keys improve it, all entered in **Settings → Advanced
settings**, and all kept in the encrypted store - never in `config.json`.

- **NVD**: 30 lookups instead of 10. Free key at
  [nvd.nist.gov/developers/request-an-api-key](https://nvd.nist.gov/developers/request-an-api-key).
- **GitHub**: 5 000 advisory requests an hour instead of 60. A personal access token with no
  scope is enough.
- **Ransomware.live**: the PRO API instead of the anonymous one.
- **VulnCheck KEV**: the vulncheck.com Community catalogue of vulnerabilities exploited in the
  wild, broader than CISA's and earlier - CVE-2026-140097 was listed there on 1 December, ten
  days before CISA added it. The catalogue is **free**; the terms ask for attribution, which the
  report gives by naming the source. To get a token: create a free account at
  [console.vulncheck.com](https://console.vulncheck.com), then open
  [console.vulncheck.com/settings/tokens](https://console.vulncheck.com/settings/tokens) and
  generate one; paste it here. Without it the source stays silent and nothing else changes; with it, the
  brief reports only what the canaries saw or what ransomware already uses, and never repeats a
  CVE CISA already lists.

## Installation

1. Download an archive from the [published releases](../../releases/latest): `win64` or
   `linux-x86_64`, each in a normal and a portable variant.
2. Extract it wherever you like, then run `SecDailyBrief` (`SecDailyBrief.exe` on Windows).
3. The wizard asks for your language, your sending address and an app password, not your usual
   password. For Gmail: <https://myaccount.google.com/apppasswords>.
4. **Test sending** checks the configuration before saving it, then **Finish** creates the
   scheduled task, either the Windows Task Scheduler or a systemd timer on Linux. The hour you
   pick is this computer's local time; the time zone field below it only decides which day the
   engine treats a report as covering.

![The first-run wizard](docs/wizard.png)

## Principles

- **Nothing is changed on the engine side.** `vendor/veille.py` is downloaded at a precise SHA
  and watched by a checksum; the stack and the configuration are injected from the
  application, before `main()` is called.
- **No monitoring of your machine.** The application reads public feeds and sends an e-mail.
  It reads no document, captures nothing, and transmits nothing to its author.
- **Your settings stay with you**, in `%APPDATA%\SecDailyBrief` on Windows and
  `~/.local/share/SecDailyBrief` on Linux, and are erased from the application itself.

## Development

```bash
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-dev.txt

.venv\Scripts\python.exe tools\fetch_engine.py --sha <commit>   # fetch the pinned engine
.venv\Scripts\python.exe tools\fetch_engine.py --verify         # replay the checksum check

.venv\Scripts\python.exe -m pytest -q

.venv\Scripts\python.exe -m secdailybrief --doctor          # 12 checks on Windows, 13 on Linux; exit 1 on a failure
.venv\Scripts\python.exe -m secdailybrief --doctor --json   # the same checks, for a script or CI
```

### Packaging

Windows:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File build\build.ps1
```

Linux, on a machine whose glibc is no newer than the oldest target:

```bash
PYTHON=python bash build/build.sh
```

A frozen binary requires the glibc of the machine that built it. Built on Ubuntu 26.04 (2.42), the
archive refused to start on Debian 13 (2.41), which is [issue #5](https://github.com/Hormerty/SecDailyBrief/issues/5).
CI therefore builds on ubuntu-22.04, and `SDB_GLIBC_MAX` makes the script fail when a built binary
asks for more than that ceiling, so a runner upgrade breaks the build instead of the first launch.

The script first verifies the engine checksum (a binary embedding an altered engine would be
undetectable once shipped), then produces `dist\SecDailyBrief\` and **two** archives: a normal one,
and a portable one whose `portable.flag` file moves the data into a `data\` folder beside the
executable. Both contain the executable, `README.txt`, `LICENSE`, `NOTICE` and `CHANGELOG.md`; the Windows
archive also carries `uninstall.ps1`, the Linux one `uninstall.sh`.

The script refuses to build if any of the five version declarations disagree: the package,
`pyproject.toml`, the four fields of `build/version.txt`, and the titles of the two archive
READMEs.

### Versioning

Changes accumulate in an `## Unreleased` section at the top of CHANGELOG.md. When a version is
cut, that section becomes the changelog of the release, shipped in both archives, and an empty
one takes its place. The GitHub release page itself lists the merged pull requests
(`--generate-notes`): the two records are complementary, not duplicates.

**One rule, set on 28 November 2026: only the last number moves.** `1.7.8` → `1.7.9` →
`1.7.10`, whether the change is a fix, a new capability or a compatibility break, until the
owner says otherwise. `minor` and `major` still parse, so a mistaken call gets the rule
explained, but both are refused.

**Every publication carries a new number.** A version already published is never republished,
not even after a moved tag: the release job refuses it, and the only re-run it accepts is the
one that completes a draft, which has not been published yet.

```powershell
.venv\Scripts\python.exe tools\bump_version.py patch --dry-run
.venv\Scripts\python.exe tools\bump_version.py patch
```

The script writes the version in all five places that carry it: the package, `pyproject.toml`,
the Windows properties of the executable, and the titles of the two archive READMEs (Windows
and Linux). Hand-editing those is how 1.2.0 shipped with a README announcing 1.1.0.

### Continuous integration

Three workflows live in `.github/workflows/`:

- **`tests.yml`** runs the suite on every push and pull request, on Windows and Linux, after
  checking the engine checksum.
- **`release.yml`** runs on a `v*` tag: it rebuilds the four archives on two runners (Windows and
  Ubuntu 22.04), refuses to continue when the tag and the package version disagree, attaches
  them to the release with a `SHA256SUMS` file, and attests their build provenance (Sigstore).
  Every job checks out the exact `GITHUB_SHA`, and a tag that moved is refused.
- **`codeql.yml`** runs GitHub's static analysis on every push to `main`, every pull request,
  and once a week; its `analyser` check is required before a merge.

Publishing therefore does not depend on a particular workstation. `SDB_PYTHON` and
`SDB_SORTIE` let `build.ps1` use another interpreter and write elsewhere.

### Encoding

Everything is read and written as explicit UTF-8. Two traps met for real, and how each was
handled:

- **Windows PowerShell 5.1**, the one Windows still ships, reads and writes ANSI by
  default. A `Get-Content` / `Set-Content` round trip on a UTF-8 file corrupts it
  (`é` becomes `Ã©`). A source file is never rewritten through this shell: use an editor, or
  an explicit `-Encoding UTF8`.
- **The BOM**: Notepad and `Out-File` produce one, and `json` rejects it. The configuration
  file is therefore read as `utf-8-sig`, which accepts it as well as its absence.

In the code, every `read_text` / `write_text` carries its encoding, and console output goes
through `PYTHONIOENCODING=utf-8` whenever it contains anything beyond ASCII.

**No em dash in prose.** A colon, a comma or parentheses say the same thing, survive every editor
and every mail client, and do not change width from one font to the next.

## Publishing a version

docs/RELEASE.md holds the ordered checklist. Among its manual controls, tools/audit_sortie.py
reads the seven-day journal for repeated errors, checks that SOURCES.md still describes the code,
and lists sources that have stopped producing. It is not called by the release workflows yet: run
it by hand before publishing. A version does not leave while a check fails.

## Licence

Apache License 2.0 : see `LICENSE` and `NOTICE`.

Developed by Hormerty · © 2026
