"""Sonde de l'audit sécurité du 17 décembre 2026 sur le moteur réellement vendorisé."""
from __future__ import annotations

from secdailybrief import engine


def test_le_moteur_vendorise_active_le_plafond_email_par_defaut():
    veille = engine.module()

    assert veille.MAX_EMAIL_BYTES == 8_000_000
    assert veille._rapport_email_trop_lourd(8_000_001, 0) is True
    assert veille._rapport_email_trop_lourd(8_000_000, 0) is False
