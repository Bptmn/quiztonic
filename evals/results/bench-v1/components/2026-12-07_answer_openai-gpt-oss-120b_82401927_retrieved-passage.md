# Test de réponse, suite `bench-v1`

- Date : 2026-12-07
- Modèle : `openai/gpt-oss-120b`
- Raisonnement : défaut du modèle
- Sources : `2026-12-04_dev_f6d0da0a_nojudge-3`
- Graine du mélange : 0
- Conditions : `retrieved_passage`
- Appels : 178
- Erreurs : 0
- Coût total : 0.026896 $
- Coût par appel : 0.000131 $
- Plafond : 0.0800 $ (non atteint)

## Lecteur pressé : le passage le plus proche de l'énoncé

Le modèle reçoit l'énoncé, les options et le seul passage du document le plus proche de l'énoncé (embeddings). Il devrait réussir moins souvent d'un niveau au suivant : facile, moyen, difficile.

Exactitude globale : 86.5 % sur 178 appels.

### Par difficulté

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `easy` | 51 | 43 | 84.3 % |
| `hard` | 39 | 30 | 76.9 % |
| `medium` | 88 | 81 | 92.0 % |
