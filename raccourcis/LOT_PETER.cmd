@echo off
rem The batch Peter, by action: meetings and wounds, 133 runs (1.29). Stop with Ctrl+C, start again: it goes on.
for %%I in ("%~dp0..") do call "%%~fI\Atelier primordial.cmd" lots peter --page
pause
