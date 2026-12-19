# Before publishing a version

The audit is not a report written after the fact. It is a gate: a version does not leave while a
check fails, and a failed check is fixed or explained in the changelog before the tag exists.

Three defects reached a published release because this page did not exist: an update that showed
no checksum, a report that named four busy feeds as silent, and a history window that listed every
run twice. Each was visible in a place nobody read.

## The review gate, before the tag

1.7.9 was tagged while an external read was still running, and it found a defect; 1.7.10 was
published before its reviewer answered, and the answer forced 1.7.11 half an hour later. A
promise not to do it again is not a gate. Three pieces make it one.

**Work on a branch, merge through a pull request.** `main` only moves by merge:

```powershell
git checkout -b ai-work
# … commits, tests …
git push -u origin ai-work
```

The pull request runs `tests` and `CodeQL` on the exact head. The version bump and the changelog
cut belong to the same pull request, so the merge commit is the release commit.

**Review the head of that branch, and record the verdict on the tag.** The review covers the
tree, so it survives the merge commit and is invalidated by any later change. Merge with a merge
commit (not a squash), so the reviewed head stays an ancestor of the tag.

**Tag only through `tools/etiqueter.py`.** It refuses a dirty working tree, a branch other than
`main`, a local `main` that differs from `origin/main`, a tree that is not the tree of `HEAD`, a
reviewed commit that is unknown, is not an ancestor or does not carry the reviewed tree, a tag
that does not match the package version, and a tag that already exists:

```powershell
git rev-parse 'HEAD^{tree}'            # l'arbre de main ; c'est lui que la relecture nomme
python tools/etiqueter.py vX.Y.Z --arbre <arbre relu> --relu-sur <sha relu> --relecteur "<qui>" --verdict aller
git push origin vX.Y.Z
```

Les accolades de `HEAD^{tree}` doivent etre entre apostrophes : sans elles, PowerShell les lit
comme un bloc de script et rend le SHA du commit, que `etiqueter.py` refuse comme arbre.

`--relu-le` enregistre l'heure reelle de la relecture ; le controle « la relecture suit le
commit » la compare a la date du commit **relu**, pas a celle de la fusion, qui est creee apres
par construction.

The annotated tag carries `revue: aller`, `arbre`, `relu_le`, `relu_sur`, `relu_par`. The
`release` workflow runs `tools/verifier_revue.py` **before** building anything: a tag without a
valid annotation, or whose review predates the commit, or whose tree differs, produces no
archive and no release, even when the tag was pushed by hand. Only a forged annotation
would pass, and that is a lie rather than an oversight: no gate reads minds. The same job runs the test suite,
so "reviewed, tested, then published" is the pipeline, not a habit.

The gate is a guard against **error**, not a proof against its author: the five fields are
written by `tools/etiqueter.py` in the same gesture, `relu_par` is free text, nothing is
signed, and the comparison to the commit date yields to `GIT_COMMITTER_DATE`. It makes
forgetting a review impossible, not lying about one. Signing the tag would add the second
guard the day a key exists.

**A reviewer's finding is a claim, not an instruction.** Reproduce it before correcting
anything - a measurement, a failing test, a command that shows the defect - and write the refusal
down when it does not reproduce. A claim that reproduces but costs more than it is worth becomes a
documented exception, not another round. The verdict in the tag is the owner's decision, informed
by readers: their reports have been wrong - a replay run without the runner's `-e`, a failure
predicted on a job that passed - and a `BLOQUANT` is not a veto.

**If the review is not back, the release waits.** A late review costs a day; a tag before it
costs a version number that can never be reused.

## After every change: code scanning

This is rule 8 of the nine audit rules below. It applies to every change, not only to an
external audit.

## An external pull request arrives

A report, an audit or a suggested fix from outside is triaged the same way every time, and the
triage does not depend on who writes it or on the mood of the session. It is a habit written
down so that no one has to ask for it.

The eleven triage rules and the seven closure points are merged below into nine rules, with
duplicates removed. The workspace `AGENTS.md` repeats the same nine rules in French, in the
same order; a change to either list is made in both.

