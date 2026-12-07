# Rejeu du vérifieur, suite `bench-v1`

- Date : 2026-12-07
- Modèle : `openai/gpt-oss-120b`
- Raisonnement : défaut du modèle
- Sources : `2026-12-07_dev-hard-single_47c6db2c_nojudge`
- Preuves : 3 passages par option
- Fidélité jugée sur : les citations seules
- Éléments : questions livrées et refusées
- Éléments rejoués : 40 / 40
- Erreurs : 0
- Sorties invalides du vérifieur : 0
- Accord avec la référence : 37.5 %
- Rejets critiques manqués : 25
- Rejets en plus : 0
- Coût total : 0.030181 $
- Coût par vérification : 0.000664 $
- Tokens d'entrée par appel : 2878
- Tokens de sortie par appel : 1563
- Latence de l'appel p50 / p95 : 6.9 s / 12.3 s (délai par appel : 60 s)
- Plafond : 0.0350 $ (non atteint)

## Rejets de référence par motif

| Motif | Rejets de référence | Rattrapés |
|---|---|---|
| `faithfulness` | 40 | 15 |

## Défauts plantés

Le taux de détection de `wrong_passage` est une borne basse : le passage voisin peut encore étayer la réponse (les passages se recouvrent de 150 caractères et seuls les extraits sont exclus, pas les paraphrases) et les preuves que le vérifieur récupère dans tout le document peuvent contenir le passage d'origine.

| Défaut | Éléments | Détectés | Détectés avec le motif attendu |
|---|---|---|---|
| `wrong_passage` | 40 | 15 | 2 |

Distance moyenne du passage voisin pour `wrong_passage` : 1.04 passage(s).

## Rejets critiques manqués

