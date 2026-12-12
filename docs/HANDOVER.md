# Handover, 11 December 2026 (after 1.8.38)

State of the two repositories after 1.8.38 went out and was deployed on 11 December: the engine
gained 67 feeds and a Siemens collector, the silent banner became a measured signal, Elastic is
read again, the "moved feeds" banner stopped crying wolf, and two dormant sources left the banner. **1.8.30** pinned the pipe's two
bounds and proved the built binary on the pipe, **1.8.31** opened all four archives before
publication, **1.8.32** made the network preflight say what it did, **1.8.33** carries the four
fixes of the 9 December external audit, **1.8.34** closed the two alert paths, **1.8.35** closed
the audit's residue, **1.8.36** is the source lot, **1.8.37** fixes the moved-feed banner, and
**1.8.38** quietens two dormant sources.
Read this with `docs/RELEASE.md` (the review gate), `docs/PROTECTION.md` (what the pin, the rulesets
and the password storage do and do not prove) and `docs/AUDIT-COMPLET-2026-12-01.md`. The replayable
checks are `.tmp\verifier_release_180.py` (any version), `.tmp\attestations_1830.py` (any version,
one argument) and `.tmp\suivre_release_1830.py` — session scripts, not versioned.

## What is published

| | Version | Note |
|---|---|---|
| `SecDailyBrief` | 1.8.38 | merged by PR #121, tagged `v1.8.38` on `3aed6ce`, four archives, `SHA256SUMS`, one attestation per asset |
| engine `Sec_Daily_report-` | commit `7731d0b` | merges of engine PRs #42 to #46: `sha256 5718eeac…51d1`, 297 714 octets, 198 sources |

**1.8.38** quietens The DFIR Report (last post 24 August) and Embrace The Red (13 October): both
stay in the code for their archives, with a one-year cadence, so they no longer sit in the silent
banner. Their feeds still answer, and --check-feeds keeps showing them as quiet — only the mail
is silent. They will surface again by themselves a year after their last post.

**1.8.37** fixes the "moved feeds" banner. `_redirect_target` compared the netloc, so a redirect
that merely added `:443` (AttackIQ) was reported as a move on every run; it compares the hostname
now. Nine feeds also carry their final address — 0patch, Canadian Centre for Cyber Security,
Detectify Labs, Lenny Zeltser, RIA (Estonia), Shielder, Splunk, Trail of Bits and TrustedSec —
each checked (200, valid feed) before being written down. Known limit, accepted: a genuine move to
another port on the same path would no longer be flagged, and no source uses an explicit port.

**1.8.36** is the source lot. 2 871 feeds were probed across eight curated lists and **67 kept**,
which takes the brief from 131 to **198 sources** (188 feeds and 10 API collectors). Each candidate
was checked for life, language, publisher and duplication; the rest was dead, frozen, blocked,
written in a script the engine cannot translate, or duplicating a source already followed.
**Siemens ProductCERT** joins as the tenth collector: its RSS answers 403, its CSAF feed answers
200, so `collect_siemens` reads the JSON, keeps the most recent of `published`/`updated`, scores it
and links the advisory page. **`CADENCE_SOURCES`** gives 39 sources a cadence at or above their
category, computed as 1.5× the median interval of their last twenty posts — the banner now reads
"Objective-See (54 j, cadence 60)" instead of a flat fourteen-day alarm. Three source corrections:
Citizen Lab moved to its living `/feed/` (the old category feed answered 200 but was frozen since
September 2025), WeLiveSecurity was removed (its site moved and publishes no RSS), Red Canary became
"Zscaler ThreatLabz (Red Canary)". **Elastic is read again**: its feed weighs 8.9 MB, above the
8 MB global cap, so the cap became per source (Elastic 12 MB, every other feed 8).
Two independent readers returned **ALLER AVEC RÉSERVES**; their reserves — Siemens was collected but
never scored, `check_feeds` ignored the per-source cap, and the docs over-claimed — were fixed in
engine PR #44 and both re-read the delta as **ALLER**.

