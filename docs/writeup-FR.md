# La vérité-terrain humaine n'est pas une constante

*Audit de fiabilité de deux panels d'annotation publics, avec le code qui produit chaque chiffre.*

Les benchmarks reposent sur une hypothèse que personne ne vérifie : que l'étiquette est un fait. Elle
ne l'est pas. Une étiquette est un jugement produit par un panel selon une grille d'évaluation et,
comme toute mesure, elle possède un coefficient et un intervalle. Quand le corpus est public, l'audit
l'est aussi. Voici ce que donnent deux d'entre eux.

## La lecture de l'instrument

**GoEmotions, au niveau qu'il publie : α = 0,2685** (intervalle à 95 % de 0,2400 à 0,2969 lorsque les
codeurs sont traités comme un échantillon ; 17 % des notations ne peuvent même pas s'exprimer à ce
niveau). L'alpha de Krippendorff mesure l'accord corrigé du hasard ; 0,667 est le seuil conventionnel
pour des conclusions prudentes, 0,8 pour des conclusions fermes. GoEmotions se situe 0,40 sous le
premier.

Ce n'est pas dire que les annotateurs ont été négligents. C'est dire quelque chose de la tâche :
28 émotions, un commentaire qui peut en porter deux à la fois, et une distribution marginale étalée sur
14 catégories effectives. Les annotateurs sont d'accord sur 37 % des paires là où le hasard en prédit
14 %. La grille demande une distinction que le texte ne porte pas.

**Les mêmes jugements à cinq valeurs : α = 0,3517.** Mêmes personnes, mêmes commentaires, même jour.
Changer uniquement le niveau de mesure déclaré rapporte +0,083 et rend chaque notation exprimable :
« positif / négatif / neutre / ambigu / mixte » peut accueillir les cas multi-étiquettes que le codage
à 28 valeurs devait rejeter — 35 994 notations, 17 % du corpus, que la réduction nominale ne peut pas
représenter du tout.

**Votes pairwise de MT-Bench, deux encodages des mêmes 3 354 votes : α = 0,5863 contre 0,1542.** La
différence n'est pas statistique. Dans un encodage, chaque vote est étiqueté par le concurrent
gagnant ; dans l'autre, par `model_a`/`model_b` — or `model_a` désigne un modèle différent dans chaque
unité, si bien que la marge regroupée, et donc le désaccord attendu, ne veut rien dire. Le second
chiffre est conservé dans l'étude comme avertissement, pas comme résultat.

Une étude qui publierait 0,1542 se tromperait sur un corpus qui vaut en réalité environ 0,59. Une
étude qui publierait 0,5863 sans préciser l'encodage produirait un chiffre infalsifiable.

## Ce qu'un modèle parfait se tromperait encore

L'alpha est un coefficient ; les lecteurs veulent un plafond. Pour chaque unité à *k* notations
exactement, on retire un codeur, on prend la pluralité des autres et on la compare au codeur retiré :

| Strate | Exactitude | Essais sans majorité du tout |
| :--- | ---: | ---: |
| 5 valeurs, 3 codeurs | **71,8 %** | 39,1 % |
| 5 valeurs, 5 codeurs | 50,1 % | 18,2 % |
| 28 valeurs, 3 codeurs | 59,3 % | 45,3 % |

Un modèle qui reproduirait parfaitement l'étiquette majoritaire du panel se tromperait encore environ
trois fois sur dix face à un annotateur neuf au niveau à cinq valeurs (et quatre fois sur dix à
28 valeurs) ; et dans presque la moitié des essais à 28 valeurs, il n'y a aucune majorité à reproduire.
C'est le chiffre à donner à quiconque compte utiliser le corpus comme cible supervisée.

## Le corpus n'est pas une seule population

Le protocole envoyait les unités contestées à des annotateurs supplémentaires. En découpant par
nombre de notations par unité, on retrouve le gradient que le protocole a encodé :

| Notations par unité | Unités | α, 28 valeurs | α, 5 valeurs |
| ---: | ---: | :--- | :--- |
| 2 | 592 | 0,9120 | 0,8167 |
| 3 | 37 335 | 0,4354 | 0,4679 |
| 4 | 2 104 | 0,0371 | 0,1065 |
| 5 | 17 910 | 0,1008 | 0,2184 |
| regroupé | 58 011 | **0,2685** | **0,3517** |

La valeur regroupée ne correspond à aucune strate. C'est une moyenne pondérée d'une population à 0,91
et d'une population à 0,04 ; un modèle évalué « sur le corpus » est évalué sur la moyenne de deux
tâches incompatibles.

