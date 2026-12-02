# Rejeu du vérifieur, suite `mini`

- Date : 2026-12-02
- Modèle : `upstage/solar-mini4`
- Raisonnement : défaut du modèle
- Sources : `2026-12-01_9630741d_nojudge_r1`, `2026-12-01_9630741d_nojudge_r2`, `2026-12-01_9630741d_nojudge_r3`, `2026-12-01_5fcda47c_nojudge_r1`, `2026-12-01_5fcda47c_nojudge_r2`, `2026-12-01_5fcda47c_nojudge_r3`, `2026-12-01_5fcda47c`
- Éléments rejoués : 398 / 398
- Erreurs : 0
- Sorties invalides du vérifieur : 0
- Accord avec la référence : 61.1 %
- Rejets critiques manqués : 30
- Rejets en plus : 1
- Coût total : 0.090545 $
- Coût par vérification : 0.000223 $
- Tokens de sortie par appel : 546
- Plafond : 0.3000 $ (non atteint)

## Rejets de référence par motif

| Motif | Rejets de référence | Rattrapés |
|---|---|---|
| `difficulty_matches` | 95 | 1 |
| `distractors_plausible` | 72 | 1 |
| `faithfulness` | 6 | 0 |
| `key_exact` | 30 | 1 |
| `self_contained` | 3 | 0 |

## Rejets en plus par motif

| Motif | Rejets |
|---|---|
| `key_exact` | 1 |

## Rejets critiques manqués

