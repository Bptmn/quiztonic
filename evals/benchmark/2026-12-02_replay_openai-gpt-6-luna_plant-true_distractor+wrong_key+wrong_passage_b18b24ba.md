# Rejeu du vérifieur, suite `mini`

- Date : 2026-12-02
- Modèle : `openai/gpt-6-luna`
- Raisonnement : défaut du modèle
- Sources : `2026-12-01_9630741d_nojudge_r1`, `2026-12-01_9630741d_nojudge_r2`, `2026-12-01_9630741d_nojudge_r3`, `2026-12-01_5fcda47c_nojudge_r1`, `2026-12-01_5fcda47c_nojudge_r2`, `2026-12-01_5fcda47c_nojudge_r3`, `2026-12-01_5fcda47c`
- Éléments rejoués : 148 / 148
- Erreurs : 0
- Sorties invalides du vérifieur : 0
- Accord avec la référence : 73.0 %
- Rejets critiques manqués : 40
- Rejets en plus : 0
- Coût total : 0.114821 $
- Coût par vérification : 0.000771 $
- Tokens de sortie par appel : 1016
- Plafond : 0.1500 $ (non atteint)

## Rejets de référence par motif

| Motif | Rejets de référence | Rattrapés |
|---|---|---|
| `faithfulness` | 50 | 10 |
| `key_exact` | 98 | 98 |

## Défauts plantés

Le taux de détection de `wrong_passage` est une borne basse : le passage voisin peut encore étayer la réponse (les passages se recouvrent de 150 caractères et seuls les extraits sont exclus, pas les paraphrases) et les preuves que le vérifieur récupère dans tout le document peuvent contenir le passage d'origine.

| Défaut | Éléments | Détectés | Détectés avec le motif attendu |
|---|---|---|---|
| `wrong_key` | 50 | 50 | 50 |
| `true_distractor` | 48 | 48 | 48 |
| `wrong_passage` | 50 | 10 | 4 |

Distance moyenne du passage voisin pour `wrong_passage` : 1.06 passage(s).

## Rejets critiques manqués

