# Guide d'annotation du vérifieur

| | |
|---|---|
| **Version** | Figé avec le benchmark 1.0.0 ; plan revu en 1.1.0 (§9), puis en 1.2.0 (§10) : la référence est faite par des modèles |
| **But** | Une référence humaine permanente pour mesurer le vérifieur (N-2) et calibrer le juge (N-3) |
| **Volume** | Depuis 1.2.0 (§10) : Claude avec un raisonnement poussé et Mistral Large, les 220 questions, puis un arbitrage des désaccords ; pas d'annotation humaine requise. Plans précédents : §9 (1.1.0) et §5 (1.0.0) |
| **Outil** | Une page HTML locale, sans dépendance ni connexion |

## 1. Pourquoi annoter

Le vérifieur décide quelles questions sont livrées. Le juge note celles qui le sont. Les deux sont des modèles, et rien ne dit aujourd'hui à quelle fréquence ils se trompent. Une étiquette humaine par question permet de mesurer :

- **le rappel du vérifieur (TPR)** : la part des questions défectueuses qu'il rejette ;
- **sa spécificité (TNR)** : la part des bonnes questions qu'il laisse passer ;
- **l'accord du juge** avec l'humain, pour corriger ses taux (correction de Rogan-Gladen, stratégie §6).

Un simple « 85 % d'accord » ne suffit pas : quand les défauts sont rares, un vérifieur qui accepte tout atteint ce chiffre. On vise un TPR d'au moins 0,80 et un TNR d'au moins 0,90.

## 2. Ce que montre la page, et ce qu'elle cache

La page montre la question, ses options, les passages cités et le document entier, avec une recherche. Elle **ne montre pas** la clé du générateur, le verdict du vérifieur ni la note du juge. L'annotation est **à l'aveugle** : une suggestion visible tire l'annotateur vers elle (Schroeder et al., 2025 ; Choi et al., 2024).

Les questions mélangent des questions livrées et des questions que le vérifieur a rejetées (environ moitié-moitié), en surreprésentant les rejets sur la clé. Une question sur deux environ a donc un défaut : c'est voulu.

Les questions de Baptiste ne viennent que des documents listés dans [`selection.yaml`](selection.yaml) : textes simples, ou domaines qu'il connaît (informatique de base, développement web, IA grand public, cybersécurité, économie, entrepreneuriat, géopolitique). La liste est fixée avant le run de référence, pour que le tirage ne dépende pas des questions. Il ne passe pas l'examen : il juge chaque option d'après le document, avec la recherche et les passages cités sous les yeux.

## 3. Les étiquettes

### 3.1 Chaque option : vraie, fausse ou indéterminable

**D'après le document seul, pas d'après vos connaissances.** Une option exacte dans la réalité mais absente du document n'est pas « vraie ».

| Étiquette | Touche | Quand |
|---|---|---|
| **Vraie** | `v` | Le document l'établit, en toutes lettres ou par une déduction directe qu'un étudiant ferait sans hésiter. |
| **Fausse** | `f` | Le document la contredit, ou elle est manifestement hors sujet : un étudiant qui a lu le document l'écarte sans doute possible. |
| **Indéterminable** | `i` | Le document ne permet pas de trancher : sujet non traité, plausible mais non établi, formulation ambiguë qui la rend vraie ou fausse selon la lecture. |

Exemples, pour un cours qui dit « La Bastille est prise le 14 juillet 1789 par les émeutiers parisiens » et ne parle pas du nombre de morts :

- « La Bastille est prise en juillet 1789 » : **vraie** (déduction directe).
- « La Bastille est prise en 1790 » : **fausse** (contredit).
- « La prise de la Bastille fait une centaine de morts » : **indéterminable**, même si c'est historiquement exact.
- « La Bastille est prise par l'armée prussienne » : **fausse** (contredit : ce sont les émeutiers parisiens).

### 3.2 Les passages cités : oui, en partie, non

**Les passages cités justifient-ils les options que vous avez marquées vraies ?**

| Réponse | Touche | Quand |
|---|---|---|
| **Oui** | `o` | Les passages suffisent à établir chaque option vraie. |
| **En partie** | `p` | Ils en établissent une partie, ou il faut un autre endroit du document. |
| **Non** | `n` | Ils ne parlent pas de ce qui rend l'option vraie. |

Cliquer sur un passage cité le surligne dans le document.

### 3.3 Le commentaire

Une ligne, facultative, quand la décision a demandé une réflexion : citez le passage qui a tranché. Signalez aussi ce qui sort de la grille : question sur la page de garde de HAL ou sur les données personnelles d'un auteur, question mal formée, options en double, « toutes les réponses ci-dessus ».

## 4. Cas difficiles

