# Journal de réglage de la qualité (tâche 12b)

Suite `mini` (4 documents, 36 questions demandées), modèles inchangés : génération `anthropic/claude-haiku-5.5`, vérification `openai/gpt-6-luna`, juge `google/gemini-4-hydrogen`, embeddings `openai/text-embedding-3-small`. Les itérations intermédiaires sont mesurées sans juge (`--no-judge`) ; seules les mesures finales passent par le juge. Une seule exécution par configuration : à 36 questions, un écart de 2 à 3 questions est du bruit.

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
| 4 | `5758e830` | Le vérifieur classe au lieu de vérifier parce qu'il voit toute la rubrique | Générateur : rubrique complète ; vérifieur et juge : définition du seul niveau visé (même source `DIFFICULTY_DEFINITIONS`, comme dans la référence) | **94,4 % (34/36)** | **21,2 %** | difficulté 13, clé 8, distracteurs 5, fidélité 1, autonomie 1 | 104,5 s | 0,090 $ | **Oui** (commit `b30e2b9`) |
| 5 | `22866666` | (a) Une question `multiple` facile a forcément deux faits : 4 des 5 échecs « facile » en viennent ; (b) avec 8 tâches parallèles, les créneaux 9 et 10 d'un quiz de 10 partent 7 à 12 s en retard | (a) Critère (d) appliqué « à chaque bonne option » pour une question `multiple` ; (b) `max_concurrency` 8 → 10 | 91,7 % (33/36) | 50,0 % | difficulté 28, clé 7, distracteurs 5, options 2 | 93,6 s | 0,116 $ | Non : (b) fonctionne (créneaux 9 et 10 lancés à 0,5 s), mais (a) exige désormais que chaque bonne option d'une `multiple` moyenne ou difficile soit elle-même moyenne ou difficile |
| 6 | `9a2b7b73` | Limiter la précision au seul cas facile | (d) : « pour une `multiple`, un fait explicite par bonne option reste du rappel facile » ; `max_concurrency` 10 conservé | 77,8 % (28/36) | 52,5 % | difficulté 34, clé 10, distracteurs 4, autonomie 2, fidélité 1, clé invalide 1, options 1 | 78,3 s | 0,119 $ | Non : `multiple` moyennes 0/10, `single` moyennes 10/37 acceptées. Même mécanisme qu'aux itérations 1 à 3 : dès que le prompt du vérifieur parle de « facile » ou de « rappel », il compare les questions moyennes au niveau facile |
| 7 | `63329ada` | La précision « un fait par bonne option » ne doit apparaître que lorsque la cible est facile et la question `multiple` | Prompts du vérifieur et du juge identiques à l'itération 4 ; la définition visée reçoit la précision seulement pour facile + `multiple` (`target_definition`, même source pour les trois prompts) ; `max_concurrency` 10 | **97,2 % (35/36)** | 37,5 % | difficulté 16, clé 6, distracteurs 3, fidélité 1, autonomie 1 | 109,1 s | 0,096 $ | **Oui** : facile 9/9 accepté au premier essai, plus aucun échec facile + `multiple` ; le p95 vient d'un seul document (117 s, échéance) |
| 8 | `3ccef5ac` | Un exemple court par niveau (sujet hors corpus : levure et gluten) aide le générateur à écrire de vraies questions moyennes | Illustration des trois niveaux dans le prompt du générateur | 94,4 % (34/36) | 48,1 % | distracteurs 13, difficulté 12, clé 7, autonomie 2 | 87,0 s | 0,110 $ | Non : échecs de difficulté en `medium` 5/30 (contre 8/27), mais les énoncés « mise en situation » excluent eux-mêmes des distracteurs (13 échecs contre 3) ; changement annulé |
| F | `63329ada` | Mesure finale **avec juge** de la configuration retenue (itération 7), par `quiztonic eval --suite mini` | — | **100 % (36/36)** | 48,1 % | difficulté 15, distracteurs 9, clé 5, options 1, autonomie 1 | **85,7 s** | 0,105 $ (juge 0,638 $) | Remplacée par R1 (fichiers `2026-11-27_63329ada.{json,md}` conservés, périmés) |
| R1 | `6e97ef0b` | Revue (règle R26) : le critère (c) doit reprendre le PRD F-13, (d) doit se lire comme une conformité, la rubrique doit entrer dans la version | (c) : « même nature que les bonnes réponses, ni absurdes ni trivialement faux », la contradiction par le document « n'est pas à elle seule un motif d'échec » ; (d) : « ni plus simple ni plus exigeante que la définition visée » ; `rubric_version()` dans les versions de prompts, le hash de configuration et la trace ; rapports sans juge suffixés `_nojudge` | **100 % (36/36)** | 47,5 % | difficulté 14, distracteurs 11, clé 6, autonomie 1 | **83,9 s** | 0,100 $ (juge 0,589 $) | **Configuration finale** : `2026-11-27_6e97ef0b.{json,md}` |

## Résultat final contre les cibles

