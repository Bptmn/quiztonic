# Historique des versions du benchmark v1

Chaque version a une entrée ici, et l'empreinte de son `SHA256SUMS` dans `tests/unit/test_bench_freeze.py`. Règles de version : `README.md`, §9.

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
