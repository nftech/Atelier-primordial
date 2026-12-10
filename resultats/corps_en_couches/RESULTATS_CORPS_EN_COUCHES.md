# Résultats : le corps en couches Riloara indigescens (4 décembre 2026)

Protocole : PROTOCOLE_CORPS_EN_COUCHES.md (SHA-256 5f6299ab…), scellé avant les données. Données : donnees/ (etude.csv
de chaque boîte, envoyés par le propriétaire). Calcul : analyse.py, chiffres : analyse.json. Courbes sans seuil :
Riloara_60C_courbes.png.

| Prédiction | Résultat | Verdict |
|---|---|---|
| P1 : violet plus au centre que le jaune, tant que le jaune pèse au moins 10 % | 100 % des pas à 20 °C (249 pas), 90 % à 60 °C (479 pas), 100 % en boîte imprimée (99 pas) | **tenue** |
| P2 : le jaune baisse plus vite à 60 °C | −7,6 points par 100 pas à 60 °C ; −2,4 à 20 °C (boîte avec pipette) ; +17,8 dans les 31 premiers pas à 20 °C | **tenue** |
| P3, P4, P5 : périodes | test scellé mal conçu (voir erratum) | **non mesurable** |

## Errata
1. **Le test de période scellé ne pouvait rien trouver.** Il comparait le spectre d'une série à des séries de même
   spectre : le pic se compare à lui-même. Erreur de conception de Claude, vue au calcul. À titre exploratoire, le
   même pic comparé à un bruit rouge (même autocorrélation au pas 1, même variance, 1 000 séries) :
   après le départ du jaune, p = 0,56 ; avec la membrane, p = 1,0 ; Moraome avec Riloara, pic à 126 pas = toute la
   série (pas une période), p = 0,046 ; Moraome sans Riloara, p = 0,81. **Aucun rythme régulier n'est établi.**
2. **« Bat tous les 128 pas » et « bat tous les 32 pas » viennent du détecteur de la paillasse.** Il cherche le pic du
   spectre de la taille du corps sur les 256 (ou 64) derniers pas et accepte un pic à 2 cycles : 256 / 2 = 128,
   64 / 2 = 32. Une seule descente suivie d'une remontée lui suffit. Ce qui est réel : à partir du pas 479, le corps se
   coupe et se recolle 14 fois en 300 pas (au début tous les 10 à 15 pas), pendant qu'il fond (de 3 000 à 1 200
   cases). À corriger : exiger au moins 3 cycles et un fond de bruit.
3. **Il n'y avait pas de greffe dans la boîte Moraome à 60 °C.** Les 30,62 de matière déposés à la pipette font 0,2 %
   des 12 615 de cette boîte, et la boîte à 60 °C est repartie du corps d'origine, sans le dépôt. Le Riloara (28 %)
   était déjà un partenaire du corps Moraome. Le disque violet bordé de vert était donc son propre Riloara. Ce que
   Claude avait dit (« la greffe a fait une nouvelle forme ») était faux.

## Ce que montrent les courbes
- Les couches sont réelles dans les données : violet au cœur, jaune autour, verts dehors, pas après pas.
- À 60 °C, Ithome chlorans monte de 7 à 40 % ; vers le pas 430 le violet bondit de 25 à 60 % pendant que le jaune
  s'effondre ; le violet passe alors vers le bord (0,85 à 0,95) ; puis le corps se coupe et fond.
- Les coupures très courtes (1 à 7 pas) peuvent venir d'un pont fin dont la matière passe et repasse le seuil de 0,1 :
  à vérifier en rejouant la boîte et en regardant le pont à plusieurs seuils.

Rien n'est déclaré vivant.
