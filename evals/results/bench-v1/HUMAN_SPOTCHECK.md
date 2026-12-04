# Contrôle ponctuel de la référence du vérifieur par une personne (2026-12-04)

## En bref

- **Ce qui change.** Les étiquettes de Baptiste entrent dans le benchmark (version 1.3.0, fichier `components/verifier/labels-human-spotcheck.json`). La référence faite par les modèles ne change pas : les 2 questions où Baptiste n'est pas d'accord avec elle sont marquées « contestées », et les mesures du vérifieur se donnent désormais de deux façons, avec la référence telle quelle et avec la référence corrigée par Baptiste.
- **Ce que Baptiste a vérifié.** 5 questions, dont 4 que les modèles avaient eu du mal à trancher (« confiance basse »). Il est d'accord avec la référence sur 3. Sur les 2 autres, la référence voyait un défaut et Baptiste une question saine. Dans les deux cas, il rejoint le second avis (Mistral) contre Claude et l'arbitre, lui aussi un Claude.
- **Ce que ça change pour la règle (b).** Presque rien sur les bonnes questions gardées : 82 % au lieu de 83 %. Sur les défauts arrêtés : 70 % au lieu de 75 %, parce que les 2 questions contestées étaient des « défauts arrêtés » qui deviennent des refus à tort. Avec si peu de défauts dans la référence (12, puis 10), chacun pèse 8 à 10 points : le seuil de 80 % du PRD ne se tranche pas sur ces questions-là.
- **Ce que ça dit de la référence.** Ses défauts en confiance basse sont fragiles : sur 3 vérifiés, Baptiste en conteste 2. Sa mesure des bonnes questions gardées, elle, tient.
- **Un document illisible pour une personne** : `hal-fr-pensee-economique`. L'ingestion aplatit chaque page PDF en un seul paragraphe, et ce cours est un plan à puces. Ce n'est pas un problème d'ordre de lecture. Noté comme limite connue ; la correction de l'ingestion est un chantier à part.
- **À décider** : rien pour fusionner. Deux suites possibles, chiffrées en fin de rapport : mesurer la sensibilité du vérifieur sur les défauts plantés plutôt que sur la référence, et corriger l'aplatissement des PDF.

Aucun appel payant : tout est recalculé sur les fichiers déjà enregistrés.

## 1. Ce qui a été demandé, ce qui a été répondu

Page à l'aveugle (`quiztonic bench annotate-page`) : la question, les options et les passages cités, sans la clé, ni le verdict du vérifieur, ni les étiquettes des modèles. Les 7 questions posées sont celles du lot humain en confiance basse ou moyenne, sauf `v1-h-0096`. L'export de la page contient 10 entrées : 4 des 7 questions étiquetées, plus `v1-h-0007`, étiquetée sur la page de 40 questions et gardée par le navigateur, et 5 entrées vides.

| Question | Document | Confiance de la référence | Référence | Baptiste | Mistral |
|---|---|---|---|---|---|
| `v1-h-0007` | `dinum-fr-guide-ia-agents` | haute | saine | saine, mêmes étiquettes | saine |
| `v1-h-0094` | `hal-fr-financement-organisations` | basse | saine | saine, mêmes étiquettes | défaut |
| `v1-h-0071` | `nist-en-sp1270` | basse | défaut | défaut, plus sévère | saine |
| `v1-h-0002` | `mdn-fr-redirections` | basse | défaut | **saine** | saine |
| `v1-h-0028` | `ec-fr-etat-union-2026` | basse | défaut | **saine** | saine |

Sans réponse : `v1-h-0031` et `v1-h-0039` (`nist-en-sp1270`), `v1-h-0010` (`hal-fr-pensee-economique`, texte illisible, section 4).

**Les deux désaccords** sont de vrais cas limites :

- `v1-h-0002` (« laquelle correspond à une redirection temporaire ? »). Option C : « un fichier en cours de téléchargement qui affiche une page de progression ». Le document se contredit : une phrase range les pages de progression parmi les redirections permanentes, une autre parmi les temporaires. La référence marque C « indéterminable », donc un défaut ; Baptiste la juge fausse.
- `v1-h-0028`. Option A : le déficit commercial avec la Chine « dépasse 1 milliard d'euros par jour » ; le texte dit qu'il « s'élève aujourd'hui à 1 milliard ». La référence, qui suit le guide (§4 : une reformulation qui ajoute une nuance est indéterminable), marque A « indéterminable » ; Baptiste la juge vraie.

`v1-h-0071` reste un défaut pour tout le monde. Baptiste est plus sévère que la référence : pour lui, les trois mauvaises réponses pourraient se lire comme vraies (son commentaire cite les passages du rapport du NIST).

## 2. Accord entre Baptiste et les modèles

