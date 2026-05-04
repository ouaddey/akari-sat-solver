"""
generateur_grille.py v2 — Générateur de grilles Akari avec solution unique garantie

Méthode :
  1. Construire d'abord une solution valide (ampoules légales).
  2. Vérifier éclairage complet + absence de conflits.
  3. Placer des cases noires, calculer leurs chiffres.
  4. Garder seulement une partie des chiffres (difficulté).
  5. Vérifier l'unicité de la solution avec DPLL.
  6. Recommencer si non unique.

Auteurs : Ouaddey · Rasoloarison · Sauzede · Juanita Tokan
"""

import random, os, sys, argparse
from itertools import combinations

_DIR = os.path.dirname(os.path.abspath(__file__))
if _DIR not in sys.path:
    sys.path.insert(0, _DIR)
_PROJECT_ROOT = os.path.dirname(_DIR)
_EXAMPLES_DIR = os.path.join(_PROJECT_ROOT, "examples", "grilles")

# ── Niveaux prédéfinis ───────────────────────────────────────────────────────
#                       lignes  cols  %noires  %numérotées
NIVEAUX = {
    "tres_facile": ( 5,  5, 0.20, 0.85),
    "facile":      ( 6,  6, 0.22, 0.72),
    "moyen":       ( 7,  7, 0.25, 0.58),
    "difficile":   ( 8,  8, 0.28, 0.42),
    "expert":      (10, 10, 0.30, 0.32),
}


# ═══════════════════════════════════════════════════════════════════════════════
#  SOLVEUR DPLL (complet — garantit toujours une réponse)
# ═══════════════════════════════════════════════════════════════════════════════

def _simplifier(clauses, var, val):
    """Simplifie les clauses en fixant var=val. Retourne None si contradiction."""
    lit_vrai = var  if val else -var
    lit_faux = -var if val else  var
    result = []
    for clause in clauses:
        if lit_vrai in clause:
            continue                         # clause satisfaite → retirée
        nouvelle = [l for l in clause if l != lit_faux]
        if not nouvelle:
            return None                      # clause vide → contradiction
        result.append(nouvelle)
    return result


def dpll(clauses, assign=None):
    """
    Solveur DPLL avec propagation unitaire.
    clauses : liste de listes d'entiers (pas de 0 final).
    assign  : dictionnaire partiel {var: bool}.
    Retourne {var: bool} ou None (UNSAT).
    """
    if assign is None:
        assign = {}

    # ── Propagation unitaire ─────────────────────────────────────────────────
    changed = True
    while changed and clauses is not None:
        changed = False
        for clause in clauses:
            unset, sat = [], False
            for l in clause:
                v = abs(l)
                if v in assign:
                    if assign[v] == (l > 0):
                        sat = True; break
                else:
                    unset.append(l)
            if sat:
                continue
            if not unset:
                return None                  # clause vide
            if len(unset) == 1:
                v, val = abs(unset[0]), unset[0] > 0
                assign[v] = val
                clauses = _simplifier(clauses, v, val)
                changed = True; break

    if clauses is None:
        return None

    # ── Toutes les clauses satisfaites ? ─────────────────────────────────────
    def est_satisfaite(c):
        return any(assign.get(abs(l)) == (l > 0) for l in c)

    if all(est_satisfaite(c) for c in clauses):
        return assign

    # ── Choisir la variable la plus fréquente (heuristique DLIS) ─────────────
    freq = {}
    for c in clauses:
        for l in c:
            v = abs(l)
            if v not in assign:
                freq[v] = freq.get(v, 0) + 1
    if not freq:
        return assign
    var = max(freq, key=freq.get)

    # ── Brancher : False d'abord (→ favorise peu d'ampoules) ─────────────────
    for val in [False, True]:
        c2 = _simplifier(clauses, var, val)
        if c2 is not None:
            res = dpll(c2, {**assign, var: val})
            if res is not None:
                return res

    return None  # UNSAT


