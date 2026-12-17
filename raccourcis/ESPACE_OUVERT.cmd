@echo off
rem Planeurs en espace ouvert - un clic : les planeurs publics dans des boites de Petri sans murs, au meme zoom.
rem Meme preparation que Atelier primordial.cmd (Python, bibliotheques), faite une seule fois.
for %%I in ("%~dp0..") do call "%%~fI\Atelier primordial.cmd" espace
