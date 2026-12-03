# Rejeu du vérifieur, suite `long`

- Date : 2026-12-02
- Modèle : `openai/gpt-oss-120b`
- Raisonnement : défaut du modèle
- Sources : `2026-12-02_4627ea8a_nojudge_r1`, `2026-12-02_4627ea8a_nojudge_r2`
- Preuves : 3 passages par option
- Éléments rejoués : 175 / 175
- Erreurs : 0
- Sorties invalides du vérifieur : 0
- Accord avec la référence : 82.3 %
- Rejets critiques manqués : 12
- Rejets en plus : 16
- Coût total : 0.110106 $
- Coût par vérification : 0.000616 $
- Tokens d'entrée par appel : 2702
- Tokens de sortie par appel : 1113
- Latence de l'appel p50 / p95 : 5.2 s / 8.4 s (délai par appel : 180 s)
- Plafond : 0.1500 $ (non atteint)

## Rejets de référence par motif

| Motif | Rejets de référence | Rattrapés |
|---|---|---|
| `difficulty_matches` | 21 | 18 |
| `distractors_plausible` | 18 | 15 |
| `key_exact` | 50 | 38 |

## Rejets en plus par motif

| Motif | Rejets |
|---|---|
| `difficulty_matches` | 3 |
| `distractors_plausible` | 4 |
| `faithfulness` | 1 |
| `key_exact` | 12 |
| `self_contained` | 3 |

## Rejets critiques manqués

| Source | Document | Motifs de référence | Énoncé |
|---|---|---|---|
| `2026-12-02_4627ea8a_nojudge_r1` | `thiers-revolution` | `distractors_plausible`, `key_exact` | Pourquoi les députés, après la fermeture de la salle des états, ont-ils décidé de se réunir dans la salle du jeu de pau… |
| `2026-12-02_4627ea8a_nojudge_r1` | `thiers-revolution` | `key_exact` | Lors de la séance où les troupes armées entourent la salle de l'assemblée, quel orateur propose de décréter l'inviolabi… |
| `2026-12-02_4627ea8a_nojudge_r1` | `ball-great-astronomers` | `key_exact` | Which penalty was imposed on Galileo by the Inquisition's 1633 sentence, apart from the requirement to make a formal ab… |
| `2026-12-02_4627ea8a_nojudge_r2` | `maspero-egyptologie` | `key_exact` | Quel poste occupe, à partir de janvier 1915, l'égyptologue qui a publié en 1912-1913 un livre discuté sur l'histoire de… |
| `2026-12-02_4627ea8a_nojudge_r2` | `maspero-egyptologie` | `key_exact` | Lors de leurs fouilles au bord du Nil, quelle découverte A.J. Reinach et Weill ont-ils faite ensemble à Coptos ? |
| `2026-12-02_4627ea8a_nojudge_r2` | `maspero-egyptologie` | `distractors_plausible`, `key_exact` | Pourquoi la génération d'égyptologues française de la fin du XIXe siècle a-t-elle obtenu une reconnaissance de préséanc… |
| `2026-12-02_4627ea8a_nojudge_r2` | `thiers-revolution` | `key_exact` | Comment le tiers-état se définissait-il lui-même pendant la session des états généraux de 1789, avant la vérification c… |
| `2026-12-02_4627ea8a_nojudge_r2` | `thiers-revolution` | `key_exact` | Lorsque Louis XVI se présente devant l'assemblée venue à sa rencontre, comment répond-il aux méfiances que les députés … |
| `2026-12-02_4627ea8a_nojudge_r2` | `ball-great-astronomers` | `key_exact` | Which of the following are true of the ancient astronomer Hipparchus, based on his documented work and life? |
| `2026-12-02_4627ea8a_nojudge_r2` | `ball-great-astronomers` | `key_exact` | Which of the following facts about Galileo's birth and early university study are correct? |
| `2026-12-02_4627ea8a_nojudge_r2` | `ball-great-astronomers` | `key_exact` | Under the sentence of 1633, what was the condition under which the harsher penalties imposed on Galileo for suspected h… |
| `2026-12-02_4627ea8a_nojudge_r2` | `ball-great-astronomers` | `key_exact` | Galileo's 1633 sentence imposed imprisonment on him, but the Church's aim in marking the offence in an emphatic way was… |
