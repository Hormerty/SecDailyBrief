# Security policy

## Reporting a vulnerability

Please do not open a public issue for a security problem. Use GitHub's private reporting
channel: **Security** tab of this repository, then **Report a vulnerability**. It opens a
private advisory visible only to the maintainer.

Include what you can: affected version (shown in the About window), steps to reproduce, and
the impact you expect. You will get an answer before any public disclosure.

## Supported versions

Only the latest published patch is supported. Fixes go to the next patch number; a published
version is never rebuilt or republished.

## What the program does with your data

The application reads public feeds and sends an e-mail. It has no account, no server and no
telemetry. Settings stay in the data folder (`%APPDATA%\SecDailyBrief`,
`~/.local/share/SecDailyBrief`, or the folder named by `SECDailyBrief_DATA`). Secrets are
protected with DPAPI on Windows. On Linux, when the session has a desktop keyring (Secret
Service), the secret is placed there and the file holds only a marker; without a keyring, the
file holds base64 of the clear text, protected only by your account's permissions (0600).
`--doctor` says which case you have, and `docs/PROTECTION.md` states the threat model and its
limits.

In portable mode the data folder travels with the executable, but DPAPI and the keyring stay
bound to the account: the password, webhooks and API keys may have to be entered again on the
machine that opens the stick.