| Source | Document | Motifs de référence | Énoncé |
|---|---|---|---|
| `2026-12-01_9630741d_nojudge_r1` | `revolution-francaise` | `distractors_plausible`, `key_exact` | Pourquoi le tiers état réclamait-il un vote par tête lors des états généraux de 1789 ? |
| `2026-12-01_9630741d_nojudge_r1` | `photosynthese` | `distractors_plausible`, `key_exact` | Dans l'hémisphère nord, pourquoi la quantité de dioxyde de carbone de l'atmosphère baisse-t-elle légèrement chaque été ? |
| `2026-12-01_9630741d_nojudge_r2` | `revolution-francaise` | `distractors_plausible`, `key_exact` | Parmi les affirmations suivantes sur des événements de l'année 1789 en France, lesquelles sont exactes ? |
| `2026-12-01_9630741d_nojudge_r2` | `revolution-francaise` | `distractors_plausible`, `key_exact` | Quelle réaction l'exécution de Louis XVI, le 21 janvier 1793, provoque-t-elle chez les puissances étrangères ? |
| `2026-12-01_9630741d_nojudge_r2` | `photosynthese` | `faithfulness` | Un jeune saule gagne environ soixante-quatre kilogrammes en cinq ans, alors que la terre de son pot perd presque toute … |
| `2026-12-01_9630741d_nojudge_r2` | `photosynthese` | `difficulty_matches`, `key_exact` | Un végétal ferme ses stomates en pleine journée pour limiter la perte d'eau. Quelle est la conséquence la plus directe … |
| `2026-12-01_9630741d_nojudge_r3` | `revolution-francaise` | `key_exact` | Pourquoi la mauvaise récolte de 1788 a-t-elle pesé plus lourdement sur le tiers état que sur les privilégiés, au point … |
| `2026-12-01_9630741d_nojudge_r3` | `revolution-francaise` | `distractors_plausible`, `key_exact` | Parmi les affirmations suivantes sur les origines de la crise qui mène à la réunion des états généraux de 1789, lesquel… |
| `2026-12-01_9630741d_nojudge_r3` | `revolution-francaise` | `difficulty_matches`, `distractors_plausible`, `key_exact` | Parmi les affirmations suivantes sur les idées politiques et les conditions de vie à la veille de la Révolution, lesque… |
| `2026-12-01_9630741d_nojudge_r3` | `revolution-francaise` | `distractors_plausible`, `key_exact` | Parmi les affirmations suivantes sur la prise de la Bastille le 14 juillet 1789, lesquelles sont exactes ? |
| `2026-12-01_9630741d_nojudge_r3` | `revolution-francaise` | `distractors_plausible`, `key_exact` | Pourquoi le soutien au nouveau régime révolutionnaire s'est-il durablement affaibli dans certaines régions de l'ouest d… |
| `2026-12-01_9630741d_nojudge_r3` | `revolution-francaise` | `difficulty_matches`, `distractors_plausible`, `key_exact` | Quel événement, survenu en novembre 1799, a renversé le régime en place depuis 1795 et permis à Bonaparte de prendre le… |
| `2026-12-01_9630741d_nojudge_r3` | `plate-tectonics` | `difficulty_matches`, `distractors_plausible`, `key_exact` | A coastal city sits on a subduction zone, where one tectonic plate slides under another and produces the largest earthq… |
| `2026-12-01_9630741d_nojudge_r3` | `photosynthese` | `difficulty_matches`, `key_exact` | Joseph Priestley a montré en 1771 qu'une plante pouvait renouveler l'air vicié par la combustion d'une bougie. Quelle e… |
| `2026-12-01_5fcda47c_nojudge_r1` | `revolution-francaise` | `distractors_plausible`, `faithfulness`, `key_exact` | Pourquoi le tiers état réclame-t-il un vote par tête lors de l'ouverture des états généraux en 1789 ? |
| `2026-12-01_5fcda47c_nojudge_r1` | `plate-tectonics` | `difficulty_matches`, `distractors_plausible`, `key_exact` | A chain of volcanic islands lies in the middle of an ocean, far from any plate edge. The island at one end is still act… |
| `2026-12-01_5fcda47c_nojudge_r2` | `revolution-francaise` | `distractors_plausible`, `key_exact` | Aux états généraux de 1789, le tiers état réclame le vote par tête plutôt que le vote par ordre. Quelle raison, fondée … |
| `2026-12-01_5fcda47c_nojudge_r2` | `how-vaccines-work` | `difficulty_matches`, `faithfulness`, `key_exact` | A toddler with a severely weakened immune system needs protection against measles. Which vaccine approach best fits thi… |
| `2026-12-01_5fcda47c_nojudge_r3` | `revolution-francaise` | `distractors_plausible`, `key_exact` | Quel lien explique le mieux la convocation des états généraux de 1789 par Louis XVI en lien avec la guerre d'indépendan… |
| `2026-12-01_5fcda47c_nojudge_r3` | `revolution-francaise` | `key_exact` | Quels événements sont décrits comme ayant eu lieu lors de la révolte parisienne du 14 juillet 1789 ou en lien avec elle… |
| `2026-12-01_5fcda47c_nojudge_r3` | `revolution-francaise` | `key_exact` | Pourquoi la Constitution civile du clergé provoque-t-elle une division au sein du clergé en 1790 ? |
| `2026-12-01_5fcda47c_nojudge_r3` | `revolution-francaise` | `difficulty_matches`, `distractors_plausible`, `key_exact` | Pourquoi le Directoire, régime fragile, se tournait-il de plus en plus vers l'armée ? |
| `2026-12-01_5fcda47c_nojudge_r3` | `revolution-francaise` | `key_exact` | Quelles affirmations décrivent exactement le parcours de l'abolition de l'esclavage en France entre 1794 et 1848 ? |
| `2026-12-01_5fcda47c_nojudge_r3` | `plate-tectonics` | `key_exact` | Why can tectonic plates move over the layer beneath them even though that layer is not molten? |
| `2026-12-01_5fcda47c_nojudge_r3` | `photosynthese` | `faithfulness`, `key_exact` | Lorsqu'une bougie qui brûle vicie l'air d'un récipient contenant une plante, quelle conclusion peut-on tirer sur les co… |
| `2026-12-01_5fcda47c_nojudge_r3` | `how-vaccines-work` | `difficulty_matches`, `faithfulness`, `key_exact` | A severely immunocompromised patient needs protection against measles. Which vaccine approach is the most appropriate c… |
| `2026-12-01_5fcda47c` | `revolution-francaise` | `difficulty_matches`, `faithfulness`, `key_exact` | Pourquoi le tiers état réclame-t-il le vote par tête lors de l'ouverture des états généraux de 1789 ? |
| `2026-12-01_5fcda47c` | `photosynthese` | `distractors_plausible`, `key_exact` | Pourquoi une plante en climat chaud et sec, comme le maïs ou la canne à sucre, perd-elle moins de matière lors de la ph… |
| `2026-12-01_5fcda47c` | `photosynthese` | `distractors_plausible`, `key_exact` | Selon les mesures du dioxyde de carbone atmosphérique, pourquoi la quantité de CO2 dans l'hémisphère nord diminue-t-ell… |
| `2026-12-01_5fcda47c` | `photosynthese` | `key_exact` | Dans l'expérience du saule planté au dix-septième siècle par un médecin flamand, l'arbre prend environ soixante-quatre … |
