@echo off
rem L'atelier - un clic : les mondes, les vues, le banc de Petri, les chambres, les recherches.
rem Meme preparation que Atelier primordial.cmd (Python, bibliotheques), faite une seule fois.
for %%I in ("%~dp0..") do call "%%~fI\Atelier primordial.cmd" atelier
