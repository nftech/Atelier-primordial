@echo off
rem Bibliotheque des especes - un clic : toutes les especes de tous les mondes enregistres.
rem Meme preparation que Atelier primordial.cmd (Python, bibliotheques), faite une seule fois.
for %%I in ("%~dp0..") do call "%%~fI\Atelier primordial.cmd" bibliotheque
