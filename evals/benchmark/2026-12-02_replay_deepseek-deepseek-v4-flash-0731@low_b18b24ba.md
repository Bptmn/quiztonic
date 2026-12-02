# Rejeu du vérifieur, suite `mini`

- Date : 2026-12-02
- Modèle : `deepseek/deepseek-v4-flash-0731`
- Raisonnement : low
- Sources : `2026-12-01_9630741d_nojudge_r1`, `2026-12-01_9630741d_nojudge_r2`, `2026-12-01_9630741d_nojudge_r3`, `2026-12-01_5fcda47c_nojudge_r1`, `2026-12-01_5fcda47c_nojudge_r2`, `2026-12-01_5fcda47c_nojudge_r3`, `2026-12-01_5fcda47c`
- Éléments rejoués : 398 / 398
- Erreurs : 6
- Sorties invalides du vérifieur : 0
- Accord avec la référence : 70.9 %
- Rejets critiques manqués : 17
- Rejets en plus : 11
- Coût total : 0.227755 $
- Coût par vérification : 0.000576 $
- Tokens de sortie par appel : 1488
- Plafond : 0.3000 $ (non atteint)

## Rejets de référence par motif

| Motif | Rejets de référence | Rattrapés |
|---|---|---|
| `difficulty_matches` | 93 | 37 |
| `distractors_plausible` | 70 | 16 |
| `faithfulness` | 5 | 1 |
| `key_exact` | 27 | 11 |
| `self_contained` | 3 | 1 |

## Rejets en plus par motif

| Motif | Rejets |
|---|---|
| `difficulty_matches` | 2 |
| `distractors_plausible` | 2 |
| `key_exact` | 6 |
| `self_contained` | 1 |

## Rejets critiques manqués

| Source | Document | Motifs de référence | Énoncé |
|---|---|---|---|
| `2026-12-01_9630741d_nojudge_r1` | `revolution-francaise` | `distractors_plausible`, `key_exact` | Pourquoi le tiers état réclamait-il un vote par tête lors des états généraux de 1789 ? |
| `2026-12-01_9630741d_nojudge_r1` | `photosynthese` | `distractors_plausible`, `key_exact` | Dans l'hémisphère nord, pourquoi la quantité de dioxyde de carbone de l'atmosphère baisse-t-elle légèrement chaque été ? |
| `2026-12-01_9630741d_nojudge_r2` | `revolution-francaise` | `distractors_plausible`, `key_exact` | Parmi les affirmations suivantes sur des événements de l'année 1789 en France, lesquelles sont exactes ? |
| `2026-12-01_9630741d_nojudge_r2` | `revolution-francaise` | `distractors_plausible`, `key_exact` | Quelle réaction l'exécution de Louis XVI, le 21 janvier 1793, provoque-t-elle chez les puissances étrangères ? |
| `2026-12-01_9630741d_nojudge_r2` | `photosynthese` | `faithfulness` | Un jeune saule gagne environ soixante-quatre kilogrammes en cinq ans, alors que la terre de son pot perd presque toute … |
| `2026-12-01_9630741d_nojudge_r3` | `revolution-francaise` | `distractors_plausible`, `key_exact` | Parmi les affirmations suivantes sur la prise de la Bastille le 14 juillet 1789, lesquelles sont exactes ? |
| `2026-12-01_9630741d_nojudge_r3` | `revolution-francaise` | `difficulty_matches`, `distractors_plausible`, `key_exact` | Quel événement, survenu en novembre 1799, a renversé le régime en place depuis 1795 et permis à Bonaparte de prendre le… |
| `2026-12-01_9630741d_nojudge_r3` | `photosynthese` | `difficulty_matches`, `key_exact` | Joseph Priestley a montré en 1771 qu'une plante pouvait renouveler l'air vicié par la combustion d'une bougie. Quelle e… |
| `2026-12-01_5fcda47c_nojudge_r2` | `revolution-francaise` | `distractors_plausible`, `key_exact` | Aux états généraux de 1789, le tiers état réclame le vote par tête plutôt que le vote par ordre. Quelle raison, fondée … |
| `2026-12-01_5fcda47c_nojudge_r2` | `how-vaccines-work` | `difficulty_matches`, `faithfulness`, `key_exact` | A toddler with a severely weakened immune system needs protection against measles. Which vaccine approach best fits thi… |
| `2026-12-01_5fcda47c_nojudge_r3` | `revolution-francaise` | `distractors_plausible`, `key_exact` | Quel lien explique le mieux la convocation des états généraux de 1789 par Louis XVI en lien avec la guerre d'indépendan… |
| `2026-12-01_5fcda47c_nojudge_r3` | `revolution-francaise` | `difficulty_matches`, `distractors_plausible`, `key_exact` | Pourquoi le Directoire, régime fragile, se tournait-il de plus en plus vers l'armée ? |
| `2026-12-01_5fcda47c_nojudge_r3` | `revolution-francaise` | `key_exact` | Quelles affirmations décrivent exactement le parcours de l'abolition de l'esclavage en France entre 1794 et 1848 ? |
| `2026-12-01_5fcda47c_nojudge_r3` | `plate-tectonics` | `key_exact` | Why can tectonic plates move over the layer beneath them even though that layer is not molten? |
| `2026-12-01_5fcda47c_nojudge_r3` | `photosynthese` | `faithfulness`, `key_exact` | Lorsqu'une bougie qui brûle vicie l'air d'un récipient contenant une plante, quelle conclusion peut-on tirer sur les co… |
| `2026-12-01_5fcda47c_nojudge_r3` | `how-vaccines-work` | `difficulty_matches`, `faithfulness`, `key_exact` | A severely immunocompromised patient needs protection against measles. Which vaccine approach is the most appropriate c… |
| `2026-12-01_5fcda47c` | `photosynthese` | `key_exact` | Dans l'expérience du saule planté au dix-septième siècle par un médecin flamand, l'arbre prend environ soixante-quatre … |
