# Test de réponse, suite `bench-v1`

- Date : 2026-12-07
- Modèle : `meta-llama/llama-3.1-8b-instruct`
- Raisonnement : défaut du modèle
- Sources : `2026-12-07_dev-hard-single_47c6db2c_nojudge`
- Graine du mélange : 0
- Conditions : `options_only`, `single_passage`, `cited_passages`, `retrieved_passage`
- Appels : 935
- Erreurs : 19
- Coût total : 0.143448 $
- Coût par appel : 0.000150 $
- Plafond : 0.1500 $ (non atteint)

## Options seules

Attention : un score au-dessus du hasard mêle la devinabilité des questions et la culture générale du modèle.

Exactitude globale : 69.3 % sur 179 appels. Le hasard donne 25.0 % pour une question à réponse unique à quatre options.

### Par type

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `single` | 179 | 124 | 69.3 % |

### Par difficulté

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `hard` | 179 | 124 | 69.3 % |

### Réponse unique : la bonne réponse est-elle l'option la plus longue ?

Égalités comprises dans « longest ».

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `longest` | 88 | 63 | 71.6 % |
| `not_longest` | 91 | 61 | 67.0 % |

## Un seul passage

- Questions difficiles citant au moins deux passages : 177
- Dont tous les appels ont été jugés : 172
- Résolues avec au moins un passage seul : 148
- Exactitude par appel : 72.9 % (283 / 388)

## Tous les passages cités ensemble (nécessité)

Questions difficiles citant au moins deux passages, avec tous leurs passages cités. Une question difficile combine des faits de passages distincts : avec un seul de ses passages, le modèle devrait échouer plus souvent qu'avec tous.

- Exactitude avec tous les passages : 78.7 % (137 / 174)
- Exactitude avec un seul passage, par appel : 72.9 % (283 / 388)
- Résolues avec tous les passages et jugées avec chacun seul : 136
- Dont aucun passage seul ne suffit (chacun nécessaire) : 6

## Lecteur pressé : le passage le plus proche de l'énoncé

Le modèle reçoit l'énoncé, les options et le seul passage du document le plus proche de l'énoncé (embeddings). Il devrait réussir moins souvent d'un niveau au suivant : facile, moyen, difficile.

Exactitude globale : 73.1 % sur 175 appels.

### Par difficulté

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `hard` | 175 | 128 | 73.1 % |
