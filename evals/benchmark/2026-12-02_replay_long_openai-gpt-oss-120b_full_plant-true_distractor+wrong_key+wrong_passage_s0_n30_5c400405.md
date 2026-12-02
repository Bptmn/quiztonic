# Rejeu du vérifieur, suite `long`

- Date : 2026-12-02
- Modèle : `openai/gpt-oss-120b`
- Raisonnement : défaut du modèle
- Sources : `2026-12-02_4627ea8a_nojudge_r1`, `2026-12-02_4627ea8a_nojudge_r2`
- Preuves : document entier
- Éléments rejoués : 90 / 90
- Erreurs : 1
- Sorties invalides du vérifieur : 0
- Accord avec la référence : 67.4 %
- Rejets critiques manqués : 29
- Rejets en plus : 0
- Coût total : 0.222184 $
- Coût par vérification : 0.002479 $
- Tokens d'entrée par appel : 26706
- Tokens de sortie par appel : 1265
- Latence de l'appel p50 / p95 : 6.0 s / 9.6 s (délai par appel : 180 s)
- Plafond : 0.3000 $ (non atteint)

## Rejets de référence par motif

| Motif | Rejets de référence | Rattrapés |
|---|---|---|
| `faithfulness` | 29 | 0 |
| `key_exact` | 60 | 60 |

## Défauts plantés

Le taux de détection de `wrong_passage` est une borne basse : le passage voisin peut encore étayer la réponse (les passages se recouvrent de 150 caractères et seuls les extraits sont exclus, pas les paraphrases) et les preuves que le vérifieur récupère dans tout le document peuvent contenir le passage d'origine.

| Défaut | Éléments | Détectés | Détectés avec le motif attendu |
|---|---|---|---|
| `wrong_key` | 30 | 30 | 30 |
| `true_distractor` | 30 | 30 | 30 |
| `wrong_passage` | 29 | 0 | 0 |

Distance moyenne du passage voisin pour `wrong_passage` : 1.02 passage(s).

## Rejets critiques manqués

