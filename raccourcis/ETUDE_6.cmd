@echo off
rem Study 6 again, exactly (same seeds, same key). About 2 to 3 hours; it resumes if stopped.
for %%I in ("%~dp0..") do call "%%~fI\Atelier primordial.cmd" etude6
pause
