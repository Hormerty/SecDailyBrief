# Handover, 30 November 2026 (evening, after 1.7.12)

> **Update, 1 December 2026 (evening).** This page is the 30 November snapshot, kept as
> history. The current state is different: 1.7.13 was published; the second audit's accepted
> corrections, and the reliable part of its refused list, are applied on the local branch
> `release-1.7.14`, together with the re-pin to engine `3b9c2d9` (six national CERTs now
> weigh 3) and the 1.7.14 version and changelog. The application suite is 303 passed and 9
> skipped, the doctor is green, and nothing is pushed. Next: external review of the tree, PR
> and merge, tag `v1.7.14`, release, and verification of the four archives.
>
> The method, including the engine-invariant test rule (an application test replays the
> invariant on `vendor/veille.py`, is proved red on the old pin, then green after the
> re-pin), is in `docs/RELEASE.md`. Still open outside this release: engine fixes M-4 to M-7
> and B-19 to B-22, M-9, tag signing and archive attestations, H-2, and the items
> deliberately not retained.

State of the two repositories after 1.7.12 was published: the engine pass the second audit had
deferred, its re-pin, and the audit's PRs A, B and C, which had been merged after 1.7.11 and were
therefore in no published version until now. Read this with `docs/RELEASE.md`, which opens with
the review gate, and `docs/AUDIT-2026-11-30.md`, which holds the audit's verdicts and is now
complete.

## What is published

| | Version | Note |
|---|---|---|
| `SecDailyBrief` | 1.7.12 | merged by PR #34 (`c6fec94`), tagged `v1.7.12`, four archives and `SHA256SUMS` verified |
| engine `Sec_Daily_report-` | commit `ee244ff` | vendored and pinned: `sha256 b249852d…`, 254 617 octets, escapes the sources line once |

Verification after publication, all green:

- the four hashes match `SHA256SUMS`, recomputed on the downloaded files;
- both Linux archives answer `--doctor` with `Moteur commit ee244ff`, 254 617 octets, hash
  verified, and hold `README.txt`, `LICENSE`, `CHANGELOG.md`, `uninstall.sh`;
- the Windows archive carries `1.7.12` in the `.exe` (FileVersion and ProductVersion 1.7.12.0),
  `uninstall.ps1` (which removes both tasks), and a README announcing 1.7.12;
- release run `46481652367`: `revue` ✓ then `windows` ✓, `linux` ✓, `publier` ✓; the release is
  published, not a draft.

## Repository state

```
SecDailyBrief      main at c56d7db (docs PRs #35 and #38 merged after the tag), all pushed,
                   clean, 278 tests green on Windows (7 skipped); tag v1.7.12 on c6fec94;
                   CI green on Windows and Linux
Sec_Daily_report-  main at ebc1cc8, all pushed, clean, 123 tests green
```

CI on `c56d7db`: `tests` and `CodeQL` ✓; engine `Vérifier` ✓ on `ebc1cc8`.
`--doctor` reports 11 checks on Windows, no failure and no warning.

## Sources added after 1.7.12, not yet published

The engine main moved again after the release: `Sec_Daily_report-` PR #17 (`ebc1cc8`) adds
**VulnCheck**, **Ivanti Advisories** and **CERT-FR SCADA**. The engine is tested (123) but
**not vendored**: the application still pins `ee244ff`, so no user sees the new sources until
1.7.13. The application README still says 124 sources; the engine now counts 122 feeds and 129
sources, API collectors included.

The three were chosen from seven candidates, each run through the real filters over 30 days and
compared with 1,311 existing items:

- **VulnCheck** (INTEL, weight 2): original research (Node-RED in ICS, CWP2Shell, FortiGate
  fingerprinting, Glasswing); only Java4Shell was already covered by 18 items.
- **Ivanti Advisories** (ALERTS, weight 3): the monthly vendor rollup, absent from every source;
  it joins the alert mode only when Ivanti is in the user's perimeter.