La même structure apparaît dans la question de la taille du panel. En rééchantillonnant *k* des cinq
notations à l'intérieur de la strate contestée :

| k | α, 28 valeurs | Largeur de l'intervalle |
| ---: | ---: | ---: |
| 2 | 0,0974 | 0,0145 |
| 3 | 0,0990 | 0,0095 |
| 4 | 0,1016 | 0,0082 |
| 5 | 0,1008 | 0,0070 |

L'alpha reste plat à ±0,005 près pendant que l'intervalle se réduit de moitié. **Des annotateurs
achètent de la précision, pas de la fiabilité.** Recruter davantage de personnes donne une estimation
plus serrée du même nombre ; seule la grille déplace le nombre. Ramener 28 émotions à 5 double l'alpha
dans cette strate (0,1008 → 0,2184) et le laisse encore très loin du seuil.

## Pourquoi en faire un « gate »

Parce qu'un coefficient sans seuil est une opinion. `reliability-lab` expose un plan d'étude en TOML et
une interface en ligne de commande aux codes de sortie structurés : l'audit devient une vérification
qui tourne à chaque changement.

```
reliability-lab evaluate study/goemotions_28.toml data/audit/goemotions_28.parquet
  → exit 2   alpha=0.2725, floor=0.667
  failure: alpha < min_alpha; low=0.2615 < min_low
```

Quatre codes, quatre sens : `0` succès, `1` erreur d'usage ou de schéma, `2` échec de seuil, `3`
succès avec réserve de conception. Un gate qui ne sait que fermer n'est pas un gate : le dépôt livre
des fixtures qui passent (`synthetic_pass`, α = 0,847) et une qui passe tout en signalant un facteur
confondant (`trace_fixture`, α = 0,795, code 3, car ses deux conditions diffèrent aussi par la
température). Les codes attendus sont versionnés dans `study/expected_exit_codes.json` ; la CI échoue
si un gate s'écarte de son verdict pré-enregistré.

L'ensemble d'audit est figé : les identifiants d'unités sont tirés une fois par hachage, stockés avec
un condensat sha256, et chaque exécution ultérieure est filtrée sur exactement ces unités. Un gate
relancé sur un nouvel échantillon ne saurait pas distinguer une régression d'un bruit d'échantillonnage.

## Ce qui changerait le verdict

Les règles de planification disent ce qu'il faudrait. Une grille atteignant α = 0,70 exigerait
**980 unités** à trois codeurs pour démontrer ≥ 0,667 avec 80 % de puissance ; la règle analytique ne
demande que **23 unités** à la prévalence de la catégorie la plus fréquente, une fois la fiabilité
acquise. Le corpus en compte déjà 58 011. La taille d'échantillon n'a jamais été la contrainte.

Ce qui changerait le verdict, c'est un autre jeu de catégories, une tâche plus étroite, ou une grille
qui accueille les cas ambigus au lieu de les jeter. Rien de tout cela ne se corrige au stade de
l'analyse.

## Ce que cela ne dit pas

La fiabilité n'est pas la validité. Des codeurs peuvent être systématiquement d'accord et
systématiquement faux ; un corpus peut être fiable et biaisé. Rien ici n'affirme que les étiquettes de
GoEmotions sont incorrectes — il est dit que l'instrument ne produit pas une lecture répétable à
28 valeurs, ce qui est une condition préalable à son usage comme cible, pas un substitut à sa
validation.

L'étude ne compare pas non plus des plans différents : un panel humain, des exécutions répétées d'un
même juge et l'accord entre modèles répondent à des questions distinctes et ne sont jamais mis en
commun. Le chiffre dont un lecteur doit le plus se méfier est celui qui arrive sans sa déclaration.

## Reproduire

```bash
python -m venv .venv
# Activer .venv (Linux/macOS : source .venv/bin/activate | Windows : .venv\Scripts\Activate.ps1)
python -m pip install -r requirements.txt
PYTHONPATH=src python -m alphaceiling.run_l1   # ~90 s : les chiffres principaux et le plafond
PYTHONPATH=src python -m alphaceiling.run_l2   # ~145 s : strates, courbe codeurs, planification, files
PYTHONPATH=src python -m alphaceiling.specs
PYTHONPATH=src python -m alphaceiling.export
PYTHONPATH=src python -m alphaceiling.gate --study all --expect study/expected_exit_codes.json
```

Les corpus sont ancrés par le sha de révision Hugging Face (`add492243ff9…` pour GoEmotions,
`f7d2896d…` pour les votes humains MT-Bench) et vérifiés en nombre de lignes avant tout usage.
