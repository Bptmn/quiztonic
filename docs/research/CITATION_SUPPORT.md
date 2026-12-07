# Citations qui prouvent toute la réponse

> **État au 2026-12-07** : règles de décision écrites, mesures en cours.

## Règles fixées avant toute mesure (2026-12-07)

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
