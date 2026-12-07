# Licences of benchmark v1

This file covers every data file of `evals/datasets/bench-v1/`, committed or downloaded, and the archive of the `bench-v1` release that holds the downloads. The code that reads or produces them (`evals/bench/`, `evals/corpus/`) follows the repository's licence.

## Policy of this version

The repository's policy (`AGENTS.md`, "Eval and test documents"), decided by the maintainer on 2026-12-03: it widens the original rule (CC0, CC BY, public domain) to the Licence Ouverte 1.0 and 2.0 and to CC BY-SA for data files. The files outside the original rule are here `mdn-fr-redirections`, `hal-fr-financement-organisations`, `datagouv-fr-si-vaccin`, `datagouv-fr-programme-maternelle` and the OCR transcriptions.

- **Accepted:** CC0, public domain, CC BY, Etalab's Licence Ouverte 1.0 and 2.0 (attribution only, commercial reuse allowed, version 2.0 declares itself compatible with CC BY 4.0), and CC BY-SA for data files only.
- **Refused:** NC (no commercial use) and ND (no derivatives) clauses, GPL, AGPL, an unknown licence or a mere "permission to distribute" without a licence.
- **CC BY-SA.** Share-alike applies to adaptations of the work: a file derived from a BY-SA text stays BY-SA. It does not extend to the code that reads it, nor to the collection that places it beside other works. In this benchmark, it concerns only `mdn-fr-redirections` and the verifier questions and labels drawn from it, the OCR transcriptions and, since 1.1.0, the Belebele sample.
- **Attribution.** Each line below gives the author, the title, the source and the modifications, after the TASL model (*Title, Author, Source, License*) recommended by Creative Commons. The manifest repeats the licence and attribution of each document.

## Original texts (CC0 1.0)

Written for QuizTonic and dedicated to the public domain. The PDF, DOCX, PPTX, HTML and scans produced from them are also under CC0.

| Document | Attribution | Licence | Source | Modifications |
|---|---|---|---|---|
| `mini-fr-revolution-francaise` | Original text written for QuizTonic | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | — | none |
| `mini-en-plate-tectonics` | Original text written for QuizTonic | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | — | none |
| `mini-fr-photosynthese` | Original text written for QuizTonic (PDF made by evals/datasets/mini/make_pdfs.py) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | — | generated format variants (same text) |
| `mini-en-vaccines` | Original text written for QuizTonic (PDF made by evals/datasets/mini/make_pdfs.py) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | — | none |
| `fiction-fr-archipel-kerstal` | Original text written for QuizTonic, invented facts | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | — | generated format variants (same text) |
| `fiction-en-halvren-tide-clock` | Original text written for QuizTonic, invented facts | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | — | generated format variants (same text) |
| `fiction-fr-glaciers-valdessie` | Original text written for QuizTonic, invented institutions and facts | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | — | generated format variants (same text) |

## Works under a free licence or in the public domain

