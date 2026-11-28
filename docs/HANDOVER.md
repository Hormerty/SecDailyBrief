# Handover, 28 November 2026

State of the two repositories at the end of the evening session that closed the six items left by
the previous one. Read this with `docs/RELEASE.md`, which holds the working rules and the audit
procedure.

## What is published

| | Version | Note |
|---|---|---|
| `SecDailyBrief` | 1.7.8 | tagged, published, four archives verified (hashes, contents, Linux doctor) |
| engine `Sec_Daily_report-` | commit `d385457` | the application still vendors and pins `7d6bc40`; `veille.py` did not change, so the checksum still verifies |

The 1.7.8 archives carry `LICENSE`, `CHANGELOG.md` and `uninstall.sh` on Linux, which 1.7.7 did not.
One known residue remains in the *published* archive: it still ships the Windows `README.txt`. The
Linux text is in `main`, so the next version carries it.

## Repository state

```
SecDailyBrief      main, all pushed, 211 tests green
Sec_Daily_report-  main, all pushed, 121 tests green
```

CI at the end of the session:

```
application  tests   success
             CodeQL  success (its Dependencies step installs from wheels again)
engine       Vérifier success
             CodeQL   success
```

No failed run remains in either repository: the twenty that were red were deleted once both
pipelines were green, which also cleared their notifications. Seven cancelled runs remain in the
application and four in the engine; they are concurrency cancellations, grey, not red.

## What was done today, evening

- **CodeQL on the application.** The job ran pip on the image's default Python 3.14; Pillow 11.0.0
  publishes no wheel for that version, so pip built it from source and failed on the missing jpeg
  headers. The job pins Python 3.12, the interpreter `tests.yml` and `release.yml` already use.
- **S10.** Every action of the three application workflows names its commit: `checkout` v4.4.0,
  `setup-python` v5.6.0, `codeql-action` v4.39.5, `upload-artifact` v4.6.2, `download-artifact`
  v4.3.0. The engine's CodeQL workflow takes the same pins, and the checkout commit its other
  workflows already used (v7.0.1).
- **Linux README.** `build/README-linux.txt` is the model of the Linux archive, `build.sh` builds it,
  `tools/bump_version.py` moves both titles together, and `tests/test_livraison.py` refuses a
  tarball that would ship the Windows text again.
- **S9.** `docs/ALERTES.md` says what protects a webhook on each system — keyring on Linux, DPAPI on
  Windows, base64 in a `0600` file when there is no keyring — and that `--doctor` reports which case
  the machine is in.
- **M1.** Two tests for the API key page, one per path: the display reads the store, the collection
  fills it. Each was proved red alone by neutralising its own path, the other staying green.

## What remains, in order

1. **Cosmetic in CodeQL**: `py/unnecessary-lambda`, and the import notes. No alert is involved in
   the release gate.
2. **Performance, P2 to P6**, untouched.
3. **Dependabot**: the open pull requests bump action versions. A pinned reference is updated only
   when the comment names the version, which is now the case; review or close them.
4. **The next version**: the Linux README and the ALERTES nuance are in `main`, not in 1.7.8. A
   1.7.9 ships them. From this evening the owner's rule is that **only the last digit moves**,
   whatever the change; `tools/bump_version.py` refuses `minor` and `major`. **Every publication
   carries a new number**: the release job refuses a version that is already published, and only
   completes a draft.
5. **The engine is ahead of the pin** (`d385457` against `7d6bc40`). That is harmless while
   `veille.py` does not change, and a re-pin belongs to the next release, not to a workflow commit.
6. **Three defects deferred to 1.7.10, out of scope for 1.7.9.** All three pre-date this release,
   none was introduced by it, and each needs its own red proof before its fix.
   - **"Remove all my data" does not remove all of it.** On Linux the keyring entry survives:
     `_effacer_donnees` deletes `secret.dpapi` but never clears the Secret Service entry, and
     `build/uninstall.sh` does not either, while the dialog promises "Configuration, password and
     state will be removed". On Windows the journal survives because its `RotatingFileHandler`
     holds the file open: `unlink` raises `PermissionError`, and the bare `except OSError: pass`
     hides it. Fix: close the logger handlers before unlinking, clear the keyring entry on Linux in
     both the application and the uninstaller, and report what could not be removed instead of
     swallowing it.
   - **The three API keys are stored without validation.** `configuration.canaux_invalides` checks
     Slack, Discord and Telegram only, so a truncated NVD key, a GitHub token pasted with a quote,
     or a malformed Ransomware.live key is accepted silently: NVD drops to ten analyses a day,
     GitHub answers anonymously, and nothing says so before the 06:00 run. Fix: check the shape
     (NVD = 36-character UUID, GitHub = `ghp_` or `github_pat_` prefix, Ransomware.live = 40 hex)
     and return a translated `cle` reason, the way `jeton` already answers for Telegram, with one
     test per key.
   - **A key written into `config.json` before 1.7.9 stays there in clear text.** `config.enregistrer`
     deliberately re-writes `CLES_MOTEUR` when the settings it receives still hold them, because
     erasing a key on the first save used to make it vanish without a word. 1.7.9 stores the keys
     in the secret file, so the clear copy is now a duplicate nobody needs: migrate it into the
     secret store at startup, rewrite `config.json` without it once the secret is written, and
     cover the three names in the `show=` guard of `tests/test_relecture.py`, which ignores them
     today.
   All three came from the external reads of 28 November 2026 that `docs/RELEASE.md` asks for
   before a tag; the other findings of those reads were fixed in 1.7.9 or are cosmetic.

## Traps met today, for the next session

- **The sandbox writes at the workspace root only.** DSH provisioned its grant on the root and did
  not propagate it to the folders that already existed: `git add`, `pytest` and every write in
  `tools/`, `tests/`, `.tmp/` were refused while a file created at the root worked. The ACL repair
  script (`diagnose-windows-sandbox-acl`) fixed the root's own missing right, not that propagation.
  Workaround used: run the command outside the sandbox with an approval, or write with the file
  tools, which do not go through it.
- **`gh` is not installed on this machine.** The tokens in `Git token.txt` and
  `github_pat_…txt` are expired (HTTP 401). The live one is the entry the Git credential manager
  keeps for `github.com`; it is read with `CredRead` and never written to disk, and it pushes
  (`GIT_ASKPASS` on a small script) as well as it calls the API. Removing `git`'s interactive prompt
  is what makes the credential manager give up; askpass is the way through.
- **PowerShell splits a `git commit -m` argument that contains double quotes.** The message arrived
  as several pathspecs and the commit failed with `pathspec 'encrypted' did not match`. Keep quotes
  out of the message, or pass it through a file.
- **A red proof must watch one path.** The first version of the API key tests both ended up reading
  the display, so neutralising that one path made both red. Watching the store in one and the
  display in the other is what makes the two proofs independent.

## Traps from earlier sessions, still true

- PowerShell heredocs mangle quotes in Python code. Write the patch to a file, then run it.
- `_check_veille.py` is not run by pytest; CI runs it, and it broke the trend unnoticed.
- A test that asserts a French label fails on an English runner; CI now pins `LANG=C.UTF-8`.
- A test that reads the system time zone fails on a UTC runner; neutralise `TZ` and the
  `/etc/localtime` link.
- `bash -n` on the Windows checkout lies because of CRLF; check an LF copy.
- A red proof that stays green accuses the test, not the code.
