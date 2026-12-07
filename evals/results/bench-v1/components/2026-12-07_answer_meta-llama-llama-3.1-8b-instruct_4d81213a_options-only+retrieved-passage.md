# Test de réponse, suite `bench-v1`

- Date : 2026-12-07
- Modèle : `meta-llama/llama-3.1-8b-instruct`
- Raisonnement : défaut du modèle
- Sources : `2026-12-07_dev-medium-single_44748ea0_nojudge`
- Graine du mélange : 0
- Conditions : `options_only`, `retrieved_passage`
- Appels : 364
- Erreurs : 2
- Coût total : 0.044853 $
- Coût par appel : 0.000114 $
- Plafond : 0.0500 $ (non atteint)

## Options seules

Attention : un score au-dessus du hasard mêle la devinabilité des questions et la culture générale du modèle.

Exactitude globale : 79.0 % sur 181 appels. Le hasard donne 25.0 % pour une question à réponse unique à quatre options.

### Par type

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `single` | 181 | 143 | 79.0 % |

### Par difficulté

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `medium` | 181 | 143 | 79.0 % |

### Réponse unique : la bonne réponse est-elle l'option la plus longue ?

Égalités comprises dans « longest ».

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `longest` | 93 | 78 | 83.9 % |
| `not_longest` | 88 | 65 | 73.9 % |

## Lecteur pressé : le passage le plus proche de l'énoncé

Le modèle reçoit l'énoncé, les options et le seul passage du document le plus proche de l'énoncé (embeddings). Il devrait réussir moins souvent d'un niveau au suivant : facile, moyen, difficile.

Exactitude globale : 85.6 % sur 181 appels.

### Par difficulté

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `medium` | 181 | 155 | 85.6 % |
