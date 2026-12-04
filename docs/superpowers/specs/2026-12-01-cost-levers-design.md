# Réduction du coût par question : rejets au premier passage et raisonnement — design

> **Archivé** : spécification livrée le 2026-12-01 ; ne pas réexécuter. L'état actuel est dans DESIGN.md et docs/STATUS.md.

Statut : approuvé par l'auteur le 2026-12-01 (« Oui, ce paquet »). Branche : `feat/mvp`.

## Intention

Le prix d'un quiz est jugé trop élevé. Avant le benchmark des modèles (phase 2), on réduit ce qui coûte quel que soit le modèle : les tentatives perdues (rejets au premier passage) et les tokens de sortie inutiles (raisonnement invisible, justifications longues). Les gains attendus sont des multiplicateurs, qui resteront vrais après un changement de modèle.

## Objectifs, non-objectifs, anti-objectifs

- **Objectifs :** baisser le coût par question livrée d'environ 30 %, faire passer le rejet au premier passage de 47,5 % vers 30 % ou moins, sans dégrader la qualité.
- **Non-objectifs :** changer de modèle, corriger la fuite de cache, ajouter le tarif de Haiku dans LangSmith (phase 2 ou plus tard).
- **Anti-objectifs :**
  - une correction qui ne marche que pour un modèle précis : les modèles changeront au benchmark ;
  - une baisse de coût obtenue en dégradant la fidélité ou l'exactitude de la clé ;
  - toucher au juge, qui est l'instrument de mesure.

## Contraintes

- Indépendance vis-à-vis du modèle : aucune valeur propre à un modèle dans le code. Ce qui dépend du modèle est un réglage, validé au démarrage contre le catalogue OpenRouter et choisi par les evals.
- TDD, aucun appel réel à un modèle dans `pytest`.
- Les evals dépensent les crédits OpenRouter de l'utilisateur. Budget estimé de ce tour : 2 à 3 $.
- Bruit de mesure : la même configuration a donné 37,5 % puis 48,1 % de rejet au premier passage. Chaque configuration est donc mesurée par 3 runs sans juge.

## Approches considérées

| Approche | Retenue | Raison |
|---|---|---|
| Retour enrichi à la régénération (1a) | oui | Peu de code, sans risque, indépendant du modèle |
| Pré-contrôle déterministe de recopie (1b) | oui | Rejet gratuit avant le vérifieur, retour précis ; seuil calibré sur les données de référence |
| Rubrique « moyen » opérationnelle partagée, critère (d) de conformité (1c) | oui, en A/B séparé | Cause identifiée de Q-13, mais quatre itérations du réglage 12b ont échoué sur ce terrain |
| Tolérer un niveau d'écart de difficulté (1d) | non | Les échecs sont des questions trop faciles : les accepter abandonne F-10 |
| Auto-vérification par le générateur (1e) | non | Efficacité très dépendante du modèle, tokens de sortie en plus |
| Instrumentation des evals (1f) | oui, prérequis | Sans elle, on ne sait ni où les rejets se produisent ni si un écart dépasse le bruit |
| Réglage `reasoning.effort` par rôle, validé contre le catalogue (2a) | oui | Seul moyen pris en charge par `langchain-openrouter` 0.3.0 ; OpenRouter le traduit pour chaque fournisseur |
| Effort de raisonnement selon la difficulté | non (pour ce tour) | Le vérifieur raisonne déjà peu sur les questions faciles (~130 tokens) : gain faible |
| Justifications plus courtes par le prompt (2b) | oui | La justification est écrite après le verdict dans le schéma : risque faible |
| `reasoning.exclude`, `verbosity`, `maxLength` du schéma, plafond de `max_tokens` | non | `exclude` reste facturé ; `verbosity` n'est pas transmis par le SDK ; `maxLength` est géré inégalement selon les fournisseurs, et un dépassement, comme une sortie tronquée, coûte une tentative |

## Ce qui a été décidé

### 1f. Instrumentation des evals

- Chaque tentative d'un slot garde ses motifs de rejet complets (code et détail) et la question candidate rejetée. Les evals les écrivent dans le JSON : seule la suite `mini`, faite de textes originaux CC0, y passe. Les logs `slot_finished` restent limités aux codes.
- Le rapport d'eval ajoute :
  - le coût par question livrée ;
  - le rejet au premier passage par difficulté ;
  - les rejets par critère et par difficulté ;
  - les tokens d'entrée et de sortie par tâche.
