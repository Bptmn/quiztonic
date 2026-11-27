# Journal de réglage de la qualité (tâche 12b)

Suite `mini` (4 documents, 36 questions demandées), modèles inchangés : génération `anthropic/claude-haiku-5.5`, vérification `openai/gpt-6-luna`, juge `google/gemini-4-hydrogen`, embeddings `openai/text-embedding-3-small`. Les itérations intermédiaires sont mesurées sans juge (`--no-judge`) ; seule la mesure finale passe par le juge. Une seule exécution par configuration : à 36 questions, un écart de 2 à 3 questions est du bruit.

Colonnes : livraison = livrées / demandées (global) ; rejet 1re passe = moyenne par document ; motifs = nombre de critères en échec (une tentative peut en cumuler plusieurs) ; coût = génération de toute la suite (4 quiz), hors juge.

## Diagnostic initial (configuration `30d59308`)

Script jetable sur `plate-tectonics` et `photosynthese` (36 vérifications enregistrées, 0,052 $) :

- **Difficulté** : les 14 échecs `difficulty_matches` portent tous sur des créneaux `hard` (1 vérification acceptée sur 15 en `hard`, contre 60 à 67 % en `easy` et `medium`). 10 sont des erreurs du générateur (question « difficile » dont la bonne réponse reprend une seule phrase), 4 une sévérité du vérifieur (vraie synthèse entre passages jugée « inférence élémentaire »). Cause commune : la définition de « difficile » n'est pas opérationnelle.
- **Distracteurs** : 11 échecs, dont 10 erreurs du générateur (distracteurs absurdes ou exclus par l'énoncé lui-même) et 1 sévérité du vérifieur (distracteur rejeté parce que « contredit par le document »).
- **Clé exacte** : 6 échecs, tous des distracteurs `not_determinable` (affirmation que le document ne tranche pas : terme jamais défini, découverte postérieure). Aucun désaccord sur une bonne réponse, aucun manque de contexte : les preuves (`k = 3`) n'ont pas été modifiées.
- **Autonomie** : 2 échecs du générateur (« the explanation », expérience citée sans son protocole).
- Bilan : 28 échecs sur 33 viennent du générateur, 5 du vérifieur.

## Itérations

| # | Config. | Hypothèse | Changement | Livraison | Rejet 1re passe | Rejets par motif | p95 | Coût | Retenue |
|---|---|---|---|---|---|---|---|---|---|
| 0 | `30d59308` | Référence (tâche 12) | — | 72,2 % (26/36) | 56,2 % | difficulté 33, distracteurs 21, clé 18, fidélité 3, autonomie 2, citation 1, options 1 | 114,1 s | 0,112 $ | — |
| 1 | `c6065f6f` | Une rubrique de difficulté opérationnelle et partagée, et des consignes de construction des distracteurs, suppriment les rejets du générateur | Rubrique unique (`DIFFICULTY_DEFINITIONS`, rendue dans les 3 prompts) avec « facile » et « moyen » précisés ; distracteurs réfutés par le document, plausibles, mutuellement exclusifs ; question difficile = au moins deux passages ; critère (c) clarifié chez le vérifieur et le juge | 72,2 % (26/36) | 60,6 % | difficulté 43, clé 9, distracteurs 7, fidélité 2, autonomie 1, citation 1 | 73,1 s | 0,115 $ | Non : `hard` réglé (8/13 acceptées), clé et distracteurs divisés par 2, mais 39 questions `medium` reclassées « faciles » |
| 2 | `6cc90ff8` | Le générateur recopie la phrase source : il faut lui dire comment écrire chaque niveau | Consignes par niveau (moyen = reformuler avec ses mots, ou cause, conséquence, exemple) ; interdits d'autonomie étendus à la langue du quiz | 69,4 % (25/36) | 58,1 % | difficulté 36, distracteurs 9, clé 7, autonomie 3, options 1 | 64,8 s | 0,116 $ | Non : le vérifieur juge « facile » même une paraphrase proche (31 échecs `medium`) |
| 3 | `c3a60a95` | Les définitions « facile » / « moyen » trop précises créent la frontière : revenir au texte du PRD | « facile » et « moyen » repris mot pour mot de F-10, « difficile » reste opérationnel ; (d) = « la question satisfait la définition visée » | 75,0 % (27/36) | 60,6 % | difficulté 35, distracteurs 8, clé 7, citation 2, fidélité 1, autonomie 1 | 80,7 s | 0,117 $ | Non : le vérifieur, qui voit les trois niveaux, compare encore à « facile » (27 échecs `medium`) |
| 4 | `5758e830` | Le vérifieur classe au lieu de vérifier parce qu'il voit toute la rubrique | Générateur : rubrique complète ; vérifieur et juge : définition du seul niveau visé (même source `DIFFICULTY_DEFINITIONS`, comme dans la référence) | **94,4 % (34/36)** | **21,2 %** | difficulté 13, clé 8, distracteurs 5, fidélité 1, autonomie 1 | 104,5 s | 0,090 $ | **Oui** |
