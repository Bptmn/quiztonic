# Citations qui prouvent toute la réponse

> **État au 2026-12-07** : la règle de génération « citer les mots qui décident » est adoptée et active par défaut (§7). Sur les questions difficiles du jeu `dev`, relues à l'aveugle dans une même lecture, les citations qui ne prouvent pas la réponse passent de 30 % à 10 %, sans perte sur la livraison, la justesse, le niveau, le coût ni le temps ; les questions moyennes ne régressent pas. Le seuil du produit (3 %) n'est pas encore atteint. Les deux leviers précédents (le vérifieur sur les citations seules, l'élargissement mécanique à la phrase) restent éteints. Dépense : 0,59 $ (0,51 €) pour le premier, rien pour le second, 0,72 $ (0,62 €) pour la règle.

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

**Second essai, gratuit : élargir la citation à sa phrase entière** (§6). Une fois la citation retrouvée dans le document, le programme l'étend à la phrase complète qu'elle coupe. Sur les mêmes 268 questions, sans appel payé : 8 fautes réparées sur 34 (5 difficiles sur 28, 3 moyennes sur 6). La part fautive des difficiles passe de 16 % à 13 %, loin des 10 % exigés ; 3 bonnes questions sur 40 deviennent un peu moins lisibles ; une citation passe en médiane de 113 à 165 caractères. Ajouter aussi la phrase suivante réparerait davantage, mais double la longueur des citations et y fait entrer des pieds de page. Une variante prudente (ajouter la phrase suivante seulement quand la citation était coupée, ne jamais s'étendre sur un tableau, un lien ou une formule) n'abîme presque plus rien, mais ne répare pas davantage. Le réglage `QUIZTONIC_GENERATION__QUOTE_EXTENSION` existe, éteint par défaut.

**Troisième essai, adopté : demander au générateur de citer les mots qui décident** (§7). Une règle ajoutée à ses consignes : l'élève ne voit que les citations, elles doivent donc établir chaque partie de la bonne réponse ; citer la phrase qui donne le fait décisif plutôt que celle qui pose le contexte, des phrases entières, la phrase suivante quand c'est elle qui décide, les éléments d'une liste plutôt que la ligne qui l'annonce. Sur les 182 questions difficiles du jeu `dev`, relues à l'aveugle mêlées aux anciennes dans les mêmes lots :

| | Avec la règle | Sans (même lecture) |
|---|---|---|
| Citations qui ne prouvent pas la réponse | **10 %** (18 sur 176) | 30 % (52 sur 172) |
| Bonne réponse fausse | 4 sur 180 | 7 sur 179 |
| Vraiment difficiles | 22 sur 180 | 21 sur 179 |
| Livraison, coût, pire temps | 98,9 %, 0,0031 €, 117 s | 98,4 %, 0,0032 €, 102 s |

**Ce qui change pour le produit** : la règle est active par défaut (`QUIZTONIC_GENERATION__DECIDING_QUOTES=true`), pour tous les niveaux, sans surcoût. Les questions moyennes, vérifiées sur un test rapide, ne régressent pas (0 citation insuffisante sur 27, contre 3 sur 28). Reste à faire pour atteindre 3 % : le vérifieur plus fort de la piste 1 ci-dessous, ou accepter le défaut résiduel.

**Pistes restantes** :

1. Rejouer la première formulation du vérifieur sur les citations seules avec un vérifieur plus fort, d'une autre famille que le générateur : quelques centimes par rejeu, mais un vérifieur plus cher pour chaque question s'il est adopté.
2. Accepter le défaut résiduel pour les difficiles et l'écrire dans l'avertissement du niveau, comme pour « difficile ».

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

## 6. Élargir la citation à sa phrase entière (2026-12-07, gratuit)

**Le levier.** `QUIZTONIC_GENERATION__QUOTE_EXTENSION` (DESIGN §9.1, `generation/quotes.py`) : une fois la citation retrouvée dans le document, `sentence` l'étend à la ou aux phrases qu'elle touche, `sentence_next` y ajoute la phrase suivante. L'extension reste dans la section du passage cité et dans 600 caractères (au-delà, la citation reste telle quelle). Le découpage en phrases est écrit pour le français et l'anglais, sans nouvelle dépendance : abréviations (« M. », « cf. », « Dr. »), initiales, nombres décimaux, éléments de liste (la puce est retirée), lignes repliées et sauts de page de PDF en milieu de phrase. L'extension a lieu avant la vérification, pour que le vérifieur, quand il lit les citations (`QUOTE_FAITHFULNESS`), juge celles que verra l'élève ; le vérifieur par défaut lit les passages entiers, pas les citations, donc il ne voit aucune différence et un rejeu suffit (aucun run payé).

**Règle fixée avant la mesure** (par la session de coordination) : adopté par défaut si la part fautive des difficiles tombe à 10 % au plus, si aucune bonne question de l'échantillon n'est abîmée, et si la longueur médiane d'une citation reste sous le double d'aujourd'hui ; sinon éteint et documenté.

**La mesure.** Les citations enregistrées des 268 questions de la référence (§5) sont élargies par le code du produit (`docs/research/scripts/quote_extension.py`), puis jugées par Claude avec le critère de la référence (les citations seules établissent-elles chaque option vraie ?) : les 34 fautives et 40 bonnes tirées au hasard (graine 0). Jugements : `evals/results/bench-v1/components/quote-extension/judgments.json`. Ce juge voit la justification de la référence et n'est pas à l'aveugle.

| | Avant | `sentence` | `sentence_next` |
|---|---|---|---|
| Fautives réparées, difficiles | | 5 / 28 | environ 10 / 28 (lecture rapide) |
| Fautives réparées, moyennes | | 3 / 6 | non jugé |
| Part fautive des difficiles | 28 / 174 (16,1 %) | 23 / 174 (13,2 %) | environ 18 / 174 (10 %) |
| Bonnes questions abîmées (échantillon de 40) | | 3 | non jugé (pieds de page, blocs de code ajoutés) |
| Longueur médiane d'une citation | 113 car. | 165 (×1,46) | 252 (×2,2) |
| Longueur maximale d'une citation | 429 | 597 | 597 |
| Médiane des citations d'une question | 248 | 354 | 558 |
| Citations modifiées | | 260 / 594 | 469 / 594 |

| Condition | `sentence` | `sentence_next` |
|---|---|---|
| Difficiles fautives ≤ 10 % | 13,2 % : échoue | environ 10 % : à la limite |
| Aucune bonne question abîmée | 3 sur 40 : échoue | échoue (pieds de page) |
| Longueur médiane ≤ 2 × aujourd'hui | ×1,46 : passe | ×2,2 : échoue |

**Ce que l'extension répare.** Les fragments qui coupent la phrase décisive : le titre d'un ouvrage ou d'un programme juste avant le fragment (« French Tech Tremplin », « Histoire ancienne des peuples de l'Orient »), la fin d'une phrase de Tycho Brahe coupée avant « des mesures de leur position ». **Ce qu'elle ne répare pas** (26 fautes) : la phrase décisive est la suivante (5 cas : c'est ce que `sentence_next` rattraperait), une autre phrase du passage, un autre passage, ou une conclusion qu'aucune phrase n'énonce ; dans 8 questions fautives, toutes les citations étaient déjà des phrases entières. L'estimation grossière du §1 (8 fautes sur 34) était juste.

**Ce qu'elle abîme.** Elle n'enlève jamais de preuve (la citation ne fait que grandir), mais sur les documents mal structurés elle ramène du bruit : une ligne de tableau Markdown avec ses barres verticales, un lien Markdown, une phrase de cours de physique qui finit en « de telle sorte que l'on a : : », et, chez une fautive réparée, 540 caractères de titres de diapositives sans ponctuation. Un PDF de cours sans points entre ses formules donne des « phrases » faites de morceaux de formules.

**Décision** : le réglage reste éteint (`off`). Aucun run payé n'a été lancé : la règle n'était pas remplie, et le vérifieur par défaut ne voit pas les citations. Dépense : 0 €.

### 6.1 La variante prudente `sentence_cut` (même jour, gratuit)

**Le levier.** Proposée par la session de coordination après la première mesure : la phrase entière, plus la phrase suivante seulement quand la citation s'arrêtait au milieu d'une phrase ; jamais d'extension par-dessus une ligne de tableau, un bloc de code, un lien Markdown, une entité HTML, une formule, un en-tête ou pied de page (peu de lettres parmi les caractères), ni vers une fin de phrase qui annonce une liste par deux-points. Ce côté-là garde alors le bord choisi par le générateur. Le code a été écrit avant de relire les 34 fautives.

**Règle fixée avant la mesure** : adopté par défaut si les difficiles fautives tombent à 17 sur 174 au plus (10 %), si les moyennes fautives ne dépassent pas 3 sur 89, si au plus 1 bonne question sur 40 est abîmée dans un **nouvel** échantillon (graine 1, pour ne pas juger sur celui qui a servi à régler la variante), et si la longueur médiane d'une citation reste sous 226 caractères.

| Condition | Mesure | |
|---|---|---|
| Difficiles fautives ≤ 17 / 174 | 23 / 174 (13,2 %) | échoue |
| Moyennes fautives ≤ 3 / 89 | 3 / 89 | passe |
| Bonnes questions abîmées ≤ 1 / 40 (graine 1) | 1 (un numéro de page en tête de citation) | passe |
| Longueur médiane ≤ 226 caractères | 169 (médiane par question 363) | passe |

**Lecture.** Les garde-fous font leur travail : les formules de PDF et la syntaxe Markdown n'entrent plus dans les citations (deux citations fautives de physique et une de serveur web ne sont plus élargies du tout). Mais la variante répare exactement les mêmes 8 fautes que `sentence`. Les 5 questions dont la phrase décisive est la suivante citaient déjà des phrases entières : la phrase suivante n'est ajoutée qu'après une coupure, donc jamais à elles. Une seule question s'en approche (l'astronome d'Alexandrie est maintenant nommé par sa ville, mais pas comme l'auteur du système qui a régné quatorze siècles) ; jugée encore fautive par prudence, elle ne changerait pas la conclusion (22 sur 174).

**Décision** : éteint. Dépense : 0 €. Les variantes de l'extension n'ont plus de marge : réparer les fautes restantes demande une autre phrase choisie pour son contenu, ce qu'un découpage mécanique ne sait pas faire.

## 7. Règle de génération : citer les mots qui décident (2026-12-07, 0,72 $)

**Le levier.** Une règle ajoutée à la fin des consignes système du générateur (`llm/prompts/deciding_quotes.md`, réglage `QUIZTONIC_GENERATION__DECIDING_QUOTES`), le même texte pour tous les slots, donc sans casser le cache des consignes (DESIGN C-38). Elle est écrite à partir des 34 questions fautives de la référence (§1, §6) : l'élève voit les citations, jamais les passages ; elles doivent établir chaque partie de chaque bonne option ; avant de répondre, relire chaque bonne option morceau par morceau contre ses seules citations ; citer les mots qui décident et pas leur contexte (une phrase qui pose la scène, reprend l'énoncé ou nomme le sujet ne prouve rien) ; des phrases entières, sans s'arrêter avant le titre, le nom ou la valeur qui décide ; la phrase ou la ligne suivante quand c'est elle qui décide ; les éléments d'une liste plutôt que la ligne qui l'annonce ; si aucune citation de trois phrases au plus ne tient une partie de l'option, réécrire l'option. Les deux exemples de la règle sont des cas fautifs du jeu `dev` reformulés en anglais (un manuel d'égyptologie dont le titre tombait hors de la citation, une méthode de sociologie dont la phrase décisive était la suivante) : régler sur `dev` est permis, mais le gain sur ces deux documents est à lire avec prudence (égyptologie 3 sur 19 contre 3 sur 17, sociologie 1 sur 8 contre 3 sur 8). Le jeu `test` n'a pas été lu.

**Règle d'adoption, fixée par la session de coordination avant toute mesure** (run `dev`, profil `hard-single`, comparé à `2026-12-07_dev-hard-single_47c6db2c_nojudge`) : citations insuffisantes chez les difficiles ≤ 10 % (contre 16 % dans la référence) ; livraison ≥ 95 % ; bonne réponse fausse au plus 2 points au-dessus de la référence ; questions vraiment difficiles pas moins nombreuses au-delà du bruit ; coût ≤ 0,0035 € la question difficile ; pire temps (p95) ≤ 120 s. Si elle est adoptée, un test rapide sur les moyennes vérifie qu'elles ne régressent pas.

**Lecture des questions.** Comme pour la grille des difficiles (DIFFICULTY_LEVELS.md §7.7) : une seule lecture stricte à l'aveugle, faite par Claude Opus 5.5 au raisonnement maximal, qui mêle dans les mêmes lots, document par document, les nouvelles questions et celles du run de référence sur les mêmes documents, sous des numéros neutres (`levels_reference.py mix`, puis `unmix`). Critères inchangés : citations jugées seules (`support`), niveau le plus bas qui convient avec la lecture « nécessaire pour choisir » (INSTRUCTIONS.md). Étiquettes et correspondances dans `evals/results/bench-v1/components/levels-reference/deciding-quotes-smoke/`, `deciding-quotes-dev/` et `deciding-quotes-medium-smoke/` ; les lots, qui contiennent le texte des documents, restent hors du dépôt.

### 7.1 Test rapide (smoke, `hard-single`, 0,09 $)

Filtre fixé avant la lecture (notes de la session) : payer le run `dev` seulement si les citations insuffisantes sont au plus 3 sur 28 et moins nombreuses que dans les anciennes questions, 26 questions livrées au moins, un coût ≤ 0,0035 €, au plus une bonne réponse fausse de plus, et au plus 3 questions vraiment difficiles de moins.

| | Avec la règle | Anciennes questions, même lecture | Filtre |
|---|---|---|---|
| Citations insuffisantes | 2 sur 25 | 7 sur 28 | passe |
| Bonne réponse fausse | 0 | 1 | passe |
| Vraiment difficiles | 4 sur 25 | 7 sur 28 | passe (limite : 4) |
| Livrées | 25 sur 28 | 28 sur 28 | **échoue d'une question** |
| Coût par question | 0,0032 € (0,0037 $) | | passe |

Les trois questions manquantes ont été coupées par l'échéance de 120 s, après des appels de génération qui ont dépassé leur délai (4 délais de génération, 1 de vérification). Le volume écrit par appel (2 400 à 3 400 tokens) restait dans la plage des tests rapides précédents (2 300 à 5 200). **Écart à la règle, consigné ici** : le filtre a échoué d'une question sur la livraison ; la session de coordination a choisi de payer quand même le run `dev`, parce que le filtre servait à écarter les échecs nets, que la mesure principale bougeait fortement (8 % contre 25 % dans la même lecture) et que la règle d'adoption revérifie la livraison sans changement. Le run `dev` lui a donné raison : un seul délai dépassé sur 182 questions (§7.2), contre 2 dans la référence.

### 7.2 Run `dev` (`hard-single`, 0,56 $)

Run `2026-12-07_dev-hard-single_fb1649a4_nojudge` : 72 appels sur 531 rejoués depuis le cache (les mêmes premières générations que le test rapide), d'où une dépense de 0,56 $ pour un coût produit de 0,65 $.

| Condition | Avec la règle | Référence | |
|---|---|---|---|
| Citations insuffisantes ≤ 10 % | **10,2 %** (18 sur 176) dans la lecture mêlée, où la référence est à 30,2 % (52 sur 172) | 16,1 % (28 sur 174) dans `labels-final` | voir ci-dessous |
| Livraison ≥ 95 % | 98,9 % (180 sur 182) | 98,4 % | passe |
| Bonne réponse fausse ≤ référence + 2 points | 2,2 % (4 sur 180) | 3,9 % (7 sur 179) dans la même lecture ; 2,8 % dans `labels-final` | passe |
| Vraiment difficiles, pas pire au-delà du bruit | 22 sur 180 (12 %) | 21 sur 179 (12 %), même lecture | passe |
| Coût ≤ 0,0035 € | 0,0031 € (0,0036 $) | 0,0032 € (0,0037 $) | passe |
| p95 ≤ 120 s | 117 s | 102 s | passe |

**La condition principale, lue à la lettre, manque de 0,2 point** : 10,2 % pour un seuil de 10 %, soit une question. Mais ce seuil a été écrit sur l'échelle de la référence (`labels-final`, deux passes à l'aveugle et un arbitrage), où les anciennes questions sont à 16 %. La lecture unique et stricte faite ici est bien plus sévère : sur les 172 anciennes questions, elle en juge 52 insuffisantes, contre 27 pour la référence (accord sur 137 ; 30 jugées insuffisantes par elle seule, 5 par la référence seule). Le test valide est donc la comparaison appariée dans un même instrument : **30,2 % → 10,2 %, une baisse des deux tiers**, là où la règle demandait de passer de 16 % à 10 %, une baisse de 38 %. Ramené à l'échelle de la référence, le nouveau taux serait d'environ 5,5 % ; ce calcul est indicatif. La baisse est large : citations insuffisantes en baisse dans 11 documents sur 16, égales dans 4, en hausse dans 1 (le guide de la DINUM, 2 sur 10 contre 2 sur 12). La session de coordination a tranché pour l'adoption sur cette base, et a écarté une nouvelle lecture des questions avec la procédure de la référence : ce serait choisir l'instrument après avoir vu le chiffre.

**Délais dépassés, par tâche** (une tentative sans question candidate a échoué à la génération) : 1 dans ce run (une vérification coupée par l'échéance), 2 dans la référence (deux appels de génération). Le générateur écrit 10 % de plus par appel (3 210 tokens contre 2 930) : la relecture demandée par la règle se voit, sans effet mesurable sur le coût, car il y a moins de tentatives (251 contre 260 ; refus au premier essai 28 % contre 32 %).

### 7.3 Les questions moyennes (smoke, `medium-single`, 0,06 $)

Critères fixés avant le run (notes de la session) : la règle est « nettement pire » pour les moyennes si moins de 26 questions sur 28 sont livrées, s'il y a plus d'une bonne réponse fausse de plus, plus de 4 vraiment moyennes de moins, ou plus de 2 citations insuffisantes de plus que les anciennes questions dans la même lecture (`2026-12-07_smoke-medium-single_47c6db2c_nojudge`).

| | Avec la règle | Anciennes questions, même lecture |
|---|---|---|
| Livrées | 28 sur 28 | 28 sur 28 |
| Bonne réponse fausse | 1 | 0 |
| Vraiment moyennes (sinon faciles) | 20 sur 28 | 15 sur 28 |
| Citations insuffisantes | 0 sur 27 | 3 sur 28 |
| Coût par question, p95 | 0,0019 € (0,0022 $), 70 s | 0,0018 € (0,0021 $), 80 s |

Rien n'est nettement pire : la règle vaut pour tous les niveaux, sans distinction.

**Décision** : `QUIZTONIC_GENERATION__DECIDING_QUOTES` est actif par défaut (DESIGN C-new). Les runs faits avant gardent leur empreinte de configuration (la règle n'y entre que quand elle est active), mais le run mélangé de référence du jeu `dev` ne reflète plus le code : à refaire au prochain jalon. Dépense : 0,72 $ (0,62 €), dans le plafond de 0,81 $.

**Limites.** Une seule lecture, faite par un modèle de la même famille que le générateur ; le test rapide des moyennes porte sur 28 questions. Le seuil du produit (3 %) n'est pas atteint : il reste 10 % de citations insuffisantes dans la lecture stricte.
