SecDailyBrief 1.8.55
====================

A daily cyber-security brief by e-mail, composed from public sources and adapted to your
stack. No account, no telemetry.

This program does not monitor your computer. It reads none of your documents, captures
nothing and transmits nothing to its author. It downloads information from public feeds,
summarises it, then sends the result to the address you chose, through your own mail server.
Your settings stay on this machine and are erased with one click.

The program does not run continuously: it wakes up, works for three to six minutes, then
stops.


GETTING STARTED
---------------

1. Unpack the archive where you like, enter the folder it creates, then start the program
   from a terminal:

      tar -xzf SecDailyBrief-*-linux-x86_64.tar.gz
      cd SecDailyBrief
      ./SecDailyBrief

   The archive keeps the executable bit, so there is nothing to chmod.

2. The wizard asks for the language, then your sending address.

3. For Gmail, you need an app password, not your usual password:
   https://myaccount.google.com/apppasswords
   That page only exists if two-step verification is enabled on your account.

4. The "Test sending" button checks the configuration before saving it.

5. At the end, a systemd user timer is created for the time you chose (06:00 by default). That
   hour is the local time of this computer; the time zone only decides which day the engine
   treats a report as covering.
   It runs while you are logged in; on a machine that should send without you,
   `loginctl enable-linger "$USER"` keeps the timer alive after logout.

The window needs a session with a display, and so does the first configuration: the wizard is
what writes the settings, the secret file and the systemd timer. Run it once from the desktop,
or through `ssh -X` from a machine that has one; a server that never has a graphical session
cannot be configured from this package alone.

Once the configuration exists, the four commands below work with or without a display, over
ssh included:

      ./SecDailyBrief --run        run the brief and send it
      ./SecDailyBrief --preview    write the report without sending it
      ./SecDailyBrief --alerte     send an immediate alert if something major appeared
      ./SecDailyBrief --doctor     print the diagnostic; exit code 1 means a failed check


WHERE MY DATA LIVES
-------------------

In ~/.local/share/SecDailyBrief, or in $XDG_DATA_HOME/SecDailyBrief when that variable is set,
or in the folder named by the SECDailyBrief_DATA variable, or in "data" next to the executable
in portable mode:

   config.json       your settings (addresses, time, time zone)
   perimetre.json    the countries and products you watch
   secret.dpapi      the mail password, the webhook addresses and the API keys
   journal.log       the log of every run
   historique.json   the latest runs, summarised (seven days on screen)
   seen.json, stats.db, ...   the engine's state

The name secret.dpapi is the same on both systems, the content is not. On Windows the system
encrypts it. On Linux the application keeps the secret in your desktop keyring (Secret
Service) when the session has one, and leaves only a marker in this file. Without a keyring -
a server, a container, a session that has none - there is nothing to encrypt with: the file
then holds base64, not ciphertext, and its only protection is that you alone can read it
(mode 0600), and root. `--doctor` says which of the two you have.

The "Delete all my data" button in the panel erases the settings and the run state the program
wrote, and removes the scheduled timers.


PORTABLE MODE
-------------

The archive whose name contains "portable" contains a file named "portable.flag". As long as
it is there, the data lives in a "data" folder next to the executable rather than in your
home directory: the program and your settings travel together on a USB stick.

The secrets follow other rules. On Windows the system encrypts the secret file with DPAPI, and
on Linux with a desktop keyring the file holds only a marker: in both cases it is bound to the
account that wrote it, and the password, webhook addresses and API keys must be entered again on
the machine that will use the stick.

On Linux without a keyring there is nothing to bind it to. The file then holds base64 of the
clear text, it travels with the folder, and anyone who picks up the stick can read it: treat it
as a password in its own right, and run `--doctor` on the machine that receives it.

Deleting "portable.flag" is enough to return to the normal mode: the existing data, however,
stays where it was written.


UNINSTALLING
------------

Run ./uninstall.sh. It disables and removes the systemd units, clears the keyring entry when
your password lives in the desktop keyring, then prints every data folder it can find - the one
named by SECDailyBrief_DATA, the "data" folder next to the executable in portable mode, and the
default profile folder - with the command that erases them. You can then delete this folder.


IF SOMETHING GOES WRONG
-----------------------

The "Diagnostic" button in the panel, or `--doctor` in a terminal, produces a report: twelve
checks (engine, engine import, TLS certificates, data folder, settings, API keys, password,
VulnCheck, time zone, network, SMTP, scheduled task), plus a thirteenth on Linux for the systemd
session. Paste it into your support request; it saves a lot of back and forth.

The full log can also be read in the panel, through the "Log" button, or in journal.log.


IF THE PROGRAM REFUSES TO START
-------------------------------

The binary is built against glibc 2.35 (Ubuntu 22.04), the oldest this project supports: a
binary built on a newer system refuses to run on an older one, so a distribution that ships an
older glibc cannot run it. If the message names a GLIBC_2.x version, that is the case: use a
newer distribution, or run the program from a virtual environment where the sources are
available.


LICENCE
-------

Apache License 2.0: see LICENSE and NOTICE. Software provided without warranty.

Developed by Hormerty · © 2026
