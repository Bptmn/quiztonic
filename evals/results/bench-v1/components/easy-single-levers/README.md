# Premier levier sur les mauvaises réponses des questions faciles (2026-12-04)

> **État au 2026-12-04** : à jour. Mesure du premier levier du chantier « mauvaises réponses » ([QUALITY_PHASE.md](../../../../../docs/research/QUALITY_PHASE.md), §4.6 et §5 point 2). Verdict : **pas de gain**, les deux réglages restent éteints. L'explication par un écho de sens, avancée ci-dessous, a été mesurée ensuite et ne tient que pour quelques questions ([`easy-single-echo/`](../easy-single-echo/README.md)). Référence de justesse faite par des modèles ; aucune étiquette n'a été vérifiée par une personne.

**Ce qui a été essayé.** Deux réglages, éteints par défaut (DESIGN C-43), allumés ensemble :

- `QUIZTONIC_GENERATION__EASY_DISTRACTORS=true` : la consigne du générateur reçoit la section [`easy_distractors.md`](../../../../../src/quiztonic/llm/prompts/easy_distractors.md). Pour une question facile, les trois mauvaises réponses sont prises dans le document : des valeurs, noms ou termes du même type que la bonne réponse, qu'il attache à autre chose.
- `QUIZTONIC_GENERATION__KEY_LENGTH_CHECK=true` : un contrôle gratuit, avant le vérifieur, refuse une question à réponse unique dont la bonne réponse dépasse chaque mauvaise réponse d'au moins 10 caractères et 10 %, et demande au générateur de rééquilibrer.

**Runs** (configuration `e8401df7`, profil `easy-single`, juge éteint, sans trace) :

- test rapide `2026-12-04_smoke-easy-single_e8401df7_nojudge` : 28 questions sur 28, 0,039 $ ;
- run d'entraînement `2026-12-04_dev-easy-single_e8401df7_nojudge` : 180 questions sur 182, 0,217 $.

## Ce qu'elle dit

Comparaison appariée par document avec les deux runs de référence `2026-12-04_dev-easy-single_f6d0da0a_nojudge_r1` et `_r2` ([`compare.md`](compare.md), même profil, même texte lu). Aucune métrique n'est « à confirmer » : pas de second run.

| Mesure | Référence (r1, r2) | Avec le levier | Lecture |
|---|---|---|---|
| Questions livrées | 182 et 182 | 180 | stable |
| Couverture | 89,6 et 91,2 % | 86,3 % | stable (−4,1 points, −10,3 à +2,1) |
| Refus au premier essai, par document | 10,8 et 16,2 % | 16,2 % | stable |
| Coût par question livrée | 0,0011 et 0,0010 $ | 0,0014 $ | régression non bloquante, sous le seuil de 0,0021 $ |
| Pire temps (p95 par document) | 48 et 44 s | 120 s | seuil de 90 s manqué |
| Devinable, tous documents | 82 % | 76 % (132 sur 173) | −4,8 points apparié (−11,8 à +2,3) : bruit |
| Devinable, faits inventés | 10 sur 20, deux fois | 12 sur 19 | pas de gain |
| Bonne réponse = option la plus longue, égalités comprises | 39 % (hasard 36 %) | 35 % (hasard 38 %) | dans le bruit |
| Option nettement plus longue qui est la bonne réponse | 30 sur 53 | 0 sur 16 | supprimé par construction |
| Défauts sur 8 documents (90 questions) | 1 (run 1) | 1 | identique |

