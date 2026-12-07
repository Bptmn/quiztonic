# Test de réponse, suite `bench-v1`

- Date : 2026-12-07
- Modèle : `openai/gpt-oss-120b`
- Raisonnement : défaut du modèle
- Sources : `2026-12-07_dev-medium-single_44748ea0_nojudge`
- Graine du mélange : 0
- Conditions : `options_only`
- Appels : 182
- Erreurs : 0
- Coût total : 0.022442 $
- Coût par appel : 0.000123 $
- Plafond : 0.0600 $ (non atteint)

## Options seules

Attention : un score au-dessus du hasard mêle la devinabilité des questions et la culture générale du modèle.

Exactitude globale : 87.9 % sur 182 appels. Le hasard donne 25.0 % pour une question à réponse unique à quatre options.

### Par type

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `single` | 182 | 160 | 87.9 % |

### Par difficulté

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `medium` | 182 | 160 | 87.9 % |

### Réponse unique : la bonne réponse est-elle l'option la plus longue ?

Égalités comprises dans « longest ».

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `longest` | 93 | 82 | 88.2 % |
| `not_longest` | 89 | 78 | 87.6 % |