| Source | Document | Motifs de référence | Énoncé |
|---|---|---|---|
| `2026-12-01_9630741d_nojudge_r3` | `how-vaccines-work` | `faithfulness` | Which description best matches the role of B cells in the adaptive immune response? |
| `2026-12-01_9630741d_nojudge_r2` | `photosynthese` | `faithfulness` | Dans la photosynthèse, où a lieu la phase claire et de quoi dépend-elle directement ? |
| `2026-12-01_5fcda47c_nojudge_r1` | `how-vaccines-work` | `faithfulness` | A company wants to know whether a newly developed vaccine actually protects people from illness before regulators appro… |
| `2026-12-01_9630741d_nojudge_r2` | `plate-tectonics` | `faithfulness` | Why does the chain of Hawaiian islands become older with increasing distance from the currently active hotspot? |
| `2026-12-01_5fcda47c` | `revolution-francaise` | `faithfulness` | Quel texte la Assemblée constituante adopte-t-elle le 26 août 1789 ? |
| `2026-12-01_9630741d_nojudge_r3` | `photosynthese` | `faithfulness` | Pourquoi la quantité de dioxyde de carbone de l'atmosphère diminue-t-elle légèrement chaque été dans l'hémisphère nord ? |
| `2026-12-01_5fcda47c_nojudge_r2` | `revolution-francaise` | `faithfulness` | Concernant le statut de l'esclavage en France après la Révolution, quelles affirmations sont exactes ? |
| `2026-12-01_9630741d_nojudge_r2` | `revolution-francaise` | `faithfulness` | Parmi les affirmations suivantes sur les événements de 1789 en France, lesquelles sont exactes ? |
| `2026-12-01_9630741d_nojudge_r3` | `photosynthese` | `faithfulness` | Lors de la photolyse de l'eau pendant la phase claire de la photosynthèse, quel gaz est libéré par les plantes ? |
| `2026-12-01_9630741d_nojudge_r3` | `plate-tectonics` | `faithfulness` | Which geological setting produces the largest earthquakes, known as megathrust quakes? |
| `2026-12-01_9630741d_nojudge_r1` | `how-vaccines-work` | `faithfulness` | A manufacturer is designing a vaccine against a bacterium whose protective target is a sugar on its surface, for infant… |
| `2026-12-01_5fcda47c_nojudge_r2` | `plate-tectonics` | `faithfulness` | Which conclusions about the seafloor follow from combining the magnetic evidence with the evidence on the age of oceani… |
| `2026-12-01_5fcda47c` | `how-vaccines-work` | `faithfulness` | A health team wants to find out whether a vaccine that has already been licensed and widely given causes a very rare pr… |
| `2026-12-01_9630741d_nojudge_r3` | `how-vaccines-work` | `faithfulness` | A vaccine candidate is being evaluated in a large trial where a group receives the vaccine and another receives a place… |
| `2026-12-01_5fcda47c` | `photosynthese` | `faithfulness` | Pourquoi la photosynthèse est-elle considérée comme la base de presque toutes les chaînes alimentaires ? |
| `2026-12-01_5fcda47c_nojudge_r1` | `plate-tectonics` | `faithfulness` | Which of the seven major tectonic plates is the largest of all? |
| `2026-12-01_5fcda47c_nojudge_r2` | `plate-tectonics` | `faithfulness` | Which measurement shows that the oldest oceanic crust sits far from any mid-ocean ridge, supporting the idea that the s… |
| `2026-12-01_5fcda47c_nojudge_r1` | `how-vaccines-work` | `faithfulness` | Which of the following statements about the immune system's memory after an infection or vaccination are correct? |
| `2026-12-01_5fcda47c_nojudge_r3` | `plate-tectonics` | `faithfulness` | Two large landmasses made of light, continental rock meet head-on at a plate boundary and neither sinks easily into the… |
| `2026-12-01_5fcda47c_nojudge_r3` | `photosynthese` | `faithfulness` | Comment nomme-t-on les organismes capables de fabriquer eux-mêmes leur matière organique à partir de substances minéral… |
| `2026-12-01_5fcda47c` | `revolution-francaise` | `faithfulness` | En 1789, pourquoi le vote par tête aurait-il permis au tiers état de peser sur une réforme fiscale que les privilégiés … |
| `2026-12-01_5fcda47c_nojudge_r2` | `revolution-francaise` | `faithfulness` | En quelle année l'Assemblée constituante a-t-elle adopté la Déclaration des droits de l'homme et du citoyen ? |
| `2026-12-01_5fcda47c_nojudge_r1` | `revolution-francaise` | `faithfulness` | Lors de sa tentative de fuite de Paris dans la nuit du 20 au 21 juin 1791, en quel lieu Louis XVI est-il reconnu et arr… |
| `2026-12-01_9630741d_nojudge_r3` | `plate-tectonics` | `faithfulness` | Which two observations, taken together, support the idea that new oceanic crust forms at mid-ocean ridges and then move… |
| `2026-12-01_5fcda47c_nojudge_r2` | `how-vaccines-work` | `faithfulness` | Which type of white blood cell finds and kills the body's own cells after a virus has taken over those cells? |
| `2026-12-01_9630741d_nojudge_r1` | `how-vaccines-work` | `faithfulness` | A virus has entered some of a person's own body cells. Which type of white blood cell is most directly responsible for … |
| `2026-12-01_5fcda47c_nojudge_r3` | `revolution-francaise` | `faithfulness` | Quelles transformations la Révolution française a-t-elle durablement introduites en France ? |
| `2026-12-01_5fcda47c_nojudge_r2` | `revolution-francaise` | `faithfulness` | Quelle est la cause la plus directe de la marche des Parisiennes sur Versailles les 5 et 6 octobre 1789, en reliant la … |
| `2026-12-01_9630741d_nojudge_r3` | `plate-tectonics` | `faithfulness` | Present-day oceanic crust is at most about 180 million years old, even though Pangaea began breaking apart roughly 200 … |
| `2026-12-01_9630741d_nojudge_r2` | `plate-tectonics` | `faithfulness` | Which of the following are gravity-driven mechanisms that researchers now think move tectonic plates? |
| `2026-12-01_9630741d_nojudge_r1` | `plate-tectonics` | `faithfulness` | At which type of plate boundary do two plates move apart, causing magma to rise and create new crust? |
| `2026-12-01_5fcda47c_nojudge_r1` | `how-vaccines-work` | `faithfulness` | A child receives a tetanus vaccine, and a booster dose is given years later. Which description best explains what the i… |
| `2026-12-01_5fcda47c_nojudge_r1` | `revolution-francaise` | `faithfulness` | Quelles conclusions peut-on tirer de la situation de la France à la veille de la réunion des états généraux de 1789 ? |
| `2026-12-01_9630741d_nojudge_r3` | `photosynthese` | `faithfulness` | Dans une feuille, comment s'appellent les petits orifices de l'épiderme qui laissent entrer le dioxyde de carbone et so… |
| `2026-12-01_9630741d_nojudge_r1` | `plate-tectonics` | `faithfulness` | What does the finding that ocean floor becomes older the farther it lies from mid-ocean ridges help establish? |
| `2026-12-01_9630741d_nojudge_r1` | `how-vaccines-work` | `faithfulness` | Which statements correctly describe the immune system's memory and its response when the body meets the same antigen ag… |
| `2026-12-01_9630741d_nojudge_r2` | `revolution-francaise` | `faithfulness` | Pourquoi les députés du tiers état se proclament-ils Assemblée nationale le 17 juin 1789 ? |
| `2026-12-01_9630741d_nojudge_r3` | `how-vaccines-work` | `faithfulness` | Which statements correctly describe what happens to messenger RNA vaccine instructions once they reach a person's cells? |
| `2026-12-01_5fcda47c_nojudge_r3` | `photosynthese` | `faithfulness` | Un cactus, plante adaptée à un climat chaud et sec, limite ses pertes d'eau grâce à une stratégie particulière de ses s… |
| `2026-12-01_5fcda47c_nojudge_r2` | `plate-tectonics` | `faithfulness` | Which layer of the Earth lies directly beneath the rigid lithosphere and is hot and weak enough to let the tectonic pla… |