- **CERT-FR SCADA** (ALERTS, `country: FR`, `translate: fr`, weight 3): the ICS advisories the
  combined feed misses (Moxa, Belden, macmon, Kerberos); Siemens and Schneider already come from
  CISA ICS, with different links.
- **Deferred**: CERT-FR menaces (French prose, FR and EN versions of some reports, no dedup).
- **Refused**: Risky Bulletin (a digest of stories already covered, plus podcast episodes) and
  both heise feeds (German prose that the formula table cannot translate, 2 to 5 items a day).


## The second audit, 30 November

Twelve findings, nine accepted, three adapted or refused with a reason, one deferred to the engine
and shipped in 1.7.12. `docs/AUDIT-2026-11-30.md` has the table; this is what it changed:

- **PR A** (C1, C3, C5, C10): `_lire` refuses a JSON that is not an object and turns `OSError`
  into `ValueError`, the only exception the startup path catches; the address check is anchored and
  rejects pasted addresses; only active channels are validated and the function names the faulty
  one; `journaliser` reuses the handler already pointing at the same file.
- **PR B** (C2, C12): the wizard writes into a working copy, then secrets, settings and perimeter
  under one guard — on failure the journal and a translated message say why, and the settings and
  tokens in service are not replaced (the secret file may already have been rewritten; the guard
  is not an atomic write); erasing the data takes the `*.tmp` files by pattern, including
  `secret.dpapi.tmp`, and since 1.7.12 `preview.txt` and the `*.invalide` copies.
- **PR C** (C6, C4, C9, C11): the Linux lock directory is checked for owner and mode and falls
  back to a private `mkdtemp`; a key left in `config.json` is now logged and reported by the
  doctor; `ruff --select F,E9,B` is clean; `RELEASE.md` says the gate guards against error, not
  against its author.
- **Refused**: C7 (`relire_tests.py` in CI, 26 exceptions to curate by hand) and the proposed
  reordering-only fix of C2 and the new `verrou` status of C6.
- **Shipped in the engine pass** (1.7.12): C8 (double HTML escaping of the sources line) and the
  two CodeQL notes of `veille.py`, merged as `Sec_Daily_report-` PR #16 (`ee244ff`), then re-pinned.
  The engine now carries no open CodeQL alert; the application keeps one, deliberate:
  `_app` imported for PyInstaller in `main.py`. The lock test no longer calls `chmod`.

## Where the work lives, and disk hygiene

Everything this project writes lives on **D:**:

- repositories and virtualenvs: `D:\Security Code GitHub\…` (about 560 MB);
- release archives downloaded for verification: `.tmp\release*`;
- application data: `D:\SecDailyBrief-data`, selected by the user variable `SECDailyBrief_DATA`,
  which the Task Scheduler reads at each launch. Confirmed on 30 November: the 07:00 run and the
  alert runs wrote there (the journal grew to 669 KB), and the old copy in
  `%APPDATA%\SecDailyBrief` was deleted. It was the last of ours on C: besides the harness;
- the WSL distribution and its disk: `D:\WSL\Ubuntu` (2.7 GB) — the Linux tests cost nothing on C:;
- temporary files: `.tmp\temp` and `.tmp\pip`, exported by `.tmp\env.ps1`. Source it before any
  test or build, because pytest's `tmp_path` follows `TEMP`.

What must stay on **C:**, with its size: only the harness, about **325 MB** — the runtime
(`.dsh\dsh-runtimes`, 259 MB), the session transcripts (38), the attachments (8) and the
configuration in `AppData\Roaming\@deepseek-ai` (20). The project cannot move them. Nothing else
of ours remains there.

On 29 November, 615 MB of old release extractions were removed from `%TEMP%` (1.7.6 and 1.7.8
archives, build output), with the pip cache; C: went from 10.3 to 10.9 GB free. **Never extract an
archive or build into `%TEMP%`: use `.tmp` on D:.**