def dpll_nb_solutions(clauses, nb_vars, max_sol=2):
    """
    Trouve jusqu'à max_sol solutions distinctes.
    Utilisé pour vérifier l'unicité (si on en trouve 2, pas unique).
    """
    solutions   = []
    clauses_ext = [c[:] for c in clauses]

    for _ in range(max_sol):
        sol = dpll([c[:] for c in clauses_ext])
        if sol is None:
            break
        # Compléter les variables non assignées avec False
        for v in range(1, nb_vars + 1):
            sol.setdefault(v, False)
        solutions.append(dict(sol))

        # Clause d'exclusion : au moins une variable doit différer de cette solution
        exclusion = [(-v if sol[v] else v) for v in range(1, nb_vars + 1)]
        clauses_ext.append(exclusion)

    return solutions


# ═══════════════════════════════════════════════════════════════════════════════
#  ENCODAGE SAT (clauses CNF pour un puzzle Akari)
# ═══════════════════════════════════════════════════════════════════════════════

def _numerotation(puzzle, lignes, cols):
    """Donne un numéro entier à chaque case blanche '.' (pour le SAT)."""
    dico, inv = {}, {}
    k = 1
    for r in range(lignes):
        for c in range(cols):
            if puzzle[r][c] == '.':
                dico[k] = (r, c)
                inv[(r, c)] = k
                k += 1
    return dico, inv


def _voisins_visibles(r, c, puzzle, lignes, cols, inv):
    """Cases blanches visibles depuis (r,c) dans les 4 directions."""
    voisins = [inv[(r, c)]]
    for dr, dc in [(0,1),(0,-1),(1,0),(-1,0)]:
        nr, nc = r+dr, c+dc
        while 0 <= nr < lignes and 0 <= nc < cols and puzzle[nr][nc] == '.':
            voisins.append(inv[(nr, nc)])
            nr += dr; nc += dc
    return sorted(set(voisins))


def _voisins_ortho(r, c, puzzle, lignes, cols, inv):
    """Cases blanches directement adjacentes à (r,c)."""
    v = []
    for dr, dc in [(-1,0),(1,0),(0,-1),(0,1)]:
        nr, nc = r+dr, c+dc
        if 0 <= nr < lignes and 0 <= nc < cols and puzzle[nr][nc] == '.':
            v.append(inv[(nr, nc)])
    return sorted(set(v))


def encoder_sat(puzzle, lignes, cols):
    """
    Encode le puzzle en clauses CNF (sans 0 final).
    Retourne (clauses, dico, inv).
    """
    dico, inv = _numerotation(puzzle, lignes, cols)
    nb = len(dico)
    clauses = []

    # Clause 1 : éclairage — chaque case blanche doit être illuminée
    for v in range(1, nb+1):
        r, c = dico[v]
        vis  = _voisins_visibles(r, c, puzzle, lignes, cols, inv)
        clauses.append(vis)                  # au moins un allumé

    # Clause 2 : non-conflit — deux cases visibles ne peuvent être ampoules
    for v in range(1, nb+1):
        r, c = dico[v]
        vis  = _voisins_visibles(r, c, puzzle, lignes, cols, inv)
        for w in vis:
            if v < w:
                clauses.append([-v, -w])

    # Clause 3 : cases noires numérotées (exactly-k)
    for r in range(lignes):
        for c in range(cols):
            cell = puzzle[r][c]
            if cell.isdigit():
                k = int(cell)
                vo = _voisins_ortho(r, c, puzzle, lignes, cols, inv)
                m  = len(vo)
                if k == 0:
                    for w in vo:
                        clauses.append([-w])
                elif k == m:
                    for w in vo:
                        clauses.append([w])
                elif k == 1:
                    clauses.append(vo[:])
                    for a, b in combinations(vo, 2):
                        clauses.append([-a, -b])
                elif k == 2:
                    for grp in combinations(vo, m-1):
                        clauses.append(list(grp))
                    for a, b, c2 in combinations(vo, 3):
                        clauses.append([-a, -b, -c2])
                elif k == 3:
                    for grp in combinations(vo, m-2):
                        clauses.append(list(grp))
                    clauses.append([-w for w in vo])

    return clauses, dico, inv


# ═══════════════════════════════════════════════════════════════════════════════
#  UTILITAIRES SUR LA GRILLE
# ═══════════════════════════════════════════════════════════════════════════════

