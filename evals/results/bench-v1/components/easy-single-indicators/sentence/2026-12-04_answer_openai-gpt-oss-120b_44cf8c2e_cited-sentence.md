# Test de réponse, suite `bench-v1`

- Date : 2026-12-04
- Modèle : `openai/gpt-oss-120b`
- Raisonnement : défaut du modèle
- Sources : `2026-12-04_dev-easy-single_f6d0da0a_nojudge_r1`
- Graine du mélange : 0
- Conditions : `cited_sentence`
- Appels : 182
- Erreurs : 1
- Coût total : 0.015026 $
- Coût par appel : 0.000083 $
- Plafond : 0.0300 $ (non atteint)

## Phrase citée seule

Le modèle reçoit l'énoncé, les options et les seules citations de la question. Une question facile devrait se résoudre ainsi : un échec signale une citation qui ne porte pas la réponse, ou une question ambiguë.

Exactitude globale : 100.0 % sur 181 appels.

### Par difficulté

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `easy` | 181 | 181 | 100.0 % |
