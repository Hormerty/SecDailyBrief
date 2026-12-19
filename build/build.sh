#!/usr/bin/env bash
# Construction Linux : mêmes étapes que build.ps1, mêmes garde-fous.
#
# PyInstaller ne compile pas en croisé : ce script doit tourner sous Linux. En échange, il
# refuse de produire une archive incomplète - c'est la leçon de la 1.4.3, publiée avec un
# dossier certifi vide.
set -euo pipefail

cd "$(dirname "$0")/.."
python="${PYTHON:-python3}"

version="$("$python" -c 'import sys; sys.path.insert(0, "src"); import secdailybrief; print(secdailybrief.__version__)')"
echo "Version : $version"

# Deux declarations au moins doivent concorder : le paquet et pyproject.toml. `build/version.txt`
# ne porte que les proprietes Windows et n'entre pas dans l'archive Linux ; il est controle par
# build.ps1. Sans cette comparaison, un build Linux pouvait partir avec deux versions.
version_pyproject="$("$python" -c 'import tomllib; print(tomllib.load(open("pyproject.toml", "rb"))["project"]["version"])')"
if [ "$version" != "$version_pyproject" ]; then
    echo "Versions incoherentes : paquet=$version pyproject=$version_pyproject" >&2
    exit 1
fi

# Les deux builds ne comparaient qu'une partie des cinq emplacements : paquet et pyproject
# ici, trois champs sous Windows. Ce controle lit les cinq, README d'archive compris.
"$python" tools/bump_version.py --check

# Un build local depuis main produit une archive au numero deja publie avec du code non publie.
# On le signale toujours ; la CI, elle, construit sur le tag et passe ce controle.
tag_exact="$(git describe --tags --exact-match 2>/dev/null || true)"
if [ "$tag_exact" != "v$version" ]; then
    echo "ATTENTION : HEAD n'est pas le tag v$version (tag exact : ${tag_exact:-aucun})." >&2
    if [ "${SDB_EXIGER_TAG:-0}" = "1" ]; then
        echo "SDB_EXIGER_TAG=1 : construction refusee hors tag." >&2
        exit 1
    fi
fi

# Le moteur doit correspondre au verrou avant tout emballage.
"$python" tools/fetch_engine.py --verify

# Le paquet de certificats est ajouté explicitement : --collect-data l'a déjà oublié une fois.
cacert="$("$python" -c 'import certifi; print(certifi.where())')"
if [ ! -f "$cacert" ]; then
    echo "cacert.pem introuvable dans l'environnement : $cacert" >&2
    exit 1
fi

sortie="build/dist"
rm -rf "$sortie"

# La bibliothèque Python d'Ubuntu n'est pas strippée : 28 Mo de tables de symboles dans
# l'archive, contre 6 Mo une fois `strip` passé. --strip le fait pour toutes les bibliothèques,
# ce qui ramenait l'archive Linux de 31 à 10 Mo.

# La version de glibc exigée par le binaire suit celle du système qui le construit. Construit
# sur Ubuntu 26.04 (glibc 2.42), il refusait de démarrer sur Debian 13 (2.41) - rapporté le
# 26 novembre 2026. La construction se fait donc sur une base plus ancienne, et ce contrôle
# empêche qu'un runner mis à jour nous ramène le défaut en silence.
GLIBC_MAX_ACCEPTEE="${SDB_GLIBC_MAX:-2.35}"

echo "== construction =="
# `--add-data vendor:vendor` copie le dossier entier : un cache local laisse par un essai
# partirait dans l'archive comme copie compilee du moteur, hors empreinte.
rm -rf vendor/__pycache__

"$python" -m PyInstaller \
    --noconfirm \
    --clean \
    --windowed \
    --strip \
    --name SecDailyBrief \
    --workpath "build/work" \
    --distpath "$sortie" \
    --paths src \
    --paths vendor \
    --hidden-import veille \
    --hidden-import tzdata \
    --collect-data certifi \
    --add-data "vendor:vendor" \
    --add-data "assets:assets" \
    --add-data "$cacert:certifi" \
    main.py

exe="$sortie/SecDailyBrief/SecDailyBrief"
if [ ! -x "$exe" ]; then
    echo "PyInstaller n'a pas produit $exe" >&2
    exit 1
