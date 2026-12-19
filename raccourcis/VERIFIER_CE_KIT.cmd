@echo off
rem The walk: the kit checks its own window on this computer, tool by tool, with a temporary data folder (1.25.2).
for %%I in ("%~dp0..") do call "%%~fI\Atelier primordial.cmd" parcours
pause
