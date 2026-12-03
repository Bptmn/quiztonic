# Rappel des preuves du vérifieur, suite `bench-v1`

- Date : 2026-12-03
- Modèle d'embeddings : `openai/text-embedding-3-small`
- Sources : `2026-12-03_full_4627ea8a_nojudge`
- Questions acceptées analysées : 359
- Candidates rejetées analysées : 151
- Coût (embeddings) : 0.012799 $

Une citation est trouvée si son passage, ou un autre passage qui contient l'extrait, figure dans l'union des k premiers passages des requêtes « énoncé + option ». Les passages cités sont toujours fournis au vérifieur à part : une citation manquée ne le prive donc pas de cette preuve, mais mesure ce que la recherche retrouve seule.

## Documents

| Document | Passages | Caractères | Questions |
|---|---|---|---|
| `mini-fr-revolution-francaise` | 11 | 9747 | 10 |
| `mini-en-plate-tectonics` | 12 | 9473 | 10 |
| `mini-fr-photosynthese` | 11 | 9750 | 8 |
| `mini-en-vaccines` | 9 | 8908 | 8 |
| `fiction-fr-archipel-kerstal` | 7 | 5197 | 10 |
| `fiction-en-halvren-tide-clock` | 4 | 3824 | 9 |
| `long-fr-maspero-egyptologie` | 63 | 56979 | 19 |
| `long-fr-thiers-revolution` | 97 | 90263 | 20 |
| `long-en-ball-great-astronomers` | 152 | 127675 | 20 |
| `hal-fr-magnetostatique` | 60 | 50275 | 10 |
| `hal-fr-pensee-economique` | 20 | 18197 | 8 |
| `mdn-fr-redirections` | 26 | 16392 | 8 |
| `zenodo-en-metadata-guide` | 26 | 23392 | 8 |
| `halshs-fr-sociologie-recherche` | 23 | 20793 | 8 |
| `anssi-fr-cybersecurite-startups` | 72 | 62084 | 12 |
| `dinum-fr-guide-ia-agents` | 91 | 78427 | 12 |
| `fiction-fr-glaciers-valdessie` | 15 | 7545 | 10 |
| `hal-fr-droit-notarial` | 101 | 77536 | 12 |
| `dumas-fr-grossesse-troubles` | 116 | 97213 | 12 |
| `hal-fr-cinetique-chimique` | 107 | 94798 | 12 |
| `hal-fr-financement-organisations` | 86 | 80382 | 12 |
| `halshs-fr-belle-epoque` | 66 | 61974 | 10 |
| `hal-fr-graphes-connaissances` | 15 | 13452 | 8 |
| `hal-fr-optimisation` | 137 | 110406 | 12 |
| `dumas-fr-lambert-memoire` | 108 | 99562 | 12 |
| `hal-fr-taln-amr` | 37 | 33575 | 10 |
| `datagouv-fr-si-vaccin` | 6 | 5096 | 6 |
| `datagouv-fr-programme-maternelle` | 98 | 95855 | 12 |
| `zenodo-en-model-cards` | 11 | 9488 | 6 |
| `acl-en-bert` | 67 | 63625 | 10 |
| `nist-en-sp1270` | 239 | 224996 | 18 |
| `ec-fr-etat-union-2026` | 61 | 56022 | 9 |
| `insee-fr-micro-entrepreneurs` | 31 | 25708 | 8 |

## Documents réels

