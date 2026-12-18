"""Compatibilité de l'application avec le collecteur Orca du moteur épinglé."""


def test_le_moteur_epingle_expose_le_collecteur_et_la_section_orca():
    from secdailybrief import engine

    module = engine.module()
    for nom in ("SOURCE_ORCA", "AI_AGENTS", "collecter_orca", "_orca_article"):
        assert hasattr(module, nom), nom
    assert module.SOURCE_ORCA == "Orca AI Incident Archive"
    assert callable(module.collecter_orca)
    article = module._orca_article({
        "id": "2026-12-18-demo", "date": "2026-12-18", "kind": "incident",
        "confidence": "A", "disputed": False, "ai_involvement": "confirmed",
        "severity": "high", "real_harm": True, "title": "Demo", "summary": "Resume",
        "path": "incidents/2026-12/2026-12-18-demo.md",
        "sources": [{"label": "Source", "url": "https://example.org/x"}],
    }, "a" * 40, "2026-12-16")
    assert article is not None and article.source == module.SOURCE_ORCA
    assert article.orca["confidence"] == "A"
    assert article.score == 0 and article.severity == ""
