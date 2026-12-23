@echo off
rem The batch Toad, by channels: the public gliders and the leads, 31 runs (1.29). Stop with Ctrl+C, start again: it goes on.
for %%I in ("%~dp0..") do call "%%~fI\Atelier primordial.cmd" lots toad --page
pause