1. **Read the whole report and verify every claim on the living target.** List every claim:
   each finding, each number, each `file:line`, including the report's premises, its withdrawn
   points, its "already corrected" and its "what holds up" sections. A count in a report is
   verified like a line of code. Verify each claim against the current tree, never against the
   snapshot the report cites, with a command, a probe or a test and not by re-reading the report,
   never on its word. If the report targets an earlier commit, say so; replay every finding on
   the current tree or refuse it as stale. A claim that does not reproduce is refused, and the
   probe that failed is quoted. Do not re-report a closed finding.
2. **Sort every point into one of three lists and correct accepted points in the same pass.**
   *accepted*: true, corrected in a branch, with a test that fails without the fix; *accepted
   otherwise*: the fact holds but the proposed fix is not taken as written (wrong layer, too
   large, or it would undo a deliberate choice), so say what is done instead; *refused*: false,
   already corrected, or already documented, with the place where it is documented. *Accepted*
   means corrected in the same pass, never "to fix later", with the test red before and green
   after; a message that only sorts the lists is not a finished triage. Application points are
   corrected in a local branch. When an authorisation is missing, write "accepted, pending ..."
   and ask for it in the same answer.
3. **Measure every new limit against the real payload.** A bound introduced by a fix is a claim
   of its own: the threshold ships with the measurement that justifies it and with a floor
   test. The VulnCheck decompressed ceiling set to 48 MB was below the real 101 MB catalogue
   and silenced the source for a day.
4. **Respect the provenance of the vendored component.** A finding that points at
   `vendor/veille.py` is reproduced on the vendored bytes and fixed in the engine repository,
   through its branch, test, pull request and merge. Push the engine commit only on the user's
   explicit request; without it the point stays "accepted, pending authorisation". Then re-pin
   with `tools/fetch_engine.py --sha`, `--verify` and `--verify --reseau`, with a compatibility
   test that is red on the old copy and green after the re-pin. Hand-editing `vendor/veille.py`
   or `engine.json` is never a fix: `engine.verifier()` and the compatibility suite refuse a
   lock that no longer describes the bytes.
5. **Update the documents and figures touched, then replay all the checks in the same lot.** A
   fix that changes a counter, a pin or a cited line updates the documents concerned in the
   same lot, including every counter and numerical promise it touches. Replay the Windows and
   Linux suites, `ruff`, `tools/relire_tests.py` and `tools/bump_version.py --check`.
6. **Keep the trace, answer on the pull request, and carry the decisions into the handover.**
   Every external audit produces `docs/AUDIT-<date>.md`, even without a pull request: a table
   of identifiers with verdict, evidence, commit and test; the corrected premises; and what is
   still pending. Answer on the pull request in English with the three lists, then close it
   when it carried no code: a third party may not read French, and the answer is the record. A
   report PR is not a merge candidate. A PR that carries a patch is reviewed like ours (branch,
   suite, review gate) and merged only by merge commit. Carry the triage answer and the accepted
   points into `docs/HANDOVER.md` in the same words as the answer, so the next session does not
   triage them again.
7. **Scan for private data before any push.** Scan the tracked files and the Git history for
   e-mail addresses, IP addresses, user or host paths, tokens and private keys. Fixtures and
   examples use documentation values (RFC 2606 domains, loopback and reserved test addresses),
   never a real personal address. A test that needs a provider domain says why next to it.
   Record the scan and its result in the handover or the audit answer.
8. **Review Code Scanning on both repositories after every change and after every push or
   merge.** Every change (code, test, dependency or documentation) is followed by a review of
   the Code Scanning alerts of both repositories: the application at
   <https://github.com/Hormerty/SecDailyBrief/security/code-scanning> and the engine at
   <https://github.com/Hormerty/Sec_Daily_report-/security/code-scanning>. Wait for the scan of
   the commit carrying the change to finish. For every new or reopened alert, reproduce the
   finding, then correct it with a test that would fail without the fix, or record a reasoned
   dismissal; leave no alert open without a decision. Check the default branch after a push or
   merge as well, since the pull-request scan does not replace the post-merge scan: wait for
   the CodeQL analysis of the commits concerned, re-read the alerts of both repositories and
   note the result. This does not replace the review gate: the gate reads the change, code
   scanning watches what a mechanical analyser can see.
