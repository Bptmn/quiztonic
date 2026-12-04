# Test de réponse, suite `bench-v1`

- Date : 2026-12-03
- Modèle : `openai/gpt-oss-120b`
- Raisonnement : défaut du modèle
- Sources : `2026-12-03_full_4627ea8a_nojudge`
- Graine du mélange : 0
- Appels : 521
- Erreurs : 0
- Coût total : 0.065211 $
- Coût par appel : 0.000125 $
- Plafond : 0.1000 $ (non atteint)

## Options seules

Attention : un score au-dessus du hasard mêle la devinabilité des questions et la culture générale du modèle.

Exactitude globale : 76.9 % sur 359 appels. Le hasard donne 25.0 % pour une question à réponse unique à quatre options.

### Par type

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `multiple` | 106 | 65 | 61.3 % |
| `single` | 253 | 211 | 83.4 % |

### Par difficulté

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `easy` | 107 | 74 | 69.2 % |
| `hard` | 73 | 56 | 76.7 % |
| `medium` | 179 | 146 | 81.6 % |

### Réponse unique : la bonne réponse est-elle l'option la plus longue ?

Égalités comprises dans « longest ».

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `longest` | 109 | 85 | 78.0 % |
| `not_longest` | 144 | 126 | 87.5 % |

## Un seul passage

- Questions difficiles citant au moins deux passages : 69
- Dont tous les appels ont été jugés : 69
- Résolues avec au moins un passage seul : 60
- Exactitude par appel : 77.2 % (125 / 162)
