# Solveur Akari / Light Up par encodage SAT

Projet universitaire autour du jeu de logique **Akari**, aussi appele **Light Up**. Le programme lit une grille, transforme les regles du jeu en clauses logiques au format CNF/DIMACS, puis utilise un solveur SAT de type WalkSAT pour chercher une solution.

Le depot contient aussi une interface graphique Tkinter et un generateur de grilles. Ces elements sont conserves car ils faisaient partie du rendu, mais le coeur du projet reste l'encodage SAT et la resolution automatique.

## Objectif

L'objectif est de modeliser les contraintes du jeu Akari :

- chaque case blanche doit etre eclairee ;
- deux ampoules ne doivent pas se voir sur une meme ligne ou colonne sans mur entre elles ;
- les cases noires numerotees imposent un nombre exact d'ampoules adjacentes.

Ces contraintes sont converties en clauses CNF, puis resolues par le solveur implemente dans le projet.

## Technologies utilisees

- Python 3.10 ou plus recent ;
- bibliotheques standard Python : `itertools`, `random`, `os`, `sys`, `argparse`, `tkinter` ;
- format CNF/DIMACS pour representer les contraintes SAT ;
- Makefile pour regrouper les commandes courantes.

Aucune dependance externe n'est necessaire.

## Structure du projet

```text
.
├── src/
│   ├── projet_light_up.py      # Lecture des grilles et generation des clauses SAT
│   ├── sat_solveur.py          # Solveur WalkSAT
│   ├── cli.py                  # Execution en ligne de commande
│   ├── lightup_gui.py          # Interface graphique Tkinter
│   └── generateur_grille.py    # Generation de grilles Akari
├── examples/
│   └── grilles/                # Grilles d'exemple
├── tests/
│   └── test_encoding.py        # Test de base de l'encodage
├── docs/                       # Ancienne documentation et supports de rendu
├── Makefile
├── .gitignore
└── README.md
```

## Compilation / verification

Le projet est en Python : il n'y a donc pas de compilation C. La verification equivalente consiste a compiler les fichiers Python en bytecode et a lancer les tests.

```bash
make check
make test
```

Sans Makefile :

```bash
python3 -m compileall src tests
python3 -m unittest discover -s tests
```

## Execution

Version console :

```bash
python3 src/cli.py
```

Le programme demande ensuite le chemin d'une grille.

Interface graphique :

```bash
python3 src/lightup_gui.py
```

Generateur de grille :

```bash
python3 src/generateur_grille.py --difficulte tres_facile --sortie examples/grilles/gen_tres_facile.txt
```

## Exemple d'utilisation

```text
Entrez le nom du fichier grille : examples/grilles/01_tres_facile_5x5.txt
Fichier lightup.cnf cree !
=== SOLUTION ===
...
```

Le fichier `lightup.cnf` est genere a la racine du projet. Il est ignore par Git car il s'agit d'une sortie de programme.

## Format des grilles

Chaque grille est un fichier texte. Les cases sont separees par des espaces.

```text
2 . 3 . 2
. 4 . 4 .
3 . 4 . 3
```

Symboles utilises :

- `.` : case blanche ;
- `#` : case noire ;
- `0`, `1`, `2`, `3`, `4` : case noire numerotee.

## Competences mises en oeuvre

- modelisation d'un probleme de logique sous forme de contraintes SAT ;
- generation de clauses CNF/DIMACS ;
- implementation d'un solveur WalkSAT simple ;
- manipulation de fichiers texte et representation de grilles ;
- structuration d'un projet Python ;
- documentation technique claire pour un depot GitHub ;
- tests de verification de base.

## Auteurs

- Sarra Ouaddey
- Andrianina Rasoloarison
- Valentin Sauzede
- Princia Juanita Tokan

## Note d'honnetete

Une partie du fichier `src/lightup_gui.py` a ete creee avec l'aide de Claude IA pour la mise en place de l'interface Tkinter. Le solveur et l'encodage SAT sont documentes separement dans les fichiers source du projet.
# akari-sat-solver
