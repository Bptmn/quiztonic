# Rejeu du vérifieur, suite `bench-v1`

- Date : 2026-12-07
- Modèle : `openai/gpt-oss-120b`
- Raisonnement : défaut du modèle
- Sources : `2026-12-07_dev-hard-single_47c6db2c_nojudge`
- Preuves : 3 passages par option
- Fidélité jugée sur : les passages cités
- Éléments : questions livrées et refusées
- Éléments rejoués : 40 / 40
- Erreurs : 0
- Sorties invalides du vérifieur : 0
- Accord avec la référence : 42.5 %
- Rejets critiques manqués : 23
- Rejets en plus : 0
- Coût total : 0.025354 $
- Coût par vérification : 0.000543 $
- Tokens d'entrée par appel : 2544
- Tokens de sortie par appel : 1362
- Latence de l'appel p50 / p95 : 6.5 s / 13.7 s (délai par appel : 60 s)
- Plafond : 0.0350 $ (non atteint)

## Rejets de référence par motif

| Motif | Rejets de référence | Rattrapés |
|---|---|---|
| `faithfulness` | 40 | 17 |

## Défauts plantés

Le taux de détection de `wrong_passage` est une borne basse : le passage voisin peut encore étayer la réponse (les passages se recouvrent de 150 caractères et seuls les extraits sont exclus, pas les paraphrases) et les preuves que le vérifieur récupère dans tout le document peuvent contenir le passage d'origine.

| Défaut | Éléments | Détectés | Détectés avec le motif attendu |
|---|---|---|---|
| `wrong_passage` | 40 | 17 | 0 |

Distance moyenne du passage voisin pour `wrong_passage` : 1.04 passage(s).

## Rejets critiques manqués

| Source | Document | Motifs de référence | Énoncé |
|---|---|---|---|
| `2026-12-07_dev-hard-single_47c6db2c_nojudge` | `mdn-fr-redirections` | `faithfulness` | Une réponse à une requête POST envoyée à l'adresse A contient à la fois un en-tête HTTP 308 pointant vers l'adresse B e… |
| `2026-12-07_dev-hard-single_47c6db2c_nojudge` | `fiction-en-halvren-tide-clock` | `faithfulness` | A tide clock is installed at a harbour on a lake joined to the sea by a long canal, and its float is connected to that … |
| `2026-12-07_dev-hard-single_47c6db2c_nojudge` | `halshs-fr-sociologie-recherche` | `faithfulness` | Pendant la phase d'enquête, un chercheur constate que les données qu'il recueille ne correspondent pas à celles qu'il a… |
| `2026-12-07_dev-hard-single_47c6db2c_nojudge` | `fiction-fr-archipel-kerstal` | `faithfulness` | Pourquoi la récolte de verrine a-t-elle été interdite pendant onze ans dans les lagunes à l'ouest de Mirande, après la … |
| `2026-12-07_dev-hard-single_47c6db2c_nojudge` | `mini-en-vaccines` | `faithfulness` | A man with a severely weakened immune system needs protection against a disease for which vaccines exist. Which vaccine… |
| `2026-12-07_dev-hard-single_47c6db2c_nojudge` | `halshs-fr-sociologie-recherche` | `faithfulness` | Une chercheuse prévoit de constituer son corpus par des entretiens, mais constate qu'une partie des personnes visées ne… |
| `2026-12-07_dev-hard-single_47c6db2c_nojudge` | `dinum-fr-guide-ia-agents` | `faithfulness` | Une administration prépare deux documents : une documentation d'exploitation d'un outil interne, rédigée avec l'aide d'… |
| `2026-12-07_dev-hard-single_47c6db2c_nojudge` | `hal-fr-pensee-economique` | `faithfulness` | Quelle affirmation associe correctement une thèse sur l'origine de la richesse à l'école de pensée ou à la politique qu… |
| `2026-12-07_dev-hard-single_47c6db2c_nojudge` | `long-en-ball-great-astronomers` | `faithfulness` | Once Copernicus concluded that the stars and other celestial bodies must all be vast objects, why did he reject the ide… |
| `2026-12-07_dev-hard-single_47c6db2c_nojudge` | `anssi-fr-cybersecurite-startups` | `faithfulness` | Une start-up prépare une levée de fonds et doit transmettre ses projections financières et des éléments techniques à un… |
| `2026-12-07_dev-hard-single_47c6db2c_nojudge` | `hal-fr-magnetostatique` | `faithfulness` | Un fil infini est parcouru par un courant d'intensité I, et le champ magnétique qu'il crée forme des cercles concentriq… |
| `2026-12-07_dev-hard-single_47c6db2c_nojudge` | `anssi-fr-cybersecurite-startups` | `faithfulness` | Pourquoi la cybersécurité représente-t-elle un enjeu majeur pour une start-up qui se lance, au regard des cybermenaces … |
| `2026-12-07_dev-hard-single_47c6db2c_nojudge` | `anssi-fr-cybersecurite-startups` | `faithfulness` | Une start-up éditrice d'un logiciel veut permettre à des personnes extérieures de lui signaler des problèmes de sécurit… |
| `2026-12-07_dev-hard-single_47c6db2c_nojudge` | `zenodo-en-metadata-guide` | `faithfulness` | A team flies a UAV survey and must record the capture time and GPS location of every image accurately, because these de… |
| `2026-12-07_dev-hard-single_47c6db2c_nojudge` | `long-en-ball-great-astronomers` | `faithfulness` | Galileo's instrument revealed about ten times more stars than the unaided eye could detect, and earlier it had made dis… |
| `2026-12-07_dev-hard-single_47c6db2c_nojudge` | `mini-fr-photosynthese` | `faithfulness` | Pourquoi la combustion du charbon ou du gaz naturel fait-elle augmenter le dioxyde de carbone de l'air plus nettement q… |
| `2026-12-07_dev-hard-single_47c6db2c_nojudge` | `fiction-fr-archipel-kerstal` | `faithfulness` | Pourquoi la production de verre de brume de Mirande n'a-t-elle jamais retrouvé son niveau après la digue de 1888 ? |
| `2026-12-07_dev-hard-single_47c6db2c_nojudge` | `mini-en-plate-tectonics` | `faithfulness` | Seafloor on either side of the Mid-Atlantic Ridge forms as magma fills a widening gap between separating plates. What i… |
| `2026-12-07_dev-hard-single_47c6db2c_nojudge` | `mdn-fr-redirections` | `faithfulness` | Un formulaire envoyé en POST vers une adresse définitivement déplacée doit être renvoyé avec son corps vers la nouvelle… |
| `2026-12-07_dev-hard-single_47c6db2c_nojudge` | `long-en-ball-great-astronomers` | `faithfulness` | Tycho's early calculations of planetary positions had shown him something about published astronomical tables. What did… |
| `2026-12-07_dev-hard-single_47c6db2c_nojudge` | `mini-en-plate-tectonics` | `faithfulness` | A coastal region lies where a tectonic plate is pushed under its neighbouring plate. Combining what is known about plat… |
| `2026-12-07_dev-hard-single_47c6db2c_nojudge` | `mini-en-vaccines` | `faithfulness` | Why does a live weakened vaccine against a slowly changing virus protect for decades without yearly updates, unlike the… |
| `2026-12-07_dev-hard-single_47c6db2c_nojudge` | `mini-fr-revolution-francaise` | `faithfulness` | Quels facteurs se combinent pour expliquer la prise de la Bastille le 14 juillet 1789 ? |
