# Erratum (4 décembre 2026, 17 h 30)

Premier passage (16 mondes sur 30, gardés dans `premier_passage_sans_structure/`) : le programme lisait les
divisions valides dans la liste des événements gardés par corps.py, où elles ne sont pas rangées (elles ne sortent
que de ce que renvoie chaque regard). Les comptes de divisions confirmées, valides et fongibles de ce passage sont
justes ; la « structure portée » n'y a pas été mesurée. Corrigé, puis les 30 mondes relancés depuis le début (mêmes
graines : les comptes doivent revenir à l'identique, ce qui vérifie au passage que le calcul est déterministe).
Le protocole scellé ne change pas.
