@echo off
rem Situations automatiques - un clic : des mondes avec murs, trous, vagues, chaos et courbes de Bezier,
rem lances a la suite sur ce PC. Meme preparation que Atelier primordial.cmd (Python, bibliotheques), faite une seule fois.
for %%I in ("%~dp0..") do call "%%~fI\Atelier primordial.cmd" situations
