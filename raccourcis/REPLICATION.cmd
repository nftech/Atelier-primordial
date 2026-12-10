@echo off
rem Replication des deux candidats planeurs : un lot de deux graines par double-clic, quelques minutes.
rem Les resultats vont dans Documents\Atelier primordial\replication (un fichier par lot, jamais ecrit par-dessus).
for %%I in ("%~dp0..") do call "%%~fI\Atelier primordial.cmd" replication
pause
