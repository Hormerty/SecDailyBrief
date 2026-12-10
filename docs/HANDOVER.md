# Handover, 10 December 2026 (after 1.8.30)

State of the two repositories after 1.8.30 was published and deployed on 10 December: this
version pins the pipe's two bounds, refuses a secret batch whole instead of half applying it, and
proves the built `--windowed` binary on the pipe in the release workflow. **1.8.31 and 1.8.32
followed the same day** — the four archives are opened before publication, and the network
preflight logs its verdict — so the version numbers and desktop state below are the 1.8.30
snapshot; the CHANGELOG carries what changed since. Read this with
`docs/RELEASE.md` (the review gate), `docs/PROTECTION.md` (what the pin and the rulesets do and do
not prove) and `docs/AUDIT-COMPLET-2026-12-01.md`. The replayable checks are
`.tmp\verifier_release_180.py` (any version) and `.tmp\attestations_1830.py` (any version, one
argument) — session scripts, not versioned.

## What is published

| | Version | Note |
|---|---|---|
| `SecDailyBrief` | 1.8.30 | merged by PR #90, tagged `v1.8.30` on `087fa94`, four archives, `SHA256SUMS`, five attestations, **0 écart** |
| engine `Sec_Daily_report-` | commit `8e3ab36` | unchanged since 1.8.29: `sha256 30f6d5f6…22cc`, 276 027 octets, 131 sources |

**1.8.30** closes the three review points of 1.8.29 and the two defects the review of this lot
found in turn:

- the pipe's cap is pinned at **both** ends (65 536 bytes accepted whole, 65 537 dropped whole);
- a secret value that Windows refuses — longer than the bound, NUL-bearing, or not encodable —
  drops the **whole batch**, measured in UTF-16 units as Windows measures it (32 000, 748 below
  what `RANSOMWARE_API_KEY` accepts);
- `--verifier-tube` exits 0 when the five keys arrived and 3 otherwise, and `release.yml` feeds
  the real Windows executable through a `.NET` process to read that code; a graphical binary left
  at the end of a PowerShell pipeline does not set `$LASTEXITCODE`.

**1.8.29** made Safeonweb publish again (`/fr/rss` instead of the frozen `/fr/rss.xml`), re-pinned
the engine to `8e3ab36`, and covered the 1.8.28 review points with four new tests. **1.8.28** moved
the secrets out of the child's environment onto its standard input. **1.8.27** asked before saving
an http webhook, capped the 403 body it reads, and installed CI from `requirements-ci.lock`.
**1.8.26** stopped sending API keys to redirect targets, bounded the last two collection reads,
and attested every published file.

The tags are annotated by `tools/etiqueter.py`: `v1.8.30` carries `arbre: f3d3f5cb`,
`relu_sur: d353a1d`, `relu_le: 2026-12-10T08:48:00Z`, `revue: aller`, and records two independent
readers. The tree of the merge commit is the tree that was read: `f3d3f5cb` on both. `v1.8.29`
carries `arbre: e32e864b` / `relu_sur: c96dcbb`; `v1.8.28` `arbre: f259a148` / `relu_sur: 59c2329`.

After publication, for each version:

- the four hashes match `SHA256SUMS`, recomputed on the downloaded files; every archive carries its
  README at the right version, the `CHANGELOG` with its section, `LICENSE`, and either the `.exe`
  plus `uninstall.ps1` or the binary plus `uninstall.sh`;
- `verifier_release_180.py` reports **0 écart** and the API reports one build-provenance
  attestation per asset (five);
- `release.yml` finished its four jobs (`revue`, `windows`, `linux`, `publier`) in `success`;
- CI on the tagged commit: `tests` (Windows and Linux) and `CodeQL` green; on the engine
  `8e3ab36`, `contrôles` and `CodeQL` green.

## The 1.8.30 lot

| PR | What it delivered |
|---|---|
| app #90 | the three review points, the two defects the review then found, version 1.8.30 and its note |

The branch `release/1.8.30` carried seven commits: the three points; version and note; four
correction commits produced by the two reviews. The merge commit `087fa94` is the release commit,
and its tree equals the reviewed head's tree — that is what `etiqueter.py` checks.

Tests: **411 passed, 17 skipped** on Windows; **421 and 7** on Linux (WSL); `test_secrets_tube.py`
**17 passed** on both; `ruff --select F,E9,B` clean on the delta; the literal ratchet **24/24,
0 new**. The four sources of refusal and the two boundaries were each proven red before being
made green.

## Repository state

