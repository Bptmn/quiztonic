# Test de réponse, suite `fiction`

- Date : 2026-12-02
- Modèle : `openai/gpt-oss-120b`
- Raisonnement : défaut du modèle
- Sources : `2026-12-02_d89695ff_nojudge`
- Graine du mélange : 0
- Appels : 35
- Erreurs : 0
- Coût total : 0.006542 $
- Coût par appel : 0.000187 $
- Plafond : 0.0300 $ (non atteint)

## Options seules

Attention : un score au-dessus du hasard mêle la devinabilité des questions et la culture générale du modèle.

Exactitude globale : 55.0 % sur 20 appels. Le hasard donne 25.0 % pour une question à réponse unique à quatre options.

### Par type

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `multiple` | 6 | 3 | 50.0 % |
| `single` | 14 | 8 | 57.1 % |

### Par difficulté

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `easy` | 6 | 1 | 16.7 % |
| `hard` | 6 | 5 | 83.3 % |
| `medium` | 8 | 5 | 62.5 % |

### Réponse unique : la bonne réponse est-elle l'option la plus longue ?

Égalités comprises dans « longest ».

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `longest` | 6 | 5 | 83.3 % |
| `not_longest` | 8 | 3 | 37.5 % |

## Un seul passage

- Questions difficiles citant au moins deux passages : 6
- Dont tous les appels ont été jugés : 6
- Résolues avec au moins un passage seul : 4
- Exactitude par appel : 46.7 % (7 / 15)
