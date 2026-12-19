# Changelog

## Unreleased

Changes accumulate here between two versions. When one is cut, this section becomes the release notes and a new empty one takes its place: nothing gets lost, and nobody has to reconstruct what happened since the last tag.

## 1.8.71, 19 December 2026

### Changed

- PDF colors and title alignment: the document title and every top-level section heading
  are centered in a stronger sky-blue framed band; the main title is dark blue. Critical
  alerts get a red dot and a red **CRITICAL** badge with white lettering, active alerts an
  orange **ACTIVE** badge, and important alerts a pale amber badge. The text report stays
  unchanged and HTML/JSON remain escaped.
- A regression test checks badge colors, escaping and that free paragraphs are not
  decorated. The main title and section frames were reviewed visually on page 1 and the
  YOUR STACK / EUROPEAN FOCUS page.

### Tests

- 703 tests: 679 passed and 24 skipped on Windows; 695 passed and 8 skipped under Linux.

## 1.8.70, 19 December 2026

### Changed

- PDF top-level section headings (**TOP PRIORITIES TODAY**, **ALERTS & VULNERABILITIES**,
  **YOUR STACK (…)**, **EUROPEAN FOCUS (IBM FOOTPRINT)**, etc.) are now enclosed in a
  pale-blue bordered frame with internal padding and more space around. This answers the
  `YOUR STACK` screenshot; the dark source-origin bands underneath remain a separate
  hierarchy level.
- Regression test covers the framed `YOUR STACK` title. Visual review of the 19 December
  report confirms pages 1 (TOP PRIORITIES), 25 (YOUR STACK / EUROPEAN FOCUS) and 28
  (footer frame + centered signature) remain 28 pages.

### Tests

- 702 tests: 678 passed and 24 skipped on Windows; 694 passed and 8 skipped under Linux.

## 1.8.69, 19 December 2026

### Changed

- PDF footer: the **EXPLOITED BY VENDOR** and **TREND (previous 7 days)** statistics now
  share one bordered, lightly tinted panel at the end of the report. The
  `Generated automatically by SecDailyBrief` signature is centered, larger and dark blue
  above the page footer line.
- PDF country directory: `NATIONAL CERT & TRUSTED SOURCES` entries use a compact 7.2 pt
  font (9.2 pt leading) with a darker slate colour, so the long list is less dominant
  while staying legible and clickable. A regression test checks the frame, signature
  centering/emphasis and smaller country style.

### Tests

- 701 tests: 677 passed and 24 skipped on Windows; 693 passed and 8 skipped under Linux.

## 1.8.68, 19 December 2026

### Changed

- PDF readability: each source-origin heading (`== Source (n) ==`) is now a full-width
  dark-blue band with white text, more space above and below, so origins stand out from
  the alert rows that follow. Country rubrics and top-level sections keep their own
  smaller/plain hierarchy. A regression test asserts the band's background, contrast,
  spacing and border.
- Visual review on the 19 December report: source bands readable on pages 2 and 10; the
  document grows from 27 to 28 pages because of the added breathing room.

### Tests

- 700 tests: 676 passed and 24 skipped on Windows; 692 passed and 8 skipped under Linux.

## 1.8.67, 19 December 2026

### Changed

- PDF first-page header: the **AT A GLANCE** card now encloses the counters together
  with the window line, the engine totals, TTP/actors, source errors, silent sources,
  broken sources and moved feeds. These diagnostic lines are removed from the body so
  they are not duplicated outside the frame.
- A regression test checks that the outer report table carries a visible box and contains
  all diagnostics. Windows 675 passed / 24 skipped; Linux 691 passed / 8 skipped (699 tests).

## 1.8.66, 18 December 2026

### Fixed

- Windows preview: `preview.txt` replacement now retries briefly when `os.replace` hits a
  transient `PermissionError` because another process holds the destination open. If the
  lock persists, the old file is kept and the temporary is removed.
- Temporarily disabled RSS sources are excluded from persisted `source_statuses` too:
  CERT Santé no longer appears as a broken source in the daily log or report banner while
  it remains disabled, even though its old database row is retained for re-enabling.
- Engine PR #63 merged in `90bd07b0e3277db2dd03a143f30a9736e32d767f`; re-pinned here.

## 1.8.65, 18 December 2026

### Fixed

- PDF layout of the Orca section: section, source and rubric headings are now kept with the
  first following entry instead of being left alone at the bottom of a page. This also
  applies to the other report sections.
- Orca source labels are truncated on a word boundary without a dangling colon; each original
  source URL sits on its own line. Engine PR #62 merged in
  `664c4021cdc0770a87cd36251ebd81f61974a4e4` and is re-pinned here.

### Tests

- 698 tests: 674 passed and 24 skipped on Windows; 690 passed and 8 skipped under Linux.

## 1.8.64, 18 December 2026

### Changed

- **CERT Santé (FR) temporarily disabled** after the ANS portal migration made its official RSS
  answer with an Incapsula anti-bot HTML page instead of XML. The source stays catalogued but
  is skipped by daily collection, alert mode, feed checking and silence detection. Active
  sources: 198 of 199. Engine PR #61 merged in `2801f443f5823232b4d3107500576ab5f722b794`,
  re-pinned to the 353 624-byte vendor. Remove `disabled` once the feed is readable again.

## 1.8.63, 18 December 2026

### Fixed

- Erasing all local data also removes `orca_state.json`, the persistent collector state
  introduced with Orca. The erase-list regression covers the new file explicitly.

## 1.8.62, 18 December 2026

### Changed

- The compact "AT A GLANCE" block in the HTML preview and the PDF now shows only the five
  counters and the detail line. The duplicated “Top priorities” list was removed from that
  block because the priorities remain fully described in the report itself.

## 1.8.61, 18 December 2026

### Fixed

- Orca rendering: its bold/code Markdown markers are removed from the plain-text/HTML
  summary and long source labels are cut at 80 characters with an ellipsis instead of
  mid-word. Engine PR #60 merged in `af14a00246eb1c69343a5e95aa1b8a7c412d39df` and re-pinned
  (353 059-byte vendor).

## 1.8.60, 18 December 2026

### Fixed

- Orca hardening: malformed third-party records (non-list `type`/`sources`, non-string
  title/summary, or unexpected parser errors) are skipped or reported as a source error
  instead of interrupting the daily report. Engine PR #59 merged in
  `e3fe3c6b7b167591b79bc64d81bc87c2afad205c`, re-pinned to the 352 848-byte vendor.

## 1.8.59, 18 December 2026

### Added

- **AI incidents in the daily report only**: the engine reads the CC BY 4.0 Orca AI Incident
  Archive at the resolved `main` SHA, validates its shape and filters to incident/vulnerability,
  confidence A/B, undisputed and confirmed AI involvement. Each item shows its summary,
  confidence, kind, version, commit and original sources; its editorial severity is never
  turned into our criticality score. Orca is not counted among the 199 sources, never enters
  alert mode and keeps its own durable state by record id and content hash in
  `orca_state.json`. First run seeds the state without flooding; only shown items advance it.
- Engine merged by PR #58 at `502c0b480e564138d0d2fabfb0335e324cae2321`, re-pinned in the app.
  The compatibility test was red on the previous pin and is green on the 352 375-byte vendor.

### Tests

- 696 tests: 672 passed, 24 skipped on Windows; 688 passed, 8 skipped under Linux.

## 1.8.58, 18 December 2026

### Added

- **A dated local archive (seven days)**: after a successful daily run, the sent
  `rapport.html` / `rapport.txt` are archived under `archive/` as `AAAA-MM-JJ.json`
  (source of truth) plus rendered dated HTML/txt pages and an index page. The **Archive**
  button rebuilds the view from the JSON without the engine and opens a date picker
  (checked against the archived dates), a month list that works without JavaScript, and
  previous/next links. Retention is seven dates; the erase action removes `archive/`. Named
  editions and previews are not archived. See `docs/ARCHIVE.md`.
- **A trends view**: the **Tendances** button draws the seven full days before today —
  daily volume with the critical share in red, critical share and median, top prolific and
  critical sources — from the engine's `weekly_stats` / `trend_line` / `sources_line`,
  reading the daily series from `stats.db` on the same seven-day window and
  `CRITICAL_THRESHOLD`.
- New tests: `tests/test_archive_tendances.py` (archive retention, index revalidation,
  rebuild without the engine, rejected dates, trends series, runner archiving on success
  only) and four panel smoke tests.

### Fixed

- Security audit of 18 December 2026: `--doctor --json` still emits a valid report when
  `config.json` is malformed, and the doctor reads the secret and perimeter of the requested
  data directory rather than the global profile. `--exposition` is recognized as a no-dialog
  CLI mode, and pre-validation errors from `--run`, `--preview`, `--alerte` and named editions
  are written to stderr instead of leaving code 2 silent.
- Named-edition state is materialized only after the instance lock is acquired. A preview no
  longer creates or mutates `etats-editions/NAME/`, and removing a profile's perimeter deletes
  its stale perimeters file. `--exposition` uses the documented legacy `nvd_api_key` from
  `config.json` when the encrypted store has none. A missing Unicode PDF font now logs its
  Helvetica fallback, and priority links drop trailing punctuation.
