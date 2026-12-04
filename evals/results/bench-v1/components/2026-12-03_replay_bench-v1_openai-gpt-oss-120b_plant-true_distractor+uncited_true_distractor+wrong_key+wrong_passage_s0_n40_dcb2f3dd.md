# Rejeu du vérifieur, suite `bench-v1`

- Date : 2026-12-03
- Modèle : `openai/gpt-oss-120b`
- Raisonnement : défaut du modèle
- Sources : `2026-12-03_full_4627ea8a_nojudge`
- Preuves : 3 passages par option
- Éléments rejoués : 160 / 160
- Erreurs : 8
- Sorties invalides du vérifieur : 0
- Accord avec la référence : 80.9 %
- Rejets critiques manqués : 29
- Rejets en plus : 0
- Coût total : 0.095742 $
- Coût par vérification : 0.000556 $
- Tokens d'entrée par appel : 2558
- Tokens de sortie par appel : 1267
- Latence de l'appel p50 / p95 : 5.2 s / 26.0 s (délai par appel : 60 s)
- Plafond : 0.1500 $ (non atteint)

## Rejets de référence par motif

| Motif | Rejets de référence | Rattrapés |
|---|---|---|
| `faithfulness` | 38 | 9 |
| `key_exact` | 114 | 114 |

## Défauts plantés

Le taux de détection de `wrong_passage` est une borne basse : le passage voisin peut encore étayer la réponse (les passages se recouvrent de 150 caractères et seuls les extraits sont exclus, pas les paraphrases) et les preuves que le vérifieur récupère dans tout le document peuvent contenir le passage d'origine.

| Défaut | Éléments | Détectés | Détectés avec le motif attendu |
|---|---|---|---|
| `wrong_key` | 38 | 38 | 38 |
| `true_distractor` | 39 | 39 | 39 |
| `wrong_passage` | 38 | 9 | 0 |
| `uncited_true_distractor` | 37 | 37 | 37 |

Distance moyenne du passage voisin pour `wrong_passage` : 1.05 passage(s).

## Rejets critiques manqués

