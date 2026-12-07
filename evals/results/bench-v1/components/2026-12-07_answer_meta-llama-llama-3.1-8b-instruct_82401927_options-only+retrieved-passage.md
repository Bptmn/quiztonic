# Test de réponse, suite `bench-v1`

- Date : 2026-12-07
- Modèle : `meta-llama/llama-3.1-8b-instruct`
- Raisonnement : défaut du modèle
- Sources : `2026-12-04_dev_f6d0da0a_nojudge-3`
- Graine du mélange : 0
- Conditions : `options_only`, `retrieved_passage`
- Appels : 356
- Erreurs : 1
- Coût total : 0.043787 $
- Coût par appel : 0.000113 $
- Plafond : 0.0500 $ (non atteint)

## Options seules

Attention : un score au-dessus du hasard mêle la devinabilité des questions et la culture générale du modèle.

Exactitude globale : 68.0 % sur 178 appels. Le hasard donne 25.0 % pour une question à réponse unique à quatre options.

### Par type

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `multiple` | 50 | 20 | 40.0 % |
| `single` | 128 | 101 | 78.9 % |

### Par difficulté

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `easy` | 51 | 29 | 56.9 % |
| `hard` | 39 | 23 | 59.0 % |
| `medium` | 88 | 69 | 78.4 % |

### Réponse unique : la bonne réponse est-elle l'option la plus longue ?

Égalités comprises dans « longest ».

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `longest` | 64 | 50 | 78.1 % |
| `not_longest` | 64 | 51 | 79.7 % |

## Lecteur pressé : le passage le plus proche de l'énoncé

Le modèle reçoit l'énoncé, les options et le seul passage du document le plus proche de l'énoncé (embeddings). Il devrait réussir moins souvent d'un niveau au suivant : facile, moyen, difficile.

Exactitude globale : 72.9 % sur 177 appels.

### Par difficulté

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `easy` | 51 | 35 | 68.6 % |
| `hard` | 38 | 25 | 65.8 % |
| `medium` | 88 | 69 | 78.4 % |
