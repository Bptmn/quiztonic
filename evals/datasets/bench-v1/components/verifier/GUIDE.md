# Guide d'annotation du vérifieur

| | |
|---|---|
| **Version** | Figé avec le benchmark 1.0.0 |
| **But** | Une référence humaine permanente pour mesurer le vérifieur (N-2) et calibrer le juge (N-3) |
| **Volume** | Environ 110 questions candidates, à peu près 75 secondes chacune : 2 h 15 en 4 ou 5 séances de 30 minutes |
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

## 6. Fichiers et commandes

| Fichier | Contenu | Commité |
|---|---|---|
| `items.jsonl` | Les questions tirées, avec clé et verdict (pour le calcul, pas pour l'annotateur) | oui, en 1.1.0 |
| `labels-<annotateur>.json` | Étiquettes brutes de chaque annotateur | oui, en 1.1.0 |
| `labels-final.json` | Étiquettes arbitrées : la référence | oui, en 1.1.0 |
| la page HTML | Contient le texte des documents | non, jamais |

```bash
uv run quiztonic bench annotate-items --run evals/results/bench-v1/runs/<run>.json --out evals/datasets/bench-v1/components/verifier/items.jsonl
uv run quiztonic bench annotate-page --items evals/datasets/bench-v1/components/verifier/items.jsonl --out /tmp/annotation.html
uv run quiztonic bench agreement --items evals/datasets/bench-v1/components/verifier/items.jsonl --labels labels-baptiste.json --labels labels-claude.json
```

Le tirage est reproductible (graine 0). Les trois fichiers entrent dans la version 1.1.0 du benchmark : nouveau `SHA256SUMS`, empreinte ajoutée au test de gel, entrée au CHANGELOG. Les documents ne changent pas.

## 7. Ce qu'on en tire

- **Défaut humain** : une option de la clé n'est pas « vraie », ou une autre option n'est pas « fausse ». Une option indéterminable est donc un défaut (règle b du vérifieur).
- **Vérifieur** : TPR et TNR avec leur intervalle de Wilson, par split et par type de question.
- **Accord entre annotateurs** : pourcentage, kappa de Cohen et AC1 de Gwet, sur les étiquettes d'options et sur le verdict de défaut. Le kappa s'effondre quand une classe est rare ; l'AC1 résiste mieux, d'où les deux.
- **Juge** : mêmes mesures, puis correction de ses taux dans les rapports.
