# Test de réponse, suite `mini`

- Date : 2026-12-02
- Modèle : `openai/gpt-oss-120b`
- Raisonnement : défaut du modèle
- Sources : `2026-12-01_9630741d_nojudge_r1`, `2026-12-01_9630741d_nojudge_r2`, `2026-12-01_9630741d_nojudge_r3`, `2026-12-01_5fcda47c_nojudge_r1`, `2026-12-01_5fcda47c_nojudge_r2`, `2026-12-01_5fcda47c_nojudge_r3`, `2026-12-01_5fcda47c`
- Graine du mélange : 0
- Appels : 359
- Erreurs : 0
- Coût total : 0.047226 $
- Coût par appel : 0.000132 $
- Plafond : 0.1000 $ (non atteint)

## Options seules

Attention : un score au-dessus du hasard mêle la devinabilité des questions et la culture générale du modèle.

Exactitude globale : 98.4 % sur 243 appels. Le hasard donne 25.0 % pour une question à réponse unique à quatre options.

### Par type

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `multiple` | 48 | 44 | 91.7 % |
| `single` | 195 | 195 | 100.0 % |

### Par difficulté

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `easy` | 63 | 61 | 96.8 % |
| `hard` | 55 | 54 | 98.2 % |
| `medium` | 125 | 124 | 99.2 % |

### Réponse unique : la bonne réponse est-elle l'option la plus longue ?

Égalités comprises dans « longest ».

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `longest` | 103 | 103 | 100.0 % |
| `not_longest` | 92 | 92 | 100.0 % |

## Un seul passage

- Questions difficiles citant au moins deux passages : 54
- Dont tous les appels ont été jugés : 54
- Résolues avec au moins un passage seul : 53
- Exactitude par appel : 96.6 % (112 / 116)
