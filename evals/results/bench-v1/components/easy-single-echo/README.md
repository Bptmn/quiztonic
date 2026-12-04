# L'écho entre l'énoncé et la bonne réponse explique-t-il la devinabilité ? (2026-12-04)

> **État au 2026-12-04** : à jour. Mesure du §4.7 de [QUALITY_PHASE.md](../../../../../docs/research/QUALITY_PHASE.md). Verdict : **non**. Aucun réglage n'a été essayé, comme prévu dans ce cas. Les causes ont été classées par deux lectures de Claude, sans vérification par une personne.

**La question.** Après le premier levier (§4.6), on soupçonnait que les questions sur les faits inventés se devinaient par un écho de sens : « blanche » appelle « cendre de lune ». On l'a mesuré sur les questions déjà enregistrées, sans run. Ce sont les questions livrées des trois runs `easy-single` du jeu d'entraînement : `2026-12-04_dev-easy-single_f6d0da0a_nojudge_r1` et `_r2`, et le run du levier `_e8401df7_nojudge`. On s'est concentré sur les deux documents aux faits inventés (`fiction-*`, 59 questions).

**La règle de décision**, fixée avant de calculer quoi que ce soit : l'écho explique une grande part de la devinabilité si, sur les questions des faits inventés et pour au moins un des deux signaux (proximité de sens par les vecteurs de mots du produit, ou mots partagés), les trois conditions suivantes sont vraies :

1. la bonne réponse est l'option la plus proche de l'énoncé nettement plus souvent que le hasard (borne basse de l'intervalle au-dessus de 25 %) ;
2. ces questions-là se devinent au moins 25 points plus souvent que les autres ;
3. l'écho rend compte d'au moins la moitié de la devinabilité au-dessus du hasard.

Sinon, on s'arrête là et on cherche ce qui l'explique.

## Ce qu'elle dit

**L'écho n'explique pas la devinabilité.** Aucune des trois conditions n'est remplie.

| Sur les 59 questions des faits inventés | Proximité de sens | Mots partagés |
|---|---|---|
| La bonne réponse est l'option la plus proche de l'énoncé | 11 sur 59 (19 %, moins que le hasard) | 1 sur 59 |
| Devinées quand elle l'est / quand elle ne l'est pas | 64 % / 52 % (écart dans le bruit) | 1 sur 1 / 53 % |
| Part de la devinabilité au-dessus du hasard expliquée par l'écho | 25 % | 4 % |
| Le modèle du test choisit l'option la plus proche de l'énoncé | 19 % des fois | 2 % |

- **La devinabilité n'est pas de la chance.** Avec un second ordre des options (`--seed 1`), 29 questions sur 58 sont devinées les deux fois. La chance seule en donnerait environ 4. Sur les petits textes de culture générale, 103 sur 106 ; sur les documents réels, 275 sur 370.
- **Pourquoi ces 29 questions se devinent.** Chaque question a été lue par deux Claude, chacun à l'aveugle de l'autre, qui ont classé l'indice qui a fait le travail. Ils sont d'accord sur 28 questions.

| Indice | Questions | Exemple |
|---|---|---|
| **Le monde réel** : la bonne réponse est la seule réaliste | 16 | une salinité proche de celle de l'eau de mer ; le cuivre qui verdit dans l'eau saumâtre ; une vieille horloge aujourd'hui au musée |
| **La forme des options** | 4 ou 5 | « cendre de lune » est la seule option qui soit une cendre ; la bonne réponse partage un élément avec chaque mauvaise réponse |
| **Un nom inventé qui a un sens** | 4 | une île minuscule nommée « Ténu » ; un alliage d'étain et de plomb nommé « pewterine » (*pewter*, l'étain) ; une première capitale nommée « Port-Hélice » |
| **Une question sur le document lui-même** | 3 | « L'archipel et ses habitants sont-ils réels ? » |
| **Aucun indice visible** | 1 ou 2 | |

