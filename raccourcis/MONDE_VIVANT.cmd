@echo off
rem Monde vivant - un clic : le monde en 3D, en plein ecran. Echap pour sortir.
rem Meme preparation que Atelier primordial.cmd (Python, bibliotheques), faite une seule fois.
for %%I in ("%~dp0..") do call "%%~fI\Atelier primordial.cmd" vivant
