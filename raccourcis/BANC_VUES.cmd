@echo off
rem Banc de Petri en aveugle, pour regarder : ecrit les 48 boites codees comme points de reprise (environ 0,3 Go)
rem dans Documents\Atelier primordial\banc_aveugle\points. Dans le monde vivant : Reprendre depuis un point de reprise.
for %%I in ("%~dp0..") do call "%%~fI\Atelier primordial.cmd" banc points
pause
