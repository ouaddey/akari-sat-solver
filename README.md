# Solveur Akari / Light Up par encodage SAT

Projet universitaire autour du jeu de logique **Akari**, aussi appelé **Light Up**. Le programme lit une grille, transforme les règles du jeu en clauses logiques au format CNF/DIMACS, puis utilise un solveur SAT de type WalkSAT pour chercher une solution.

Le dépôt contient aussi une interface graphique Tkinter et un générateur de grilles. Ces éléments sont conservés car ils faisaient partie du rendu, mais le cœur du projet reste l’encodage SAT et la résolution automatique.

## Objectif

L’objectif est de modéliser les contraintes du jeu Akari :

- chaque case blanche doit être éclairée ;
- deux ampoules ne doivent pas se voir sur une même ligne ou colonne sans mur entre elles ;
- les cases noires numérotées imposent un nombre exact d’ampoules adjacentes.

Ces contraintes sont converties en clauses CNF, puis résolues par le solveur implémenté dans le projet.

## Technologies utilisées

- Python 3.10 ou plus récent ;
- bibliothèques standard Python : `itertools`, `random`, `os`, `sys`, `argparse`, `tkinter` ;
- format CNF/DIMACS pour représenter les contraintes SAT ;
- Makefile pour regrouper les commandes courantes.

Aucune dépendance externe n’est nécessaire.

## Structure du projet

```text
.
├── src/
│   ├── projet_light_up.py      # Lecture des grilles et génération des clauses SAT
│   ├── sat_solveur.py          # Solveur WalkSAT
│   ├── cli.py                  # Exécution en ligne de commande
│   ├── lightup_gui.py          # Interface graphique Tkinter
│   └── generateur_grille.py    # Génération de grilles Akari
├── examples/
│   └── grilles/                # Grilles d’exemple
├── tests/
│   └── test_encoding.py        # Test de base de l’encodage
├── docs/                       # Ancienne documentation et supports de rendu
├── Makefile
├── .gitignore
└── README.md
```

## Compilation / vérification

Le projet est en Python : il n’y a donc pas de compilation C. La vérification équivalente consiste à compiler les fichiers Python en bytecode et à lancer les tests.

```bash
make check
make test
```

Sans Makefile :

```bash
python3 -m compileall src tests
python3 -m unittest discover -s tests
```

## Exécution

Version console :

```bash
python3 src/cli.py
```

Le programme demande ensuite le chemin d’une grille.

Interface graphique :

```bash
python3 src/lightup_gui.py
```

Générateur de grille :

```bash
python3 src/generateur_grille.py --difficulte tres_facile --sortie examples/grilles/gen_tres_facile.txt
```

## Exemple d’utilisation

```text
Entrez le nom du fichier grille : examples/grilles/01_tres_facile_5x5.txt
Fichier lightup.cnf créé !
=== SOLUTION ===
...
```

Le fichier `lightup.cnf` est généré à la racine du projet. Il est ignoré par Git car il s’agit d’une sortie de programme.

## Format des grilles

Chaque grille est un fichier texte. Les cases sont séparées par des espaces.

```text
2 . 3 . 2
. 4 . 4 .
3 . 4 . 3
```

Symboles utilisés :

- `.` : case blanche ;
- `#` : case noire ;
- `0`, `1`, `2`, `3`, `4` : case noire numérotée.

## Compétences mises en œuvre

- modélisation d’un problème de logique sous forme de contraintes SAT ;
- génération de clauses CNF/DIMACS ;
- implémentation d’un solveur WalkSAT simple ;
- manipulation de fichiers texte et représentation de grilles ;
- structuration d’un projet Python ;
- documentation technique claire pour un dépôt GitHub ;
- tests de vérification de base.

## Auteurs

- Sarra Ouaddey
- Andrianina Rasoloarison
- Valentin Sauzede
- Princia Juanita Tokan

## Note d’honnêteté

Une partie du fichier `src/lightup_gui.py` a été créée avec l’aide de Claude IA pour la mise en place de l’interface Tkinter. Le solveur et l’encodage SAT sont documentés séparément dans les fichiers source du projet.
# akari-sat-solver
