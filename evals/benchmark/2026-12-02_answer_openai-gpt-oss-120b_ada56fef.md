# Test de réponse, suite `fiction`

- Date : 2026-12-02
- Modèle : `openai/gpt-oss-120b`
- Raisonnement : défaut du modèle
- Sources : `2026-12-02_4627ea8a_nojudge_r1`, `2026-12-02_4627ea8a_nojudge_r2`, `2026-12-02_4627ea8a_nojudge_r3`
- Graine du mélange : 0
- Appels : 98
- Erreurs : 0
- Coût total : 0.016926 $
- Coût par appel : 0.000173 $
- Plafond : 0.0400 $ (non atteint)

## Options seules

Attention : un score au-dessus du hasard mêle la devinabilité des questions et la culture générale du modèle.

Exactitude globale : 55.9 % sur 59 appels. Le hasard donne 25.0 % pour une question à réponse unique à quatre options.

### Par type

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `multiple` | 18 | 7 | 38.9 % |
| `single` | 41 | 26 | 63.4 % |

### Par difficulté

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `easy` | 18 | 4 | 22.2 % |
| `hard` | 17 | 10 | 58.8 % |
| `medium` | 24 | 19 | 79.2 % |

### Réponse unique : la bonne réponse est-elle l'option la plus longue ?

Égalités comprises dans « longest ».

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `longest` | 18 | 13 | 72.2 % |
| `not_longest` | 23 | 13 | 56.5 % |

## Un seul passage

- Questions difficiles citant au moins deux passages : 17
- Dont tous les appels ont été jugés : 17
- Résolues avec au moins un passage seul : 11
- Exactitude par appel : 43.6 % (17 / 39)