| Comparé à | Étiquettes d'options identiques | Verdicts de défaut identiques |
|---|---|---|
| Référence (`labels-final.json`) | 16 sur 20 (80 %, IC 58-92 %) | 3 sur 5 (IC 23-88 %) |
| Claude seul (`labels-claude-high.json`) | 16 sur 20 | 3 sur 5 |
| Mistral seul (`labels-mistral-large.json`) | 16 sur 20 | 3 sur 5 |

Intervalles de Wilson à 95 %. Cinq questions ne mesurent pas un taux d'accord ; elles montrent une direction. Les 4 questions de confiance basse vérifiées avaient toutes été arbitrées : l'arbitre a raison 2 fois sur 4 d'après Baptiste, alors qu'il avait donné raison à Claude 14 fois sur 14. Le biais de famille signalé dans le guide (§10) se voit ici.

## 3. Le vérifieur sous les deux étiquetages

Les 220 questions de la référence, tirées du run `2026-12-03_full_4627ea8a_nojudge`. La règle stricte reprend le verdict enregistré ; sous la règle (b), une question refusée seulement pour une option indéterminable prend le verdict enregistré du solveur à l'aveugle (un appel en échec refuse, comme dans le produit). Mêmes fichiers et même calcul que `RULE_B.md` §4, dont les chiffres se retrouvent à l'identique.

| Étiquetage | Règle | Défauts arrêtés (sensibilité) | Bonnes questions gardées (spécificité) |
|---|---|---|---|
| Référence telle quelle (12 défauts) | stricte | 10/12 = 83 % [55 ; 95] | 113/208 = 54 % [48 ; 61] |
| | règle (b) | 9/12 = 75 % [47 ; 91] | 172/208 = 83 % [77 ; 87] |
| Corrigée par Baptiste (10 défauts) | stricte | 8/10 = 80 % [49 ; 94] | 113/210 = 54 % [47 ; 60] |
| | règle (b) | 7/10 = 70 % [40 ; 89] | 172/210 = 82 % [76 ; 87] |

Critère N-3 du PRD : sensibilité au moins 0,80, spécificité au moins 0,90.

- **Pourquoi la sensibilité baisse quand on corrige.** Les deux questions contestées étaient refusées par le vérifieur, sous les deux règles. Comptées comme défauts, elles étaient des défauts arrêtés ; comptées comme saines, elles deviennent des refus à tort. On perd 2 défauts arrêtés sur 12 pour 2 sur 10.
- **Ordre de grandeur.** Dans la référence, chaque défaut pèse 8 points de sensibilité (1 sur 12) ; corrigée, 10 points (1 sur 10). Les 2 questions contestées déplacent la sensibilité de 3 points sous la règle stricte et de 5 points sous la règle (b). L'intervalle fait 40 à 50 points de large : la sensibilité sur les défauts naturels de la référence ne tranche pas N-3, dans un sens ou dans l'autre.
- **La spécificité tient** : 83 % ou 82 % selon l'étiquetage, intervalle d'environ 11 points, toujours sous le seuil de 90 %. Elle repose sur 208 à 210 questions saines, et le contrôle de Baptiste n'en change presque pas le compte.
- **Ce que le contrôle ne dit pas.** Il reste 9 défauts, en confiance basse ou moyenne, que personne n'a vérifiés. Parmi eux, `v1-h-0039`, le défaut que la règle (b) laisse passer de plus que la règle stricte : si une personne le jugeait sain, la sensibilité de la règle (b) remonterait à 7 sur 9 (78 %).

## 4. `hal-fr-pensee-economique` : un texte aplati

Le texte de ce cours (Antoine Gentier, plan de cours de licence, 11 pages) a été relu sans appel payant : ingestion actuelle du PDF, puis texte brut de pypdfium2 page par page.

- **L'ordre de lecture est juste.** Une seule colonne, pas de mélange de blocs ; le passage cité par `v1-h-0010` (« Modélisation de la concurrence le duopole de Cournot ») est bien à sa place, page 6.
- **La césure n'est pas en cause.** Seules des dates coupées en fin de ligne gardent une espace (« Mill (1806- 1873) »).
- **Le problème : chaque page devient un seul paragraphe.** pypdfium2 rend bien les retours à la ligne (31 sur la page 3, 37 sur la page 5). L'ingestion fusionne ensuite les retours à la ligne simples et ne garde que les lignes vides (`normalize_text`, DESIGN §4.3) ; or le texte d'un PDF n'a pas de ligne vide entre les paragraphes. Le cours est un plan : chapitres, numéros, tirets et sous-puces (un « o » dans le PDF). Les 11 pages deviennent 11 blocs de 600 à 2 300 caractères, environ 2 000 en médiane, où l'on ne voit plus quel point appartient à quel chapitre. Toutes les pages sont touchées, surtout les pages 3 à 10, qui portent le plan (la page 11 est la bibliographie).
- **Ce n'est pas propre à ce document.** Sur les 24 PDF du benchmark, presque tous donnent environ un paragraphe par page. Les plus gênés sont les documents faits de listes : ce cours (le plus dense en puces parmi les PDF de texte suivi), le guide de la DINUM, celui de l'ANSSI et les diaporamas.
- **Effets.** Une personne ne s'y retrouve pas : la page d'annotation montre le texte ingéré. Les modèles lisent ce même texte ; ils se repèrent mieux qu'une personne dans un bloc, mais la structure du plan (quel auteur dans quel chapitre) est perdue pour eux aussi. Les citations ne sont pas touchées : elles se cherchent dans ce même texte.

