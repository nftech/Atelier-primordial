@echo off
rem The four batches, second half: the other computer (1.29).
for %%I in ("%~dp0..") do call "%%~fI\Atelier primordial.cmd" lots tous --part 2/2
pause
