# Empaquette SecDailyBrief en dossier (pas en fichier unique : moins de faux positifs
# antivirus, et un démarrage sans décompression).
#
# Usage :  powershell -NoProfile -ExecutionPolicy Bypass -File build\build.ps1
# Sortie  : $env:SDB_SORTIE si défini, sinon D:\SecDailyBrief-build
#
# Ce dossier de sortie par défaut n'est pas un caprice : dans l'arborescence du dépôt,
# l'antivirus renomme ou retire le binaire dès qu'il est produit - les fichiers qu'il
# laisse n'ont même plus leurs propriétés de version. Hors de cette arborescence, le même
# binaire survit intact.

$ErrorActionPreference = "Stop"
$racine = Split-Path -Parent $PSScriptRoot
Set-Location $racine

$sortieBase = if ($env:SDB_SORTIE) { $env:SDB_SORTIE } else { "D:\SecDailyBrief-build" }

# La version est ecrite a trois endroits - paquet, proprietes Windows, fenetre A propos.
# Trois copies d'une meme verite derivent toujours : on refuse de construire si elles ne
# disent pas la meme chose.
$versionPaquet = (Select-String -Path "src\secdailybrief\__init__.py" -Pattern '__version__ = "([^"]+)"').Matches[0].Groups[1].Value
$versionPyproject = (Select-String -Path "pyproject.toml" -Pattern '^version = "([^"]+)"').Matches[0].Groups[1].Value
$versionExe = (Select-String -Path "build\version.txt" -Pattern "StringStruct\('FileVersion', '([^']+)'").Matches[0].Groups[1].Value
if ($versionPaquet -ne $versionPyproject -or "$versionPaquet.0" -ne $versionExe) {
    throw "Versions incoherentes : paquet=$versionPaquet pyproject=$versionPyproject exe=$versionExe"
}

# Un build local depuis main produit une archive au numero deja publie avec du code non
# publie. La CI construit sur le tag et passe ce controle ; on le signale toujours ici.
# `git describe` ecrit sur stderr quand aucun tag ne correspond, et PowerShell 5.1 en fait
# une erreur native que `Stop` transforme en arret : un build local hors tag echouait la.
$severite = $ErrorActionPreference
$ErrorActionPreference = "Continue"
$tagExact = (& git describe --tags --exact-match 2>$null)
$ErrorActionPreference = $severite
if ($tagExact -ne "v$versionPaquet") {
    Write-Warning "HEAD n'est pas le tag v$versionPaquet (tag exact : $tagExact)."
    if ($env:SDB_EXIGER_TAG -eq "1") {
        throw "SDB_EXIGER_TAG=1 : construction refusee hors tag."
    }
}

# Interpreteur : celui du venv local, ou celui du runner d'integration continue. Sans cette
# porte, le script exige un .venv et refuse de tourner ailleurs que sur un poste de dev.
$python = if ($env:SDB_PYTHON) { $env:SDB_PYTHON } else { Join-Path $racine ".venv\Scripts\python.exe" }
if (-not $env:SDB_PYTHON -and -not (Test-Path $python)) {
    throw "Environnement absent : creer .venv et installer requirements.txt + requirements-dev.txt"
}

# Les comparaisons ci-dessus ne couvrent que trois champs ; ce controle lit les cinq
# emplacements, README d'archive compris.
& $python tools\bump_version.py --check
if ($LASTEXITCODE -ne 0) { throw "Versions incoherentes entre les cinq emplacements." }

# Le moteur doit etre present et intact avant d'empaqueter : un binaire qui embarque un
# moteur altere est indetectable une fois livre.
& $python tools\fetch_engine.py --verify
if ($LASTEXITCODE -ne 0) { throw "Le moteur ne correspond pas au verrou." }

# Le moteur est embarque comme DONNEE (--add-data), mais il est AUSSI declare comme module
# cache, avec vendor\ dans les chemins d'analyse : PyInstaller lit alors ses imports
# (feedparser, sqlite3, requests...) et embarque tout. Sans cela, l'analyse ne voyait que
# l'application, et le premier binaire livre demarrait avec un moteur inimportable.

# Le paquet de certificats est ajoute explicitement. PyInstaller le collecte d'habitude avec
# --collect-data, mais il a deja produit un dossier certifi vide : l'application livree tombait
# alors sur « Could not find a suitable TLS CA certificate bundle » au premier appel reseau.
$cacert = & $python -c "import certifi; print(certifi.where())"
if (-not (Test-Path $cacert)) { throw "cacert.pem introuvable dans l'environnement : $cacert" }

# `--add-data "vendor;vendor"` copie le dossier entier : un `vendor\__pycache__` laisse par un
# essai local partait dans l'archive comme copie compilee du moteur, hors empreinte. Le cache
# est supprime avant la construction, et son absence est verifiee apres.
Remove-Item "vendor\__pycache__" -Recurse -Force -ErrorAction SilentlyContinue

# Le `.spec` genere partait a la racine du depot (ignore par git, mais recree a chaque
# build) : il est ecrit dans le dossier de sortie, ou il ne gene personne. Les chemins de
# `--add-data` deviennent absolus : ils se resolvent sinon depuis le dossier du spec.
New-Item -ItemType Directory -Force -Path "$sortieBase\spec" | Out-Null