Ce n'est pas un bogue au sens strict : le comportement suit DESIGN §4.3. Mais la règle suppose que les paragraphes sont séparés par une ligne vide, ce qui n'arrive jamais dans un PDF. Pas de correction dans cette PR : changer l'ingestion change le texte de presque tous les PDF du benchmark (`make bench-check`), donc ce que mesurent les runs.

## 5. Suites possibles

| Suite | Pourquoi | Coût |
|---|---|---|
| **Sensibilité du vérifieur sur les défauts plantés** | Le PRD le prévoit déjà (N-3) : les défauts naturels de la référence sont trop peu nombreux et trop fragiles. Le rejeu planté existe ; il reste à le rejouer sous la règle (b) et à l'écrire dans le format de N-3. | 0 $ si le rejeu enregistré suffit, sinon environ 0,10 $ |
| **Garder les lignes des listes dans les PDF** | Rendre lisibles les plans et les listes : garder le retour à la ligne avant une puce, un numéro ou une ligne courte. Puis `make bench-check`, et un run `dev` pour vérifier que la qualité ne bouge pas. | environ 0,5 $ (un run `dev`) |
| Facultatif : les 3 questions sans réponse, ou d'autres défauts en confiance basse | Chaque question vérifiée resserre la sensibilité, mais il en faudrait beaucoup plus pour trancher N-3. Pas recommandé. | 0 $, environ 5 minutes par question |

## 6. Reproduire

```bash
V=evals/datasets/bench-v1/components/verifier
C=evals/results/bench-v1/components
uv run quiztonic bench agreement --items $V/items-human.jsonl --items $V/items-llm.jsonl \
  --labels $V/labels-final.json --corrected-by $V/labels-human-spotcheck.json \
  --blind $C/2026-12-03_blind_deepseek-deepseek-v4-flash-0731@low_f0bd131e.json \
  --blind $C/2026-12-04_blind_deepseek-deepseek-v4-flash-0731@low_01f76e69.json
# Accord avec Claude seul, ou Mistral seul :
uv run quiztonic bench agreement --items $V/items-human.jsonl --labels $V/labels-mistral-large.json \
  --corrected-by $V/labels-human-spotcheck.json
```

Sortie de la première commande, le 2026-12-04 :

```
Verifier on 220 labelled items (12 defects): TPR 83% (IC 55%-95%), TNR 54% (IC 48%-61%)
Defects by verifier outcome: delivered 2/115, rule_b 6/65, key_disputed 4/39, other_criteria 0/1
labels-final.json, strict: 220 labelled items, 12 defects; TPR 83% (10/12, IC 55%-95%), TNR 54% (113/208, IC 48%-61%)
labels-final.json, rule (b): 220 labelled items, 12 defects; TPR 75% (9/12, IC 47%-91%), TNR 83% (172/208, IC 77%-87%)
Agreement of labels-human-spotcheck.json with labels-final.json: option labels 80% (16/20, IC 58%-92%), kappa 0.67, AC1 0.72; defect verdicts 60% (3/5, IC 23%-88%), kappa 0.29
Contested by labels-human-spotcheck.json (2): v1-h-0002 defect -> sound, v1-h-0028 defect -> sound
labels-final.json corrected by labels-human-spotcheck.json, strict: 220 labelled items, 10 defects; TPR 80% (8/10, IC 49%-94%), TNR 54% (113/210, IC 47%-60%)
labels-final.json corrected by labels-human-spotcheck.json, rule (b): 220 labelled items, 10 defects; TPR 70% (7/10, IC 40%-89%), TNR 82% (172/210, IC 76%-87%)
```

Le texte de `hal-fr-pensee-economique` se relit avec `make bench-fetch RELEASE=bench-v1` puis l'ingestion hors ligne (`quiztonic.ingestion.sources.ingest`) ; le décompte des paragraphes par PDF vient du même texte.
