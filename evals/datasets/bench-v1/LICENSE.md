# Licences du benchmark v1

Ce fichier couvre tous les fichiers de données de `evals/datasets/bench-v1/`, commités ou téléchargés, et l'archive de la release `bench-v1` qui contient les téléchargements. Le code qui les lit ou les produit (`evals/bench/`, `evals/corpus/`) suit la licence du dépôt.

## Politique de cette version

Politique de `CLAUDE.md` (« Eval and test documents »), décidée par Baptiste le 2026-12-03 : elle élargit la règle d'origine (CC0, CC BY, domaine public) à la Licence Ouverte 1.0 et 2.0 et au CC BY-SA pour des fichiers de données. Les fichiers hors de la règle d'origine sont ici `mdn-fr-redirections`, `hal-fr-financement-organisations`, `datagouv-fr-si-vaccin`, `datagouv-fr-programme-maternelle` et les transcriptions de l'OCR.

- **Acceptées :** CC0, domaine public, CC BY, Licence Ouverte 1.0 et 2.0 d'Etalab (attribution seule, réutilisation commerciale permise, la 2.0 se déclare compatible CC BY 4.0), et CC BY-SA pour des fichiers de données seulement.
- **Refusées :** clauses NC (pas d'usage commercial) et ND (pas de modification), GPL, AGPL, licence inconnue ou simple « autorisation de diffusion » sans licence.
- **CC BY-SA.** Le partage à l'identique porte sur les adaptations de l'œuvre : un fichier tiré d'un texte BY-SA reste BY-SA. Il ne s'étend pas au code qui le lit, ni au recueil qui le range à côté d'autres œuvres. Dans ce benchmark, il ne concerne que `mdn-fr-redirections` et les questions et étiquettes du vérifieur qui en sont tirées, les transcriptions de l'OCR et, depuis 1.1.0, l'échantillon Belebele.
- **Attribution.** Chaque ligne ci-dessous donne l'auteur, le titre, la source et les modifications, sur le modèle TASL (*Title, Author, Source, License*) recommandé par Creative Commons. Le manifeste répète la licence et l'attribution de chaque document.

## Textes originaux (CC0 1.0)

Écrits pour QuizTonic et versés au domaine public. Les PDF, DOCX, PPTX, HTML et scans produits à partir d'eux sont aussi sous CC0.

| Document | Attribution | Licence | Source | Modifications |
|---|---|---|---|---|
| `mini-fr-revolution-francaise` | Texte original écrit pour QuizTonic | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | — | aucune |
| `mini-en-plate-tectonics` | Original text written for QuizTonic | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | — | aucune |
| `mini-fr-photosynthese` | Texte original écrit pour QuizTonic (PDF produit par evals/datasets/mini/make_pdfs.py) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | — | variantes de format générées (même texte) |
| `mini-en-vaccines` | Original text written for QuizTonic (PDF made by evals/datasets/mini/make_pdfs.py) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | — | aucune |
| `fiction-fr-archipel-kerstal` | Texte original écrit pour QuizTonic, faits inventés | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | — | variantes de format générées (même texte) |
| `fiction-en-halvren-tide-clock` | Original text written for QuizTonic, invented facts | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | — | variantes de format générées (même texte) |
| `fiction-fr-glaciers-valdessie` | Texte original écrit pour QuizTonic, institutions et faits inventés | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | — | variantes de format générées (même texte) |

## Œuvres sous licence libre ou du domaine public

| Document | Attribution | Licence | Source | Modifications |
|---|---|---|---|---|
| `long-fr-maspero-egyptologie` | Gaston Maspero (1846-1916), « Les études égyptologiques », 1915 ; texte de Project Gutenberg eBook #10768, en-tête et licence Gutenberg retirés | domaine public | https://www.gutenberg.org/ebooks/10768 | en-tête et licence Project Gutenberg retirés, extrait |
| `long-fr-thiers-revolution` | Adolphe Thiers (1797-1877), Histoire de la Révolution française ; texte de Project Gutenberg eBook #9945, en-tête et licence retirés ; PDF produit par evals/datasets/long/make_pdf.py | domaine public | https://www.gutenberg.org/ebooks/9945 | en-tête et licence Project Gutenberg retirés, extrait |
| `long-en-ball-great-astronomers` | Robert S. Ball (1840-1913), Great Astronomers, 1895 ; Project Gutenberg eBook #2298, header and licence removed | domaine public | https://www.gutenberg.org/ebooks/2298 | en-tête et licence Project Gutenberg retirés, extrait |
| `hal-fr-magnetostatique` | Najim Mansour, « Électricité - Magnétostatique », cours, HAL hal-05200748 version 2 | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | https://hal.science/hal-05200748v2 | aucune |
| `hal-fr-pensee-economique` | Antoine Gentier, « Histoire de la pensée économique I », cours, HAL hal-05090464 version 1 | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | https://hal.science/hal-05090464v1 | aucune |
| `mdn-fr-redirections` | Contributeurs de MDN, « Redirections en HTTP », MDN Web Docs, mdn/translated-content au commit 5943c1e9 | [CC BY-SA 2.5](https://creativecommons.org/licenses/by-sa/2.5/) | https://github.com/mdn/translated-content/blob/5943c1e9259159edd8f787a918a46ce98246ff4e/files/fr/web/http/guides/redirections/index.md | aucune (fichier source tel quel) |
| `zenodo-en-metadata-guide` | Boße, Rey-Mazón, Sennhenn, Vedder, Schneider, « Metadata Guide for agrosystem science », 2025, Zenodo record 17640538 | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | https://zenodo.org/records/17640538 | aucune |
| `halshs-fr-sociologie-recherche` | Saïd Belguidoum, « Les grandes étapes de la recherche en Sociologie », support de cours, HAL halshs-05850716 version 1 | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | https://shs.hal.science/halshs-05850716v1 | aucune |
| `hal-fr-droit-notarial` | Ulrich Bite'E Ella, « Cours de droit notarial », cours, HAL hal-05694870 version 1 | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | https://hal.science/hal-05694870v1 | aucune |
| `dumas-fr-grossesse-troubles` | Marine Douvillé, « Prise en charge thérapeutique et nutritionnelle des troubles digestifs et veineux chez la femme enceinte », thèse d'exercice en pharmacie, DUMAS dumas-05650811 version 1 | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | https://dumas.ccsd.cnrs.fr/dumas-05650811v1 | aucune |
| `hal-fr-cinetique-chimique` | Pierre Lidon, « Cours de cinétique chimique, L2 Chimie », HAL hal-05645869 version 1 | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | https://hal.science/hal-05645869v1 | aucune |
| `hal-fr-financement-organisations` | Sahar Ayadi, « Cours : financement des organisations », HAL hal-05775452 version 1 | [Licence Ouverte 2.0](https://www.etalab.gouv.fr/licence-ouverte-open-licence/) | https://hal.science/hal-05775452v1 | aucune |
| `halshs-fr-belle-epoque` | Dominique Lejeune, « La Belle Époque », cours, HAL halshs-03159909 version 1 | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | https://shs.hal.science/halshs-03159909v1 | aucune |
| `hal-fr-graphes-connaissances` | François-Xavier Sennesal et Sophie Aubin, « Introduction aux graphes de connaissances », HAL hal-05712367 version 1 | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | https://hal.inrae.fr/hal-05712367v1 | aucune |
| `hal-fr-optimisation` | Paul Malisani, « Optimisation non-linéaire, calcul des variations et commande optimale », HAL hal-05064903 version 2 | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | https://hal.science/hal-05064903v2 | aucune |
| `dumas-fr-lambert-memoire` | Amélie Lambert, « Mémoire de travail et apprentissage multimédia », mémoire de master, DUMAS dumas-05728333 version 1 | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | https://dumas.ccsd.cnrs.fr/dumas-05728333v1 | aucune |
| `hal-fr-taln-amr` | Checchin, Jacques, Guille, « Un décodeur pour l'analyse sémantique AMR en français », TALN 2026, HAL hal-05708374 version 1 | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | https://hal.science/hal-05708374v1 | aucune |
| `datagouv-fr-si-vaccin` | Ministère des Solidarités et de la Santé, « SI Vaccin Covid : description des données », v0.3, 2021, data.gouv.fr | [Licence Ouverte 2.0](https://www.etalab.gouv.fr/licence-ouverte-open-licence/) | https://www.data.gouv.fr/fr/datasets/lieux-de-vaccination-contre-la-covid-19/ | aucune |
| `datagouv-fr-programme-maternelle` | Ministère de l'Éducation nationale, « Programme d'enseignement de l'école maternelle », Bulletin officiel spécial n° 2 du 26 mars 2015, data.gouv.fr | [Licence Ouverte 1.0](https://www.etalab.gouv.fr/wp-content/uploads/2014/05/Licence_Ouverte.pdf) | https://www.data.gouv.fr/fr/datasets/programme-denseignement-de-lecole-maternelle/ | aucune |
| `zenodo-en-model-cards` | Leyla Jael Castro, « Tutorial: Introduction to ML model cards », 2025, Zenodo record 17062307 | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | https://zenodo.org/records/17062307 | aucune |
| `acl-en-bert` | Devlin, Chang, Lee, Toutanova, « BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding », NAACL-HLT 2019, ACL Anthology N19-1423 | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | https://aclanthology.org/N19-1423/ | aucune |
| `nist-en-sp1270` | Schwartz, Vassilev, Greene, Perine, Burt, Hall, « Towards a Standard for Identifying and Managing Bias in Artificial Intelligence », NIST Special Publication 1270, 2022 (œuvre du gouvernement des États-Unis) | domaine public | https://doi.org/10.6028/NIST.SP.1270 | aucune |
| `anssi-fr-cybersecurite-startups` | ANSSI, avec la Mission French Tech, « Guide de cybersécurité à l'usage des start-up du numérique », version 1.0, février 2026 (licence écrite p. 40) | [Licence Ouverte 2.0](https://www.etalab.gouv.fr/licence-ouverte-open-licence/) | https://messervices.cyber.gouv.fr/documents-guides/guide_cybersecurite_start-up_numerique_FR_v1.pdf | aucune |
| `dinum-fr-guide-ia-agents` | Direction interministérielle du numérique (DINUM), avec la DITP et la DGAFP, « Guide d'usage de l'IA pour les agents publics de l'État », version accessible, 2026 (licence du site numerique.gouv.fr, mentions légales) | [Licence Ouverte 2.0](https://www.etalab.gouv.fr/licence-ouverte-open-licence/) | https://www.numerique.gouv.fr/offre-accompagnement/guide-usage-intelligence-artificielle/ | aucune |
| `ec-fr-etat-union-2026` | Commission européenne, « Discours sur l'état de l'Union 2026 de la présidente von der Leyen », Strasbourg, 16 septembre 2026, SPEECH/26/1868, version française (avis juridique de la Commission : contenu de l'UE sous CC BY 4.0) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | https://ec.europa.eu/commission/presscorner/detail/fr/speech_26_1868 | aucune |
| `insee-fr-micro-entrepreneurs` | Damien Richet (Insee), « Micro-entrepreneurs immatriculés en 2018 : profils et destins divers sous un régime peu rémunérateur et peu pérenne », Insee Première n° 2118, 15 juillet 2026 (licence du site insee.fr, publications comprises) | [Licence Ouverte 2.0](https://www.etalab.gouv.fr/licence-ouverte-open-licence/) | https://www.insee.fr/fr/statistiques/9022618 | page HTML convertie en Markdown le 2026-12-03 : menus, sommaire et graphiques retirés, tableaux gardés |

Les textes de Project Gutenberg sont des œuvres du domaine public. Les en-têtes et la licence de Project Gutenberg ont été retirés, comme le permet sa licence (§1.C) pour une copie qui ne porte pas sa marque. Le rapport du NIST est une œuvre du gouvernement des États-Unis, hors droit d'auteur aux États-Unis.

Les PDF de HAL et DUMAS portent la page de garde de l'archive, gardée telle quelle. Leur licence est celle que l'auteur a choisie au dépôt, lue sur la notice de la version citée.

## Composant vérifieur (depuis 1.1.0)

`components/verifier/items-*.jsonl` contient des questions écrites par QuizTonic, et `components/verifier/labels-*.json` les étiquettes que des modèles leur ont données, avec leurs justifications, et, depuis 1.3.0, celles d'une personne (`labels-human-spotcheck.json`, Baptiste, avec ses commentaires). Les unes et les autres citent de courts passages des documents du benchmark. Chaque question porte l'identifiant de son document (`document`), dont la licence et l'attribution sont données plus haut : ces passages gardent la licence et l'attribution de leur source. Une question ou une étiquette tirée de `mdn-fr-redirections` reste sous CC BY-SA 2.5.

## Composant Belebele (CC BY-SA 4.0, depuis 1.1.0)

`components/belebele/items.jsonl` est un échantillon de 200 lignes (100 questions, en français et en anglais) du jeu d'évaluation Belebele : Lucas Bandarkar, Davis Liang, Benjamin Muller, Mikel Artetxe, Satya Narayan Shukla, Donald Husa, Naman Goyal, Abhinandan Krishnan, Luke Zettlemoyer et Madian Khabsa, « The Belebele Benchmark: a Parallel Reading Comprehension Dataset in 122 Language Variants », *Proceedings of the 62nd Annual Meeting of the Association for Computational Linguistics* (ACL 2024). Les passages viennent de FLORES-200 (Meta), sous la même licence.

| | |
|---|---|
| Licence | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) (jeu d'évaluation ; le jeu d'entraînement de Belebele, sous d'autres licences dont CC BY-NC, n'est pas utilisé) |
| Source | `facebook/belebele` sur Hugging Face, révision `c8e56b6fb6e58e7000e648ffb8828375ac7c059b`, fichiers `data/fra_Latn.jsonl` (SHA-256 `11c3cd50…2060`) et `data/eng_Latn.jsonl` (SHA-256 `15af884c…4a31`), empreintes complètes dans `evals/bench/belebele.py` |
| Modifications | tirage de 100 questions présentes dans les deux langues, une par passage (graine 0, `quiztonic bench belebele-sample`) ; champs renommés ; clé passée de 1-4 à 0-3 ; textes inchangés |

Ce fichier dérivé reste sous CC BY-SA 4.0, avec l'attribution ci-dessus. Le code qui le lit n'est pas concerné.

## Composant OCR (CC BY-SA 4.0 et domaine public)

Les images (`downloads/ocr/*.jpeg`) sont des scans de livres imprimés du domaine public, publiés sur Wikimedia Commons. Les fichiers `components/ocr/truth/*.txt` sont les transcriptions relues et validées de Wikisource, par les contributeurs de Wikisource, sous [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Elles ont été modifiées : passées en texte brut, sans les appels de note, avec les espaces normalisées. Toute copie ou modification de ces transcriptions garde la licence CC BY-SA 4.0 et l'attribution ci-dessous.

| Fichier | Œuvre imprimée | Page source |
|---|---|---|
| `truth/ws-fr-encyclopedie-t1-p097.txt` | Diderot et d'Alembert (dir.), Encyclopédie, tome 1, Briasson, 1751; scan on Wikimedia Commons, proofread transcription by Wikisource contributors | https://fr.wikisource.org/wiki/Page:Diderot_-_Encyclopedie_1ere_edition_tome_1.djvu/97 (révision 15993727) |
| `truth/ws-fr-encyclopedie-t1-p007.txt` | Diderot et d'Alembert (dir.), Encyclopédie, tome 1 (Discours préliminaire), Briasson, 1751; scan on Wikimedia Commons, proofread transcription by Wikisource contributors | https://fr.wikisource.org/wiki/Page:Diderot_-_Encyclopedie_1ere_edition_tome_1.djvu/7 (révision 11680820) |
| `truth/ws-fr-verne-tdm-p014.txt` | Jules Verne, Le Tour du monde en quatre-vingts jours, Hetzel, 1873; scan on Wikimedia Commons, proofread transcription by Wikisource contributors | https://fr.wikisource.org/wiki/Page:Verne_-_Le_Tour_du_monde_en_quatre-vingts_jours.djvu/14 (révision 8064083) |
| `truth/ws-fr-lavoisier-p077.txt` | Antoine Lavoisier, Traité élémentaire de chimie, Cuchet, 1789; scan on Wikimedia Commons, proofread transcription by Wikisource contributors | https://fr.wikisource.org/wiki/Page:Lavoisier_-_Traité_élémentaire_de_chimie.djvu/77 (révision 7816970) |
| `truth/ws-fr-rdm-1870-t90-p722.txt` | Revue des Deux Mondes, 1870, tome 90; scan on Wikimedia Commons, proofread transcription by Wikisource contributors | https://fr.wikisource.org/wiki/Page:Revue_des_Deux_Mondes_-_1870_-_tome_90.djvu/722 (révision 12732371) |
| `truth/ws-fr-baudelaire-1861-p324.txt` | Charles Baudelaire, Les Fleurs du mal, Poulet-Malassis et de Broise, 1861; scan on Wikimedia Commons, proofread transcription by Wikisource contributors | https://fr.wikisource.org/wiki/Page:Baudelaire_-_Les_Fleurs_du_mal_1861.djvu/324 (révision 12972680) |
| `truth/ws-fr-poincare-meca-celeste-p034.txt` | Henri Poincaré, Les Méthodes nouvelles de la mécanique céleste, tome 1, Gauthier-Villars, 1892; scan on Wikimedia Commons, proofread transcription by Wikisource contributors | https://fr.wikisource.org/wiki/Page:Henri_Poincaré_-_Les_méthodes_nouvelles_de_la_mécanique_céleste,_Tome_1,_1892.djvu/34 (révision 13162901) |
| `truth/ws-fr-hoff-chimie-physique-p008.txt` | Jacobus Henricus van 't Hoff, La Chimie physique et ses applications, Hermann, 1903; scan on Wikimedia Commons, proofread transcription by Wikisource contributors | https://fr.wikisource.org/wiki/Page:Hoff_-_La_Chimie_physique_et_ses_applications.djvu/8 (révision 11829307) |
| `truth/ws-fr-sarthe-t1-p460.txt` | Julien Rémy Pesche, Dictionnaire topographique, historique et statistique de la Sarthe, tome 1, 1829; scan on Wikimedia Commons, proofread transcription by Wikisource contributors | https://fr.wikisource.org/wiki/Page:Dictionnaire_topographique,_historique_et_statistique_de_la_Sarthe,_Tome_I_-_Julien_Remy_Pesche.djvu/460 (révision 7368421) |
| `truth/ws-en-eb1911-v01-p100.txt` | Encyclopædia Britannica, 11th edition, volume 1, 1911; scan on Wikimedia Commons, proofread transcription by Wikisource contributors | https://en.wikisource.org/wiki/Page:EB1911_-_Volume_01.djvu/100 (révision 16087023) |
| `truth/ws-en-eb1911-v01-p945.txt` | Encyclopædia Britannica, 11th edition, volume 1, 1911; scan on Wikimedia Commons, proofread transcription by Wikisource contributors | https://en.wikisource.org/wiki/Page:EB1911_-_Volume_01.djvu/945 (révision 14207477) |
| `truth/ws-en-origin-1859-p144.txt` | Charles Darwin, On the Origin of Species, John Murray, 1859; scan on Wikimedia Commons, proofread transcription by Wikisource contributors | https://en.wikisource.org/wiki/Page:Origin_of_Species_1859_facsimile.djvu/144 (révision 7963463) |
| `truth/ws-en-psm-v01-p071.txt` | Popular Science Monthly, volume 1, 1872; scan on Wikimedia Commons, proofread transcription by Wikisource contributors | https://en.wikisource.org/wiki/Page:Popular_Science_Monthly_Volume_1.djvu/71 (révision 8028684) |
| `truth/ws-en-leaves-of-grass-1855-p019.txt` | Walt Whitman, Leaves of Grass, 1855; scan on Wikimedia Commons, proofread transcription by Wikisource contributors | https://en.wikisource.org/wiki/Page:Leaves_of_Grass_(1855).djvu/19 (révision 15815996) |
| `truth/ws-en-calculus-made-easy-p029.txt` | Silvanus P. Thompson, Calculus Made Easy, Macmillan, 1914; scan on Wikimedia Commons, proofread transcription by Wikisource contributors | https://en.wikisource.org/wiki/Page:Calculus_Made_Easy.pdf/29 (révision 13070598) |
| `truth/ws-en-granville-calculus-p053.txt` | William Anthony Granville, Elements of the Differential and Integral Calculus (revised), Ginn, 1911; scan on Wikimedia Commons, proofread transcription by Wikisource contributors | https://en.wikisource.org/wiki/Page:Elements_of_the_Differential_and_Integral_Calculus_-_Granville_-_Revised.djvu/53 (révision 14244721) |
| `truth/ws-en-federalist-dawson-p197.txt` | The Federalist, ed. Henry B. Dawson, Scribner, 1863; scan on Wikimedia Commons, proofread transcription by Wikisource contributors | https://en.wikisource.org/wiki/Page:Federalist,_Dawson_edition,_1863.djvu/197 (révision 7760069) |
| `truth/ws-en-wealth-of-nations-v1-p015.txt` | Adam Smith, The Wealth of Nations, volume 1; scan on Wikimedia Commons, proofread transcription by Wikisource contributors | https://en.wikisource.org/wiki/Page:The_wealth_of_nations,_volume_1.djvu/15 (révision 14650943) |
| `truth/ws-en-hr-rep-94-1476-errata-p001.txt` | U.S. House of Representatives, H.R. Rep. No. 94-1476 (1976), errata, page 1; scan on Wikimedia Commons, proofread transcription by Wikisource contributors | https://en.wikisource.org/wiki/Page:H.R._Rep._No._94-1476_(1976)_Errata_Page_001.djvu (révision 12926692) |
