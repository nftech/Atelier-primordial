@echo off
rem Chercher des planeurs - tire 10 nouveaux mondes comme l etude 10 a tire les siens, depuis une graine maitresse
rem a vous, et garde une fiche pour chaque monde dont le corps voyage (Documents\Atelier primordial\tournoi).
rem Environ 5 minutes par monde. Meme preparation que Atelier primordial.cmd.
for %%I in ("%~dp0..") do call "%%~fI\Atelier primordial.cmd" tournoi chercher 10
pause
