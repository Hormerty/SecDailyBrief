# Protecting the two repositories

What the rules can and cannot do here, measured on 30 November 2026, and the exact settings to
apply. The short version: **the protection is worth having against everyone but us.** The owner
and the automation are the same GitHub account, and that account bypasses rulesets.

## What is true today

Applied on 30 November 2026 and verified the same evening.

| | `SecDailyBrief` | `Sec_Daily_report-` |
|---|---|---|
| Ruleset on `main` | `main protegee`, **active**: deletion, non fast forward, pull request, required checks (`pytest (windows-latest)`, `pytest (ubuntu-22.04)`, `analyser`) | `main protegee`, **active**: same rules, checks `controles` and `analyser` |
| Ruleset on version tags | `tags de version protegees`, **active** on `refs/tags/v*`: deletion and non fast forward | same |
| Bypass list | Repository admin | Repository admin |
| Does it stop a third party | yes: no other actor can push, force-push, delete or move | yes |
| Does it stop us | **no**: we are the administrators, and GitHub says so | same |
| Can the automation change the rules | **no**: the token is refused (403) when it tries to create a ruleset | same |

The verification used a scratch tag: its deletion printed `Bypassed rule violations for
refs/tags/v0.0.0-test-ruleset: Cannot delete this tag` and then succeeded. That message is the
proof that the rule is live and that we are the ones bypassing it.

Two conclusions, both useful:

1. **The token cannot weaken its own guardrails.** It can push and merge, not edit rules. That is
   the separation that matters for a mistake or a stolen token.
2. **The account bypasses the rules.** GitHub sees one actor: the owner. The owner and the agent
   are indistinguishable, so a rule cannot be enforced against the agent and not against the
   owner. Direct pushes by either are recorded as ruleset bypasses, which is a log, not a lock.

If the goal ever becomes "the agent must not be able to push to `main`", the only mechanism is a
**separate identity** for the agent: a GitHub App or a bot account with write access, whose token
is not an administrator. Ask for that before promising the stricter rule.

## The two rulesets, as applied

