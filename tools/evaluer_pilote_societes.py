"""Mesure les mots-clés du pilote de sociétés cotées sur les titres déjà collectés.

Lecture seule : le script ne modifie ni la base ni le catalogue. La recherche reprend la
frontière de mot du moteur (`\\b...\\b`, insensible à la casse). Un titre est compté une fois
par mot-clé. Les mots déjà présents dans le catalogue produits sont signalés à part.
"""
from __future__ import annotations

import argparse
import json
import re
import sqlite3
from pathlib import Path

from secdailybrief import suggestions_stack


def evaluer(base: Path, pilote: Path) -> dict:
    donnees = json.loads(pilote.read_text(encoding="utf-8"))
    societes = donnees["societes"]
    with sqlite3.connect(f"file:{base}?mode=ro", uri=True) as conn:
        lignes = conn.execute("SELECT titre, vu_le FROM articles").fetchall()
    titres = sorted({str(t or "") for t, _ in lignes})
    dates = sorted(str(d or "")[:10] for _, d in lignes if d)
    connus = {mot.casefold() for mots in suggestions_stack.CATALOGUE.values() for mot in mots}
    resultats = []
    for societe in societes:
        details = {}
        for mot in societe["mots_cles"]:
            motif = re.compile(r"\b(?:" + re.escape(mot) + r")\b", re.IGNORECASE)
            details[mot] = {
                "deja_dans_catalogue": mot.casefold() in connus,
                "titres": sum(1 for titre in titres if motif.search(titre)),
            }
        nouveaux = {mot: d["titres"] for mot, d in details.items()
                    if not d["deja_dans_catalogue"]}
        resultats.append({
            "nom": societe["nom"], "pays": societe["pays"], "mots_cles": details,
            "nouveaux_mots_cles": len(nouveaux),
            "nouveaux_avec_hit": sum(1 for n in nouveaux.values() if n),
            "nouveaux_hits": sum(nouveaux.values()),
        })
    return {
        "base": str(base), "pilote": str(pilote), "societes": len(societes),
        "corpus_titres_bruts": len(lignes), "corpus_titres_distincts": len(titres),
        "date_min": dates[0] if dates else None, "date_max": dates[-1] if dates else None,
        "mots_cles": sum(len(s["mots_cles"]) for s in societes),
        "mots_cles_distincts": len({m.casefold() for s in societes for m in s["mots_cles"]}),
        "deja_dans_catalogue": sum(1 for s in societes for m in s["mots_cles"]
                                   if m.casefold() in connus),
        "resultats": resultats,
    }


def main() -> int:
    racine = Path(__file__).resolve().parents[1]
    parseur = argparse.ArgumentParser()
    parseur.add_argument("--base", type=Path, required=True, help="stats.db de SecDailyBrief")
    parseur.add_argument("--pilote", type=Path,
                         default=racine / "docs" / "pilote-societes-cotees.json")
    parseur.add_argument("--sortie", type=Path)
    args = parseur.parse_args()
    resultat = evaluer(args.base, args.pilote)
    texte = json.dumps(resultat, ensure_ascii=False, indent=2) + "\n"
    if args.sortie:
        args.sortie.write_text(texte, encoding="utf-8")
    else:
        print(texte, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
