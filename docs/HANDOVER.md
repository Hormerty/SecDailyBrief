# Handover, 9 December 2026 (after 1.8.29)

State of the two repositories after 1.8.29 was published on 9 December: this version points
Safeonweb at the feed that publishes, re-pins the engine, and closes the 1.8.28 review points the
suite could take. Read this with `docs/RELEASE.md` (the review gate), `docs/PROTECTION.md` (what
the pin and the rulesets do and do not prove) and `docs/AUDIT-COMPLET-2026-12-01.md`. The
replayable checks are `.tmp\audit_1829.py` and `.tmp\verifier_release_180.py` — session scripts,
not versioned; the audit's line-count assertion follows the tree it audits.

## What is published

| | Version | Note |
|---|---|---|
| `SecDailyBrief` | 1.8.29 | merged by PR #88, tagged `v1.8.29` on `5c6fd82`, four archives and `SHA256SUMS` verified |
| engine `Sec_Daily_report-` | commit `8e3ab36` | vendored and pinned: `sha256 30f6d5f6…22cc`, 276 027 octets, 131 sources (122 feeds + 9 API collectors) |

**1.8.29** makes Safeonweb publish again. `/fr/rss.xml` answered 200 but had been frozen since
26 August 2025 — six entries, in French and Dutch — while the site served the live articles on
`/fr/rss` (ten, the most recent dated 8 December 2026). The source follows the live path,
`SOURCES.md` follows, and the engine test pins both; a compatibility test in the application
reads the vendored bytes, so the fix is proven where the archives are cut, not only in the
engine. The same version covers the review points of 1.8.28 with four new tests and one
strengthened test: the `--windowed` fallback (`sys.stdin = None`, descriptor 0, `isatty(0)`
guard, `closefd=False`), the 64 KiB cap (an oversized payload is dropped whole), the realistic
five-key payload, and the webhook refusal (the dialog is named, `perimetre.json` is compared).
The built `--windowed` binary on the pipe remains the review's open point.

**1.8.28** moved the secrets out of the child's environment: the parent writes `EMAIL_PASSWORD`,
`WEBHOOKS`, `NVD_API_KEY`, `RANSOMWARE_API_KEY` and `GITHUB_TOKEN` as JSON on the child's
standard input, and `__main__._recevoir_secrets()` reads that pipe before importing the engine.
Only those five keys are accepted, the read is capped at 64 KiB, a binary without `.buffer`
falls back to `fd 0` guarded by `os.isatty(0)`, and a manual `--moteur` from a terminal ignores
the pipe. The log masking stays. The engine also catches `OSError` on the candidate loop of
`discover_feed`.

**1.8.27** asks for an explicit confirmation before saving an http webhook (nine languages, the
URL is never shown, refusing cancels the write), caps the 403 body it reads to 160 bytes, and
installs CI from `requirements-ci.lock` — a universal Python 3.12 lock, 23 packages and
307 hashes, consumed with `--require-hashes` and `--no-deps --no-build-isolation`.

**1.8.26** stops sending API keys to redirect targets (`apiKey` for the NVD on both call sites,
`X-Api-Key` for Ransomware.live), bounds the last two collection reads, forbids a pre-imported
`veille` in the frozen binary, requires a full 40-character SHA and accepts `--expect` in
`fetch_engine.py`, masks secrets in the parent's log, and attests the four archives and
`SHA256SUMS` with `actions/attest-build-provenance`. Every checkout uses `${{ github.sha }}`,
and the `revue` and `publier` jobs assert that the tag, `HEAD` and `GITHUB_SHA` name one commit.

The tags are annotated by `tools/etiqueter.py`: `v1.8.29` carries `arbre: e32e864b`,
`relu_sur: c96dcbb` and `relu_le: 2026-12-09T21:51:00Z`, with a review recorded as two
independent readers on the delta 1.8.28 → 1.8.29, after the changelog was corrected to describe
the tests it counts. `v1.8.28` carries `arbre: f259a148` / `relu_sur: 59c2329`; `v1.8.27`
`arbre: 61fc27ed` / `relu_sur: 1b441df`; `v1.8.26` `arbre: af596fb3` / `relu_sur: 3b773a5`.

After publication, for each version:

- the four hashes match `SHA256SUMS`, recomputed on the downloaded files; every archive carries
  its README at the right version, the `CHANGELOG` with its section, `LICENSE`, and either the
  `.exe` plus `uninstall.ps1` or the binary plus `uninstall.sh`;
- `verifier_release_180.py` reports **0 écart** and the API reports one build-provenance
  attestation per asset (five for 1.8.29: four archives and `SHA256SUMS`);
- `release.yml` finished its four jobs (`revue`, `windows`, `linux`, `publier`) in `success`;
  the release is published, not a draft;
- CI on each tagged commit: `tests` (Windows and Linux), `CodeQL`, `release` green; on the engine
  `8e3ab36`, `contrôles` and `CodeQL` green; the repository description still says 131 sources.

## The 1.8.29 lot

