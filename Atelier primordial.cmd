@echo off
rem Atelier primordial - un clic : cherche Python, prepare les bibliotheques la premiere fois, ouvre la fenetre 1.25 (le lanceur classique : commande accueil).
rem Avec un mot, ouvre directement une fenetre ou une tache (les fichiers du dossier raccourcis le font).
rem ASCII seulement. Rien n'est installe hors de ce dossier, sauf Python lui-meme si tu dis oui.
setlocal EnableExtensions
title Atelier primordial
cd /d "%~dp0"
set "ICI=%~dp0"
set "VENV=%ICI%.venv"
set "PY=%VENV%\Scripts\python.exe"
set "PYW=%VENV%\Scripts\pythonw.exe"
set "LOG=%ICI%installation.log"
set "VERIF=%ICI%outils\verifier.py"
set "BASE="

if not exist "%VERIF%" goto dans_zip
if exist "%PY%" goto modules

echo.
echo  [1/3] Recherche de Python 3.12 ou plus, 64 bits...
for %%V in (3.15 3.14 3.13 3.12) do call :essai_py %%V
if defined BASE goto venv
for %%V in (315 314 313 312) do call :essai "%LOCALAPPDATA%\Programs\Python\Python%%V\python.exe"
if defined BASE goto venv
for %%V in (315 314 313 312) do call :essai "%ProgramFiles%\Python%%V\python.exe"
if defined BASE goto venv
call :essai_path
if defined BASE goto venv
goto sans_python

:venv
echo        Python trouve : %BASE%
echo  [2/3] Preparation de l'espace de l'atelier : dossier .venv, a cote de ce fichier...
echo ==== %DATE% %TIME% : venv avec "%BASE%" >> "%LOG%"
rem 1.18.1 : un espace a part, sans les bibliotheques installees ailleurs sur le PC (un PySide6 incomplet ailleurs
rem empechait l'installation : pip le croyait deja la).
"%BASE%" -m venv "%VENV%" >> "%LOG%" 2>&1
if not exist "%PY%" goto echec_venv

:modules
echo ==== %DATE% %TIME% : lancement >> "%LOG%"
"%PY%" "%VERIF%" --modules >> "%LOG%" 2>&1
if not errorlevel 1 goto video
echo  [3/3] Installation des bibliotheques : numpy et PySide6.
echo        Quelques minutes la premiere fois, selon la connexion. Cette fenetre se ferme toute seule.
"%PY%" "%VERIF%" --place
if errorlevel 1 goto attendre
echo ==== %DATE% %TIME% : pip >> "%LOG%"
"%PY%" -m pip install --disable-pip-version-check --no-input -r "%ICI%requirements.txt" >> "%LOG%" 2>&1
"%PY%" "%VERIF%" --modules
if errorlevel 1 goto echec_pip

:video
rem La partie video de PySide6 (films mp4) : ajoutee une seule fois si elle manque ; sans elle, les films gardent leurs images.
"%PY%" "%VERIF%" --film "%LOG%" 2>> "%LOG%"

:lancer
rem 1.25.0 : sans argument, la fenetre 1.25 (onglets) ; le lanceur classique reste la commande accueil. 1.22.0 : Les fenetres s'ouvrent sans console ; les etudes et les autres taches
rem (essai, etude6, relance6, etude8, replication, banc, film, images, csv, web...) ecrivent leurs lignes ici.
if "%~1"=="" goto fenetre
for %%W in (poste accueil atelier vivant bibliotheque situations modeles regarder espace) do if /i "%~1"=="%%W" goto fenetre
goto lancer_console

:fenetre
echo  Ouverture de l'atelier...
if exist "%PYW%" goto lancer_sans_console
start "Atelier primordial" "%PY%" -m primordial %*
goto fin
:lancer_sans_console
start "" "%PYW%" -m primordial %*
goto fin

:lancer_console
"%PY%" -m primordial %*
goto fin

:sans_python
echo.
echo  Python 3.12 ou plus n'est pas installe sur ce PC.
where winget > nul 2>&1
if errorlevel 1 goto sans_winget
choice /c ON /m " L'installer maintenant avec winget : Python 3.13, pour ce compte Windows seulement"
if errorlevel 2 goto sans_winget
winget install -e --id Python.Python.3.13 --scope user --accept-package-agreements --accept-source-agreements
call :essai "%LOCALAPPDATA%\Programs\Python\Python313\python.exe"
if defined BASE goto venv
call :essai_py 3.13
if defined BASE goto venv
echo.
echo  Python vient d'etre installe mais n'est pas encore visible. Ferme cette fenetre et double-clique a nouveau Atelier primordial.cmd.
goto attendre

:sans_winget
echo.
echo  Installe Python depuis https://www.python.org/downloads/windows/  : version 3.13, 64 bits,
echo  puis double-clique a nouveau Atelier primordial.cmd. Rien d'autre a faire.
goto attendre

:echec_venv
echo.
echo  L'espace de l'atelier n'a pas pu etre prepare avec %BASE%.
echo  Le detail est dans installation.log, qui s'ouvre dans le Bloc-notes.
start "" notepad "%LOG%"
goto attendre

:echec_pip
echo.
echo  Les bibliotheques n'ont pas pu etre installees. La ligne au-dessus dit ce qui manque.
echo  Cause la plus frequente : pas de connexion. Le detail est dans installation.log, qui s'ouvre dans le Bloc-notes.
echo  Double-cliquer a nouveau Atelier primordial.cmd reprend ou cela s'est arrete.
echo.
echo  Les dernieres lignes de installation.log (a envoyer telles quelles si cela recommence) :
echo  ----------------------------------------------------------------
"%PY%" "%VERIF%" --journal "%LOG%" 2>nul
echo  ----------------------------------------------------------------
start "" notepad "%LOG%"
goto attendre

:dans_zip
echo.
echo  Ce fichier a ete lance depuis l'archive. Il faut d'abord extraire le zip :
echo  clic droit sur le zip, Extraire tout, puis double-cliquer Atelier primordial.cmd dans le dossier extrait.
goto attendre

:attendre
echo.
pause
goto fin

:essai_py
if defined BASE goto :eof
where py > nul 2>&1
if errorlevel 1 goto :eof
for /f "usebackq delims=" %%P in (`py -%1 "%VERIF%" 2^>nul`) do set "BASE=%%P"
goto :eof

:essai
if defined BASE goto :eof
if not exist "%~1" goto :eof
"%~1" "%VERIF%" > nul 2>&1
if not errorlevel 1 set "BASE=%~1"
goto :eof

:essai_path
if defined BASE goto :eof
where python > nul 2>&1
if errorlevel 1 goto :eof
for /f "usebackq delims=" %%P in (`python "%VERIF%" 2^>nul`) do set "BASE=%%P"
goto :eof

:fin
endlocal
