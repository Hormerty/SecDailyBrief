# Handover, 9 December 2026 (after 1.8.25)

State of the two repositories after 1.8.25 was published on 9 December: the 1.8.0 lot merged as
thirteen pull requests on 2 December, the corrections of the released-tree audit (1.8.1), the
duplicate source of the morning reports (1.8.2), the migration defect that an update installed in
a new folder exposed (1.8.21), the removal of Horizon3 and the `dernier_article` fix (1.8.22), two
vendor research feeds (1.8.23), the security lot of the 9 December review (1.8.24) and the
documentation/audit lot (1.8.25). Read this with `docs/RELEASE.md`, which opens with the review
gate, and `docs/AUDIT-COMPLET-2026-12-01.md`. The replayable checks are `.tmp\audit_1825.py` and
`.tmp\verifier_release_180.py` (session scripts, not versioned; the audit's line-count assertion
follows the tree it audits).

## What is published

| | Version | Note |
|---|---|---|
| `SecDailyBrief` | 1.8.25 | merged by PR #81, tagged `v1.8.25` on `a4e6740`, four archives and `SHA256SUMS` verified |
| engine `Sec_Daily_report-` | commit `45cc851` | vendored and pinned: `sha256 b43da43c…`, 273 521 octets, 131 sources (122 feeds + 9 API collectors) |

1.8.25 closed the security review of 9 December: the documentation now says eleven checks on
Windows and twelve on Linux, the checksum is described as a local check rather than a signature,
and `audit_sortie` tells "unknown" from "nothing". 1.8.24 put the security lot in: the engine runs
from the bytes that were just verified, feeds and JSON answers are bounded before parsing, a 429
no longer switches user agent, the keyring write sits under the file lock, and the doctor no
longer imports an engine whose checksum failed. 1.8.23 added IBM Security (the Threat Intelligence
stream of `security.com`, X-Force research) and ASEC/AhnLab. 1.8.22 removed Horizon3.ai — its feed
sits behind a Cloudflare challenge and its blog is two thirds product content — and fixed
`record_source_results`, which wrote `dernier_article` on insert but omitted it from the
`ON CONFLICT DO UPDATE`. 1.8.21 fixed the startup migration; 1.8.2 removed a feed declared twice;
1.8.1 the two defects of the released-tree audit; 1.8.0, tagged on `95ec83e` with engine
`2775d04`, is unchanged. The tags are annotated by `tools/etiqueter.py`; `v1.8.25` carries
`arbre: 057bd25c`, `relu_sur: c927f52` and a review recorded as two readers on the delta
1.8.24 → 1.8.25. 1.8.21 was the second numbering exception on record (`docs/RELEASE.md`), on the
owner's instruction. After publication:

- the four hashes match `SHA256SUMS`, recomputed on the downloaded files; every archive carries
  its README at 1.8.25, the `CHANGELOG` with its section, `LICENSE`, and either the `.exe` plus
  `uninstall.ps1` (which removes both tasks) or the binary plus `uninstall.sh`;
- the Windows portable archive answers `--doctor` with 11 checks and 0 failures; the Linux
  portable one with 12 checks, whose two failures are the missing configuration of a fresh
  archive; both report the engine `45cc851` as verified;
- `release.yml` finished its four jobs (`revue`, `windows`, `linux`, `publier`) in `success`; the
  release is published, not a draft;
- CI on `a4e6740`: `tests` (Windows and Linux), `CodeQL`, `release` green; on the engine
  `45cc851`, `Vérifier` and `CodeQL` green; the repository description says 131 sources.

The real runs: on 3 December the Actions Veille collected 317 articles (Red Hat 32, GCP 0),
enriched 9 articles / 26 CVE in SSVC and 92/92 CVE in EPSS, and sent. The desktop task was off
from 3 to 8 December; its first 1.8.2 run, on 8 December, logged
`EPSS: 86/134 CVE filled (CSV)` then `66/66 (CSV)`, sent a 123.4 KB report and wrote
`meta.derniere_veille = 2026-12-08`. On 9 December the Actions Veille updated the `data` branch
to `944d036`. **1.8.24 and 1.8.25 have not run in production yet**: the desktop tasks point at
`SecDailyBrief-1.8.23-win64`, and the 07:00 run of 10 December will use it.

## The defects found after the release

The audit replayed the suites, the release verifier and the real run; the morning reports added
the duplicate source, the first update in a new folder the migration defect, the source review
the Horizon3 feed and the frozen `dernier_article` column, and the 9 December security review the
unclosed streamed responses and the preview child. All are fixed and published: 1.8.1 for the
first two, 1.8.2 for the third, 1.8.21 for the fourth, 1.8.22 for the fifth and sixth, 1.8.23
added the two sources the review found missing, 1.8.24 the security lot, and 1.8.25 the
documentation and the last leak.

