# Test de réponse, suite `bench-v1`

- Date : 2026-12-04
- Modèle : `openai/gpt-oss-120b`
- Raisonnement : défaut du modèle
- Sources : `2026-12-04_dev-easy-single_f6d0da0a_nojudge_r1`
- Graine du mélange : 1
- Appels : 182
- Erreurs : 2
- Coût total : 0.020111 $
- Coût par appel : 0.000110 $
- Plafond : 0.0250 $ (non atteint)

## Options seules

Attention : un score au-dessus du hasard mêle la devinabilité des questions et la culture générale du modèle.

Exactitude globale : 81.7 % sur 180 appels. Le hasard donne 25.0 % pour une question à réponse unique à quatre options.

### Par type

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `single` | 180 | 147 | 81.7 % |

### Par difficulté

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `easy` | 180 | 147 | 81.7 % |

### Réponse unique : la bonne réponse est-elle l'option la plus longue ?

Égalités comprises dans « longest ».

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `longest` | 71 | 52 | 73.2 % |
| `not_longest` | 109 | 95 | 87.2 % |

## Un seul passage

- Questions difficiles citant au moins deux passages : 0
- Dont tous les appels ont été jugés : 0
- Résolues avec au moins un passage seul : 0
- Exactitude par appel : n/d (0 / 0)