- **La devinabilité ne baisse pas.** Les mauvaises réponses viennent bien du document, mais l'origine des mauvaises réponses n'y change rien. On a d'abord cru à un écho de sens avec l'énoncé : une matière « blanche » appelle « cendre de lune ». La mesure qui a suivi ([`easy-single-echo/`](../easy-single-echo/README.md)) montre que la cause principale est autre : les documents inventés suivent le monde réel, et la bonne réponse y est souvent la seule réaliste.
- **C'est plus lent et plus cher.** Le générateur écrit en moyenne 1 050 tokens par essai, contre 450. Le coût de génération passe de 0,09 à 0,17 $ par run, et 13 essais dépassent le délai, contre 1 par run. Le délai de 120 s par document est atteint, et 2 questions manquent.
- **La justesse ne bouge pas.** Le seul défaut trouvé vient du levier lui-même : à « Que rejette une plante le jour ? », la mauvaise réponse « De l'eau » est prise de ce que le document attache à la respiration, mais il dit aussi que les feuilles laissent sortir de la vapeur d'eau.

Les chiffres de devinabilité viennent du test de réponse [`2026-12-04_answer_openai-gpt-oss-120b_8adff551`](../2026-12-04_answer_openai-gpt-oss-120b_8adff551.md) (0,014 $, 7 appels en erreur sur 180). Les longueurs d'options, de `docs/research/scripts/quality_phase_stats.py` avec les trois runs en arguments.

## Justesse : l'échantillon relu

8 documents sur 16, tirés au hasard par genre (graine 20261204) : les 2 aux faits inventés, 2 petits textes sur 4, 3 documents réels, 1 long texte historique. Toutes leurs questions livrées, soit 90. Même protocole que la [référence du run 1](../easy-single-reference/README.md) : Claude à l'aveugle, Mistral en second avis, arbitrage des désaccords. Claude et Mistral donnent les mêmes étiquettes sur 89 questions ; le seul désaccord est le défaut ci-dessus, que l'arbitre confirme.

## Fichiers

| Fichier | Contenu |
|---|---|
| `items.jsonl` | Les 90 questions de l'échantillon, avec la bonne réponse voulue : pour le calcul, jamais montrée aux annotateurs |
| `labels-claude-high.json` | Claude Opus 5.5, raisonnement poussé, à l'aveugle, 3 lots de documents |
| `labels-mistral-large.json` | Mistral Large (`quality annotate-llm`), un appel par document, 0,05 $ ; quelques refus « service saturé » (429) relancés automatiquement |
| `labels-arbitration.json` | Le désaccord, tranché par Claude au raisonnement maximal, qui voit les deux avis en A et B dans un ordre tiré au hasard (champ `order`) et le texte entier |
| `labels-final.json` | La référence, construite par `evals.bench.annotate.reference_labels` : 89 questions en confiance haute, 1 basse (arbitrage) |
| `compare.md` | Copie du rapport de `quiztonic quality compare` |

**Comment la refaire**, gratuitement, avec [`docs/research/scripts/easy_reference_items.py`](../../../../../docs/research/scripts/easy_reference_items.py) : `items <run> <sortie> esl` extrait les questions du run, `batches` prépare les lots à l'aveugle (hors du dépôt), `final` construit la référence.

**Contrôles d'accès.** D'après leurs journaux, les annotateurs et l'arbitre Claude n'ont lu que leur consigne et leur lot (ou leur fichier d'arbitrage), et n'ont écrit que leur fichier d'étiquettes.

## Limites

- **Un seul run avec le levier.** La comparaison ne demandait pas de second run, et le verdict ne repose pas sur un petit écart : la devinabilité va dans le mauvais sens sur les faits inventés, et le pire temps dépasse nettement le seuil.
- **Les deux réglages sont mesurés ensemble.** Le contrôle de longueur seul n'a pas été mesuré : son coût propre serait d'environ 6 % d'essais en plus (11 refus sur 182), sans le surcoût de la consigne.
- **Échantillon de justesse** : 90 questions, la moitié du run. Il montre que la justesse ne recule pas nettement, pas qu'elle est identique.
- **Famille Anthropic** : Claude annote des questions écrites par Haiku, et l'arbitre est aussi un Claude ; Mistral sert de contrepoids.
