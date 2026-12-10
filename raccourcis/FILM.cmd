@echo off
rem Frames for a film: worlds that move, and the views of the jar.
for %%I in ("%~dp0..") do call "%%~fI\Atelier primordial.cmd" film
pause