9. **Declare the audit closed only with the evidence list shown.** The closing list states what
   is corrected (commit, tests), what is refused (proof), and what remains explicitly pending
   (and why).

Two habits this came from:

- **A reported bug can hide a better one.** A third-pass report was right about a validation gap
  and mentioned « 8 collectors » in passing; the real defect was a collector missing from
  `EXTRA_SOURCE_NAMES`, so the advertised total was one short. The numbers around a finding
  deserve a probe of their own.
- **The reporter's proposed fix is an opinion.** A review that correctly saw a German glossary
  gap proposed overwriting `Sicherheitslücken` → « security flaws » and translating
  `attackieren` as « actively exploit »; the first contradicted every CERT formula already
  translated, the second would have added six score points to any attack headline. Refusing the
  fix is not refusing the fact.

## The order matters

The application vendors the engine and verifies its SHA-256, so the engine goes first. A re-pin of
an unpushed commit is impossible: `fetch_engine` reads GitHub, not the working tree.

```powershell
# 1. the engine: commit, push, note the short SHA
cd "D:\Security Code GitHub\Sec_Daily_report-"
git status --short          # must be empty
git push origin main
git rev-parse --short HEAD

# 2. the application: re-pin and verify
cd "D:\Security Code GitHub\SecDailyBrief"
.venv\Scripts\python.exe tools\fetch_engine.py --sha <sha>
.venv\Scripts\python.exe tools\fetch_engine.py --verify

# 3. both suites
.venv\Scripts\python.exe -m pytest -q
cd "D:\Security Code GitHub\Sec_Daily_report-"
"D:\Security Code GitHub\SecDailyBrief\.venv\Scripts\python.exe" -m pytest tests/test_veille.py -q
```

## An engine invariant is also tested by the application

The engine has its own suite, and the application vendors a snapshot of it. A test that
passes in `Sec_Daily_report-` does not prove that the file shipped in the archives carries
the fix: the snapshot is a commit, not a branch. When an engine change fixes an invariant
the application relies on, add a second test in `tests/test_engine_compat.py`, reading
`vendor/veille.py`:

```python
def test_chaque_source_du_moteur_a_un_poids():
    noms = {source["name"] for source in veille.RSS_SOURCES}
    assert not noms - set(veille.SOURCE_WEIGHTS)
```

Write it before the re-pin and watch it fail on the old pin. A test that is green on the
snapshot that does not contain the fix proves nothing. Then re-pin
(`fetch_engine.py --sha <commit>`, `--verify`, and compare the bytes with
`git show <commit>:veille.py` in the engine repository) and watch it pass.

`release.yml` runs the application suite in its `revue` job, on the tagged tree, before
`windows`, `linux` and `publier`: the test therefore guards the release as well as the pull
request. The engine's tests keep guarding the engine; this one guards the bytes the archives
actually embed.

The order for such a change:

1. engine: branch, test, merge; note the merge commit;
2. application: add the compatibility test, prove it red on the old pin;
3. re-pin, verify, compare the bytes with the engine commit;
4. prove it green, bump the version, and write a changelog section covering everything since
   the last tag, not only the engine change;
5. local suite, `ruff`, `--doctor`, `audit_sortie.py`; external review; annotated tag;
6. `revue` re-runs the suite on the tag, then the four archives are built, published and
   verified.

## Read the diff, as a stranger

The gate runs code. It cannot see a webhook shown in clear on a shared screen, a field saved
without validation, or a comment that no longer describes the function under it. Five such remarks
arrived from a Reddit review of `app.py` and none of them would ever fail a test.

So before the tag, read what changed since the last one, with this checklist in hand:

1. a secret that can become visible (an entry without show, a token in a log line, a value in
   config.json instead of the encrypted file);