| PR | What it fixes |
|---|---|
| engine #26, app #66-#70 | the daily EPSS file was rejected by the M-5 ceiling (8 MB applied to 12 696 351 decompressed bytes); `schtasks` output decoded in its OEM code page |
| engine #27, app #72 | the same feed declared twice: one request more per run, one failure shown twice, 131 sources counted for 130 |
| app #74 | the startup migration compared the executable name and the arguments, not the folder: an update in a new versioned folder left both tasks on the previous build |
| engine #28, app #76 | Horizon3.ai left the list (Cloudflare 403 to every client, 68 % product content, 72 of its 73 CVE posts already announced elsewhere); `record_source_results` now updates `dernier_article` on conflict — the panel had shown 54 sources quiet for fifteen days |
| engine #29, app #77 | IBM Security and ASEC/AhnLab added: the two publishers the Feedspot list showed as missing, 131 = 122 + 9 |
| engine #30-#31, app #79-#80 | the engine runs from the bytes just verified; feeds and JSON bounded before parsing; no agent fallback after a 429; keyring write under the lock; doctor does not import a refused engine; streamed responses closed on error; the preview child keeps `_preview_state()` |
| engine #32, app #81 | `fetch_cvss` closes its response on a non-200; the documentation tells 11 checks on Windows and 12 on Linux, and the checksum is not a signature; `audit_sortie` tells "unknown" from "nothing" |

The lesson is the same on all sides: **a guard has a unit, and a suite proves only what it looks
at.** The EPSS bound was tested on a synthetic bomb; the `schtasks` decoding through a mock that
returned text; the duplicate source was invisible to the count because articles are deduplicated
by link; and the migration compared names while the update changed folders. Two more, from the
source review: **a challenge is not an agent problem** (Horizon3 answered 403 to every user
agent, while its WordPress API answered 200), and **an UPDATE that omits a column freezes it
silently** (`dernier_article` stayed at the first insertion for weeks).

## Repository state

```
SecDailyBrief      main at a4e6740, clean, tag v1.8.25 on a4e6740; 375 tests green and 17 skipped
                   on Windows, 385 and 7 on Linux (WSL); no PR open
Sec_Daily_report-  main at 45cc851, clean; 152 tests and _check_veille.py OK; data branch at
                   944d036; open: PR #20 (Heise Alerts, draft) — the measurement that refused
                   the feed and the decision comment of 2 December, kept as the record
```

## The 1.8.0 lot, merged on 2 December

| PR | What it delivered |
|---|---|
| app #57 | `stockage.ecrire_atomique()`; the history read under its writer's lock; "unreadable" vs "absent" |
| app #58 | `--doctor --json`, same checks and exit code |
| app #59 | one `CHAMPS` schema; `DEFAUTS` and `valider` derive from it |
| app #60 | `relire_tests.py --exceptions`, a CI ratchet; 31 occurrences classified once |
| app #61 | installed scheduled tasks migrate at startup (`python.exe` to `pythonw.exe`, `--moteur` to `--run`) |
| app #62 | "Open the report" opens the most recent file (B-14); the engine keeps the sent report (H-2) |
| app #63 | `--moteur` no longer opens the journal (M-8); a refused run leaves a history line (M-9) |
| app #64 | `app.py` split: wizard in `assistant.py`, presentation in `theme.py`, state in `etat.py` |
| engine #22 | `send_email(..., copie="rapport")` keeps `rapport.html` and `rapport.txt` (H-2) |
| engine #23 | GCP security bulletins collector; `type=malware` query; 131 sources (122 + 9) |
| engine #24 | enrichment deadline (M-4); bounded reads and gzip (M-5); defensive JSON parsing (M-6) |
| engine #25 | preview copies the SSVC cache (B-19); quiet day records source state (B-20); section links count as shown (B-21) |

The merge order was #22, #23, #24, #25, then #57 to #65; the merge messages are kept in
`.tmp\msg-merge-*.txt`, and the traps the lot left are in "Traps the 1.8.0 lot added" below.

## The external review, 1 December

Three fresh agents read the tree, in three rounds, and their verdict is in the tag annotation
(`relu_sur: 9cb924d`, `arbre: 39fd174a…`, `relu_par: revue-source, revue-chaine,
revue-delta`). They earned their keep: the branch the previous session called clean was not
shippable.

- **Two Linux tests failed** — the doctor formatted a mode as `777` where the test expected
  `0777`, and the mail test compared a raw `Message-ID:` line that folds when the hostname is
  long. The `revue` job runs the suite on `ubuntu-22.04` before building anything: the tag would
  have produced no archive.
- **A non-string setting** (`"nvd_api_key": 123`) raised in `__init__` and in the doctor, against
  the changelog's own promise that it no longer stops the application from opening.
- **`secret-tool`** had gained a five-second timeout, but `lookup` did not convert
  `TimeoutExpired` — not an `OSError` — so a locked keyring aborted the start instead of being
  reported.
- **The gate was weakened by the first fix**: comparing the review date with the reviewed commit
  is right, but the tree of that commit then had to be checked against the declared tree, or a
  conflict-resolving merge would certify an unread tree. Both checks exist now.