| Source | Document | Motifs de référence | Énoncé |
|---|---|---|---|
| `2026-12-02_4627ea8a_nojudge_r1` | `ball-great-astronomers` | `faithfulness` | Which statements correctly describe how Tycho Brahe handled measurement and his early observing work as a young man? |
| `2026-12-02_4627ea8a_nojudge_r1` | `thiers-revolution` | `faithfulness` | Quel prélat, archevêque de Paris, fut poursuivi puis contraint de promettre sa réunion à l'assemblée nationale ? |
| `2026-12-02_4627ea8a_nojudge_r2` | `maspero-egyptologie` | `faithfulness` | Parmi ces couples d'ouvrages égyptologiques de la fin du XIXe siècle, lesquels ont été rédigés par Maspero ? |
| `2026-12-02_4627ea8a_nojudge_r1` | `thiers-revolution` | `faithfulness` | Pourquoi l'assemblée a-t-elle décidé de légaliser la perception des impôts déjà établis sans le consentement national, … |
| `2026-12-02_4627ea8a_nojudge_r1` | `thiers-revolution` | `faithfulness` | Lorsque Louis XVI s'adresse à l'Assemblée après la crise parisienne et qu'il répond à la méfiance qu'on lui a témoignée… |
| `2026-12-02_4627ea8a_nojudge_r2` | `maspero-egyptologie` | `faithfulness` | En quelle année M. Victor Loret a-t-il découvert, à Thèbes, les hypogées de Thoutmôsis Ier, de Thoutmôsis III, de Mahar… |
| `2026-12-02_4627ea8a_nojudge_r1` | `ball-great-astronomers` | `faithfulness` | According to the passage, what did Copernicus conclude about the stars and celestial bodies, based on their required si… |
| `2026-12-02_4627ea8a_nojudge_r2` | `maspero-egyptologie` | `faithfulness` | Quelles affirmations sur les débuts de la publication du Catalogue général des Antiquités égyptiennes du Musée du Caire… |
| `2026-12-02_4627ea8a_nojudge_r1` | `thiers-revolution` | `faithfulness` | Quelle était la tenue des députés du tiers-état lors de la procession du 4 mai 1789 à Notre-Dame, par rapport aux deux … |
| `2026-12-02_4627ea8a_nojudge_r1` | `ball-great-astronomers` | `faithfulness` | In Ptolemy's model of Mars, what produces the apparent backward (east-to-west) motion of the planet? |
| `2026-12-02_4627ea8a_nojudge_r1` | `ball-great-astronomers` | `faithfulness` | Ptolemy saw two ways to explain the daily turning of the sky: the whole heavens spinning around a still earth, or the e… |
| `2026-12-02_4627ea8a_nojudge_r1` | `maspero-egyptologie` | `faithfulness` | En quelle année le Musée du Caire a-t-il été transféré de Gizéh au Kasr-en-Nil sous la direction de M. Maspero ? |
| `2026-12-02_4627ea8a_nojudge_r1` | `thiers-revolution` | `faithfulness` | Quelles actions la foule parisienne a-t-elle accomplies le 14 juillet, lors de sa marche sur les lieux de stockage d'ar… |
| `2026-12-02_4627ea8a_nojudge_r2` | `maspero-egyptologie` | `faithfulness` | Quel auteur a résumé en 1909, dans un ouvrage, la matière de leçons données à l'Université catholique de Paris sur la r… |
| `2026-12-02_4627ea8a_nojudge_r2` | `ball-great-astronomers` | `faithfulness` | Why was Galileo allowed to remain at the Tuscan ambassador's house instead of being placed in the dungeons of the Inqui… |
| `2026-12-02_4627ea8a_nojudge_r2` | `maspero-egyptologie` | `faithfulness` | Qui prit, le 13 novembre 1880, la décision d'envoyer M. Maspero établir une mission permanente au Caire ? |
| `2026-12-02_4627ea8a_nojudge_r2` | `thiers-revolution` | `faithfulness` | Face à l'inaction des communes en mai 1789, quelle proposition Mirabeau fait-il pour sortir de l'impasse avec les deux … |
| `2026-12-02_4627ea8a_nojudge_r1` | `ball-great-astronomers` | `faithfulness` | What did Tycho Brahe conclude about the 1572 new star's distance from its unchanged apparent position against nearby st… |
| `2026-12-02_4627ea8a_nojudge_r2` | `ball-great-astronomers` | `faithfulness` | According to the ancient astronomer Ptolemy's reasoning about whether the earth rotates, what did he conclude about the… |
| `2026-12-02_4627ea8a_nojudge_r2` | `maspero-egyptologie` | `faithfulness` | Quelles réalisations peut-on attribuer à Champollion ou à Mariette ? |
| `2026-12-02_4627ea8a_nojudge_r2` | `ball-great-astronomers` | `faithfulness` | Which of the following were achievements of Hipparchus, the astronomer who lived and worked around 160 BC? |
| `2026-12-02_4627ea8a_nojudge_r2` | `maspero-egyptologie` | `faithfulness` | Dans l'organisation des travaux de la Mission archéologique du Caire placée sous la direction de Maspero, quelles affec… |
| `2026-12-02_4627ea8a_nojudge_r2` | `thiers-revolution` | `faithfulness` | Quel signe distinctif la milice bourgeoise parisienne devait-elle porter selon le plan d'armement établi le lundi matin… |
| `2026-12-02_4627ea8a_nojudge_r2` | `maspero-egyptologie` | `faithfulness` | Parmi les ouvrages de vulgarisation de M. Maspero, lesquels ont été publiés avec l'année indiquée ? |
| `2026-12-02_4627ea8a_nojudge_r1` | `ball-great-astronomers` | `faithfulness` | Which statements about the letters exchanged between Galileo and his daughter Sister Maria Celeste are correct? |
| `2026-12-02_4627ea8a_nojudge_r1` | `ball-great-astronomers` | `faithfulness` | Which two achievements are credited to the astronomer Hipparchus in the early history of astronomy? |
| `2026-12-02_4627ea8a_nojudge_r2` | `thiers-revolution` | `faithfulness` | Lors de la séance royale du 23 juin 1789, quelles positions le roi exprime-t-il à propos des droits féodaux et de son r… |
| `2026-12-02_4627ea8a_nojudge_r1` | `ball-great-astronomers` | `faithfulness` | In Ptolemy's system, how long does the celestial sphere take to make one complete turn around the stationary earth? |
| `2026-12-02_4627ea8a_nojudge_r2` | `maspero-egyptologie` | `faithfulness` | Quel archéologue a succédé à M. Chassinat à la tête de l'Institut en juillet 1912, après la démission de ce dernier ? |
