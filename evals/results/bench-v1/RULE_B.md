# Règle (b) et énoncés inversés : mesure sur bench-v1 (2026-12-04)

## En bref

- **Ce qui change.** Quand le vérifieur ne peut pas trancher sur une mauvaise réponse, la question n'est plus refusée d'office : un troisième modèle (DeepSeek), qui ne connaît pas la bonne réponse, vérifie qu'aucune autre option n'est défendable. La génération n'écrit plus de questions « Laquelle n'est pas… », et un contrôle automatique les refuse (DESIGN 0.18, C-26 et C-27 ; PRD 0.17).
- **Ce que ça donne sur le jeu `dev`** (16 documents, 182 questions), comparé aux deux runs de référence :
  - toutes les questions sont livrées (182 sur 182, contre 180 et 174) ;
  - environ 1 question sur 5 est refusée au premier essai, contre 1 sur 3 ;
  - le coût par question baisse d'environ 20 % (0,0022 $ contre 0,0028 $) ;
  - un document est servi en 47 s en moyenne, contre 77 s.
- **Qualité, selon la référence de 220 questions relues** : le vérifieur garde 83 % des bonnes questions au lieu de 54 %, et arrête 9 défauts sur 12 au lieu de 10. Le défaut qui passe en plus est un cas limite que la référence elle-même ne sait pas trancher.
- **Ce qu'il reste à savoir.** Un seul run de chaque côté : les écarts sont nets, mais la latence dépend aussi de la charge du fournisseur ce jour-là. La spécificité reste sous le seuil de 0,90 du PRD (N-3). Rien à décider avant la fusion.

