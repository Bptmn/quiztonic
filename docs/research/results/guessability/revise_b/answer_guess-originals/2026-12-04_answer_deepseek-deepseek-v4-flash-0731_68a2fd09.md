# Test de réponse, suite `bench-v1`

- Date : 2026-12-04
- Modèle : `deepseek/deepseek-v4-flash-0731`
- Raisonnement : défaut du modèle
- Sources : `2026-12-03_dev_4627ea8a_nojudge_r1_guess-originals`
- Graine du mélange : 1
- Appels : 181
- Erreurs : 6
- Coût total : 0.026024 $
- Coût par appel : 0.000149 $
- Plafond : 0.0800 $ (non atteint)

## Options seules

Attention : un score au-dessus du hasard mêle la devinabilité des questions et la culture générale du modèle.

Exactitude globale : 97.4 % sur 117 appels. Le hasard donne 25.0 % pour une question à réponse unique à quatre options.

### Par type

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `multiple` | 26 | 24 | 92.3 % |
| `single` | 91 | 90 | 98.9 % |

### Par difficulté

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `easy` | 33 | 32 | 97.0 % |
| `hard` | 25 | 25 | 100.0 % |
| `medium` | 59 | 57 | 96.6 % |

### Réponse unique : la bonne réponse est-elle l'option la plus longue ?

Égalités comprises dans « longest ».

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `longest` | 40 | 40 | 100.0 % |
| `not_longest` | 51 | 50 | 98.0 % |

## Un seul passage

- Questions difficiles citant au moins deux passages : 26
- Dont tous les appels ont été jugés : 24
- Résolues avec au moins un passage seul : 26
- Exactitude par appel : 96.6 % (56 / 58)
