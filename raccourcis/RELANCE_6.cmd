@echo off
rem Study 6 on new seeds, drawn from your own master seed. Exploratory. About 2 to 3 hours for 2 seeds per physics.
set /p GRAINE=Your master seed (any whole number): 
for %%I in ("%~dp0..") do call "%%~fI\Atelier primordial.cmd" relance6 %GRAINE%
pause