**Deployment**: 1.8.38 is installed in `D:\SecDailyBrief\SecDailyBrief-1.8.38-win64` (1 683 files,
`FileVersion 1.8.38.0`), extracted from the archive whose sha256 is `3b421b38…d59a` after checking
it against `SHA256SUMS`. It was launched once so the startup migration rewrote both scheduled tasks
(they now point at the new directory), then closed; `--doctor` answers **11 checks, 0 failure, 0
warning** with engine `7731d0b`. **1.8.23** is kept as the previous known-good; 1.8.35, 1.8.36 and
1.8.37 were removed.
The first release run failed on GitHub's own attestation service (`500 unexpected result from
transparency log`); re-running the failed job produced one attestation per asset, and the four
digests in `SHA256SUMS` each resolve to one attestation.


**1.8.35** closes the audit residue. The diagnostic validates `perimetre.json` (warning when it is
absent, failure naming the faulty section, `utf-8-sig` for a Notepad BOM) and its network check
says "sonde temoin" instead of "source joignable"; `ALERTES.md`, the `config.py` docstring and the
README's `SOURCES.md` link say what is true. The engine requires a real webhook host — DNS labels
of at most 253 bytes, no `_`, or an IPv6 literal without a zone ID — and a valid port; Unicode IDN
hosts are refused, punycode is accepted (recorded in `docs/TESTS.md`). That validation took three
review rounds: `netloc`, then `hostname`, then labels and length; each round found a malformed
channel that would have skipped the e-mail fallback and lost the alert.

**1.8.34** makes the two alert channels independent where it matters: a failing e-mail no longer
stops the webhook from delivering, and a configured but unusable webhook no longer cancels the
e-mail fallback. Two compatibility tests read `vendor/veille.py` and are red on the previous pin.
The fallback stays **structural**: it applies when no webhook can be *tried*, not when every tried
webhook fails, and the `poster_alertes` docstring still calls the webhook "a duplicate, never a
replacement", which the new code contradicts — a debt for the next engine change.

**1.8.33** is the audit lot. The engine carries three corrections: an alert is no longer remembered
when no channel delivered it (code 1, state untouched), corroboration takes the best-covered CVE's
source count instead of adding up the sources of different CVEs, and the multi-CVE merge annotates
every kept article it duplicates. In the application, "Check the links" called
`module.check_links()`, which the engine never had; it calls `check_country_links()` now, and the
real contract is pinned in `tests/test_engine_compat.py`. Three compatibility tests read
`vendor/veille.py` and are red on the previous pin: that is what proves the bytes shipped in the
archives carry the fixes, not just the engine repository's copy of them.

**1.8.32** logs the preflight's verdict and duration per run
(`Prevol reseau : joignable|injoignable en 0.0 s`), records the decision to keep the fixed probe
rather than a strict mode, names the three password-storage cases in `docs/PROTECTION.md`, and
writes the review rule — a reviewer's finding is a claim to reproduce — into `docs/RELEASE.md`.

**1.8.31** opens **all four** archives before publishing: both Windows zips and both Linux
tarballs are extracted, their binary is fed a known payload on the pipe (`--verifier-tube`: 0 for
the full one, 3 for a partial one), then their own `--doctor --json` runs on an empty data
directory and `tools/verifier_archive.py` requires the embedded engine to verify **and import**, and
a portable archive to report a portable data directory.

**1.8.30** pinned the pipe's cap at both ends (65 536 bytes accepted whole, 65 537 dropped whole),
made an oversized or unencodable secret value drop the whole batch instead of half applying it, and
added `--verifier-tube` plus the release-workflow step that reads its exit code through `.NET`.

**1.8.29** made Safeonweb publish again (`/fr/rss` instead of the frozen `/fr/rss.xml`) and
re-pinned the engine. **1.8.28** moved the secrets out of the child's environment onto its standard
input. **1.8.27** asked before saving an http webhook and installed CI from
`requirements-ci.lock`. **1.8.26** stopped sending API keys to redirect targets, bounded the last
two collection reads, and attested every published file.

The tags are annotated by `tools/etiqueter.py`:

- `v1.8.35` — `arbre: 5ee20d53`, `relu_sur: 55ddf42`, `relu_le: 2026-12-10T20:00:00Z`,
  `revue: aller`, two independent readers; three rounds on the host validation (netloc, hostname,
  labels and length), and the IDN reserve written into `docs/TESTS.md` after one reader refused to
  let it stay in a commit message only;
- `v1.8.34` — `arbre: b08b60e9`, `relu_sur: 0bf614f`, `relu_le: 2026-12-10T18:40:00Z`,
  `revue: aller`, two independent readers; the second added seven non-blocking remarks (docstring
  of `poster_alertes`, fallback decided on shape rather than delivery, a test that does not count
  the e-mail attempt, `http://` accepted without a host) — the first three fixed in 1.8.35;
