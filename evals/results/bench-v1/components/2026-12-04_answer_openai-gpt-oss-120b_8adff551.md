# Test de réponse, suite `bench-v1`

- Date : 2026-12-04
- Modèle : `openai/gpt-oss-120b`
- Raisonnement : défaut du modèle
- Sources : `2026-12-04_dev-easy-single_e8401df7_nojudge`
- Graine du mélange : 0
- Appels : 180
- Erreurs : 7
- Coût total : 0.013930 $
- Coût par appel : 0.000077 $
- Plafond : 0.0500 $ (non atteint)

## Options seules

Attention : un score au-dessus du hasard mêle la devinabilité des questions et la culture générale du modèle.

Exactitude globale : 76.3 % sur 173 appels. Le hasard donne 25.0 % pour une question à réponse unique à quatre options.

### Par type

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `single` | 173 | 132 | 76.3 % |

### Par difficulté

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `easy` | 173 | 132 | 76.3 % |

### Réponse unique : la bonne réponse est-elle l'option la plus longue ?

Égalités comprises dans « longest ».

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `longest` | 61 | 44 | 72.1 % |
| `not_longest` | 112 | 88 | 78.6 % |

## Un seul passage

- Questions difficiles citant au moins deux passages : 0
- Dont tous les appels ont été jugés : 0
- Résolues avec au moins un passage seul : 0
- Exactitude par appel : n/d (0 / 0)