fi
if [ ! -f "$sortie/SecDailyBrief/_internal/certifi/cacert.pem" ]; then
    echo "cacert.pem absent du binaire : $sortie/SecDailyBrief/_internal/certifi/cacert.pem" >&2
    exit 1
fi
if [ -d "$sortie/SecDailyBrief/_internal/vendor/__pycache__" ]; then
    echo "copie compilee du moteur dans l'archive : $sortie/SecDailyBrief/_internal/vendor/__pycache__" >&2
    exit 1
fi

# La version de glibc exigee par le binaire suit celle du systeme qui le construit. Construit
# sur Ubuntu 26.04 (glibc 2.42), il refusait de demarrer sur Debian 13 (2.41) - rapporte le
# 26 novembre 2026. Le controle est recursif (les .so vivent aussi dans des sous-dossiers),
# il echoue si aucune version n'est detectee, et il passe AVANT la creation des archives :
# un build refuse ne doit pas laisser d'archives non conformes dans build/dist.
mapfile -d '' elf_files < <(
  find "$sortie/SecDailyBrief" -type f \
    \( -name '*.so' -o -name '*.so.*' -o -name 'SecDailyBrief' \) -print0
)
glibc_exigee="$(
  objdump -T "${elf_files[@]}" 2>/dev/null \
    | grep -oE 'GLIBC_[0-9]+(\.[0-9]+)+' | sort -V -u | tail -1 || true
)"
if [ -z "$glibc_exigee" ]; then
  echo "Impossible de determiner la glibc requise" >&2
  exit 1
fi
if [ -n "$GLIBC_MAX_ACCEPTEE" ] && \
   [ "$(printf '%s\n%s\n' "$GLIBC_MAX_ACCEPTEE" "${glibc_exigee#GLIBC_}" | sort -V | tail -1)" != "$GLIBC_MAX_ACCEPTEE" ]; then
  echo "ECHEC : le binaire exige $glibc_exigee, au-dela de $GLIBC_MAX_ACCEPTEE" >&2
  echo "        Construisez sur une base plus ancienne (ubuntu-22.04)." >&2
  exit 1
fi
echo "compatibilite : conforme (glibc exigee $glibc_exigee, maximum $GLIBC_MAX_ACCEPTEE)"

# La version annoncee dans le README livre doit etre celle du paquet. On l ecrit dans la copie
# livree, jamais dans build/README-linux.txt : sed -i sur un fichier versionne salissait
# l arbre de travail apres chaque build, et le commit suivant embarquait la version de la
# veille. Le modele est celui de Linux : l archive portait le texte Windows, avec %APPDATA%
# et un .exe, dans un dossier ou rien de tout cela n existe.
sed "s/^SecDailyBrief .*/SecDailyBrief $version/" build/README-linux.txt > "$sortie/SecDailyBrief/README.txt"

# Le sed precedent n'etait pas relu : une faute de motif laissait le README annoncer une
# autre version que le paquet, et l'archive partait quand meme.
if ! grep -q "^SecDailyBrief ${version}" "$sortie/SecDailyBrief/README.txt"; then
    echo "README.txt n'annonce pas $version" >&2
    exit 1
fi

# L archive Linux doit porter ce que le README annonce : la licence Apache, sa notice, le changelog et un
# desinstalleur. Les trois manquaient, et l absence de build/uninstall.sh etait masquee par
# un "|| true".
cp LICENSE NOTICE CHANGELOG.md "$sortie/SecDailyBrief/"
if [ ! -f build/uninstall.sh ]; then
    echo "build/uninstall.sh absent : l archive n aurait pas de desinstalleur" >&2
    exit 1
fi
install -m 755 build/uninstall.sh "$sortie/SecDailyBrief/uninstall.sh"

archive="$sortie/SecDailyBrief-$version-linux-x86_64.tar.gz"
tar -C "$sortie" -czf "$archive" SecDailyBrief

# Variante portable : données à côté du binaire plutôt que dans XDG.
portable="$sortie/SecDailyBrief-portable"
rm -rf "$portable"
cp -a "$sortie/SecDailyBrief" "$portable"
touch "$portable/portable.flag"
archivePortable="$sortie/SecDailyBrief-$version-linux-x86_64-portable.tar.gz"
tar -C "$sortie" -czf "$archivePortable" SecDailyBrief-portable

echo "Archive : $archive"
echo "Archive : $archivePortable"
echo "Construit : $exe"
