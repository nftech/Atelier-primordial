@echo off
rem The universal player: an empty page, drop .atelier files or a folder on it (1.29).
for %%I in ("%~dp0..") do call "%%~fI\Atelier primordial.cmd" lecteur --ouvrir
pause