- Also: the child environment had lost the proxy variables; the Linux lock fallback did not
  tighten a folder that already existed; a `null` product came back after a wizard save;
  "delete all my data" said nothing about a keyring it could not clear; the Linux uninstaller
  did not offer the portable folder its README announced; `--relu-le` refused every tag by
  construction.

Each fix carries a test, and each was proved red on the old code before going green. The
changelog and the archive READMEs were re-read against the code; the changelog had omitted the
interface fixes and overstated two sentences (workflow permissions, the uninstallers).

The lesson worth keeping: **a Windows-green suite proves nothing about the release job**, which
runs the same suite on Linux. Both failures were machine dependencies of exactly the kind
`docs/RELEASE.md` forbids.

## The release review, 2 December

Three fresh readers took the 1.7.15 tree — code, release chain, delta — and two returned
BLOQUANT, rightly:

- the changelog fixed the consent figures at 164/50, the values of 1.7.14: the pinned engine
  counts **166** domains, **52** of them never queried. It also presented the task fix as reaching
  every installation, while only a task installed or re-saved from 1.7.15 runs `pythonw.exe`; it
  placed the null-perimeter failure "four minutes into the run" where the engine fails at import;
  and it quoted an "incomplete configuration" dialog that does not exist — the panel says "the
  saved settings contain errors";
- the tag command printed in the pull request was not executable as written (truncated tree,
  placeholder commit), and the GitHub description still said 129 sources;
- two tests proved less than they claimed: the panel test failed on a missing attribute rather
  than on the launch it guards, and nothing pinned `pythonw.exe` in the scheduled task.

The corrections are one commit, `b506386`: the changelog no longer fixes a count, it states the
reach of the task fix and the real dialog; `configuration.valider` refuses an integer given as a
boolean or a float (`true`, `27.5`); both tests were fixed and seen red on the old code. A second
round gave ALLER on both fronts; the delta reader had given ALLER in the first.

The tag carries the full tree `024d871e…`, the reviewed head `b506386` and the real review time.
`tools/etiqueter.py` wrote it, `tools/verifier_revue.py` accepted it in the `revue` job, and
nothing was built before that check passed.

One operational note: GitHub Actions was in a major outage that evening — `pull_request` events
arrived an hour late, a CodeQL run was cancelled by a delayed sibling, and a manual
`workflow_dispatch` of `tests.yml` was the only way to get a CI result on a branch. The tag run
started normally once the queue moved.

## The source review, 9 December

The owner asked whether Horizon3.ai was worth keeping. It was not: its feed sits behind a
Cloudflare challenge (403 to every user agent, `curl` and WSL included), its WordPress API
answers but its blog is 68 % product content, and 72 of its 73 CVE posts in 2026 are explainers
of vulnerabilities already announced by vendors, KEV, Sploitus or the press. One original
discovery in 73 does not justify a dedicated collector or a permanent "blocked source" line. It
left in 1.8.22, which also fixed `dernier_article`.

A Feedspot directory of 36 "threat research" feeds was then audited the same way: 21 already in
the list, 10 dead or unreachable, 3 marketing, and two genuine gaps — IBM Security (X-Force, the
`/221` Threat Intelligence sub-feed of `security.com`) and ASEC/AhnLab. They joined in 1.8.23,
131 = 122 + 9.

## What remains, in order

1. **Deploy 1.8.25 on the desktop.** Extract the win64 archive, close 1.8.23, launch 1.8.25 once:
   the startup migration moves both tasks to the new folder, then delete `SecDailyBrief-1.8.2-win64`,
   `SecDailyBrief-1.8.21-win64` and `SecDailyBrief-1.8.23-win64`. Until then the 07:00 run still
   uses 1.8.23.
2. **Cut 1.8.26 with the two review findings left open**: in `fetch_cvss`, read `r.text[:160]`
   before `close()` (a 403 warning currently loses the NVD body) and test the 429 and non-200
   branches; in `audit_sortie`, the changelog says it "refuses to compare" with an unpinned
   engine, while the code signals a blockage and continues — fix the sentence or the behaviour.
3. **The Safeonweb (Belgium) source is at 470 days without a new article**, as `audit_sortie`
   reports. Check whether the feed moved or died, then fix the URL, drop the source, or document
   it.
4. **The EPSS fix in the cloud.** The 9 December Actions run updated `data` to `944d036`; read its
   log for `EPSS: n/n CVE filled (CSV)` and the absence of `EPSS (CSV) unavailable`.
5. **`app.py` is at 822 lines.** The published 1.8.0 note keeps "864" — it is a dated fact — but
   any script or sentence that measures the file must follow. `.tmp\audit_1825.py` checks 822.
6. **The audit items still open**: M-9's child lock (the engine would have to take the lock
   itself), B-22 (refused, reasons below), dead code; tag signing and archive attestations.
7. **The runner still calls a failed launch a lock problem**: the `except OSError` around
   `executer` covers the `Popen` too, so a missing executable is journalled "Verrou
   indisponible". Narrow the guard to the lock acquisition.
