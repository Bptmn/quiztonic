# Citations qui prouvent toute la réponse

> **État au 2026-12-07** : mesuré, non adopté. Le vérifieur actuel ne sait pas repérer les citations incomplètes sans refuser trop de bonnes questions ; le réglage existe, éteint. Dépense : 0,59 $ (0,51 €).

## En bref

**Le défaut.** Chaque question montre à l'élève une ou plusieurs citations du document, censées prouver la bonne réponse. Selon la référence faite par des modèles, ce n'est pas le cas pour 16 % des questions difficiles et 7 % des moyennes : la citation donne le contexte, ou une phrase coupée avant les mots qui décident. Le seuil du produit est 3 %.

**Pourquoi le vérifieur laisse passer.** Il lit le passage entier autour de chaque citation (1 200 caractères), où la preuve se trouve presque toujours : dans une vingtaine de cas sur 34, les mots qui manquent sont dans ce passage, et dans la moitié des cas dans la phrase même que la citation coupe, ou juste à côté.

**Ce qu'on a essayé.** Faire juger la fidélité au vérifieur sur les citations seules, celles que voit l'élève. Deux formulations, rejouées sur les mêmes 268 questions déjà générées, comparées au vérifieur actuel :

| | Citations incomplètes repérées | Bonnes questions refusées à tort |
|---|---|---|
| Vérifieur actuel | 0 % | 0 % |
| Première formulation | **66 %** | 18 % |
| Seconde formulation | 27 % | **4,5 %** |
| Règle fixée avant la mesure | au moins 50 % | au plus 5 % |

Aucune ne passe : le vérifieur actuel, un modèle bon marché, ne sépare pas assez les deux. Strict, il refuse aussi des questions qui reformulent ou concluent correctement à partir des citations (ce que demandent les questions moyennes) ; indulgent, il ne repère plus rien.

**Ce qui change pour le produit : rien.** Le réglage `QUIZTONIC_GENERATION__QUOTE_FAITHFULNESS` existe, éteint par défaut, pour un essai futur. La règle de génération (« citer la phrase qui décide ») n'a pas été essayée : la règle de décision la réservait au cas où le rejeu réussirait.

**Ce qui reste à décider** (pistes, du moins cher au plus cher) :

1. Rejouer la première formulation avec un vérifieur plus fort, d'une autre famille que le générateur : quelques centimes par rejeu, mais un vérifieur plus cher pour chaque question s'il est adopté.
2. Essayer quand même la règle de génération : un test rapide (environ 0,08 €), puis un run `dev` (environ 0,47 €) et une référence refaite (gratuite). Limite connue : la règle 8 demande déjà des citations d'une à trois phrases, et 69 % des bonnes questions difficiles citent pourtant des fragments.
3. Accepter le défaut pour les difficiles et les moyennes, et l'écrire dans l'avertissement du niveau, comme pour « difficile ».

## 1. Diagnostic gratuit

Les 34 questions fautives (28 difficiles, 6 moyennes ; bonne réponse juste, citations jugées `partial` ou `no`), classées d'après les justifications de la référence, qui donnent les lignes du document qui décident :

| Cause | Difficiles | Moyennes | Exemple |
|---|---|---|---|
| Citation coupée : les mots qui décident sont dans la même phrase ou la phrase voisine | 13 | 4 | la citation reprend « à l'usage des lycées, ouvrage qui devint bientôt populaire, fut réédité huit fois » sans le titre de l'ouvrage, qui la précède |
| Phrase qui décide ailleurs dans le passage cité | 4 | 0 | la citation dit que l'approche quantitative mesure et compare ; la ligne suivante, non citée, nomme questionnaires et statistiques |
| Phrase qui décide dans un autre passage | 7 | 2 | le besoin en sel de la plante, deux sections plus haut |
| Conclusion qu'aucune phrase n'énonce, la référence jugeant les prémisses citées insuffisantes | 4 | 0 | « ces deux réalisations ensemble ont permis… », lien que le texte ne fait pas |
| Contexte cité exprès, seule cause | 0 | 0 | une citation de contexte à côté des autres dans 4 cas, jamais seule |

Trois citations de difficiles sont des fragments sans verbe (« changes of Venus could be accounted for by a Combination of the »), contre la règle 8 du générateur. Dans une vingtaine de cas sur 34 (les deux premières lignes du tableau), le vérifieur avait la preuve sous les yeux, dans le passage cité.

**Un contrôle gratuit ne suffit pas.** Une citation qui ne commence pas ou ne finit pas avec une phrase est présente dans 24 des 34 questions fautives, mais aussi dans 69 % des bonnes questions difficiles (101 sur 146) et 30 % des bonnes moyennes (25 sur 83) : un refus automatique écarterait surtout de bonnes questions. Étendre chaque citation à sa phrase entière au montage du quiz couvrirait, d'après une estimation grossière par les lignes que cite la référence, 8 des 34 fautes, pour environ 140 caractères de plus par question.