2. a field saved without validation, where a typo fails silently three days later;
3. an inconsistency with the file's own conventions;
4. a destructive operation that does not destroy what its label promises;
5. a typo, or a comment that no longer matches the code;
6. a swallowed exception that hides a real failure.

Everything mechanisable in that list is already a test: `tests/test_relecture.py` refuses an entry
of a secret without show=, a credential in a log line, an environment variable in mixed case, an
except Exception: pass without its `noqa`, and a known typo in a comment. It runs with the suite,
so it runs on every commit and, therefore, before any tag. The six categories that remain need a
reader: not a linter, a person or an agent who has not written the lines.

Delegating that read to a fresh agent is worth the two minutes: whoever wrote the line will read
what they meant, not what is written.

## How we work

Two tracks, chosen before the first line, not after. The trigger is written here so the choice is a
rule rather than a mood.

**Heavy track**, for a new feature, a behaviour change, or a file never touched before:

1. **Analyse.** Restate the problem in one sentence, name the expected inputs and outputs, and write
   the edge cases down **as the names of the tests to come**. An edge case that is not named will
   not be tested: empty payload, null field, missing file, concurrent writer, large input.
2. **Plan.** One module per responsibility, and the data structures justified. A new dependency is
   refused unless it replaces code we would otherwise write. A three-line fix does not get a plan.
3. **Code.** Type hints, targeted exceptions. A broad `except Exception` is allowed **only at a
   boundary** (global handler, per-source collection, journalling) and must carry a `noqa` with its
   reason, which `tests/test_relecture.py` enforces. Docstrings in Google form for new public
   functions only: rewriting the existing ones is churn, not clarity.
4. **Self-review that can fail.** Break the intent once and watch a test go red. A red proof that
   stays green accuses the test, not the code. One test, one path, run alone.
5. **Commit** only when the suite is green and the red has been seen.

**Light track**, for a fix in code already understood: write the red test, fix, verify at once
(`py_compile` plus the targeted test), commit. No design note. A ritual applied to a typo produces a
bigger commit and a slower loop, not a safer one.

**Always:**

- **A test never depends on the machine.** Not on its language, its time zone, nor its locale. One
  of them asserted a French label and took the release down on an English runner. The suite runs
  under `LANG=C.UTF-8` in CI as well as under the developer's locale.
- **The three tool rules** from the section below: code never travels through a shell string, an
  anchor must be unique, verification follows the edit instead of ending the session.

## A new surface is reviewed before the commit

The pass 3 audit of 16 December 2026 found defects in code added with 1.8.54, not only in old
routines. Before a feature, or any change that adds a network destination, a persisted file, a
parser or a limit, answer these questions in the PR or commit message:

1. **Network**: which destinations, schemes and redirects? Does every HTTP call go through the
   single policy helper (`_get_publique`)? Are the validated DNS addresses pinned for the
   request? Are IPv4-mapped, NAT64, 6to4, Teredo and compatible IPv6 addresses classified by
   the IPv4 they carry? Do proxies keep working without a local DNS?
2. **Secrets**: which credentials go out, in which header? On a redirect, are all
   authentication headers stripped or the redirect refused? An `apiKey`, an `X-Api-Key` or
   another custom header is as sensitive as `Authorization`.
3. **Bounds**: is every external response read as a bounded stream, and is every limit
   justified by a measurement on a real payload with a floor test? No unbounded `.json()` or
   `.content` on an external response.
4. **Validation**: are versions, CPE values and input fields validated at every entry point
   (form, JSON file, CLI, API), not only in the UI? Is the version comparator tested on
   suffixes and pre-releases?
5. **Persistence**: is every new file in the erase registry and covered by a test? A multi-step
   write (secret then config) either restores the old state or does not report success wrongly
   after an irreversible `os.replace` or a refused directory `fsync`.
6. **Failure paths**: does an error after replacement, a redirect, an unsupported fsync, a bad
   font or a concurrent caller leave a coherent state, with a test that is red without the fix?

