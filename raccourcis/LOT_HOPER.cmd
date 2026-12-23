@echo off
rem The batch Hoper, by kernel: the worlds you mined and the registered ones (1.29). Stop with Ctrl+C, start again: it goes on.
for %%I in ("%~dp0..") do call "%%~fI\Atelier primordial.cmd" lots hoper --page
pause
