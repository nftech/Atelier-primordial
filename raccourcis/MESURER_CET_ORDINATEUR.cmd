@echo off
rem Measure this computer: the time of a step for bigger and bigger cubes and several numbers of cores (1.25.7).
for %%I in ("%~dp0..") do call "%%~fI\Atelier primordial.cmd" machine
pause