| Portée | Méthode | k | Questions | Citations trouvées | Questions couvertes | Bonne réponse trouvée par sa requête | Passages envoyés | Caractères envoyés | Caractères du document |
|---|---|---|---|---|---|---|---|---|---|
| `all` | dense | 3 | 359 | 87.3 % | 83.0 % | 87.2 % | 4.4 | 4 518 | 70 027 |
| `all` | dense | 5 | 359 | 93.3 % | 90.5 % | 92.0 % | 7.0 | 7 115 | 70 027 |
| `all` | dense | 8 | 359 | 96.5 % | 94.4 % | 96.0 % | 10.5 | 10 708 | 70 027 |
| `all` | bm25 | 3 | 359 | 92.3 % | 89.4 % | 94.3 % | 4.8 | 4 937 | 70 027 |
| `all` | bm25 | 5 | 359 | 95.0 % | 92.8 % | 96.8 % | 7.6 | 7 946 | 70 027 |
| `all` | bm25 | 8 | 359 | 98.2 % | 97.8 % | 98.5 % | 11.6 | 12 107 | 70 027 |
| `all` | hybrid | 3 | 359 | 92.6 % | 89.4 % | 93.1 % | 4.5 | 4 726 | 70 027 |
| `all` | hybrid | 5 | 359 | 96.5 % | 94.7 % | 96.2 % | 7.3 | 7 589 | 70 027 |
| `all` | hybrid | 8 | 359 | 97.9 % | 97.2 % | 97.5 % | 11.1 | 11 544 | 70 027 |
| `mini-fr-revolution-francaise` | dense | 3 | 10 | 100.0 % | 100.0 % | 100.0 % | 3.9 | 3 562 | 9 842 |
| `mini-fr-revolution-francaise` | dense | 5 | 10 | 100.0 % | 100.0 % | 100.0 % | 6.2 | 5 795 | 9 842 |
| `mini-fr-revolution-francaise` | dense | 8 | 10 | 100.0 % | 100.0 % | 100.0 % | 9.2 | 8 326 | 9 842 |
| `mini-fr-revolution-francaise` | bm25 | 3 | 10 | 100.0 % | 100.0 % | 100.0 % | 4.7 | 4 331 | 9 842 |
| `mini-fr-revolution-francaise` | bm25 | 5 | 10 | 100.0 % | 100.0 % | 100.0 % | 7.1 | 6 590 | 9 842 |
| `mini-fr-revolution-francaise` | bm25 | 8 | 10 | 100.0 % | 100.0 % | 100.0 % | 9.7 | 8 913 | 9 842 |
| `mini-fr-revolution-francaise` | hybrid | 3 | 10 | 100.0 % | 100.0 % | 100.0 % | 4.8 | 4 461 | 9 842 |
| `mini-fr-revolution-francaise` | hybrid | 5 | 10 | 100.0 % | 100.0 % | 100.0 % | 6.6 | 6 156 | 9 842 |
| `mini-fr-revolution-francaise` | hybrid | 8 | 10 | 100.0 % | 100.0 % | 100.0 % | 9.6 | 8 876 | 9 842 |
| `mini-en-plate-tectonics` | dense | 3 | 10 | 100.0 % | 100.0 % | 100.0 % | 4.1 | 3 592 | 9 450 |
| `mini-en-plate-tectonics` | dense | 5 | 10 | 100.0 % | 100.0 % | 100.0 % | 6.4 | 5 441 | 9 450 |
| `mini-en-plate-tectonics` | dense | 8 | 10 | 100.0 % | 100.0 % | 100.0 % | 9.4 | 7 789 | 9 450 |
| `mini-en-plate-tectonics` | bm25 | 3 | 10 | 100.0 % | 100.0 % | 100.0 % | 4.2 | 3 674 | 9 450 |
| `mini-en-plate-tectonics` | bm25 | 5 | 10 | 100.0 % | 100.0 % | 100.0 % | 6.7 | 5 987 | 9 450 |
| `mini-en-plate-tectonics` | bm25 | 8 | 10 | 100.0 % | 100.0 % | 100.0 % | 9.7 | 8 503 | 9 450 |
| `mini-en-plate-tectonics` | hybrid | 3 | 10 | 100.0 % | 100.0 % | 100.0 % | 4.7 | 4 041 | 9 450 |
| `mini-en-plate-tectonics` | hybrid | 5 | 10 | 100.0 % | 100.0 % | 100.0 % | 6.5 | 5 569 | 9 450 |
| `mini-en-plate-tectonics` | hybrid | 8 | 10 | 100.0 % | 100.0 % | 100.0 % | 9.5 | 8 072 | 9 450 |
| `mini-fr-photosynthese` | dense | 3 | 8 | 100.0 % | 100.0 % | 100.0 % | 3.9 | 4 226 | 10 924 |
| `mini-fr-photosynthese` | dense | 5 | 8 | 100.0 % | 100.0 % | 100.0 % | 6.1 | 6 807 | 10 924 |
| `mini-fr-photosynthese` | dense | 8 | 8 | 100.0 % | 100.0 % | 100.0 % | 8.8 | 9 268 | 10 924 |
| `mini-fr-photosynthese` | bm25 | 3 | 8 | 93.3 % | 87.5 % | 100.0 % | 4.2 | 4 820 | 10 924 |
| `mini-fr-photosynthese` | bm25 | 5 | 8 | 93.3 % | 87.5 % | 100.0 % | 6.1 | 6 935 | 10 924 |
| `mini-fr-photosynthese` | bm25 | 8 | 8 | 100.0 % | 100.0 % | 100.0 % | 8.8 | 9 540 | 10 924 |
| `mini-fr-photosynthese` | hybrid | 3 | 8 | 93.3 % | 87.5 % | 100.0 % | 3.9 | 4 470 | 10 924 |
| `mini-fr-photosynthese` | hybrid | 5 | 8 | 100.0 % | 100.0 % | 100.0 % | 6.4 | 7 180 | 10 924 |
| `mini-fr-photosynthese` | hybrid | 8 | 8 | 100.0 % | 100.0 % | 100.0 % | 8.8 | 9 566 | 10 924 |
| `mini-en-vaccines` | dense | 3 | 8 | 100.0 % | 100.0 % | 100.0 % | 3.4 | 4 029 | 9 758 |
| `mini-en-vaccines` | dense | 5 | 8 | 100.0 % | 100.0 % | 100.0 % | 6.1 | 7 064 | 9 758 |
| `mini-en-vaccines` | dense | 8 | 8 | 100.0 % | 100.0 % | 100.0 % | 8.0 | 9 302 | 9 758 |
| `mini-en-vaccines` | bm25 | 3 | 8 | 100.0 % | 100.0 % | 100.0 % | 3.5 | 4 174 | 9 758 |
| `mini-en-vaccines` | bm25 | 5 | 8 | 100.0 % | 100.0 % | 100.0 % | 6.0 | 7 161 | 9 758 |
| `mini-en-vaccines` | bm25 | 8 | 8 | 100.0 % | 100.0 % | 100.0 % | 8.1 | 9 575 | 9 758 |
| `mini-en-vaccines` | hybrid | 3 | 8 | 100.0 % | 100.0 % | 100.0 % | 3.4 | 4 028 | 9 758 |
| `mini-en-vaccines` | hybrid | 5 | 8 | 100.0 % | 100.0 % | 100.0 % | 5.8 | 6 864 | 9 758 |
| `mini-en-vaccines` | hybrid | 8 | 8 | 100.0 % | 100.0 % | 100.0 % | 8.2 | 9 478 | 9 758 |
| `fiction-fr-archipel-kerstal` | dense | 3 | 10 | 83.3 % | 80.0 % | 100.0 % | 3.3 | 2 653 | 5 184 |
| `fiction-fr-archipel-kerstal` | dense | 5 | 10 | 100.0 % | 100.0 % | 100.0 % | 5.5 | 4 272 | 5 184 |
| `fiction-fr-archipel-kerstal` | dense | 8 | 10 | 100.0 % | 100.0 % | 100.0 % | 7.0 | 5 184 | 5 184 |
| `fiction-fr-archipel-kerstal` | bm25 | 3 | 10 | 94.4 % | 90.0 % | 100.0 % | 4.5 | 3 727 | 5 184 |
| `fiction-fr-archipel-kerstal` | bm25 | 5 | 10 | 100.0 % | 100.0 % | 100.0 % | 5.7 | 4 608 | 5 184 |
| `fiction-fr-archipel-kerstal` | bm25 | 8 | 10 | 100.0 % | 100.0 % | 100.0 % | 7.0 | 5 184 | 5 184 |
| `fiction-fr-archipel-kerstal` | hybrid | 3 | 10 | 88.9 % | 90.0 % | 100.0 % | 4.1 | 3 306 | 5 184 |
| `fiction-fr-archipel-kerstal` | hybrid | 5 | 10 | 100.0 % | 100.0 % | 100.0 % | 5.7 | 4 629 | 5 184 |
| `fiction-fr-archipel-kerstal` | hybrid | 8 | 10 | 100.0 % | 100.0 % | 100.0 % | 7.0 | 5 184 | 5 184 |
| `fiction-en-halvren-tide-clock` | dense | 3 | 9 | 100.0 % | 100.0 % | 100.0 % | 3.3 | 3 209 | 3 860 |
| `fiction-en-halvren-tide-clock` | dense | 5 | 9 | 100.0 % | 100.0 % | 100.0 % | 4.0 | 3 860 | 3 860 |
| `fiction-en-halvren-tide-clock` | dense | 8 | 9 | 100.0 % | 100.0 % | 100.0 % | 4.0 | 3 860 | 3 860 |
| `fiction-en-halvren-tide-clock` | bm25 | 3 | 9 | 100.0 % | 100.0 % | 100.0 % | 3.3 | 3 220 | 3 860 |
| `fiction-en-halvren-tide-clock` | bm25 | 5 | 9 | 100.0 % | 100.0 % | 100.0 % | 4.0 | 3 860 | 3 860 |
| `fiction-en-halvren-tide-clock` | bm25 | 8 | 9 | 100.0 % | 100.0 % | 100.0 % | 4.0 | 3 860 | 3 860 |
| `fiction-en-halvren-tide-clock` | hybrid | 3 | 9 | 100.0 % | 100.0 % | 100.0 % | 3.4 | 3 334 | 3 860 |
| `fiction-en-halvren-tide-clock` | hybrid | 5 | 9 | 100.0 % | 100.0 % | 100.0 % | 4.0 | 3 860 | 3 860 |
| `fiction-en-halvren-tide-clock` | hybrid | 8 | 9 | 100.0 % | 100.0 % | 100.0 % | 4.0 | 3 860 | 3 860 |
| `long-fr-maspero-egyptologie` | dense | 3 | 19 | 75.0 % | 63.2 % | 76.0 % | 4.8 | 5 512 | 63 052 |
| `long-fr-maspero-egyptologie` | dense | 5 | 19 | 90.6 % | 89.5 % | 80.0 % | 8.0 | 9 034 | 63 052 |
| `long-fr-maspero-egyptologie` | dense | 8 | 19 | 100.0 % | 100.0 % | 92.0 % | 11.8 | 13 408 | 63 052 |
| `long-fr-maspero-egyptologie` | bm25 | 3 | 19 | 93.8 % | 89.5 % | 96.0 % | 5.7 | 6 400 | 63 052 |
| `long-fr-maspero-egyptologie` | bm25 | 5 | 19 | 93.8 % | 89.5 % | 100.0 % | 8.7 | 9 861 | 63 052 |
| `long-fr-maspero-egyptologie` | bm25 | 8 | 19 | 96.9 % | 94.7 % | 100.0 % | 13.1 | 14 695 | 63 052 |
| `long-fr-maspero-egyptologie` | hybrid | 3 | 19 | 93.8 % | 89.5 % | 88.0 % | 5.3 | 6 078 | 63 052 |
| `long-fr-maspero-egyptologie` | hybrid | 5 | 19 | 96.9 % | 94.7 % | 96.0 % | 8.1 | 9 121 | 63 052 |
| `long-fr-maspero-egyptologie` | hybrid | 8 | 19 | 100.0 % | 100.0 % | 96.0 % | 12.6 | 14 226 | 63 052 |
| `long-fr-thiers-revolution` | dense | 3 | 20 | 93.3 % | 90.0 % | 88.9 % | 5.4 | 6 332 | 101 269 |
| `long-fr-thiers-revolution` | dense | 5 | 20 | 96.7 % | 95.0 % | 88.9 % | 8.9 | 10 369 | 101 269 |
| `long-fr-thiers-revolution` | dense | 8 | 20 | 100.0 % | 100.0 % | 96.3 % | 13.3 | 15 523 | 101 269 |
| `long-fr-thiers-revolution` | bm25 | 3 | 20 | 96.7 % | 95.0 % | 92.6 % | 4.7 | 5 420 | 101 269 |
| `long-fr-thiers-revolution` | bm25 | 5 | 20 | 96.7 % | 95.0 % | 92.6 % | 7.7 | 8 895 | 101 269 |
| `long-fr-thiers-revolution` | bm25 | 8 | 20 | 100.0 % | 100.0 % | 96.3 % | 12.6 | 14 580 | 101 269 |
| `long-fr-thiers-revolution` | hybrid | 3 | 20 | 96.7 % | 95.0 % | 88.9 % | 5.0 | 5 920 | 101 269 |
| `long-fr-thiers-revolution` | hybrid | 5 | 20 | 96.7 % | 95.0 % | 88.9 % | 7.8 | 9 107 | 101 269 |
| `long-fr-thiers-revolution` | hybrid | 8 | 20 | 100.0 % | 100.0 % | 92.6 % | 12.8 | 14 895 | 101 269 |
| `long-en-ball-great-astronomers` | dense | 3 | 20 | 84.2 % | 70.0 % | 92.3 % | 5.0 | 4 808 | 131 965 |
| `long-en-ball-great-astronomers` | dense | 5 | 20 | 92.1 % | 85.0 % | 96.2 % | 7.5 | 7 164 | 131 965 |
| `long-en-ball-great-astronomers` | dense | 8 | 20 | 97.4 % | 95.0 % | 100.0 % | 10.9 | 10 067 | 131 965 |
| `long-en-ball-great-astronomers` | bm25 | 3 | 20 | 94.7 % | 90.0 % | 96.2 % | 5.5 | 5 296 | 131 965 |
| `long-en-ball-great-astronomers` | bm25 | 5 | 20 | 94.7 % | 90.0 % | 96.2 % | 9.2 | 8 781 | 131 965 |
| `long-en-ball-great-astronomers` | bm25 | 8 | 20 | 100.0 % | 100.0 % | 100.0 % | 13.7 | 13 090 | 131 965 |
| `long-en-ball-great-astronomers` | hybrid | 3 | 20 | 92.1 % | 85.0 % | 96.2 % | 5.2 | 4 936 | 131 965 |
| `long-en-ball-great-astronomers` | hybrid | 5 | 20 | 97.4 % | 95.0 % | 100.0 % | 8.2 | 7 752 | 131 965 |
| `long-en-ball-great-astronomers` | hybrid | 8 | 20 | 100.0 % | 100.0 % | 100.0 % | 12.4 | 11 654 | 131 965 |
| `hal-fr-magnetostatique` | dense | 3 | 10 | 64.7 % | 50.0 % | 61.5 % | 3.9 | 3 937 | 52 981 |
| `hal-fr-magnetostatique` | dense | 5 | 10 | 70.6 % | 60.0 % | 69.2 % | 5.8 | 5 818 | 52 981 |
| `hal-fr-magnetostatique` | dense | 8 | 10 | 76.5 % | 60.0 % | 76.9 % | 8.9 | 9 112 | 52 981 |
| `hal-fr-magnetostatique` | bm25 | 3 | 10 | 47.1 % | 40.0 % | 46.2 % | 4.1 | 4 416 | 52 981 |
| `hal-fr-magnetostatique` | bm25 | 5 | 10 | 52.9 % | 40.0 % | 53.8 % | 6.6 | 7 101 | 52 981 |
| `hal-fr-magnetostatique` | bm25 | 8 | 10 | 88.2 % | 90.0 % | 84.6 % | 10.6 | 11 333 | 52 981 |
| `hal-fr-magnetostatique` | hybrid | 3 | 10 | 52.9 % | 40.0 % | 46.2 % | 3.8 | 3 965 | 52 981 |
| `hal-fr-magnetostatique` | hybrid | 5 | 10 | 70.6 % | 60.0 % | 69.2 % | 5.9 | 6 205 | 52 981 |
| `hal-fr-magnetostatique` | hybrid | 8 | 10 | 76.5 % | 70.0 % | 84.6 % | 9.9 | 10 368 | 52 981 |
| `hal-fr-pensee-economique` | dense | 3 | 8 | 100.0 % | 100.0 % | 100.0 % | 4.0 | 4 326 | 19 473 |
| `hal-fr-pensee-economique` | dense | 5 | 8 | 100.0 % | 100.0 % | 100.0 % | 6.5 | 6 803 | 19 473 |
| `hal-fr-pensee-economique` | dense | 8 | 8 | 100.0 % | 100.0 % | 100.0 % | 9.6 | 9 929 | 19 473 |
| `hal-fr-pensee-economique` | bm25 | 3 | 8 | 100.0 % | 100.0 % | 100.0 % | 4.0 | 4 241 | 19 473 |
| `hal-fr-pensee-economique` | bm25 | 5 | 8 | 100.0 % | 100.0 % | 100.0 % | 6.6 | 6 987 | 19 473 |
| `hal-fr-pensee-economique` | bm25 | 8 | 8 | 100.0 % | 100.0 % | 100.0 % | 10.2 | 10 706 | 19 473 |
| `hal-fr-pensee-economique` | hybrid | 3 | 8 | 100.0 % | 100.0 % | 100.0 % | 4.0 | 4 262 | 19 473 |
| `hal-fr-pensee-economique` | hybrid | 5 | 8 | 100.0 % | 100.0 % | 100.0 % | 6.8 | 7 008 | 19 473 |
| `hal-fr-pensee-economique` | hybrid | 8 | 8 | 100.0 % | 100.0 % | 100.0 % | 10.6 | 11 052 | 19 473 |
| `mdn-fr-redirections` | dense | 3 | 8 | 83.3 % | 75.0 % | 70.0 % | 5.0 | 4 066 | 16 429 |
| `mdn-fr-redirections` | dense | 5 | 8 | 88.9 % | 87.5 % | 80.0 % | 7.5 | 5 820 | 16 429 |
| `mdn-fr-redirections` | dense | 8 | 8 | 100.0 % | 100.0 % | 90.0 % | 11.8 | 8 674 | 16 429 |
| `mdn-fr-redirections` | bm25 | 3 | 8 | 94.4 % | 87.5 % | 100.0 % | 5.0 | 4 308 | 16 429 |
| `mdn-fr-redirections` | bm25 | 5 | 8 | 94.4 % | 87.5 % | 100.0 % | 7.9 | 6 714 | 16 429 |
| `mdn-fr-redirections` | bm25 | 8 | 8 | 100.0 % | 100.0 % | 100.0 % | 11.6 | 9 538 | 16 429 |
| `mdn-fr-redirections` | hybrid | 3 | 8 | 94.4 % | 87.5 % | 90.0 % | 4.9 | 4 274 | 16 429 |
| `mdn-fr-redirections` | hybrid | 5 | 8 | 100.0 % | 100.0 % | 90.0 % | 7.8 | 6 669 | 16 429 |
| `mdn-fr-redirections` | hybrid | 8 | 8 | 100.0 % | 100.0 % | 100.0 % | 11.4 | 9 223 | 16 429 |
| `zenodo-en-metadata-guide` | dense | 3 | 8 | 87.5 % | 87.5 % | 100.0 % | 3.9 | 3 961 | 25 383 |
| `zenodo-en-metadata-guide` | dense | 5 | 8 | 100.0 % | 100.0 % | 100.0 % | 6.8 | 6 738 | 25 383 |
| `zenodo-en-metadata-guide` | dense | 8 | 8 | 100.0 % | 100.0 % | 100.0 % | 10.4 | 10 456 | 25 383 |
| `zenodo-en-metadata-guide` | bm25 | 3 | 8 | 93.8 % | 87.5 % | 100.0 % | 4.4 | 4 536 | 25 383 |
| `zenodo-en-metadata-guide` | bm25 | 5 | 8 | 100.0 % | 100.0 % | 100.0 % | 7.2 | 7 741 | 25 383 |
| `zenodo-en-metadata-guide` | bm25 | 8 | 8 | 100.0 % | 100.0 % | 100.0 % | 10.9 | 11 492 | 25 383 |
| `zenodo-en-metadata-guide` | hybrid | 3 | 8 | 93.8 % | 87.5 % | 100.0 % | 4.4 | 4 476 | 25 383 |
| `zenodo-en-metadata-guide` | hybrid | 5 | 8 | 100.0 % | 100.0 % | 100.0 % | 7.0 | 7 259 | 25 383 |
| `zenodo-en-metadata-guide` | hybrid | 8 | 8 | 100.0 % | 100.0 % | 100.0 % | 10.9 | 11 538 | 25 383 |
| `halshs-fr-sociologie-recherche` | dense | 3 | 8 | 92.9 % | 87.5 % | 100.0 % | 4.5 | 4 182 | 20 814 |
| `halshs-fr-sociologie-recherche` | dense | 5 | 8 | 100.0 % | 100.0 % | 100.0 % | 6.8 | 6 224 | 20 814 |
| `halshs-fr-sociologie-recherche` | dense | 8 | 8 | 100.0 % | 100.0 % | 100.0 % | 10.4 | 9 476 | 20 814 |
| `halshs-fr-sociologie-recherche` | bm25 | 3 | 8 | 100.0 % | 100.0 % | 100.0 % | 5.2 | 4 727 | 20 814 |
| `halshs-fr-sociologie-recherche` | bm25 | 5 | 8 | 100.0 % | 100.0 % | 100.0 % | 8.0 | 7 395 | 20 814 |
| `halshs-fr-sociologie-recherche` | bm25 | 8 | 8 | 100.0 % | 100.0 % | 100.0 % | 11.9 | 10 837 | 20 814 |
| `halshs-fr-sociologie-recherche` | hybrid | 3 | 8 | 100.0 % | 100.0 % | 100.0 % | 4.5 | 4 140 | 20 814 |
| `halshs-fr-sociologie-recherche` | hybrid | 5 | 8 | 100.0 % | 100.0 % | 100.0 % | 7.9 | 7 179 | 20 814 |
| `halshs-fr-sociologie-recherche` | hybrid | 8 | 8 | 100.0 % | 100.0 % | 100.0 % | 12.0 | 11 010 | 20 814 |
| `anssi-fr-cybersecurite-startups` | dense | 3 | 12 | 90.9 % | 83.3 % | 94.1 % | 4.2 | 4 696 | 67 368 |
| `anssi-fr-cybersecurite-startups` | dense | 5 | 12 | 90.9 % | 83.3 % | 100.0 % | 6.8 | 7 263 | 67 368 |
| `anssi-fr-cybersecurite-startups` | dense | 8 | 12 | 95.5 % | 91.7 % | 100.0 % | 11.7 | 12 442 | 67 368 |
| `anssi-fr-cybersecurite-startups` | bm25 | 3 | 12 | 100.0 % | 100.0 % | 100.0 % | 4.7 | 5 253 | 67 368 |
| `anssi-fr-cybersecurite-startups` | bm25 | 5 | 12 | 100.0 % | 100.0 % | 100.0 % | 8.3 | 9 208 | 67 368 |
| `anssi-fr-cybersecurite-startups` | bm25 | 8 | 12 | 100.0 % | 100.0 % | 100.0 % | 12.7 | 13 831 | 67 368 |
| `anssi-fr-cybersecurite-startups` | hybrid | 3 | 12 | 90.9 % | 83.3 % | 100.0 % | 4.6 | 4 949 | 67 368 |
| `anssi-fr-cybersecurite-startups` | hybrid | 5 | 12 | 95.5 % | 91.7 % | 100.0 % | 7.9 | 8 535 | 67 368 |
| `anssi-fr-cybersecurite-startups` | hybrid | 8 | 12 | 100.0 % | 100.0 % | 100.0 % | 12.3 | 13 234 | 67 368 |
| `dinum-fr-guide-ia-agents` | dense | 3 | 12 | 84.2 % | 75.0 % | 88.2 % | 4.1 | 4 060 | 85 308 |
| `dinum-fr-guide-ia-agents` | dense | 5 | 12 | 94.7 % | 91.7 % | 88.2 % | 7.3 | 7 423 | 85 308 |
| `dinum-fr-guide-ia-agents` | dense | 8 | 12 | 94.7 % | 91.7 % | 94.1 % | 11.8 | 12 090 | 85 308 |
| `dinum-fr-guide-ia-agents` | bm25 | 3 | 12 | 100.0 % | 100.0 % | 100.0 % | 4.5 | 4 590 | 85 308 |
| `dinum-fr-guide-ia-agents` | bm25 | 5 | 12 | 100.0 % | 100.0 % | 100.0 % | 7.7 | 8 040 | 85 308 |
| `dinum-fr-guide-ia-agents` | bm25 | 8 | 12 | 100.0 % | 100.0 % | 100.0 % | 13.8 | 14 475 | 85 308 |
| `dinum-fr-guide-ia-agents` | hybrid | 3 | 12 | 94.7 % | 91.7 % | 94.1 % | 4.7 | 4 841 | 85 308 |
| `dinum-fr-guide-ia-agents` | hybrid | 5 | 12 | 94.7 % | 91.7 % | 94.1 % | 7.9 | 8 226 | 85 308 |
| `dinum-fr-guide-ia-agents` | hybrid | 8 | 12 | 94.7 % | 91.7 % | 94.1 % | 12.9 | 13 497 | 85 308 |
| `fiction-fr-glaciers-valdessie` | dense | 3 | 10 | 93.3 % | 90.0 % | 100.0 % | 3.6 | 2 575 | 7 516 |
| `fiction-fr-glaciers-valdessie` | dense | 5 | 10 | 100.0 % | 100.0 % | 100.0 % | 6.1 | 4 019 | 7 516 |
| `fiction-fr-glaciers-valdessie` | dense | 8 | 10 | 100.0 % | 100.0 % | 100.0 % | 9.2 | 5 684 | 7 516 |
| `fiction-fr-glaciers-valdessie` | bm25 | 3 | 10 | 93.3 % | 90.0 % | 100.0 % | 4.0 | 2 810 | 7 516 |
| `fiction-fr-glaciers-valdessie` | bm25 | 5 | 10 | 100.0 % | 100.0 % | 100.0 % | 6.5 | 4 425 | 7 516 |
| `fiction-fr-glaciers-valdessie` | bm25 | 8 | 10 | 100.0 % | 100.0 % | 100.0 % | 9.2 | 6 120 | 7 516 |
| `fiction-fr-glaciers-valdessie` | hybrid | 3 | 10 | 100.0 % | 100.0 % | 100.0 % | 3.5 | 2 559 | 7 516 |
| `fiction-fr-glaciers-valdessie` | hybrid | 5 | 10 | 100.0 % | 100.0 % | 100.0 % | 6.1 | 4 255 | 7 516 |
| `fiction-fr-glaciers-valdessie` | hybrid | 8 | 10 | 100.0 % | 100.0 % | 100.0 % | 9.7 | 6 156 | 7 516 |
| `hal-fr-droit-notarial` | dense | 3 | 12 | 86.4 % | 75.0 % | 81.2 % | 3.8 | 3 895 | 84 958 |
| `hal-fr-droit-notarial` | dense | 5 | 12 | 95.5 % | 91.7 % | 93.8 % | 6.4 | 6 649 | 84 958 |
| `hal-fr-droit-notarial` | dense | 8 | 12 | 100.0 % | 100.0 % | 93.8 % | 10.4 | 10 540 | 84 958 |
| `hal-fr-droit-notarial` | bm25 | 3 | 12 | 90.9 % | 83.3 % | 93.8 % | 5.0 | 5 181 | 84 958 |
| `hal-fr-droit-notarial` | bm25 | 5 | 12 | 95.5 % | 91.7 % | 93.8 % | 7.7 | 8 108 | 84 958 |
| `hal-fr-droit-notarial` | bm25 | 8 | 12 | 100.0 % | 100.0 % | 100.0 % | 12.1 | 12 645 | 84 958 |
| `hal-fr-droit-notarial` | hybrid | 3 | 12 | 100.0 % | 100.0 % | 100.0 % | 4.3 | 4 584 | 84 958 |
| `hal-fr-droit-notarial` | hybrid | 5 | 12 | 100.0 % | 100.0 % | 100.0 % | 7.3 | 7 626 | 84 958 |
| `hal-fr-droit-notarial` | hybrid | 8 | 12 | 100.0 % | 100.0 % | 100.0 % | 11.3 | 11 987 | 84 958 |
| `dumas-fr-grossesse-troubles` | dense | 3 | 12 | 69.6 % | 66.7 % | 64.7 % | 4.2 | 4 299 | 103 926 |
| `dumas-fr-grossesse-troubles` | dense | 5 | 12 | 73.9 % | 66.7 % | 82.4 % | 7.3 | 7 519 | 103 926 |
| `dumas-fr-grossesse-troubles` | dense | 8 | 12 | 82.6 % | 83.3 % | 94.1 % | 11.1 | 11 287 | 103 926 |
| `dumas-fr-grossesse-troubles` | bm25 | 3 | 12 | 78.3 % | 75.0 % | 76.5 % | 4.0 | 4 050 | 103 926 |
| `dumas-fr-grossesse-troubles` | bm25 | 5 | 12 | 78.3 % | 75.0 % | 88.2 % | 7.3 | 7 586 | 103 926 |
| `dumas-fr-grossesse-troubles` | bm25 | 8 | 12 | 78.3 % | 75.0 % | 94.1 % | 11.8 | 12 238 | 103 926 |
| `dumas-fr-grossesse-troubles` | hybrid | 3 | 12 | 73.9 % | 66.7 % | 88.2 % | 3.8 | 3 975 | 103 926 |
| `dumas-fr-grossesse-troubles` | hybrid | 5 | 12 | 78.3 % | 75.0 % | 94.1 % | 7.6 | 7 900 | 103 926 |
| `dumas-fr-grossesse-troubles` | hybrid | 8 | 12 | 78.3 % | 75.0 % | 94.1 % | 11.5 | 12 052 | 103 926 |
| `hal-fr-cinetique-chimique` | dense | 3 | 12 | 80.0 % | 83.3 % | 68.8 % | 4.5 | 4 599 | 104 606 |
| `hal-fr-cinetique-chimique` | dense | 5 | 12 | 90.0 % | 83.3 % | 87.5 % | 7.0 | 7 104 | 104 606 |
| `hal-fr-cinetique-chimique` | dense | 8 | 12 | 90.0 % | 83.3 % | 93.8 % | 11.2 | 11 530 | 104 606 |
| `hal-fr-cinetique-chimique` | bm25 | 3 | 12 | 80.0 % | 75.0 % | 81.2 % | 4.1 | 4 461 | 104 606 |
| `hal-fr-cinetique-chimique` | bm25 | 5 | 12 | 95.0 % | 91.7 % | 93.8 % | 7.1 | 7 656 | 104 606 |
| `hal-fr-cinetique-chimique` | bm25 | 8 | 12 | 100.0 % | 100.0 % | 93.8 % | 11.6 | 12 478 | 104 606 |
| `hal-fr-cinetique-chimique` | hybrid | 3 | 12 | 90.0 % | 83.3 % | 93.8 % | 4.1 | 4 379 | 104 606 |
| `hal-fr-cinetique-chimique` | hybrid | 5 | 12 | 95.0 % | 91.7 % | 93.8 % | 6.8 | 7 331 | 104 606 |
| `hal-fr-cinetique-chimique` | hybrid | 8 | 12 | 95.0 % | 91.7 % | 93.8 % | 11.1 | 11 874 | 104 606 |
| `hal-fr-financement-organisations` | dense | 3 | 12 | 95.0 % | 91.7 % | 100.0 % | 4.9 | 5 174 | 88 146 |
| `hal-fr-financement-organisations` | dense | 5 | 12 | 100.0 % | 100.0 % | 100.0 % | 6.9 | 7 306 | 88 146 |
| `hal-fr-financement-organisations` | dense | 8 | 12 | 100.0 % | 100.0 % | 100.0 % | 10.8 | 11 524 | 88 146 |
| `hal-fr-financement-organisations` | bm25 | 3 | 12 | 100.0 % | 100.0 % | 100.0 % | 4.8 | 5 233 | 88 146 |
| `hal-fr-financement-organisations` | bm25 | 5 | 12 | 100.0 % | 100.0 % | 100.0 % | 8.3 | 9 261 | 88 146 |
| `hal-fr-financement-organisations` | bm25 | 8 | 12 | 100.0 % | 100.0 % | 100.0 % | 13.4 | 14 892 | 88 146 |
| `hal-fr-financement-organisations` | hybrid | 3 | 12 | 100.0 % | 100.0 % | 100.0 % | 4.8 | 5 165 | 88 146 |
| `hal-fr-financement-organisations` | hybrid | 5 | 12 | 100.0 % | 100.0 % | 100.0 % | 7.4 | 8 064 | 88 146 |
| `hal-fr-financement-organisations` | hybrid | 8 | 12 | 100.0 % | 100.0 % | 100.0 % | 12.9 | 14 428 | 88 146 |
| `halshs-fr-belle-epoque` | dense | 3 | 10 | 77.8 % | 80.0 % | 85.7 % | 4.1 | 4 472 | 68 014 |
| `halshs-fr-belle-epoque` | dense | 5 | 10 | 94.4 % | 90.0 % | 92.9 % | 6.3 | 6 794 | 68 014 |
| `halshs-fr-belle-epoque` | dense | 8 | 10 | 100.0 % | 100.0 % | 100.0 % | 10.9 | 11 824 | 68 014 |
| `halshs-fr-belle-epoque` | bm25 | 3 | 10 | 94.4 % | 90.0 % | 100.0 % | 5.6 | 6 120 | 68 014 |
| `halshs-fr-belle-epoque` | bm25 | 5 | 10 | 94.4 % | 90.0 % | 100.0 % | 9.3 | 10 168 | 68 014 |
| `halshs-fr-belle-epoque` | bm25 | 8 | 10 | 94.4 % | 90.0 % | 100.0 % | 13.6 | 14 910 | 68 014 |
| `halshs-fr-belle-epoque` | hybrid | 3 | 10 | 94.4 % | 90.0 % | 100.0 % | 5.0 | 5 430 | 68 014 |
| `halshs-fr-belle-epoque` | hybrid | 5 | 10 | 94.4 % | 90.0 % | 100.0 % | 7.7 | 8 436 | 68 014 |
| `halshs-fr-belle-epoque` | hybrid | 8 | 10 | 100.0 % | 100.0 % | 100.0 % | 12.1 | 13 346 | 68 014 |
| `hal-fr-graphes-connaissances` | dense | 3 | 8 | 93.3 % | 87.5 % | 90.0 % | 3.6 | 3 308 | 13 984 |
| `hal-fr-graphes-connaissances` | dense | 5 | 8 | 100.0 % | 100.0 % | 100.0 % | 5.9 | 5 554 | 13 984 |
| `hal-fr-graphes-connaissances` | dense | 8 | 8 | 100.0 % | 100.0 % | 100.0 % | 9.5 | 8 940 | 13 984 |
| `hal-fr-graphes-connaissances` | bm25 | 3 | 8 | 100.0 % | 100.0 % | 90.0 % | 4.0 | 3 607 | 13 984 |
| `hal-fr-graphes-connaissances` | bm25 | 5 | 8 | 100.0 % | 100.0 % | 90.0 % | 6.6 | 6 082 | 13 984 |
| `hal-fr-graphes-connaissances` | bm25 | 8 | 8 | 100.0 % | 100.0 % | 90.0 % | 9.8 | 8 958 | 13 984 |
| `hal-fr-graphes-connaissances` | hybrid | 3 | 8 | 100.0 % | 100.0 % | 90.0 % | 3.8 | 3 564 | 13 984 |
| `hal-fr-graphes-connaissances` | hybrid | 5 | 8 | 100.0 % | 100.0 % | 90.0 % | 6.6 | 6 256 | 13 984 |
| `hal-fr-graphes-connaissances` | hybrid | 8 | 8 | 100.0 % | 100.0 % | 100.0 % | 9.9 | 9 210 | 13 984 |
| `hal-fr-optimisation` | dense | 3 | 12 | 76.2 % | 66.7 % | 81.2 % | 4.0 | 4 020 | 117 416 |
| `hal-fr-optimisation` | dense | 5 | 12 | 85.7 % | 75.0 % | 87.5 % | 6.9 | 6 880 | 117 416 |
| `hal-fr-optimisation` | dense | 8 | 12 | 95.2 % | 91.7 % | 87.5 % | 11.2 | 10 741 | 117 416 |
| `hal-fr-optimisation` | bm25 | 3 | 12 | 85.7 % | 75.0 % | 93.8 % | 4.6 | 4 627 | 117 416 |
| `hal-fr-optimisation` | bm25 | 5 | 12 | 85.7 % | 75.0 % | 93.8 % | 6.8 | 6 847 | 117 416 |
| `hal-fr-optimisation` | bm25 | 8 | 12 | 90.5 % | 83.3 % | 93.8 % | 11.6 | 11 941 | 117 416 |
| `hal-fr-optimisation` | hybrid | 3 | 12 | 85.7 % | 75.0 % | 93.8 % | 4.2 | 4 221 | 117 416 |
| `hal-fr-optimisation` | hybrid | 5 | 12 | 95.2 % | 91.7 % | 93.8 % | 7.1 | 7 057 | 117 416 |
| `hal-fr-optimisation` | hybrid | 8 | 12 | 95.2 % | 91.7 % | 93.8 % | 10.9 | 11 137 | 117 416 |
| `dumas-fr-lambert-memoire` | dense | 3 | 12 | 77.3 % | 75.0 % | 75.0 % | 5.0 | 5 446 | 108 441 |
| `dumas-fr-lambert-memoire` | dense | 5 | 12 | 81.8 % | 75.0 % | 75.0 % | 7.1 | 7 687 | 108 441 |
| `dumas-fr-lambert-memoire` | dense | 8 | 12 | 86.4 % | 75.0 % | 87.5 % | 11.1 | 11 999 | 108 441 |
| `dumas-fr-lambert-memoire` | bm25 | 3 | 12 | 90.9 % | 83.3 % | 87.5 % | 4.9 | 5 250 | 108 441 |
| `dumas-fr-lambert-memoire` | bm25 | 5 | 12 | 90.9 % | 83.3 % | 100.0 % | 7.8 | 8 670 | 108 441 |
| `dumas-fr-lambert-memoire` | bm25 | 8 | 12 | 100.0 % | 100.0 % | 100.0 % | 12.4 | 13 611 | 108 441 |
| `dumas-fr-lambert-memoire` | hybrid | 3 | 12 | 86.4 % | 83.3 % | 81.2 % | 4.9 | 5 321 | 108 441 |
| `dumas-fr-lambert-memoire` | hybrid | 5 | 12 | 90.9 % | 83.3 % | 100.0 % | 8.1 | 8 843 | 108 441 |
| `dumas-fr-lambert-memoire` | hybrid | 8 | 12 | 100.0 % | 100.0 % | 100.0 % | 11.8 | 12 704 | 108 441 |
| `hal-fr-taln-amr` | dense | 3 | 10 | 100.0 % | 100.0 % | 84.6 % | 5.0 | 5 431 | 37 169 |
| `hal-fr-taln-amr` | dense | 5 | 10 | 100.0 % | 100.0 % | 100.0 % | 7.4 | 8 001 | 37 169 |
| `hal-fr-taln-amr` | dense | 8 | 10 | 100.0 % | 100.0 % | 100.0 % | 11.0 | 12 046 | 37 169 |
| `hal-fr-taln-amr` | bm25 | 3 | 10 | 94.4 % | 90.0 % | 100.0 % | 5.5 | 6 193 | 37 169 |
| `hal-fr-taln-amr` | bm25 | 5 | 10 | 100.0 % | 100.0 % | 100.0 % | 7.7 | 8 755 | 37 169 |
| `hal-fr-taln-amr` | bm25 | 8 | 10 | 100.0 % | 100.0 % | 100.0 % | 12.0 | 13 339 | 37 169 |
| `hal-fr-taln-amr` | hybrid | 3 | 10 | 94.4 % | 90.0 % | 92.3 % | 4.7 | 5 132 | 37 169 |
| `hal-fr-taln-amr` | hybrid | 5 | 10 | 100.0 % | 100.0 % | 100.0 % | 8.1 | 8 945 | 37 169 |
| `hal-fr-taln-amr` | hybrid | 8 | 10 | 100.0 % | 100.0 % | 100.0 % | 11.0 | 12 185 | 37 169 |
| `datagouv-fr-si-vaccin` | dense | 3 | 6 | 88.9 % | 83.3 % | 87.5 % | 4.3 | 4 047 | 5 385 |
| `datagouv-fr-si-vaccin` | dense | 5 | 6 | 100.0 % | 100.0 % | 100.0 % | 5.3 | 4 881 | 5 385 |
| `datagouv-fr-si-vaccin` | dense | 8 | 6 | 100.0 % | 100.0 % | 100.0 % | 6.0 | 5 385 | 5 385 |
| `datagouv-fr-si-vaccin` | bm25 | 3 | 6 | 88.9 % | 83.3 % | 87.5 % | 3.3 | 3 091 | 5 385 |
| `datagouv-fr-si-vaccin` | bm25 | 5 | 6 | 100.0 % | 100.0 % | 100.0 % | 5.3 | 4 881 | 5 385 |
| `datagouv-fr-si-vaccin` | bm25 | 8 | 6 | 100.0 % | 100.0 % | 100.0 % | 6.0 | 5 385 | 5 385 |
| `datagouv-fr-si-vaccin` | hybrid | 3 | 6 | 88.9 % | 83.3 % | 87.5 % | 3.7 | 3 474 | 5 385 |
| `datagouv-fr-si-vaccin` | hybrid | 5 | 6 | 100.0 % | 100.0 % | 100.0 % | 5.2 | 4 827 | 5 385 |
| `datagouv-fr-si-vaccin` | hybrid | 8 | 6 | 100.0 % | 100.0 % | 100.0 % | 6.0 | 5 385 | 5 385 |
| `datagouv-fr-programme-maternelle` | dense | 3 | 12 | 95.7 % | 91.7 % | 87.5 % | 5.4 | 6 026 | 106 259 |
| `datagouv-fr-programme-maternelle` | dense | 5 | 12 | 95.7 % | 91.7 % | 100.0 % | 8.1 | 8 882 | 106 259 |
| `datagouv-fr-programme-maternelle` | dense | 8 | 12 | 95.7 % | 91.7 % | 100.0 % | 11.8 | 13 083 | 106 259 |
| `datagouv-fr-programme-maternelle` | bm25 | 3 | 12 | 91.3 % | 83.3 % | 100.0 % | 6.8 | 7 496 | 106 259 |
| `datagouv-fr-programme-maternelle` | bm25 | 5 | 12 | 95.7 % | 91.7 % | 100.0 % | 9.8 | 10 907 | 106 259 |
| `datagouv-fr-programme-maternelle` | bm25 | 8 | 12 | 100.0 % | 100.0 % | 100.0 % | 15.8 | 17 747 | 106 259 |
| `datagouv-fr-programme-maternelle` | hybrid | 3 | 12 | 91.3 % | 83.3 % | 100.0 % | 5.0 | 5 505 | 106 259 |
| `datagouv-fr-programme-maternelle` | hybrid | 5 | 12 | 100.0 % | 100.0 % | 100.0 % | 8.3 | 9 312 | 106 259 |
| `datagouv-fr-programme-maternelle` | hybrid | 8 | 12 | 100.0 % | 100.0 % | 100.0 % | 13.8 | 15 196 | 106 259 |
| `zenodo-en-model-cards` | dense | 3 | 6 | 100.0 % | 100.0 % | 87.5 % | 4.2 | 3 717 | 9 490 |
| `zenodo-en-model-cards` | dense | 5 | 6 | 100.0 % | 100.0 % | 87.5 % | 6.2 | 5 443 | 9 490 |
| `zenodo-en-model-cards` | dense | 8 | 6 | 100.0 % | 100.0 % | 100.0 % | 8.3 | 7 436 | 9 490 |
| `zenodo-en-model-cards` | bm25 | 3 | 6 | 75.0 % | 83.3 % | 87.5 % | 4.3 | 3 975 | 9 490 |
| `zenodo-en-model-cards` | bm25 | 5 | 6 | 100.0 % | 100.0 % | 100.0 % | 7.0 | 6 401 | 9 490 |
| `zenodo-en-model-cards` | bm25 | 8 | 6 | 100.0 % | 100.0 % | 100.0 % | 8.3 | 7 812 | 9 490 |
| `zenodo-en-model-cards` | hybrid | 3 | 6 | 100.0 % | 100.0 % | 100.0 % | 4.3 | 3 875 | 9 490 |
| `zenodo-en-model-cards` | hybrid | 5 | 6 | 100.0 % | 100.0 % | 100.0 % | 6.3 | 5 630 | 9 490 |
| `zenodo-en-model-cards` | hybrid | 8 | 6 | 100.0 % | 100.0 % | 100.0 % | 8.5 | 7 827 | 9 490 |
| `acl-en-bert` | dense | 3 | 10 | 93.8 % | 90.0 % | 92.9 % | 4.3 | 4 719 | 71 037 |
| `acl-en-bert` | dense | 5 | 10 | 93.8 % | 90.0 % | 92.9 % | 7.3 | 7 985 | 71 037 |
| `acl-en-bert` | dense | 8 | 10 | 100.0 % | 100.0 % | 100.0 % | 11.0 | 12 186 | 71 037 |
| `acl-en-bert` | bm25 | 3 | 10 | 100.0 % | 100.0 % | 92.9 % | 4.9 | 5 509 | 71 037 |
| `acl-en-bert` | bm25 | 5 | 10 | 100.0 % | 100.0 % | 100.0 % | 8.0 | 9 098 | 71 037 |
| `acl-en-bert` | bm25 | 8 | 10 | 100.0 % | 100.0 % | 100.0 % | 12.5 | 14 146 | 71 037 |
| `acl-en-bert` | hybrid | 3 | 10 | 100.0 % | 100.0 % | 92.9 % | 4.4 | 4 993 | 71 037 |
| `acl-en-bert` | hybrid | 5 | 10 | 100.0 % | 100.0 % | 100.0 % | 7.8 | 8 718 | 71 037 |
| `acl-en-bert` | hybrid | 8 | 10 | 100.0 % | 100.0 % | 100.0 % | 11.7 | 13 093 | 71 037 |
| `nist-en-sp1270` | dense | 3 | 18 | 82.8 % | 77.8 % | 76.9 % | 5.3 | 5 858 | 246 684 |
| `nist-en-sp1270` | dense | 5 | 18 | 89.7 % | 83.3 % | 80.8 % | 8.4 | 9 264 | 246 684 |
| `nist-en-sp1270` | dense | 8 | 18 | 89.7 % | 83.3 % | 84.6 % | 13.7 | 15 163 | 246 684 |
| `nist-en-sp1270` | bm25 | 3 | 18 | 93.1 % | 94.4 % | 96.2 % | 5.8 | 6 516 | 246 684 |
| `nist-en-sp1270` | bm25 | 5 | 18 | 100.0 % | 100.0 % | 100.0 % | 9.5 | 10 802 | 246 684 |
| `nist-en-sp1270` | bm25 | 8 | 18 | 100.0 % | 100.0 % | 100.0 % | 15.4 | 17 417 | 246 684 |
| `nist-en-sp1270` | hybrid | 3 | 18 | 93.1 % | 88.9 % | 80.8 % | 6.0 | 6 804 | 246 684 |
| `nist-en-sp1270` | hybrid | 5 | 18 | 96.6 % | 94.4 % | 88.5 % | 9.7 | 11 000 | 246 684 |
| `nist-en-sp1270` | hybrid | 8 | 18 | 96.6 % | 94.4 % | 88.5 % | 14.2 | 16 147 | 246 684 |
| `ec-fr-etat-union-2026` | dense | 3 | 9 | 100.0 % | 100.0 % | 100.0 % | 3.9 | 4 474 | 62 376 |
| `ec-fr-etat-union-2026` | dense | 5 | 9 | 100.0 % | 100.0 % | 100.0 % | 7.0 | 7 963 | 62 376 |
| `ec-fr-etat-union-2026` | dense | 8 | 9 | 100.0 % | 100.0 % | 100.0 % | 10.3 | 11 435 | 62 376 |
| `ec-fr-etat-union-2026` | bm25 | 3 | 9 | 92.9 % | 88.9 % | 100.0 % | 5.1 | 5 958 | 62 376 |
| `ec-fr-etat-union-2026` | bm25 | 5 | 9 | 100.0 % | 100.0 % | 100.0 % | 8.0 | 9 271 | 62 376 |
| `ec-fr-etat-union-2026` | bm25 | 8 | 9 | 100.0 % | 100.0 % | 100.0 % | 12.4 | 14 461 | 62 376 |
| `ec-fr-etat-union-2026` | hybrid | 3 | 9 | 100.0 % | 100.0 % | 100.0 % | 4.4 | 5 188 | 62 376 |
| `ec-fr-etat-union-2026` | hybrid | 5 | 9 | 100.0 % | 100.0 % | 100.0 % | 7.3 | 8 223 | 62 376 |
| `ec-fr-etat-union-2026` | hybrid | 8 | 9 | 100.0 % | 100.0 % | 100.0 % | 12.0 | 13 709 | 62 376 |
| `insee-fr-micro-entrepreneurs` | dense | 3 | 8 | 71.4 % | 75.0 % | 81.8 % | 4.2 | 4 081 | 26 022 |
| `insee-fr-micro-entrepreneurs` | dense | 5 | 8 | 78.6 % | 87.5 % | 90.9 % | 7.1 | 6 879 | 26 022 |
| `insee-fr-micro-entrepreneurs` | dense | 8 | 8 | 92.9 % | 87.5 % | 100.0 % | 10.4 | 9 688 | 26 022 |
| `insee-fr-micro-entrepreneurs` | bm25 | 3 | 8 | 85.7 % | 87.5 % | 100.0 % | 4.1 | 3 684 | 26 022 |
| `insee-fr-micro-entrepreneurs` | bm25 | 5 | 8 | 85.7 % | 87.5 % | 100.0 % | 7.6 | 7 093 | 26 022 |
| `insee-fr-micro-entrepreneurs` | bm25 | 8 | 8 | 100.0 % | 100.0 % | 100.0 % | 10.8 | 10 021 | 26 022 |
| `insee-fr-micro-entrepreneurs` | hybrid | 3 | 8 | 78.6 % | 87.5 % | 90.9 % | 4.2 | 4 093 | 26 022 |
| `insee-fr-micro-entrepreneurs` | hybrid | 5 | 8 | 92.9 % | 87.5 % | 90.9 % | 7.0 | 6 648 | 26 022 |
| `insee-fr-micro-entrepreneurs` | hybrid | 8 | 8 | 100.0 % | 100.0 % | 100.0 % | 10.8 | 10 041 | 26 022 |

