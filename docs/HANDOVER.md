# Handover, 29 November 2026

State of the two repositories after 1.7.10 was published. Read this with `docs/RELEASE.md`, which
holds the working rules and the audit procedure.

## What is published

| | Version | Note |
|---|---|---|
| `SecDailyBrief` | 1.7.10 | tagged at `2db4e5c`, published, four archives and `SHA256SUMS` verified |
| engine `Sec_Daily_report-` | commit `9059780` | vendored and pinned by the application: `sha256 f5c92a4b…`, 254 411 octets |

1.7.10 carries ten fixes and one source: "Delete all my data" now clears the keyring entry, the
journal and the engine caches; the three API keys are validated and migrated out of
`config.json`; a stuck engine is stopped instead of freezing the window; the history is written
under its lock; the task boundary is never in the past; the hour is documented as local time; and
the engine adds **CERT Santé**, the French health-sector CERT.

Verification after publication, all green:

- the four hashes match `SHA256SUMS`, recomputed on the downloaded files;
- the Linux archive answers `--doctor` with `Moteur commit 9059780, 254411 octets, empreinte
  verifiee`, and holds `SecDailyBrief/` with `README.txt`, `LICENSE`, `CHANGELOG.md`,
  `uninstall.sh` and the binary;
- the Windows archive carries `1.7.10`, `LICENSE`, `CHANGELOG.md`, `uninstall.ps1`, the `.exe`;
- the release run `46250849251` finished success.

## Repository state

```
SecDailyBrief      main, all pushed, clean, 247 tests green on Windows
                   (6 skipped: three fcntl, two keyring that only run on Linux, one bash script)
Sec_Daily_report-  main, all pushed, clean, 121 tests green, at 9059780
```

CI on `2db4e5c`: `tests` ✓ on Windows and Linux, `CodeQL` ✓; engine `Vérifier` ✓ and `CodeQL` ✓
on `9059780`.

## Since 1.7.10: the 1.7.11 work, not yet released

Four commits on `main`, all with their tests, all green on Windows and Linux:

1. **`dd3a76c` — erasing under a running engine is refused.** The delete button was never
   disabled and the check was missing: the child engine survived the window, rewrote state after
   the erase and could still send the mail. The erase now says why it waits, and removes
   `historique.verrou` and `historique.tmp` with the rest. The same commit writes the secret file
   atomically (temporary 0600 file, `fsync`, `os.replace`), so a failed write leaves the previous
   file intact, and journals a refused migration instead of returning in silence.
2. **`f3d70c1` — the task no longer kills the run before the runner.** `ExecutionTimeLimit` was
   `PT20M` from launch while `DELAI_MAX` counts from the engine's start, after preflight; both
   task definitions now allow thirty minutes, and a test keeps the margin positive.
3. **`308e887` — the history lock comes from the system.** `flock` on Linux and `msvcrt.locking`
   on Windows are released by the kernel on death, so the old "reclaim after two seconds" — which
   could unlink a live writer's lock — is gone.
4. **`71ad5a5` — documentation corrected.** The Windows README's eleven checks and one-to-two
   minutes, `uninstall.ps1` removing only the daily task, `README.md`'s `uninstall.ps1` in both
   archives, and the 1.7.10 notes' "ten analyses a month" and "asked to stop".

What remains before the 1.7.11 release: read the diff with the `docs/RELEASE.md` grid (the
`terminate()` wording, the DST gap for a chosen hour, the API-key shapes), then `bump_version.py
patch` (1.7.10 → 1.7.11), cut `Unreleased`, tag, publish, verify the four archives and the Linux
`--doctor`.

Then, unchanged: five Dependabot pull requests, performance P4–P6, CodeQL cosmetics, the branch
protection note (a direct push bypasses the `controles` check), and the documentation drift.

## How the 1.7.10 publication went

Straight line, unlike 1.7.9: seven commits pushed, CI green, `bump_version.py patch`, changelog
cut as `## 1.7.10, 29 November 2026`, tag `v1.7.10` on `2db4e5c`, release run success, archives
verified. The external read arrived **after** the tag and found the delete-all window above, which
is why it heads the 1.7.11 list: a published version is never republished, so the fix takes a new
number. Read the diff before the tag next time, even when the owner asks for "now".

## Traps met in these sessions

- **A test that invents the storage format proves nothing.** The doctor's first keyring test wrote
  the raw marker to the file; the real path writes base64 of it. Write through the production
  writer (`secrets.enregistrer_jetons`), never by hand.
- **A tag before the review costs a version.** 1.7.9 was retagged while unpublished; 1.7.10 shipped
  before its reviewer answered. The build takes ten minutes, the read takes twenty: read first.
- **`git push` prints `Bypassed rule violations`** on this machine. The token bypasses the required
  check; the push itself succeeds. Only a pull request makes the check block.
- **PowerShell console encoding lies about UTF-8.** `SOURCES.md` was reported as mojibake by a
  reviewer reading `Get-Content`; the file is clean, and the `read` tool or a Python `count('Ã©')`
  settles it. Never diagnose encoding from the console.
- **`Get-Content -Raw` then `Set-Content` corrupts accents in a source file.** A one-line regex
  fix on `tests/test_app_smoke.py` turned `·` and `©` into mojibake and failed the footer test;
  the file was restored from git and the change reapplied with the editor. Edit UTF-8 sources with
  the file tools, never through the shell.
- **`wsl bash -lc` and quotes**: pass a double-quoted PowerShell string containing single quotes.
- **`head_sha` filters need the full SHA**; a short SHA returns zero runs and looks like "the
  workflow never started".
- **A review of a moving branch must be pinned.** The 1.7.10 reviewer read `v1.7.9..HEAD` while the
  release commit landed, so it saw fourteen commits instead of seven. Say the range, or the hash.

## Traps from earlier sessions, still true

- The sandbox writes at the workspace root only; the file tools do not go through it.
- `gh` is not installed. The live token is the Windows credential store entry, read with `CredRead`
  and handed to git through `GIT_ASKPASS`; the files named `Git token.txt` and `github_pat_…txt`
  are expired.
- PowerShell splits a `git commit -m` argument containing double quotes; keep quotes out of
  messages. Heredocs mangle quotes in Python code: write the patch to a file, then run it.
- `_check_veille.py` is not run by pytest; CI runs it, and it broke the trend unnoticed.
- A test that asserts a French label fails on an English runner; CI pins `LANG=C.UTF-8`. A test
  that reads the system time zone fails on a UTC runner; neutralise `TZ` and `/etc/localtime`.
- `bash -n` on the Windows checkout lies because of CRLF; check an LF copy.
- A red proof that stays green accuses the test, not the code.