& $python -m PyInstaller `
    --specpath "$sortieBase\spec" `
    --noconfirm `
    --clean `
    --windowed `
    --name SecDailyBrief `
    --workpath "$sortieBase\work" `
    --distpath "$sortieBase\dist" `
    --paths "src" `
    --paths "vendor" `
    --hidden-import "veille" `
    --hidden-import "tzdata" `
    --collect-data "certifi" `
    --icon "$racine\assets\SecDailyBrief.ico" `
    --version-file "$racine\build\version.txt" `
    --add-data "$racine\vendor;vendor" `
    --add-data "$racine\assets;assets" `
    --add-data "$cacert;certifi" `
    main.py

if ($LASTEXITCODE -ne 0) { throw "PyInstaller a echoue." }

# Garde-fou : une archive produite a partir d'un dossier incomplet est indetectable pour
# qui la telecharge. C'est arrive une fois - l'application tournait depuis le dossier de
# sortie, PyInstaller l'a vide sans pouvoir le reecrire, et le ZIP s'est fait des restes.
$exe = Join-Path $sortieBase "dist\SecDailyBrief\SecDailyBrief.exe"
if (-not (Test-Path $exe)) {
    throw "PyInstaller n'a pas produit $exe (dossier incomplet ou verrouille)."
}
if ((Get-Item $exe).Length -lt 1MB) {
    throw "Executable suspect : $((Get-Item $exe).Length) octets."
}

# Garde-fou sur les donnees embarquees : un binaire sans paquet de certificats ne peut joindre
# aucune source HTTPS. Le defaut ne se voit pas a l'oeil et casse tout au premier lancement.
$cacertEmbarque = Join-Path $sortieBase "dist\SecDailyBrief\_internal\certifi\cacert.pem"
if (-not (Test-Path $cacertEmbarque)) {
    throw "cacert.pem absent du binaire : $cacertEmbarque"
}

# Une copie compilee du moteur dans l'archive ne serait couverte par aucun hash : le dossier
# vendor ne doit arriver qu'en donnee (veille.py et engine.json), jamais en `.pyc`.
$cacheEmbarque = Join-Path $sortieBase "dist\SecDailyBrief\_internal\vendor\__pycache__"
if (Test-Path $cacheEmbarque) {
    throw "copie compilee du moteur dans l'archive : $cacheEmbarque"
}

# Assemblage de l'archive : le binaire, mais aussi ce qui permet de desinstaller et de
# comprendre ce qu'on vient d'installer.
$sortie = Join-Path $sortieBase "dist\SecDailyBrief"
# Le titre du README.txt annonce la version. Il a annoncé 1.1.0 dans l'archive 1.2.0, parce
# qu'une ligne écrite à la main ne suit pas. Le script écrit désormais celle du paquet, puis
# relit le fichier copié : ce qui est dans l'archive est ce qui est vérifié.
$modele = [IO.File]::ReadAllText((Join-Path $racine "build\README.txt"), [Text.Encoding]::UTF8)
$modele = $modele -replace 'SecDailyBrief \d+\.\d+\.\d+', "SecDailyBrief $versionPaquet"
[IO.File]::WriteAllText((Join-Path $sortie "README.txt"), $modele, (New-Object Text.UTF8Encoding $false))
if (-not (Select-String -Path (Join-Path $sortie "README.txt") -Pattern "SecDailyBrief $versionPaquet" -Quiet)) {
    throw "README.txt n'annonce pas la version $versionPaquet."
}
Copy-Item "build\uninstall.ps1" $sortie -Force
Copy-Item "LICENSE" $sortie -Force
Copy-Item "NOTICE" $sortie -Force
Copy-Item "CHANGELOG.md" $sortie -Force

$archive = Join-Path $sortieBase "dist\SecDailyBrief-$versionPaquet-win64.zip"
if (Test-Path $archive) {
    try { Remove-Item $archive -Force -ErrorAction Stop }
    catch { throw "Archive verrouillee, fermez-la avant de reconstruire : $archive" }
}
Compress-Archive -Path "$sortie\*" -DestinationPath $archive -ErrorAction Stop
if (-not (Test-Path $archive)) { throw "L'archive n'a pas ete creee." }

# Seconde archive, portable : le meme binaire, accompagne du marqueur qui fait vivre les
# donnees a cote de lui au lieu de %APPDATA%. Deux dossiers distincts, pour qu'aucun des
# deux modes ne puisse heriter du marqueur de l'autre.
$portable = Join-Path $sortieBase "dist\SecDailyBrief-portable"
if (Test-Path $portable) { Remove-Item $portable -Recurse -Force }
Copy-Item $sortie $portable -Recurse -Force
New-Item -ItemType File -Path (Join-Path $portable "portable.flag") -Force | Out-Null
$archivePortable = Join-Path $sortieBase "dist\SecDailyBrief-$versionPaquet-win64-portable.zip"
if (Test-Path $archivePortable) {
    try { Remove-Item $archivePortable -Force -ErrorAction Stop }
    catch { throw "Archive portable verrouillee : $archivePortable" }
}
Compress-Archive -Path "$portable\*" -DestinationPath $archivePortable -ErrorAction Stop

Write-Host "Version : $versionPaquet"
Write-Host "Archive : $archive"
Write-Host "Archive : $archivePortable"
Write-Host "Construit : $exe"

# Sans cela, `git describe` sur un HEAD non tague laissait $LASTEXITCODE a 1 :
# le build avait reussi et sortait en echec sur une machine de developpement.
exit 0
