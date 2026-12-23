@echo off
rem The four batches, first half: this computer (1.29).
for %%I in ("%~dp0..") do call "%%~fI\Atelier primordial.cmd" lots tous --part 1/2
pause