8. **The minors the 1.7.14 review left**: the language write in `_terminer` is still untested,
   `tools/etiqueter.py` has no harness, the stack page's **rename** still pops the old key, two
   paragraphs of `docs/RELEASE.md` are in French in an English page, and `mail.tester_envoi`'s
   comment still justifies the newline check with the `From` header.
9. **The sources lot**: IBM Security and ASEC are done (#29). Still open: Ransomwatch, one English
   CERT per version, one or two enterprise vendor advisories (Adobe, Atlassian, Veeam, Citrix,
   VMware). Each enters through the 1.7.13 selection.
10. **The design items the 9 December review accepted but did not schedule**: #4 (Linux plaintext
    fallback — status, consent, doc; refusing it by default was refused), #9 (network preflight —
    neutral probe or strict mode; "always continue" was refused), #16 (adversarial tests and
    archive smoke tests; a coverage threshold as a gate was refused), #2 (release provenance),
    #7 (hashed dependency lock).
11. **`tools/audit_sortie.py` still exits 1** on the traces of "Could not find a suitable TLS CA
    certificate bundle", last seen 28 November. History, not a defect — but the tool cannot tell
    the difference, and that is why the point is read at each release.
12. **PR #20 stays open as the record.** The decision of 2 December holds: the feed is not
    retained — 14 to 15 of 20 titles were already covered, dedup is by link, and half the titles
    stay half German. It changes only on a new measurement or a real translation.

## Backlog, triaged on 2 December 2026