Dépense de la mesure : 0,45 $ (0,43 $ pour le run `dev`, 0,025 $ pour le solveur à l'aveugle rejoué sur les deux runs de référence).

## 1. Configurations comparées

| | Référence | Candidat |
|---|---|---|
| Configuration | `4627ea8a` | `6d19ee12` |
| Runs | `2026-12-03_dev_4627ea8a_nojudge_r1`, `_r2` | `2026-12-04_dev_6d19ee12_nojudge` |
| Génération | `anthropic/claude-haiku-5.5`, prompt `generation` sans la règle 11 | même modèle, prompt avec la règle 11 (énoncés inversés interdits) |
| Vérification | `openai/gpt-oss-120b`, règle stricte | même modèle, règle (b) |
| Solveur à l'aveugle | aucun | `deepseek/deepseek-v4-flash-0731`, effort `low`, délai 60 s |
| Pré-contrôle `negated_stem` | non | oui |

Le run candidat a démarré sur le commit `679515f4` avec les modifications non commitées ; le code exécuté est celui du commit `3ded063`, qui n'a rien changé au code après le lancement. Même cœur de benchmark (`f650c78e05de4895`), même niveau, même graine des plans (12). Deux variables changent ensemble, la règle (b) et la règle 11 : la section 3 montre que presque tout l'effet vient de la règle (b).

## 2. Comparaison appariée (`quiztonic bench compare`)

16 documents, référence = moyenne des deux runs de `4627ea8a`.

| Métrique | Référence | Candidat | Écart | IC 95 % (t) | IC 95 % (bootstrap) | Verdict |
|---|---|---|---|---|---|---|
| Livraison | 97,7 % | 100,0 % | +2,3 pt | +0,5 à +4,0 pt | +0,9 à +3,9 pt | stable |
| Couverture | 88,5 % | 92,7 % | +4,2 pt | −0,4 à +8,8 pt | −0,1 à +8,1 pt | stable |
| Rejet au 1er essai | 34,2 % | 20,8 % | −13,5 pt | −19,9 à −7,0 pt | −19,2 à −7,9 pt | amélioration |
| Coût par question livrée | 0,0028 $ | 0,0022 $ | −0,0006 $ | −0,0008 à −0,0003 $ | −0,0008 à −0,0004 $ | amélioration |
| Latence par document | 77,1 s | 46,5 s | −30,6 s | −42,6 à −18,6 s | −41,2 à −20,0 s | amélioration |

Seuils durs du candidat : citations valides 100 %, livraison 100 %, aucune erreur de document. Les écarts sur le rejet, le coût et la latence dépassent le bruit mesuré entre deux runs identiques (±10 pts de rejet, environ 20 s de dérive de latence) : pas de run supplémentaire, conformément à la règle « à confirmer seulement ».

| Run | Livrées | Tentatives | Rejet 1er essai | p50 / p95 (s) | Coût total | Délais dépassés |
|---|---|---|---|---|---|---|
| `4627ea8a_r1` | 180/182 | 284 | 63 | 68 / 111 | 0,512 $ | 2 |
| `4627ea8a_r2` | 174/182 | 281 | 67 | 89 / 115 | 0,505 $ | 17 |
| `6d19ee12` | 182/182 | 238 | 39 | 37 / 90 | 0,428 $ | 0 |

**Lecture de la latence.** Elle baisse parce qu'il y a moins de tentatives (238 contre 281 à 284) et aucun délai dépassé. Le run `r2` avait souffert d'un fournisseur lent (17 délais) : une partie de l'écart tient à la charge du jour, pas à la règle. Le p95 de 90 s est à la limite de la cible du PRD (90 s), sur des documents qui demandent jusqu'à 20 questions.

## 3. D'où vient l'effet

Motifs de rejet sur tout le run (toutes tentatives) :

| Motif | `r1` | `r2` | Candidat |
|---|---|---|---|
| `key_exact` | 61 | 51 | 5 |
| `difficulty_matches` | 35 | 37 | 32 |
| `distractors_plausible` | 11 | 14 | 9 |
| `timeout` | 2 | 17 | 0 |
| `blind_defensible` | - | - | 1 |
| `negated_stem` | - | - | 0 |
| autres | 15 | 11 | 12 |

- **La règle (b) fait l'essentiel** : les rejets `key_exact` passent d'environ 56 à 5. Le recalcul hors ligne sur les verdicts enregistrés des deux runs de référence prévoyait un rejet au premier passage de 24 % (`components/2026-12-04_key_rules_c7070f29.md`) ; le run en mesure 21 %, dans le bruit.
- **Solveur à l'aveugle** : 37 appels sur 230 vérifications (16 %), 1 question refusée (document `long-fr-maspero-egyptologie`), aucune sortie invalide, aucun délai dépassé. Coût : 0,015 $, soit 3,6 % du run, environ 0,0004 $ par appel. Rejoué sur les 71 candidates des runs de référence, il répond en 3,8 s médian et 8,3 s au p95 (maximum 9,8 s), loin du délai de 60 s (`components/2026-12-04_blind_deepseek-deepseek-v4-flash-0731@low_01f76e69.md`).
- **Énoncés inversés** : aucun refus `negated_stem` dans le run. Le pré-contrôle ne marquait déjà que 2 des 3 682 énoncés enregistrés ; la règle 11 du prompt n'a pas d'effet mesurable sur le rejet à cette échelle.

## 4. Qualité selon la référence (hors ligne, gratuit)

Les 220 questions de la référence du vérifieur (`evals/datasets/bench-v1/components/verifier/`, étiquettes `labels-final.json`, « référence LLM, Claude, arbitrée ») viennent du run de référence `full_4627ea8a`. Sous la règle (b), une question refusée seulement pour une option indéterminable prend le verdict enregistré du solveur à l'aveugle (rapports `components/*_blind_*.json`). 64 questions sont dans ce cas ; le solveur en accepte 60.

| Règle | Sensibilité (défauts arrêtés) | Spécificité (bonnes questions gardées) | Acceptées | Défauts parmi les acceptées |
|---|---|---|---|---|
| Stricte (avant) | 10/12 = 83 % [55 ; 95] | 113/208 = 54 % [48 ; 61] | 115 | 2 |
| Règle (b) | 9/12 = 75 % [47 ; 91] | 172/208 = 83 % [77 ; 87] | 175 | 3 |

Intervalles de Wilson à 95 %. L'échantillon sur-représente les questions refusées (la moitié) : ces taux ne sont pas ceux du produit, mais la comparaison entre règles vaut sur les mêmes questions.

- **Le défaut qui passe en plus** (`v1-h-0039`, document `nist-en-sp1270`) : la référence juge la bonne réponse vraie, deux distracteurs faux et le troisième « indéterminable », en confiance basse. La référence compte un distracteur indéterminable comme un défaut, ce que la règle (b) accepte par construction quand le solveur ne le trouve pas défendable. Ce n'est pas une mauvaise clé.
- **Critère N-3** (sensibilité ≥ 0,80, spécificité ≥ 0,90) : la spécificité passe de 0,54 à 0,83, encore sous le seuil ; la sensibilité, sur 12 défauts, a un intervalle de plus de 40 points et ne permet pas de conclure. Les défauts plantés la complètent : sur le rejeu planté de bench-v1 (`components/2026-12-03_key_rules_dc21c0d8.md`), la règle (b) arrête les mêmes défauts que la règle stricte.
- **Bonnes questions encore refusées** : 36 sous la règle (b). Motifs : `key_exact` 35 (le vérifieur conteste la clé, ou ne trouve pas de quoi confirmer une bonne réponse, ou le solveur refuse : 4 cas), `distractors_plausible` 25, `difficulty_matches` 11 (plusieurs motifs par question). Le prochain gain de spécificité est sur le verdict de clé du vérifieur.
- **Pas de taux de défauts pour le run candidat** : ses questions n'ont pas d'étiquettes de référence.
- **Mise à jour du 2026-12-04 (bench-v1 1.3.0)** : une personne conteste 2 des 12 défauts. Corrigée, la référence donne pour la règle (b) une sensibilité de 7/10 = 70 % [40 ; 89] et une spécificité de 172/210 = 82 % [76 ; 87] ([`HUMAN_SPOTCHECK.md`](HUMAN_SPOTCHECK.md)).

## 5. Reproduire

```bash
R=evals/results/bench-v1/runs
uv run quiztonic bench run --tier dev --budget-usd 0.70 --no-judge --no-langsmith
uv run quiztonic bench compare --baseline $R/2026-12-03_dev_4627ea8a_nojudge_r1.json --baseline $R/2026-12-03_dev_4627ea8a_nojudge_r2.json --candidate $R/2026-12-04_dev_6d19ee12_nojudge.json
uv run quiztonic blind-solve --model deepseek/deepseek-v4-flash-0731 --reasoning low --budget-usd 0.05 --runs $R/2026-12-03_dev_4627ea8a_nojudge_r1.json --runs $R/2026-12-03_dev_4627ea8a_nojudge_r2.json --results-dir $R --out evals/results/bench-v1/components
uv run quiztonic key-rules --runs $R/2026-12-03_full_4627ea8a_nojudge.json --runs $R/2026-12-03_dev_4627ea8a_nojudge_r1.json --runs $R/2026-12-03_dev_4627ea8a_nojudge_r2.json --blind evals/results/bench-v1/components/2026-12-03_blind_deepseek-deepseek-v4-flash-0731@low_f0bd131e.json --blind evals/results/bench-v1/components/2026-12-04_blind_deepseek-deepseek-v4-flash-0731@low_01f76e69.json --results-dir $R --out evals/results/bench-v1/components
```

Les commandes payantes chargent `.env` (`uv run --env-file .env …`). Le calcul de la section 4 lit les fichiers ci-dessus avec `evals.bench.annotate.human_defect` et `evals.bench.stats.wilson`.
