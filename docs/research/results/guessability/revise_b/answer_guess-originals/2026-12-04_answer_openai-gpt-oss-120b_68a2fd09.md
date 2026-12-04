# Test de réponse, suite `bench-v1`

- Date : 2026-12-04
- Modèle : `openai/gpt-oss-120b`
- Raisonnement : défaut du modèle
- Sources : `2026-12-03_dev_4627ea8a_nojudge_r1_guess-originals`
- Graine du mélange : 1
- Appels : 181
- Erreurs : 0
- Coût total : 0.021719 $
- Coût par appel : 0.000120 $
- Plafond : 0.0800 $ (non atteint)

## Options seules

Attention : un score au-dessus du hasard mêle la devinabilité des questions et la culture générale du modèle.

Exactitude globale : 95.0 % sur 121 appels. Le hasard donne 25.0 % pour une question à réponse unique à quatre options.

### Par type

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `multiple` | 28 | 24 | 85.7 % |
| `single` | 93 | 91 | 97.8 % |

### Par difficulté

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `easy` | 34 | 32 | 94.1 % |
| `hard` | 26 | 24 | 92.3 % |
| `medium` | 61 | 59 | 96.7 % |

### Réponse unique : la bonne réponse est-elle l'option la plus longue ?

Égalités comprises dans « longest ».

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `longest` | 41 | 41 | 100.0 % |
| `not_longest` | 52 | 50 | 96.2 % |

## Un seul passage

- Questions difficiles citant au moins deux passages : 26
- Dont tous les appels ont été jugés : 26
- Résolues avec au moins un passage seul : 26
- Exactitude par appel : 95.0 % (57 / 60)
