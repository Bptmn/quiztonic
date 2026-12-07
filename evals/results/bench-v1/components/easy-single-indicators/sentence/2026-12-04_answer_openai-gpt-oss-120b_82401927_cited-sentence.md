# Test de réponse, suite `bench-v1`

- Date : 2026-12-04
- Modèle : `openai/gpt-oss-120b`
- Raisonnement : défaut du modèle
- Sources : `2026-12-04_dev_f6d0da0a_nojudge-3`
- Graine du mélange : 0
- Conditions : `cited_sentence`
- Appels : 178
- Erreurs : 2
- Coût total : 0.023778 $
- Coût par appel : 0.000134 $
- Plafond : 0.0300 $ (non atteint)

## Phrase citée seule

Le modèle reçoit l'énoncé, les options et les seules citations de la question. Une question facile devrait se résoudre ainsi : un échec signale une citation qui ne porte pas la réponse, ou une question ambiguë.

Exactitude globale : 96.6 % sur 176 appels.

### Par difficulté

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `easy` | 50 | 46 | 92.0 % |
| `hard` | 39 | 38 | 97.4 % |
| `medium` | 87 | 86 | 98.9 % |