## Candidates rejetées par le vérifieur de référence

151 candidates, toutes, puis celles rejetées sur `key_exact`. Une recherche qui retrouve moins bien leurs citations que celles des questions acceptées suggère que des preuves manquées causent des rejets.

| Portée | Méthode | k | Questions | Citations trouvées | Questions couvertes | Bonne réponse trouvée par sa requête | Passages envoyés | Caractères envoyés | Caractères du document |
|---|---|---|---|---|---|---|---|---|---|
| `rejected` | dense | 3 | 151 | 88.1 % | 80.1 % | 87.8 % | 4.5 | 4 745 | 82 741 |
| `rejected` | dense | 5 | 151 | 91.7 % | 86.8 % | 90.5 % | 7.3 | 7 610 | 82 741 |
| `rejected` | dense | 8 | 151 | 97.5 % | 95.4 % | 95.8 % | 11.1 | 11 430 | 82 741 |
| `rejected` | bm25 | 3 | 151 | 91.7 % | 88.7 % | 94.2 % | 5.2 | 5 585 | 82 741 |
| `rejected` | bm25 | 5 | 151 | 95.7 % | 92.7 % | 97.9 % | 8.2 | 8 719 | 82 741 |
| `rejected` | bm25 | 8 | 151 | 98.6 % | 97.4 % | 98.9 % | 12.6 | 13 331 | 82 741 |
| `rejected` | hybrid | 3 | 151 | 93.9 % | 90.1 % | 95.2 % | 5.0 | 5 319 | 82 741 |
| `rejected` | hybrid | 5 | 151 | 97.8 % | 96.0 % | 97.4 % | 7.9 | 8 361 | 82 741 |
| `rejected` | hybrid | 8 | 151 | 97.8 % | 96.0 % | 98.9 % | 11.8 | 12 484 | 82 741 |
| `rejected:key_exact` | dense | 3 | 106 | 85.1 % | 79.2 % | 85.6 % | 4.6 | 4 880 | 93 312 |
| `rejected:key_exact` | dense | 5 | 106 | 88.7 % | 84.9 % | 88.6 % | 7.4 | 7 787 | 93 312 |
| `rejected:key_exact` | dense | 8 | 106 | 95.8 % | 93.4 % | 94.7 % | 11.4 | 11 947 | 93 312 |
| `rejected:key_exact` | bm25 | 3 | 106 | 90.5 % | 87.7 % | 93.2 % | 5.5 | 5 887 | 93 312 |
| `rejected:key_exact` | bm25 | 5 | 106 | 93.5 % | 90.6 % | 97.0 % | 8.5 | 9 117 | 93 312 |
| `rejected:key_exact` | bm25 | 8 | 106 | 97.6 % | 96.2 % | 98.5 % | 13.0 | 13 828 | 93 312 |
| `rejected:key_exact` | hybrid | 3 | 106 | 92.3 % | 88.7 % | 94.7 % | 5.1 | 5 537 | 93 312 |
| `rejected:key_exact` | hybrid | 5 | 106 | 96.4 % | 94.3 % | 96.2 % | 8.1 | 8 704 | 93 312 |
| `rejected:key_exact` | hybrid | 8 | 106 | 96.4 % | 94.3 % | 98.5 % | 12.1 | 12 914 | 93 312 |