The lessons of the pass 3 audit, including refused and accepted-otherwise items, live in
`docs/AUDIT-2026-12-16-passe3.md`; the open security debt is at the top of `docs/HANDOVER.md`.
A future session starts from these files and `AGENTS.md`, not from model memory.

## What the December 2026 audits taught

The accepted and accepted-otherwise findings of the December audits repeat the same failure
shapes; one re-audit also showed how to read a finding that was not reproduced. Check the
shape itself, not only the six questions above.

- **A filter tested on its easy case is not a filter.** SSRF was first fixed for `127.0.0.1`
  spellings, then a public hostname resolving to loopback, then DNS rebinding and IPv6
  transitions (15 December M-2; pass 3 C-1). Test alternate encodings, transition addresses,
  every redirect hop, proxy mode and the second DNS lookup. Alert-channel host validation took
  three review rounds (`netloc`, then `hostname`, then DNS labels and length), each finding a
  malformed channel that skipped the mail fallback (1.8.35). A guard must also keep legitimate
  use working: a proxy without local DNS broke after the first SSRF fix (pass 3 M-3).
- **Never rely on a client library to protect a custom secret.** `requests` strips
  `Authorization` on an origin change, not `apiKey` (pass 3 M-1); webhook POSTs followed
  redirects (12 December S-08). A mask that only recognised long tokens let short secrets
  reach the journal, and the state token sat in `git push` arguments (1.8.47). Control
  redirects, strip every auth header or refuse the redirect, never pass a secret on a command
  line, and never log a presigned URL or a raw exception that carries it (S-02).
- **A bound is a measured claim, for time and decompressed bytes too.** An 8 MB cap rejected
  the 12.7 MB EPSS CSV (3 December follow-up); a 48 MB ceiling silenced VulnCheck whose
  catalogue was 101 MB; the pass 3 NVD ceiling was measured at 4.26 MB against 64 MiB. A
  per-read timeout does not bound a slow drip (S-01). Measure real payloads, compressed and
  decompressed, add a floor test, and bound total time as well as bytes.
- **Failure paths and rollbacks count as much as the happy path.** Corrupt alert state was
  treated as a first run and failed open (S-11, S-12); a state push after delivery could fail
  (S-13); a failed write did not restore the keyring (A15-M2), then not the tokens after a
  later config failure (pass 3 m-3); a directory fsync after `os.replace` turned a success
  into an error (pass 3 M-4). Decide what is durable before reporting success, fail closed on
  unknown state, and restore every written layer on failure.
- **A late-written list always forgets the next file.** The erase path missed SQLite
  `-wal/-shm` files (15 December m-4), then `actifs.json` (pass 3 m-1); the uninstallers did
  not know `SECDailyBrief_DATA` or portable mode (1 December); `ssvc_cache.json` was missing
  from one list (S-19). Keep one registry of persisted files and test erase/uninstall against
  everything the application can create.
- **Do not duplicate a validator.** Application and engine disagreed on perimeter validation
  (A15-M3); `smtp_host` had a validator that was never called (S-09); version parsing
  compared `9.8p1` with `9.10p1` as strings (pass 3 M-5). Share the validator or pin parity
  tests across both sides, and test the model at every entry point (form, JSON, CLI).
- **The gate itself can be the defect.** A docs test accepted `198` near `sources` (A15-L8);
  the review timestamp measured the tag time (1 December); a workflow test passed because
  another line in the same file contained `--require-hashes` (pass 3 C-2); a stray colon made
  a workflow YAML invalid during the fix; `--sha` accepted a pull-request head or a fork
  commit until ancestry was checked (1.8.47). Make the check able to fail, check every line or
  file, check what the object is (not only its name), and validate workflows with a parser or
  actionlint.
- **A blocking step before the timeout is still a missing timeout.** A write to a child that
  did not read its stdin blocked before `wait(timeout=...)` started (A15-L1); the subprocess
  wrappers had no deadline (15 December M-5); two NVD callers read and wrote the same
  timestamp without a lock (pass 3 o-2). Bound the whole operation, write off-thread or
  non-blocking, and protect shared state with a lock.
