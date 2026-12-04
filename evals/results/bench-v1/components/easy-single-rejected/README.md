# Questions faciles refusées par le vérifieur (2026-12-04)

> **État au 2026-12-04** : à jour. Mesure du seuil #4 sur nos propres questions faciles ([QUALITY_PHASE.md](../../../../../docs/research/QUALITY_PHASE.md), §4.5 et §5 point 3). Référence faite par des modèles ; aucune étiquette n'a été vérifiée par une personne.

**Ce que c'est.** Les 32 premiers essais que le vérifieur a refusés dans les deux runs `easy-single` du jeu d'entraînement (`2026-12-04_dev-easy-single_f6d0da0a_nojudge_r1` et `_r2`), pour l'un de ses cinq critères. Les refus des contrôles automatiques (doublons, citations introuvables, etc.) n'ont jamais atteint le vérifieur et n'y sont pas. Chaque question a été étiquetée option par option d'après le document seul, avec le même protocole que la [référence du run 1](../easy-single-reference/README.md) : Claude à l'aveugle, Mistral en second avis, puis un arbitrage des désaccords.

## Ce qu'elle dit

**26 des 32 questions refusées sont justes** : la bonne réponse est vraie, les trois autres sont fausses. Les 6 autres ont un vrai défaut, et le vérifieur a eu raison de les refuser.

| Motif du refus | Questions | Justes (refus à tort) | Défauts (refus mérité) |
|---|---|---|---|
| La bonne réponse ou sa citation (clé exacte, réponse non soutenue) | 8 | 4 | 4 |
| Mauvaises réponses trop faciles seulement | 21 | 19 | 2 |
| Difficulté ou énoncé seulement | 3 | 3 | 0 |
| **Total** | **32** | **26** | **6** |

**Part des bonnes questions que le vérifieur garde**, sur les premiers essais qu'il a jugés (322 acceptés, 32 refusés ; parmi les acceptés, 1,6 % de défauts comme dans la référence du run 1). Intervalle à 95 %, questions d'un même document comptées pour moitié :

| Lecture | Bonnes questions gardées | Intervalle |
|---|---|---|
| Verdict sur la clé seulement, comme sur Belebele (lecture du seuil #4 tel qu'écrit) | **99 %** (4 refus à tort sur 343) | 96 à 100 % |
| Tous les motifs de refus | **92 %** (26 refus à tort sur 343) | 87 à 96 % |
| Tous les motifs, sauf les 7 refus pour mauvaises réponses où Claude voit aussi une option faible | 94 % | 89 à 97 % |

- **Sur la bonne réponse, le vérifieur se trompe peu** : il conteste à tort 4 clés justes sur environ 340, loin des 14 % que suggérait Belebele. Belebele reformule ; nos questions faciles reprennent les mots du document, et le vérifieur les lit sans peine.
- **Ses refus à tort viennent surtout du critère « mauvaises réponses plausibles »** : 19 bonnes questions. La référence ne juge pas la plausibilité ; Claude, à qui l'on a demandé de signaler les mauvaises réponses faibles, en voit au moins une dans 7 de ces 19 questions. Ces refus coûtent un nouvel essai, pas une question fausse.
- **En passant** : 6 défauts arrêtés au premier essai, contre environ 5 qui passent le vérifieur (3 sur 182 livrées dans la référence du run 1). Sur ces petits nombres, le vérifieur arrête environ un défaut naturel sur deux.

## Fichiers

| Fichier | Contenu |
|---|---|
| `items.jsonl` | Les 32 questions refusées, avec la bonne réponse voulue et les motifs du refus : pour le calcul, jamais montrés aux annotateurs |
| `labels-claude-high.json` | Claude Opus 5.5, raisonnement poussé, à l'aveugle, 5 lots de documents. En plus des étiquettes habituelles, le champ `implausible` liste les mauvaises réponses qu'il juge faibles (indicatif, sans second avis) |
| `labels-mistral-large.json` | Mistral Large (`quality annotate-llm`), un appel par document, 0,08 $ ; quelques refus « service saturé » (429) relancés automatiquement |
| `labels-arbitration.json` | Les 3 désaccords de verdict, tranchés par Claude au raisonnement maximal, qui voit les deux avis en A et B dans un ordre tiré au hasard (champ `order`) ; deux arbitres, un par fichier de documents, chacun avec le texte entier |
| `labels-final.json` | La référence, construite par `evals.bench.annotate.reference_labels` : 26 questions en confiance haute, 3 moyenne, 3 basse (arbitrage) |

**Comment la refaire**, gratuitement, avec [`docs/research/scripts/easy_reference_items.py`](../../../../../docs/research/scripts/easy_reference_items.py) : `rejected` extrait les questions des deux runs, `batches` prépare les lots à l'aveugle (hors du dépôt), `final` construit la référence.

**Contrôles d'accès.** D'après leurs journaux, les annotateurs et les arbitres Claude n'ont lu que leur consigne et leur lot (ou leur fichier d'arbitrage), et n'ont écrit que leur fichier d'étiquettes.

## Limites

- **Petit échantillon** : 32 questions refusées. L'intervalle des « tous motifs » chevauche le seuil de 90 %.
- **Options dans l'ordre du générateur** : un essai refusé n'est jamais mélangé, et sa bonne réponse est souvent la première option. Les annotateurs ne le savaient pas, mais cette régularité aurait pu les influencer.
- **Famille Anthropic** : Claude annote des questions écrites par Haiku, et l'arbitre est aussi un Claude ; Mistral sert de contrepoids.
- **Défauts parmi les acceptés estimés** : le taux de 1,6 % vient des 182 questions livrées du run 1, pas des premiers essais acceptés du run 2.