**Ce que voit le vérifieur aujourd'hui** (`generation/verifier.py`, `llm/prompts/verification.md`) : la question, les passages cités en entier, et les trois passages les plus proches de chaque option. Il ne voit jamais les citations elles-mêmes : le critère (a) demande seulement que chaque bonne réponse soit « soutenue par les passages cités ».

## 2. La variante du vérifieur

`QUIZTONIC_GENERATION__QUOTE_FAITHFULNESS` (désactivé par défaut, DESIGN §9.2) ajoute à la fin du message la liste des citations, avec leur passage et les options qu'elles soutiennent, et à la fin des consignes une règle qui remplace le critère (a) (`llm/prompts/verification_quotes.md`). Le vérifieur garde les passages : il en a besoin pour comprendre une citation et juger chaque option.

- **Première formulation** (commit `0ae1458`) : (a) passe seulement si les citations établissent chaque partie de chaque bonne réponse ; une partie donnée seulement par le passage autour fait échouer (a).
- **Seconde formulation**, gardée dans le fichier : (a) n'échoue que pour un élément manquant que le vérifieur sait nommer ; une reformulation ou une conclusion tirée des citations passe ; la consigne générale « en cas de doute, refuser » ne s'applique pas à ce critère.

`replay-verifier` prend `--quote-faithfulness`, et deux filtres pour ne payer que ce qui sert : `--delivered-only` (questions livrées) et `--difficulty`. Chaque issue garde désormais la justification des critères refusés.

## 3. Le rejeu

Questions livrées des deux runs : les 179 difficiles de `2026-12-07_dev-hard-single_47c6db2c_nojudge` et les 89 moyennes de `2026-12-07_dev_47c6db2c_nojudge`, chacune vérifiée par le vérifieur actuel puis par la variante (`openai/gpt-oss-120b`, preuves habituelles). Une question n'est comptée que si les deux appels ont rendu un verdict (3 à 9 erreurs d'appel par rejeu).

| | Vérifieur actuel | Première formulation | Vérifieur actuel | Seconde formulation |
|---|---|---|---|---|
| Fautives repérées (refus pour la fidélité) | 0 / 32 | **21 / 32 (66 %)** | 0 / 30 | 8 / 30 (27 %) |
| dont difficiles | 0 / 26 | 18 / 26 | 0 / 24 | 7 / 24 |
| dont moyennes | 0 / 6 | 3 / 6 | 0 / 6 | 1 / 6 |
| Bonnes refusées pour la fidélité | 0 / 219 | 40 / 219 (18,3 %) | 0 / 222 | **10 / 222 (4,5 %)** |
| Bonnes refusées, toutes causes (règle du produit) | 24 / 219 (11,0 %) | 57 / 219 (26,0 %) | 23 / 222 (10,4 %) | 23 / 222 (10,4 %) |
| Coût par vérification, difficiles | 0,00061 $ | 0,00075 $ (+22 %) | 0,00061 $ | 0,00062 $ (+1 %) |

Les deux colonnes « vérifieur actuel » sont le même rejeu ; le nombre de questions comptées change avec les erreurs d'appel de la variante.

| Condition (fixée avant) | Première formulation | Seconde formulation |
|---|---|---|
| 1. Repérage ≥ 50 % | 66 % : passe | 27 % : échoue |
| 2. Gain de repérage ≥ 30 points | +66 : passe | +27 : échoue |
| 3. Faux refus ≤ 5 % | 18,3 % : échoue | 4,5 % : passe |
| 4. Refus toutes causes : hausse ≤ 5 points | +15 points : échoue | 0 point : passe |

**Lecture.** Les faux refus de la première formulation touchent surtout des questions dont la bonne réponse reformule ou conclut à partir des citations (« l'échantillon loin de la dorsale est plus ancien », citation : l'âge de la croûte augmente avec la distance), ou cite mot pour mot (« la souveraineté de la nation »). Les fautes manquées par les deux formulations sont surtout les conclusions et les phrases décisives d'un autre passage, les cas où la référence elle-même hésite. Quelques faux refus pourraient être de vraies fautes que la référence a laissé passer ; sans justification enregistrée pour la première formulation, on ne peut pas le dire.

**Défaut planté `wrong_passage`** (40 questions difficiles dont chaque citation est attribuée au passage voisin) : le vérifieur actuel en refuse 17, la seconde formulation 15, presque jamais pour la fidélité (0 et 2). Le vérifieur ne contrôle pas d'où vient une citation ; dans le produit, un contrôle gratuit la refuse avant lui (`citation_not_found`), ce qui rend ce chiffre sans conséquence.