- **Tests must exercise the real path.** The first-run consent checkbox never wrote its state
  (1 December); `WEBHOOKS_HTTP` was not persisted for the scheduled run (15 December M-1);
  tests that swallowed an exception stayed green when the guard was removed (1 December
  note); the application called `check_links()`, a method the engine never exposed, until a
  compatibility test read the vendored bytes (1.8.33). Test the widget, the file and the child,
  not only leaf helpers; prove the test red by removing the guard, and assert that the
  forbidden event did not happen.
- **An absolute sentence must state its scope or say its exception.** The 17 December
  complement found documentation that sounded unconditional: "verified before every run"
  omitted direct `vendor/veille.py` use, "the secret lives there" hid the Secret Service case,
  and a manual script was presented as a gate although no workflow runs it. Name the path
  (normal launcher, packaged app, manual checklist), the condition (Windows DPAPI, Linux
  keyring, base64 fallback) and the action's real place (CI, manual, doctor). Check that the
  number announced for the doctor matches the two platforms: 12 on Windows, 13 on Linux.
- **A pinned document, a reference entry or an action plan is not proof of implementation.**
  The SOURCES.md contradiction quoted by the 17 December complement was real at the old
  engine commit `40dde560`, already fixed on the current pin `1980c338`: cvelistV5 is
  "accepted as reference data, collector not written yet", not a collected source. A plan is
  a list of claims to map onto the current tree, not a set of new findings. A link shown to
  the reader must name the pinned commit, and a documentation test keeps it there
  (`test_le_lien_sources_suit_le_moteur_epingle`).
- **A generated deliverable is tested in the form the recipient receives it.** The daily PDF
  passed tests for its `%PDF` header, its MIME part and its fallback, yet the real 42-page
  attachment of 17 December 2026 had 1 716 missing emoji occurrences drawn as empty squares,
  literal `#####` and `==` markers, 1 030 URLs and zero link annotations, no page numbers and
  items cut across pages. A green producer test does not prove the artifact is readable.
  Generate a representative real report, inspect it with an independent PDF reader, and assert
  the visible and clickable result: no NUL or replacement glyph, no leftover markup, real
  annotations, page numbers and extraction; compare its CVE and URL counts with the source.
  The same inspection found that `format_rapport = pdf` still sent the full text and HTML
  report alongside the PDF. A named format choice was exclusive at the time: assert the
  delivered MIME envelope's content types, not only that a PDF part exists, while keeping
  the text/HTML report as the explicit failure fallback. Since 1.8.55 the user can tick
  several formats; assert the exact MIME tree for each selection (Text/HTML are alternative
  bodies, PDF/JPG are attachments, and JPG always adds the clickable HTML body).
- **A guard disabled in the default configuration is not a guard.** The 17 December security
  audit found `MAX_EMAIL_BYTES` implemented but set to 0 both in the engine default and in the
  production workflow; every test of the optional path could pass while the shipped run had
  no cap. Enable the finite default (8 000 000 bytes, measured against the real 468 700-byte
  report and its 641 986-byte encoded message), keep 0 as the explicit opt-out, test the
  default and the workflow value, and fail closed rather than send a report still above the
  cap after the article-count reduction. Check the effective configuration, not only the
  code path behind a flag.
- **A finding is reproduced on the live path, and its patch must reach that path.** The
  "audit brief" of 17 December marked a documented limitation as CRITICAL and proposed
  repeating the SHA-256 check inside `engine.module()` after the existing check. Running
  `vendor/veille.py` directly never enters that function, so the patch could not change the
  alleged bypass; the normal launcher already verifies, and the docs say direct execution is
  outside the check. The same brief called `historique.charger()` dead although
  `historique.recentes()` calls it, and called a deliberate, tested corrupt-history fallback a
  contradiction. Reproduce the claimed path on the current commit, inspect the proposed
  patch's reachability, and refuse stale or unreproduced claims with the passing probe, the
  existing test and the documented decision. No new code is added for a non-defect.
