# Rejeu du vérifieur, suite `mini`

- Date : 2026-12-02
- Modèle : `openai/gpt-oss-120b`
- Raisonnement : défaut du modèle
- Sources : `2026-12-01_9630741d_nojudge_r1`, `2026-12-01_9630741d_nojudge_r2`, `2026-12-01_9630741d_nojudge_r3`, `2026-12-01_5fcda47c_nojudge_r1`, `2026-12-01_5fcda47c_nojudge_r2`, `2026-12-01_5fcda47c_nojudge_r3`, `2026-12-01_5fcda47c`
- Éléments rejoués : 398 / 398
- Erreurs : 3
- Sorties invalides du vérifieur : 0
- Accord avec la référence : 66.3 %
- Rejets critiques manqués : 14
- Rejets en plus : 26
- Coût total : 0.175036 $
- Coût par vérification : 0.000438 $
- Tokens de sortie par appel : 1109
- Plafond : 0.3000 $ (non atteint)

## Rejets de référence par motif

| Motif | Rejets de référence | Rattrapés |
|---|---|---|
| `difficulty_matches` | 95 | 32 |
| `distractors_plausible` | 72 | 25 |
| `faithfulness` | 6 | 2 |
| `key_exact` | 30 | 17 |
| `self_contained` | 3 | 0 |

## Rejets en plus par motif

| Motif | Rejets |
|---|---|
| `difficulty_matches` | 7 |
| `distractors_plausible` | 4 |
| `key_exact` | 16 |

## Rejets critiques manqués

| Source | Document | Motifs de référence | Énoncé |
|---|---|---|---|
| `2026-12-01_9630741d_nojudge_r1` | `revolution-francaise` | `distractors_plausible`, `key_exact` | Pourquoi le tiers état réclamait-il un vote par tête lors des états généraux de 1789 ? |
| `2026-12-01_9630741d_nojudge_r2` | `revolution-francaise` | `distractors_plausible`, `key_exact` | Parmi les affirmations suivantes sur des événements de l'année 1789 en France, lesquelles sont exactes ? |
| `2026-12-01_9630741d_nojudge_r2` | `revolution-francaise` | `distractors_plausible`, `key_exact` | Quelle réaction l'exécution de Louis XVI, le 21 janvier 1793, provoque-t-elle chez les puissances étrangères ? |
| `2026-12-01_9630741d_nojudge_r2` | `photosynthese` | `faithfulness` | Un jeune saule gagne environ soixante-quatre kilogrammes en cinq ans, alors que la terre de son pot perd presque toute … |
| `2026-12-01_9630741d_nojudge_r2` | `photosynthese` | `difficulty_matches`, `key_exact` | Un végétal ferme ses stomates en pleine journée pour limiter la perte d'eau. Quelle est la conséquence la plus directe … |
| `2026-12-01_9630741d_nojudge_r3` | `revolution-francaise` | `distractors_plausible`, `key_exact` | Parmi les affirmations suivantes sur les origines de la crise qui mène à la réunion des états généraux de 1789, lesquel… |
| `2026-12-01_9630741d_nojudge_r3` | `revolution-francaise` | `distractors_plausible`, `key_exact` | Parmi les affirmations suivantes sur la prise de la Bastille le 14 juillet 1789, lesquelles sont exactes ? |
| `2026-12-01_5fcda47c_nojudge_r2` | `how-vaccines-work` | `difficulty_matches`, `faithfulness`, `key_exact` | A toddler with a severely weakened immune system needs protection against measles. Which vaccine approach best fits thi… |
| `2026-12-01_5fcda47c_nojudge_r3` | `revolution-francaise` | `key_exact` | Quels événements sont décrits comme ayant eu lieu lors de la révolte parisienne du 14 juillet 1789 ou en lien avec elle… |
| `2026-12-01_5fcda47c_nojudge_r3` | `revolution-francaise` | `key_exact` | Quelles affirmations décrivent exactement le parcours de l'abolition de l'esclavage en France entre 1794 et 1848 ? |
| `2026-12-01_5fcda47c_nojudge_r3` | `plate-tectonics` | `key_exact` | Why can tectonic plates move over the layer beneath them even though that layer is not molten? |
| `2026-12-01_5fcda47c_nojudge_r3` | `photosynthese` | `faithfulness`, `key_exact` | Lorsqu'une bougie qui brûle vicie l'air d'un récipient contenant une plante, quelle conclusion peut-on tirer sur les co… |
| `2026-12-01_5fcda47c_nojudge_r3` | `how-vaccines-work` | `difficulty_matches`, `faithfulness`, `key_exact` | A severely immunocompromised patient needs protection against measles. Which vaccine approach is the most appropriate c… |
| `2026-12-01_5fcda47c` | `photosynthese` | `key_exact` | Dans l'expérience du saule planté au dix-septième siècle par un médecin flamand, l'arbre prend environ soixante-quatre … |
