@echo off
rem The batch Lily, by dominant kingdom: the nine worlds under each set of kingdoms, 72 runs (1.29). Stop with Ctrl+C, start again: it goes on.
for %%I in ("%~dp0..") do call "%%~fI\Atelier primordial.cmd" lots lily --page
pause
