# Rejeu du vérifieur, suite `long`

- Date : 2026-12-02
- Modèle : `openai/gpt-oss-120b`
- Raisonnement : défaut du modèle
- Sources : `2026-12-02_4627ea8a_nojudge_r1`, `2026-12-02_4627ea8a_nojudge_r2`
- Preuves : 8 passages par option
- Éléments rejoués : 175 / 175
- Erreurs : 1
- Sorties invalides du vérifieur : 0
- Accord avec la référence : 80.5 %
- Rejets critiques manqués : 14
- Rejets en plus : 14
- Coût total : 0.158410 $
- Coût par vérification : 0.000897 $
- Tokens d'entrée par appel : 4633
- Tokens de sortie par appel : 1230
- Latence de l'appel p50 / p95 : 4.9 s / 7.0 s (délai par appel : 180 s)
- Plafond : 0.1800 $ (non atteint)

## Rejets de référence par motif

| Motif | Rejets de référence | Rattrapés |
|---|---|---|
| `difficulty_matches` | 21 | 14 |
| `distractors_plausible` | 18 | 12 |
| `key_exact` | 50 | 36 |

## Rejets en plus par motif

| Motif | Rejets |
|---|---|
| `difficulty_matches` | 3 |
| `distractors_plausible` | 4 |
| `key_exact` | 10 |

## Rejets critiques manqués

| Source | Document | Motifs de référence | Énoncé |
|---|---|---|---|
| `2026-12-02_4627ea8a_nojudge_r1` | `thiers-revolution` | `distractors_plausible`, `key_exact` | Pourquoi l'assemblée, empêchée de siéger, a-t-elle choisi de prêter serment de ne pas se séparer plutôt que de se rendr… |
| `2026-12-02_4627ea8a_nojudge_r1` | `thiers-revolution` | `key_exact` | Lors de la séance où les troupes armées entourent la salle de l'assemblée, quel orateur propose de décréter l'inviolabi… |
| `2026-12-02_4627ea8a_nojudge_r1` | `thiers-revolution` | `distractors_plausible`, `key_exact` | Quel militaire avait reçu le commandement général des troupes qui approchaient de Paris à la veille de l'insurrection ? |
| `2026-12-02_4627ea8a_nojudge_r1` | `thiers-revolution` | `key_exact` | Lorsque le roi Louis XVI se rend devant l'Assemblée nationale au moment de la crise de Paris, de quelle manière sa déma… |
| `2026-12-02_4627ea8a_nojudge_r1` | `ball-great-astronomers` | `distractors_plausible`, `key_exact` | In 1572, which occurrence led the Danish astronomer Tycho Brahe to commit himself to astronomy as his life's work? |
| `2026-12-02_4627ea8a_nojudge_r1` | `ball-great-astronomers` | `distractors_plausible`, `key_exact` | In 1576, which Danish king offered the astronomer Tycho Brahe the Island of Hven so he could pursue his studies unmoles… |
| `2026-12-02_4627ea8a_nojudge_r1` | `ball-great-astronomers` | `difficulty_matches`, `key_exact` | Galileo wrote the Dialogue of the two Systems after the Pope had set conditions for its publication, such as a title pr… |
| `2026-12-02_4627ea8a_nojudge_r2` | `maspero-egyptologie` | `difficulty_matches`, `distractors_plausible`, `key_exact` | Quel poste occupe, depuis janvier 1915, l'auteur de l'ouvrage Histoire des religions et méthode comparative (deux éditi… |
| `2026-12-02_4627ea8a_nojudge_r2` | `maspero-egyptologie` | `key_exact` | Lors de leurs fouilles au bord du Nil, quelle découverte A.J. Reinach et Weill ont-ils faite ensemble à Coptos ? |
| `2026-12-02_4627ea8a_nojudge_r2` | `thiers-revolution` | `key_exact` | Comment le tiers-état se définissait-il lui-même pendant la session des états généraux de 1789, avant la vérification c… |
| `2026-12-02_4627ea8a_nojudge_r2` | `thiers-revolution` | `key_exact` | Pourquoi la cour et les premiers ordres se sont-ils rapprochés et ont-ils cherché ensemble à réprimer le tiers-état apr… |
| `2026-12-02_4627ea8a_nojudge_r2` | `ball-great-astronomers` | `key_exact` | Which of the following are true of the ancient astronomer Hipparchus, based on his documented work and life? |
| `2026-12-02_4627ea8a_nojudge_r2` | `ball-great-astronomers` | `key_exact` | Which of the following accomplishments are credited to the ancient astronomer Hipparchus, who worked at Rhodes around 1… |
| `2026-12-02_4627ea8a_nojudge_r2` | `ball-great-astronomers` | `key_exact` | Galileo's 1633 sentence imposed imprisonment on him, but the Church's aim in marking the offence in an emphatic way was… |