- **Les questions qui ne se devinent jamais** demandent une valeur arbitraire du document, avec des mauvaises réponses aussi vraisemblables : une année parmi des années proches, un nombre parmi des nombres proches. Le même fait peut basculer. « En quelle année le Conseil classe-t-il les lagunes en réserve ? » n'est jamais devinée ; « Que décide le Conseil en 1964 ? » l'est toujours.
- **Un contrôle gratuit sur la proximité de sens viserait mal.** Refuser une bonne réponse nettement plus proche de l'énoncé que chaque mauvaise réponse toucherait 12 à 28 % des questions selon le seuil, mais seulement 1 ou 2 des 59 questions des faits inventés. Sur les documents réels, la bonne réponse est plus souvent la plus proche (42 %), et ces questions se devinent davantage (90 % contre 71 %). Mais c'est le savoir général qui parle : les vecteurs de mots rapprochent une question connue de sa réponse connue.
- **Deux indices de forme mineurs.**
  - Quand les options sont des nombres, la bonne réponse est au milieu des valeurs 32 fois sur 47 (68 %, contre 50 % au hasard), parce que les mauvaises réponses sont choisies autour d'elle. Le modèle du test ne s'en sert pas.
  - 6 questions sur 544 portent sur la licence ou le caractère fictif d'un document aux faits inventés, dont le texte contient cette mention.

## Ce qui expliquerait la devinabilité, et ce qu'on pourrait essayer

- **La cause principale est que les documents inventés suivent le monde réel.** La bonne réponse y est souvent la seule option réaliste. Le remède naturel serait des mauvaises réponses aussi réalistes. Mais il a déjà été demandé deux fois par la consigne, sans gain net : la règle « réponses rivales » (+7 points, [PROMPT_A.md](../../PROMPT_A.md)), puis le levier du §4.6.
- **Le levier qui viserait directement la mesure** : un test de devinabilité pendant la génération. Un petit modèle répond à chaque question facile sans le document, comme le test de réponse, pour environ 0,0001 € par question. S'il trouve la bonne réponse les deux fois, la question est réécrite avec ce retour.
  - Sur les faits inventés, il toucherait la moitié des questions. Sur les documents réels, les trois quarts, car c'est surtout le savoir général qui permet d'y deviner.
  - Il rejoint donc la décision produit reportée par Baptiste : des questions sur ce que seul le document dit.
  - Il demanderait un test rapide puis un run, environ 0,35 € en tout, et ajouterait du coût et du délai.

## Fichiers

| Fichier | Contenu |
|---|---|
| `similarities.jsonl` | Pour chacune des 544 questions, la proximité de sens entre l'énoncé et chaque option (`text-embedding-3-small`, le modèle du produit) et le nombre de mots partagés ; 0,0007 $ |
| `answer-seed1/` | Le test de réponse des trois runs avec un autre ordre des options (`quiztonic answer-check --seed 1`), 0,058 $ ; le premier ordre est dans les rapports `2026-12-04_answer_openai-gpt-oss-120b_44cf8c2e`, `_4da7f586` et `_8adff551` du dossier parent |
| `cues.jsonl` | Les 29 questions des faits inventés devinées les deux fois, avec l'indice retenu par chaque lecture (`cue`, `blind_cue`) |
| `analyze.txt` | La sortie de l'analyse |

**Comment la refaire**, gratuitement à partir de ces fichiers : `PYTHONPATH=. uv run python docs/research/scripts/echo_stats.py analyze evals/results/bench-v1/components/easy-single-echo/similarities.jsonl <les six rapports du test de réponse>`. La commande `similarities` recalcule le premier fichier pour une fraction de centime.

**Contrôle d'accès.** D'après son journal, le second lecteur n'a lu que sa consigne et les 29 questions, sans le document et sans les étiquettes de la première lecture, et n'a écrit que son fichier.

## Limites

- **Peu de questions** : 59 sur les faits inventés, dans deux documents seulement. Les conclusions de détail (les nombres au milieu, les noms qui ont un sens) restent indicatives.
- **Un seul modèle devine** (gpt-oss-120b, deux ordres des options). Un autre modèle pourrait se servir d'autres indices.
- **Le classement des indices** est fait par deux Claude, sans le document ni une personne. Il dit ce qui est plausible, pas ce que le modèle a réellement utilisé.
- **Les signaux d'écho sont simples** : des vecteurs de mots et des mots partagés. Un écho plus subtil, qu'un grand modèle perçoit, leur échappe ; mais le classement montre qu'il ne concerne que 4 questions sur 29.
