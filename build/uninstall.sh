#!/usr/bin/env bash
# Retire SecDailyBrief de cette machine : les tâches planifiées, leurs unités systemd, ses données.
# Le dossier de l'application n'est pas effacé : l'utilisateur décide de ce qu'il supprime.
set -u

NOM="SecDailyBrief"
UNITES="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"
# Les donnees ne vivent pas toujours dans ~/.local/share : la variable SECDailyBrief_DATA
# choisie par l'utilisateur (lue par les unites systemd) et le mode portable (dossier data/ a
# cote de l'executable) designent d'autres emplacements. Le script les propose tous : sinon un
# utilisateur portable voyait un dossier qui n'existe pas, et le sien restait en place.
ICI="$(cd "$(dirname "$0")" 2>/dev/null && pwd)"
PORTABLE=""
if [ -n "$ICI" ]; then
    PORTABLE="$ICI/data"
fi

echo "== Tâche planifiée =="
if command -v systemctl >/dev/null 2>&1; then
    for unite in "$NOM" "$NOM-Alerte"; do
        systemctl --user disable --now "$unite.timer" 2>/dev/null && echo "  $unite.timer désactivé"
        rm -f "$UNITES/$unite.timer" "$UNITES/$unite.service"
    done
    systemctl --user daemon-reload 2>/dev/null || true
else
    echo "  systemctl absent : rien à retirer"
fi

echo "== Données =="
# Un meme dossier peut etre designe par deux chemins : on ne le propose qu'une fois.
vus="|"
effacement=""
for dossier in "${SECDailyBrief_DATA:-}" "$PORTABLE" \
               "${XDG_DATA_HOME:-$HOME/.local/share}/SecDailyBrief"; do
    [ -n "$dossier" ] || continue
    case "$vus" in
        *"|$dossier|"*) continue ;;
    esac
    vus="$vus$dossier|"
    [ -d "$dossier" ] || continue
    echo "  $dossier"
    echo "    (contient votre configuration et vos secrets)"
    # `printf %q` : la ligne affichee doit pouvoir etre collee telle quelle. Des guillemets ne
    # protegent pas un `$` ni un accent grave dans le chemin, qui seraient developpes au collage.
    effacement="$effacement $(printf '%q' "$dossier")"
done
if [ -z "$effacement" ]; then
    echo "  aucun dossier de donnees connu sur cette machine"
fi

echo "== Trousseau du système =="
# Le mot de passe peut vivre dans le trousseau du bureau et non dans un fichier : supprimer les
# dossiers ne le retire pas. Mêmes attributs que plateforme/linux.py (service + compte), et le
# secret ne passe jamais par la ligne de commande.
if command -v secret-tool >/dev/null 2>&1; then
    if secret-tool clear service "$NOM" account "${USER:-$(id -un)}" 2>/dev/null; then
        echo "  entrée du trousseau retirée (service $NOM)"
    else
        echo "  aucune entrée de trousseau à retirer"
    fi
else
    echo "  secret-tool absent : aucun trousseau à vider"
fi

if [ -n "$effacement" ]; then
    echo
    echo "Pour tout effacer, y compris ces dossiers :"
    echo "  rm -rf$effacement"
fi
echo
echo "Le dossier de l'application peut ensuite être supprimé à la main."
