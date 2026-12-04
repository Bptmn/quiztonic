# Les listes en Python

*Texte original rédigé pour le corpus de test de QuizTonic, mis à disposition sous licence CC0.*

Une liste est une collection ordonnée et modifiable d'éléments. C'est la structure de données la plus utilisée en Python : elle sert à garder des mesures, des noms, des lignes d'un fichier ou les résultats d'un calcul.

## Créer une liste

On écrit une liste entre crochets, en séparant les éléments par des virgules. Une liste peut être vide, et ses éléments peuvent être de types différents, même si l'usage recommande de ne mélanger les types que lorsque c'est utile.

```python
notes = [12, 15.5, 9, 18]
prenoms = ["Amina", "Lucas", "Inès"]
vide = []
mixte = [3, "trois", 3.0]
```

La fonction `len()` renvoie le nombre d'éléments : `len(notes)` vaut 4. La fonction `list()` transforme un autre itérable en liste, par exemple `list("abc")` donne `['a', 'b', 'c']`.

## Accéder aux éléments

### Les indices

Chaque élément a un indice, qui commence à **0**. Le premier élément de `notes` est donc `notes[0]`, qui vaut 12. Les indices négatifs comptent depuis la fin : `notes[-1]` est le dernier élément, 18.

Demander un indice qui n'existe pas, comme `notes[10]`, lève une exception `IndexError`.

### Les tranches

Une tranche extrait une sous-liste avec la syntaxe `liste[début:fin]`. L'élément d'indice `fin` est exclu.

| Expression | Résultat | Explication |
|---|---|---|
| `notes[1:3]` | `[15.5, 9]` | indices 1 et 2 |
| `notes[:2]` | `[12, 15.5]` | depuis le début |
| `notes[2:]` | `[9, 18]` | jusqu'à la fin |
| `notes[::-1]` | `[18, 9, 15.5, 12]` | liste inversée |

## Modifier une liste

Une liste est **mutable** : on peut la modifier sans en créer une nouvelle. Les méthodes les plus courantes sont les suivantes :

1. `append(x)` ajoute `x` à la fin de la liste ;
2. `insert(i, x)` insère `x` à l'indice `i` ;
3. `remove(x)` retire la première occurrence de `x`, et lève `ValueError` si `x` est absent ;
4. `pop()` retire et renvoie le dernier élément, ou celui de l'indice donné ;
5. `sort()` trie la liste sur place, alors que la fonction `sorted()` renvoie une nouvelle liste triée.

```python
prenoms.append("Noé")        # ['Amina', 'Lucas', 'Inès', 'Noé']
prenoms.insert(0, "Zoé")     # Zoé passe en tête
dernier = prenoms.pop()      # dernier vaut 'Noé'
prenoms.sort()               # ordre alphabétique
```

> Attention : `sort()` renvoie `None`. Écrire `prenoms = prenoms.sort()` remplace donc la liste par `None`, une erreur fréquente chez les débutants.

## Parcourir une liste

La boucle `for` parcourt les éléments dans l'ordre. Pour obtenir l'indice en même temps que l'élément, on utilise `enumerate()`.

```python
for rang, prenom in enumerate(prenoms, start=1):
    print(rang, prenom)
```

### Les listes en compréhension

Une liste en compréhension construit une liste en une seule expression. Elle est souvent plus lisible qu'une boucle qui appelle `append()`.

```python
carres = [n * n for n in range(1, 6)]          # [1, 4, 9, 16, 25]
admis = [n for n in notes if n >= 10]           # [12, 15.5, 18]
```

## Copier une liste

L'affectation `b = a` ne copie pas la liste : `a` et `b` désignent alors le même objet, et modifier l'un modifie l'autre. Pour obtenir une copie indépendante, on écrit `a.copy()`, `list(a)` ou `a[:]`. Ces trois écritures font une copie **superficielle** : si la liste contient d'autres listes, celles-ci restent partagées, et il faut alors `copy.deepcopy()`.

| Écriture | Nouvel objet ? | Sous-listes partagées ? |
|---|---|---|
| `b = a` | non | oui |
| `b = a.copy()` | oui | oui |
| `b = copy.deepcopy(a)` | oui | non |

## À retenir

- Les indices commencent à 0 et les indices négatifs partent de la fin.
- Une tranche exclut l'élément de l'indice de fin.
- `sort()` modifie la liste et renvoie `None` ; `sorted()` renvoie une nouvelle liste.
- `b = a` ne copie pas : il faut `copy()` ou `deepcopy()`.