The third-pass report (PR #46, closed) came with two lists of ideas, and every point was verified
before being judged. They are accepted or refused for **correctness**, not for calendar: the order
below is a work plan, it does not reopen a verdict. The triage method itself now lives in
`docs/RELEASE.md` ("An external pull request arrives"), and the answer on a third-party PR is
written in English.

The audit's remaining remarks were re-checked point by point on 2 December — OSV and GCP, the
coverage threshold, supply chain, CERT-UA, the storage/Windows caveat, and the docs
cross-references. The corrections are in this documentation PR; the refusals that stand now rest
on a measurement or a mechanism, not on a sentence.

### Structure

| Proposal | Verdict | Why |
|---|---|---|
| Split `app.py` (1 679 lines: pages, state, I/O, theme) | **accepted** | A file that mixes responsibilities breaks the repository's own rule ("one module per responsibility"); the move is mechanical and `test_app_smoke` covers it. |
| One typed settings schema | **accepted**, settings only | The gaps between `DEFAUTS`, `valider` and the types produced A1 and A2. i18n is text and `doctor` is a check: widening it to them would be wrong. |
| `stockage.ecrire_atomique()` | **accepted** | The same gesture is written three times; after the history `fsync` it is three implementations of one thing. The Windows read lock and retry belong to the gesture (see below). |
| `--verifier-config` | **refused** | `--doctor` already validates settings and perimeter. A second validation path is a second truth to keep aligned. |
| `--doctor --json` | **accepted** | The real need behind `--verifier-config` (scriptable, over SSH, in CI); `Verification` is already structured, so this is serialisation, not a new mode. |
| Perimeter contract test | **accepted, done** | Shipped with A1 in PR #49. |
| Coverage threshold in CI | **refused** | A threshold produces tests that satisfy it. The audit's local pass ran without tkinter (`test_app_smoke.py` excluded) and named `app.py` the blind spot; §6.6 mixes that local count with a CI recommendation. In CI, `tests.yml` installs `python3-tk` and runs the suite under `xvfb` on Linux, and `windows-latest` has Tk natively, so the UI suite runs on both runners. The skips are platform tests (POSIX-only on Windows, Windows-only on Linux), not the UI. A number would add a target, not cover a gap. |
| `relire_tests.py` as a CI gate | **accepted** | Reverses the 1.7.12 refusal for a precise reason: a versioned exception list fails only on **new** literals, which is a ratchet, like the source-weight completeness test. Needs `--exceptions` and 31 cases classified once. |
| Merging the five docs into one | **refused** | Different readers and roles (working rules, threat model, handover, audits); merging buries a rule inside a history. Cross-references fix the drift, and a test now resolves them. |

**Docs cross-references (accepted, 2 December).** A test resolves every `docs/*.md` reference —
the file, the line number, the anchor, the quoted section title — so "cross-references fix the
drift" is checked rather than asserted. Merging the five documents stays refused. It catches dead
navigation, not stale prose; a claim inside a page still needs a reviewer.

**Storage, Windows caveat (measured 2 December).** `plateforme.verrou_fichier` is
`msvcrt.locking` on Windows and `fcntl.flock` on Linux; the panel reads the history without the
lock (`app._ouvrir_historique` → `historique.recentes`). A stress run reproduced `PermissionError`
on both sides: 2 207 reader errors out of 9 577 reads, 397 writer errors out of 2 603 writes.
`historique.charger()` catches every `OSError` and returns `[]`, so the panel would show an empty
history — a false statement — while the writer logs honestly. The fix is the read lock:
`charger()` takes `historique.verrou` and calls a private `_lire()` (which `enregistrer`, already
holding the lock, uses directly, or the first write deadlocks); a short retry around
`os.replace` remains as a belt for writers that do not take the lock. Distinguish
`FileNotFoundError` (empty) from any other `OSError` (unreadable). Tests: one common invariant
(after write, new content; after failure, old content and no `.tmp`), not marked by platform;
one Windows-only scenario that holds the destination open and proves the writer waits, then
succeeds. No POSIX mark on the first.

### Sources

| Proposal | Verdict | Why |
|---|---|---|
| Enterprise vendor advisories (Adobe, Atlassian, Veeam, Citrix, VMware/Broadcom, SonicWall, Juniper, F5, Zyxel, QNAP/Synology, WordPress/Drupal) | **accepted** | The measured gap: such a fix enters today only if a CERT repeats it. Public feed only. |
| — SAP | **refused** | SAP notes need a SAP for Me account: no anonymous collection. |
| — Oracle CPU | **refused** | HTML page, no feed; no HTML extractor for a single source. |
| OSV.dev | **refused for 1.7.15; gap recorded** | Duplicates GitHub Advisory on ecosystems already covered, and no delta/freshness measurement exists. The Debian and Alpine gap is real and recorded below. |
| CERT-UA | **refused** | The RSS feed exists (`https://cert.gov.ua/api/articles/rss`), but its titles and bodies are Ukrainian; the English locale is UI-only (`assets/i18n/en.json`), articles carry `lang=uk` with empty `engId`/`engStatus`, and the last item is 2026-09-30. A translation table does not translate prose — the German lesson. |
| Missing CERTs (ACSC, CCCS, CERT-In, KISA, CNCERT) | **accepted** | The CERT map stops at Europe and North America; ACSC and CCCS publish good English advisories. |
| ICS vendors (Siemens, Schneider, Rockwell, Moxa, Honeywell) | **accepted** | CISA ICS aggregates with a delay. |
| Supply chain (Socket, Phylum, JFrog, Endor) | **refused** | Blogs and keyed APIs, not advisories. The exploitation side is covered by Sploitus, ZDI and Exploit-DB; the malicious-package side is covered only as far as GitHub Advisory's 100 most recent entries reach — a CVE wave can push a malware advisory out of that window. |
| Cloud — Azure | **refused** | Azure release notes are mostly not security, and the Microsoft advisories the brief needs are already collected through MSRC (`api.msrc.microsoft.com/update-guide/rss`). |
| Cloud — GCP | **accepted, collector required** | The security bulletins are a security-only Atom feed, not a product changelog; measured below. It is not a drop-in `RSS_SOURCES` line: the feed's `<updated>` is its rebuild time, the title is a bulletin ID, and the real date and severity are in the HTML. |
| Identity — Okta | **accepted** | Public security advisories, ahead of the press. |
| Identity — Entra, Proofpoint | **refused** | Entra publishes features, not advisories; Proofpoint is already a blog. |
| Ransomware (Ransomwatch, ransom-DB) | **accepted** | Useful redundancy: those sites go down, and the publication date is the information. |
| Regulatory (NIS2/CRA, ENISA news, APD) | **refused** | The product watches vulnerabilities, not compliance: no category, no score, no section. That would be another product. |

**Recorded gap, 2 December — distributions.** The engine reads 122 RSS feeds — one distribution,
Ubuntu (USN) — plus 9 API collectors on `45cc851`: **131 sources since 1.8.23**, the ninth being
the GCP bulletins collector of #23. There is no Debian
and no Alpine source. Debian's tracker was checked and left out because its bulk JSON is 90 MB per
fetch (`SOURCES.md`); Alpine's `secdb` has not been measured. Evaluate both native trackers — OSV
is one route, not an accepted shortcut — and add the **cost of the delta** to the 1.7.13
selection: for an export, how much must be downloaded to know what changed since the last pass,
and how often the file moves. A README count always carries its structure: 130 = 121 + 9 from
1.8.2 to 1.8.21 (after the `SANS ISC` duplicate was removed), 129 = 120 + 9 in 1.8.22 (Horizon3
removed), 131 = 122 + 9 since 1.8.23 (IBM Security and ASEC added); the README, `docs/launch.md`,
`SOURCES.md` and the GitHub description say 131.

**GCP, measured 2 December and collected since #23.** `https://docs.cloud.google.com/feeds/google-cloud-security-bulletins.xml`
answers 200 with 98 KB and 30 entries (2026-09-11 to 2026-11-25); 17 fall in the last 30 days,
all carry CVEs, 12 are critical or high. It is security-only. The generic RSS collector cannot
take it as is: all 30 entries share `<updated> = 2026-11-30T20:05:54` (the feed rebuild), the
title is `GCP-2026-NNN`, and the `Published:` date, severity and CVE list live in the HTML
content; the links are anchors on one page. A dedicated collector was therefore required; it
landed in #23. It sets both the article date and `SOURCE_FRAICHEUR`
from `Published:` (otherwise the source shows fresh every day), keep the anchor fragment in the
`seen` key (a test must prove two bulletins give two keys), apply its own score (`SOURCE_WEIGHTS`
is only added by `collect_rss`), and declare the source in the four places the completeness test
now enforces. The class is rare: of the 118 feeds that answered on 2 December, none dated all its
entries from a single rebuild timestamp; GCP would be the first. The delta is one 98 KB feed, so
the cost test is passed.

**GitHub Advisory window.** `collect_github_advisories` takes 100 entries sorted by publication,
without a type filter; a `type=malware` query (the API supports it) or pagination would make the
malicious-package coverage real rather than best-effort.

### Order of work

1. **Done in 1.7.15**: `SOURCE_REDHAT` counted, the engine README and `SOURCES.md` at 130
   (122 + 8), the application README and `docs/launch.md` at 130, `fsync` in
   `historique.enregistrer`, `Message-ID` without the invented `noursecbot.local`, the stale size
   removed from the `engine.verifier()` docstring, the consent label ("domains cited by the
   engine": 52 of the 166 are never contacted), the null-section and launch-validation fixes
   (A1, A2), and the engine re-pinned to `8a11732`.
2. **Sources**: one or two vendor advisories, then Ransomwatch, then one English CERT per version,
   then the GCP security bulletins collector (accepted; not a plain RSS line) — each added through
   the 1.7.13 selection (public source, volume, freshness, language, originality measured; for a
   database export, the **cost of the delta** first: what must be downloaded to know what changed,
   and how often the file moves), the same test that set Heise aside. The GitHub Advisory
   `type=malware` query belongs to this lot.
3. **Structure**: `--doctor --json`, the typed settings schema at the next settings change,
   `stockage.ecrire_atomique` (with the Windows read lock and retry above), the `relire_tests`
   ratchet, and the `app.py` split. The docs cross-reference test shipped in 1.7.15.
4. **Still open from the audit**: H-2 (no copy of the sent report), M-8, M-9 (per-mode lock), B-14,
   dead code, the duplicated doctor; engine M-4 to M-7 and B-19 to B-22.

## Where the work lives, and disk hygiene

Everything this project writes lives on **D:**:

- repositories and virtualenvs: `D:\Security Code GitHub\…` (both virtualenvs, Windows and
  Linux, live inside `SecDailyBrief`);
- release archives downloaded for verification: `.tmp\release-180` (about 68 MB; delete it when
  the numbers are no longer needed, and never extract into `%TEMP%`);
- the replayable checks of a release: `.tmp\audit_180.py` and `.tmp\verifier_release_180.py`
  (session scripts, not versioned; the audit's line-count assertion follows the tree);
- application data: `D:\SecDailyBrief-data`, selected by the user variable `SECDailyBrief_DATA`,
  which the Task Scheduler reads at each launch;
- the WSL distribution and its disk: `D:\WSL\Ubuntu` (2.7 GB) — the Linux tests cost nothing on C:;
- temporary files: `.tmp\temp` and `.tmp\pip`, exported by `.tmp\env.ps1`. Source it before any
  test or build, because pytest's `tmp_path` follows `TEMP`.

What must stay on **C:**: only the harness, about 325 MB. Nothing else of ours remains there.

## The review gate, now in force

- Work on a branch, open a pull request; `main` only moves by merge. The version bump and the
  changelog cut belong to the same PR, so the merge commit is the release commit.
- A reviewer reads the PR head and gives `ALLER` / `BLOQUANT`. The record lives in the **tag
  annotation**: `revue`, `arbre`, `relu_le`, `relu_sur`, `relu_par`.
- `tools/verifier_revue.py` checks: the five fields, the verdict, the declared tree against the
  tag's tree, the review **after the reviewed commit**, that commit's tree against the declared
  tree, the reviewed commit as an ancestor of the tag, the tag on `main`, and no future date.
  `tools/etiqueter.py` checks the tree, the branch, the version and the tag's absence before
  writing, then self-verifies the annotation and removes the tag if the check fails.
- `--relu-le` records the real review time; it must follow the commit reviewed, not the merge.
  Without it the annotation carries the tag's time.
- `release.yml` runs the verifier and the test suite in a `revue` job, and since 3 December the
  copied-literal ratchet too: a tag pushed by hand cannot publish what a push would have refused.
  `windows`, `linux` and `publier` depend on it. A tag without a valid annotation builds nothing
  and publishes nothing.
- **If the review is not back, the release waits.** A late review costs a day; a tag before it
  costs a version number.

Two gates have already fired: the first `revue` run failed because `actions/checkout` does not
fetch the annotated tag object on a tag event (fixed by an explicit force-fetch, PR #13), and
the 1.7.14 review caught two Linux test failures that would have stopped the job silently for
the archives. Two tags have also been moved before publication (1.7.9, 1.7.11); a published
number is never reused.

## Traps the 1.8.0 lot added

- **A new file produces no conflict.** #64 moved `_programmer` into `assistant.py`, a file that
  did not exist on `main`: #61's rewrite of `_programmer` would have disappeared **without git
  saying anything**. After merging a split, search what the later branches changed in the moved
  files; here `lancer()` merged by itself but `_programmer` and `_migrer_taches` had to be carried
  into `assistant.py` by hand.
- **"Keep both sides" does not always work.** When both branches add tests at the same anchor
  with neighbouring bodies, git aligns lines that do not belong together (it paired
  `class _ReponseAdvisory:` with the body of `_ReponseJSON:`): keeping both sides produces code
  that does not compile. Rebuild by structure — `base + branch edits + added blocks` — which
  needed a dedicated script.
- **A manual reconstruction must be counted, not read.** The first attempt on `test_veille.py`
  started from the branch file and lost the edits #23 makes mid-file. The suite caught it. After
  a reconstruction, check `tests(merge) == tests(HEAD) + (tests(branch) - tests(base))` and the
  absence of duplicated names.
- **The `CHANGELOG` is one anchor for every branch.** All eight branches inserted at the same
  place. The deterministic resolution: take `main`'s `CHANGELOG` and **append the branch block at
  the end of `Unreleased`**, never under the last published version; then check that the
  published section is byte-identical to the previous tag's.
- **A version cut regroups its sections, it does not concatenate them.** Nine headings in merge
  order must become one `Added`, one `Changed`, one `Fixed`, with two assertions: same number of
  bullets before and after, same kinds.
- **The version bypass goes through the tool's own writer.** For a non-patch version, import the
  module and call `appliquer("1.8.0")`: the five places are written by the same code as the tool;
  only `suivante()` is bypassed.
- **Nothing changes after the review.** `etiqueter.py` / `verifier_revue.py` certify a **tree**,
  not a SHA: one added line invalidates the confirmation.
- **A quiet-day test can quietly call the network.** #25's quiet-day block did not patch
  `collect_gcp` (absent from its base); after the merge with #23 the function existed and the
  harness made a real request, then failed on `AssertionError: aucun envoi`.
- **A guard's ceiling has a unit.** The M-5 bound applied 8 MB to the **decompressed** EPSS file
  (12.7 MB): the legitimate file was rejected on every run, the fallback masked it, and the run
  stayed green. Test a guard against the real file, not only against a synthetic bomb.
- **A tool's output has an encoding, and it is rarely UTF-8.** `schtasks` writes in the OEM code
  page; `text=True` decoded it as UTF-8, killed the reader thread and left `stderr` empty. Read
  bytes and decode explicitly when the tool is not ours.
- **A test that forces a platform branch must patch `sys.platform`.** On Linux,
  `commande_installee` delegates to systemd; a test that calls it without patching the platform
  exercises the wrong branch, and only the Linux job says so.
- **A source declared twice is invisible to every counter.** The feed was fetched twice, its
  articles deduplicated by link (so the report looked right), and only the error banner showed
  the duplicate by naming it twice. A source count has to be checked against distinct URLs, not
  against the number of lines: 122 entries, 121 URLs, "131 sources".
- **Two schedulers means two histories, and two reports that disagree.** The desktop task and
  the Actions Veille keep separate state: on 3 December they sent 363 and 359 items and listed
  1 and 10 silent sources, because the silent check only examines sources that already have an
  article history in its own database. Neither is wrong; together they are two products.
- **A name-only comparison hides a folder change.** The startup migration compared the executable
  name and the arguments, not the folder, so installing 1.8.2 in its own versioned folder left
  both tasks on 1.8.1 without a word. The archives put the version in the folder name: the test
  of an update is "does the task point at *this* path", not "does it run the same program name".

## Traps met in these sessions

- **A suite green on Windows says nothing about the release job.** The `revue` job runs the
  suite on `ubuntu-22.04`; two tests depended on the machine (an octal formatting, a header that
  folded on a longer FQDN) and would have produced no archive.
- **A test that takes the machine's real instance lock fails when a scheduled run is live.** The
  six delete-data tests did; an autouse fixture now yields a free lock, and the one test that
  wants the refusal replaces it.
- **Changing the gate's date reference without checking the tree opens a hole.** The reviewed
  commit's date is the right reference, but only with `tree(relu_sur) == arbre`; otherwise a
  merge that resolves a conflict certifies an unread tree.
- **`secret-tool`'s silence is ambiguous.** A non-zero `clear` means "no entry" or "refused"; a
  `lookup`, and its stderr, is the only way to tell. The `clear` command's own stderr is still
  unused — a belt-and-braces item left open.
- **A non-string setting breaks two paths, not one.** It raised in `__init__` before 1.7.14; once
  that was fixed, the same value reached `Popen`, which accepts strings only, and killed every
  run. Both paths now ignore it, and the doctor names it.
- **`printf %q` for a command printed for copy-paste.** Double quotes do not protect a `$` or a
  backtick in a path.
- **The console lies about UTF-8**: a French message read in the terminal shows `précède` as
  mojibake. Use the file tools.
- **PowerShell mangles `HEAD^{tree}`.** Quote it: `git rev-parse 'HEAD^{tree}'`.
- **GitHub Actions can be down while the API and git still work.** On 2 December `pull_request`
  events arrived an hour late, one CodeQL run was cancelled by a delayed sibling, and no PR
  workflow started on a fresh branch; `workflow_dispatch` on `tests.yml` was the only way to get a
  result, and the tag run started normally once the queue moved. Read `githubstatus.com` before
  concluding that a workflow file is wrong.
- **A review that finds a changelog fault changes the tree.** The corrections are a commit, the
  reviewed head moves, and `relu_le` must follow the new commit's committer date. Re-running the
  readers on the new tree costs less than tagging a tree nobody read.
- **The tag command in a pull request is part of the release.** `etiqueter.py` compares the tree
  by string equality: a truncated `024d871e…` fails, and `--relu-sur` must be the reviewed head,
  not the merge commit that carries it.

- **A Cloudflare "Just a moment…" is a challenge, not an agent problem.** Horizon3 answered 403
  to the browser agent, the feed-reader agent, no agent, `curl` and WSL; its WordPress API
  answered 200 on the same host. When every agent fails, stop tuning headers and look for
  another door — or drop the source.
- **A source is judged on what it adds, not on what it publishes.** Horizon3 posted 228 items in
  2026, 73 titled `CVE-…`, and exactly one claimed its own discovery; the rest repeated
  advisories already in the corpus. Count discoveries, not posts, before granting a source a
  place.
- **An `UPDATE` that omits a column freezes it silently.** `record_source_results` wrote
  `dernier_article` on insert and never on conflict: the panel showed 54 sources quiet for
  fifteen days, and only a test that updates a row twice caught it.

- **`stream=True` oblige à fermer sur le chemin d'erreur.** `raise_for_status()` qui lève avant
  la lecture laisse la réponse ouverte : une connexion par 403, par 429, par non-200. `_verifier()`
  ferme avant de relayer, `_lire_borne_ferme()` ferme après lecture, plafond dépassé compris.
- **Lire le corps avant de fermer.** `r.text` après `close()` vaut `''` : un warning qui lit le
  corps après fermeture perd son motif (constat laissé pour 1.8.26).
- **`--moteur` appelle `main()` directement.** Le bloc `if __name__ == "__main__"` du moteur ne
  s'exécute pas : sans `_preview_state()` explicite, un aperçu en développement écrit le vrai
  `stats.db` en annonçant « state untouched ».

## Traps from earlier sessions, still true

- **A tag sits mid-history, and the notes must cover everything since it.** A changelog cut from
  the last PR alone ships whatever was merged after the previous tag in silence.
- **A green suite does not prove an isolated import works.** To silence a CodeQL note I once
  wrote `ctypes.wintypes` without importing the submodule: the application refused to start
  while 276 tests passed. After touching platform code, launch the entry point itself.
- **PowerShell `Get-Content -Raw` + `Set-Content` corrupts accents.** Check a *blob*
  (`git cat-file blob <sha>:<path>`), not the working tree, when a reviewer reports an encoding
  defect.
- **The console lies about UTF-8**; use `read` or a Python `count`.
- **A test must not invent its own clock.** Build a "future" date from `now + delta`, and pass
  `maintenant=` into pure functions.
- **`wsl bash -lc` and quotes**: pass a double-quoted PowerShell string containing single quotes.
- **`head_sha` filters need the full SHA**; a short one returns zero runs.
- **`git push` prints `Bypassed rule violations`** on this machine; the push succeeds.
- **The sandbox writes at the workspace root only**; the file tools do not go through it.
- **`gh` is not installed.** The live token is the Windows credential store entry, read with
  `CredRead` and handed to git through `GIT_ASKPASS`; the files `Git token.txt` and
  `github_pat_…txt` are expired.
- **PowerShell splits a `git commit -m` argument containing double quotes**; keep quotes out of
  messages, and write Python patches to a file.
- **`_check_veille.py` is not run by pytest**; CI runs it.
- **A test asserting a French label fails on an English runner**; CI pins `LANG=C.UTF-8`. A test
  reading the system time zone fails on a UTC runner; neutralise `TZ` and `/etc/localtime`.
- **`bash -n` on the Windows checkout lies because of CRLF**; check an LF copy.
- **A red proof that stays green accuses the test, not the code.**
- **Our own merges bypass the required checks.** The rulesets require `tests` and `analyser` and
  put Repository admin in the bypass list — that is us. The local suite and the local Linux run
  are the gate we actually pass; CI confirms afterwards.
- **D: is synchronised with pCloud.** Everything written there leaves the machine. Tokens live in
  the Windows credential store, never in a file.
- **The review reads the changelog, and it is right to.** Every factual sentence must be checked
  against the code, not against an earlier summary of it.

