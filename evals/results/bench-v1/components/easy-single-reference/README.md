# Référence des questions faciles à réponse unique (2026-12-04)

> **État au 2026-12-04** : à jour. C'est la référence de la mesure de départ `easy-single` ([QUALITY_PHASE.md](../../../../../docs/research/QUALITY_PHASE.md), §4). Elle est faite par des modèles ; aucune étiquette n'a été vérifiée par une personne.

**Ce que c'est.** Les 182 questions livrées par le run `2026-12-04_dev-easy-single_f6d0da0a_nojudge_r1` ont été étiquetées option par option, d'après le document seul, selon le guide d'annotation du vérifieur ([GUIDE.md](../../../../datasets/bench-v1/components/verifier/GUIDE.md), §10). Chaque option est vraie, fausse ou indéterminable, et la question reçoit un verdict : les citations prouvent-elles la réponse ?

**Ce qu'elle dit** : 3 défauts sur 182, dont une bonne réponse que le document n'établit pas, et 2 citations qui ne prouvent pas assez la réponse. Le détail est au §4.3 de la proposition.

| Fichier | Contenu |
|---|---|
| `items.jsonl` | Les 182 questions, avec la bonne réponse voulue : pour le calcul, jamais montré aux annotateurs |
| `labels-claude-high.json` | Claude Opus 5.5, raisonnement poussé, à l'aveugle, 6 lots de documents ; justification par question avec les numéros de ligne |
| `labels-mistral-large.json` | Mistral Large (`quality annotate-llm`), un appel par document ; trois documents relancés après des refus « service saturé » (429), coût cumulé 0,116 $ |
| `labels-arbitration.json` | Les 4 désaccords de verdict, tranchés par Claude au raisonnement maximal, qui voit les deux avis en A et B dans un ordre tiré au hasard (champ `order`) |
| `labels-final.json` | La référence, construite par `evals.bench.annotate.reference_labels` : 178 questions en confiance haute (mêmes étiquettes), 4 en confiance basse (arbitrage) |

**Comment la refaire**, gratuitement, avec [`docs/research/scripts/easy_reference_items.py`](../../../../../docs/research/scripts/easy_reference_items.py) :

- `items` extrait les questions livrées d'un run ;
- `batches` prépare les lots à l'aveugle (texte du document, hors du dépôt, jamais commité) ;
- `final` construit la référence.

**Contrôles d'accès.** Les journaux des annotateurs Claude montrent qu'ils n'ont lu que la consigne et leur lot (ou le fichier d'arbitrage), et n'ont écrit que leur fichier d'étiquettes.

**Biais à rappeler :**

- **Famille Anthropic.** Claude annote des questions écrites par un modèle Claude (Haiku), et l'arbitre est aussi un Claude. Mistral sert de contrepoids, mais il ne voit presque aucun défaut : les 3 défauts viennent de Claude et de l'arbitrage.
- **Arbitrage partiel.** La question sur Thiers (`es-0090`) a été arbitrée sur des extraits mot pour mot du document, parce que le texte entier ne tenait plus dans le contexte de l'arbitre.
- **Un seul run.** Avec 182 questions, la borne haute du taux de défauts est de 4,2 %.
