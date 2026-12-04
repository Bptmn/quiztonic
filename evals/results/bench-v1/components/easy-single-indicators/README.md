# Les deux indicateurs de la définition de « facile » (2026-12-04)

> **État au 2026-12-04** : à jour. Mesure du §4.8 de [QUALITY_PHASE.md](../../../../../docs/research/QUALITY_PHASE.md). L'ancrage sépare les niveaux de difficulté et entre dans le rapport de chaque run. La réponse avec la phrase citée seule ne les sépare pas : elle reste une mesure à la demande des citations. Aucun des deux ne repère les défauts de la référence. La définition reste une proposition, à valider par Baptiste.

**La question.** La définition proposée de « facile » (QUALITY_PHASE §2.3) se termine par un test : un lecteur à qui l'on donne la seule phrase citée trouve la bonne réponse, et les mots de la bonne réponse figurent dans cette phrase. On a transformé ces deux moitiés en indicateurs automatiques, et on les a mesurés sur les questions déjà enregistrées :

- **l'ancrage**, gratuit : la part des mots porteurs de la bonne réponse qui figurent dans une de ses citations. Une question est **ancrée** quand c'est au moins la moitié, **entièrement ancrée** quand ce sont tous ;
- **la réponse avec la phrase seule**, quelques centimes : un petit modèle (gpt-oss-120b) reçoit l'énoncé, les options mélangées et les seules citations de la question, et doit trouver la bonne réponse.

Les runs mesurés sont les trois runs `easy-single` du jeu d'entraînement (`2026-12-04_dev-easy-single_f6d0da0a_nojudge_r1` et `_r2`, et le run du levier `_e8401df7_nojudge`). Le run de référence en profil mélangé (`2026-12-04_dev_f6d0da0a_nojudge-3`) sert de contraste. Les défauts viennent des trois références faites par des modèles : les 182 questions du run 1, l'échantillon de 90 questions du levier, et les 220 questions de la référence du vérifieur, refusées comprises. En tout, 16 défauts, dont 6 sur des questions faciles.

**La règle de décision**, fixée avant de calculer : pour chaque indicateur, on dit s'il

- **(a) sépare les faciles des moyennes** dans le run mélangé : au moins 15 points d'écart, et un test exact de Fisher sous 5 % ;
- **(b) repère les défauts de la référence** : parmi les questions qu'il signale, au moins deux fois plus de défauts que parmi les autres, avec le même test ;
- **(c) mérite d'entrer dans le rapport de run** : oui s'il remplit (a) ou (b) et qu'il est gratuit. Pour la phrase seule, il faut en plus un usage que l'ancrage ne couvre pas.

## Ce qu'elle dit

| | Ancrage | Phrase citée seule |
|---|---|---|
| Questions faciles des runs `easy-single` | 91 %, 91 % et 93 % ancrées | 99 % résolues (539 sur 542) |
| Run mélangé : faciles, moyennes, difficiles | 86 %, 68 %, 36 % | 92 %, 99 %, 97 % |
| (a) Sépare les faciles des moyennes | **oui** : +18 points, p = 0,025 | **non** : −7 points |
| (b) Repère les défauts | **non** : aucun des 6 défauts faciles n'est signalé | **non montré** : 1 défaut sur 16, p = 0,06 |
| (c) Dans le rapport de run | **oui**, gratuit | **non** : reste dans `answer-check`, à la demande |
| Coût | 0 € | 0,10 $ (0,09 €) pour 942 questions |

### L'ancrage mesure la difficulté, pas la justesse

- **Il range les niveaux dans l'ordre.** Dans le run mélangé, 86 % des faciles sont ancrées, 68 % des moyennes et 36 % des difficiles. L'écart se creuse si l'on exige tous les mots : 55 %, 15 % et 3 %. La référence du vérifieur, tirée d'un autre run, donne le même ordre : 92 %, 71 % et 47 %.
- **Il ne voit pas les défauts.** Les 6 questions faciles fausses de la référence sont toutes ancrées, 5 entièrement. Une question à deux bonnes réponses, ou dont une mauvaise réponse ne peut pas être écartée, reprend bien les mots de sa citation. Même les deux citations « qui ne prouvent pas » de la référence des faciles contiennent les mots de la bonne réponse. Le défaut tient au sens, pas aux mots.
- **Ce que signalent les 17 questions faciles non ancrées du run 1**, lues une par une par Claude (lecture indicative) :