| Document | Attribution | Licence | Source | Modifications |
|---|---|---|---|---|
| `long-fr-maspero-egyptologie` | Gaston Maspero (1846-1916), "Les études égyptologiques", 1915; text of Project Gutenberg eBook #10768, Gutenberg header and licence removed | public domain | https://www.gutenberg.org/ebooks/10768 | Project Gutenberg header and licence removed, excerpt |
| `long-fr-thiers-revolution` | Adolphe Thiers (1797-1877), Histoire de la Révolution française; text of Project Gutenberg eBook #9945, header and licence removed; PDF made by evals/datasets/long/make_pdf.py | public domain | https://www.gutenberg.org/ebooks/9945 | Project Gutenberg header and licence removed, excerpt |
| `long-en-ball-great-astronomers` | Robert S. Ball (1840-1913), Great Astronomers, 1895; Project Gutenberg eBook #2298, header and licence removed | public domain | https://www.gutenberg.org/ebooks/2298 | Project Gutenberg header and licence removed, excerpt |
| `hal-fr-magnetostatique` | Najim Mansour, "Électricité - Magnétostatique", course, HAL hal-05200748 version 2 | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | https://hal.science/hal-05200748v2 | none |
| `hal-fr-pensee-economique` | Antoine Gentier, "Histoire de la pensée économique I", course, HAL hal-05090464 version 1 | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | https://hal.science/hal-05090464v1 | none |
| `mdn-fr-redirections` | MDN contributors, "Redirections en HTTP", MDN Web Docs, mdn/translated-content at commit 5943c1e9 | [CC BY-SA 2.5](https://creativecommons.org/licenses/by-sa/2.5/) | https://github.com/mdn/translated-content/blob/5943c1e9259159edd8f787a918a46ce98246ff4e/files/fr/web/http/guides/redirections/index.md | none (source file as is) |
| `zenodo-en-metadata-guide` | Boße, Rey-Mazón, Sennhenn, Vedder, Schneider, "Metadata Guide for agrosystem science", 2025, Zenodo record 17640538 | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | https://zenodo.org/records/17640538 | none |
| `halshs-fr-sociologie-recherche` | Saïd Belguidoum, "Les grandes étapes de la recherche en Sociologie", course material, HAL halshs-05850716 version 1 | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | https://shs.hal.science/halshs-05850716v1 | none |
| `hal-fr-droit-notarial` | Ulrich Bite'E Ella, "Cours de droit notarial", course, HAL hal-05694870 version 1 | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | https://hal.science/hal-05694870v1 | none |
| `dumas-fr-grossesse-troubles` | Marine Douvillé, "Prise en charge thérapeutique et nutritionnelle des troubles digestifs et veineux chez la femme enceinte", professional doctoral thesis in pharmacy, DUMAS dumas-05650811 version 1 | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | https://dumas.ccsd.cnrs.fr/dumas-05650811v1 | none |
| `hal-fr-cinetique-chimique` | Pierre Lidon, "Cours de cinétique chimique, L2 Chimie", HAL hal-05645869 version 1 | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | https://hal.science/hal-05645869v1 | none |
| `hal-fr-financement-organisations` | Sahar Ayadi, "Cours : financement des organisations", HAL hal-05775452 version 1 | [Licence Ouverte 2.0](https://www.etalab.gouv.fr/licence-ouverte-open-licence/) | https://hal.science/hal-05775452v1 | none |
| `halshs-fr-belle-epoque` | Dominique Lejeune, "La Belle Époque", course, HAL halshs-03159909 version 1 | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | https://shs.hal.science/halshs-03159909v1 | none |
| `hal-fr-graphes-connaissances` | François-Xavier Sennesal and Sophie Aubin, "Introduction aux graphes de connaissances", HAL hal-05712367 version 1 | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | https://hal.inrae.fr/hal-05712367v1 | none |
| `hal-fr-optimisation` | Paul Malisani, "Optimisation non-linéaire, calcul des variations et commande optimale", HAL hal-05064903 version 2 | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | https://hal.science/hal-05064903v2 | none |
| `dumas-fr-lambert-memoire` | Amélie Lambert, "Mémoire de travail et apprentissage multimédia", master's thesis, DUMAS dumas-05728333 version 1 | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | https://dumas.ccsd.cnrs.fr/dumas-05728333v1 | none |
| `hal-fr-taln-amr` | Checchin, Jacques, Guille, "Un décodeur pour l'analyse sémantique AMR en français", TALN 2026, HAL hal-05708374 version 1 | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | https://hal.science/hal-05708374v1 | none |
| `datagouv-fr-si-vaccin` | Ministère des Solidarités et de la Santé, "SI Vaccin Covid : description des données", v0.3, 2021, data.gouv.fr | [Licence Ouverte 2.0](https://www.etalab.gouv.fr/licence-ouverte-open-licence/) | https://www.data.gouv.fr/fr/datasets/lieux-de-vaccination-contre-la-covid-19/ | none |
| `datagouv-fr-programme-maternelle` | Ministère de l'Éducation nationale, "Programme d'enseignement de l'école maternelle", Bulletin officiel spécial no. 2 of 26 March 2015, data.gouv.fr | [Licence Ouverte 1.0](https://www.etalab.gouv.fr/wp-content/uploads/2014/05/Licence_Ouverte.pdf) | https://www.data.gouv.fr/fr/datasets/programme-denseignement-de-lecole-maternelle/ | none |
| `zenodo-en-model-cards` | Leyla Jael Castro, "Tutorial: Introduction to ML model cards", 2025, Zenodo record 17062307 | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | https://zenodo.org/records/17062307 | none |
| `acl-en-bert` | Devlin, Chang, Lee, Toutanova, "BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding", NAACL-HLT 2019, ACL Anthology N19-1423 | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | https://aclanthology.org/N19-1423/ | none |
| `nist-en-sp1270` | Schwartz, Vassilev, Greene, Perine, Burt, Hall, "Towards a Standard for Identifying and Managing Bias in Artificial Intelligence", NIST Special Publication 1270, 2022 (a work of the United States government) | public domain | https://doi.org/10.6028/NIST.SP.1270 | none |
| `anssi-fr-cybersecurite-startups` | ANSSI, with the Mission French Tech, "Guide de cybersécurité à l'usage des start-up du numérique", version 1.0, February 2026 (licence stated on p. 40) | [Licence Ouverte 2.0](https://www.etalab.gouv.fr/licence-ouverte-open-licence/) | https://messervices.cyber.gouv.fr/documents-guides/guide_cybersecurite_start-up_numerique_FR_v1.pdf | none |
| `dinum-fr-guide-ia-agents` | Direction interministérielle du numérique (DINUM), with the DITP and the DGAFP, "Guide d'usage de l'IA pour les agents publics de l'État", accessible version, 2026 (licence of the numerique.gouv.fr site, legal notice) | [Licence Ouverte 2.0](https://www.etalab.gouv.fr/licence-ouverte-open-licence/) | https://www.numerique.gouv.fr/offre-accompagnement/guide-usage-intelligence-artificielle/ | none |
| `ec-fr-etat-union-2026` | European Commission, "Discours sur l'état de l'Union 2026 de la présidente von der Leyen", Strasbourg, 16 September 2026, SPEECH/26/1868, French version (the Commission's legal notice: EU content under CC BY 4.0) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | https://ec.europa.eu/commission/presscorner/detail/fr/speech_26_1868 | none |
| `insee-fr-micro-entrepreneurs` | Damien Richet (Insee), "Micro-entrepreneurs immatriculés en 2018 : profils et destins divers sous un régime peu rémunérateur et peu pérenne", Insee Première no. 2118, 15 July 2026 (licence of the insee.fr site, publications included) | [Licence Ouverte 2.0](https://www.etalab.gouv.fr/licence-ouverte-open-licence/) | https://www.insee.fr/fr/statistiques/9022618 | HTML page converted to Markdown on 2026-12-03: menus, table of contents and charts removed, tables kept |

The Project Gutenberg texts are public-domain works. The Project Gutenberg headers and licence were removed, as its licence allows (§1.C) for a copy that does not carry its trademark. The NIST report is a work of the United States government, not subject to copyright in the United States.

The HAL and DUMAS PDFs carry the archive's cover page, kept as is. Their licence is the one the author chose at deposit, read on the record of the version cited.

## Verifier component (since 1.1.0)

`components/verifier/items-*.jsonl` holds questions written by QuizTonic, and `components/verifier/labels-*.json` the labels that models gave them, with their rationales. Both quote short passages of the benchmark documents. Each question carries the id of its document (`document`), whose licence and attribution are given above: these passages keep the licence and attribution of their source. A question or a label drawn from `mdn-fr-redirections` stays under CC BY-SA 2.5.

## Belebele component (CC BY-SA 4.0, since 1.1.0)

`components/belebele/items.jsonl` is a 200-line sample (100 questions, in French and in English) of the Belebele evaluation set: Lucas Bandarkar, Davis Liang, Benjamin Muller, Mikel Artetxe, Satya Narayan Shukla, Donald Husa, Naman Goyal, Abhinandan Krishnan, Luke Zettlemoyer and Madian Khabsa, "The Belebele Benchmark: a Parallel Reading Comprehension Dataset in 122 Language Variants", *Proceedings of the 62nd Annual Meeting of the Association for Computational Linguistics* (ACL 2024). The passages come from FLORES-200 (Meta), under the same licence.

| | |
|---|---|
| Licence | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) (evaluation set; Belebele's training set, under other licences including CC BY-NC, is not used) |
| Source | `facebook/belebele` on Hugging Face, revision `c8e56b6fb6e58e7000e648ffb8828375ac7c059b`, files `data/fra_Latn.jsonl` (SHA-256 `11c3cd50…2060`) and `data/eng_Latn.jsonl` (SHA-256 `15af884c…4a31`), full digests in `evals/bench/belebele.py` |
| Modifications | draw of 100 questions present in both languages, one per passage (seed 0, `quiztonic bench belebele-sample`); fields renamed; key moved from 1-4 to 0-3; texts unchanged |

This derived file stays under CC BY-SA 4.0, with the attribution above. The code that reads it is not concerned.

## OCR component (CC BY-SA 4.0 and public domain)

The images (`downloads/ocr/*.jpeg`) are scans of public-domain printed books, published on Wikimedia Commons. The files `components/ocr/truth/*.txt` are the proofread and validated transcriptions from Wikisource, by the Wikisource contributors, under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). They were modified: converted to plain text, without footnote markers, with normalized spaces. Any copy or modification of these transcriptions keeps the CC BY-SA 4.0 licence and the attribution below.

| File | Printed work | Source page |
|---|---|---|
| `truth/ws-fr-encyclopedie-t1-p097.txt` | Diderot and d'Alembert (eds.), Encyclopédie, volume 1, Briasson, 1751; scan on Wikimedia Commons, proofread transcription by Wikisource contributors | https://fr.wikisource.org/wiki/Page:Diderot_-_Encyclopedie_1ere_edition_tome_1.djvu/97 (revision 15993727) |
| `truth/ws-fr-encyclopedie-t1-p007.txt` | Diderot and d'Alembert (eds.), Encyclopédie, volume 1 (Discours préliminaire), Briasson, 1751; scan on Wikimedia Commons, proofread transcription by Wikisource contributors | https://fr.wikisource.org/wiki/Page:Diderot_-_Encyclopedie_1ere_edition_tome_1.djvu/7 (revision 11680820) |
| `truth/ws-fr-verne-tdm-p014.txt` | Jules Verne, Le Tour du monde en quatre-vingts jours, Hetzel, 1873; scan on Wikimedia Commons, proofread transcription by Wikisource contributors | https://fr.wikisource.org/wiki/Page:Verne_-_Le_Tour_du_monde_en_quatre-vingts_jours.djvu/14 (revision 8064083) |
| `truth/ws-fr-lavoisier-p077.txt` | Antoine Lavoisier, Traité élémentaire de chimie, Cuchet, 1789; scan on Wikimedia Commons, proofread transcription by Wikisource contributors | https://fr.wikisource.org/wiki/Page:Lavoisier_-_Traité_élémentaire_de_chimie.djvu/77 (revision 7816970) |
| `truth/ws-fr-rdm-1870-t90-p722.txt` | Revue des Deux Mondes, 1870, volume 90; scan on Wikimedia Commons, proofread transcription by Wikisource contributors | https://fr.wikisource.org/wiki/Page:Revue_des_Deux_Mondes_-_1870_-_tome_90.djvu/722 (revision 12732371) |
| `truth/ws-fr-baudelaire-1861-p324.txt` | Charles Baudelaire, Les Fleurs du mal, Poulet-Malassis and de Broise, 1861; scan on Wikimedia Commons, proofread transcription by Wikisource contributors | https://fr.wikisource.org/wiki/Page:Baudelaire_-_Les_Fleurs_du_mal_1861.djvu/324 (revision 12972680) |
| `truth/ws-fr-poincare-meca-celeste-p034.txt` | Henri Poincaré, Les Méthodes nouvelles de la mécanique céleste, volume 1, Gauthier-Villars, 1892; scan on Wikimedia Commons, proofread transcription by Wikisource contributors | https://fr.wikisource.org/wiki/Page:Henri_Poincaré_-_Les_méthodes_nouvelles_de_la_mécanique_céleste,_Tome_1,_1892.djvu/34 (revision 13162901) |
| `truth/ws-fr-hoff-chimie-physique-p008.txt` | Jacobus Henricus van 't Hoff, La Chimie physique et ses applications, Hermann, 1903; scan on Wikimedia Commons, proofread transcription by Wikisource contributors | https://fr.wikisource.org/wiki/Page:Hoff_-_La_Chimie_physique_et_ses_applications.djvu/8 (revision 11829307) |
| `truth/ws-fr-sarthe-t1-p460.txt` | Julien Rémy Pesche, Dictionnaire topographique, historique et statistique de la Sarthe, volume 1, 1829; scan on Wikimedia Commons, proofread transcription by Wikisource contributors | https://fr.wikisource.org/wiki/Page:Dictionnaire_topographique,_historique_et_statistique_de_la_Sarthe,_Tome_I_-_Julien_Remy_Pesche.djvu/460 (revision 7368421) |
| `truth/ws-en-eb1911-v01-p100.txt` | Encyclopædia Britannica, 11th edition, volume 1, 1911; scan on Wikimedia Commons, proofread transcription by Wikisource contributors | https://en.wikisource.org/wiki/Page:EB1911_-_Volume_01.djvu/100 (revision 16087023) |
| `truth/ws-en-eb1911-v01-p945.txt` | Encyclopædia Britannica, 11th edition, volume 1, 1911; scan on Wikimedia Commons, proofread transcription by Wikisource contributors | https://en.wikisource.org/wiki/Page:EB1911_-_Volume_01.djvu/945 (revision 14207477) |
| `truth/ws-en-origin-1859-p144.txt` | Charles Darwin, On the Origin of Species, John Murray, 1859; scan on Wikimedia Commons, proofread transcription by Wikisource contributors | https://en.wikisource.org/wiki/Page:Origin_of_Species_1859_facsimile.djvu/144 (revision 7963463) |
| `truth/ws-en-psm-v01-p071.txt` | Popular Science Monthly, volume 1, 1872; scan on Wikimedia Commons, proofread transcription by Wikisource contributors | https://en.wikisource.org/wiki/Page:Popular_Science_Monthly_Volume_1.djvu/71 (revision 8028684) |
| `truth/ws-en-leaves-of-grass-1855-p019.txt` | Walt Whitman, Leaves of Grass, 1855; scan on Wikimedia Commons, proofread transcription by Wikisource contributors | https://en.wikisource.org/wiki/Page:Leaves_of_Grass_(1855).djvu/19 (revision 15815996) |
| `truth/ws-en-calculus-made-easy-p029.txt` | Silvanus P. Thompson, Calculus Made Easy, Macmillan, 1914; scan on Wikimedia Commons, proofread transcription by Wikisource contributors | https://en.wikisource.org/wiki/Page:Calculus_Made_Easy.pdf/29 (revision 13070598) |
| `truth/ws-en-granville-calculus-p053.txt` | William Anthony Granville, Elements of the Differential and Integral Calculus (revised), Ginn, 1911; scan on Wikimedia Commons, proofread transcription by Wikisource contributors | https://en.wikisource.org/wiki/Page:Elements_of_the_Differential_and_Integral_Calculus_-_Granville_-_Revised.djvu/53 (revision 14244721) |
| `truth/ws-en-federalist-dawson-p197.txt` | The Federalist, ed. Henry B. Dawson, Scribner, 1863; scan on Wikimedia Commons, proofread transcription by Wikisource contributors | https://en.wikisource.org/wiki/Page:Federalist,_Dawson_edition,_1863.djvu/197 (revision 7760069) |
| `truth/ws-en-wealth-of-nations-v1-p015.txt` | Adam Smith, The Wealth of Nations, volume 1; scan on Wikimedia Commons, proofread transcription by Wikisource contributors | https://en.wikisource.org/wiki/Page:The_wealth_of_nations,_volume_1.djvu/15 (revision 14650943) |
| `truth/ws-en-hr-rep-94-1476-errata-p001.txt` | U.S. House of Representatives, H.R. Rep. No. 94-1476 (1976), errata, page 1; scan on Wikimedia Commons, proofread transcription by Wikisource contributors | https://en.wikisource.org/wiki/Page:H.R._Rep._No._94-1476_(1976)_Errata_Page_001.djvu (revision 12926692) |