- **The diagnostic is a failure path too, and its output is a contract.** The 18 December
  audit found that `--doctor` read secrets and the perimeter as if `config.json` could never
  be malformed. A truncated file escaped before every check, leaving `--doctor --json` with
  empty stdout. Keep the diagnostic alive by turning the bad read into its own failed check,
  continue the other probes, preserve machine-readable output, pass the requested data
  directory to every path helper, and write code-2 CLI validation errors to stderr instead
  of asking an operator to open a log. Test invalid input and the no-dialog modes explicitly;
  a periodic diagnostic that cannot run on the broken installation is not a safety net.
- **State derived from configuration belongs behind the same lock as its source, and must
  disappear when the source does.** Named-edition `perimetre.json` was written by
  `editions.preparer()` before the instance lock and even during a preview; removing the
  profile field left the old file active. Materialize only after acquiring the lock, make a
  preview work in a temporary copy of state, and delete the derived file when the profile
  has no perimeter. The test must check both the durable tree and the directory the child
  actually reads. A preview is a read, not an occasion to rewrite state.

## Tool discipline

Six failures produced by the tools themselves, not by the code. Each has one rule that removes it.

**1. Code never travels through a shell string.** Writing Python inside a PowerShell command mangles
quotes and backslashes before Python sees them: six corrupted edits in one afternoon. Write the
patch to a file with the editor, then run the file.

```powershell
# write .tmp/patch.py first, then:
.venv\Scripts\python.exe .tmp\patch.py
```

**2. An anchor must be unique.** `application._terminer()` appears in several tests; a replacement
aimed at one landed in another and broke the suite. If the editor answers "matched N times", do not
pick one: make the anchor longer, or include the enclosing `def test_...`.

**3. Verify right after the edit, not at the end.**

```powershell
.venv\Scripts\python.exe -c "import py_compile; py_compile.compile('src/secdailybrief/app.py', doraise=True)"
.venv\Scripts\python.exe -m pytest -q -k <the test concerned>
```

For a shell script, check a **LF copy**: `bash -n` on the Windows checkout reports a syntax error
that the CI never sees, because the line continuations end in `\r`.

```bash
wsl bash -c "tr -d '\r' < build/build.sh > /tmp/b.sh && bash -n /tmp/b.sh"
```

**4. A red proof that stays green means the test is wrong.** Two paths that both feed the same
assertion hide each other: removing one leaves the other doing the work. One test, one path, run
alone with `-k`. If the defect comes back and the test stays green, the test proves nothing.

**5. Small verified commits beat one big one.** A session that runs out of room must be able to stop
on a green state and a written handover, not mid-edit.

**6. These rules belong in the repository.** A conversation is not a checklist: the next session
rediscovers the same traps otherwise.

## A test must fail when the intent breaks

A test that asserts the value the code currently produces protects the code, including its defects.
This one did:

```python
assert "<Duration>P1D</Duration>" in xml      # it required the bound that killed the task
```

It stayed green while the Windows alert task stopped after one day. The corrected test asserts the
property that matters, `assert "<Duration>" not in xml`, and the reason is in its docstring.

So the rule is not "write a test", it is: **break the intent once and watch the test fail**. Revert
the fix in a scratch copy, run the suite, require a red line. A test that stays green when the
behaviour it describes is removed is a comment with a syntax.

Two habits follow:

- assert the **property**, not the output. `assert "<Duration>" not in xml` survives a change of
  interval, version or order; `assert "<Duration>P1D</Duration>" in xml` does not.
- when a literal is unavoidable, derive it from an exported constant (`schedule.HEURES_ALERTE`)
  rather than retyping it. A retyped value drifts silently.

`tools/relire_tests.py` lists the assertions that still copy a value or a sentence from the source.
It is a triage report, not a verdict: an environment variable name, an XML element name or a footer
belong to the contract and appear on both sides legitimately. With
`--exceptions tools/relire_tests.exceptions.tsv` it becomes a CI ratchet: the versioned list
freezes the cases classified once, only a **new** literal fails the run, and an exception whose
case has disappeared is reported so it can be removed.

