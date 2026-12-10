@echo off
rem Banc de Petri en aveugle : 8 passages par double-clic (environ 1 min chacun). Les resultats vont dans
rem Documents\Atelier primordial\banc_aveugle\resultats, sous un code : la cle reste chez Claude.
for %%I in ("%~dp0..") do call "%%~fI\Atelier primordial.cmd" banc
pause