- Multi-line RSS titles are normalized to one line by the engine. Merged in
  `ce1aab75402fc59a70c16473ef140dd86debc87f` (PR #57) and re-pinned; the application
  compatibility test is red on `fdd0f84` and green on the new vendor.

### Tests

- 695 tests: 671 passed, 24 skipped on Windows; 687 passed, 8 skipped under Linux.

## 1.8.57, 17 December 2026

### Added

- The PDF opens on an “At a glance” block: item, CVE, critical, important and source counters,
  followed by up to three priorities. It is read from the engine's own header; an unexpected
  header leaves the PDF unchanged instead of inventing numbers.
- The local HTML preview receives the same compact overview under an explicit
  “LOCAL PREVIEW — NOTHING SENT” banner, with escaped titles and only http(s) priority links.
  The HTML sent by e-mail keeps the engine's original rendering.
- Preview works before any delivery setup: `--preview` and the window's preview button no longer
  require a sender, recipient, SMTP settings or password, while timezone, window and format are
  still validated. The window says that the preview was written and no e-mail was sent.
- Named edition profiles in `editions.json` (`--run --edition NAME` or `--preview --edition NAME`):
  optional title, recipient, window, format and perimeter; strict validation, no secret, local
  preview file `preview-NAME.html`, and isolated state under `etats-editions/NAME/` so two
  editions can run the same day. Local data erasure removes profiles, states and named previews.
  See `docs/EDITIONS.md`.
- `docs/COUTS-EXPLOITATION.md` records measured installation/data footprints, runtime, network
  and optional API quotas, what is free, and what can vary the bill.

### Tests

- 658 tests: 634 passed, 24 skipped on Windows; 650 passed, 8 skipped under Linux.

## 1.8.56, 17 December 2026

### Fixed

- Engine security audit of 17 December 2026 (C-2): `MAX_EMAIL_BYTES` now defaults to
  8 000 000 bytes, the production workflow no longer disables it, and a report still above
  the cap after reduction is not sent. Merged as `fdd0f84152dc2e29d330bbb6b15484108dd7a716`
  (PR #56) and re-pinned; `vendor/veille.py` is now 343 018 bytes. A failed send leaves the
  day open; preview remains available.

### Tests

- 630 tests: 606 passed, 24 skipped on Windows; 622 passed, 8 skipped under Linux.

## 1.8.55, 17 December 2026

### Fixed

- External audit of 16 December 2026, pass 3. Application: the NVD key no longer follows a
  redirect, the JSON reply is read as a bounded stream, the endoflife slug is validated, the
  version order handles suffixes and pre-releases, CPE wildcards are refused, the local erase
  removes `actifs.json`, the PDF font fallback continues after a bad font, secrets are restored
  after a failed settings write, email addresses are ASCII, the VulnCheck doctor does not
  follow redirects and the NVD rate limit is locked across threads. PDF failure stays non
  blocking and keyword exposure stays explicitly approximate.
- Engine: merged as `1980c338` (PR #55) and re-pinned with the compatibility tests that fail
  on the old copy: IPv6 transition and DNS-rebinding protection, proxy use without local DNS,
  HTTPS-only VulnCheck backups, directory-fsync tolerance, `O_NOFOLLOW` lock, hashed-only
  workflow installs. `vendor/veille.py` now matches `1980c338` (341 750 bytes).
- Documentation, complement of 17 December 2026: README and release checklist present
  `audit_sortie.py` as a manual control not called by a workflow; the README now links
  `SOURCES.md` at the pinned engine commit; SECURITY.md and launch.md state the keyring and
  checksum limits precisely; a docs test keeps the SOURCES link on the pinned commit.
- Daily PDF of 17 December 2026: emojis and flags absent from DejaVuSans become readable
  labels (`[CRITICAL]`, `[NEW]`, `[FR]`...), Markdown heading markers become real styles,
  URLs are clickable and oversized ones wrap in measured fragments, entries stay together
  across page breaks, and pages carry a footer, a running title and section bookmarks.
- `format_rapport = pdf` is now exclusive: when the PDF is built, the e-mail carries only the
  PDF attachment and the report is no longer repeated as text and HTML. Headers are preserved;
  if PDF generation fails, the original text/HTML message goes out without attachment.

### Tests

- 629 tests: 605 passed, 24 skipped on Windows; 621 passed, 8 skipped under Linux.

## 1.8.54, 16 December 2026

### Added

- Optional PDF attachment for the daily e-mail: `format_rapport` = `texte` (default) or `pdf`.
  The body keeps its text and HTML parts; alerts stay text; if the PDF fails the mail leaves
  without the attachment and the log says why.
- Exposure mode: `actifs.json` (name, vendor, product, version), CPE resolution through NVD,
  CVE query on the exact-version CPE, KEV, SSVC, fixed version and vendor-advisory links.
  endoflife.date supplies the latest version of the cycle, the end-of-life date and the patch
  lag. Available from `--exposition` and from the "My versions" panel (add, delete, check).
  The report gives a motivated exposure level, a short executive summary, actions taken from
  the facts (KEV deadlines, end of life, latest version), the top 15 CVEs with the total, and
  the NVD and endoflife.date requests behind the result.
  When NVD returns no CPE for the product, the check falls back to a 90-day keyword search
  (`keywordSearch`), explicitly marked approximate: no exposure verdict is drawn from it.

### Tests

- 601 tests: 578 passed, 23 skipped on Windows; 593 passed, 8 skipped under Linux. `reportlab`
  5.1.3 is declared in `pyproject.toml`, `requirements.txt` and the CI lock with its hashes.

## 1.8.53, 16 December 2026

### Fixed

- External audit of 15 December 2026. A15-M2: the keyring is restored after a failed secret
  write. A15-M3: perimeter validation applies the engine rules. A15-L1: the secret pipe is
  written off the caller's thread. A15-L2: `ecrire_atomique` fsyncs the directory on POSIX.
  A15-L8: the documentary guard catches "198 security sources". A15-M4 (engine):
  `liens_affiches` no longer counts `top_priorities(groups)`.
- Engine re-pinned to `2b49056`, 336 770 bytes, `sha256 bb6c81c3...`, with the compatibility
  test that fails on the old copy. Engine PR #54 merged as `2b49056`.

### Added

- `docs/RELEASE.md`: external-audit triage rules 2, 3, 8, 9, 10 and 11 (verify the report's own
  claims, correct in the same pass, work on HEAD, keep the trace, counters follow the fix,
  scan for private data before any push). The three briefs of 16 December have their
  triage record: `docs/AUDIT-2026-12-16-A.md`, `-B.md`, `-C.md`; no finding was accepted.
- `docs/RELEASE.md`: "After every change: code scanning" (check the alerts of both
  repositories after any change, wait for the scan, decide on every new alert).

### Tests

- Engine 297 passed, 1 skipped; application 566 (Windows 543 passed, 23 skipped; Ubuntu 558
  passed, 8 skipped).

## 1.8.52, 15 December 2026

Maintenance release: application behaviour is unchanged from 1.8.51. The public repository
starts at this version with a fresh history; the earlier history and tags are kept in the
private archive `Hormerty/SecDailyBrief-archive`.

### Changed

- GitHub Actions: `github/codeql-action` 4.39.6 and `actions/attest-build-provenance` 4.2.2;
  Dependabot now groups minor and patch action updates in the engine repository.
- CodeQL cleanup: the masking test compares the exact masked value, the parametrized
  scheduler tests use direct function references, and `main.py` declares `__all__` for the
  intentional PyInstaller import.
- Test fixtures use reserved example domains only.

### Tests

- Engine 297; application 558 (Windows 535 passed, 23 skipped; Ubuntu 550 passed, 8 skipped).
  Pin `d36e4b4`, 336 606 bytes, `sha256 9f50abed...`.

## 1.8.51, 15 December 2026

The external audit of 15 December (state 1.8.50) was taken by the seven rules: every active
finding was reproduced on the audited bytes before correction. Two readers returned BLOQUANT
on the first revision (the webhook consent flow, host resolution, and measurements), then on
the second (the manual redirect forwarded the bearer token across origins); all were
reproduced and corrected. Engine `d36e4b4` is pinned.

### Fixed

- **The Linux instance lock can no longer be defeated by a pre-created entry in `/tmp`**, and
  its fallback no longer changes the mode of a symlink's target; the lock file itself is
  opened without following a symlink.
- **An HTTP webhook chosen in the wizard keeps working in the scheduled task**: the consent
  is stored in `config.json`, strictly boolean, and passed by the runner. The first
  interactive save reaches the explicit confirmation before writing, and then persists it.
- **The update check reads a bounded response**, feed discovery resolves its host, revalidates
  every redirect before falling back to a candidate and strips credentials on an origin change
  or downgrade, caps its candidates, and an undated SK-CERT entry is no longer republished every
  day.
- **The VulnCheck catalogue respects its decompressed ceiling even when the ZIP header
  lies**, and BZIP2 and LZMA compression are refused.
- **`schtasks` and `loginctl` have measured deadlines** (32-40 ms and 4-5 ms real calls under
  15 s and 5 s ceilings), the `linger` diagnosis falls back to the account from the UID, the
  VulnCheck doctor handles a chunked JSON response under its 64 KiB read cap, and "Delete all
  my data" removes the SQLite WAL, SHM and journal files.
- **The CodeQL job installs pip from the hashed lock**, the old audit note about the secret
  pipe is aligned with the code, and the core tests no longer need Tkinter.

### Tests

- Engine 297; application 558 (535 passed, 23 skipped on Windows; 550 passed, 8 skipped
  under Ubuntu). Pin `d36e4b4`, 336 606 bytes, `sha256 9f50abed...`. The nine new
  compatibility tests fail on the old pins and pass on the new one; the POSIX symlink test is
  skipped on Windows.

## 1.8.50, 14 December 2026

The audit of 1.8.49 (one high, one medium, eleven low findings) was triaged by the written
rule: each claim was reproduced on the current tree before correction. Every finding was
accepted; two counts in the report were corrected while verifying.

### Fixed

- **"Delete all my data" now removes the last report, the daily marker and the engine lock**
  (`rapport.txt`, `derniere_veille.json`, `.moteur.verrou`). The marker no longer blocks a
  new report on the same day after a reset, and the plain-text report no longer survives.
- **A failed alert pass now returns 1.** The guard compared at most 42 reachable errors
  (32 alert feeds and 10 of 11 collectors, VulnCheck being skipped without a token) with 189.
  The alert now applies the daily report's degradation criterion to its own total (no
  reachable source, more than 30% in error, or CISA KEV unavailable); a skipped VulnCheck no
  longer hides a total failure.
- **The engine no longer reports the old `Nours_sec_bot` name** in the report footer, the
  alert footer and the feed user-agent; the English HTML silent-source line says `d` (the text
  version already did).
- **Task names are validated in every scheduled-task entry point**, on Windows and in the
  systemd planner, not only in `prochaine_execution`.
- **The default timezone is defined once** and the erasure uses the logging backup count.

### Changed

- The doctor now documents 12 checks on Windows and 13 on Linux, including VulnCheck; the
  release notes, test counts, launch texts, historical audit statuses and protection note match
  the code again.
- The secret-pipe test clears the six secret variables of the ambient environment before
  setting its own, so an exported token cannot make it fail.
- No em dash remains in app-owned text outside the vendored engine (365 occurrences removed,
  including the test-mail subject, now a middle dot); `SOURCES.md` points at the pinned engine.
- Dead code removed: `secrets.effacer`, `logging_setup.ligne_horodatee` (and its two tests),
  `perimetre_restaure`, `lock.NOM_PAR_DEFAUT`, `WEBHOOKS_BRUT`.

### Tests

- Engine 280; application 532 (515 passed, 17 skipped). Pin `dbb94aa`, 330 217 bytes,
  `sha256 9814db66...`. The audit's M-1 compatibility test fails on the old pin and passes on
  the new one.

## 1.8.49, 14 December 2026

The lesson of CVE-2026-93680: the flaw was public on 29 October (NVD, GitHub), the engine ran on
the 30th and did not see it - the advisory sat behind the first page of 100 on a day with more than
500 advisories. Collection widens, the second strong source counts, and the NVD record's CVSS finally
enters the score.

### Changed

- **GitHub Advisory is paginated by day** (`published=YYYY-MM-DD`, 10 pages a day, 1 000 advisories
  collected, 200 kept, critical ones first) instead of a single page of 100. On 30 October,
  CVE-2026-93680's advisory (18:31) was behind that page. A failed page now makes the source report
  an error rather than a silent partial coverage. Without a GitHub token the collector reads one page a day plus a critical-only
  query (the anonymous limit is 60 requests an hour); with a token, ten pages a day. A failed page
  no longer aborts the rest of the day, and a 403/429 stops cleanly instead of hammering the quota.
- **NVD keeps 10 CVEs per vendor and 100 in total** (instead of 3 and 30), and **reads the record's
  CVSS** (9.8 → +3) instead of judging the description alone: a critical NVD CVE weighed 2 points.
  The per-vendor and total caps are tested, and the collector says when its total cap cuts.
- **Two strong sources are enough**: only sources of weight ≥ 3 count for corroboration (NVD moves
  from 2 to 3); two give +2, three or more +3. The number displayed stays the total of sources, and
  the age guard yields to two strong sources.
- **The KEV addition date is in the report** (VulnCheck: "added to the KEV on YYYY-MM-DD"), so an
  October flaw no longer reads as today's.
- **The doctor logs a perimeter that fails to load** instead of swallowing it; **`.toml` files are
  LF** (`.gitattributes`); **a successful local build exits 0** even when `HEAD` is not the tag.

### Tests

- Engine 278; application 521 (504 passed, 17 skipped). Pin `1f85d33`, 329 472 bytes,
  `sha256 c22f98d3…`. The 30 October simulation is a test: GitHub 16 (above the alert threshold),
  NVD 7 (orange) - the flaw would have been collected, displayed and would have raised the alert.

## 1.8.48, 14 December 2026

### Added

- **The doctor asks VulnCheck whether the key is accepted.** A bounded authenticated GET on the
  catalogue announcement (never the 24 MB archive): 200 with an announced catalogue is `ok`, a
  401/403 is a failure, and a missing key or network trouble is a warning. One small request,
  before a run, that answers "will this source be collected?".

## 1.8.47, 13 December 2026

The six-audit residue, taken as one lot: two critical supply-chain holes, one secret leak, three
engine resilience defects, and the hygiene that was left.

### Fixed

- **The engine pin no longer accepts a commit outside `main`.** `raw.githubusercontent.com` serves
  every commit in a repository's object network, including pull-request heads and fork commits, so
  `vendor/veille.py` plus `engine.json` could point at a coherent pair that was never on `main` and
  still pass `--verify --reseau`. `tools/fetch_engine.py` now asks the `compare` API whether the
  pinned commit is `main` or one of its ancestors (`identical`/`behind`), refuses in both
  `--verify --reseau` and `--sha`, and the three CI steps pass `GITHUB_TOKEN` so the check does not
  hit the anonymous rate limit. A test built from a real PR head - `80830d8…`, `diverged` - pins it.
- **Short secrets are masked too.** `runner._secrets_a_masquer` dropped values shorter than eight
  characters, and `_masquer` skipped them, so a seven-character password reflected by an SMTP server
  reached the journal in clear. Every non-empty value is masked now.
- **`pip` is installed from a hashed lock.** The three release jobs ran `pip install "pip==26.3"`
  without `--require-hashes` before handing over to the locked install; `requirements-pip.lock`
  pins the wheel and the sdist by SHA-256.
- **A webhook response body is no longer read.** `requests.post(..., stream=True)` and an immediate
  `close()`: only the status matters, and a hostile endpoint could make the engine load gigabytes.
- **The VulnCheck download cap covers the measured catalogue.** 24 000 000 was below the ~24.16 MB
  implied by the 13 December measurement (101 461 412 decompressed bytes, factor 4.2); it is
  64 000 000 now, with the measurement in the comment and a floor test in the engine.
- **A truncated source says so.** The journal announced "N new" before the per-source cap; it now
  adds "K kept of N (cap C)" for feeds, VulnCheck, CISA KEV and GitHub Advisory.
- **The state lock closes its file when preparation fails**, the warning for an unusable webhook
  channel names its position instead of echoing the raw `type` (which can be the webhook URL), and
  the `poster_alertes` docstring states the asymmetry: a failing webhook has no e-mail fallback.
- **The state token no longer appears in `git push` arguments**: a credential helper reads it from
  the environment. **EPSS**'s floor test is calibrated on the real 12 994 125-byte file.

### Tests

- 515 collected (498 passed, 17 skipped); engine 268. The engine is re-pinned to `c33e1e5`,
  325 325 bytes, `sha256 157baaab…`, pushed and verified (`--verify --reseau`, ancestry included).

## 1.8.46, 13 December 2026

### Changed

- **The build no longer leaves its `.spec` in the repository.** `build.ps1` passes `--specpath`
  under the output folder, so PyInstaller writes the generated spec there instead of the
  repository root - where it was git-ignored but recreated before every local build and deleted by
  hand after it, the last trace of S-19. The build was run once to prove no `.spec` appears in the
  tree.

### Fixed

- **One false sentence in the engine, and a misleading warning.** `_marquer_journee`'s docstring
  said a read-only database "returns `None`" - it returns the stored date, which is what the second
  reviewer of 1.8.43 reproduced; the guard compares both memories, so only the documentation was
  wrong. The marker warning no longer claims the guard "holds by the database" when both writes may
  have failed. The engine is re-pinned to `6332d38`, 323 359 bytes, `sha256 9ced0a06…`.

### Tests

- 501 collected (484 passed, 17 skipped); engine 261. The engine pin names `6332d38`, pushed and
  verified against GitHub (`--verify --reseau`).

## 1.8.45, 13 December 2026

### Changed

- **Importing the engine no longer reads the configuration.** `import veille` loaded `config.json`
  and compiled the perimeter, so an invalid file made every import fail - including the tests,
  which had to prepare a folder before importing. The perimeter is now applied by
  `charger_perimetre()` at the start of a run - `main()`, `main_alert()`, `check_feeds()`,
  `check_country_links()` - and the import touches neither disk nor configuration. S-17's second
  half is closed. What stays at import is the compilation of the **default** perimeter - a pure
  computation that reads nothing and cannot fail; its lazy version is a named refinement, not a
  defect. The engine is re-pinned to `86d06a6`, 323 329 bytes, `sha256 c473e978…`.

### Fixed

- **A stack added after import never reached the detector.** `appliquer_configuration()` updated
  `STACK_PRODUCTS` but not `RE_STACK`; the regexes were compiled once, at import. It now
  recompiles `RE_COUNTRIES`, `RE_TARGETS` and `RE_STACK`, and a test applies a perimeter and reads
  it back through `detect_stack()`. The doctor now counts the **configured** stack (11 products on
  this desktop) instead of the default seven, and a test pins each of the four entry points to the
  perimeter load, so removing one is no longer silent.

### Tests

- 501 collected (484 passed, 17 skipped); engine 259. The engine pin names `86d06a6`, pushed and
  verified against GitHub (`--verify --reseau`).

## 1.8.44, 13 December 2026

### Changed

- **One table for the eleven API collectors.** `main()` and `main_alert()` each carried the same
  eleven `try/except` blocks, copied; forgetting one in either path turned a collector failure into
  a stopped run. `COLLECTEURS` holds the order and the normalised signature, `collecter_apis()` is
  the single reliability boundary, and a test checks that every entry calls exactly one collector,
  that the table covers `EXTRA_SOURCE_NAMES`, and that both paths go through it (S-17). The engine
  is re-pinned to `73beee0` - 322 402 bytes, 3 871 fewer than 1.8.43: the copied blocks are gone.
  The other half of S-17 (an import without side effects) stays open: it means moving the regex
  compilation out of the module import, a design change of its own.

### Fixed

- **The default perimeter named the owner's sites.** Six site cities stood among the language
  keywords of `config.example.json` **and** of the engine's default `COUNTRIES`, so they travelled
  into the vendored copy and the archives as well; a reader of the public repository could map the
  sites. They are gone from both - the language lists keep their capitals and stay usable - and the
  product keywords stay, because a template must show keywords that match product names. The
  decision is recorded in the handover, without repeating the names (S-19). The sample also had a
  `_commentaire` key that the perimeter validator refused as an unknown section: copying the sample,
  as the README says to, did not load; the key is gone and a test now loads and validates the file.

### Tests

- 499 collected (482 passed, 17 skipped); engine 253. The engine pin names `73beee0`, pushed and
  verified against GitHub (`--verify --reseau`).

## 1.8.43, 13 December 2026

### Fixed

- **A webhook was a single attempt.** A `429` (Slack or Telegram rate limit) or a `5xx` was a
  definitive refusal, and the alert was lost when the webhook was the only channel. Each channel
  is posted with three attempts, `Retry-After` honoured up to 10 s and an exponential backoff
  otherwise; a `404` or a `401` is not retried. A dropped connection is retried too, which can
  duplicate an alert - the deliberate choice for an alert (a duplicate is better than a lost one),
  the opposite of the e-mail path's uncertain-delivery rule.
- **A webhook POST followed redirects.** A revoked Slack webhook answers `302`: `requests` replayed
  the request to the host the responder chose. A `302` converts the POST to a `GET`, so neither the
  body nor the webhook URL was sent to that host; a `307`/`308` would have replayed the body. The
  redirect still took the request - and the client's address - somewhere the operator never
  configured, so a `3xx` now counts as a refusal and redirects are not followed.
- **The anti-duplicate guard failed open when the database was unusable.** A locked, full, corrupt
  or read-only `stats.db` returned nothing (`None` from `open_db()`, or a connection that accepts
  reads and refuses writes), and the run sent the report anyway: two slots the same day produced
  two e-mails. A `derniere_veille.json` marker written atomically is now recorded on every send,
  and the guard asks both memories: the report already went out if the database *or* the marker
  says so. A read-only base (which still returns yesterday's date), or a base that comes back with
  its history after a send made without it, no longer reopens the guard.
- **`ipv4_only()` replaced `socket.getaddrinfo` for the whole process** without a lock: two
  overlapping calls could restore each other's patch, and a host with only an `AAAA` record would
  fail for every other thread. It now refuses a nested or concurrent entry.
- **The bounded body was written into `response._content`** and `_content_consumed`, two private
  attributes of `requests` that a future version can rename: the feed would be declared unreadable
  without the vendored engine changing. The bounded body is returned as bytes (`CorpsLu`), and a
  home page without a declared charset is decoded declared → UTF-8 → cp1252 instead of losing its
  accents.
- **The secrets stayed in the child's live environment for the whole run.** The stdin pipe kept
  them out of the environment the parent builds, but `__main__` set them in `os.environ` so the
  engine's import-time constants could read them, and they stayed there for the three to six
  minutes of collection. On Linux `/proc/<pid>/environ` is the exec-time block and never showed
  them; the live block still carried them for any child process or in-process reader, and a memory
  dump sees them either way. Once the module is loaded they move to `SECRETS_RECUS` and leave the
  live environment.
- **`Popen` lived inside the lock's `try`.** A missing interpreter was logged as "Verrou
  indisponible", and a `ValueError` from an argument (a NUL byte in `email_user`) was not caught
  at all. The lock (whose body runs at `__enter__`) and the launch now have their own `try`, and a
  NUL in an e-mail address is refused by the configuration validator.

### Changed

- The engine is re-pinned to `87cd33b`, 326 273 bytes, `sha256 29e3196c…`. It carries S-05, S-07,
  S-08, S-12, S-15 and S-18 of the 12 December external audit, is pushed, and `--verify --reseau`
  checks the vendored bytes against the commit on GitHub. The vendored copy also carries the
  contracts a compatibility test now exercises: `SECRETS_RECUS`, `allow_redirects=False`, the
  `derniere_veille.json` marker and `CorpsLu`.

### Tests

- **499 collected** (482 passed, 17 skipped); engine 251. Each fix above comes with a test that
  fails without it, and each was shown red before the correction.

## 1.8.42, 13 December 2026

### Fixed

- **VulnCheck KEV was silenced by its own ceiling.** The decompressed-size bound introduced in
  1.8.41 (48 MB) was below the real catalogue (101 461 412 bytes): the source was refused at every
  run and reported as unreadable. The ceiling is now 256 MB, with a floor test.
- **An HTTP webhook sent its secret in clear.** HTTPS is now required; `WEBHOOKS_HTTP=1` keeps
  self-hosted servers possible, with the existing confirmation.
- **A feed title could trigger Slack or Discord mentions.** Broadcast tags are escaped for Slack and
  Discord mentions are disabled in the payload.
- **A corrupted alert state was taken for a first run.** It is now re-emitted instead of silently
  marked as sent; an unreadable secret store now returns 2 with a log line.
- **Two engines could share the same state.** `main()` and `main_alert()` take a cross-platform
  file lock covering the read-merge-write of `seen.json` and `alertes_envoyees.json`.
- **An uncertain SMTP delivery was retried.** A disconnect after DATA now raises
  `LivraisonIncertaine` and is not retried; explicit refusals and failures before DATA still are.
  A run whose delivery is uncertain exits 1 while the day stays marked, so the failure is visible
  without producing a duplicate.
- **A slow-drip response could hold a run open indefinitely.** `lire_borne` now has a total
  deadline (`DELAI_TOTAL_REPONSE`, 90 s), not just a per-socket timeout.
- **`--check-links` downloaded whole bodies.** It streams and closes.
- **`smtp_host` was not validated**, and `PYTHONSAFEPATH` was missing from the child: a module
  dropped in the data folder could be executed before the secret pipe.
- Smaller hardening: masked exception text (the pre-signed URL stays out of the log), `mkstemp`
  with directory fsync for state files, quote and backslash refused in `ExecStart`, and
  `persist-credentials: false` on every workflow.

### Changed

- The engine is re-pinned to `f1924f1`, 319 915 bytes, `sha256 254fd65c…2d02`. Its `SECURITY.md`
  now carries the audit triage rules, including the provenance of the vendored copy.

## 1.8.41, 12 December 2026

### Added

- **CIRCL sightings annotate the detail line.** Vulnerability-Lookup (CIRCL) publishes exploitation
  and public proof-of-concept sightings without a key: two to six calls per run (one per type per page, three
  pages of 1 000 at most), merged per CVE, and the detail of a matching article gains
  `CVE-2026-1 : CIRCL : 3 source(s) d'exploitation · PoC public : 11 source(s), derniere observation
  le …`. The counts are distinct **channels** - host and first path segment on a
  platform (`t.me/poxek`, `github.com/<owner>`), host alone elsewhere, and a label stripped of any
  trailing date - not sightings: 110 URLs pointing at one CVE must not
  become 110 in the mail. No new source, no secret.
- **A "?" beside the VulnCheck key.** It is the only API key whose procedure is not obvious: the
  icon opens the README section that explains how to create the free Community account and generate
  the token, like the webhook help icons open `docs/ALERTES.md`.

### Changed

- The engine is re-pinned to `a51765c`, 310 837 bytes, `sha256 c5f6b002…883d`. It bounds the
  **decompressed** size of the VulnCheck catalogue as well as its download (both tested, in the
  engine and against the pinned bytes), and its `SOURCES.md` records two refused indexes
  (`nomi-sec/PoC-in-GitHub` and `@cve`) so they are not proposed again.

## 1.8.40, 12 December 2026

### Added

- **VulnCheck KEV: the free catalogue that precedes CISA.** The engine gains an eleventh collector
  (199 sources: 188 feeds and 11 API collectors), re-pinned to engine `83500ea`, 304 542 bytes,
  `sha256 3ae419c1…6793`. It reads the VulnCheck Community catalogue, broader than CISA's
  (6 353 entries on 12 December) and earlier: CVE-2026-140097 was listed there on 1 December,
  CISA added it on the 11th. The catalogue arrives as a zip behind a pre-signed URL; the token is
  sent only to `api.vulncheck.com`, the archive's SHA-256 is checked before reading, and the
  engine keeps two signals only - seen by the canaries, or known ransomware use - while dropping
  any CVE CISA already lists. Up to 20 items a run, with a three-day window so an entry dated at
  midnight is not lost between two 07:00 runs.
- **A sixth optional key.** Each user creates a free VulnCheck Community account and generates a
  token; the README says where (console.vulncheck.com → API → Generate token). The key joins the
  encrypted store like the other four, and the Advanced settings page gains its field. Without it
  the source stays silent: nothing else changes.

## 1.8.39, 11 December 2026

### Fixed

- **The engine pin is anchored outside the repository.** `--verify` now checks the lock's form
  (a 64-hex `sha256`, a full 40-hex `commit`, a positive `octets`) and the real file size, and
  `--verify --reseau` compares the vendored bytes with the pinned commit on GitHub. Both
  workflows call the network form: a modified `veille.py` with a rewritten `engine.json` used to
  pass `--verify`, the compatibility tests and `--doctor` while claiming commit `7731d0b`.
  A tampered pair now fails the workflow gate and names both hashes; a local build without
  `--reseau` verifies only the lock, and now says so.
- **A scheduled run can no longer block on a modal dialog.** An exception in `--run --planifie`,
  `--alerte --planifie` or any script mode writes the trace to the journal (and to stderr when
  there is one) and exits 1; the message box is kept for the interface only, where someone can
  close it. In a windowed binary the old fallback also called `print` with `sys.stderr` set to
  `None`, which raised a second exception inside the handler.
- **`--doctor` redirected to a file is no longer empty.** Standard output is forced to UTF-8 with
  `backslashreplace`: a data directory outside the local code page used to lose the whole report
  and exit 1 with a `UnicodeEncodeError`.
- **On POSIX, a data directory owned by another account is refused**, and so is a symlinked data
  directory or journal. `chmod` used to fail silently, so a 0777 directory belonging to someone
  else accepted `config.json` and `journal.log`. The mode itself stays best-effort: `chmod` does
  not exist on a FAT portable key. A FAT key mounted by root is still refused, as another
  account's directory - that is the ownership rule, not the mode rule.
- **Smaller fixes**: `engine.json` is read as `utf-8-sig` (a BOM blocked start-up); the
  diagnostic prints the size it measured instead of the size announced and masks the e-mail
  addresses; the scheduled task name is validated before it reaches PowerShell; a refused engine
  writes a `moteur` line in the history; the wait after `kill()` is bounded; a failed SMTP test
  keeps its exception in the journal.

### Changed

- The diagnostic delegates its engine check to `engine.verifier()` - one validator instead of
  two - and `CONFIG_FILE` is restored after the engine loads. `vendor/engine.json` is normalised
  to LF and written as bytes. `docs/PROTECTION.md` names three limits that were implicit: the
  compiled copy of the engine in the PYZ, the permissions that do not follow a portable key, and
  the secrets present in the engine's environment for the duration of a run.

### Tests

- **485 collected** (468 passed, 17 skipped). Twenty-seven tests accompany the lot, nineteen of
  which fail without the fix: the scheduled mode opens no dialog, a redirected report stays
  complete, the lock rejects a BOM, a short commit and a wrong size, a tampered pair is refused
  by the network check, the doctor publishes no address, and the task name is checked. The
  engine's retry policy, its 429 fallback rule and its two read bounds are exercised through the
  vendored copy.

## 1.8.38, 11 December 2026

### Changed

- **Two dormant sources leave the silent banner.** The engine re-pinned to `7731d0b` (engine PR
  #46), 297 714 bytes, `sha256 5718eeac…51d1`. The DFIR Report (last post 24 August) and Embrace
  The Red (13 October) keep their place in the code for their archives, but carry a one-year
  cadence, so they are no longer reported as mute on every run.
- **watchTowr Labs and Exploit-DB stay as they are**: five weeks and one month are not dormancy,
  their feeds answer and their sitemaps agree with the feed dates.

## 1.8.37, 11 December 2026

### Fixed

- **The "moved feeds" banner stops listing a feed that never moved.** The engine re-pinned to
  `9887d1f` (engine PR #45), 297 502 bytes, `sha256 dda5a6d3…c68d`: `_redirect_target` compares
  the host instead of the netloc, so `https://www.attackiq.com:443/blog/feed/` is recognised as
  the address already configured.
- **Nine feeds now carry their final address**: 0patch, Canadian Centre for Cyber Security,
  Detectify Labs, Lenny Zeltser, RIA (Estonia), Shielder, Splunk, Trail of Bits and TrustedSec
  redirected on every run; each was checked (200, valid feed) before being written down.

## 1.8.36, 11 December 2026

### Changed

- **The engine is re-pinned to `bf1286`** (the merge commits of engine PRs #42, #43 and #44),
  297 192 bytes, `sha256 f15f6682…5c9c`. It carries **198 sources** (188 feeds and 10 API
  collectors), up from 131: 2 871 feeds were probed across eight curated lists and 67 kept,
  each checked for life, language, publisher and duplication. The rest was dead, frozen,
  blocked, written in a script we cannot translate, or duplicating a source already followed.
- **Siemens ProductCERT joins as a collector, not a feed.** Its RSS answers 403; its CSAF feed
  (ROLIE JSON) answers 200 with the same advisories. `collect_siemens` reads it, keeps the most
  recent of `published`/`updated` so a revised advisory is not missed, scores it like the other
  collectors (its weight of 3 was otherwise dead code), links to the advisory page rather than
  the CSAF JSON, and runs in both the report and the alert.
- **Silent sources are measured, not guessed.** `CADENCE_SOURCES` gives 39 sources a cadence at
  or above their category, computed as 1.5× the median interval of their last twenty posts; no
  source is ever moved below its category. The banner now reads "Objective-See (54 j,
  cadence 60)" instead of a flat fourteen-day alarm that cried on every monthly publisher.
- **Three source corrections**: Citizen Lab moves to its living feed (`/feed/`, publishing; the
  old category feed answered 200 but was frozen since September 2025), WeLiveSecurity is
  removed (its site moved and publishes no RSS), and Red Canary becomes
  "Zscaler ThreatLabz (Red Canary)" on Zscaler's research feed.

### Fixed

- **Elastic Security Labs is read again.** Its feed weighs 8.9 MB decompressed, above the 8 MB
  global cap, so the source had been refused since 9 December. The cap is per source now:
  Elastic reads 12 MB, every other feed keeps 8.
- **The silent banner no longer cries on monthly publishers.** VirusTotal (20 days),
  Objective-See (54) and NCSC-FI (16) were listed as mute while publishing at their normal
  rhythm; they now carry their measured cadence. Bitdefender (15 days) leaves the banner for
  the same reason through its category's 30-day cadence.

## 1.8.35, 10 December 2026

### Changed

- **The engine is re-pinned to `24d0062`** (the merge commits of engine PRs #38 to #41), 279 567
  bytes, `sha256 b9cbc5f7…6e44`. It requires a real host in a webhook URL - DNS labels of at most
  253 bytes, no `_`, or an IPv6 literal without a zone ID, and a valid port; it requires a
  non-blank Telegram token and chat; it no longer calls the webhook "a duplicate, never a
  replacement"; it narrows the e-mail exception to `(OSError, SMTPException)` so a programming bug
  is not masked by a webhook that delivers; and it fixes the `no licence` line in its `SOURCES.md`.
  An IDN host in Unicode is refused, its punycode form is accepted (recorded in `docs/TESTS.md`).
- **The README links `SOURCES.md` at the pinned commit**, not on `main`: the document describes
  the engine the archives embed, not whatever `main` says today.

### Fixed

- **The network check names what it tested.** "aucune source joignable" became "aucune sonde
  temoin ne repond": the preflight asks two fixed URLs, not the sources, and the old sentence
  could be read as a general outage.
- **The doctor validates `perimetre.json`.** It reported the settings and never called
  `valider_perimetre`; a file edited by hand only surfaced in the next run's journal. The
  `Configuration` check now carries the perimeter's verdict - a warning when the file is absent,
  a failure naming the faulty section when it is malformed.
- **`docs/ALERTES.md` no longer says a webhook URL "never leaves your machine".** It is sent to
  the service it addresses on every alert, in clear when the address is `http://`.
- **The `config.py` docstring describes the three storage cases**, not DPAPI alone.
- **The doctor reads `perimetre.json` as `utf-8-sig`.** A file saved by Windows Notepad carries a
  byte-order mark: the engine and `config._lire` accepted it, the diagnostic called it unreadable.
- **The setup refuses a webhook without a host.** `config.canaux_invalides` used a prefix test, so
  `http://:8080` was accepted and saved as a working channel; it now applies the engine's rule -
  a real host, a valid port.

## 1.8.34, 10 December 2026

### Changed

- **The engine is re-pinned to `5c76198`** (the merge commit of engine PR #37), 278 085 bytes,
  `sha256 e13be416…8b30`. It carries the two alert fixes below, tested in the engine repository
  (171 tests) and, in `tests/test_engine_compat.py`, against the vendored bytes: both
  compatibility tests fail on the previous pin.

### Fixed

- **A failing e-mail no longer prevents the webhook from delivering the alert.** `send_email` ran
  before `poster_alertes`, so an SMTP exception left `main_alert` before the second channel was
  tried. The failure is caught now: if a webhook delivers, the state is written and the run exits
  0; with no usable webhook the exception propagates as before, and the state stays untouched.
- **A configured but unusable webhook no longer cancels the e-mail fallback.** `canaux` was tested
  for presence alone, so a webhook without a URL blocked the fallback while `poster_alertes`
  ignored it. A shared `_cible_utilisable` decides on both sides now: the e-mail fallback applies
  when no webhook can actually be tried.

## 1.8.33, 10 December 2026

### Changed

- **The engine is re-pinned to `ff14acf`** (the merge commit of engine PR #36), 276 980 bytes,
  `sha256 cc3472b4…7f12`. It carries the three corrections below, tested in the engine repository
  (168 tests) and, in `tests/test_engine_compat.py`, against the vendored bytes: the three
  compatibility tests fail on the previous pin and pass on this one.

### Fixed

- **An alert was remembered even when nothing had delivered it.** `main_alert()` ignored the
  return of `poster_alertes()`: with the e-mail unchecked and every webhook failing, the state
  was written anyway and the alert never came back. The count is read now; the run exits 1 and
  the state stays untouched, so the next pass retries it.
- **Corroboration added up the sources of different CVEs.** An article covering CVE A (reported
  by two sources) and CVE B (two others) displayed "3 sources" and took the bonus, although no
  single CVE had three. The number kept is the best-covered CVE's.
- **A merged article annotated only one of the articles it duplicated.** When an article covered
  the CVEs of two kept articles, only the first received the "Also covered by" source and the
  active-campaign marker; the second was silently left without. Every kept article concerned is
  annotated now.
- **"Check the links" called a function the engine does not have.** `executer_moteur` called
  `module.check_links()` while the engine exposes `check_country_links()` - the engine's own
  `--check-links` maps to it. The button failed with an `AttributeError` on both the script and
  the frozen path. The test that was supposed to cover it used a fake module carrying the wrong
  name; the real contract is pinned in `tests/test_engine_compat.py` and the unit test now uses
  it.

## 1.8.32, 10 December 2026

### Changed

- **A reviewer's finding is a claim, not an instruction.** `docs/RELEASE.md` now says to reproduce
  it before correcting anything, to write the refusal down when it does not reproduce, and to
  treat a `BLOQUANT` as an opinion rather than a veto: the verdict in the tag is the owner's
  decision, informed by readers whose reports have been wrong.
- **What protects the password, by platform, is written down.** `docs/PROTECTION.md` names the
  three cases - DPAPI, a desktop keyring, and the Linux plaintext fallback in a 0600 file - and
  says why a consent dialog was refused for the last one (issue #92): the diagnostic already
  reports it as a warning, names the missing package when it is absent, and a box at start-up
  would ask the user to accept something they cannot change.
- **The network preflight now says what it did, and the handover says what it proves.** A run
  writes `Prevol reseau : joignable|injoignable en N s` (one decimal), so "the preflight ran and
  said no" can be told from "no preflight ran" without opening the engine's journal. The fixed
  probe is kept (issue #93): two known URLs, not the user's perimeter. The measured false negative
  is in the handover - one dead witness does not change the verdict, a hanging one can cost a 5 s
  timeout first, and two dead ones refuse at once (0.0–0.1 s depending on the resolver's cache) -
  and the two-hour retry window leaves the block that long to lift; it does not cover a permanent
  one.

## 1.8.31, 10 December 2026

### Changed

- **All four archives are exercised before publication.** The release workflow used to start only
  the Windows zip; it now unpacks both Windows archives and both Linux archives, runs each
  binary, requires `--verifier-tube` to answer 0 on the full five-key payload and 3 on a partial
  one, then runs the archive's own `--doctor --json` on an empty data directory. The report is
  checked by `tools/verifier_archive.py`: the embedded engine must both verify and **import** -
  an archive whose engine verifies but cannot import is the defect 1.8.30 shipped - and an archive
  named portable must report a portable data directory. A missing archive, a binary that lost its
  pipe reading, or a portable archive that does not start in portable mode now fails the build
  rather than the download.
- **The adversarial cases are written down** in `docs/TESTS.md`: the situations the project treats
  as adversarial, each with the test that fixes it; the deliberate exceptions, the engine API keys
  in `config.json` first of all; and the four situations that are not covered - two of them with an
  issue, two assumed in the code.

### Fixed

- **The portable Windows archive was never opened.** The smoke step selected the non-portable zip
  and stopped there, so a portable archive that failed to start would have been published. It is
  now one of the two archives the step walks through.

## 1.8.30, 10 December 2026

### Changed

- **The pipe's 64 KiB cap is now pinned at both ends.** 65 536 bytes are accepted whole and
  65 537 are dropped whole. Before, the only test carried 64 KiB plus forty-seven bytes -
  65 583 in all - so it refused a cap of 65 583 or more and nothing else: every cap from 143
  (the realistic five-key payload, below which that test failed on its own) to 65 582 kept the
  suite green. Both boundary payloads keep every value at or below the value bound, so the cap
  cannot be satisfied by the wrong refusal.
- **The built `--windowed` binary is proven on the pipe.** `--verifier-tube` exits 0 when the
  five keys arrived and 3 otherwise; the release workflow unpacks the Windows archive, writes a
  known payload on the real executable's standard input and reads its exit code. It reads that
  code through `.NET`, not `$LASTEXITCODE`: a graphical binary left at the end of a PowerShell
  pipeline is started in the background and leaves the variable unset. It is not a mode for
  users - no configuration is read, no network is touched, and no value leaves the process, the
  exit code being the only output.

### Fixed

- **A secret value that Windows refuses no longer leaves the batch half applied.**
  `os.environ[...]` raises `ValueError` beyond 32 767 UTF-16 units, and the loop had already set
  `EMAIL_PASSWORD` when it raised - the engine then started with its password and without its
  webhooks, silently. A value carrying a NUL byte raised the same way. Values are now bounded at
  32 000 UTF-16 units - the measure Windows applies to a name and a value, and 748 below what it
  accepts for the longest of the five names - and one refused value - too long, NUL-bearing, or
  not encodable, a lone surrogate being refused on both systems so the batch never ends up half
  applied - drops the whole batch, exactly as an oversized pipe does.

## 1.8.29, 9 December 2026

### Changed

- **Three points of the 1.8.28 review are now covered**, by four new tests and one
  strengthened. The `--windowed` fallback has its committed tests: `sys.stdin = None` reads the
  descriptor 0, and a terminal descriptor is not read; the payload that carries the five secrets
  is proven below the cap, and one above it is dropped whole rather than half applied. The
  webhook refusal test names the dialog it answers and compares `perimetre.json` as well as
  `config.json` and the secret store. The built `--windowed` binary on the pipe remains the
  review's open point.
- **The engine is re-pinned** to `8e3ab36` (276 027 bytes, `sha256 30f6d5f6…22cc`), and a
  compatibility test reads the vendored copy, so the fix is proven in the bytes the archives
  embed, not only in the engine repository.

### Fixed

- **Safeonweb publishes again.** `/fr/rss.xml` still answers 200 but has been frozen since
  26 August 2025, six dead entries in two languages; `/fr/rss` carries the live articles, ten
  at the last check, the most recent dated 8 December 2026. `audit_sortie` reported the source
  at 470 days without a new article, and that line stays until the first run after deployment:
  the statistic is only written by a collection. The source follows the live path, `SOURCES.md`
  follows, and the engine test pins both.

## 1.8.28, 9 December 2026

### Changed

- **Secrets no longer travel in the child's environment.** The parent writes them as JSON on
  the child's standard input; the entry point reads that pipe before importing the engine, and
  the environment whitelist no longer carries `EMAIL_PASSWORD`, `WEBHOOKS`, `NVD_API_KEY`,
  `RANSOMWARE_API_KEY` or `GITHUB_TOKEN`. `/proc/<pid>/environ` and an inherited environment
  therefore no longer expose them; the log masking stays in place.
- **The webhook refusal is tested end to end**: refusing the http confirmation leaves the
  secret store untouched, not merely delayed.

### Fixed

- **`discover_feed` catches `OSError` on candidates too** (engine `484bb61`, 275 750 bytes):
  the home page already did, the candidate loop kept its older tuple.

## 1.8.27, 9 December 2026

### Changed

- **An http webhook now asks before it is saved.** The address stays allowed (Mattermost, an
  internal proxy), but the dialog says that the URL *is* the secret and that the alert content
  will travel in clear; refusing cancels the save. The URL is never shown in the warning.
- **The engine caps the body it reads from a 403.** `r.text[:160]` loaded the whole response
  before truncating; the reason is now read through `iter_content` in 160-byte chunks, truncated
  to 160 bytes, and the response is closed in every case. `discover_feed` catches `OSError` on
  the home-page read; the candidate loop still keeps its older tuple and is corrected in 1.8.28.
- **CI installs from a hash-locked file.** `requirements-ci.lock` (universal, Python 3.12)
  carries a hash for every runtime, test and build artifact; the workflows install it with
  `--require-hashes` and the package with `--no-deps --no-build-isolation`. `pip` itself stays a
  bootstrap install. `requirements-ci.in` is the entry; the lock is regenerated with
  `uv pip compile` and reviewed like code.
- **The loader tests are stricter.** They count the single read, prove that a refused hash
  executes nothing, cover the legitimate frozen path, and `--verify --expect` now refuses an
  empty value too.

### Fixed

- **The 403 NVD reason survives the bound**: the first 160 bytes are kept, the connection is
  closed in every case, and a decoding failure no longer skips the close.

## 1.8.26, 9 December 2026

### Changed

- **The engine never sends an API key to a redirect target.** NVD's `apiKey` (two call sites)
  and Ransomware.live's `X-Api-Key` set `allow_redirects=False` whenever a key is present;
  `requests` strips `Authorization` on a host change, but not custom headers. A 3xx is closed,
  logged, then handled: anonymous fallback for Ransomware.live, source error for the NVD
  vendors, give-up for `fetch_cvss`. The 403 body is now read **before** `close()`.
- **Two more collection reads are bounded**: `discover_feed`'s home page and
  `fetch_mirage_stats`'s CSV go through the streamed, capped reader. The `fetch_cvss` 403 body
  is still read whole before being truncated; it is capped in 1.8.27, with the other engine
  leftovers.
- **The loader refuses a pre-imported `veille` in the frozen binary.** The PYZ embeds a compiled
  copy that the pin does not cover; if it is already in `sys.modules`, `module()` raises instead
  of verifying a file it will not execute. A failed load restores the previous module.
- **`fetch_engine.py` requires a full 40-character SHA** and accepts `--expect <sha256>`: the
  lock is written against a hash from the review, not against whatever the download returned.
- **Release provenance.** The four archives and `SHA256SUMS` are attested with
  `actions/attest-build-provenance`; every checkout uses `${{ github.sha }}`, and the review and
  publish jobs assert that the tag, `HEAD` and `GITHUB_SHA` name the same commit.
- **Secrets are masked in the parent's log.** The runner replaces the known password, webhook
  URLs and API keys with `***` before journalising a line of the engine.
- `pip` is pinned in the workflows and `pyinstaller==6.22.3` in the dev extra.
- The 1.8.25 note said `audit_sortie` "refuses to compare"; it flags the unpinned neighbouring
  checkout and keeps going.

### Fixed

- **XXE and redirects have regression tests**: an external entity is not resolved and opens no
  connection; a 302 carrying a key produces no second request.

## 1.8.25, 9 December 2026

### Changed

- **The diagnostic is described as it is.** The README says eleven checks on Windows and twelve
  on Linux; `launch.md` no longer says the checksum is verified "before every run" without
  adding that it is not a signature; `SECURITY.md` says where the secret really lives, portable
  mode included.
- **The output audit tells "unknown" from "nothing".** `audit_sortie` raises when the statistics
  base is missing or unreadable, counts every repeated error and every dead source instead of
  the first ten or twelve, and flags a neighbouring engine checkout whose HEAD is not the
  pinned commit.
- **The workflows stop persisting checkout credentials**, and `build.ps1` carries a UTF-8 BOM so
  Windows PowerShell 5.1 reads its accented comments correctly.

### Fixed

- **`fetch_cvss` closes its response on a non-200.** A 403, a 429 or any other code returned
  without closing the streamed response - one connection per refused CVE.

## 1.8.24, 9 December 2026

### Changed

- **Feeds and JSON responses are bounded before parsing.** `fetch_feed` streams the body and
  reads it under `TAILLE_MAX_REPONSE`; the six JSON endpoints and the GCP bulletin feed go
  through the same bound. Before, `response.content` (or `.json()`) held the whole body in
  memory before `feedparser` saw it - the gap M-5 left when it covered only JSON exports.
- **A 429 or a 5xx no longer triggers the agent fallback.** Switching user agent multiplied
  the requests and worsened the quota; those codes now surface as they are, and only a 403
  keeps its reader-agent fallback.
- **The five version places are checked before either build**, `_remplacer` refuses a pattern
  that matches more than once, and the Linux glibc check is recursive and runs before the
  archive is created - a refused build leaves no non-compliant archive behind.

### Fixed

- **The engine runs from the bytes that were checked.** The launcher verified the checksum and
  then executed `vendor/veille.py`; `--doctor`, `--moteur` and the stack defaults imported the
  module directly. Every path now reads the file once, compares its SHA-256 with the lock, and
  executes exactly those bytes; in development the child goes through `-m secdailybrief
  --moteur`, which does the same.
- **The keyring write happens under the file lock.** `proteger()` could store the secret in the
  keyring before the lock was taken, so two writers interleaved the keyring and the marker, and
  a failure after the store left the keyring changed.
- **`--doctor` no longer imports an engine whose checksum failed**, and a plaintext Linux secret
  is reported as a warning even in 0600.
- **The preview child keeps its disposable state.** `--moteur --preview` called `main()`
  directly, so a development preview wrote the real `stats.db`; it now runs inside
  `_preview_state()`, the same guard as the frozen path.

## 1.8.23, 9 December 2026

### Added

- **Two vendor research feeds.** IBM Security (the Threat Intelligence stream of
  `security.com`, X-Force research) and ASEC (AhnLab, Korean malware and ransomware analysis)
  join the list: two publishers whose original research was missing while Unit 42, Talos,
  Securelist, Mandiant, Group-IB and Recorded Future were already there. The count reads
  **131 = 122 + 9**. The IBM entry is the `/221` sub-feed declared by the Threat Intelligence
  page, not the whole blog.

## 1.8.22, 9 December 2026

### Changed

- **Horizon3.ai leaves the sources.** Its feed sits behind a Cloudflare JavaScript challenge
  and answers 403 to every non-browser client (browser user agent, feed-reader user agent, no
  agent, `curl`, WSL). Its WordPress API answers, but the blog is 68 % product content, and 72
  of its 73 CVE posts in 2026 are explainers of vulnerabilities already announced by vendors,
  CISA KEV, Sploitus or the press; one original discovery in 73 does not justify a dedicated
  collector or a permanent "blocked source" line. The count reads **129 = 120 + 9**, and the
  completeness test's stale "122 feeds" comment is fixed.

### Fixed

- **A source's last article date advances again.** `record_source_results` wrote
  `dernier_article` on insert but omitted it from the `ON CONFLICT DO UPDATE`, so the date
  stayed at the first insertion: `--check-feeds` reported 54 sources as quiet for fifteen days
  while their feeds published daily. The column now follows the feed's latest entry on every
  successful run, and a test covers the update.

## 1.8.21, 8 December 2026

### Fixed

- **An update in a new folder moves the scheduled tasks.** The startup migration compared the
  executable name and the arguments, not the folder, so installing 1.8.2 in its own versioned
  folder left both tasks pointing at 1.8.1: the daily report kept running the previous build,
  silently. The comparison now uses the normalised full path, and a test covers a folder change.

## 1.8.2, 3 December 2026

### Fixed

- **A feed declared twice is collected once.** `SANS ISC Diary` and `SANS ISC` shared the same
  URL: one feed fetched twice per run, one failure shown twice in the report, and a source count
  of 131 for 130 distinct sources. The duplicate and its weight are gone, the counts read
  130 = 121 + 9, and a test now refuses two sources that share a URL.

## 1.8.1, 3 December 2026

### Fixed

- **A failed task registration says why.** `schtasks` writes its output in the OEM code page,
  not UTF-8; read with the machine's own encoding, its bytes came back as mojibake, and under
  UTF-8 the reader thread died and left `stderr` empty, so the error message was a bare
  "creation de la tache impossible :". The output is now decoded explicitly - UTF-8, then the
  Windows OEM page, then cp850 as a fallback for the Linux suite - and a scheduled task installed
  under an accented path is read back instead of being silently skipped by the 1.7.15 migration.

- **The daily EPSS file is read again.** The bounded-decompression guard introduced in 1.8.0
  applied its 8 MB ceiling to the decompressed bytes, and the daily EPSS file decompresses to
  12.7 MB: the bulk download was rejected on every run and the engine fell back to the API in
  batches of 50 CVEs, with a warning in a run that still reported success. The file keeps a
  bounded ceiling of its own (32 MB): the guard is loosened for one known file, not removed.

### Changed

- **The release workflow runs the ratchet too.** `tests.yml` ran `tools/relire_tests.py` on
  every push to `main` and every pull request, so a tag pushed by hand was the one path that
  could publish a copied literal the gate would have refused. `release.yml` now runs it before
  building anything: a tag cannot publish what a push would have stopped.

## 1.8.0, 2 December 2026

### Added

- **`--doctor --json`.** The same checks as `--doctor`, serialised: `version`, one object per
  verification (`nom`, `statut`, `detail`) and a `resume` carrying the three counts. The exit
  code is the same as the text report - 1 when a check fails - so a script, an SSH session or a
  CI reads it without parsing the table. `--json` without `--doctor` is refused.

- **`tools/relire_tests.py` is a CI ratchet.** The tool already listed the assertions that copy a
  value from the code; `tools/relire_tests.exceptions.tsv` now records the 23 distinct literals
  (31 occurrences) classified once, each with its reason. The CI runs it before the suite: a new
  copied literal fails, and an exception whose case disappeared is reported for removal. An
  environment variable name, an XML element name or the legal footer is a contract and stays
  accepted, with the reason written next to it.

### Changed

- **The atomic write gesture lives in one place.** `config.json`, the secret store and the history
  each rebuilt the same `mkstemp` → `fsync` → `os.replace` sequence; `stockage.ecrire_atomique()`
  now carries it, with a short retry when Windows refuses the replacement because a reader holds
  the destination open.

- **The settings are declared once.** `DEFAUTS` and `valider` now derive from one `CHAMPS` table:
  each setting carries its default, its rule and the message key that names it. The defaults can
  no longer drift from the rules, and a rule without a translated message fails the suite. No
  value is accepted or refused differently than before.

- **`app.py` is split by responsibility.** The first-run wizard lives in `assistant.py` (a
  mixin), the presentation - sizes, banner, cards - in `theme.py`, and the state read at startup
  (settings, secrets, perimeter, system language) in `etat.py`; `app.py` keeps the panel, the
  runs and the dialogs, at 864 lines instead of 1 692. The move is mechanical: same names, same
  behaviour, and the suite passes unchanged.

### Fixed

- **The history is read under the same lock as its writer.** On Windows, `os.replace` fails while
  the destination is open, so the panel's unlocked read raised `PermissionError`, which
  `historique.charger()` turned into an empty list: the window said "no run recorded" while the
  file existed. The read now takes the lock, an unreadable file is reported instead of shown as
  empty, and the writer reads through a private unlocked path - taking the lock twice would
  deadlock the first write.

- **"Open the report" opens the most recent one, and the last sent report is kept.** The button
  tried `preview.html` before `rapport.html`, so after a real send it opened another day's
  preview or nothing. The engine, re-pinned in this release, now writes `rapport.html` and
  `rapport.txt` after a successful send; the button opens whichever of the two files was written
  last, and still says so honestly when neither exists.

- **A refused run leaves a trace.** An alert that lands while a report is running is refused by
  the instance lock; until now the refusal vanished - no history line, and the panel showed only
  the running report. It is now recorded with the "already running" status (M-9).

- **The `--moteur` process no longer opens the application journal.** In the frozen binary the
  parent already holds `journal.log` with a rotating handler; two handlers on one file made the
  rotation fail and the line was lost. The child's output is already drained and journalled by
  the parent (M-8).

- **A scheduled task installed by an earlier version updates itself at startup.** `_programmer`
  only ran when the settings were saved, so a task created before 1.7.15 kept launching
  `python.exe` - and older ones called `--moteur`, which skips the pre-flight, the lock and the
  journal. The application now compares the installed command with the current one at startup,
  in a background thread, and rewrites the task only when it differs; a task the user deleted
  stays deleted, and a failure goes to the journal instead of a dialog.

## 1.7.15, 2 December 2026

### Fixed

- **A perimeter section present and null is refused, as the engine refuses it.** `countries`,
  `stack` or `targets` set to `null` passed validation here and failed at the engine's import,
  when the run started. The validator now tells an absent section - the engine takes its
  default - from a null one, and a contract test replays the engine's refusal on the vendored
  file.
- **The panel validates the settings before launching.** A hand-edited `config.json`
  (`"email_user": 5`, `"timezone": 42`) reached `Popen` and raised a `TypeError` in the worker
  thread, after the pre-flight, instead of the translated "saved settings contain errors"
  dialog. An integer setting given as a boolean or a float (`"window_hours": true`,
  `"smtp_port": 27.5`) is now refused too, where the engine would have silently fallen back to
  its default. The two diagnostics buttons stay open, and the child environment only carries
  strings.
- **The scheduled tasks no longer show a window.** From the source tree they run
  `python.exe`, a console program, so every trigger opened one - and two at logon, when both
  tasks caught up a missed slot. They now run `pythonw.exe` when it sits next to the
  interpreter; the frozen archive is built `--windowed` and was never affected. On Windows, the
  alert task no longer catches up at logon either: the daily report is catching up and holds the
  instance lock, so the alert could only be refused - after opening that second window. A task
  installed by an earlier version keeps its previous command until the settings are saved again
  from 1.7.15.
- **The history is flushed to disk before it is renamed.** `write_text` followed by
  `os.replace` left a window where the renamed file was not yet synchronised, so a power cut
  could truncate it. The temporary file is now created with `mkstemp`, `fsync`ed and then
  renamed, as `config.json` and the secrets already were - it was the last store left in that
  state.
- **The consent screen no longer says the domains are contacted.** It lists every domain the
  engine cites, including those it never queries; the label becomes "Domains cited by the
  engine" in the nine languages, and the count stays visible.
- **The engine fingerprint no longer quotes a stale size.** The docstring spoke of a SHA-256 of
  248 KB for a 255,985-byte file; it no longer fixes a size that moves at every re-pin.
- **The report's `Message-ID` no longer carries an invented domain.** The header was built on
  `@noursecbot.local`, an mDNS name that does not exist and that some filters penalise; it now
  follows the standard library's derivation from the machine name.
- **German advisory titles are translated in full.** CERT.at and BSI CERT-Bund titles kept
  fragments such as « Angriffe gegen », « Hotfix verfügbar » or « Jetzt patchen! ». The glossary
  now covers the CERT and press idioms, measured on live titles: no German left on 30 CERT.at
  titles (was 4) and 30 BSI titles (was 1).

### Changed

- **The engine is re-pinned to `8a11732`, and the brief counts 130 sources (122 feeds and 8 API
  collectors).** `collect_redhat` ran on every pass but its name was missing from the advertised
  total, so the README said 129 while the engine queried 130. A completeness test in the engine
  repository now fails on any collector that is neither declared in all four places nor actually
  called, and the six API collectors that declare a link now have a clickable section title in
  the report.

## 1.7.14, 1 December 2026

### Fixed

- **A fresh installation can finish the wizard again.** The consent checkbox never wrote its
  value, so "Finish" sent the user back to the consent page and saved nothing. The checkbox
  now records the consent where it is given, and the test follows the real path instead of
  injecting the value. The regression was in 1.7.8 to 1.7.13.
- **"Preview" produces a file even after the daily report has gone out.** The engine's "one
  report per day" guard also applied to the preview; the preview now bypasses it, so the
  button no longer says "done" without writing anything.
- **"Delete all my data" refuses while a scheduled run is live.** The guard only saw launches
  from the window; it now takes the instance lock, also covers a send test in progress, and
  erases the two write locks with the rest.
- **The Linux instance lock keeps its exclusion when its folder was prepared by someone
  else.** The fallback used a new temporary folder per call, so two processes could both
  believe they were alone; it is now a fixed, private folder.
- **A run no longer inherits the shell's engine variables.** The child environment is built
  from a whitelist: `FORCE_VEILLE`, `PREVIEW_OUT`, `MODE_ALERTE`, `PYTHONPATH` or
  `SSL_CERT_FILE` left in the profile cannot change a run or its TLS anchor.
- **The Linux keyring fallback is no longer silent, and `secret-tool` has a timeout.** The
  plain-text fallback is journalled and `clear` is checked; a keyring that does not answer is
  reported instead of freezing - or blocking - the start, and a `clear` that leaves the entry
  behind is reported instead of being written to the journal alone.
- **The interface keeps up with its content.** The scrollbars follow the text and the lists
  they scroll, a stack emptied on purpose is no longer refilled with the engine's examples,
  the final status is shown even when the page changed during a run, and a copied report
  reaches the clipboard on X11.
- **The perimeter file is checked the way the engine reads it.** An empty `targets` list is
  refused instead of failing at 06:00, a product set to `null` stays deleted when the wizard
  is saved again, and a section the file's own conventions do not know is no longer hidden
  from the check. Removing a product from the stack page now writes that explicit deletion
  instead of dropping the key, which left the engine's default in place.
- **The webhook message accepts `http://`**, as the check always did, in all nine languages.
- **The secret and the configuration are written atomically and exclusively.** A random
  temporary file (`mkstemp`, 0600), `fsync`, `os.replace` and a file lock replace the
  predictable `*.tmp` path; two writers can no longer lose each other.
- **The data folder, `config.json` and the journal are private on Linux** (0700 and 0600).
- **The test e-mail is a valid message.** Its subject is RFC 2047 encoded, `Date` and
  `Message-ID` are set, and the socket is closed when authentication fails.
- **The scheduled task and the systemd unit escape their paths.** An `&` in the XML command
  and a `%` in `ExecStart` are handled; the Linux unit retries a failed run for two hours
  instead of losing the day.
- **A damaged history, a secret store that is not an object, or a setting that is not a
  string no longer stops the application from opening.** Each is reported instead of raised.
- **The wizard keeps what it was given.** The chosen language is saved, a distinct recipient
  is no longer overwritten by "Test sending", an invalid text size falls back to 10, and a
  failed legacy-key migration no longer blocks the start.
- **The scheduler's deletion checks its return code, its next-run probe has a timeout, and
  Linux no longer displays 1970.**
- **The uninstallers honour `SECDailyBrief_DATA`, the portable folder and `XDG_CONFIG_HOME`.**
  Every folder that exists is named: the Linux script prints the command that erases them, the
  Windows one offers to delete each in turn.
- **The doctor survives a malformed `engine.json` and reports a data folder that was too
  open.**

### Changed

- **The release chain is tighter.** In `release.yml`, permissions are read-only except in
  `publier` (the SARIF upload of `codeql.yml` keeps the one permission it needs). The
  tag/version check runs before the builds, `tzdata` is pinned, `build.sh` compares the
  package and `pyproject.toml`, re-reads the archive README and checks glibc by default, and
  `--relu-le` records the real review time: the verifier compares it with the commit that was
  reviewed, not with the merge that carries it. The README now says that the GitHub release
  page lists the pull requests while `CHANGELOG.md` is the changelog shipped in the archives.
- **Documentation follows the code:** 11 checks (12 on Linux), three workflows, `LANG`
  actually pinned in CI, the `tools/audit_sortie.py` command readable, the launch pages at
  129 sources, a historical note on `AUDIT.md`, a `SECURITY.md`, and `docs/RELEASE.md` now
  states the engine-invariant test rule and the order of a re-pin.
- **The engine is re-pinned to `3b9c2d9`.** The six national CERTs that had no weight now
  weigh 3: CERT Santé (FR), NKI (Hungary), DNSC (Romania), SK-CERT (Slovakia), INCIBE-CERT
  (Spain) and NCSC Ireland. A completeness test in the engine fails if any source has no
  weight; the application replays the same check on the vendored file.

## 1.7.13, 1 December 2026

### Added

- **Three sources: VulnCheck, Ivanti Advisories and CERT-FR SCADA.** VulnCheck joins the
  intelligence feeds (weight 2) with original exploitation research. The Ivanti monthly advisory
  rollup joins the alert feeds (weight 3); it enters the alert mode only when the perimeter names
  Ivanti. CERT-FR SCADA adds the industrial-control advisories the combined CERT-FR feed misses
  (Moxa, Belden, macmon, Kerberos), with the same French title table and weight 3. The engine now
  counts 122 feeds and 7 API collectors, 129 sources.

### Changed

- The engine is re-pinned to `ebc1cc8`, and the README moves from 124 to 129 sources. The old
  figure was already two short: the engine counted 119 feeds and 7 API collectors, 126 sources,
  at 1.7.12.

## 1.7.12, 30 November 2026

### Fixed

- **A hand-edited `config.json` or `perimetre.json` that does not hold a JSON object no longer
  breaks the startup.** The loader took the value as it was: `null` or an unreadable file raised
  before the window existed, and a `perimetre.json` of the wrong shape crashed on its first
  access. Both are now refused like an invalid JSON: the journal records why, and the
  application starts on its defaults instead of failing to open.
- **Two addresses pasted into one field are refused when they are saved.** The check was not
  anchored: `a@b.co, other@c.de` passed, and the engine refused it four minutes later at the
  06:00 run. The whole value must now be one address; a comma, a semicolon or a colon ends the
  match.
- **Unchecking an alert channel is enough to save.** A URL left in a disabled field blocked the
  save, and the message named another channel. Only active channels are checked, and the faulty
  one is named from its own field instead of being guessed from the checkboxes.
- **A failed save is reported, and the tokens in service do not change.** The wizard wrote
  `config.json` before the secret, so a full disk or a locked keyring left the new addresses with
  the old webhooks, silently. The three writes - secret, settings, perimeter - now sit under one
  guard; on failure the journal records the reason, a translated message shows it, and neither
  the settings nor the webhooks in use are replaced.
- **"Delete all my data" takes the preview text and the set-aside perimeter.** `preview.txt` is
  the whole report in plain text, and `perimetre.json.invalide` keeps the countries, stack and
  targets from before a restore; both survived the erase. `preview.txt` is now named in the
  erase list, and the `*.invalide` copies are taken by pattern, like the `*.tmp` files.
- **A legacy engine key left in `config.json` is no longer silent.** The compatibility copy of
  an NVD, Ransomware.live or GitHub key predates 1.7.9. At startup the migration moves it to the
  encrypted store and removes it from `config.json` when that write succeeds; if the migration
  fails, the key stays, every rewrite logs it by name, and the doctor reports it as a clear-text
  secret until a later startup removes it.
- **The Linux instance lock checks who prepared its directory.** A predictable folder in a
  shared `/tmp`, created by another account with loose rights, was used as-is; the owner and the
  mode are checked now, and the lock falls back to a private `mkdtemp`.
- **The journal no longer drops lines when two threads write at once.** `journaliser()` closed
  and reopened the handler of every other caller on each call, and `logging` then reported its
  own error while losing the line. It reuses the handler that already points at the file.
- **A source name containing `&` is escaped once, not twice.** The trend block escaped each
  name, then the page escaped the whole line again: a feed called `A & B` displayed its name as
  `A &amp; B`, and the plain-text brief printed the entity too. The line is now plain text, the
  HTML report escapes it once, and both readings show the name as written.
- **A run keeps only the tail of the engine output, and the network check reads headers only.**
  The result held every line the engine printed, which the interface never reads, and the
  connectivity probe downloaded the whole CISA JSON - 1.9 MB - before deciding the network was
  there. The buffer is bounded to 200 lines (the journal keeps everything) and the probe closes
  after the headers: 4.7 s become 0.55 s on the CERT feed.

### Changed

- The engine is re-pinned to `ee244ff`, which carries the escaping fix and clears the last two
  static-analysis notes the engine had: `html` was imported two ways, and the four abutting
  literals of the report head now say `+`.

## 1.7.11, 29 November 2026

### Fixed

- **"Delete all my data" refuses while a run is in progress.** The button was never disabled and
  the check was missing: the child engine survived the window, rewrote state after the erase and
  could still send the mail. The erase now says why it waits, and removes the history lock and its
  temporary file with the rest.
- **The secret file is written atomically.** It was truncated in place and holds the mail
  password, the webhooks and the API keys together: a crash during the write lost all of them. A
  temporary 0600 file is written, synced and renamed, so the previous file survives any failure;
  the startup migration now journals a refused write instead of returning in silence.
- **The scheduled task no longer kills the run before the runner does.** Its limit was twenty
  minutes from launch while the runner's own is twenty minutes from the engine's start, after
  preflight: the Planificateur always won, and the "timed out" line was never written. The task
  now allows thirty minutes, and a test keeps the margin positive.
- **The history lock is taken from the system.** A lock created as a file could be reclaimed from
  a live writer after two seconds. `flock`/`msvcrt.locking` release themselves when a process
  dies, so no orphan exists and two writers really wait for each other.
- **The archive READMEs and the repository README tell the truth again.** The Windows README
  announced eleven diagnostic checks including a "perimeter file" (there are ten, eleven on Linux
  with the systemd session) and a run of "one to two minutes" (three to six); `uninstall.ps1`
  removed only the daily task, not the alert one; the repository README said both archives carry
  `uninstall.ps1` where Linux carries `uninstall.sh`; the 1.7.10 notes said NVD falls back to ten
  analyses "a month" where the engine caps per run, and described a graceful stop the child never
  gets.

## 1.7.10, 29 November 2026

### Changed

- The engine is re-pinned to `9059780`, which adds **CERT Santé**, the French health-sector CERT,
  to the advisory sources. It publishes advisory-grade items only - product, CVE, fix - and its
  headings are `Product - CVE`, so nothing needed translating; the source is capped at ten items
  per run. The engine noted the health angle as missing, and this closes it for French readers.

### Fixed

- **"Delete all my data" now removes the password it promised to remove.** On Linux the secret
  can live in the desktop keyring, and only the file was deleted: the entry stayed. It is cleared
  now; the log handlers are closed before their files are unlinked (Windows kept the journal),
  the engine's caches go with the rest, and whatever resists is named to the user instead of
  being swallowed by an `except OSError: pass`.
- **The diagnostic no longer calls an unreadable secret file OK.** When its mode cannot be read,
  it reports a warning with the reason instead of printing `0000` next to a green check.
- **The uninstaller clears the keyring too.** `uninstall.sh` removed the systemd units and pointed
  at the data folders, but a password kept in the desktop keyring stayed behind. It now asks
  `secret-tool` to forget the entry, with the same attributes the application used, and the
  archive README says so.
- **The three API keys are checked for shape before they are saved.** A truncated NVD key, a
  GitHub token pasted with its quote, or a value too short to be a key used to be stored anyway:
  NVD then fell back to ten analyses per run and GitHub answered anonymously, and nothing said so
  before the 06:00 run. NVD must be a UUID, GitHub a `ghp_`/`github_pat_`/40-hex token, and
  Ransomware.live a credential-shaped string; an empty field stays valid, since all three are
  optional.
- **A key left in `config.json` before 1.7.9 moves into the protected file at startup.** Editing
  `config.json` by hand was the only way to set these keys, and `config.enregistrer` kept
  re-writing them there; they are copied into the secret store once, then the settings are
  rewritten without them. If the store is unavailable the readable copy stays, rather than losing
  the key.
- **A stuck engine no longer freezes the window.** The runner waited for the engine with no limit
  at all: a hung run left every button disabled until the window was closed, without a message.
  The wait is bounded to twenty minutes; the process is then killed, since Windows has no
  graceful stop for a child, and the run is recorded as timed out in the history.
- **The hour you pick is this computer's local time, and the wizard now says so.** The time zone
  only decides which day the engine treats a report as covering: choosing Asia/Tokyo never moved
  the trigger. The archive READMEs and the repository README say it as well.
- **A scheduled task can no longer be anchored in the past.** Choosing 06:00 at 14:00 built
  today's 06:00, and `StartWhenAvailable` could send a report at installation; the boundary is
  now the next occurrence of that hour, and the alert task's first slot is the next hour on.
- **Two writers no longer lose a history entry.** `historique.json` is read under the same lock
  that guards the write, so a second session writing in the same second waits instead of
  overwriting; a lock left by a killed process is reclaimed after two seconds.
- **A bad SMTP port is reported where it is set.** `smtp_port` was only passed to `int()` at send
  time; a non-numeric or out-of-range value is now named by the settings validation, like the
  other fields.

## 1.7.9, 28 November 2026

### Added

- **The three API keys have their own page.** The NVD, Ransomware.live and GitHub keys were
  already read by the engine, and nothing let you type them: they are fields on the planning
  page now, stored in the same protected file as the mail password, and shown back when you
  return to the page.

### Changed

- The engine is re-pinned to `6da5775`. Its only difference from `7d6bc40` in `veille.py` is
  four comments on bare `pass` statements, so no behaviour changes; the archives carry them,
  and the checksum in `vendor/engine.json` moves with the pin.

### Fixed

- **The first "Terminer" no longer dies when the task cannot be scheduled.** On a Linux machine
  without a systemd user bus, scheduling fails after the settings are written; the failure
  message was written to a status line that only the panel created, so the wizard ended on an
  `AttributeError` and said nothing. The message appears, and the panel then shows it.
- **`--doctor` now says which protection the secret has on Linux.** It used to print "keyring or
  a `0600` file, whichever applies", which answers neither case. It decodes the base64 the file
  actually holds: the `secret-service` marker means the desktop keyring keeps the secret,
  anything else means base64 readable by its owner and root. It reports the file's real mode
  rather than assuming `0600`, names `libsecret-tools` when the package that would provide a
  keyring is missing, and warns when other accounts can read the file.
- **The archive READMEs match what the program does.** The instructions enter the folder the
  archive creates before `./SecDailyBrief`; the first configuration needs a display, and a server
  without a graphical session cannot be configured from the package alone; the eleven diagnostic
  checks are ten plus the systemd session on Linux; the glibc sentence states 2.35 instead of
  pointing at release notes that never mention it. Portable mode says which secrets travel: none
  under DPAPI or a keyring, and clear-text base64 when Linux has no keyring, with the warning
  that goes with it. "Delete all my data" no longer claims to erase everything, and `--doctor`
  reports a damaged secret file instead of dying on it.
- **The Linux archive explains Linux.** It still carried the Windows README: `%APPDATA%`, a
  `.exe`, a scheduled task, an antivirus section. It has its own text now, with
  `~/.local/share/SecDailyBrief`, the systemd user timer, `uninstall.sh` and the `--doctor`
  command line, and the version bump moves both titles together so neither can drift.
- **`docs/ALERTES.md` no longer promises encryption everywhere.** On Linux without a keyring,
  the webhook addresses and the mail password are base64 in a file only their owner can read
  (mode 0600), not ciphertext. The page says so, and says where `--doctor` reports which case
  the machine is in.

## 1.7.8, 28 November 2026

### Changed

- The engine is re-pinned to 7d6bc40, which carries five commits: sources ranked by what they
  contribute rather than by volume, an honest trend, a dead computation removed, an alert counted
  only when posted, and an HTTP check on webhook addresses.

### Fixed

- **A stale keyring entry no longer overrides the secret file** on Linux. The keyring was queried as
  soon as `secret-tool` existed, even when the file held clear text, so an old entry won and the SMTP
  password was refused without explanation. It is consulted only when the file holds the
  `secret-service` marker, which is what designates it.
- **The Linux instance lock is per user.** It lived in the shared temporary directory with mode
  `0600`: a second account could not open it, an uncaught `PermissionError` at startup, and both
  contended for the same lock. It now sits in `XDG_RUNTIME_DIR` or a `sdb-<uid>` folder, opened with
  `O_NOFOLLOW`.
- **"Next run" showed sixteen digits on Linux.** systemd answers in microseconds; the value is
  converted once, in the planner, instead of being printed raw.
- **The time zone was only detected on Windows.** `zone_iana()` returned the default everywhere
  else, so the assistant proposed Brussels to any user outside Western Europe. `TZ` and the
  `/etc/localtime` link are read first.
- **The history held six days and a half.** A 60-entry bound for a seven-day window, while the report
  plus eight alerts write nine entries a day. The bound is 200.
- **A newline in an address could inject a mail header.** The test message is assembled by hand and
  accepted it in the sender or recipient, where the engine refuses it. Both are refused now.
- **A callback could fire after the window closed**, printing a `TclError` in a console nobody reads.
- **The Linux archive carried neither the MIT licence nor the changelog**, and no uninstaller: the
  copy of a `build/uninstall.sh` that did not exist was hidden by `|| true`. It now gets `LICENSE`,
  `CHANGELOG.md` and a real `uninstall.sh`, and the build refuses to continue without it.
- **The build rewrote a tracked file.** `sed -i` on `build/README.txt` dirtied the working tree after
  every build, and the next commit carried the previous version. The versioned copy is generated.
- **`docs/ALERTES.md` documented a command that no longer works**: `SLACK_WEBHOOK=… python
  veille.py --alerte` sends nothing, since the engine reads `WEBHOOKS` as a JSON list.

- **A corrupted state file no longer closes the door.** config.json truncated, secret.dpapi
  copied from another machine or written by another account, perimetre.json invalid: three
  ValueError, binascii.Error or OSError raised while the window was still being built, so the
  application refused to open and the user had no way to fix anything from the interface.

  The secret stays strict, deliberately: an altered blob must be visible. It is the caller that
  gives way. Settings fall back to the defaults, which brings the wizard back; secrets fall back to
  none, which makes the assistant ask for the password; an unreadable perimeter falls back to empty,
  which the page already knows how to report. Each fallback is journalled with its cause.

### Fixed

- **The immediate alert task stopped after one day on Windows.** Its trigger was a TimeTrigger
  with a repetition bounded to P1D: a time trigger fires once, so that duration bounded the only
  series it would ever start. Measured on 28 November 2026 with a two-minute equivalent: two runs,
  then Next run: N/A, and the task stays registered but never fires again. The alert task is
  installed for eight runs every three hours, so alerts would have died after its first day.

  The repetition is now unbounded, which the same experiment confirms: five runs in five minutes,
  next run still scheduled. The daily task keeps its two-hour retry window, since a
  CalendarTrigger renews it every day. The task installed on this machine was regenerated.

### Fixed

- **Five remarks from a Reddit review of `app.py`, all confirmed in the code.** The Slack webhook,
  the Discord webhook and the Telegram token were plain entries, readable on a shared screen or in
  a screenshot, while the SMTP password was masked; all four are masked now. A channel switched on
  with an empty address, a webhook without `https://`, or a Telegram token that does not look like
  one, is refused at save time instead of failing silently three days later; the rule lives in
  `config.canaux_invalides` so it can be tested without a window. `SDB_PAGE` replaces
  `SECDailyBrief_PAGE`, the old name still being read for existing scripts. "Erase my data" now
  erases what makes a reset a reset: history, seen articles, statistics and the generated reports,
  which it used to leave behind. And a comment said `endor/` where it meant `vendor/`.


- **The history showed every run twice, once finished and once failed.** The journal named the
  cause of the failure: Could not find a suitable TLS CA certificate bundle, six times in two
  days. The engine child process inherited the environment and 
requests did not always find its
  certificate bundle, so the run died in 0.1 s and nothing was sent.

  - the runner now sets REQUESTS_CA_BUNDLE and SSL_CERT_FILE from the certifi file the
    diagnostic already validates, and warns when it is absent;
  - two runs written in the same second with the same mode are merged, the worst status winning:
    they come from one launch seen by two processes;
  - the duplicates were not two processes at all: a test that walked through main() wrote into
    the real journal and the real history, because no conftest.py isolated the data directory.
    One now does, for every test: after a full suite, both files are byte-for-byte unchanged;
  - history entries carry their **origin** (interface, planificateur, ligne de commande),
    shown as a fifth column. The scheduled task now passes --planifie, so an automatic send can
    be told apart from a manual one. Without it, the duplicate was impossible to attribute.

## 1.7.7, 27 November 2026

Changes accumulate here between two versions. When one is cut, this section becomes the release
notes and a new empty one takes its place: nothing gets lost, and nobody has to reconstruct what
happened since the last tag.

### Fixed

- **The daily report no longer accepts `javascript:` or `data:` links.** The alert renderer
  checked the scheme; the report did not, and rendered hrefs from five lists straight out of feed
  content. Escaping stops an attribute breakout, not a scheme: and the report opens in the
  browser. A crafted feed link now appears as plain text, and a test renders one to prove it.
- **A scheduling failure is no longer silent.** `_programmer` swallowed both exceptions: the user
  believed the task was installed, the panel said "no run yet", and nothing explained why. The
  failure now reaches the journal and the status line, in nine languages.
- **The diagnostic stopped announcing DPAPI on Linux**, where the secret lives in the desktop
  keyring or a `0600` file.
- **Hackmageddon failed on every run** with `unreadable feed`, and the report said so in its
  warning line. The feed is fine: its host closes the connection when the client accepts gzip,
  and answers normally when it asks for `identity`. The fetcher already retried with a reader
  agent; it now retries once more without compression. The source reads again.
- **The silent-source banner cried wolf on blogs.** A PSIRT that stops for two weeks is a
  problem; Bellingcat, DoublePulsar or watchTowr publishing monthly is not. Blogs now get 45 days
  before being reported, advisories keep 14. The line that listed six names for the wrong reason
  now lists only real silence.
- **The About window spoke English inside the French interface.** Its title and three labels had
  never been translated, and the title doubles as the panel button: so the bottom bar read
  `About` next to `Réglages` and `Faire un don`. It now reads `À propos`, `Moteur`, `Licence`,
  `Dépôt`, and a test fails if one of them goes back to the English string.

### Added

- **Dependabot and CodeQL.** Dependabot opens one grouped pull request a week for the Python
  dependencies and for the actions, so a vulnerable version is reported instead of being waited
  for. CodeQL reads the code on every push, every pull request and weekly, with
  `security-and-quality` queries: a dangerous pattern is now caught by a machine rather than by a
  reader's attention.

### Changed

- **The report gives the important five the room the unimportant ones were taking.** Measured on a
  real run: 126.5 KB of HTML before, 100.3 KB after, and the five priorities now fill 5 % of the
  message instead of 2 %.
  - the legend and the twenty-eight-country list became one footer link to `SOURCES.md`;
  - an item already listed under *Top priorities* is marked `↑ listed above` in its section
    instead of being detailed twice;
  - the IBM footprint keeps every country and its count, plus three examples, instead of 45 titles
    that all came from the sections above;
  - a description is printed only for a red item, and only when it says something the title does
    not; Red Hat repeated its title word for word;
  - commercial items (Black Friday, −78 %, robot vacuums) are filtered like any other off-topic.
- **Two off-topic articles the brief should never have carried.** *« Oui, on peut faire tourner
  macOS sur une base Linux »* passed because the relevance filter read the summary, where the word
  "securite" appeared; a CNIL guide passed because `cnil` was itself one of the threat keywords.
  Relevance is now judged on the title, `cnil` left the keyword list, and a new source option
  `require_any` admits a CNIL item only when it speaks of a sanction, a fine, a formal notice or a
  breach. Measured: 95.5 KB of HTML before, 90.2 KB after.
- The engine is re-pinned to `337b4f2`, which carries the relevance fix. It also reads the silence
  banner from the run in progress
  rather than from the database: the first run after the measurement change still named four busy
  feeds, because only a completed run could have written the new dates. With this, the banner is
  empty on a day when every feed answers.
- The previous re-pin, `1983983`, carries the report changes above and the
  silent-source and compression fixes (`e4932ae`). It also stops measuring a feed's silence on
  what we keep: CERT-EU, Microsoft Security, Dark Reading, SANS ISC and Unit 42 were reported
  silent for 33 days while all five had published within 48 hours: their items are filtered out,
  so no row was ever written, so a busy feed looked dead.

## 1.7.6 , 27 November 2026

This release exists because 1.7.5 does not say everything it should. Three defects shared one
cause: the interface knew a fact and looked for it in the wrong place.

### Fixed

- **"Check for updates" now hands you the checksum.** The dialog said a version was available and
  offered to open the releases page, leaving the reader to find `SHA256SUMS` alone: the step
  everyone skips. The GitHub API publishes a digest per asset, so the dialog now shows the SHA256
  of the archive built for this machine (Windows or Linux, portable or not), in a **selectable
  field**, because a message box cannot be copied from. When no digest is published, it points at
  `SHA256SUMS` instead of showing an empty box.
- **The About window read `Engine:?` in every released binary.** It looked for
  `vendor/engine.json` next to the executable, while PyInstaller stores it under `_internal/`.
  `engine.dossier()` knows the difference: the diagnostic used it, the window did not. The line
  now carries the pinned commit, and **disappears entirely** when the lock is unreadable: a line
  that announces "unknown" is a defect wearing a translation.
- **The About window pointed at the engine's repository.** `Repository` now opens this one.
- The French sentence in the update dialog no longer carries an em dash.

## 1.7.5 , 27 November 2026

### Added

- **The alert channels now explain themselves.** Discord, Slack and Telegram each carry a blue
  question mark: hovering shows one sentence about what to paste, in the nine interface
  languages, and clicking opens [docs/ALERTES.md](docs/ALERTES.md) at the right section. That
  page gives the exact menu path, three illustrations, and the errors that go with each channel:
  `401` for a wrong token, `403` for a bot that is not in the chat, and `discord.gg` addresses
  that look like webhooks but are invitations.
- The chat alert header now carries the time it was sent and no longer uses an em dash:
  `SecDailyBrief · 3 alerte(s) · 27/11 11:48`. Three days later in a channel, nothing said when
  the alert had gone out. (Engine commit `4e076dd`, re-pinned below.)

### Fixed

- **The About window announced version 1.0.0.** The number had been written by hand and never
  touched again, so the window contradicted the panel, the badge and the archive names. It now
  reads the package version, through a method that a test can check without opening a window.

### Changed

- The engine is re-pinned to `4e076dd` (238 453 bytes,
  `5f9d18f8f0c014b50406f07de1de161d084f7355e3b2cd5825db34db90705552`).

## 1.7.4 , 27 November 2026

### Fixed

- **The Linux archive would not start on Debian 13.** The frozen binary asked for `GLIBC_2.42`,
  which Debian 13 (2.41) does not provide: `ImportError: libc.so.6: version GLIBC_2.42 not found`,
  raised by the bundled `libtcl8.6.so`. The glibc a binary requires is the one of the machine that
  builds it, and the release job ran on `ubuntu-latest`, which has moved to 26.04 (glibc 2.42).
  The Linux job now builds on **ubuntu-22.04** (glibc 2.35), so the archive runs on Debian 12 and
  13, Ubuntu 22.04 and later, and any distribution with glibc ≥ 2.35.
- The build script now **measures** the glibc the binary requires and refuses to ship when it
  exceeds the ceiling set by `SDB_GLIBC_MAX` (2.35 in CI). A runner upgrade can no longer
  reintroduce this in silence: it breaks the build instead of the user's first launch.

Reported by CoreInfini7y in [#5](https://github.com/Hormerty/SecDailyBrief/issues/5), with the
exact traceback and operating system.

### Fixed: navigation

- **"Back" no longer leads deeper into the wizard.** Opened from **Settings**, the assistant
  started on the mail page and its "Back" button went up to the consent page, then to the
  language page, which has no way out: the panel became unreachable, and the alert channels,
  which sit at the end of the walkthrough, could not be reached at all.
- **An "Alerts" button in the panel** opens the channel page directly. Changing a Discord
  webhook took a full walkthrough before; it now takes one click.
- **Going back from the channels page keeps what was typed.** The webhook addresses were re-read
  from the secret file, which had not been written yet, so leaving and returning emptied them.

## 1.7.3 , 26 November 2026

### Fixed

- The panel's **« Sources »** and **« Liens »** buttons did nothing in the released binary. The
  frozen application passes `--check-feeds` or `--check-links` to itself before handing the work
  to the engine, but its argument parser did not know those flags and rejected them with
  *unrecognized arguments*. They are now accepted and dispatched to `check_feeds()` or
  `check_links()`. Verified on the rebuilt binary: the check starts and queries the feeds.
- Those two buttons also demanded an SMTP password before running, although neither sends
  anything: and a missing password showed a mail error. Only `--run` and `--alerte` ask for it
  now; the rule lives in `runner.exige_mot_de_passe` and is tested.
- Building the environment no longer raises when no configuration exists yet: the sources check
  must be usable on a fresh install.

## 1.7.2 , 26 November 2026

### Fixed

- The Linux archive weighed twice the Windows one: 30,9 MB against 15,9 MB. The cause was not
  the platform: the Python shared library shipped by the CI runner (3.12) is not stripped, and
  carried 28 MB of symbol tables, most of the archive. `build.sh` now passes `--strip`, which
  takes that same library to 6 MB. The frozen binary is still executed after the build, so a
  broken library would be caught before the archive is published.

## 1.7.1 , 26 November 2026

### Added

- The diagnostic gained an eleventh check on Linux: **does the user systemd manager outlive the
  session?** A timer for 06:00 is installed, enabled and reported "active": and never fires,
  because `systemctl --user` stops its manager as soon as no session is open. `Linger=no` is
  silent, so the check says it, with the command that fixes it
  (`loginctl enable-linger <user>`).
- Inside WSL the check takes another tone: the distribution stops itself when nothing runs, so
  no setting makes scheduling reliable there. WSL is a place to test, not to plan.

## 1.7.0 , 26 November 2026

### Added

- **Linux**, built and tested on a real Ubuntu 26.04 inside WSL: not merely compiled in CI.
  The platform layer holds one implementation per system: DPAPI or the desktop keyring for
  secrets, a named mutex or `flock` for the single-instance lock, `%APPDATA%` or XDG for the
  data folder, `schtasks` or systemd timers for the schedule.
- The scheduler converts the same task XML into systemd units, so the two platforms share one
  description. The conversion knows that the daily task's `Repetition` of `PT15M` is Windows'
  catch-up window, not a quarter-hourly cadence: only a `TimeTrigger` becomes a periodic timer.
- `build/build.sh`, mirroring `build.ps1` with the same guards: including the refusal to
  produce an archive without `cacert.pem`.
- The release workflow now builds on both systems and publishes four archives with a single
  `SHA256SUMS`.

### Fixed

- The diagnostic announced "profil Windows" as the data folder whatever the system.
- `prochaine_execution()` called PowerShell with Windows creation flags on Linux, raising
  `ValueError` the first time a timer was actually installed.
- `.gitattributes` protected `.py`, `.md` and `.txt` from the CRLF conversion but not `.sh`:
  `build.sh` arrived with Windows line endings and bash refused `set -euo pipefail`.

All three were found by running the application on Linux, and were invisible to 135 passing
tests.

## 1.6.0 , 26 November 2026

### Added

- **Alerts can now reach Slack, Discord or Telegram**, not only the mailbox. Each channel is a
  checkbox of its own, and the wizard grew the fields they need: a webhook URL for Slack and
  Discord, a bot token and a chat id for Telegram.
- The chat message is short by design: a heading, one line per flaw with its score and source,
  the link underneath, and how many remain for the next pass. The daily report stays on mail: a
  144 KB digest in a chat window would only be scrolled past.
- Webhooks travel in the same DPAPI file as the SMTP password, never in `config.json`, because a
  webhook URL is enough to post.

### Notes

- If the mailbox is unchecked while no webhook is configured, the mail takes over again: a lost
  alert is worse than a redundant one.
- Slack wants `{"text": …}`, Discord wants `{"content": …}`, Telegram wants a token and a chat
  id: three shapes for one message, each covered by a test.

## 1.5.1 , 26 November 2026

### Changed

- The alert run no longer reads all 124 feeds. Measured over a real pass, it cost **43,5 MB**
  and about four minutes every three hours, two thirds of it for three hosts (elastic.co
  8,26 MB, MSRC 3,13, a FeedBurner aggregator 2,79) and a hundred blogs.
- It now reads the national CERT feeds, the three technical bodies without a country, and the
  services that feed its scoring: **10,94 MB** measured.
- Restricting it to CERTs was not enough: of the eleven report lines naming the author's stack,
  none came from a CERT; they came from Cisco PSIRT and Microsoft MSRC. The alert therefore
  also keeps the **vendor advisory feeds whose name matches a product in the stack**: PSIRTs,
  never blogs. Two feeds for this stack, 3,3 MB, so **14,2 MB** per run: two thirds less than
  before, with the keywords still covered.

## 1.5.0 , 26 November 2026

### Added

- **Immediate alerts, every three hours.** The engine has carried this mode since the bot's
  first version: a higher threshold, an eight-hour window, five items per mail, its own state
  file and a first-run seed that avoids a burst of messages. When the watching moved into this
  application, only the daily report was carried over: the alert workflow was left behind, and
  a critical flaw waited for the next morning. A second scheduled task,
  `SecDailyBrief-Alerte`, now runs the mode every three hours, and the wizard gained a checkbox
  to turn it on or off.

  The cost is real and deliberate: a full collection lasts about five minutes, so eight runs a
  day. In exchange, a flaw above the alert threshold reaches the mailbox within three hours.

- The diagnostic now says whether the alert task exists, so a user cannot believe they receive
  alerts that were never scheduled.

### Fixed

- `--alerte` called the engine's daily-report function. The engine chooses between the two in
  its own `__main__` block, which the frozen executable never enters, so the choice has to be
  made by the application: and it was not. The consequence was not cosmetic: testing the mode
  on a fresh data directory **sent a real daily report to the author's mailbox** on 26 November.
  The application now calls `main_alert()` explicitly, and a regression test asserts which
  function each mode reaches.

## 1.4.4 , 26 November 2026

### Added

- **CISA SSVC decisions** now drive the ranking. The engine used to infer exploitation from
  wording ("exploitation active", "dans la nature") and missed any source phrasing it
  differently. CISA Vulnrichment states it per CVE: Exploitation (none / poc / active),
  Automatable, Technical Impact. Entries carrying an `active` decision gain five points and a
  ⚔️ badge, a proof of concept two points and 🧪, automatable and total impact one point each.
  On the first real run: 27 CVEs read, 12 articles raised.

The lookup is bounded to forty CVEs per run, taken from the highest-scoring articles, and
cached: including "the CISA has not ruled", so a silent CVE is not asked twice.

## 1.4.3 , 25 November 2026

### Added

- **Ubuntu and Red Hat** join the collected sources, the first distributions in the engine. A
  brief answering "is this version affected" was silent on the two platforms most server fleets
  run. Ubuntu publishes a numbered advisory feed; Red Hat publishes none, so the engine queries
  its security data API and keeps the CVEs published inside the window.

### Changed

- A KEV entry now opens its detail with the **CISA remediation deadline** when the catalogue
  gives one, and with the first two CWEs otherwise. Both fields were fetched and cached, and
  neither reached the report.

### Fixed

- The ENISA EUVD source pasted its raw exception into the daily error line; it now uses the
  same short reason as every other source.

## 1.4.2 , 25 November 2026

### Added

- **NCSC Ireland** joins the national CERT feeds. It publishes in English, with CVE
  identifiers, which makes it the simplest source added so far: no phrase table, no
  translation to keep up.

## 1.4.1 , 25 November 2026

### Added

- **Nine national CERT feeds** reach the application: Italy, Luxembourg, Austria, Norway,
  Finland, Hungary, Romania, Slovakia and Spain. Their titles are translated to English:
  eleven phrase tables, plus pattern rewriting where the product sits in the middle of the
  sentence (Hungarian, Romanian, Slovak).
- The **first `SHA256SUMS` file** is attached by the release workflow: one file, produced from
  the archives themselves, instead of checksums typed into the release notes.

### Changed

- The engine is re-pinned to `92e752d`, which carries the CERT work, the corrected source
  error messages, and `SOURCES.md`: the inventory of which CERT is covered and why the others
  are not.

### Fixed

- An accented character from the engine lost its accent in the journal (`NVD (�diteurs)`). The
  child's output is decoded as UTF-8, then as the Windows code page when that fails, instead
  of being replaced silently.
- A source in error now says **why** ("délai dépassé", "injoignable", "HTTP 403") instead of
  pasting a Python exception into the daily mail.

## 1.4.0 , 24 November 2026

### Added

- **Portuguese, Hindi and Mandarin Chinese.** The interface now speaks nine languages. The
  Devanagari and CJK glyphs rely on the Windows font fallback, which was checked on captures
  rather than assumed: both render without missing-glyph boxes, and the labels fit the
  buttons.
- Traditional Chinese is not distinguished from Simplified: a `zh-TW` system lands on the
  Simplified strings. Adding a `zh-Hant` variant would be a separate dictionary.

### Changed

- The test that checks an unsupported language now uses a code that can never be added
  (`xx-XX`). It had twice failed because it named a real language that later got translated.

## 1.3.0 , 24 November 2026

### Added

- **The time zone is detected on first run.** Until now the wizard offered Brussels, the
  author's zone, to everyone. Windows zone names are now translated to their IANA equivalent;
  a zone outside the table keeps the default, and a zone the user has chosen is never
  overwritten.
- **"Check for updates" button** in the panel. It asks GitHub on demand, reports whether the
  installed version is current, and offers to open the download page when a newer one exists.

### Fixed

- The diagnostic and the startup update banner updated the interface from their worker
  thread. Tk rejects this with "main thread is not in main loop", so the diagnostic report
  could fail to appear while the window stayed on its waiting state. All background work now
  goes through a single helper that polls from the main thread, and the test suite treats
  unhandled thread exceptions as errors.

## 1.2.1 , 24 November 2026

### Fixed

- The `README.txt` inside the archive announced version 1.1.0 in the 1.2.0 package. The
  title is now written by the build script from the package version, and the script reads
  the copied file back before packaging: a line maintained by hand does not follow the
  version, and this one did not.

## 1.2.0 , 24 November 2026

### Added

- **German, Spanish and Italian.** The interface now speaks six languages; a system set to
  any of them lands on it directly instead of falling back to English. The report itself is
  still written in English: only the application is translated.
- **Saved settings are checked at startup**, like the perimeter file. A `config.json` edited
  by hand used to stay wrong until the next run; it is now named at launch, with an offer to
  open the page that fixes it. The settings are never reset: that would erase the address.

### Changed

- The version is checked at build time across the package, the Windows properties and
  `pyproject.toml`, and publishing is done by a workflow rather than from a workstation.

## 1.1.0 , 24 November 2026

### Added

- **Portable mode**: a second archive, marked with `portable.flag`, whose data lives in a
  `data` folder next to the executable instead of the Windows profile. The diagnostic reports
  the current mode, because the difference matters: in portable mode, deleting the folder
  also deletes the settings.
- **Seven-day history**, reachable from the panel: date, mode, status and duration of each
  run, without digging through the log.
- **Strict validation of the perimeter file** at startup. The faulty section is named:
  unknown section, `stack` as a list, empty keywords: and the example values can be
  restored. The faulty file is kept as `.invalide` rather than destroyed.
- Run statuses are translated in the status line and in the history.

### Changed

- **The version is checked at build time**: the package, the Windows properties and
  `pyproject.toml` must agree, or the build stops. Three copies of the same truth always end
  up diverging.
- The "Buy me a coffee" button uses the normal weight, like the others.

### Fixed

- The consent setting is no longer asked again on every return to the page.

## 1.0.0 , 23 November 2026

First usable version.

- Five-page wizard: language (FR/EN/NL), consent, sending account, stack, schedule.
- Control panel: run, preview, open the report, test sources, check links, log, diagnostic,
  history.
- Sending verified by a real message before saving; password encrypted by Windows.
- Daily scheduled task, with catch-up if the machine was off.
- Ten-point diagnostic, including the engine's ability to actually import and the presence
  of the TLS certificates.
- Engine embedded at a pinned commit, with its checksum verified on every build.