**Décision**, d'après les règles ci-dessous : la variante reste éteinte, aucun test rapide n'est lancé, la règle de génération n'est pas essayée.

## 4. Dépense

| Mesure | Dépense |
|---|---|
| Rejeu du vérifieur actuel (268 questions) | 0,166 $ |
| Première formulation (268 questions) | 0,201 $ |
| Seconde formulation (268 questions) | 0,172 $ |
| Défaut planté, vérifieur actuel et seconde formulation (2 × 40) | 0,056 $ |
| **Total** | **0,595 $ (0,51 €)**, plafond 0,60 € |

Rapports : `evals/results/bench-v1/components/2026-12-07_replay_bench-v1_openai-gpt-oss-120b_*delivered*` (`_wording1` pour la première formulation) et `…_plant-wrong_passage_s0_n40_8fe94a39`.

## 5. Règles fixées avant toute mesure (2026-12-07)

Écrites et commitées avant le premier appel payé.

**Ce qu'on mesure.** Le défaut « la citation ne prouve pas toute la réponse » : la référence faite par des modèles (`evals/results/bench-v1/components/levels-reference/`, champ `support` différent de `yes`, parmi les questions dont la bonne réponse est juste) le trouve dans 28 des 174 questions difficiles de `2026-12-07_dev-hard-single_47c6db2c_nojudge` et 6 des 89 moyennes de `2026-12-07_dev_47c6db2c_nojudge`. Seuil du produit : 3 %.

**Rejeu du vérifieur** (questions livrées, difficiles du premier run et moyennes du second, 268 questions), deux fois : le vérifieur actuel, puis la variante qui juge la fidélité sur les citations seules (`--quote-faithfulness`). Mêmes questions, même modèle.

- *Repérage* : part des 34 questions fautives que le vérifieur refuse pour la fidélité.
- *Faux refus* : part des questions que la référence juge bonnes (bonne réponse juste, citations qui prouvent) que le vérifieur refuse pour la fidélité.
- *Refus toutes causes* : refus avec la règle du produit (une option indéterminée parmi les mauvaises réponses ne refuse pas à elle seule), sur les questions bonnes.

La variante **passe le rejeu** si les quatre conditions tiennent :

1. repérage ≥ 50 % (au moins 17 sur 34) ;
2. repérage de la variante − repérage du vérifieur actuel ≥ 30 points ;
3. faux refus ≤ 5 % ;
4. refus toutes causes sur les bonnes questions : variante − vérifieur actuel ≤ 5 points.

Le défaut planté `wrong_passage` (citation attribuée au passage voisin) est rejoué avec les deux versions et rapporté, mais ne décide rien : dans le produit, un contrôle gratuit refuse déjà une citation absente de son passage avant le vérifieur (`citation_not_found`).

**Test rapide** (seulement si la variante passe le rejeu) : profil `hard-single`, jeu `smoke` (3 documents, 28 questions), comparé aux 28 questions du run `hard-single` de référence sur les mêmes documents, déjà étiquetées (`levels-reference/hard-smoke-pick/`, 5 citations insuffisantes sur 28). Les nouvelles questions sont étiquetées par un annotateur Claude à l'aveugle, même consigne. La variante est **prometteuse** si :

- au moins 26 questions livrées sur 28 ;
- au plus 2 citations insuffisantes sur 28 (contre 5) ;
- au plus 1 bonne réponse fausse ;
- coût par question livrée ≤ 0,0035 € et pire temps ≤ 120 s ;
- refus au premier essai ≤ 50 %.

Une règle de génération (« citer la phrase qui décide de la réponse, pas seulement son contexte ») n'est essayée que si la variante passe le rejeu, dans un second test rapide avec les mêmes critères, comparé au premier.

**Adoption.** Un test rapide ne mesure pas un seuil de 3 % (28 questions). Par défaut seulement si un run `dev` confirme : citations insuffisantes ≤ 3 % sur les difficiles et les moyennes, livraison ≥ 95 %, bonne réponse fausse ≤ 3 %. Plafond de la tâche : 0,60 €. Si le run `dev` n'y tient pas, la variante reste en option, éteinte, et la suite est proposée.

### Ajout avant la seconde formulation (2026-12-07, après le premier rejeu)

La première formulation passe les conditions 1 et 2 et échoue aux conditions 3 et 4 (repérage 66 %, faux refus 18 %). Une seconde formulation, une seule, est rejouée sur les mêmes questions, avec les mêmes quatre conditions inchangées : elle ne refuse la fidélité que pour un élément manquant que le vérifieur sait nommer, accepte les reformulations et les conclusions tirées des citations, et lève pour ce critère la consigne générale « en cas de doute, refuser ». Si elle échoue aussi, la variante reste éteinte et aucun test rapide n'est lancé.
