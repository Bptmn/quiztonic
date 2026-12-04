# Historique des versions du benchmark v1

Chaque version a une entrée ici, et l'empreinte de son `SHA256SUMS` dans `tests/unit/test_bench_freeze.py`. Règles de version : `README.md`, §9.

## 1.3.0 (2026-12-04)

Ajout, sans toucher aux documents, aux niveaux ni aux seuils : le cœur ne change pas, les runs de 1.0.0 à 1.2.0 restent comparables.

- **Contrôle ponctuel de la référence du vérifieur par une personne** (guide, §11) : `components/verifier/labels-human-spotcheck.json`, les étiquettes de Baptiste exportées de la page à l'aveugle, sans retouche. 5 questions étiquetées (4 en confiance basse), 3 sans réponse. Même verdict de défaut que la référence sur 3, verdict contraire sur 2 (`v1-h-0002`, `v1-h-0028`, défauts pour la référence, saines pour Baptiste).
- **La référence ne change pas** : `labels-final.json` reste tel quel. Les 2 désaccords sont marqués « contestés » dans le nouveau fichier, et un test vérifie que cette liste suit les étiquettes.
- **Fiche technique** : deux limites connues de plus (§10) : la fragilité des défauts en confiance basse, et le texte aplati de `hal-fr-pensee-economique`, illisible pour une personne.
- **`LICENSE.md`** : les étiquettes d'une personne rejoignent celles des modèles dans le composant vérifieur.

## 1.2.0 (2026-12-03)

Ajouts, sans toucher aux documents, aux niveaux ni aux seuils : le cœur ne change pas, les runs de 1.0.0 et 1.1.0 restent comparables.

- **Référence d'annotation du vérifieur, faite par des modèles, sans contrôle humain** (décision du 2026-12-03 : pas d'annotation à la main, même 40 questions). Guide, §10.
  - `components/verifier/labels-claude-high.json` : Claude (Opus 5.5, raisonnement poussé), à l'aveugle, les 220 questions, une justification par question.
  - `components/verifier/labels-mistral-large.json` : `mistralai/mistral-large-2512`, second avis d'une autre famille, un appel par document (0,30 $).
  - `components/verifier/labels-arbitration.json` : les 14 questions où les verdicts de défaut divergent, tranchées par Claude au raisonnement maximal, avec les deux justifications présentées comme A et B dans un ordre tiré au hasard. Chaque étiquette dit de quel côté elle penche (`sided_with`) : Claude 14 fois sur 14.
  - `components/verifier/labels-final.json` : la référence, selon la règle fixée avant de lire les étiquettes (`evals.bench.annotate.reference_labels`) ; chaque étiquette garde sa source et sa confiance. 204 questions en confiance haute, 2 moyenne, 14 basse ; 12 défauts.
- **Guide d'annotation** : §10 (plan, règle de la référence, biais à rappeler) ; le prompt d'annotation demande une justification avant les étiquettes.
- **Fiabilité de l'annotateur principal** : `quiztonic bench belebele-labels` compare ses étiquettes des 200 questions Belebele à la réponse vérifiée par des personnes. Claude : bonne réponse 97,5 % (rapport dans `evals/results/bench-v1/components/`).
- `labels-claude.json` (1.1.0) reste, pour mesurer la stabilité de Claude d'une passe à l'autre.
- **`LICENSE.md`** : licence des questions et étiquettes du composant vérifieur, qui citent les documents (oubli de 1.1.0).

## 1.1.0 (2026-12-03)

Ajouts, sans toucher aux documents, aux niveaux ni aux seuils : le cœur ne change pas, les runs de 1.0.0 restent comparables.

- **Questions candidates du vérifieur** : `components/verifier/items-human.jsonl` et `items-llm.jsonl`, 110 questions chacun, tirées du run de référence `2026-12-03_full_4627ea8a_nojudge` selon `selection.yaml`. Chaque question garde sa clé, le verdict du vérifieur et, pour un rejet sur la clé, les options qu'il a laissées indéterminables ou contestées (pour le calcul, jamais montrées aux annotateurs).
- **Plan d'annotation revu** (décision du 2026-12-03) :
  - Baptiste annote 40 des 110 questions du lot humain, environ 45 minutes (`focus` dans `selection.yaml`) : 28 rejets où seule une option indéterminable a fait rejeter, 2 autres rejets, 10 questions livrées pour les taux de base ; 15 documents, 25 en français.
  - Les modèles annotent les 220 questions : Claude à l'aveugle (`labels-claude.json`) et un modèle d'une autre famille. Les étiquettes de Baptiste diront à quel point se fier à eux.
  - Guide mis à jour (§9).
- **Composant `belebele`** : `components/belebele/items.jsonl`, 100 questions de lecture publiques corrigées par des humains, chacune en français et en anglais (200 lignes), une par passage, tirées avec la graine 0 de `facebook/belebele` (révision `c8e56b6f`, CC BY-SA 4.0). Il mesure les faux rejets du vérifieur sur des clés justes, et sa détection d'une clé fausse glissée exprès (`quiztonic bench belebele`).

## 1.0.0 (2026-12-03)

Première version figée.

- **33 documents, 364 questions demandées** : 16 en `dev` (182 questions), 17 en `test` (182 questions) ; 25 en français, 8 en anglais ; 2 à 86 pages.
- **Repris des suites existantes, en `dev`** (vues pendant le réglage des prompts) : les 4 documents de `mini`, les 2 de `fiction`, les 3 de `long`, copiés à l'identique.
- **Repris du corpus** : `hal-fr-magnetostatique`, `mdn-fr-redirections`, `zenodo-en-metadata-guide` en `dev` ; `dumas-fr-lambert-memoire`, `hal-fr-taln-amr`, `datagouv-fr-si-vaccin`, `datagouv-fr-programme-maternelle`, `zenodo-en-model-cards`, `acl-en-bert`, `nist-en-sp1270` en `test`.
- **Ajoutés** (HAL et DUMAS, déposés surtout en 2025-2026) : `hal-fr-pensee-economique`, `halshs-fr-sociologie-recherche` en `dev` ; `hal-fr-droit-notarial`, `dumas-fr-grossesse-troubles`, `hal-fr-cinetique-chimique`, `hal-fr-financement-organisations`, `halshs-fr-belle-epoque`, `hal-fr-graphes-connaissances`, `hal-fr-optimisation` en `test`.
- **Ajoutés pour l'annotation humaine** (documents lisibles, domaines connus de l'annotateur, publiés en 2026) : `anssi-fr-cybersecurite-startups` (ANSSI), `dinum-fr-guide-ia-agents` (DINUM) en `dev` ; `ec-fr-etat-union-2026` (Commission européenne), `insee-fr-micro-entrepreneurs` (Insee) en `test`.
- **Écrit pour le benchmark** : `fiction-fr-glaciers-valdessie` (cours de droit aux faits inventés), en `test`, pour mesurer la devinabilité hors du jeu de réglage.
- **Variantes de format** : DOCX, PPTX, HTML et PDF scanné générés pour 4 documents ; exports d'origine (DOCX, PPTX, ODT, ODP, EPUB) pour 4 autres.
- **Composants** : guide d'annotation du vérifieur et partage des documents entre annotateurs (`selection.yaml`), questions et étiquettes en 1.1.0 ; 19 pages OCR avec leur transcription relue.
- **Niveaux** : `smoke` (3 documents) ; `dev`, `test` et `full` implicites. 3 lectures du jeu de test par version.
- **Seuils** : citations valides 100 %, livraison au moins 95 %, aucune erreur de document ; seuils de régression appariés dans `manifest.yaml`.