| PR | What it delivered |
|---|---|
| engine #35 | Safeonweb follows `/fr/rss`; `SOURCES.md` follows; the engine test pins the path and its declaration, and is red on the old one |
| app #88 | engine re-pinned to `8e3ab36` (276 027 bytes, `sha256 30f6d5f6…22cc`) with a compatibility test on the vendored bytes; the three review points covered by four new tests plus the strengthened webhook test; version 1.8.29 |

The engine went through PR #35, so no direct push on `main` this time. The application branch
`release/1.8.29` carried four commits (tests and pin; version and notes; two review corrections
to the changelog wording; nothing after the second review), and the merge commit `5c6fd82` is
the release commit. `release.yml` ran in four minutes.

## Repository state

```
SecDailyBrief      main at 5c6fd82, clean; tags v1.8.26 (529e09d), v1.8.27 (c54394b),
                   v1.8.28 (59c2329), v1.8.29 (5c6fd82); 403 tests green and 17 skipped on
                   Windows, 413 and 7 on Linux (WSL); no PR open
Sec_Daily_report-  main at 8e3ab36, clean; 162 tests and _check_veille.py OK; data branch at
                   944d036; open: PR #20 (Heise Alerts, draft) — the measurement that refused
                   the feed and the decision comment of 2 December, kept as the record
```

## Desktop state

1.8.28 is still the installed version in `D:\SecDailyBrief\SecDailyBrief-1.8.28-win64`, and both
scheduled tasks point at it: `SecDailyBrief` (`--run --planifie`) next run 10 December 07:00,
`SecDailyBrief-Alerte` (`--alerte --planifie`) ran at 22:17 on 9 December. **That alert run is
the first real 1.8.28 execution and it was clean**: `code=0` in 207.7 s, the email sent and the
Discord alert published, so the stdin pipe delivered `EMAIL_PASSWORD` and `WEBHOOKS` in
production.

The 1.8.29 archives are already downloaded and verified in `.tmp\release-180`. To deploy:
extract `SecDailyBrief-1.8.29-win64.zip` into a **new** folder (`D:\SecDailyBrief\
SecDailyBrief-1.8.29-win64`), launch that exe once — its startup migration rewrites both tasks —
then confirm with `--doctor`. `SecDailyBrief-1.8.23-win64` remains the fallback at the owner's
request; the data folder (`D:\SecDailyBrief-data`) is shared, so a rollback loses no history.

## What remains, in order

1. **Deploy 1.8.29**, then watch its first runs: the alert and the Veille. The journal must show
   Safeonweb articles (it said `0 new` on 9 December, on the frozen feed) and no
   `EMAIL_PASSWORD` error. Until a run collects, `audit_sortie` keeps the source at **470 days**:
   the statistic lives in `stats.db` and is written by the collection, so the tag was not held by
   that line.
2. **The Veille of 10 December 07:00** still runs on 1.8.28 unless 1.8.29 is deployed before it.
   Its pipe is already proven by the alert of 9 December; what is left to watch is the daily
   report leaving.
3. **Open review points of 1.8.29**, all non-blocking:
   - the exact 64 KiB cap is not pinned by a test: any cap between ~134 bytes and 65 587 bytes
     keeps the suite green (the changelog no longer claims the value is tested);
   - a valid payload whose `WEBHOOKS` exceeds 32 767 characters raises inside the loop on
     Windows and leaves `EMAIL_PASSWORD` already set — pre-existing since 1.8.28, to fix by
     bounding each value or wrapping the loop so the whole lot is lost;
   - no test of the built `--windowed` binary on the pipe.
4. **Design items accepted, still unscheduled**: #4 (Linux plaintext fallback — status, consent,
   doc), #9 (network preflight — neutral probe or strict mode), #16 (adversarial tests and
   archive smoke tests; a coverage threshold was refused), #2 (tag signing; the Sigstore
   attestation is done), #7 (**done**: `requirements-ci.lock`).
5. **PR #20 stays open as the record.** The 2 December decision holds: 14 to 15 of 20 titles were
   already covered, dedup is by link, and half the titles stay half German. It changes only on a
   new measurement or a real translation.
6. **Cut 1.8.30**, by `tools/bump_version.py patch`; the next patch is the only number allowed.

## Traps the 1.8.29 lot added

- **A 200 is not proof of life.** `/fr/rss.xml` answered 200 with six entries frozen at
  26 August 2025, and `audit_sortie --reseau` only checked that a feed answered. The staleness
  signal came from `stats.db`, not from the network probe. A source change needs a look at the
  **dates**, not the status code.
- **The statistic that `audit_sortie` reads is written by the collection only.** Repointing the
  URL does not clear the 470-day line; only a real run does. The gate is read, not blindly
  obeyed: an exit code 1 whose last occurrence predates the fix is history.
- **A changelog bullet is verified against the diff, word by word.** « The fallback is now
  committed » was false — the code dates from 1.8.28, only the tests were new — and a count of
  tests was one short. The two readers caught both; the tag waited for the second correction,
  which changed the tree, and `relu_sur` moved with it.
- **The literal ratchet's regex matches `GITHUB_TOKEN`** (`GIT` + `H`). A test that writes the
  name as a literal is reported as a new copied value; derive the names from
  `point_entree._CLES_SECRETES` instead, or add the exception with its reason.
