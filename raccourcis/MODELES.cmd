@echo off
rem Les modeles des chercheurs - un clic : Lenia, Lenia asymptotique, Flow-Lenia, MaCE, Gray-Scott.
rem Les lancer, les comparer, corriger les maths ou le code sur GitHub. Meme preparation que Atelier primordial.cmd.
for %%I in ("%~dp0..") do call "%%~fI\Atelier primordial.cmd" modeles