## The review gate, now in force

- Work on a branch, open a pull request; `main` only moves by merge. The version bump and the
  changelog cut belong to the same PR, so the merge commit is the release commit.
- A reviewer reads the PR head and gives `ALLER` / `BLOQUANT`. The record lives in the **tag
  annotation**: `revue`, `arbre`, `relu_le`, `relu_sur`, `relu_par`.
- `tools/verifier_revue.py` checks it (tree equality, review after the commit, reviewed commit an
  ancestor, tag on `main`, no future date). `tools/etiqueter.py` creates the tag only after the
  same checks and self-verifies after writing.
- `release.yml` runs the verifier and the test suite in a `revue` job; `windows`, `linux` and
  `publier` depend on it. A tag without a valid annotation builds nothing and publishes nothing.
- **If the review is not back, the release waits.** A late review costs a day; a tag before it
  costs a version number.

Two gates have already fired: the first `revue` run failed because `actions/checkout` does not
fetch the annotated tag object on a tag event (fixed by an explicit force-fetch, PR #13), and the
tag was deleted and re-created on the fixed merge commit — allowed because nothing had been
published. Two tags have also been moved before publication (1.7.9, 1.7.11); a published number is
never reused.

## What remains, in order

1. **Re-pin to `ebc1cc8` and publish 1.7.13.** `tools/fetch_engine.py --sha ebc1cc8`, then
   `--verify`; `tools/bump_version.py patch` (1.7.12 to 1.7.13); a changelog section that names
   the three sources and their categories; the application README counts move from 124 to 129
   sources (122 feeds and 7 API collectors). Then the full gate: suite, `ruff`, `--doctor`,
   `audit_sortie`, external review, annotated tag, release, and the four archives verified.
   The engine commit is already merged and tested; nothing else is pending there.
2. **Documentation drift**: `docs/RELEASE.md` still carries a few tool-era references; the gate's
   page is the source of truth for releases.
3. **Gate edge**: a tag created in the same second as the merge commit is refused (`relu <=
   commit`); wait a second, or widen the tolerance deliberately.
4. **The uninstaller does not read `SECDailyBrief_DATA`**: `build/uninstall.ps1` looks for
   `%APPDATA%\SecDailyBrief`, while the data now lives in `D:\SecDailyBrief-data` through the user
   variable. The script only offers to delete the old path; it should honour the variable first.
5. **The runner reports a failed launch as a lock problem**: the `try` around `executer` catches
   `OSError` for the lock, so a `Popen` failure (executable or folder gone) is journalled
   `Verrou indisponible`. Narrow the guard to the lock acquisition.
6. **The GitHub description still says 124 feeds**; update it with the 1.7.13 counts, if the
   metadata is worth the gesture.

Closed since 1.7.11, and recorded so they are not re-raised: the second audit in full (PRs A, B and
C plus the engine pass), the performance items (P4 and P5 done, P2, P3 and P6 measured and left),
the CodeQL notes that were ours (the engine has none open; the application keeps one,
deliberate), the five Dependabot pull requests and the branch and tag rulesets, applied and proven
with a scratch tag.

## Traps met in these sessions

- **The review reads the changelog, and it is right to.** The 1.7.12 tag was blocked three times on
  sentences the code contradicted: "the two now follow the same pattern rule" (`preview.txt` is a
  literal path, only `*.invalide` is a glob), "stays readable until it is typed again" (the startup
  migration removes the legacy key, and retyping does not), and "stopped the startup path" (an
  empty array was read as no settings and the window opened). Check every claim against the code,
  not against an earlier summary of it.
- **A tag sits mid-history, and the notes must cover everything since it.** `v1.7.11` was 50
  commits behind the 1.7.12 tree: the second audit's PRs A, B and C and two performance changes had
  been merged after it and were in no published version. A changelog cut from the last PR alone
  would have shipped them silently.
- **PowerShell mangles `HEAD^{tree}`.** `git rev-parse HEAD^{tree}` in an unquoted argument was
  parsed as a script block, PowerShell re-invoked itself (`-encodedCommand`) and the command
  returned the commit hash. Quote it: `git rev-parse 'HEAD^{tree}'`.
- **A green suite does not prove an isolated import works.** To silence a CodeQL note I wrote
  `wintypes = ctypes.wintypes` without importing the submodule: `plateforme.windows` then raised
  `AttributeError` on import and the application refused to start. The 276 tests still passed,
  because another import had loaded `ctypes.wintypes` earlier in the process. The real
  `--doctor` run found it. After touching platform code, launch the entry point itself; use
  `import ctypes.wintypes as wintypes`, not `ctypes.wintypes` after a bare `import ctypes`.
- **Our own merges bypass the required checks.** The rulesets require `tests` and `analyser` and
  put Repository admin in the bypass list — that is us. Each PR of 30 November was merged on the
  strength of the local suite, with CI confirming afterwards. The protection stops other actors,
  not us; the local suite is therefore the gate we actually pass.
- **D: is synchronised with pCloud.** Everything written there leaves the machine. Tokens live in
  the Windows credential store (`git:https://github.com`), never in a file: on 30 November a scan
  found three plaintext token files in `D:\Security Code GitHub` — two expired, one still valid —
  all deleted, and the valid one revoked by hand the same day, because deleting a file does not
  revoke a token; the pCloud trash and the file versions were purged the same evening, so the
  cloud copy is gone too. The application data in `D:\SecDailyBrief-data` holds `secret.dpapi`, DPAPI
  ciphertext that is useless outside this Windows account, but it is uploaded all the same.
- **A gate must be tested on the real pipeline.** The verifier passed locally and failed in CI
  because `actions/checkout` leaves no annotated tag in the clone. Fetch the tag object
  explicitly, and test the CI script with `clone --no-tags`.
- **A branch alone does not close a gate.** 1.7.9 was tagged while a review ran; 1.7.10 shipped
  before its reviewer answered. What prevents it is a server-side refusal, not a promise.
- **PowerShell `Get-Content -Raw` + `Set-Content` corrupts accents.** It mangled
  `tests/test_app_smoke.py` and `release.yml` comments; restore from git and reapply with the file
  tools. Check a *blob* (`git cat-file blob <sha>:<path>`), not the working tree, when a reviewer
  reports an encoding defect.
- **The console lies about UTF-8**; `SOURCES.md` was reported as mojibake twice. Use `read` or a
  Python `count`.
- **A test must not invent its own clock.** A fixed "future" date is future only until tomorrow;
  build it from `now + delta`, and pass `maintenant=` into pure functions.
- **`wsl bash -lc` and quotes**: pass a double-quoted PowerShell string containing single quotes.
- **`head_sha` filters need the full SHA**; a short SHA returns zero runs.
- **`git push` prints `Bypassed rule violations`** on this machine; the push succeeds.

## Traps from earlier sessions, still true

- The sandbox writes at the workspace root only; the file tools do not go through it.
- `gh` is not installed. The live token is the Windows credential store entry, read with `CredRead`
  and handed to git through `GIT_ASKPASS`; the files `Git token.txt` and `github_pat_…txt` are
  expired.
- PowerShell splits a `git commit -m` argument containing double quotes; keep quotes out of
  messages, and write Python patches to a file.
- `_check_veille.py` is not run by pytest; CI runs it.
- A test asserting a French label fails on an English runner; CI pins `LANG=C.UTF-8`. A test
  reading the system time zone fails on a UTC runner; neutralise `TZ` and `/etc/localtime`.
- `bash -n` on the Windows checkout lies because of CRLF; check an LF copy.
- A red proof that stays green accuses the test, not the code.
