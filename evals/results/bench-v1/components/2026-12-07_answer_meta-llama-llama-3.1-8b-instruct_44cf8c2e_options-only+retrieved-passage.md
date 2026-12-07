# Test de réponse, suite `bench-v1`

- Date : 2026-12-07
- Modèle : `meta-llama/llama-3.1-8b-instruct`
- Raisonnement : défaut du modèle
- Sources : `2026-12-04_dev-easy-single_f6d0da0a_nojudge_r1`
- Graine du mélange : 0
- Conditions : `options_only`, `retrieved_passage`
- Appels : 364
- Erreurs : 3
- Coût total : 0.040864 $
- Coût par appel : 0.000103 $
- Plafond : 0.0500 $ (non atteint)

## Options seules

Attention : un score au-dessus du hasard mêle la devinabilité des questions et la culture générale du modèle.

Exactitude globale : 66.7 % sur 180 appels. Le hasard donne 25.0 % pour une question à réponse unique à quatre options.

### Par type

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `single` | 180 | 120 | 66.7 % |

### Par difficulté

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `easy` | 180 | 120 | 66.7 % |

### Réponse unique : la bonne réponse est-elle l'option la plus longue ?

Égalités comprises dans « longest ».

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `longest` | 72 | 43 | 59.7 % |
| `not_longest` | 108 | 77 | 71.3 % |

## Lecteur pressé : le passage le plus proche de l'énoncé

Le modèle reçoit l'énoncé, les options et le seul passage du document le plus proche de l'énoncé (embeddings). Il devrait réussir moins souvent d'un niveau au suivant : facile, moyen, difficile.

Exactitude globale : 81.2 % sur 181 appels.

### Par difficulté

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `easy` | 181 | 147 | 81.2 % |
