# Test de réponse, suite `bench-v1`

- Date : 2026-12-04
- Modèle : `openai/gpt-oss-120b`
- Raisonnement : défaut du modèle
- Sources : `2026-12-04_dev_google-gemini-3.8-flash_8e7a4831`
- Graine du mélange : 0
- Appels : 231
- Erreurs : 0
- Coût total : 0.029988 $
- Coût par appel : 0.000130 $
- Plafond : 0.0600 $ (non atteint)

## Options seules

Attention : un score au-dessus du hasard mêle la devinabilité des questions et la culture générale du modèle.

Exactitude globale : 81.4 % sur 172 appels. Le hasard donne 25.0 % pour une question à réponse unique à quatre options.

### Par type

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `multiple` | 45 | 31 | 68.9 % |
| `single` | 127 | 109 | 85.8 % |

### Par difficulté

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `easy` | 51 | 38 | 74.5 % |
| `hard` | 35 | 31 | 88.6 % |
| `medium` | 86 | 71 | 82.6 % |

### Réponse unique : la bonne réponse est-elle l'option la plus longue ?

Égalités comprises dans « longest ».

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `longest` | 48 | 40 | 83.3 % |
| `not_longest` | 79 | 69 | 87.3 % |

## Un seul passage

- Questions difficiles citant au moins deux passages : 25
- Dont tous les appels ont été jugés : 25
- Résolues avec au moins un passage seul : 23
- Exactitude par appel : 84.7 % (50 / 59)
