# Test de réponse, suite `bench-v1`

- Date : 2026-12-04
- Modèle : `openai/gpt-oss-120b`
- Raisonnement : défaut du modèle
- Sources : `2026-12-04_dev_73ad1c02_nojudge`
- Graine du mélange : 0
- Appels : 259
- Erreurs : 0
- Coût total : 0.033618 $
- Coût par appel : 0.000130 $
- Plafond : 0.0600 $ (non atteint)

## Options seules

Attention : un score au-dessus du hasard mêle la devinabilité des questions et la culture générale du modèle.

Exactitude globale : 82.5 % sur 177 appels. Le hasard donne 25.0 % pour une question à réponse unique à quatre options.

### Par type

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `multiple` | 49 | 33 | 67.3 % |
| `single` | 128 | 113 | 88.3 % |

### Par difficulté

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `easy` | 52 | 39 | 75.0 % |
| `hard` | 37 | 33 | 89.2 % |
| `medium` | 88 | 74 | 84.1 % |

### Réponse unique : la bonne réponse est-elle l'option la plus longue ?

Égalités comprises dans « longest ».

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `longest` | 46 | 45 | 97.8 % |
| `not_longest` | 82 | 68 | 82.9 % |

## Un seul passage

- Questions difficiles citant au moins deux passages : 37
- Dont tous les appels ont été jugés : 37
- Résolues avec au moins un passage seul : 31
- Exactitude par appel : 78.0 % (64 / 82)
