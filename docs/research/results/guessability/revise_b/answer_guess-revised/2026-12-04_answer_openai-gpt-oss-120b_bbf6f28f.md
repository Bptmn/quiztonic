# Test de réponse, suite `bench-v1`

- Date : 2026-12-04
- Modèle : `openai/gpt-oss-120b`
- Raisonnement : défaut du modèle
- Sources : `2026-12-03_dev_4627ea8a_nojudge_r1_guess-revised`
- Graine du mélange : 1
- Appels : 181
- Erreurs : 0
- Coût total : 0.022388 $
- Coût par appel : 0.000124 $
- Plafond : 0.0800 $ (non atteint)

## Options seules

Attention : un score au-dessus du hasard mêle la devinabilité des questions et la culture générale du modèle.

Exactitude globale : 91.7 % sur 121 appels. Le hasard donne 25.0 % pour une question à réponse unique à quatre options.

### Par type

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `multiple` | 28 | 21 | 75.0 % |
| `single` | 93 | 90 | 96.8 % |

### Par difficulté

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `easy` | 34 | 31 | 91.2 % |
| `hard` | 26 | 25 | 96.2 % |
| `medium` | 61 | 55 | 90.2 % |

### Réponse unique : la bonne réponse est-elle l'option la plus longue ?

Égalités comprises dans « longest ».

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `longest` | 16 | 16 | 100.0 % |
| `not_longest` | 77 | 74 | 96.1 % |

## Un seul passage

- Questions difficiles citant au moins deux passages : 26
- Dont tous les appels ont été jugés : 26
- Résolues avec au moins un passage seul : 25
- Exactitude par appel : 90.0 % (54 / 60)