```
SecDailyBrief      main at 087fa94, clean; tags v1.8.27 (c54394b), v1.8.28 (59c2329),
                   v1.8.29 (5c6fd82), v1.8.30 (087fa94); 411 tests green and 17 skipped on
                   Windows, 421 and 7 on Linux (WSL); no PR open
Sec_Daily_report-  main at 8e3ab36, clean; 162 tests and _check_veille.py OK; open: PR #20
                   (Heise Alerts, draft) — the measurement that refused the feed and the decision
                   comment of 2 December, kept as the record
```

## Desktop state

**1.8.30 is installed and running** in `D:\SecDailyBrief\SecDailyBrief-1.8.30-win64` (1 616
files, `FileVersion 1.8.30.0`). It was extracted from the verified archive, launched once so the
startup migration rewrote both tasks (6.5 s), and closed; `--doctor` answers **11 checks, 0
failure** with the engine `8e3ab36` verified. The two tasks point at it:

- `SecDailyBrief` — `--run --planifie`, next run **11 December 07:00**;
- `SecDailyBrief-Alerte` — `--alerte --planifie`, next run **10 December 11:17**, every three hours.

`D:\SecDailyBrief-data` is shared, so a rollback loses no history. Two older installs remain:
`SecDailyBrief-1.8.29-win64` (the natural fallback) and `SecDailyBrief-1.8.23-win64` (the
owner's long-standing fallback). Nothing was deleted.

**1.8.29 was deployed the same morning**, and its first real run is the useful record: the 08:17
alert finished `code=0` in 334.4 s, and `stats.db` then held Safeonweb at
`dernier_article = 2026-12-08` — where the frozen feed had kept the source at 470 days. The
journal line still said `0 new`, and that is correct: the alert window is 8 hours and the newest
article was two days old. **The freshness line, not the article count, is the signal that a
repointed source is alive.**

Today's daily report left at 07:15, before the deployment, so it was produced by 1.8.28. The first
daily report on the 1.8.30 line is the 11 December one.

## What remains, in order

1. **Watch the first 1.8.30 runs**: the alert of 10 December 11:17 and the report of 11 December
   07:00. The journal must show Safeonweb with a fresh date and no `EMAIL_PASSWORD` error. Expect
   `0 new` on Safeonweb until it publishes something inside the 8 h / 27 h window; compare the
   **date** in `stats.db`, not the count.
2. **Design items: all closed.** #92 (Linux plaintext fallback) and #93 (network preflight) were
   closed on 10 December — the three storage cases are written in `docs/PROTECTION.md`, and the
   preflight logs its verdict and duration; #94 (archive smoke tests) closed with 1.8.31. **#95
   (tag signing) is closed as cosmetic, not planned**: an unsigned annotation can only be forged by
   someone who already holds the account, and a key living on the same machine as the token adds
   nothing to that attacker — it becomes a real second factor only with a hardware key or an
   offline one. Reopen it the day such a key exists, or the day a second maintainer arrives. The
   numbers #4, #9, #16 and #2 this handover used for years were the external review's numbering,
   not GitHub issues. Review #7 is closed (`requirements-ci.lock`).
3. **PR #20 in the engine repository stays open as the record.** The 2 December decision holds; it
   changes only on a new measurement or a real translation.
4. **Housekeeping, done on 10 December**: the task `Veille cyber - declenchement quotidien` was
   deleted — its script `D:\DeepSeek\veille-trigger\declencher-veille.ps1` no longer existed and it
   failed every morning at 06:00 — and its XML is saved outside the repositories, in
   `D:\Security Code GitHub\.tmp\tache-veille-cyber.xml`. `SecDailyBrief-1.8.23-win64` is kept as
   the long fallback; the versions between it and the current one were removed after each
   deployment.
5. **One wording left open**, non-blocking: `_valeur_refusee` says "Vrai quand
   `os.environ[...] = valeur` leverait", while the 32 000 bound is a little stricter than Windows
   (32 001 to 32 748 units are accepted by Windows for `RANSOMWARE_API_KEY` and refused by us).
   The body of the docstring lists the three causes correctly.

## Traps the 1.8.30 lot added

- **`$LASTEXITCODE` says nothing about a graphical binary.** A `--windowed` executable at the end
  of a PowerShell pipeline is started in the background and the variable is left unset —
  `$null -ne 0` is true, so the guard always throws. Read `ExitCode` through
  `System.Diagnostics.Process` with `RedirectStandardInput`, and prove it on a real binary.
- **A test derived from the constant it is meant to pin proves nothing.** The value-bound tests
  took 32 000 from `LONGUEUR_MAX_VALEUR` and stayed green at 32 749, where `RANSOMWARE_API_KEY`
  raises on Windows and leaves `WEBHOOKS` set. Write the boundary values as literals.
- **Two refusals can hide each other.** A 64 KiB payload whose values exceed the value bound is
  refused for the wrong reason; keep every value at or below the other bound, or the cap is never
  tested.
- **`surrogatepass` moves a failure, it does not remove it.** Measuring with it let the assignment
  loop raise on Linux after the first key was set — the very half-batch the version closes.
  Validate before assigning, and refuse on both systems.
- **Windows counts UTF-16 units, not code points.** 16 001 emoji are 32 002 units; a bound counted
  in characters passes a value the system then refuses.
- **A number in the changelog is recomputed from the payload.** « 64 KiB plus forty bytes » was
  65 583 bytes (64 KiB + 47), so the old test refused only a cap of 65 583 or more: every cap from
  143 to 65 582 kept the suite green. Both readers caught it.
- **pytest's `tmp_path` lands in `%TEMP%`.** On this machine the owner's antivirus reacts to files
  created under `C:\…\Temp`: keep `TEMP`/`TMP`/`TMPDIR` and `--basetemp` on **D:**, and take a
  fresh basetemp per run — a reused one can stay locked by the scanner and fail the collection
  with `PermissionError` before a single test runs.
- **A SHA quoted from memory is wrong.** A message announced `83b31a1` for the commit that is
  `d353a1d`; the reviewers check what they are told, so quote it from `git log`.

## Traps from earlier sessions, still true

- **A 200 is not proof of life.** `/fr/rss.xml` answered 200 with six entries frozen at
  26 August 2025; the staleness signal came from `stats.db`, not from the network probe.
- **The statistic that `audit_sortie` reads is written by the collection only.** Repointing a URL
  does not clear the "days without a new article" line; only a real run does.
- **A changelog bullet is verified against the diff, word by word.** Three of them were false
  across 1.8.29 and 1.8.30 and two readers caught each one.
- **The literal ratchet's regex matches `GITHUB_TOKEN`** (`GIT` + `H`). Derive the names from
  `point_entree._CLES_SECRETES`, or add the exception with its reason.
- **`gh.py merge` does not append `/merge`.** The endpoint is
  `PUT /repos/<depot>/pulls/<n>/merge`; `/pulls/<n>` answers 404 and merges nothing.
- **A silent witness set is not a dead network.** The preflight asks two fixed URLs
  (`cert.cyber.gouv.fr/feed/` and the CISA KEV JSON) — both sources of the report, but always the
  same two, never the user's perimeter — and one answer is enough. Measured on 10 December 2026
  (`runner._sonde`, headers only, no body): the CERT-FR probe answers `True` in 0.109 s, the CISA
  one in 0.281 s, and `reseau_disponible()` returns in 0.094 s because the first witness replies.
  One dead witness does not postpone the run — the other answers; a witness that **hangs** costs up
  to one 5 s timeout first. **Both** must fail for the preflight to say no: with two hosts that do
  not resolve it answers `False` at once — 0.0 s to 0.1 s depending on the resolver's cache — and
  two that swallow every attempt cost up to 20 s (two witnesses, two tries, 5 s each). The run is then postponed — the process exits 1, and both
  platforms retry every 15 minutes for two hours (the daily task's repetition on Windows,
  `Restart=on-failure` on Linux), which leaves the block two hours to lift without covering a
  permanent one. The journal records `Prevol reseau : joignable|injoignable en N s`, one decimal —
  a real run on this host wrote `en 0.1 s`. A strict mode was refused: it would turn a transient
  proxy into a missing report (issue #93).
- **`ref: ${{ github.sha }}` removes the tags from the checkout.** `build.ps1` reads
  `git describe --tags --exact-match`; the build checkouts keep `fetch-depth: 0`.
- **A failed tag run can be re-tagged only before publication.** Once a release exists, a moved
  tag becomes a draft, not a new version.
- **The audit requires `### Changed` and `### Fixed`** and counts the bullets (2 and 1 for 1.8.30).
  Moving one bullet changes the tree: re-confirm the review, and `relu_sur` follows the commit.
- **The pipe bounds the read, not the payload.** A longer stream whose first 64 KiB form a
  complete document is read whole; the parent writes one document and closes, so this is harmless
  — but the cap does not prove a payload was small.
- **Do not rewrite UTF-8 files with `Set-Content`** in Windows PowerShell 5.1: accents become
  mojibake. Check the bytes, not the console.
- **`fetch_engine --expect` wants the blob hash**, not the CRLF working file's.
- **WSL without systemd** has no `/run/user/1000`; run the Linux suite with
  `XDG_RUNTIME_DIR=/tmp/xdg-1000`.
- **The child's `putenv` is not the inherited environment.** `os.environ[...]` after exec is
  invisible in `/proc/<pid>/environ`; the secrets still live in memory.
- **The audit blocks the tag, not a finished release.**
- **A tag sits mid-history**; the notes must cover everything since the previous tag.
- **A suite green on Windows says nothing about the release job**, which runs the same suite on
  Linux.
- **A test that takes the machine's real instance lock fails when a scheduled run is live**;
  neutralise the lock in the fixture.
- **A test that forces a platform branch must patch `sys.platform`.**
- **The console lies about UTF-8**; read files with a UTF-8 decoder.
- **`git push` prints `Bypassed rule violations`** on this machine — the admin bypass is expected,
  which is why the local suite and the local Linux run are the real gate before a tag.
- **`gh` is not installed.** The token lives in the Windows credential store, read by
  `.tmp\gh.py`.
- **`_check_veille.py` is not run by pytest**; it is a separate check.
- **`head_sha` filters need the full SHA.**
- **D: is synchronised with pCloud.** Everything written there leaves the machine; tokens never go
  into a file.
- **The review reads the changelog, and it is right to**: every factual sentence is checked
  against the code, not against an earlier summary.

## How we got here

The 1.8.0 lot merged as thirteen pull requests on 2 December. Then 1.8.1 and 1.8.2 fixed the
released-tree audit and a duplicate feed; 1.8.21 the startup migration that an update in a new
folder exposed; 1.8.22 removed Horizon3.ai and fixed the frozen `dernier_article` column; 1.8.23
added IBM Security and ASEC/AhnLab (131 = 122 + 9); 1.8.24 was the security lot of the 9 December
review; 1.8.25 the documentation and output-audit lot. Versions 1.8.26 → 1.8.29 continued that
review and four external passes: redirects and API keys, the pipe and provenance, the dependency
lock, and the feed that had moved. 1.8.30 is the pipe lot: what 1.8.29 could not prove from a
test, proven on the artifact in the release workflow.

## The review gate, now in force

- Work on a branch and open a pull request; `main` only moves by merge. The version bump and the
  changelog cut belong to the same PR, so the merge commit is the release commit.
- A reviewer reads the PR head and gives `ALLER` / `BLOQUANT`. The record lives in the tag
  annotation: `revue`, `arbre`, `relu_le`, `relu_sur`, `relu_par`.
- `tools/verifier_revue.py` checks the five fields, the verdict, the declared tree against the
  tag's tree, the review after the reviewed commit, that commit's tree against the declared tree,
  the reviewed commit as an ancestor of the tag, the tag on `main`, and no future date.
  `tools/etiqueter.py` checks the tree, the branch, the version and the tag's absence, then
  self-verifies and removes the tag if the check fails.
- `--relu-le` records the real review time; it must follow the reviewed commit's committer date.
- `release.yml` runs the verifier, the test suite and the literal ratchet in a `revue` job;
  `windows`, `linux` and `publier` depend on it. A tag without a valid annotation builds and
  publishes nothing.
- **Nothing changes after the review.** The annotation certifies a tree, not a SHA: one added line
  invalidates it, and the readers must re-confirm the new tree.
- **If the review is not back, the release waits.**

## Where the work lives

Everything this project writes lives on **D:**:

- repositories and virtualenvs: `D:\Security Code GitHub\…` (both virtualenvs live inside
  `SecDailyBrief`);
- release archives downloaded for verification: `.tmp\release-180` (every version from 1.8.0 to
  1.8.30, about 200 MB; delete when the numbers are no longer needed, never extract into `%TEMP%`);
- replayable checks: `.tmp\verifier_release_180.py`, `.tmp\attestations_1830.py`,
  `.tmp\suivre_release_1830.py` (not versioned);
- application data: `D:\SecDailyBrief-data`, selected by `SECDailyBrief_DATA`;
- WSL distribution and its disk: `D:\WSL\Ubuntu`;
- temporary files: `.tmp\temp` and `.tmp\pip`, exported by `.tmp\env.ps1` — this is also where
  `TEMP`, `TMP` and `TMPDIR` point for the test suite, and `pytest --basetemp` takes a fresh
  directory under `.tmp` on every run, because the owner's antivirus reacts to files created under
  `C:\…\Temp`.

What must stay on **C:**: only the harness.
