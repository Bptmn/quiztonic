# Test de réponse, suite `bench-v1`

- Date : 2026-12-04
- Modèle : `openai/gpt-oss-120b`
- Raisonnement : défaut du modèle
- Sources : `2026-12-04_dev-easy-single_f6d0da0a_nojudge_r2`
- Graine du mélange : 0
- Appels : 182
- Erreurs : 0
- Coût total : 0.016798 $
- Coût par appel : 0.000092 $
- Plafond : 0.1000 $ (non atteint)

## Options seules

Attention : un score au-dessus du hasard mêle la devinabilité des questions et la culture générale du modèle.

Exactitude globale : 81.3 % sur 182 appels. Le hasard donne 25.0 % pour une question à réponse unique à quatre options.

### Par type

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `single` | 182 | 148 | 81.3 % |

### Par difficulté

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `easy` | 182 | 148 | 81.3 % |

### Réponse unique : la bonne réponse est-elle l'option la plus longue ?

Égalités comprises dans « longest ».

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `longest` | 70 | 54 | 77.1 % |
| `not_longest` | 112 | 94 | 83.9 % |

## Un seul passage

- Questions difficiles citant au moins deux passages : 0
- Dont tous les appels ont été jugés : 0
- Résolues avec au moins un passage seul : 0
- Exactitude par appel : n/d (0 / 0)
