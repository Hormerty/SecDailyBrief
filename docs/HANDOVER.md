# Handover, 29 November 2026

State of the two repositories after 1.7.11 was published. Read this with `docs/RELEASE.md`, which
now opens with the review gate: a version does not leave before its review is recorded on the tag.

## What is published

| | Version | Note |
|---|---|---|
| `SecDailyBrief` | 1.7.11 | merged by PR #12 (`5e78d24`), tagged `v1.7.11`, four archives and `SHA256SUMS` verified |
| engine `Sec_Daily_report-` | commit `9059780` | vendored and pinned: `sha256 f5c92a4b…`, 254 411 octets, adds CERT Santé |

Verification after publication, all green:

- the four hashes match `SHA256SUMS`, recomputed on the downloaded files;
- the Linux archive answers `--doctor` with `Moteur commit 9059780` and holds `README.txt`,
  `LICENSE`, `CHANGELOG.md`, `uninstall.sh`;
- the Windows archive carries `1.7.11`, `uninstall.ps1` (which now removes both tasks), the `.exe`;
- release run `46256440926`: `revue` ✓ then `windows` ✓, `linux` ✓, `publier` ✓.

## Repository state

```
SecDailyBrief      main, all pushed, clean, 262 tests green on Windows
                   (6 skipped: three fcntl, two keyring that only run on Linux, one bash script)
Sec_Daily_report-  main, all pushed, clean, 121 tests green, at 9059780
```

CI on `5e78d24`: `tests` and `CodeQL` ✓; engine `Vérifier` and `CodeQL` ✓ on `9059780`.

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

1. **Performance: closed.** P4 and P5 are done (bounded tail of the engine output; witness probe
   on headers only, 0.36 s instead of 4.7 s and no 1.9 MB download). P2 (banner), P3 (whole log
   read for its tail) and P6 (`domaines_contactes` re-reads 254 KB on the consent page) are
   measured and deliberately left: 2.86 ms per call, one call per render, a page seen once, and
   the 162 `Listbox` rows cost more than the read. Recorded here so the next audit does not
   re-raise them. P1 belongs to the engine.
2. **CodeQL**: the notes that were ours are cleared (19 → 3 in the application, 8 → 2 in the
   engine). The three left in the application: `vendor/veille.py` twice (the `html` import and an
   intentional string concatenation in a list) and `main.py`'s `_app` import, which PyInstaller
   needs to discover tkinter. The first two are a to-do for the next engine change, which will
   require a re-pin anyway; the third is deliberate. Do not dismiss them: they are the reminder.
3. **Dependabot**: the five pull requests are merged and pinned by SHA (checkout 7.0.1,
   setup-python 7.1.0, upload-artifact 7.0.2, download-artifact 8.0.2, pytest 9.2.0); the two
   artifact actions were exercised by a throwaway workflow before the next tag.
4. **Branch protection**: applied on 30 November 2026 and verified — `main protegee` and
   `tags de version protegees` are active in both repositories, with the required checks and
   Repository admin in the bypass list. A scratch tag proved the rule: its deletion printed
   `Bypassed rule violations … Cannot delete this tag` and went through. The token still cannot
   create or edit a ruleset (403), so no session can remove them. What stays: the disabled `DP`
   ruleset in the application and the empty `main branch` ruleset in the engine, both harmless
   and deletable in the UI.
5. **Documentation drift**: `docs/RELEASE.md` still carries a few tool-era references; the gate's
   page is the source of truth for releases.
6. **Gate edge**: a tag created in the same second as the merge commit is refused (`relu <=
   commit`); wait a second, or widen the tolerance deliberately.

## Traps met in these sessions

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
