PYTHON ?= python3

.PHONY: help check test run-cli run-gui generate clean

help:
	@echo "Cibles disponibles :"
	@echo "  make check     - verifie la syntaxe Python"
	@echo "  make test      - lance les tests unitaires"
	@echo "  make run-cli   - lance la version console"
	@echo "  make run-gui   - lance l'interface graphique Tkinter"
	@echo "  make generate  - genere une grille d'exemple"
	@echo "  make clean     - supprime les fichiers generes"

check:
	$(PYTHON) -m compileall src tests

test:
	$(PYTHON) -m unittest discover -s tests

run-cli:
	$(PYTHON) src/cli.py

run-gui:
	$(PYTHON) src/lightup_gui.py

generate:
	$(PYTHON) src/generateur_grille.py --difficulte tres_facile --sortie examples/grilles/gen_tres_facile.txt

clean:
	rm -f lightup.cnf
	find . -type d -name "__pycache__" -prune -exec rm -rf {} +