def _eclairees_par(r, c, puzzle, lignes, cols):
    """Ensemble des cases éclairées par une ampoule en (r,c)."""
    lit = {(r, c)}
    for dr, dc in [(0,1),(0,-1),(1,0),(-1,0)]:
        nr, nc = r+dr, c+dc
        while 0 <= nr < lignes and 0 <= nc < cols and puzzle[nr][nc] == '.':
            lit.add((nr, nc)); nr += dr; nc += dc
    return lit


def _peut_placer(r, c, ampoules, puzzle, lignes, cols):
    """Vrai si une ampoule en (r,c) ne crée pas de conflit."""
    for dr, dc in [(0,1),(0,-1),(1,0),(-1,0)]:
        nr, nc = r+dr, c+dc
        while 0 <= nr < lignes and 0 <= nc < cols and puzzle[nr][nc] == '.':
            if (nr, nc) in ampoules:
                return False
            nr += dr; nc += dc
    return True


def _adj_ampoules(r, c, ampoules, lignes, cols):
    """Nombre d'ampoules directement adjacentes à (r,c)."""
    return sum(
        1 for dr, dc in [(-1,0),(1,0),(0,-1),(0,1)]
        if (r+dr, c+dc) in ampoules
        and 0 <= r+dr < lignes and 0 <= c+dc < cols
    )


# ═══════════════════════════════════════════════════════════════════════════════
#  ÉTAPE 1 — PLACER DES CASES NOIRES (distribution équilibrée)
# ═══════════════════════════════════════════════════════════════════════════════

def _placer_cases_noires(lignes, cols, ratio):
    """
    Place les cases noires en évitant :
    - Les blocs 2×2 entièrement noirs
    - Les coins isolés impossibles à éclairer
    Retourne un ensemble {(r,c)}.
    """
    total   = lignes * cols
    n_cible = int(total * ratio)
    toutes  = [(r, c) for r in range(lignes) for c in range(cols)]
    random.shuffle(toutes)

    noires = set()
    for r, c in toutes:
        if len(noires) >= n_cible:
            break
        # Refuser si ça complète un bloc 2×2 tout noir
        bloc_ok = True
        for dr, dc in [(-1,-1),(-1,0),(0,-1)]:
            nr, nc = r+dr, c+dc
            if (0 <= nr < lignes and 0 <= nc < cols and
                    (nr, nc) in noires and
                    (nr, c)  in noires and
                    (r,  nc) in noires):
                bloc_ok = False; break
        if not bloc_ok:
            continue
        noires.add((r, c))

    return noires


# ═══════════════════════════════════════════════════════════════════════════════
#  ÉTAPE 2 — CONSTRUIRE UNE SOLUTION VALIDE
# ═══════════════════════════════════════════════════════════════════════════════

def _generer_solution(puzzle, lignes, cols):
    """
    Pose des ampoules sur les cases '.' de façon à éclairer toutes les cases
    blanches sans conflit.
    Retourne un ensemble d'ampoules {(r,c)} ou None si échec.
    """
    blanches = [(r, c) for r in range(lignes) for c in range(cols)
                if puzzle[r][c] == '.']

    # Trier par nombre croissant d'illuminateurs possibles
    def nb_illuminateurs(r, c):
        n = 0
        for dr, dc in [(0,1),(0,-1),(1,0),(-1,0),(0,0)]:
            nr, nc = r, c
            while 0 <= nr < lignes and 0 <= nc < cols and puzzle[nr][nc] == '.':
                n += 1
                if dr == 0 and dc == 0:
                    break
                nr += dr; nc += dc
        return n

    cases = sorted(blanches, key=lambda p: nb_illuminateurs(*p))
    random.shuffle(cases)          # légère randomisation
    cases = sorted(cases, key=lambda p: nb_illuminateurs(*p))

    ampoules  = set()
    eclairees = set()

    for r, c in cases:
        if (r, c) in eclairees:
            continue

        # Candidates : cases qui peuvent illuminer (r,c)
        candidates = []
        for pos in [(r, c)]:
            if _peut_placer(*pos, ampoules, puzzle, lignes, cols):
                candidates.append(pos)
        for dr, dc in [(0,1),(0,-1),(1,0),(-1,0)]:
            nr, nc = r+dr, c+dc
            while 0 <= nr < lignes and 0 <= nc < cols and puzzle[nr][nc] == '.':
                if _peut_placer(nr, nc, ampoules, puzzle, lignes, cols):
                    candidates.append((nr, nc))
                nr += dr; nc += dc

        if not candidates:
            return None

        # Choisir celle qui éclaire le plus de cases non encore éclairées
        def gain(pos):
            return len(_eclairees_par(*pos, puzzle, lignes, cols) - eclairees)

        random.shuffle(candidates)
        meilleure = max(candidates, key=gain)
        ampoules.add(meilleure)
        eclairees |= _eclairees_par(*meilleure, puzzle, lignes, cols)

    if not all(cell in eclairees for cell in blanches):
        return None
    return ampoules


