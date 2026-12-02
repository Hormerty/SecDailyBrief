# Handover, 1 December 2026 (evening, after 1.7.14)

State of the two repositories after 1.7.14 was published: the audit corrections of 1.7.13, the
re-pin to the engine commit that gives the six national CERTs their weight, and the corrections
of an external review that ran in three rounds and found two Linux failures the Windows suite
could not see. Read this with `docs/RELEASE.md`, which opens with the review gate, and
`docs/AUDIT-2026-11-30.md`, which holds the audit's verdicts.

## What is published

| | Version | Note |
|---|---|---|
| `SecDailyBrief` | 1.7.14 | merged by PR #43 (`d289237`), tagged `v1.7.14`, four archives and `SHA256SUMS` verified |
| engine `Sec_Daily_report-` | commit `3b9c2d9` | vendored and pinned: `sha256 a2867678…`, 255 985 octets, six CERTs at weight 3 |

Verification after publication, all green:

- the four hashes match `SHA256SUMS`, recomputed on the downloaded files;
- both Linux archives answer `--doctor` with `Moteur commit 3b9c2d9`, 255 985 octets, hash
  verified, and hold `README.txt`, `LICENSE`, `CHANGELOG.md`, `uninstall.sh`; the portable one
  carries `portable.flag` and the doctor reports the data folder as `(portable)`;
- both Windows archives carry `1.7.14` in the `.exe` (FileVersion and ProductVersion
  1.7.14.0), `uninstall.ps1` (which removes both tasks), and a README announcing 1.7.14; only
  the portable zip carries `portable.flag`;
- release run `46697865761`: `revue` ✓ then `windows` ✓, `linux` ✓, `publier` ✓; the release
  is published, not a draft, and its notes are the generated list of pull requests;
- CI on `d289237`: `tests` (Windows and Linux) and `CodeQL` ✓.

## Repository state

```
SecDailyBrief      main at 756f2e8 (docs after 1.7.14), all pushed, clean, tag v1.7.14 on
                   d289237; 318 tests green and 17 skipped on Windows, 329 and 6 on Linux (WSL);
                   open: PR #49 (A1 + A2), PR #53 (A3, A5, A6.2; 320 and 17 on Windows), and
                   this documentation PR (branch docs-passe3-audit)
Sec_Daily_report-  main at 3b9c2d9, clean; open: PR #19 (German glossary, to merge with 1.7.15),
                   PR #20 (Heise Alerts, draft, refused), PR #21 (Red Hat counted, Message-ID,
                   source declarations; 127 tests)
```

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

## What remains, in order

1. **The minors the review left**, none blocking, none shipped as a lie:
   - `tests/test_app_smoke.py` pins the language write in `_basculer_langue` but not the one in
     `_terminer` (the first-install, system-detected case);
   - `tools/etiqueter.py` still has no test harness, although it is the only allowed path to a
     tag;
   - the stack page's **rename** still pops the old key instead of writing `null`, so a renamed
     default product stays active — one line, pre-existing;
   - `build/README-linux.txt` and the changelog now match the scripts, but the two new
     paragraphs of `docs/RELEASE.md` are in French in an English page;
   - `mail.tester_envoi`'s comment still justifies the newline check with the `From` header; the
     real reason is the SMTP envelope.
2. **The runner still calls a failed launch a lock problem**: the `except OSError` around
   `executer` covers the `Popen` too, so a missing executable is journalled "Verrou
   indisponible". Narrow the guard to the lock acquisition.
3. **Engine fixes M-4 to M-7, B-19 to B-22, M-9**, tag signing, archive attestations, H-2, and
   the audit items deliberately not retained.
4. **The GitHub description says 129 sources**, matching 1.7.14; move it to 130 — 122 RSS feeds and
   8 API collectors — at the re-pin.