## The gate

```powershell
cd "D:\Security Code GitHub\SecDailyBrief"
$env:PYTHONPATH = "D:\Security Code GitHub\Sec_Daily_report-"
.venv\Scripts\python.exe tools\audit_sortie.py            # journal, documentation, dead sources
.venv\Scripts\python.exe tools\audit_sortie.py --reseau   # plus every feed
```

This is a manual checklist step: no workflow calls `audit_sortie.py`, so its exit code must be
read by hand before publishing.

It answers three questions no test asks:

| Question | Why it exists |
|---|---|
| Does an error repeat in the seven-day journal? | 83 traces of a certificate failure had accumulated unnoticed |
| Does `SOURCES.md` still describe the code? | it claimed EUVD was refused while `collect_euvd` runs |
| Has a source stopped producing? | 01net kept 0 of 30 items and nothing said so |

Exit code 1 means something must be read before publishing, not necessarily something broken: an
error whose last occurrence predates its fix is history, an error whose last occurrence is today is
a defect.

## What cannot be automated, and is therefore read by hand

- **A preview.** Run the engine and open the HTML. Numbers that look wrong are found by looking,
  not by asserting.
- **The changelog.** Read the `Unreleased` section as a user would: does each line say what
  changed for them, not what file was touched?
- **The four archives**, after publication: `SHA256SUMS` matches. Since 1.8.31 the release
  workflow starts **each** archive's binary on the pipe and plays its `--doctor` on an **empty data
  directory** - where the engine check must pass even though the configuration one fails - before
  publishing (see `docs/TESTS.md`, section « The published archives »), so an archive that cannot
  start fails the build instead of the download. What stays manual is `--doctor` on a real
  desktop, with a real configuration.

## Dependencies

The tests, release and CodeQL workflows install two hashed locks: `requirements-pip.lock` pins
`pip` itself, then `requirements-ci.lock` pins the runtime, test and build dependencies. Both
are installed with `--require-hashes`, so the tests and the four archives are built from exactly
the reviewed artifacts. `codeql.yml` installs the same two locks and builds nothing.
`requirements-ci.in` is the entry (runtime, dev, setuptools and wheel). When a dependency moves,
regenerate the lock from the pinned Python:

```bash
uv pip compile requirements-ci.in --python-version 3.12 --generate-hashes --universal \
    --output-file requirements-ci.lock
```

and review the diff: a lock change is code. `pyinstaller` stays pinned in both
`requirements-dev.txt` and the `dev` extra.

## After the tag

The version comes from `tools/bump_version.py patch`: only the last digit moves, whatever the
change (README, section Versioning). Never write the tag by hand: `tools/etiqueter.py` records
the review in the annotation, and the workflow refuses a tag without one (see above).

The exceptions on record are 1.8.0 (the structure lot) and 1.8.21 (the scheduled-task migration),
each on the owner's explicit instruction: the rule stays in force, and a version that is not the
next patch bump needs the same instruction written in the release commit, not a habit.

```powershell
python tools/etiqueter.py vX.Y.Z --arbre <arbre relu> --relu-sur <sha relu> --relecteur "<qui>" --verdict aller
git push origin vX.Y.Z
```

Then watch the run - `revue`, `windows`, `linux`, `publier` - and verify the four archives as
usual. Verify the build provenance of each asset as well:
`gh attestation verify SecDailyBrief-<version>-win64.zip --repo Hormerty/SecDailyBrief`
(and the other three, plus `SHA256SUMS`). `SHA256SUMS` catches corruption; the attestation
binds the bytes to this workflow and this commit. A version is published once. If a tag is moved after publication, the release turns into a
draft; do not republish that number: bump with `tools/bump_version.py patch`, tag the next
number, and delete the stale draft (bouton *Delete release* dans l'interface GitHub, ou `DELETE /repos/Hormerty/SecDailyBrief/releases/<id>` avec le jeton). The release job refuses
a version that is already published; it only completes a draft.
