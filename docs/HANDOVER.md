# Handover, 28 November 2026

State of the two repositories at the end of the long session that produced 1.7.8. Read this with
`docs/RELEASE.md`, which holds the working rules and the audit procedure.

## What is published

| | Version | Note |
|---|---|---|
| `SecDailyBrief` | 1.7.8 | tagged, published, four archives verified (hashes, contents, Linux doctor) |
| engine `Sec_Daily_report-` | commit `7d6bc40` | vendored and pinned by the application |

The 1.7.8 archives carry `LICENSE`, `CHANGELOG.md` and `uninstall.sh` on Linux, which 1.7.7 did not.
Known residue: the Linux archive still ships the Windows `README.txt`.

## Repository state

```
SecDailyBrief      main, all pushed, 206 tests green
Sec_Daily_report-  main, all pushed, 121 tests green
```

CI at the end of the session:

```
application  tests   success
             CodeQL  failure at the Dependencies step (configuration error, no alert)
engine       Vérifier success
             CodeQL   success
```

## What was done today

- Report redesign: no repeats, IBM stack visible, commercial filter, title equals detail, space by
  score. HTML went from 126.5 KB to about 90 KB.
- Relevance judged on the title, `cnil` removed from the keywords, `require_any` for sources that
  publish both guides and sanctions.
- Six noisy sources removed after measuring their yield (`SOURCES.md`, section "Removed after
  measurement").
- Language handling: non Latin scripts dropped from multilingual feeds and counted, Latin titles
  tagged `[es]`, `[nl]` and so on.
- Trend: medians, warm-up ignored, comparison only after 21 days, share of reds. Sources ranked by
  what they contribute, not by volume.
- Security fixes from the external audit: engine checksum verified before each run, consent no
  longer written without the page, keyring entry no longer overriding the file, Linux lock per user,
  secret file created 0600, corrupted state file no longer blocking startup, header injection in the
  test message, webhook status checked, API keys finally having a page.
- Windows alert task no longer dies after one day (measured: a bounded repetition stops).
- Tooling: `tools/audit_sortie.py`, `tools/relire_tests.py`, `docs/RELEASE.md` with the two tracks
  and the tool rules.

## What remains, in order

1. **CodeQL on the application fails at "Dépendances"** with `CodeQL job status was configuration
   error`. No alert is involved: the job never ran. First suspect is `Pillow==11.0.0`, added to
   `requirements-dev.txt` that morning. Read the step log, fix, push.
2. **Delete the failed workflow runs** in both repositories once everything is green, which also
   clears the notifications. Do not do it while a workflow is red: it would erase the evidence.
3. **S9**: `docs/ALERTES.md` says "the encrypted file" without the nuance that on Linux without a
   keyring it is base64 in a 0600 file.
4. **Linux README**: `build/README-linux.txt` and the line in `build.sh`, since the tarball still
   carries the Windows text.
5. **S10**: pin the four GitHub Actions by SHA instead of tag.
6. **M1**: the API key page exists, but its test never went red when the collection was neutralised.
   Two tests are needed, one per path, each proved red alone.
7. Cosmetic or deferred: `py/unnecessary-lambda` and import notes in CodeQL, P2 to P6 performance.

## Traps met today, for the next session

- PowerShell heredocs mangle quotes in Python code. Write the patch to a file, then run it.
- `_check_veille.py` is not run by pytest; CI runs it, and it broke the trend unnoticed.
- A test that asserts a French label fails on an English runner; CI now pins `LANG=C.UTF-8`.
- A test that reads the system time zone fails on a UTC runner; neutralise `TZ` and the
  `/etc/localtime` link.
- `bash -n` on the Windows checkout lies because of CRLF; check an LF copy.
- A red proof that stays green accuses the test, not the code.
