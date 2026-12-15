"""Le webhook http : détection d'un canal actif en clair, sans afficher son URL."""
from __future__ import annotations

from types import SimpleNamespace

from secdailybrief.assistant import AssistantMixin


def _var(valeur):
    return SimpleNamespace(get=lambda: valeur)


def test_un_webhook_http_actif_est_signale():
    actif = SimpleNamespace(var_slack_on=_var(True), var_slack=_var("http://x/h"),
                            var_discord_on=_var(False), var_discord=_var(""))
    assert AssistantMixin._webhooks_en_clair(actif)


def test_un_webhook_https_ou_inactif_n_est_pas_signale():
    https = SimpleNamespace(var_slack_on=_var(True), var_slack=_var("https://h/x"),
                            var_discord_on=_var(False), var_discord=_var(""))
    assert not AssistantMixin._webhooks_en_clair(https)
    inactif = SimpleNamespace(var_slack_on=_var(False), var_slack=_var("http://x/h"),
                              var_discord_on=_var(True), var_discord=_var("https://d/x"))
    assert not AssistantMixin._webhooks_en_clair(inactif)