- `v1.8.33` — `arbre: 890680ce`, `relu_sur: 5b55fc6`, `relu_le: 2026-12-10T17:02:00Z`,
  `revue: aller`, two independent readers; the first reading was `BLOQUANT` (the note named
  `dff4a03`, the branch head, while the lock held `ff14acf`, and the "replayed on the vendored
  bytes" claim had no test behind it), both points reproduced and corrected before the tag;
- `v1.8.32` — `arbre: 8845eff2`, `relu_sur: d7ece7f`, `relu_le: 2026-12-10T14:45:00Z`,
  `revue: aller`, two independent readers;
- `v1.8.31` — `arbre: 61d70808`, `relu_sur: c78cbc7`, `relu_le: 2026-12-10T12:20:00Z`;
- `v1.8.30` — `arbre: f3d3f5cb`, `relu_sur: d353a1d`;
- `v1.8.29` — `arbre: e32e864b`, `relu_sur: c96dcbb`; `v1.8.28` — `arbre: f259a148`,
  `relu_sur: 59c2329`.

`main` advanced by documentation merges after the `v1.8.32` tag (`178d778`) — this handover is one
of them — the same shape as 1.8.29: the tag does not move, and the tag's tree is the tree that was
read.

After publication, for each version:

- the four hashes match `SHA256SUMS`, recomputed on the downloaded files; every archive carries its
  README at the right version, the `CHANGELOG` with its section, `LICENSE`, and either the `.exe`
  plus `uninstall.ps1` or the binary plus `uninstall.sh`;
- `verifier_release_180.py` reports **0 écart** and the API reports one build-provenance
  attestation per asset (five). 1.8.33 carries **two per asset**: the `publier` job ran a second
  time after GitHub answered `HTTP 500` at release creation, and each run attests; both sets bind
  the same bytes to the same commit, and attestations cannot be deleted. 1.8.34 is back to one;
- `release.yml` finished its four jobs (`revue`, `windows`, `linux`, `publier`) in `success`;
- CI on the tagged commit: `tests` (Windows and Linux) and `CodeQL` green; on the engine
  `24d0062`, `contrôles` and `CodeQL` green.

## The 1.8.32 day

| PR | What it delivered |
|---|---|
| app #99 | the review rule: a reviewer's finding is a claim, reproduce it, then decide |
| app #100 | 1.8.32: the preflight logs its verdict and duration (issue #93) |
| app #101 | the three password-storage cases in `docs/PROTECTION.md`, no consent dialog (issue #92) |
| app #102 | the notes corrected against the real preflight measurements |
| app #103 | issue #95 (tag signing) closed as cosmetic, with its reopening condition |

## The 1.8.33 day

| PR | What it delivered |
|---|---|
| app #107 | the four fixes: `check_country_links`, engine re-pin `dff4a03`, three compatibility tests written red first |
| engine #36 | an undelivered alert is not remembered, corroboration per CVE, multi-CVE merge annotates every target |
| app #108 | 1.8.33: version, note, re-pin to the merge commit `ff14acf`, and the two review corrections |

## The 1.8.34 day

| PR | What it delivered |
|---|---|
| engine #37 | a failing e-mail no longer stops the webhook; an unusable webhook no longer cancels the e-mail fallback; shared `_cible_utilisable` |
| app #111 | 1.8.34: version, note, re-pin to `5c76198`, two compatibility tests red on the previous pin |

## The 1.8.35 day

| PR | What it delivered |
|---|---|
| engine #38 | a real `hostname`, the `poster_alertes` docstring, a bounded e-mail exception, the `SOURCES.md` licence |
| engine #39 | a `netloc` is not a hostname: `http://:8080` is not a channel |
| engine #40 | a host is DNS labels or an IPv6 literal, not any string with a letter in it |
| engine #41 | DNS length (253 bytes), no `_`, no IPv6 zone ID |
| app #113 | 1.8.35: A5, T2, D1, D2, the engine pin and the review corrections |

The audit document (PR #106) was **closed, not merged**, and its branch deleted: everything it
described that could be fixed is in 1.8.24–1.8.35, and what remains is the list under "What
remains". The PR stays readable as the record of the audit and its triage.

`docs/TESTS.md` gained the adversarial inventory (issue #94, closed with 1.8.31): each case the
suite defends against, the test that fixes it, the deliberate exceptions — the engine API keys in
clear in `config.json` — and what is not covered.

Tests: **458 collected**; Windows **441 passed, 17 skipped**; Linux (WSL) through CI;
`ruff --select F,E9,B` clean; the literal ratchet **26/26, 0 new**; the engine **197**.

## Repository state

```
SecDailyBrief      main: the v1.8.38 tag on 3aed6ce, plus this documentation merge; tags
                   v1.8.29 (5c6fd82), v1.8.30 (087fa94), v1.8.31 (17d732b),
                   v1.8.32 (178d778), v1.8.33 (d8ef7e5), v1.8.34 (09f1952),
                   v1.8.35 (5713d2a), v1.8.36 (4343aa5), v1.8.37 (5dc3839), v1.8.38 (3aed6ce);
                   458 tests, 441 green and 17 skipped on Windows;
                   no issue and no pull request open
Sec_Daily_report-  main at 7731d0b, clean; 201 tests and _check_veille.py OK; no pull request
                   open — PR #20 (Heise Alerts) was closed on 11 December, its measurement kept
                   in the closed PR's history
```

## Desktop state

**1.8.38 is installed and running** in `D:\SecDailyBrief\SecDailyBrief-1.8.38-win64` (1 683
files, `FileVersion 1.8.38.0`). It was extracted from the verified archive, launched once so the
startup migration rewrote both tasks, and closed; `--doctor` answers **11 checks, 0 failure** with
the engine `7731d0b` verified. The two tasks point at it:

- `SecDailyBrief` — `--run --planifie`, next run **12 December 07:00**;
- `SecDailyBrief-Alerte` — `--alerte --planifie`, every three hours.

`D:\SecDailyBrief-data` is shared, so a rollback loses no history. One older install remains:
`SecDailyBrief-1.8.23-win64`, the owner's long-standing fallback. 1.8.29 to 1.8.34 were removed
after each deployment.

The day left one useful record. **1.8.29 was deployed at 07:23** and its first real run was the
08:17 alert: `code=0` in 334.4 s, and `stats.db` then held Safeonweb at
`dernier_article = 2026-12-08`, where the frozen feed had kept the source at 470 days. The journal
line still said `0 new`, and that was correct — the alert window is 8 hours and the newest article
was two days old. **The freshness line, not the article count, is the signal that a repointed
source is alive.** Today's daily report left at 07:15, before the deployment, so it was produced by
1.8.28.

The task `Veille cyber - declenchement quotidien` was deleted: its script
`D:\DeepSeek\veille-trigger\declencher-veille.ps1` no longer existed and it failed every morning at
06:00. Its XML is saved outside the repositories, in
`D:\Security Code GitHub\.tmp\tache-veille-cyber.xml`.

## What remains

1. **Nothing is open in the application repository** — no issue, no pull request. The four review
   tickets of 10 December are closed with their decisions written down: #92 (Linux plaintext
   fallback — documented, no consent dialog), #93 (preflight — fixed probe, measured false
   negative), #94 (archive smoke tests — in the release workflow), #95 (tag signing — cosmetic, to
   be reopened only with a hardware or off-machine key). The audit document (PR #106) is closed
   with its triage, and its branch deleted.
2. **Watch the first runs on the 1.8.35 line**: the alert of 10 December 21:17 and the report of
   11 December 07:00. The journal must still carry `Prevol reseau : joignable|injoignable en N s`,
   and Safeonweb must keep a fresh date with no `EMAIL_PASSWORD` error. Compare the **date** in
   `stats.db`, not the count.
3. **The alert fallback is structural, not delivery-based** (known limit, 1.8.34): a webhook that
   can be tried but fails does not trigger the e-mail fallback; the alert stays unremembered and is
   retried at the next three-hour slot. Changing that is a product decision.
4. **What the host validation deliberately refuses**, recorded so it is not rediscovered: an IDN
   host in Unicode (its punycode form works), an IPv6 zone ID (`fe80::1%eth0`), `_` in a label, a
   DNS name longer than 253 bytes, and IPvFuture literals. Each is a fail-closed choice: an
   unusable channel would skip the e-mail fallback, which is the defect the 1.8.34/1.8.35 rounds
   kept finding.
5. **The Heise record is closed.** PR #20 was closed on 11 December at the owner's request and its
   branch deleted; the 2 December measurement stays readable in the closed PR, which is the only
   written record of that refusal. The decision itself is unchanged: it takes a new measurement or
   a real translation to reopen it.
6. **The 1.8.23 fallback** is kept on the owner's instruction; nothing says when it should go.

## Traps the 1.8.31 to 1.8.35 lots added

- **A source can be blocked on one network and fine on another.** Substack answers **403** to the
  GitHub runners for `it4sec.substack.com/feed`, and **200** from the owner's machine (verified with
  both user agents, and the 14:59 preview pulled "1 new"). The CI report therefore lists it as
  `blocked`, with its own failure counter, while the desktop report carries it. Kept anyway, on the
  owner's decision: the desktop is the product, the CI mail is a mirror. Do not "fix" it by removing
  the source unless the desktop stops reading it too.