## Fenêtres de passages (documents plus courts simulés)

Chaque question est rejouée sur une fenêtre de N passages contigus qui contient tous ses passages cités, à une position tirée au hasard ; les questions dont les citations débordent la fenêtre en sont exclues, comme les documents qui ne la dépassent pas.

| Fenêtre (passages) | Méthode | k | Questions | Citations trouvées | Questions couvertes | Bonne réponse trouvée par sa requête | Passages envoyés | Caractères envoyés | Caractères du document |
|---|---|---|---|---|---|---|---|---|---|
| `12` | dense | 3 | 284 | 93.6 % | 90.1 % | 92.7 % | 4.0 | 4 146 | 11 420 |
| `12` | dense | 5 | 284 | 98.1 % | 96.8 % | 96.9 % | 6.1 | 6 208 | 11 420 |
| `12` | dense | 8 | 284 | 99.6 % | 99.3 % | 99.2 % | 9.0 | 8 953 | 11 420 |
| `12` | bm25 | 3 | 284 | 95.7 % | 94.0 % | 96.3 % | 4.3 | 4 520 | 11 420 |
| `12` | bm25 | 5 | 284 | 98.4 % | 97.2 % | 98.2 % | 6.6 | 6 887 | 11 420 |
| `12` | bm25 | 8 | 284 | 99.6 % | 99.3 % | 99.2 % | 9.3 | 9 580 | 11 420 |
| `12` | hybrid | 3 | 284 | 96.1 % | 94.0 % | 96.6 % | 4.2 | 4 394 | 11 420 |
| `12` | hybrid | 5 | 284 | 98.1 % | 96.8 % | 98.7 % | 6.4 | 6 666 | 11 420 |
| `12` | hybrid | 8 | 284 | 99.8 % | 99.6 % | 99.7 % | 9.2 | 9 360 | 11 420 |
| `25` | dense | 3 | 256 | 89.3 % | 84.8 % | 88.7 % | 4.3 | 4 612 | 24 158 |
| `25` | dense | 5 | 256 | 95.1 % | 91.8 % | 94.2 % | 6.7 | 7 010 | 24 158 |
| `25` | dense | 8 | 256 | 97.8 % | 96.1 % | 97.1 % | 10.1 | 10 496 | 24 158 |
| `25` | bm25 | 3 | 256 | 92.8 % | 89.8 % | 95.6 % | 4.5 | 4 910 | 24 158 |
| `25` | bm25 | 5 | 256 | 95.3 % | 93.4 % | 96.8 % | 7.4 | 7 991 | 24 158 |
| `25` | bm25 | 8 | 256 | 98.4 % | 97.7 % | 98.8 % | 11.1 | 11 861 | 24 158 |
| `25` | hybrid | 3 | 256 | 92.2 % | 88.7 % | 94.2 % | 4.4 | 4 686 | 24 158 |
| `25` | hybrid | 5 | 256 | 96.0 % | 94.1 % | 97.4 % | 7.1 | 7 616 | 24 158 |
| `25` | hybrid | 8 | 256 | 98.4 % | 97.7 % | 98.5 % | 10.6 | 11 291 | 24 158 |
| `50` | dense | 3 | 224 | 88.1 % | 82.1 % | 87.1 % | 4.5 | 4 834 | 48 920 |
| `50` | dense | 5 | 224 | 92.7 % | 88.8 % | 91.4 % | 7.1 | 7 651 | 48 920 |
| `50` | dense | 8 | 224 | 96.1 % | 93.3 % | 95.4 % | 10.8 | 11 446 | 48 920 |
| `50` | bm25 | 3 | 224 | 92.2 % | 88.4 % | 94.1 % | 4.9 | 5 287 | 48 920 |
| `50` | bm25 | 5 | 224 | 94.0 % | 91.1 % | 95.7 % | 8.0 | 8 766 | 48 920 |
| `50` | bm25 | 8 | 224 | 97.2 % | 96.0 % | 98.3 % | 12.2 | 13 279 | 48 920 |
| `50` | hybrid | 3 | 224 | 91.7 % | 87.5 % | 92.7 % | 4.6 | 5 058 | 48 920 |
| `50` | hybrid | 5 | 224 | 95.3 % | 92.9 % | 96.0 % | 7.5 | 8 158 | 48 920 |
| `50` | hybrid | 8 | 224 | 97.7 % | 96.9 % | 98.0 % | 11.6 | 12 598 | 48 920 |
| `100` | dense | 3 | 98 | 81.1 % | 74.5 % | 78.2 % | 4.5 | 4 674 | 93 087 |
| `100` | dense | 5 | 98 | 87.4 % | 80.6 % | 86.5 % | 7.2 | 7 368 | 93 087 |
| `100` | dense | 8 | 98 | 93.1 % | 89.8 % | 93.2 % | 11.3 | 11 455 | 93 087 |
| `100` | bm25 | 3 | 98 | 90.3 % | 84.7 % | 91.0 % | 4.9 | 5 164 | 93 087 |
| `100` | bm25 | 5 | 98 | 92.0 % | 87.8 % | 95.5 % | 8.0 | 8 399 | 93 087 |
| `100` | bm25 | 8 | 98 | 94.9 % | 92.9 % | 97.0 % | 12.7 | 13 346 | 93 087 |
| `100` | hybrid | 3 | 98 | 88.6 % | 82.7 % | 90.2 % | 4.8 | 4 997 | 93 087 |
| `100` | hybrid | 5 | 98 | 93.7 % | 90.8 % | 95.5 % | 7.8 | 8 129 | 93 087 |
| `100` | hybrid | 8 | 98 | 96.0 % | 93.9 % | 95.5 % | 12.1 | 12 589 | 93 087 |

## Preuves du vérifieur en mode document entier

Aucun rapport fourni.