| Cause | Questions | Exemple |
|---|---|---|
| **La réponse est hors de la citation** : la phrase citée dit le fait, mais nomme la réponse par un pronom ou s'arrête avant | 5 | « Qui a arrêté la députation… ? » cite « plus véhément que jamais, l'arrête », sans le nom de Mirabeau |
| **La bonne réponse reformule ou déduit** : la question est en fait moyenne | 7 | « le principe du moindre privilège », que la phrase citée décrit sans le nommer |
| **Un artefact du calcul** : prénoms ajoutés, symboles, bonne réponse qui reprend les mots de l'énoncé | 5 | « Pierre-Joseph Proudhon » quand la citation dit « Proudhon » |

Les deux premières causes, 12 questions sur 17, sont de vrais écarts à la définition. L'ancrage signale donc assez bien les questions qui ne sont pas « faciles » au sens proposé. Mais il n'en fait pas un contrôle : refuser ces questions écarterait environ 9 % des questions faciles, toutes justes selon la référence.

### La phrase seule vérifie la citation, pas le niveau

- **Les citations portent la réponse.** Sur les 108 questions faciles que le modèle ne devine pas sans le document, 107 se résolvent avec la seule citation. Le résultat rejoint la référence : 2 citations insuffisantes sur 182.
- **Mais c'est vrai à tous les niveaux.** Les moyennes (99 %) et les difficiles (97 %) se résolvent aussi avec leurs citations : c'est une propriété de toute bonne question, pas une marque des faciles. Les 4 échecs faciles du run mélangé sont des questions à plusieurs bonnes réponses, où il faut toutes les trouver.
- **Elle ne repère presque pas les défauts.** Sur 491 questions annotées, elle n'en signale que 2, dont un défaut. Une question ambiguë se résout avec sa citation, puisque la citation soutient la bonne réponse proposée.
- **Les 3 questions faciles à réponse unique qu'elle signale** ont toutes la réponse hors de la citation (« il se rendit en toute hâte… », « par le même encore », « le proclama commandant ») ; l'ancrage les signalait aussi.

## Ce que cela change pour la définition

Les deux moitiés du test ne jouent pas le même rôle :

- « **les mots de la bonne réponse figurent dans la phrase citée** » distingue le niveau facile. C'est l'ancrage, désormais dans le rapport de chaque run (`quality run`, section « Ancrage des bonnes réponses par difficulté ») ;
- « **la phrase citée suffit à répondre** » est vrai de toute bonne question. Il vérifie la citation, et reste disponible à la demande (`quiztonic answer-check --condition cited_sentence`, environ 0,0001 $ par question).

Le test de la définition peut rester tel quel. Ces mesures montrent seulement que son second critère ne distingue pas le niveau facile.

## Fichiers

| Fichier | Contenu |
|---|---|
| `anchoring.jsonl` | L'ancrage des 722 questions livrées des quatre runs, une ligne par question (gratuit) |
| `analyze-anchoring.txt` | La sortie de l'analyse de l'ancrage, contre les niveaux et contre la référence |
| `sentence/` | Le test de la phrase seule sur les quatre runs (`answer-check --condition cited_sentence`), 0,073 $ |
| `sentence-verifier-reference.json` | Le même test sur les 220 questions de la référence du vérifieur, refusées comprises, 0,027 $ |
| `analyze-sentence.txt` | La sortie de l'analyse de la phrase seule |

**Comment la refaire** : `PYTHONPATH=. uv run python docs/research/scripts/easy_indicators.py anchoring|reference|sentence …`, gratuit à partir de ces fichiers ; la docstring du script donne les arguments. Les deux tests payants se relancent avec `answer-check --condition cited_sentence` et `easy_indicators.py sentence-items`.

## Limites

- **Peu de défauts** : 16 dans les trois références, dont 6 sur des questions faciles. « Ne repère pas les défauts » veut dire qu'on ne l'a pas vu, pas qu'on a prouvé le contraire. Mais les 6 défauts faciles sont tous entièrement ancrés : un indicateur de mots ne peut pas les voir.
- **L'ancrage compte des mots**, coupés à leurs cinq premières lettres. Il ne voit pas un synonyme et compte comme absents des mots ajoutés sans changer le sens : 5 des 17 questions non ancrées du run 1 sont des artefacts de ce genre.
- **Le modèle de la phrase seule connaît le monde.** Une question qu'il devine sans document se résout aussi avec n'importe quelle citation. D'où la lecture sur les seules questions qu'il ne devine pas.
- **Une seule passe**, graine 0, et 4 appels en erreur sur 942, laissés de côté.
- **Le run mélangé ne compte que 51 questions faciles**, et l'écart de l'ancrage avec les moyennes (+18 points) dépasse de peu le seuil fixé (15 points). L'ordre des trois niveaux, retrouvé sur un autre run, est plus solide que la valeur de l'écart.
