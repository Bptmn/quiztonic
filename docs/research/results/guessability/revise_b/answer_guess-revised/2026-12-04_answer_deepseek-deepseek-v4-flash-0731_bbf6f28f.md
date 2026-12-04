# Test de réponse, suite `bench-v1`

- Date : 2026-12-04
- Modèle : `deepseek/deepseek-v4-flash-0731`
- Raisonnement : défaut du modèle
- Sources : `2026-12-03_dev_4627ea8a_nojudge_r1_guess-revised`
- Graine du mélange : 1
- Appels : 181
- Erreurs : 5
- Coût total : 0.026674 $
- Coût par appel : 0.000152 $
- Plafond : 0.0800 $ (non atteint)

## Options seules

Attention : un score au-dessus du hasard mêle la devinabilité des questions et la culture générale du modèle.

Exactitude globale : 94.0 % sur 116 appels. Le hasard donne 25.0 % pour une question à réponse unique à quatre options.

### Par type

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `multiple` | 26 | 21 | 80.8 % |
| `single` | 90 | 88 | 97.8 % |

### Par difficulté

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `easy` | 34 | 31 | 91.2 % |
| `hard` | 23 | 22 | 95.7 % |
| `medium` | 59 | 56 | 94.9 % |

### Réponse unique : la bonne réponse est-elle l'option la plus longue ?

Égalités comprises dans « longest ».

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `longest` | 16 | 16 | 100.0 % |
| `not_longest` | 74 | 72 | 97.3 % |

## Un seul passage

- Questions difficiles citant au moins deux passages : 26
- Dont tous les appels ont été jugés : 26
- Résolues avec au moins un passage seul : 25
- Exactitude par appel : 93.3 % (56 / 60)
