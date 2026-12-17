@echo off
rem Tournoi des planeurs - le passage du jour, sur l ordinateur du labo : lit les fiches envoyees (tickets GitHub
rem "planeur"), les verifie toutes de la meme facon, met a jour le registre et ecrit les reponses dans planeurs\jour.
rem Pour le Planificateur de taches de Windows (une fois par jour, sans attendre de touche), faites lancer plutot :
rem   "Atelier primordial.cmd" tournoi jour      (dans le dossier de l atelier)
for %%I in ("%~dp0..") do call "%%~fI\Atelier primordial.cmd" tournoi jour
pause
