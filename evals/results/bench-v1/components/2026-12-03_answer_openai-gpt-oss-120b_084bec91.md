# Test de réponse, suite `bench-v1`

- Date : 2026-12-03
- Modèle : `openai/gpt-oss-120b`
- Raisonnement : défaut du modèle
- Sources : `2026-12-03_dev_4627ea8a_nojudge_r1`
- Graine du mélange : 0
- Appels : 271
- Erreurs : 3
- Coût total : 0.045398 $
- Coût par appel : 0.000168 $
- Plafond : 0.0500 $ (non atteint)

## Options seules

Attention : un score au-dessus du hasard mêle la devinabilité des questions et la culture générale du modèle.

Exactitude globale : 79.3 % sur 179 appels. Le hasard donne 25.0 % pour une question à réponse unique à quatre options.

### Par type

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `multiple` | 50 | 34 | 68.0 % |
| `single` | 129 | 108 | 83.7 % |

### Par difficulté

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `easy` | 51 | 40 | 78.4 % |
| `hard` | 40 | 32 | 80.0 % |
| `medium` | 88 | 70 | 79.5 % |

### Réponse unique : la bonne réponse est-elle l'option la plus longue ?

Égalités comprises dans « longest ».

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `longest` | 59 | 47 | 79.7 % |
| `not_longest` | 70 | 61 | 87.1 % |

## Un seul passage

- Questions difficiles citant au moins deux passages : 40
- Dont tous les appels ont été jugés : 38
- Résolues avec au moins un passage seul : 35
- Exactitude par appel : 82.0 % (73 / 89)