| Métrique (suite `mini`) | Référence `30d59308` | Finale `6e97ef0b` | Cible | Atteinte |
|---|---|---|---|---|
| Taux de livraison | 72,2 % (26/36) | 100 % (36/36) | ≥ 90 % | oui |
| Rejet au premier passage | 56,2 % | 47,5 % (avant la correction de revue, la configuration de l'itération 7 mesurait 37,5 % sans juge et 48,1 % avec juge) | ≤ 35 % | non |
| Latence p50 / p95 | 94,1 s / 114,1 s | 45,2 s / 83,9 s (p95 mesurés pour la configuration retenue : 109,1 s, 85,7 s puis 83,9 s) | p95 ≤ 90 s | pas de façon fiable : oui sur les deux mesures finales, non à l'itération 7 |
| Juge : fidélité / clé exacte | 100 % / 100 % | 100 % / 100 % | ≥ 95 % chacune | oui |
| Juge : distracteurs plausibles / difficulté | 84,6 % / 88,5 % | 80,6 % / 88,9 % | ≥ 85 % / ≥ 75 % | non / oui |
| Citations valides | 100 % | 100 % | 100 % | oui |
| Coût par quiz (génération) | ≈ 0,028 $ | ≈ 0,025 $ | ≤ 0,10 $ | oui |
| Couverture (suivie, sans cible ici) | 84,3 % | 72,5 % | — | — |

Le PRD (§10.1) ne fixe aucune cible au rejet au premier passage : c'est un indicateur suivi, et un taux proche de 0 % suggérerait un vérifieur trop laxiste. La cible de 35 % vient de la tâche 12b.

Les taux du juge ne se comparent pas strictement à la référence. La référence ne jugeait que les 26 questions livrées, et les créneaux difficiles, les plus durs à réussir, y manquaient. La justesse de difficulté est mesurée contre la rubrique partagée réglée pendant cette tâche (« difficile » opérationnel, définition du seul niveau visé), et non contre la rubrique de la référence. À 36 questions, l'écart-type d'un taux proche de 80 % est d'environ 7 points.

**Écart sur les distracteurs, non expliqué.** Le juge rejette des distracteurs que le vérifieur a acceptés : 4 questions sur 26 dans la référence, 8 sur 36 avec `63329ada`, 7 sur 36 avec `6e97ef0b`. Côté vérifieur, les échecs (c) passent de 21 (sur 72 tentatives) dans la référence à 9 (64 tentatives) puis 11 (58 tentatives). Deux hypothèses restent ouvertes :
1. Le juge (`gemini-4-hydrogen`) serait plus sévère que le vérifieur (`gpt-6-luna`) sur la plausibilité.
2. Le réglage aurait relâché le vérifieur sur (c), par la formulation absolue de l'itération 1 (« ne jamais échouer (c) pour ce motif ») ou par l'effet des autres consignes.

Revenir au texte du PRD (R1) ne change pas l'écart au-delà du bruit (77,8 % → 80,6 %, 8 → 7 questions). Les données ne permettent pas de trancher : le fichier de résultats ne garde que des booléens, sans les justifications du juge.

## Conclusion

- **Ce qui a marché** : une définition opérationnelle de « difficile » (faits de deux passages, conclusion non écrite ou contraste précis ; reprendre une phrase n'est jamais difficile), des consignes de construction des distracteurs côté générateur (réfutés par le document, plausibles, non exclus par l'énoncé) et la définition du seul niveau visé côté vérifieur. Le critère (c) du vérifieur et du juge reprend le texte du PRD (R1). Les créneaux difficiles passent (de 1/15 à environ la moitié des vérifications) et la livraison monte de 72 % à 94 à 100 %. `max_concurrency` 10 lance d'un coup la première vague d'un quiz de 10 questions.
- **Ce qui n'a pas marché** : montrer au vérifieur toute la rubrique, ou toute mention de « facile » ou de « rappel » dans son prompt (itérations 1 à 3, 5 et 6). Il compare alors les questions moyennes au niveau facile et les rejette. Les définitions « facile » et « moyen » du PRD se chevauchent sur le « rappel reformulé ». L'exemple court par niveau (itération 8) a déplacé les rejets vers les distracteurs.
- **Causes restantes, chiffrées** :
  1. Distracteurs selon le juge (80,6 %, 7 questions sur 36 acceptées par le vérifieur puis rejetées par le juge) : écart non expliqué, voir les deux hypothèses ci-dessus.
  2. Rejet au premier passage (47,5 % sur la configuration finale) : difficulté (questions moyennes jugées « presque mot pour mot », questions difficiles dont les options reprennent une phrase), puis distracteurs jugés peu plausibles (c), puis distracteurs `not_determinable` (clé exacte).
  3. Latence : environ 15 s par tentative (génération 6,3 s, vérification 7,9 s, preuves 1 s en moyenne). Un document dépasse 90 s dès qu'un créneau échoue trois fois puis que son remplaçant échoue aussi (5 à 8 tentatives à la suite). Avec 4 documents, le p95 est celui du document le plus lent.
- **Leviers proposés pour l'itération 1** : enregistrer les justifications du juge par question dans le JSON d'évaluation. Benchmarker le vérifieur (F-38) aussi sur le rappel des distracteurs faibles et calibrer le juge sur les annotations humaines (N-2). Préciser dans le PRD la frontière facile / moyen (F-10) après annotation. Ajouter un pré-contrôle déterministe de recouvrement mot à mot entre la bonne option d'une question moyenne et sa citation. Pour la latence : remplacement en continu (C-8) et une seule régénération par créneau avant remplacement (changement du défaut F-14, à décider). Répéter chaque mesure deux ou trois fois, ou agrandir la suite, avant de conclure sur un écart de quelques points.
