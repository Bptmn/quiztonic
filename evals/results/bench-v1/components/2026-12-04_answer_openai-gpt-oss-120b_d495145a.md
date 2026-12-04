# Test de réponse, suite `bench-v1`

- Date : 2026-12-04
- Modèle : `openai/gpt-oss-120b`
- Raisonnement : défaut du modèle
- Sources : `2026-12-04_dev_243cce92_nojudge`
- Graine du mélange : 0
- Appels : 279
- Erreurs : 1
- Coût total : 0.035490 $
- Coût par appel : 0.000127 $
- Plafond : 0.0500 $ (non atteint)

## Options seules

Attention : un score au-dessus du hasard mêle la devinabilité des questions et la culture générale du modèle.

Exactitude globale : 81.8 % sur 181 appels. Le hasard donne 25.0 % pour une question à réponse unique à quatre options.

### Par type

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `multiple` | 50 | 31 | 62.0 % |
| `single` | 131 | 117 | 89.3 % |

### Par difficulté

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `easy` | 52 | 42 | 80.8 % |
| `hard` | 40 | 31 | 77.5 % |
| `medium` | 89 | 75 | 84.3 % |

### Réponse unique : la bonne réponse est-elle l'option la plus longue ?

Égalités comprises dans « longest ».

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `longest` | 51 | 43 | 84.3 % |
| `not_longest` | 80 | 74 | 92.5 % |

## Un seul passage

- Questions difficiles citant au moins deux passages : 40
- Dont tous les appels ont été jugés : 40
- Résolues avec au moins un passage seul : 34
- Exactitude par appel : 78.4 % (76 / 97)