| Source | Document | Motifs de référence | Énoncé |
|---|---|---|---|
| `2026-12-03_full_4627ea8a_nojudge` | `hal-fr-droit-notarial` | `faithfulness` | Pourquoi le droit camerounais impose-t-il la présence du notaire dès la négociation d'une transaction immobilière, plut… |
| `2026-12-03_full_4627ea8a_nojudge` | `hal-fr-magnetostatique` | `faithfulness` | Dans l'étude d'un circuit filiforme parcouru par un courant, quelles affirmations sur la force de Laplace et sur le cha… |
| `2026-12-03_full_4627ea8a_nojudge` | `dumas-fr-lambert-memoire` | `faithfulness` | Combien de questions de compréhension, sous forme de propositions à choix multiples, les participants devaient-ils répo… |
| `2026-12-03_full_4627ea8a_nojudge` | `long-en-ball-great-astronomers` | `faithfulness` | Which statements about the early observing methods of the young Tycho Brahe, before he had telescopes, are supported by… |
| `2026-12-03_full_4627ea8a_nojudge` | `halshs-fr-sociologie-recherche` | `faithfulness` | Selon la méthodologie de la recherche en sciences sociales, combien d'objectifs principaux poursuit la phase de pré-enq… |
| `2026-12-03_full_4627ea8a_nojudge` | `hal-fr-taln-amr` | `faithfulness` | Combien de phrases annotées en AMR contient le jeu de données LDC 3.0 utilisé pour l'ajustement du modèle en anglais ? |
| `2026-12-03_full_4627ea8a_nojudge` | `fiction-fr-glaciers-valdessie` | `faithfulness` | Comment la loi du 9 juin 1987 a-t-elle financé la hausse de la part revenant à la province pour les glaciers dont la su… |
| `2026-12-03_full_4627ea8a_nojudge` | `fiction-fr-glaciers-valdessie` | `faithfulness` | Quelles affirmations sont exactes au sujet de la Cour des eaux d'Orvanne et des recours contre les décisions du conseil… |
| `2026-12-03_full_4627ea8a_nojudge` | `datagouv-fr-programme-maternelle` | `faithfulness` | Une enseignante de grande section veut préparer ses élèves aux premières écritures autonomes de fin de maternelle, en t… |
| `2026-12-03_full_4627ea8a_nojudge` | `zenodo-en-model-cards` | `faithfulness` | In a 15-minute talk introducing machine learning model cards, which element should be presented first, before any defin… |
| `2026-12-03_full_4627ea8a_nojudge` | `dumas-fr-grossesse-troubles` | `faithfulness` | Parmi les médicaments utilisés contre les nausées et vomissements de la grossesse, lesquels agissent en bloquant les ré… |
| `2026-12-03_full_4627ea8a_nojudge` | `datagouv-fr-programme-maternelle` | `faithfulness` | Selon le texte, quelle durée environ est recommandée pour la séance quotidienne d'activité physique à l'école maternell… |
| `2026-12-03_full_4627ea8a_nojudge` | `halshs-fr-belle-epoque` | `faithfulness` | Quelles conclusions peut-on tirer de la protection sociale des ouvriers français avant 1914, en combinant la loi sur le… |
| `2026-12-03_full_4627ea8a_nojudge` | `hal-fr-optimisation` | `faithfulness` | Dans la méthode primale-duale appliquée à un problème d'optimisation avec contraintes d'inégalité g(x) ≤ 0, quel est le… |
| `2026-12-03_full_4627ea8a_nojudge` | `hal-fr-taln-amr` | `faithfulness` | Quelle est la conséquence principale de la quantification du modèle sur 8 bits, réalisée au lieu de 16 bits, pour un ut… |
| `2026-12-03_full_4627ea8a_nojudge` | `hal-fr-cinetique-chimique` | `faithfulness` | Dans le cadre de l'analyse cinétique d'un mécanisme complexe, quand l'approximation de l'état quasi-stationnaire (princ… |
| `2026-12-03_full_4627ea8a_nojudge` | `anssi-fr-cybersecurite-startups` | `faithfulness` | Selon le guide de cybersécurité à l'usage des start-up du numérique, quelle est la durée maximale recommandée de verrou… |
| `2026-12-03_full_4627ea8a_nojudge` | `nist-en-sp1270` | `faithfulness` | Which conclusions follow about how the makeup of AI development teams relates to controlling bias in AI systems? |
| `2026-12-03_full_4627ea8a_nojudge` | `long-fr-maspero-egyptologie` | `faithfulness` | Parmi les affirmations suivantes sur les débuts de l'égyptologie française et sur ses premiers savants, lesquelles sont… |
| `2026-12-03_full_4627ea8a_nojudge` | `datagouv-fr-si-vaccin` | `faithfulness` | Dans la liste des types de centres de vaccination, à quoi correspond une « équipe mobile » ? |
| `2026-12-03_full_4627ea8a_nojudge` | `hal-fr-taln-amr` | `faithfulness` | Quelle stratégie d'entraînement est retenue pour le nouvel analyseur AMR pour le français, construit sur TranslateGemma… |
| `2026-12-03_full_4627ea8a_nojudge` | `dinum-fr-guide-ia-agents` | `faithfulness` | Dans le cas d'usage de Karim, responsable de pôle réglementation, quel est l'objectif principal de la note de vulgarisa… |
| `2026-12-03_full_4627ea8a_nojudge` | `long-fr-thiers-revolution` | `faithfulness` | Après la mort du chef de la municipalité parisienne et le refus d'un haut noble de prendre le commandement de la milice… |
| `2026-12-03_full_4627ea8a_nojudge` | `mini-fr-photosynthese` | `faithfulness` | Un jeune saule planté dans un pot de terre a gagné environ soixante-quatre kilogrammes en cinq ans, alors que la terre … |
| `2026-12-03_full_4627ea8a_nojudge` | `dumas-fr-grossesse-troubles` | `faithfulness` | Pourquoi les anti-inflammatoires non stéroïdiens et l'aspirine sont-ils formellement contre-indiqués pendant la grosses… |
| `2026-12-03_full_4627ea8a_nojudge` | `mini-en-vaccines` | `faithfulness` | How rare are serious allergic reactions to many vaccines, and how soon after an injection do they typically appear? |
| `2026-12-03_full_4627ea8a_nojudge` | `long-fr-thiers-revolution` | `faithfulness` | Comment le tiers-état se définissait-il lorsqu'il refusait d'être regardé comme un ordre constitué ? |
| `2026-12-03_full_4627ea8a_nojudge` | `mini-fr-revolution-francaise` | `faithfulness` | Quels événements survenus en 1789 sont liés au début de la Révolution française ? |
| `2026-12-03_full_4627ea8a_nojudge` | `dumas-fr-grossesse-troubles` | `faithfulness` | Dans une thèse de pharmacie sur la prise en charge thérapeutique et nutritionnelle des troubles digestifs et veineux ch… |
