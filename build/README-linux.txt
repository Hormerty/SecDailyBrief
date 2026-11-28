SecDailyBrief 1.7.8
===================

A daily cyber-security brief by e-mail, composed from public sources and adapted to your
stack. No account, no telemetry.

This program does not monitor your computer. It reads none of your documents, captures
nothing and transmits nothing to its author. It downloads information from public feeds,
summarises it, then sends the result to the address you chose, through your own mail server.
Your settings stay on this machine and are erased with one click.

The program does not run continuously: it wakes up, works for one to two minutes, then
stops.


GETTING STARTED
---------------

1. Unpack the archive where you like, then start the program from a terminal:

      ./SecDailyBrief

   A file manager needs the executable bit first: the archive does not always keep it, so
   `chmod +x SecDailyBrief` once is enough.

2. The wizard asks for the language, then your sending address.

3. For Gmail, you need an app password, not your usual password:
   https://myaccount.google.com/apppasswords
   That page only exists if two-step verification is enabled on your account.

4. The "Test sending" button checks the configuration before saving it.

5. At the end, a systemd user timer is created for the time you chose (06:00 by default).
   It runs while you are logged in; on a machine that should send without you,
   `loginctl enable-linger "$USER"` keeps the timer alive after logout.

The window needs a session with a display. Without one, the same work is available from the
command line:

      ./SecDailyBrief --run        run the brief and send it
      ./SecDailyBrief --preview    write the report without sending it
      ./SecDailyBrief --alerte     send an immediate alert if something major appeared
      ./SecDailyBrief --doctor     print the diagnostic; exit code 1 means a failed check


WHERE MY DATA LIVES
-------------------

In ~/.local/share/SecDailyBrief, or in $XDG_DATA_HOME/SecDailyBrief when that variable is set:

   config.json       your settings (addresses, time, time zone)
   perimetre.json    the countries and products you watch
   secret.dpapi      the password and the webhook addresses
   journal.log       the log of every run
   historique.json   the latest runs, summarised (seven days on screen)
   seen.json, stats.db, ...   the engine's state

The name secret.dpapi is the same on both systems, the content is not. On Windows the system
encrypts it. On Linux the application keeps the secret in your desktop keyring (Secret
Service) when the session has one, and leaves only a marker in this file. Without a keyring -
a server, a container, a session that has none - there is nothing to encrypt with: the file
then holds base64, not ciphertext, and its only protection is that you alone can read it
(mode 0600), and root. `--doctor` says which of the two you have.

The "Delete all my data" button in the panel erases the whole set with one click.


PORTABLE MODE
-------------

The archive whose name contains "portable" contains a file named "portable.flag". As long as
it is there, the data lives in a "data" folder next to the executable rather than in your
home directory: the program and your settings travel together on a USB stick.

Deleting "portable.flag" is enough to return to the normal mode: the existing data, however,
stays where it was written.


UNINSTALLING
------------

Run ./uninstall.sh. It disables and removes the systemd units, then prints the two folders
that hold your data and the command that erases them. You can then delete this folder.


IF SOMETHING GOES WRONG
-----------------------

The "Diagnostic" button in the panel, or `--doctor` in a terminal, produces a report: eleven
checks (engine, dependencies, TLS certificates, data folder, settings, password, time zone,
network, SMTP, scheduled task, perimeter file). Paste it into your support request; it saves
a lot of back and forth.

The full log can also be read in the panel, through the "Log" button, or in journal.log.


IF THE PROGRAM REFUSES TO START
-------------------------------

The release notes give the oldest glibc this binary accepts, because a binary built on a
newer system refuses to run on an older one. If the message names a GLIBC_2.x version, your
distribution is older than that: use a newer one, or run the program from a virtual
environment where the sources are available.


LICENCE
-------

MIT: see LICENSE. Software provided without warranty.

Developed by Hormerty · © 2026
