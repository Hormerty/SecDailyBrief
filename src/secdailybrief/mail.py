"""Envoi d'un message de test, avec exactement les paramètres que le moteur utilisera.

Le test sert à une chose : distinguer tout de suite une adresse fausse, un mot de passe de
compte au lieu d'un mot de passe d'application, ou un port bloqué - plutôt que de le
découvrir le lendemain à 06:00, dans un journal que personne ne lit.
"""
from __future__ import annotations

import smtplib
import ssl
from email import policy
from email.message import EmailMessage
from email.utils import formatdate, make_msgid

SUJET = "SecDailyBrief · test"
CORPS = (
    "Ceci est un message de test envoyé par SecDailyBrief.\n\n"
    "Si vous le recevez, votre configuration est correcte : le rapport quotidien "
    "arrivera à cette adresse.\n"
)


def _message(expediteur: str, destinataire: str) -> EmailMessage:
    """Message conforme : sujet encode, Date et Message-ID, corps en UTF-8.

    Un sujet contenant un caractere non ASCII envoye tel quel n'est pas un en-tete RFC 5322 valide ;
    `EmailMessage` l'encode en RFC 2047. Date et Message-ID manquaient aussi, ce qui rend
    le message suspect pour certains serveurs.
    """
    message = EmailMessage()
    message["From"] = expediteur
    message["To"] = destinataire
    message["Subject"] = SUJET
    message["Date"] = formatdate(localtime=True)
    message["Message-ID"] = make_msgid()
    message.set_content(CORPS)
    return message


def port_effectif(config: dict) -> int:
    if config.get("smtp_port"):
        return int(config["smtp_port"])
    return 587 if (config.get("smtp_security") or "ssl").lower() == "starttls" else 465


def _ouvrir(config: dict, mot_de_passe: str):
    """Ouvre une session SMTP authentifiée. À utiliser avec `with` (quit à la sortie)."""
    expediteur = str(config.get("email_user") or "").strip()
    if not expediteur:
        raise ValueError("adresse d'envoi manquante")

    hote = config.get("smtp_host") or "smtp.gmail.com"
    port = port_effectif(config)
    securite = (config.get("smtp_security") or "ssl").lower()
    contexte = ssl.create_default_context()

    if securite == "starttls":
        serveur = smtplib.SMTP(hote, port, timeout=20)
        try:
            serveur.starttls(context=contexte)
            serveur.login(expediteur, mot_de_passe)
        except Exception:               # noqa: BLE001 - on ferme puis on laisse remonter
            serveur.close()
            raise
        return serveur
    serveur = smtplib.SMTP_SSL(hote, port, timeout=20, context=contexte)
    try:
        serveur.login(expediteur, mot_de_passe)
    except Exception:                   # noqa: BLE001 - on ferme puis on laisse remonter
        serveur.close()
        raise
    return serveur


def verifier_connexion(config: dict, mot_de_passe: str) -> None:
    """Connexion et authentification seulement - aucun message n'est envoyé.

    C'est ce que le diagnostic utilise : vérifier les identifiants ne doit pas remplir la
    boîte de l'utilisateur d'un message de plus.
    """
    with _ouvrir(config, mot_de_passe) as _serveur:
        pass


def tester_envoi(config: dict, mot_de_passe: str) -> None:
    """Envoie un message réel ; laisse remonter l'exception SMTP en cas d'échec."""
    expediteur = str(config.get("email_user") or "").strip()
    destinataire = str(config.get("recipient_email") or expediteur).strip()
    if not expediteur or not destinataire:
        raise ValueError("adresse d'envoi ou de réception manquante")
    # Les en-têtes sont construits par `_message`, mais l'adresse entre dans l'enveloppe SMTP
    # et dans le `From` : un retour a la ligne y injecterait un en-tete (Bcc, Subject). Le
    # moteur refuse deja ce cas de son cote.
    for adresse in (expediteur, destinataire):
        if "\r" in adresse or "\n" in adresse:
            raise ValueError("adresse contenant un retour à la ligne")

    message = _message(expediteur, destinataire).as_bytes(policy=policy.SMTP)

    with _ouvrir(config, mot_de_passe) as serveur:
        serveur.sendmail(expediteur, [destinataire], message)
