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
telemetry. Settings and the secret stay in the data folder
(`%APPDATA%\SecDailyBrief`, `~/.local/share/SecDailyBrief`, or the folder named by
`SECDailyBrief_DATA`). Windows encrypts the secret with DPAPI; Linux keeps it in the desktop
keyring when the session has one, and otherwise writes base64 of the clear text in a file only
your account can read (0600) — `--doctor` says which of the two you have, and
`docs/PROTECTION.md` states the threat model and its limits.
