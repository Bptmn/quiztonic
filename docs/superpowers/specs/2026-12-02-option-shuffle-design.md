# Mélange des options — design court (2026-12-02)

> **Archivé** : spécification livrée le 2026-12-02 ; ne pas réexécuter. L'état actuel est dans DESIGN.md et docs/status.md.

Statut : **validé** par l'auteur le 2026-12-02 (« Oui, commence », étape 1 de l'enchaînement proposé après la veille open source).

## Intention

Le générateur place presque toujours la bonne réponse en tête. Mesure faite le 2026-12-02 sur toutes les questions livrées des résultats versionnés :

| Questions livrées | A | B | C | D |
|---|---|---|---|---|
| 1 015 à réponse unique | 63,4 % | 24,7 % | 11,5 % | 0,3 % |

Deux autres biais apparaissent :
- **Questions à réponses multiples** (243) : l'option A est une bonne réponse dans 95,5 % des cas.
- **Longueur** : la bonne réponse est l'option la plus longue dans 58,4 % des questions à réponse unique, contre 25 % attendus.

Un candidat qui répond toujours A, ou toujours l'option la plus longue, obtient bien plus que le hasard. C'est un défaut du produit, indépendant du modèle.

## Approche

**Mélanger les quatre options à l'assemblage** (`src/quiztonic/generation/assemble.py`), après la vérification :
- **Reproductibilité** : le générateur aléatoire est initialisé avec `random.Random(f"{seed}:options:{slot.id}")`. Le même seed et le même slot donnent toujours le même ordre, quel que soit l'ordre d'acceptation des questions.
- **Renumérotation** : `correct_indices` (trié) et les `supports_options` de chaque citation (triés) suivent la permutation.
- **Tout le reste est inchangé** : texte des options, énoncé, explication, ordre des questions et citations.
- **Le vérifieur n'est pas concerné** : il voit les options dans l'ordre du générateur, avant le mélange. Les évals restent comparables.
- **L'explication ne cite jamais de lettre ni de numéro** : le prompt de génération exige déjà de désigner les options par leur contenu (DESIGN 0.6). Le mélange ne la rend donc pas fausse.

**Mesurer les biais dans les évals**, sans aucun appel de modèle : deux métriques déterministes par document, moyennées dans le rapport.
- `correct_first_option_rate` : part des questions à réponse unique dont la bonne réponse est la première option.
- `correct_longest_option_rate` : part des questions à réponse unique dont la bonne réponse est la plus longue option, égalités comprises.

Le rapport Markdown montre aussi la répartition des positions de la bonne réponse pour les questions à réponse unique.

Approches écartées :
- **Demander au générateur de varier la position** : le résultat n'est pas garanti, cela dépend du modèle et ajoute une consigne au prompt.
- **Mélanger avant la vérification** : aucun gain, et les mesures ne seraient plus comparables à l'historique.

## Non-objectifs

- **Corriger le biais de longueur.** Il demande de changer le prompt de génération, donc de mesurer la qualité en A/B (étape 4). Ici, on ne fait que le mesurer.
- **Rendre le mélange réglable par requête.** Il est toujours actif ; l'ordre reste reproductible par le seed.

## Critères d'acceptation

- **Uniformité** : sur au moins 400 questions synthétiques dont la bonne réponse est en A, chaque position reçoit entre 15 % et 35 % des bonnes réponses.
- **Reproductibilité** : le même seed et le même slot donnent le même ordre ; deux slots différents peuvent donner des ordres différents.
- **Fidélité au contenu** : le texte de chaque bonne réponse et l'option désignée par chaque `supports_options` sont identiques avant et après le mélange.
- **Questions à réponses multiples** : toutes les bonnes réponses sont conservées.
- **Contrat d'API inchangé** : le snapshot OpenAPI ne bouge pas.
- **Documentation** : DESIGN §9.5 décrit le mélange, et le PRD F-7 porte le critère d'équirépartition.