- **A host is not a string that contains a letter.** Four rounds: `netloc` (accepts `:8080`),
  `hostname` (accepts `ho st`), labels (accept `_` and 319 bytes), length and zone IDs. Each
  accepted a channel that could not deliver, and each time the e-mail fallback was skipped. When a
  reviewer finds one, fix the **family**, not the example.
- **A docstring can lag the behaviour.** `poster_alertes` still says the webhook is "a duplicate,
  never a replacement"; `main_alert` now uses it as the fallback when the e-mail fails. The code is
  right, the sentence is not, and it will be the next engine change.
- **A fallback decided on shape is not decided on delivery.** `_cible_utilisable` answers "can this
  channel be tried", not "will it deliver". The two questions give different code paths and
  different limits; say which one the code uses.
- **A compatibility test written after the re-pin proves nothing.** The suite was still green on the
  old pin: the changelog's "replayed on the vendored bytes" had no test behind it until three
  compatibility tests were added **and watched red on `8e3ab36`**. `docs/RELEASE.md` says to write
  them before the re-pin; the readers caught that it had not been done.
- **The note names the lock, not the branch head.** `dff4a03` and `ff14acf` carry the same bytes,
  but the lock held `ff14acf` and the note said `dff4a03`: false even when the code is identical.
- **GitHub can answer `HTTP 500` on a merge or a release creation** while the PR is
  `mergeable_state: clean` and every check is green. The merge was pushed as a local merge commit
  whose tree is identical to the reviewed one (verified), and the `publier` job was re-run.
