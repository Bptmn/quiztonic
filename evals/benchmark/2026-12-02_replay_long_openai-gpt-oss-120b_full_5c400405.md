# Rejeu du vérifieur, suite `long`

- Date : 2026-12-02
- Modèle : `openai/gpt-oss-120b`
- Raisonnement : défaut du modèle
- Sources : `2026-12-02_4627ea8a_nojudge_r1`, `2026-12-02_4627ea8a_nojudge_r2`
- Preuves : document entier
- Éléments rejoués : 175 / 175
- Erreurs : 6
- Sorties invalides du vérifieur : 0
- Accord avec la référence : 79.3 %
- Rejets critiques manqués : 22
- Rejets en plus : 8
- Coût total : 0.425982 $
- Coût par vérification : 0.002511 $
- Tokens d'entrée par appel : 27138
- Tokens de sortie par appel : 1154
- Latence de l'appel p50 / p95 : 5.3 s / 11.1 s (délai par appel : 180 s)
- Plafond : 0.5500 $ (non atteint)

## Rejets de référence par motif

| Motif | Rejets de référence | Rattrapés |
|---|---|---|
| `difficulty_matches` | 21 | 16 |
| `distractors_plausible` | 15 | 6 |
| `key_exact` | 46 | 24 |

## Rejets en plus par motif

| Motif | Rejets |
|---|---|
| `difficulty_matches` | 2 |
| `distractors_plausible` | 2 |
| `key_exact` | 4 |

## Rejets critiques manqués

| Source | Document | Motifs de référence | Énoncé |
|---|---|---|---|
| `2026-12-02_4627ea8a_nojudge_r1` | `thiers-revolution` | `distractors_plausible`, `key_exact` | Pourquoi les députés, après la fermeture de la salle des états, ont-ils décidé de se réunir dans la salle du jeu de pau… |
| `2026-12-02_4627ea8a_nojudge_r1` | `thiers-revolution` | `key_exact` | Lors de la séance où les troupes armées entourent la salle de l'assemblée, quel orateur propose de décréter l'inviolabi… |
| `2026-12-02_4627ea8a_nojudge_r1` | `thiers-revolution` | `key_exact` | Pourquoi les soldats et sous-officiers des gardes-françaises étaient-ils mécontents de leur situation à Paris et à Vers… |
| `2026-12-02_4627ea8a_nojudge_r1` | `thiers-revolution` | `distractors_plausible`, `key_exact` | Quel militaire avait reçu le commandement général des troupes qui approchaient de Paris à la veille de l'insurrection ? |
| `2026-12-02_4627ea8a_nojudge_r1` | `thiers-revolution` | `key_exact` | Lorsque le roi Louis XVI se rend devant l'Assemblée nationale au moment de la crise de Paris, de quelle manière sa déma… |
| `2026-12-02_4627ea8a_nojudge_r1` | `ball-great-astronomers` | `key_exact` | Why did Ptolemy's astronomical theory, built on combinations of circular movements, seem so convincing to people for ma… |
| `2026-12-02_4627ea8a_nojudge_r1` | `ball-great-astronomers` | `distractors_plausible`, `key_exact` | In 1572, which occurrence led the Danish astronomer Tycho Brahe to commit himself to astronomy as his life's work? |
| `2026-12-02_4627ea8a_nojudge_r2` | `maspero-egyptologie` | `distractors_plausible`, `key_exact` | Quel apport majeur Maspero a-t-il eu pour les travaux des égyptologues de son époque ? |
| `2026-12-02_4627ea8a_nojudge_r2` | `maspero-egyptologie` | `key_exact` | Lors de leurs fouilles au bord du Nil, quelle découverte A.J. Reinach et Weill ont-ils faite ensemble à Coptos ? |
| `2026-12-02_4627ea8a_nojudge_r2` | `maspero-egyptologie` | `distractors_plausible`, `key_exact` | Pourquoi la génération d'égyptologues française de la fin du XIXe siècle a-t-elle obtenu une reconnaissance de préséanc… |
| `2026-12-02_4627ea8a_nojudge_r2` | `thiers-revolution` | `key_exact` | Comment le tiers-état se définissait-il lui-même pendant la session des états généraux de 1789, avant la vérification c… |
| `2026-12-02_4627ea8a_nojudge_r2` | `thiers-revolution` | `distractors_plausible`, `key_exact` | Pourquoi l'assemblée a-t-elle décidé de maintenir la perception des impôts, pourtant établis sans le consentement natio… |
| `2026-12-02_4627ea8a_nojudge_r2` | `thiers-revolution` | `key_exact` | Pourquoi la cour et les premiers ordres se sont-ils rapprochés et ont-ils cherché ensemble à réprimer le tiers-état apr… |
| `2026-12-02_4627ea8a_nojudge_r2` | `thiers-revolution` | `key_exact` | Pourquoi les électeurs parisiens, répartis en soixante districts, ont-ils refusé de se séparer après les élections de 1… |
| `2026-12-02_4627ea8a_nojudge_r2` | `thiers-revolution` | `key_exact` | Lorsque Louis XVI se présente devant l'assemblée venue à sa rencontre, comment répond-il aux méfiances que les députés … |
| `2026-12-02_4627ea8a_nojudge_r2` | `thiers-revolution` | `distractors_plausible`, `key_exact` | Au moment où la députation de l'assemblée allait rejoindre le roi, on annonce que le souverain arrive de lui-même, sans… |
| `2026-12-02_4627ea8a_nojudge_r2` | `ball-great-astronomers` | `key_exact` | Which of the following are true of the ancient astronomer Hipparchus, based on his documented work and life? |
| `2026-12-02_4627ea8a_nojudge_r2` | `ball-great-astronomers` | `difficulty_matches`, `distractors_plausible`, `key_exact` | Hipparchus concluded that the equinoxes shift slowly against the background stars. By his reckoning, how long would the… |
| `2026-12-02_4627ea8a_nojudge_r2` | `ball-great-astronomers` | `key_exact` | Which of the following facts about Galileo's birth and early university study are correct? |
| `2026-12-02_4627ea8a_nojudge_r2` | `ball-great-astronomers` | `key_exact` | Galileo was privately admonished in 1616 about the Copernican doctrine, yet he was later condemned for publishing his D… |
| `2026-12-02_4627ea8a_nojudge_r2` | `ball-great-astronomers` | `key_exact` | Under the sentence of 1633, what was the condition under which the harsher penalties imposed on Galileo for suspected h… |
| `2026-12-02_4627ea8a_nojudge_r2` | `ball-great-astronomers` | `key_exact` | Galileo's 1633 sentence imposed imprisonment on him, but the Church's aim in marking the offence in an emphatic way was… |