# ═══════════════════════════════════════════════════════════════════════════════
#  ÉTAPE 3 — ASSIGNER LES CHIFFRES AUX CASES NOIRES
# ═══════════════════════════════════════════════════════════════════════════════

def _construire_puzzle(base, ampoules, lignes, cols, ratio_num):
    """
    Construit la grille puzzle depuis la solution :
    - Cases blanches → '.'
    - Cases noires → chiffre (avec proba ratio_num) ou '#'
    Contraintes sur la distribution : pas trop de 0, pas trop de 4.
    """
    puzzle = [ligne[:] for ligne in base]
    noires_avec_num = []

    for r in range(lignes):
        for c in range(cols):
            if base[r][c] == '#':
                adj = _adj_ampoules(r, c, ampoules, lignes, cols)
                noires_avec_num.append((r, c, adj))

    # Compter les 0 et les 4 pour ne pas en mettre trop
    nb_zero = sum(1 for _, _, a in noires_avec_num if a == 0)
    nb_quat  = sum(1 for _, _, a in noires_avec_num if a == 4)
    total_n  = len(noires_avec_num)
    max_zero = max(1, total_n // 4)
    max_quat = max(1, total_n // 5)

    compteurs = {0: 0, 4: 0}

    for r, c, adj in noires_avec_num:
        if adj == 0 and compteurs[0] >= max_zero:
            puzzle[r][c] = '#'; continue
        if adj == 4 and compteurs[4] >= max_quat:
            puzzle[r][c] = '#'; continue
        if random.random() < ratio_num:
            puzzle[r][c] = str(adj)
            if adj in compteurs:
                compteurs[adj] += 1
        else:
            puzzle[r][c] = '#'

    return puzzle


# ═══════════════════════════════════════════════════════════════════════════════
#  ÉTAPE 4 — VÉRIFICATIONS
# ═══════════════════════════════════════════════════════════════════════════════

def verifier_solution(puzzle, ampoules, lignes, cols):
    """Vérifie les 3 règles Akari. Retourne (ok, rapport)."""
    blanches  = [(r,c) for r in range(lignes) for c in range(cols)
                 if puzzle[r][c] == '.']
    eclairees = set()
    for (r, c) in ampoules:
        eclairees |= _eclairees_par(r, c, puzzle, lignes, cols)

    non_eclairees = [cell for cell in blanches if cell not in eclairees]
    conflits = [(r,c) for (r,c) in ampoules
                if not _peut_placer(r, c, ampoules-{(r,c)}, puzzle, lignes, cols)]
    erreurs_num = []
    for r in range(lignes):
        for c in range(cols):
            if puzzle[r][c].isdigit():
                k   = int(puzzle[r][c])
                adj = _adj_ampoules(r, c, ampoules, lignes, cols)
                if adj != k:
                    erreurs_num.append((r, c, k, adj))

    ok = not non_eclairees and not conflits and not erreurs_num
    rapport = {
        "cases_blanches":    len(blanches),
        "ampoules":          len(ampoules),
        "toutes_eclairees":  len(non_eclairees) == 0,
        "sans_conflit":      len(conflits) == 0,
        "chiffres_ok":       len(erreurs_num) == 0,
        "non_eclairees":     non_eclairees,
        "conflits":          conflits,
        "erreurs_num":       erreurs_num,
    }
    return ok, rapport


def verifier_unicite(puzzle, lignes, cols):
    """
    Vérifie que le puzzle a une solution unique via DPLL.
    Retourne (unique:bool, nb_solutions_trouvees:int).
    """
    try:
        clauses, dico, _ = encoder_sat(puzzle, lignes, cols)
    except Exception:
        return False, 0

    nb = len(dico)
    solutions = dpll_nb_solutions(clauses, nb, max_sol=2)
    return len(solutions) == 1, len(solutions)


# ═══════════════════════════════════════════════════════════════════════════════
#  GÉNÉRATION COMPLÈTE
# ═══════════════════════════════════════════════════════════════════════════════

def generer_grille(lignes, cols, ratio_noires, ratio_numerotees,
                   max_tentatives=400, verif_unicite=True, seed=None):
    """
    Génère une grille Akari valide avec (si verif_unicite=True) solution unique.
    Retourne (puzzle, ampoules).
    """
    if seed is not None:
        random.seed(seed)

    for tentative in range(1, max_tentatives + 1):

        # ── 1. Cases noires ───────────────────────────────────────────────────
        noires = _placer_cases_noires(lignes, cols, ratio_noires)
        base   = [['.' if (r,c) not in noires else '#'
                   for c in range(cols)] for r in range(lignes)]

        # ── 2. Solution valide ────────────────────────────────────────────────
        ampoules = _generer_solution(base, lignes, cols)
        if ampoules is None:
            continue

        # ── 3. Construire le puzzle ───────────────────────────────────────────
        puzzle = _construire_puzzle(base, ampoules, lignes, cols, ratio_numerotees)

        # ── 4. Vérifications de base ──────────────────────────────────────────
        ok, _ = verifier_solution(puzzle, ampoules, lignes, cols)
        if not ok:
            continue

        # ── 5. Unicité ────────────────────────────────────────────────────────
        if verif_unicite:
            unique, nb_sol = verifier_unicite(puzzle, lignes, cols)
            if not unique:
                continue

        print(f"  ✓ Grille générée en {tentative} tentative(s).")
        return puzzle, ampoules

    raise RuntimeError(
        f"Impossible de générer une grille valide en {max_tentatives} tentatives."
    )


# ═══════════════════════════════════════════════════════════════════════════════
#  AFFICHAGE
# ═══════════════════════════════════════════════════════════════════════════════

def afficher_grille(puzzle, ampoules=None, titre="GRILLE"):
    lignes, cols = len(puzzle), len(puzzle[0])
    bord = "─" * (cols * 2 + len(titre) + 4)
    print(f"\n{bord}")
    print(f"  {titre}")
    print(bord)
    for r in range(lignes):
        row = []
        for c in range(cols):
            if ampoules and (r, c) in ampoules:
                row.append('A')
            else:
                row.append(puzzle[r][c])
        print("  " + " ".join(row))
    print(bord)


def afficher_rapport(puzzle, ampoules, lignes, cols):
    """Affiche les statistiques de vérification."""
    ok, rap = verifier_solution(puzzle, ampoules, lignes, cols)
    unique, nb_sol = verifier_unicite(puzzle, lignes, cols)

    noires = sum(1 for r in range(lignes) for c in range(cols)
                 if puzzle[r][c] != '.')
    chiffres = sum(1 for r in range(lignes) for c in range(cols)
                   if puzzle[r][c].isdigit())

    print("\n  ── Vérifications ──────────────────────────────────────")
    print(f"  Cases noires             : {noires}"
          f"  ({100*noires//(lignes*cols)}%)")
    print(f"  Chiffres visibles        : {chiffres}")
    print(f"  Ampoules dans la solution: {len(ampoules)}")
    print(f"  Toutes cases éclairées   : {'✅ oui' if rap['toutes_eclairees'] else '❌ non'}")
    print(f"  Aucun conflit            : {'✅ oui' if rap['sans_conflit']    else '❌ non'}")
    print(f"  Chiffres respectés       : {'✅ oui' if rap['chiffres_ok']     else '❌ non'}")
    print(f"  Solution unique          : {'✅ oui' if unique else '❌ non ('+str(nb_sol)+' solutions)'}")
    print("  ────────────────────────────────────────────────────────")


def sauvegarder(puzzle, chemin):
    with open(chemin, 'w') as f:
        for ligne in puzzle:
            f.write(' '.join(ligne) + '\n')
    print(f"  Fichier : {chemin}")


# ═══════════════════════════════════════════════════════════════════════════════
#  INTERFACE EN LIGNE DE COMMANDE
# ═══════════════════════════════════════════════════════════════════════════════

def mode_interactif():
    print("\n╔══════════════════════════════════════╗")
    print("║  Générateur de grilles Akari  v2     ║")
    print("╚══════════════════════════════════════╝\n")
    print("Choisissez un niveau :")
    noms = list(NIVEAUX.keys())
    for i, n in enumerate(noms, 1):
        lg, co, rn, rnum = NIVEAUX[n]
        print(f"  {i}. {n:15s}  ({lg}×{co})")
    print(f"  {len(noms)+1}. Personnalisé")

    choix = input("\nVotre choix : ").strip()
    try:
        idx = int(choix) - 1
    except ValueError:
        print("Entrée invalide."); return

    if 0 <= idx < len(noms):
        lignes, cols, ratio_n, ratio_num = NIVEAUX[noms[idx]]
    elif idx == len(noms):
        lignes    = int(input("Nombre de lignes   : "))
        cols      = int(input("Nombre de colonnes : "))
        ratio_n   = float(input("Ratio cases noires (ex 0.25) : "))
        ratio_num = float(input("Ratio numérotées   (ex 0.55) : "))
    else:
        print("Choix invalide."); return

    seed_str = input("Graine aléatoire (Entrée=aléatoire) : ").strip()
    seed = int(seed_str) if seed_str else None
    afficher_sol = input("Afficher la solution ? (o/N) : ").strip().lower() == 'o'

    print(f"\n🔧 Génération d'une grille {lignes}×{cols}…")
    puzzle, ampoules = generer_grille(lignes, cols, ratio_n, ratio_num, seed=seed)

    afficher_grille(puzzle, titre="PUZZLE")
    if afficher_sol:
        afficher_grille(puzzle, ampoules=ampoules, titre="SOLUTION  (A = ampoule)")
    afficher_rapport(puzzle, ampoules, lignes, cols)

    dossier = _EXAMPLES_DIR
    os.makedirs(dossier, exist_ok=True)
    nom = noms[idx] if 0 <= idx < len(noms) else f"{lignes}x{cols}"
    chemin = os.path.join(dossier, f"gen_{nom}.txt")
    sauvegarder(puzzle, chemin)
    print(f"\n✅ Prête ! Lance : python3 src/cli.py")


def main():
    parser = argparse.ArgumentParser(description="Générateur de grilles Akari v2")
    parser.add_argument("--difficulte", "-d", choices=list(NIVEAUX.keys()))
    parser.add_argument("--lignes",     "-r", type=int)
    parser.add_argument("--colonnes",   "-c", type=int)
    parser.add_argument("--noires",     type=float)
    parser.add_argument("--numerotees", type=float)
    parser.add_argument("--sortie",     "-o")
    parser.add_argument("--seed",       "-s", type=int)
    parser.add_argument("--solution",   action="store_true")
    parser.add_argument("--sans-unicite", dest="sans_unicite", action="store_true",
                        help="Ne pas vérifier l'unicité (plus rapide)")
    args = parser.parse_args()

    if args.difficulte:
        lignes, cols, ratio_n, ratio_num = NIVEAUX[args.difficulte]
    else:
        lignes = args.lignes or 7; cols = args.colonnes or 7
        ratio_n = args.noires or 0.25; ratio_num = args.numerotees or 0.55

    if args.lignes:     lignes    = args.lignes
    if args.colonnes:   cols      = args.colonnes
    if args.noires:     ratio_n   = args.noires
    if args.numerotees: ratio_num = args.numerotees

    print(f"\n🔧 Génération {lignes}×{cols}…")
    puzzle, ampoules = generer_grille(
        lignes, cols, ratio_n, ratio_num,
        verif_unicite=not args.sans_unicite,
        seed=args.seed
    )
    afficher_grille(puzzle, titre="PUZZLE")
    if args.solution:
        afficher_grille(puzzle, ampoules=ampoules, titre="SOLUTION")
    afficher_rapport(puzzle, ampoules, lignes, cols)

    dossier = _EXAMPLES_DIR
    os.makedirs(dossier, exist_ok=True)
    chemin = args.sortie or os.path.join(dossier, f"gen_{lignes}x{cols}.txt")
    sauvegarder(puzzle, chemin)
    print(f"\n✅  python3 src/cli.py  →  {chemin}\n")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        mode_interactif()
    else:
        main()