- **Re-running `publier` attests again.** 1.8.33 carries two attestations per asset, both binding
  the same bytes and commit; they cannot be deleted. Say so rather than claim "one per asset".

- **GitHub runs bash steps with `-e`.** A step that expects a non-zero exit code must capture it
  with `|| code=$?`; otherwise the shell leaves on that code before the test. The first 1.8.31
  release failed exactly there: `--verifier-tube` answers 3 on the partial payload, and the Linux
  job stopped with `exit code 3` before comparing anything. `set -uo pipefail` inside the script
  does not undo the runner's `-e`.
- **`$LASTEXITCODE` says nothing about a graphical binary.** A `--windowed` executable at the end
  of a PowerShell pipeline is started in the background and leaves the variable unset — `$null -ne
  0` is true, so the guard always throws. Read `ExitCode` through `System.Diagnostics.Process`.
- **`2>&1` into a JSON file is a trap.** A single urllib3 warning on stderr corrupts the report and
  the verifier fails for a reason that is not the archive. `2>$null` on Windows, `2>/dev/null` on
  Linux.
- **A measurement must exercise the real call path.** The documented preflight false negative came
  from a probe with *one* dead witness, while `reseau_disponible()` asks two and accepts one answer
  — one dead witness costs nothing. The real measurement needs both, and `runner._sonde` (headers
  only), not a full GET: the 0.4 s first quoted was a body download the preflight never does.