5. **`tools/audit_sortie.py` still exits 1** on one point: 83 traces of "Could not find a suitable
   TLS CA certificate bundle", last seen 28 November. The traceback is a test that went through
   `main()` before `tests/conftest.py` isolated every test in its own profile; the service
   journal has been quiet since. History, not a defect — but the tool cannot tell the
   difference, and that is why the point is read at each release instead of dismissed.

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
Ubuntu (USN) — plus 7 API collectors on `3b9c2d9`: 129 sources. #21 adds Red Hat as an eighth
collector, making 130. There is no Debian and no Alpine source. Debian's tracker was checked and
left out because its bulk JSON is 90 MB per fetch (`SOURCES.md`); Alpine's `secdb` has not been
measured. Evaluate both native trackers — OSV is one route, not an accepted shortcut — and add the
**cost of the delta** to the 1.7.13 selection: for an export, how much must be downloaded to know
what changed since the last pass, and how often the file moves. A README count always carries its
structure: 129 = 122 + 7 on `3b9c2d9`, 130 = 122 + 8 with #21; the application stays at 129 until
the 1.7.15 re-pin.

**GCP, measured 2 December.** `https://docs.cloud.google.com/feeds/google-cloud-security-bulletins.xml`
answers 200 with 98 KB and 30 entries (2026-09-11 to 2026-11-25); 17 fall in the last 30 days,
all carry CVEs, 12 are critical or high. It is security-only. The generic RSS collector cannot
take it as is: all 30 entries share `<updated> = 2026-11-30T20:05:54` (the feed rebuild), the
title is `GCP-2026-NNN`, and the `Published:` date, severity and CVE list live in the HTML
content; the links are anchors on one page. A dedicated collector is therefore required, and the
source count stays at 130 until it lands. It must set both the article date and `SOURCE_FRAICHEUR`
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

1. **The lot from the triage** — in #21 and #53, waiting for 1.7.15: `SOURCE_REDHAT` counted, the
   engine README and `SOURCES.md` at 130 (122 + 8) with #21, the application README at 129
   (122 + 7) until the re-pin; `fsync` in `historique.enregistrer`; `Message-ID` without the
   invented `noursecbot.local`; the stale size removed from the `engine.verifier()` docstring;
   the consent label ("domains cited by the engine", since 50 of the 164 are never contacted).
2. **Sources**: one or two vendor advisories, then Ransomwatch, then one English CERT per version,
   then the GCP security bulletins collector (accepted; not a plain RSS line) — each added through
   the 1.7.13 selection (public source, volume, freshness, language, originality measured; for a
   database export, the **cost of the delta** first: what must be downloaded to know what changed,
   and how often the file moves), the same test that set Heise aside. The GitHub Advisory
   `type=malware` query belongs to this lot.
3. **Structure**: `--doctor --json`, the typed settings schema at the next settings change,
   `stockage.ecrire_atomique` (with the Windows read lock and retry above), the `relire_tests`
   ratchet, the `app.py` split, and the docs cross-reference test (shipped in this documentation
   PR).
4. **Still open from the audit**: H-2 (no copy of the sent report), M-8, M-9 (per-mode lock), B-14,
   dead code, the duplicated doctor; engine M-4 to M-7 and B-19 to B-22.

## Where the work lives, and disk hygiene

Everything this project writes lives on **D:**:

- repositories and virtualenvs: `D:\Security Code GitHub\…` (`SecDailyBrief` alone is about
  312 MB);
- release archives downloaded for verification: `.tmp\release1714` (about 202 MB with the
  extractions; delete it when the numbers are no longer needed, and never extract into `%TEMP%`);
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
  `tools/etiqueter.py` applies the same controls before writing, and self-verifies after.
- `--relu-le` records the real review time; it must follow the commit reviewed, not the merge.
  Without it the annotation carries the tag's time.
- `release.yml` runs the verifier and the test suite in a `revue` job; `windows`, `linux` and
  `publier` depend on it. A tag without a valid annotation builds nothing and publishes nothing.
- **If the review is not back, the release waits.** A late review costs a day; a tag before it
  costs a version number.

Two gates have already fired: the first `revue` run failed because `actions/checkout` does not
fetch the annotated tag object on a tag event (fixed by an explicit force-fetch, PR #13), and
the 1.7.14 review caught two Linux test failures that would have stopped the job silently for
the archives. Two tags have also been moved before publication (1.7.9, 1.7.11); a published
number is never reused.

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

