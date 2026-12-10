@echo off
rem Etude n 8 (PROTOCOLE_RECHERCHE_8.md) : des champignons qui font passer la nourriture, et un temoin de meme capacite.
rem 54 mondes de 40, 800 pas chacun, en aveugle, puis le verdict. On peut fermer et relancer, ca reprend.
rem Refuse de demarrer tant que PROTOCOLE_RECHERCHE_8.md n est pas ecrit : le protocole est encore un brouillon.
rem Tout va dans Documents\Atelier primordial\etude8. Rien n est ecrit par-dessus.
for %%I in ("%~dp0..") do call "%%~fI\Atelier primordial.cmd" etude8
pause
