# Test de réponse, suite `bench-v1`

- Date : 2026-12-04
- Modèle : `openai/gpt-oss-120b`
- Raisonnement : défaut du modèle
- Sources : `2026-12-04_dev_anthropic-claude-haiku-5.5_6f72181e`
- Graine du mélange : 0
- Appels : 236
- Erreurs : 0
- Coût total : 0.030021 $
- Coût par appel : 0.000127 $
- Plafond : 0.0600 $ (non atteint)

## Options seules

Attention : un score au-dessus du hasard mêle la devinabilité des questions et la culture générale du modèle.

Exactitude globale : 81.2 % sur 181 appels. Le hasard donne 25.0 % pour une question à réponse unique à quatre options.

### Par type

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `multiple` | 46 | 29 | 63.0 % |
| `single` | 135 | 118 | 87.4 % |

### Par difficulté

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `easy` | 52 | 41 | 78.8 % |
| `hard` | 42 | 34 | 81.0 % |
| `medium` | 87 | 72 | 82.8 % |

### Réponse unique : la bonne réponse est-elle l'option la plus longue ?

Égalités comprises dans « longest ».

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `longest` | 83 | 72 | 86.7 % |
| `not_longest` | 52 | 46 | 88.5 % |

## Un seul passage

- Questions difficiles citant au moins deux passages : 26
- Dont tous les appels ont été jugés : 26
- Résolues avec au moins un passage seul : 23
- Exactitude par appel : 80.0 % (44 / 55)