- **A test derived from the constant it is meant to pin proves nothing.** The value-bound tests
  took 32 000 from `LONGUEUR_MAX_VALEUR` and stayed green at 32 749, where `RANSOMWARE_API_KEY`
  raises on Windows and leaves `WEBHOOKS` set. Write the boundary values as literals.
- **Two refusals can hide each other.** A 64 KiB payload whose values exceed the value bound is
  refused for the wrong reason; keep every value at or below the other bound, or the cap is never
  tested.
- **`surrogatepass` moves a failure, it does not remove it.** Measuring with it let the assignment
  loop raise on Linux after the first key was set — the very half-batch 1.8.30 closes. Validate
  before assigning.
- **Windows counts UTF-16 units, not code points.** 16 001 emoji are 32 002 units; a bound counted
  in characters passes a value the system then refuses.
- **A number in a changelog is recomputed from the payload**, and a measurement that depends on a
  resolver cache is given as a range, not as a tenth.
- **After a merge through the API, sync before naming a commit.** Two reviewers were handed a SHA
  the local clone did not have, because `main` had not been fetched; they reviewed the branch head
  instead, and both said so.

## Traps from earlier sessions, still true

- **A silent witness set is not a dead network.** The preflight asks two fixed URLs
  (`cert.cyber.gouv.fr/feed/` and the CISA KEV JSON) — both sources of the report, but always the
  same two, never the user's perimeter — and one answer is enough. Measured on 10 December 2026
  (`runner._sonde`, headers only): the CERT-FR probe answers `True` in 0.109 s, the CISA one in
  0.281 s, and `reseau_disponible()` returns in 0.094 s because the first witness replies. One dead
  witness does not postpone the run — the other answers; a witness that **hangs** costs up to one
  5 s timeout first. **Both** must fail for the preflight to say no: two hosts that do not resolve
  answer `False` at once (0.0–0.1 s depending on the resolver's cache), and two that swallow every
  attempt cost up to 20 s. The run is then postponed — the process exits 1, and both platforms
  retry every 15 minutes for two hours (the daily task's repetition on Windows,
  `Restart=on-failure` on Linux), which leaves the block two hours to lift without covering a
  permanent one. A strict mode was refused (issue #93).
- **A 200 is not proof of life.** `/fr/rss.xml` answered 200 with six entries frozen at
  26 August 2025; the staleness signal came from `stats.db`, not from the network probe.
- **The statistic that `audit_sortie` reads is written by the collection only.** Repointing a URL
  does not clear the "days without a new article" line; only a real run does.
- **A changelog bullet is verified against the diff, word by word.** Several were false across
  1.8.29 to 1.8.32 — a fallback dated a version early, a test count one short, a cap range
  recomputed wrongly, a probe described as "not the sources" — and the readers caught each one.
- **The literal ratchet's regex matches `GITHUB_TOKEN`** (`GIT` + `H`). Derive the names from
  `point_entree._CLES_SECRETES`, or add the exception with its reason.
- **`gh.py merge` does not append `/merge`.** The endpoint is
  `PUT /repos/<depot>/pulls/<n>/merge`; `/pulls/<n>` answers 404 and merges nothing.
- **`ref: ${{ github.sha }}` removes the tags from the checkout.** `build.ps1` reads
  `git describe --tags --exact-match`; the build checkouts keep `fetch-depth: 0`.
- **A failed tag run can be re-tagged only before publication.** Once a release exists, a moved
  tag becomes a draft, not a new version. 1.8.31 was re-tagged exactly that way, after the `linux`
  job failed and `publier` never ran.
- **The audit requires `### Changed` and `### Fixed`** and counts the bullets. Moving one bullet
  changes the tree: re-confirm the review, and `relu_sur` follows the commit.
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
- **A tag sits mid-history**; the notes must cover everything since the previous tag — including a
  documentation pull request that merged after the cut of the previous number.
- **A suite green on Windows says nothing about the release job**, which runs the same suite on
  Linux.
- **A test that takes the machine's real instance lock fails when a scheduled run is live**;
  neutralise the lock in the fixture.
- **A test that forces a platform branch must patch `sys.platform`.**
- **The console lies about UTF-8**; read files with a UTF-8 decoder.
- **`git push` prints `Bypassed rule violations`** on this machine — the admin bypass is expected,
  which is why the local suite and the local Linux run are the real gate before a tag.
- **`gh` is not installed.** The token lives in the Windows credential store, read by `.tmp\gh.py`.
- **`_check_veille.py` is not run by pytest**; it is a separate check.
- **`head_sha` filters need the full SHA.**
- **D: is synchronised with pCloud.** Everything written there leaves the machine; tokens never go
  into a file.
- **`git reset --hard` discards uncommitted edits.** It was used once after editing a document and
  the edit was lost; fetch and reset *before* opening the editor, not after.
- **pytest's `tmp_path` lands in `%TEMP%`.** On this machine the owner's antivirus reacts to files
  created under `C:\…\Temp`: keep `TEMP`/`TMP`/`TMPDIR` and `--basetemp` on **D:**, and take a
  fresh basetemp per run — a reused one can stay locked by the scanner.

## How we got here

The 1.8.0 lot merged as thirteen pull requests on 2 December. Then 1.8.1 and 1.8.2 fixed the
released-tree audit and a duplicate feed; 1.8.21 the startup migration that an update in a new
folder exposed; 1.8.22 removed Horizon3.ai and fixed the frozen `dernier_article` column; 1.8.23
added IBM Security and ASEC/AhnLab (131 = 122 + 9); 1.8.24 was the security lot of the 9 December
review; 1.8.25 the documentation and output-audit lot. 1.8.26 → 1.8.29 continued that review and
four external passes: redirects and API keys, the pipe and provenance, the dependency lock, and the
feed that had moved. 1.8.30 is the pipe lot — what a test could not prove, proven on the artifact.
1.8.31 opens every archive before publishing it, and 1.8.32 closes the last four review tickets of
the external audit, two of them by correcting their premise rather than their content.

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
- **A reviewer's finding is a claim, not an instruction.** Reproduce it before correcting
  anything — a measurement, a failing test, a command that shows the defect — and write the refusal
  down when it does not reproduce. A claim that reproduces but costs more than it is worth becomes
  a documented exception, not another round. The verdict in the tag is the owner's decision,
  informed by readers: their reports have been wrong — a replay run without the runner's `-e`, a
  failure predicted on a job that passed — and a `BLOQUANT` is not a veto.
- **Nothing changes after the review.** The annotation certifies a tree, not a SHA: one added line
  invalidates it, and the readers must re-confirm the new tree.
- **If the review is not back, the release waits.**

## Where the work lives

Everything this project writes lives on **D:**:

- repositories and virtualenvs: `D:\Security Code GitHub\…` (both virtualenvs live inside
  `SecDailyBrief`);
- release archives downloaded for verification: `.tmp\release-180` (every version from 1.8.0 to
  1.8.32, about 950 MB; delete when the numbers are no longer needed, never extract into `%TEMP%`);
- replayable checks and session scripts: `.tmp\verifier_release_180.py`,
  `.tmp\attestations_1830.py`, `.tmp\suivre_release_1830.py`, `.tmp\tache-veille-cyber.xml` (not
  versioned);
- application data: `D:\SecDailyBrief-data`, selected by `SECDailyBrief_DATA`;
- WSL distribution and its disk: `D:\WSL\Ubuntu`;
- temporary files: `.tmp\temp` and `.tmp\pip`, exported by `.tmp\env.ps1` — this is also where
  `TEMP`, `TMP` and `TMPDIR` point for the test suite, and `pytest --basetemp` takes a fresh
  directory under `.tmp` on every run, because the owner's antivirus reacts to files created under
  `C:\…\Temp`.

What must stay on **C:**: only the harness.

## 1.8.39, 12 December 2026 — published

1.8.39 applies the 11 December audit lot (see `CHANGELOG.md`). Tag `v1.8.39` on `3d3523e`, annotated
`revue: aller` by relecteur-g and relecteur-h, pushed on 12 December and built by the release
workflow: four archives and `SHA256SUMS`. The Windows archive (`sha256 8ee46e0f…2e315`, 16.1 MB)
was downloaded, checked against `SHA256SUMS`, and installed in
`D:\SecDailyBrief\SecDailyBrief-1.8.39-win64`; `--doctor` answers 11 checks, 0 failure, and both
scheduled tasks point at it. Tests: 485 collected, 468 passed, 17 skipped. The 1.8.38 and 1.8.23
installations are kept for rollback.

## 1.8.40, 12 December 2026 — published

1.8.40 adds VulnCheck KEV: the engine (re-pinned to `83500ea`) gains an eleventh collector, 199
sources, and the application a sixth optional key. Tag `v1.8.40` on `1f290d0`, annotated
`revue: aller` by relecteur-i and relecteur-j; the release workflow built four archives and
`SHA256SUMS`, and the Windows archive (`sha256 29971671…34f0`, 16.1 MB) was checked against it and
installed in `D:\SecDailyBrief\SecDailyBrief-1.8.40-win64`. `--doctor` answers 11 checks, 0
failure; both scheduled tasks point at it. The token is in the encrypted store and the plaintext
file was removed. Tests: 487 collected, 470 passed, 17 skipped; engine 207. The 1.8.39 and 1.8.23
installations are kept for rollback.
## 1.8.41, 12 December 2026 — published

1.8.41 adds the CIRCL enrichment: Vulnerability-Lookup's exploitation and public
proof-of-concept sightings (no key, up to six calls per run) annotate an article's detail line by
distinct channel — host and first segment on a platform, host alone elsewhere — with the CVE named
and the last observation date. The "?" beside the VulnCheck key opens the README section that
explains the free token, now pointing at `console.vulncheck.com/settings/tokens`. The engine is
re-pinned to `a51765c` (310 837 bytes, `sha256 c5f6b002…883d`), which bounds the decompressed size
of the VulnCheck catalogue with a test that fails without the guard, and whose `SOURCES.md` records
`nomi-sec/PoC-in-GitHub` and `@cve` as refused. Tag `v1.8.41` on `17945bf` (tree `232d6504`),
annotated `revue: aller` by relecteur-k and relecteur-l; four archives and `SHA256SUMS`, the Windows
one (`sha256 cff60c7b…b3e5`, 16.1 MB) verified and installed in
`D:\SecDailyBrief\SecDailyBrief-1.8.41-win64`. `--doctor` answers 11 checks, 0 failure; the 1.8.40
and 1.8.23 installations are kept for rollback. Tests: 489 collected, 472 passed, 17 skipped; engine
212.