| Source | Document | Motifs de référence | Énoncé |
|---|---|---|---|
| `2026-12-07_dev-hard-single_47c6db2c_nojudge` | `long-en-ball-great-astronomers` | `faithfulness` | Roughly how many years separated the work of the astronomer who first established the precession of the equinoxes at Rh… |
| `2026-12-07_dev-hard-single_47c6db2c_nojudge` | `mdn-fr-redirections` | `faithfulness` | Une réponse à une requête POST envoyée à l'adresse A contient à la fois un en-tête HTTP 308 pointant vers l'adresse B e… |
| `2026-12-07_dev-hard-single_47c6db2c_nojudge` | `fiction-en-halvren-tide-clock` | `faithfulness` | A tide clock is installed at a harbour on a lake joined to the sea by a long canal, and its float is connected to that … |
| `2026-12-07_dev-hard-single_47c6db2c_nojudge` | `long-fr-maspero-egyptologie` | `faithfulness` | Quel rapprochement existe entre la thèse de Sottas de 1913 et les travaux d'Amélineau sur l'Égypte ancienne ? |
| `2026-12-07_dev-hard-single_47c6db2c_nojudge` | `long-fr-thiers-revolution` | `faithfulness` | Quel magistrat, appelé à succéder au chef de la municipalité mort peu avant, reçut le roi aux portes de Paris à son ret… |
| `2026-12-07_dev-hard-single_47c6db2c_nojudge` | `fiction-fr-archipel-kerstal` | `faithfulness` | Pourquoi la récolte de verrine a-t-elle été interdite pendant onze ans dans les lagunes à l'ouest de Mirande, après la … |
| `2026-12-07_dev-hard-single_47c6db2c_nojudge` | `long-fr-thiers-revolution` | `faithfulness` | Pourquoi la cour a-t-elle fait rejoindre les nobles aux deux autres ordres, alors qu'elle leur avait promis une réunion… |
| `2026-12-07_dev-hard-single_47c6db2c_nojudge` | `mini-en-vaccines` | `faithfulness` | A man with a severely weakened immune system needs protection against a disease for which vaccines exist. Which vaccine… |
| `2026-12-07_dev-hard-single_47c6db2c_nojudge` | `hal-fr-pensee-economique` | `faithfulness` | Quelle affirmation associe correctement une thèse sur l'origine de la richesse à l'école de pensée ou à la politique qu… |
| `2026-12-07_dev-hard-single_47c6db2c_nojudge` | `anssi-fr-cybersecurite-startups` | `faithfulness` | Quel profil de jeune entreprise technologique cumule le plus de fragilités face à une cyberattaque ? |
| `2026-12-07_dev-hard-single_47c6db2c_nojudge` | `anssi-fr-cybersecurite-startups` | `faithfulness` | Une start-up prépare une levée de fonds et doit transmettre ses projections financières et des éléments techniques à un… |
| `2026-12-07_dev-hard-single_47c6db2c_nojudge` | `anssi-fr-cybersecurite-startups` | `faithfulness` | Pourquoi la cybersécurité représente-t-elle un enjeu majeur pour une start-up qui se lance, au regard des cybermenaces … |
| `2026-12-07_dev-hard-single_47c6db2c_nojudge` | `hal-fr-pensee-economique` | `faithfulness` | Un étudiant doit préparer, pour l'épreuve, le débat né des conférences de Hayek en 1931 et de la Théorie générale de Ke… |
| `2026-12-07_dev-hard-single_47c6db2c_nojudge` | `anssi-fr-cybersecurite-startups` | `faithfulness` | Une start-up éditrice d'un logiciel veut permettre à des personnes extérieures de lui signaler des problèmes de sécurit… |
| `2026-12-07_dev-hard-single_47c6db2c_nojudge` | `zenodo-en-metadata-guide` | `faithfulness` | A team flies a UAV survey and must record the capture time and GPS location of every image accurately, because these de… |
| `2026-12-07_dev-hard-single_47c6db2c_nojudge` | `long-en-ball-great-astronomers` | `faithfulness` | Galileo's instrument revealed about ten times more stars than the unaided eye could detect, and earlier it had made dis… |
| `2026-12-07_dev-hard-single_47c6db2c_nojudge` | `mini-fr-photosynthese` | `faithfulness` | Pourquoi la combustion du charbon ou du gaz naturel fait-elle augmenter le dioxyde de carbone de l'air plus nettement q… |
| `2026-12-07_dev-hard-single_47c6db2c_nojudge` | `long-fr-thiers-revolution` | `faithfulness` | Une fois le vote par tête devenu inévitable, pourquoi l'assemblée a-t-elle choisi de ne pas obliger les députés qui se … |
| `2026-12-07_dev-hard-single_47c6db2c_nojudge` | `zenodo-en-metadata-guide` | `faithfulness` | A soil research archive records each depth layer of every soil profile (0-10 cm, 10-30 cm, 30-60 cm) as its own compone… |
| `2026-12-07_dev-hard-single_47c6db2c_nojudge` | `zenodo-en-metadata-guide` | `faithfulness` | A lab holds many audio recordings of bird calls, and the meaning of its database fields is written only inside the prog… |
| `2026-12-07_dev-hard-single_47c6db2c_nojudge` | `mini-en-plate-tectonics` | `faithfulness` | Seafloor on either side of the Mid-Atlantic Ridge forms as magma fills a widening gap between separating plates. What i… |
| `2026-12-07_dev-hard-single_47c6db2c_nojudge` | `long-en-ball-great-astronomers` | `faithfulness` | Tycho's early calculations of planetary positions had shown him something about published astronomical tables. What did… |
| `2026-12-07_dev-hard-single_47c6db2c_nojudge` | `mini-en-vaccines` | `faithfulness` | Why does a live weakened vaccine against a slowly changing virus protect for decades without yearly updates, unlike the… |
| `2026-12-07_dev-hard-single_47c6db2c_nojudge` | `fiction-fr-archipel-kerstal` | `faithfulness` | Un relevé indique 39 grammes de sel par litre dans une lagune de l'archipel où pousse la verrine. Quelle situation en r… |
| `2026-12-07_dev-hard-single_47c6db2c_nojudge` | `mini-fr-revolution-francaise` | `faithfulness` | Quels facteurs se combinent pour expliquer la prise de la Bastille le 14 juillet 1789 ? |
