# Résultats : films, plis et pôles dans l'Écosystème mixte (4 décembre 2026)

Protocole : PROTOCOLE_PLIS.md (SHA-256 a38e1bc9…, code plis.py ca95c058…), scellé avant la mesure. 10 graines,
cube de 48, 150 pas, jumeau sans Bays. Données : graines/graine_*.json.

| Hypothèse | Écart moyen (avec − sans Bays) | Graines dans le sens annoncé | p (exact, unilatéral) | Holm | Verdict |
|---|---|---|---|---|---|
| P1 films : plus de film avec Bays | −0,042 | 6 / 10 | 0,77 | non | **non soutenue** |
| P2a attire : plus de matière de Chan au cœur | +0,017 | 7 / 10 | 0,035 | non (seuil 0,017) | **non soutenue** |
| P2b creuse : moins de matière dans l'anneau | +0,010 (sens inverse) | 2 / 10 | 0,98 | non | **non soutenue** |

## Ce qu'on voit
- Dans 6 graines, Bays ne change presque rien à la matière de Chan (écarts de quelques millièmes).
- Dans 4 graines (23758, 63353, 71272, 79191), la vie de Bays se multiplie (par 3 à 14 en 150 pas). Là, la matière
  de Chan est **plus abondante** autour des cellules de Bays, au cœur **et** dans l'anneau, et elle est **moins**
  en film (0,76 contre 0,92 ; 0,64 contre 0,92). C'est l'inverse d'un film et l'inverse d'un creux.
- P2a n'a pas passé la correction. Son écart vient de ces 4 graines, et l'anneau monte aussi : ce n'est pas
  « attirer et creuser », c'est « plus de matière de Chan là où Bays prolifère ». C'est une piste à sceller, pas un
  résultat.

## Mouvements courts (description)
- 133 morceaux de Bays suivis. 100 viennent des cellules posées au départ : vie médiane de 75 pas, 17,6 cases en
  ligne droite ; ils finissent avalés (53), fondus (25) ou encore là (22).
- 5 passent B1 (au moins 40 pas, 2 cases, puis fondent) : tous viennent des planeurs posés au départ (75 à 105 pas,
  21 à 27 cases).
- 23 morceaux naissent plus tard, dans la matière des autres : ils **ne bougent pas** (1,2 case en médiane) et
  durent (145 pas en médiane). Ce sont peut-être les « états ponctuels » vus sur les images ; non testé.

## Lecture
Les petits mouvements qui meurent sont les planeurs de Bays que le monde type pose lui-même (forme connue depuis
1987). L'aspect « film » vu sur les images n'apparaît pas dans la matière elle-même. Une explication possible, à
vérifier : le rendu, où les cubes opaques de Bays cachent l'intérieur des créatures et ne laissent voir que leurs
bords. Rien n'est déclaré vivant.