They were imported on 30 November 2026 through Settings → Rules → New ruleset → Import (the
automation's token is refused with a 403). Both use **Repository admin** in the bypass list, so
the two of us keep working as we do, and everything else is refused.

### `main` protected, in both repositories

```json
{
  "name": "main protegee",
  "target": "branch",
  "enforcement": "active",
  "conditions": {"ref_name": {"include": ["~DEFAULT_BRANCH"], "exclude": []}},
  "bypass_actors": [
    {"actor_id": 5, "actor_type": "RepositoryRole", "bypass_mode": "always"}
  ],
  "rules": [
    {"type": "deletion"},
    {"type": "non_fast_forward"},
    {"type": "pull_request", "parameters": {"required_approving_review_count": 0,
     "dismiss_stale_reviews_on_push": false, "require_code_owner_review": false,
     "require_last_push_approval": false, "required_review_thread_resolution": false}},
    {"type": "required_status_checks", "parameters": {
      "strict_required_status_checks_policy": false,
      "required_status_checks": [
        {"context": "pytest (windows-latest)"},
        {"context": "pytest (ubuntu-22.04)"},
        {"context": "analyser"}
      ]}}
  ]
}
```

For the engine, replace the three contexts by `controles` and `analyser`: the jobs are named
`controles` (`verifier.yml`) and `analyser` (`codeql.yml`).

`required_approving_review_count` is **0** on purpose: on a personal repository nobody can
approve their own pull request, and requiring an approval would make every PR unmergeable. The
checks are what the rule enforces; the review is what the release gate enforces.

### Version tags protected, in both repositories

```json
{
  "name": "tags de version protegees",
  "target": "tag",
  "enforcement": "active",
  "conditions": {"ref_name": {"include": ["refs/tags/v*"], "exclude": []}},
  "bypass_actors": [
    {"actor_id": 5, "actor_type": "RepositoryRole", "bypass_mode": "always"}
  ],
  "rules": [
    {"type": "deletion"},
    {"type": "non_fast_forward"}
  ]
}
```

This is the one that protects a **release**: a tag can no longer be moved or deleted by anyone
but us, and a published number stays where it was published. We keep the right to delete an
unpublished tag - it happened twice - and every such deletion is logged as a bypass.

## Verifying it, without touching `main`

1. `GET /repos/{owner}/{repo}/rules/branches/main` must list the ruleset and its rules.
2. Create a scratch tag, try to delete it: the deletion succeeds **and prints `Bypassed rule
   violations`** - proof the rule is active and that we are the ones bypassing it. Delete the
   scratch tag for good.
3. The next direct push to `main` prints the same message. A push that prints nothing means the
   ruleset does not cover the branch.

## What protects the password, by platform

`secrets.proteger` delegates to the platform, and the three cases are not equivalent:

- **Windows** - DPAPI, tied to the account: the file holds a blob only that account can read.
- **Linux with a desktop keyring** (Secret Service, `secret-tool`): the secret lives in the
  keyring, and the file keeps the marker `secret-service`.
- **Linux without a keyring** - container, server, no desktop session: the file holds the secret in
  base64, **in clear**, mode 0600. The journal logs a warning on every save, and the window opened
  by the **Diagnostic** button (`Application._ouvrir_diagnostic`, `app.py`) reports it as an
  *avertissement* - `doctor.AVERTISSEMENT`, shown as `[!]` - never as a success, and names the
  missing `libsecret-tools` package when `secret-tool` is absent -
  `tests/test_doctor.py::test_secret_sans_trousseau_est_annonce_non_chiffre` and
  `tests/test_doctor.py::test_un_fichier_en_0600_reste_un_avertissement` freeze that wording and
  that status.

A consent dialog was refused (issue #92): there is nothing to consent to - a user cannot conjure a
keyring on a machine that has none - and refusing to store the secret would break the
installations the Linux build exists for. What matters is that the state is named where the user
looks for it, which is the diagnostic, not a box at start-up.

## What the journal shows, and what it hides

The parent masks every line the engine writes before it reaches journal.log: the SMTP password,
the webhook URLs, the Telegram token and the API keys are replaced by *** when they are four
characters or longer; a shorter secret makes the whole line `[ligne masquee : secret court]`
(since 1.8.47). The engine itself never writes the URL of a webhook (a failed request is reduced
to a fixed reason by _raison_courte), and the child process does not open the journal at all.

The masking is a substring substitution, and that is its limit: a secret that an exception has
transformed (percent-encoded, truncated, split across lines) can escape the replacement. That is
why the engine turns network exceptions into fixed phrases instead of forwarding their text, and
why the drain is the only writer.

## What this does not protect

- The **release**. A tag pushed too early is refused by the `release` workflow, not by a ruleset;
  that is the job of `tools/verifier_revue.py`.
- **The compiled copy in the bundle.** PyInstaller is given the engine twice on purpose: as data
  (`--add-data`), which is what `engine.module()` verifies and executes, and as a hidden import
  (`--hidden-import veille`), which is how the build discovers the engine's own dependencies.
  The second copy is compiled into the PYZ and no hash covers it. It is inert as long as nothing
  imports `veille` before `engine.module()`: the loader refuses that case in a frozen binary, and
  after loading, `sys.modules["veille"]` is the verified module. Removing the hidden import would
  drop `feedparser`, `requests` and the rest from the archive; the guard, not the packaging, is
  what keeps the promise. The property is therefore **impossible to substitute**, not **verified
  before use**: nothing in the bundle hashes the compiled copy, so nothing claims it was checked -
  the point is that it cannot be reached before the verified module is registered.

**Portable mode.** With `portable.flag` beside the executable, the data directory travels with the
program. The permissions do not travel with it: on a FAT or exFAT key there is no POSIX mode, so
`data/` is readable by anyone who mounts the key. What still protects the password is the storage
itself - DPAPI on Windows, the desktop keyring or a base64 file in 0600 on Linux - and of those,
only the keyring keeps the secret out of the file. The DPAPI blob does not open on another account
or another machine; the base64 file is readable as it is. This is a property of the medium, not a
setting the program can change.
- **The run itself.** The pipe keeps the secrets out of the environment the parent builds for the
  child, and 1.8.43 removes them from the child's own environment as soon as the engine module is
  loaded: `/proc/<pid>/environ` and `ps e` no longer show them. They stay in the engine's memory
  (`SECRETS_RECUS`) for the three to six minutes of a run, so a dump taken during the run would
  still see them; the engine spawns no process, and the alert process is short-lived.
- **Us.** The owner and the agent share an account; nothing on GitHub can tell us apart.
