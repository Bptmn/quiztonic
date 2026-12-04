# Test de réponse, suite `bench-v1`

- Date : 2026-12-04
- Modèle : `openai/gpt-oss-120b`
- Raisonnement : défaut du modèle
- Sources : `2026-12-04_dev-easy-single_e8401df7_nojudge`
- Graine du mélange : 0
- Conditions : `cited_sentence`
- Appels : 180
- Erreurs : 0
- Coût total : 0.017264 $
- Coût par appel : 0.000096 $
- Plafond : 0.0300 $ (non atteint)

## Phrase citée seule

Le modèle reçoit l'énoncé, les options et les seules citations de la question. Une question facile devrait se résoudre ainsi : un échec signale une citation qui ne porte pas la réponse, ou une question ambiguë.

Exactitude globale : 98.9 % sur 180 appels.

### Par difficulté

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `easy` | 180 | 178 | 98.9 % |