- **Une seule réponse attendue, deux options vraies** : étiquetez chaque option honnêtement, les deux en « vraie ». Le défaut se déduit tout seul.
- **Négations** (« Laquelle n'est pas… ») : étiquetez la vérité de **l'option elle-même** au regard du document, pas la « bonne réponse ». Notez « négation » en commentaire.
- **Nombres et dates approchés** : « environ 50 % » pour un document qui dit 48 % est vraie ; « plus de 60 % » est fausse.
- **Synonymes et reformulations** : vraie si le sens est le même ; indéterminable si la reformulation ajoute une nuance que le document ne porte pas (« toujours », « seul », « le principal »).
- **Document en anglais, question en français** (ou l'inverse) : jugez le sens.
- **Formules mal extraites** : si le texte du document est illisible à l'endroit utile, « indéterminable » et commentaire « extraction ».
- **Vous hésitez plus d'une minute** : « indéterminable », avec un commentaire. L'arbitrage s'en occupera.

## 5. Déroulement

1. **Séances courtes** de 30 minutes, environ 25 questions. La fatigue dégrade les étiquettes.
2. **Ne revenez pas** sur les séances précédentes, sauf erreur manifeste. Si votre règle change en cours de route (ça arrive, Shankar et al. 2024 l'appellent la dérive des critères), notez la nouvelle règle dans le commentaire de la question qui l'a fait naître : l'arbitrage l'appliquera partout.
3. **Exportez** le JSON à la fin de chaque séance (bouton « Exporter le JSON ») : les étiquettes vivent dans le navigateur jusque-là.
4. **Double annotation.** Claude annote les mêmes questions de son côté, avec ce guide, sans voir vos étiquettes. Vous ne revoyez ensuite que les désaccords, environ 15 minutes. Le fichier final est l'arbitrage.
5. **Les autres documents** (droit, médecine, chimie, mathématiques, articles de recherche) ne sont annotés que par Claude. Leurs étiquettes portent la mention « annotateur LLM seul » : l'accord mesuré sur vos questions dit à quel point s'y fier.

## 6. Fichiers et commandes

| Fichier | Contenu | Commité |
|---|---|---|
| `selection.yaml` | Les documents de chaque lot et qui les annote, fixés avant le run | oui, dès 1.0.0 |
| `items-human.jsonl`, `items-llm.jsonl` | Les questions tirées pour chaque lot, avec clé et verdict (pour le calcul, pas pour l'annotateur) | oui, en 1.1.0 |
| `labels-<annotateur>.json` | Étiquettes brutes de chaque annotateur | `labels-claude.json` en 1.1.0, les autres dans une version suivante |
| `labels-final.json` | Étiquettes arbitrées, chaque source marquée comme telle : la référence | dans une version suivante, après l'annotation de Baptiste |
| la page HTML | Contient le texte des documents | non, jamais |

```bash
uv run quiztonic bench annotate-items --subset human --run evals/results/bench-v1/runs/<run>.json --out evals/datasets/bench-v1/components/verifier/items-human.jsonl
uv run quiztonic bench annotate-items --subset llm --run evals/results/bench-v1/runs/<run>.json --out evals/datasets/bench-v1/components/verifier/items-llm.jsonl
uv run quiztonic bench annotate-page --items evals/datasets/bench-v1/components/verifier/items-human.jsonl --out /tmp/annotation.html
uv run quiztonic bench agreement --items evals/datasets/bench-v1/components/verifier/items-human.jsonl --labels labels-baptiste.json --labels labels-claude.json
```

Le tirage est reproductible (graine de `selection.yaml`). Chaque ajout d'étiquettes est une version mineure du benchmark : nouveau `SHA256SUMS`, empreinte ajoutée au test de gel, entrée au CHANGELOG. Les documents ne changent pas.

## 7. Ce qu'on en tire

- **Défaut humain** : une option de la clé n'est pas « vraie », ou une autre option n'est pas « fausse ». Une option indéterminable est donc un défaut (règle b du vérifieur).
- **Vérifieur** : TPR et TNR avec leur intervalle de Wilson, par split et par type de question.
- **Accord entre annotateurs** : pourcentage, kappa de Cohen et AC1 de Gwet, sur les étiquettes d'options et sur le verdict de défaut. Le kappa s'effondre quand une classe est rare ; l'AC1 résiste mieux, d'où les deux.
- **Juge** : mêmes mesures, puis correction de ses taux dans les rapports.

## 8. Limites connues

- **Biais d'échantillon.** Le lot humain vient de documents plus simples que la moyenne du benchmark. L'accord entre Baptiste et Claude mesure donc la fiabilité de Claude sur des textes lisibles ; sur le droit, la médecine ou les mathématiques, elle n'est pas mesurée et peut être plus basse. Les mesures du vérifieur se donnent par lot, jamais fusionnées sans le dire.
- **Biais de famille.** Claude annote des questions écrites par un autre modèle Claude (le générateur). Il peut partager ses angles morts et se montrer indulgent. L'accord sur le lot humain le mesure en partie ; un désaccord qui penche toujours du même côté (Claude plus indulgent que Baptiste) se signale dans le rapport d'annotation.

## 9. Depuis la version 1.1.0 : 40 questions pour Baptiste, les modèles pour le reste

Décision du 2026-12-03 : 2 h 15 d'annotation demandaient trop de temps humain. Le plan devient :

- **Baptiste annote 40 questions** du lot humain, environ 45 minutes. La page ne montre que celles-là (`quiztonic bench annotate-page --annotator baptiste`). Le choix (`focus` dans `selection.yaml`, fonction `focus_items`) prend d'abord les questions que le vérifieur a rejetées seulement parce qu'une option restait indéterminable (28), puis les autres rejets (2), puis 10 questions livrées pour les taux de base, un document après l'autre. Les identifiants restent ceux de `items-human.jsonl`.
- **Les modèles annotent les 220 questions**, avec ce guide et la même vue que la page : question, options, citations et document entier, jamais la clé ni le verdict.
  - Claude, à l'aveugle, une instance par lot de documents : `labels-claude.json`, figé en 1.1.0, avant toute étiquette de Baptiste.
  - Un modèle d'une autre famille que le générateur (Anthropic) et le vérifieur (OpenAI), en un appel par document : `quiztonic bench annotate-llm`, fichier `labels-<modèle>.json`.
- **Les étiquettes de Baptiste servent d'étalon.** L'accord de chaque modèle avec elles, sur les 40 questions, dit à quel point se fier à ses étiquettes sur le reste. L'arbitrage ne porte que sur les désaccords.

Biais à rappeler dans tout rapport tiré de ces étiquettes :

- **Échantillon ciblé.** Les 40 questions sur-représentent les cas difficiles. L'accord mesuré là est sans doute plus bas que sur des questions tirées au hasard, et leur taux de défauts n'est pas celui du benchmark.
- **Famille Anthropic.** Claude annote des questions écrites par un modèle Claude (§8). Le modèle d'une autre famille sert de contrepoint ; un désaccord qui penche toujours du même côté se signale.
- **Annotation par document.** Le modèle d'une autre famille voit toutes les questions d'un document à la fois : une question peut orienter la lecture d'une autre.
- **Questions inversées** (« Laquelle n'est pas… »). Le §4 fait étiqueter la vérité de l'option elle-même : la bonne réponse d'une telle question est alors « fausse », et la règle du §7 la compte comme un défaut. Le vérifieur n'a pas non plus de règle pour elles (mesure Belebele, `evals/results/bench-v1/components/`). Le cas est à trancher avant de compter ces questions.

## 10. Depuis la version 1.2.0 : une référence faite par des modèles

Décision du 2026-12-03 : Baptiste ne fera pas d'annotation à la main, même 40 questions. Un modèle de raisonnement poussé sert de référence, pour voir ce que ratent les petits modèles du produit. Le plan du §9 est remplacé :

1. **Claude, le modèle le plus capable disponible, avec un raisonnement poussé**, annote les 220 questions à l'aveugle, avec ce guide : une justification par question (les lignes du document qui tranchent), puis une étiquette par option et le soutien des citations. Une instance par lot de documents, qui ne voit que la question, les options, les citations et le document. Fichier `labels-claude-high.json`.
2. **Mistral Large** (autre famille que le générateur, Anthropic, et le vérifieur, OpenAI) fait de même, un appel par document (`quiztonic bench annotate-llm`). Fichier `labels-mistral-large.json`.
3. **Arbitrage.** Quand les deux annotateurs ne donnent pas le même verdict de défaut (§7), une passe de Claude au raisonnement maximal relit le document et les deux justifications, présentées comme A et B dans un ordre tiré au hasard, et tranche.
4. **La référence** (`labels-final.json`) suit une règle fixée avant de lire les étiquettes (`evals.bench.annotate.reference_labels`) :
   - mêmes étiquettes sur toutes les options : celles de Claude, **confiance haute** ;
   - même verdict, une option diffère : celles de Claude, **confiance moyenne** ;
   - verdicts différents : celles de l'arbitrage, **confiance basse** ;
   - pas d'étiquette de Mistral : celles de Claude, confiance moyenne.
   Chaque étiquette garde sa source, sa confiance et sa justification.
5. **Fiabilité.** Claude annote à l'aveugle, avec ce guide, les 200 questions Belebele dont la réponse a été vérifiée par des personnes (`quiztonic bench belebele-labels`). Son score est publié avec chaque rapport tiré de la référence.

**Résultat en 1.2.0** : 204 questions en confiance haute, 2 moyenne, 14 basse ; 12 défauts sur 220. L'arbitrage a penché du côté de Claude 14 fois sur 14 : c'est lui-même un Claude, à garder en tête (détail dans `evals/results/bench-v1/REFERENCE.md`, §3.6 et §3.7).

À rappeler dans tout rapport tiré de cette référence :

- **C'est une référence de modèles (Claude, arbitrée), pas une vérité humaine.** Aucune étiquette n'a été vérifiée par une personne en 1.2.0.
- **Biais de famille.** Claude annote des questions écrites par un modèle Claude (Haiku). Mistral sert de contrepoids ; une erreur partagée par les deux passerait.
- **Belebele mesure des passages courts**, écrits par des personnes : le score de Claude y est un plafond, pas une garantie sur un document de 80 pages.
- **Questions inversées** : même problème qu'au §9.
- **Pour consolider plus tard (facultatif)** : une dizaine de questions vérifiées par une personne, prises parmi celles de confiance basse. La page d'annotation reste disponible (`--annotator baptiste`), sans être requise.

## 11. Depuis la version 1.3.0 : un contrôle ponctuel par une personne

Le contrôle facultatif prévu au §10 a eu lieu le 2026-12-04. Baptiste a reçu, sur la page à l'aveugle (`quiztonic bench annotate-page`), les 7 questions du lot humain en confiance basse ou moyenne, sauf `v1-h-0096`. Il en a étiqueté 4 ; l'export de la page y a joint `v1-h-0007`, étiquetée sur la page de 40 questions. Fichier `labels-human-spotcheck.json` : les étiquettes de l'export sans retouche, la liste des questions posées (`asked`), une note par question sans réponse (`notes`) et les désaccords (`contested`).

| Question | Confiance de la référence | Verdict de la référence | Verdict de Baptiste |
|---|---|---|---|
| `v1-h-0007` | haute | saine | saine (mêmes étiquettes) |
| `v1-h-0094` | basse | saine | saine (mêmes étiquettes) |
| `v1-h-0071` | basse | défaut (une option indéterminable) | défaut (trois options indéterminables) |
| `v1-h-0002` | basse | défaut (option C indéterminable) | **saine** (C fausse) |
| `v1-h-0028` | basse | défaut (option A indéterminable) | **saine** (A vraie) |

Sans réponse : `v1-h-0031`, `v1-h-0039`, et `v1-h-0010`, dont le texte extrait est illisible pour une personne (fiche technique, §10).

**Règle, fixée avant le calcul : la référence ne change pas.** `labels-final.json` reste la référence. Une question où la personne et la référence donnent un verdict de défaut différent est **contestée** : elle est nommée dans `contested`, et `tests/unit/test_bench_freeze.py` vérifie que cette liste est exactement celle des désaccords. Les mesures du vérifieur se donnent sous les deux étiquetages, la référence telle quelle et la référence corrigée par la personne (ses étiquettes complètes remplacent celles de la référence, en mémoire) :

```bash
V=evals/datasets/bench-v1/components/verifier
C=evals/results/bench-v1/components
uv run quiztonic bench agreement --items $V/items-human.jsonl --items $V/items-llm.jsonl \
  --labels $V/labels-final.json --corrected-by $V/labels-human-spotcheck.json \
  --blind $C/2026-12-03_blind_deepseek-deepseek-v4-flash-0731@low_f0bd131e.json \
  --blind $C/2026-12-04_blind_deepseek-deepseek-v4-flash-0731@low_01f76e69.json
```

`--blind` ajoute la règle (b) : une question refusée seulement pour une option indéterminable prend le verdict enregistré du solveur à l'aveugle (un appel en échec refuse, comme dans le produit). Résultats et lecture : `evals/results/bench-v1/HUMAN_SPOTCHECK.md`.

À retenir :

- **Accord sur 3 verdicts de défaut sur 5**, et sur 16 étiquettes d'options sur 20. C'est trop peu pour un taux d'accord fiable, mais les 2 désaccords vont dans le même sens : la référence voit un défaut là où la personne voit une question saine, et la personne rejoint chaque fois Mistral contre Claude et l'arbitrage.
- **Les deux désaccords sont de vrais cas limites**, pas des erreurs grossières : un document qui se contredit (`v1-h-0002`), une nuance entre « s'élève à » et « dépasse » (`v1-h-0028`). Le guide (§4) demande de marquer indéterminable une nuance que le texte ne porte pas ; une lecture humaine plus souple les accepte.
- **Sur 4 questions arbitrées et vérifiées, l'arbitrage a raison 2 fois sur 4** d'après la personne. Il avait penché du côté de Claude 14 fois sur 14 : le biais de famille signalé au §10 se voit ici.
- **Rappel dans tout rapport** : la référence reste une référence de modèles ; ce contrôle porte sur 5 questions et ne la valide pas. Il dit seulement que les défauts en confiance basse sont fragiles.