- `quiztonic eval --repeat N` lance N runs à la suite, écrit chaque run sous un nom distinct et produit une synthèse (moyenne, minimum et maximum de chaque métrique).
- Le hash de configuration couvre aussi les réglages de raisonnement.

### 1a. Retour enrichi

- Pour `key_exact`, le détail nomme chaque option en cause, avec le statut et la justification du vérifieur.
- La régénération reçoit les motifs de toutes les tentatives rejetées du slot, de la plus ancienne à la plus récente, et plus seulement ceux de la dernière.

### 1b. Pré-contrôle de recopie

- Pour un slot moyen ou difficile, le pré-contrôle rejette la question si une bonne option recopie une citation au-delà d'un seuil de mots consécutifs. Le rejet porte un code propre et un retour précis.
- Le seuil est calibré hors ligne sur les tentatives enregistrées par les runs de référence, sans dépense : attraper au moins la moitié des rejets `difficulty_matches` des slots moyens et difficiles, avec au plus un faux positif parmi leurs questions acceptées.
- Si aucun seuil ne remplit ces conditions, on abandonne 1b et on le note.

### 2a. Réglage du raisonnement

- Variables `QUIZTONIC_REASONING__GENERATION`, `QUIZTONIC_REASONING__VERIFICATION` et `QUIZTONIC_REASONING__JUDGE`. Valeurs : `none`, `minimal`, `low`, `medium`, `high`, `xhigh`, `max`.
- Non définies par défaut : le comportement reste celui d'aujourd'hui (défaut du modèle).
- Une valeur définie est transmise à `ChatOpenRouter(reasoning={"effort": …})`.
- Au démarrage, `check_catalog` refuse une valeur que le modèle ne prend pas en charge :
  - absente de `reasoning.supported_efforts` ;
  - `none` sur un modèle où le raisonnement est obligatoire (`mandatory`) ;
  - modèle sans contrôle du raisonnement.
- Le réglage apparaît dans les métadonnées de trace et dans le rapport d'eval.

### 2b. Justifications courtes

- Vérifieur : une phrase courte par option et par critère. La justification d'un critère en échec dit précisément quoi corriger, car elle alimente la régénération.
- Générateur : explication en une ou deux phrases.
- Le prompt du juge ne change pas.

### 1c. Rubrique alignée (A/B séparé, en dernier)

- La définition de « moyen » dans `DIFFICULTY_DEFINITIONS` devient opérationnelle et partagée par les trois prompts (C-12 inchangé : le vérifieur et le juge ne voient que le niveau visé). Elle est formulée positivement, sans mentionner « facile » ni « rappel ».
- Le critère (d) redevient une conformité à la définition visée, avec une seule borne de comparaison.
- Le PRD F-10 reprend la nouvelle définition, et Q-13 est tranchée. La justesse de difficulté du juge est alors mesurée contre la nouvelle définition : la comparaison avec la référence n'est pas stricte, et on le note.
- 1c n'est gardé que s'il améliore le rejet au premier passage au-delà du bruit, en respectant les garde-fous.

## Mesure et garde-fous

- **Protocole :**
  - référence : 3 runs sans juge après 1f, avant tout changement de comportement ;
  - chaque étape : 3 runs sans juge ;
  - la configuration finale : 1 run avec juge ;
  - si un garde-fou échoue, un run avec juge sur la configuration intermédiaire pour localiser la cause.
- **Métriques :** coût par question livrée, rejet au premier passage, livraison, latence p50 et p95. Avec le juge : fidélité, exactitude de la clé, justesse de difficulté, plausibilité des distracteurs.
- **Garde-fous pour garder un changement (juge) :**
  - fidélité et exactitude de la clé à 100 % ;
  - justesse de difficulté ≥ 85 % ;
  - plausibilité des distracteurs sans baisse au-delà du bruit (environ 7 points) ;
  - livraison ≥ 97 % ;
  - p95 ≤ 90 s.

## Laissé au constructeur

- Le nom exact du code d'échec de 1b et la forme du texte de retour.
- La forme de la synthèse `--repeat`.
- La formulation exacte des consignes de concision, dans l'esprit ci-dessus.
- Les changelogs : `PRD.md` (F-10, Q-13, cible de rejet), `DESIGN.md` (décisions, tableau des risques), et un journal de ce tour dans `evals/results/`.
