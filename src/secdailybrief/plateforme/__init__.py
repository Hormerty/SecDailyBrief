"""Ce qui diffère d'un système à l'autre, derrière une interface unique.

Cinq capacités seulement : **chiffrer un secret** localement, **l'oublier** quand il vit
ailleurs que dans le fichier (trousseau du bureau), **verrouiller l'instance** pour que deux
exécutions ne se superposent pas, **verrouiller un fichier** d'écriture partagée, et **savoir où
écrire** les données. Le reste du code appelle ces fonctions sans savoir sur quoi il tourne.

Les modules de l'application gardent leur API — `secrets.proteger`, `lock.instance_unique`,
`paths.dossier_donnees` — et délèguent ici. Un port vers une nouvelle plateforme consiste donc
à écrire un fichier de plus, pas à toucher aux appelants.
"""
from __future__ import annotations

import sys

if sys.platform == "win32":
    from . import windows as impl
else:                                   # Linux, et par extension macOS
    from . import linux as impl

nom = impl.NOM
chiffrer = impl.chiffrer
dechiffrer = impl.dechiffrer
oublier_secret = impl.oublier_secret
verrou_fichier = impl.verrou_fichier
verrou_instance = impl.verrou_instance
dossier_donnees = impl.dossier_donnees
dans_wsl = impl.dans_wsl
linger_actif = impl.linger_actif

__all__ = ["nom", "chiffrer", "dechiffrer", "oublier_secret", "verrou_fichier",
           "verrou_instance", "dossier_donnees", "dans_wsl", "linger_actif"]