- **`gh.py merge` does not append `/merge`.** The merge endpoint is
  `PATCH`/`PUT /repos/<depot>/pulls/<n>/merge`; calling `/pulls/<n>` answers 404 and merges
  nothing. `fusion_engine.py` appends it; the generic `gh.py` does not.

## Traps from earlier sessions, still true

- **`ref: ${{ github.sha }}` removes the tags from the checkout.** `build.ps1` reads
  `git describe --tags --exact-match` and fails without them: the first 1.8.26 run built nothing
  on Windows and created no release. The build checkouts keep `fetch-depth: 0`.
- **A failed tag run can be re-tagged only before publication.** `29f9627` never produced a
  release; the tag was deleted and re-posed on `529e09d`. Once a release exists, a moved tag is a
  new version.
- **The audit requires `### Changed` and `### Fixed`**, and counts the bullets (3 for 1.8.29).
  Moving one bullet changes the tree: re-confirm the review, and `relu_sur` follows the new
  commit.
- **Do not rewrite UTF-8 files with `Set-Content`** in Windows PowerShell 5.1: accents become
  mojibake. Use the editing tool and check the bytes (`b'\xc3\x83'`), not the console.
- **`fetch_engine --expect` wants the blob hash**, not the CRLF working file's: compute it from
  `git show <sha>:veille.py`. The lock is regenerated with
  `uv pip compile requirements-ci.in --python-version 3.12 --generate-hashes --universal`.
- **WSL without systemd** has no `/run/user/1000`; the instance lock raises `PermissionError`.
  Run the Linux suite with `XDG_RUNTIME_DIR=/tmp/xdg-1000`.
- **The child's `putenv` is not the inherited environment.** `os.environ[...] = ...` after exec is
  invisible in `/proc/<pid>/environ`; that is what closes the leak. The secrets still live in the
  parent's and the child's memory, and a core dump would see them.
- **A 64 KiB cap can silently drop a payload.** The five secrets fit far below; a larger blob is
  truncated, `json.loads` fails, and every secret is ignored. The pipe is not a general channel.
- **The audit blocks the tag, not a finished release.** A missing `### Fixed` stopped 1.8.28
  before tagging; the fix was documentation, re-read and re-confirmed.
- **A tag sits mid-history**; the notes must cover everything since the previous tag.
- **A suite green on Windows says nothing about the release job**, which runs the same suite on
  Linux; both must be run before a tag.
- **A guard has a unit, and a suite proves only what it looks at.** Test a bound against the real
  file, not only a synthetic bomb.
- **A test that takes the machine's real instance lock fails when a scheduled run is live**;
  neutralise the lock in the fixture.
- **A test that forces a platform branch must patch `sys.platform`.**
- **PowerShell `Get-Content -Raw` + `Set-Content` corrupts accents**; check a blob, not the
  working tree, when an encoding defect is reported.
- **The console lies about UTF-8**; read files with a UTF-8 decoder.
- **`git push` prints `Bypassed rule violations`** on this machine — the admin bypass is expected,
  and it is why the local suite and the local Linux run are the real gate.
- **`gh` is not installed.** The token lives in the Windows credential store.
- **`_check_veille.py` is not run by pytest**; it is a separate check.
- **`head_sha` filters need the full SHA**; a short one returns no runs.
- **D: is synchronised with pCloud.** Everything written there leaves the machine; tokens never go
  into a file.
- **The review reads the changelog, and it is right to**: every factual sentence is checked
  against the code, not against an earlier summary.

## How we got here

The 1.8.0 lot merged as thirteen pull requests on 2 December (structure, storage, doctor,
history, scheduled-task migration, `app.py` split). Then 1.8.1 and 1.8.2 fixed the released-tree
audit and a duplicate feed; 1.8.21 the startup migration that an update in a new folder exposed;
1.8.22 removed Horizon3.ai and fixed the frozen `dernier_article` column; 1.8.23 added IBM
Security and ASEC/AhnLab (131 = 122 + 9); 1.8.24 was the security lot of the 9 December review
(engine from verified bytes, bounded reads, keyring under the lock, preview state); 1.8.25 the
documentation and output-audit lot. Versions 1.8.26 → 1.8.29 are the continuation of that review
and of four further external passes: redirects and API keys, the pipe and provenance, the
dependency lock, and the feed that had moved.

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
- `--relu-le` records the real review time; it must follow the reviewed commit's committer date,
  not the merge.
- `release.yml` runs the verifier, the test suite and the copied-literal ratchet in a `revue` job;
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
  1.8.29, about 200 MB; delete when the numbers are no longer needed, never extract into `%TEMP%`);
- replayable checks: `.tmp\audit_1829.py` and `.tmp\verifier_release_180.py` (not versioned);
- application data: `D:\SecDailyBrief-data`, selected by `SECDailyBrief_DATA`;
- WSL distribution and its disk: `D:\WSL\Ubuntu`;
- temporary files: `.tmp\temp` and `.tmp\pip`, exported by `.tmp\env.ps1`.

What must stay on **C:**: only the harness.
