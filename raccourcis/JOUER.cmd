@echo off
rem The game: feed or destroy, best scores with their SHA-256 fingerprint. Press Play in the window.
for %%I in ("%~dp0..") do call "%%~fI\Atelier primordial.cmd" regarder
