# Test de réponse, suite `bench-v1`

- Date : 2026-12-07
- Modèle : `openai/gpt-oss-120b`
- Raisonnement : défaut du modèle
- Sources : `2026-12-07_dev_47c6db2c_nojudge`, `2026-12-07_dev_3349b5aa_nojudge`, `2026-12-07_dev_801e2fcf_nojudge`, `2026-12-07_dev_801e2fcf_nojudge-2`, `2026-12-07_dev_801e2fcf_nojudge-3`
- Graine du mélange : 0
- Conditions : `cited_sentence`
- Appels : 908
- Erreurs : 0
- Coût total : 0.101815 $
- Coût par appel : 0.000112 $
- Plafond : 0.1500 $ (non atteint)

## Phrase citée seule

Le modèle reçoit l'énoncé, les options et les seules citations de la question. Une question facile devrait se résoudre ainsi : un échec signale une citation qui ne porte pas la réponse, ou une question ambiguë.

Exactitude globale : 97.6 % sur 908 appels.

### Par difficulté

| Groupe | Appels | Justes | Exactitude |
|---|---|---|---|
| `easy` | 260 | 252 | 96.9 % |
| `hard` | 203 | 197 | 97.0 % |
| `medium` | 445 | 437 | 98.2 % |
