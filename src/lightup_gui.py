"""
lightup_gui.py — Interface graphique Light Up (Akari).

Auteurs :
- Sarra Ouaddey
- Andrianina Rasoloarison
- Valentin Sauzede
- Princia Juanita Tokan

Note :
Une partie du code de cette interface graphique a ete generee avec l'aide de Claude IA,
en particulier pour la mise en place de l'interface Tkinter : zone de dessin,
boutons, barres de defilement, gestion des clics et affichage graphique de la
solution, car il s'agissait d'une premiere utilisation de Tkinter.

L'interface graphique s'appuie sur `projet_light_up.py` et `sat_solveur.py`
pour charger les grilles et calculer les solutions.

Mise en page :
  • En-tête  : titre du jeu + chronomètre
  • Centre   : grande grille avec barres de defilement
  • Droite   : panneau latéral (boutons + statut + erreurs)
"""

from __future__ import annotations
import sys, os, math, threading, time
import tkinter as tk
from tkinter import filedialog, messagebox

_DIR = os.path.dirname(os.path.abspath(__file__))
if _DIR not in sys.path:
    sys.path.insert(0, _DIR)
_PROJECT_ROOT = os.path.dirname(_DIR)
_EXAMPLES_DIR = os.path.join(_PROJECT_ROOT, "examples", "grilles")

from projet_light_up import (
    recupere_grille,
    creer_numero_cases,
    creer_inverse_num_cases,
    genere_clauses_eclairage,
    genere_clauses_non_conflit,
    recupere_voisin_ortho,
    genere_clauses_numerique,
)
from sat_solveur import walksat

# ── Générateur de grilles (optionnel) ────────────────────────────────────────
try:
    from generateur_grille import generer_grille, NIVEAUX
    _GEN_OK = True
except ImportError:
    _GEN_OK = False


# ── Adaptateurs backend -> format attendu par l'interface ────────────────────

def analyser_grille(path: str) -> tuple[dict, int, int]:
    """
    Lit un fichier puzzle et renvoie (grille, lignes, colonnes).

    grille: {(r, c): "W"}          pour case libre
            {(r, c): "#"}          pour case noire sans chiffre
            {(r, c): int}          pour case noire numérotée
    """
    grille = recupere_grille(path)
    rows   = len(grille)
    cols   = len(grille[0])
    grid: dict = {}
    for i in range(rows):
        for j in range(cols):
            cell = grille[i][j]
            if cell == ".":
                grid[(i, j)] = "W"
            elif cell == "#":
                grid[(i, j)] = "#"
            else:
                grid[(i, j)] = int(cell)
    return grid, rows, cols


def _calculer_cases_eclairees(grid: dict, rows: int, cols: int, bulbs: set) -> set:
    """
    Retourne l'ensemble des positions (r, c) éclairées par les ampoules données.
    Un rayon s'arrête dès qu'il rencontre une case non-blanche.
    """
    lit: set = set()
    for (br, bc) in bulbs:
        lit.add((br, bc))
        for dc in range(1, cols):
            if bc + dc >= cols or grid.get((br, bc + dc)) != "W":
                break
            lit.add((br, bc + dc))
        for dc in range(1, cols):
            if bc - dc < 0 or grid.get((br, bc - dc)) != "W":
                break
            lit.add((br, bc - dc))
        for dr in range(1, rows):
            if br + dr >= rows or grid.get((br + dr, bc)) != "W":
                break
            lit.add((br + dr, bc))
        for dr in range(1, rows):
            if br - dr < 0 or grid.get((br - dr, bc)) != "W":
                break
            lit.add((br - dr, bc))
    return lit


def resoudre_grille(grid_path: str) -> set | None:
    """
    Encode la grille en clauses SAT, lance WalkSAT (3 tentatives),
    et renvoie un ensemble de positions (r, c) d'ampoules, ou None si UNSAT.
    """
    grille    = recupere_grille(grid_path)
    dico_case = creer_numero_cases(grille)
    inv_dico  = creer_inverse_num_cases(dico_case)

    clauses: list = []
    clauses.extend(genere_clauses_eclairage(dico_case, grille, inv_dico))
    clauses.extend(genere_clauses_non_conflit(dico_case, grille, inv_dico))
    for i in range(len(grille)):
        for j in range(len(grille[0])):
            cell = grille[i][j]
            if cell not in (".", "#"):
                k       = int(cell)
                voisins = recupere_voisin_ortho(i, j, grille, inv_dico)
                clauses.extend(genere_clauses_numerique(k, voisins))

    # Retire le 0 final (format DIMACS interne -> format attendu par WalkSAT).
    sat_clauses = [c[:-1] for c in clauses]
    nb_vars     = len(dico_case)

    assignation = None
    for _ in range(3):
        assignation = walksat(sat_clauses, nb_vars, max_iter=200_000, p=0.3)
        if assignation is not None:
            break

    if assignation is None:
        return None

    return {dico_case[num] for num, val in assignation.items() if val}


# ── Palette (thème clair) ─────────────────────────────────────────────────────
BG_APP      = "#F4F6F8"
BG_HEADER   = "#1B2A4A"
BG_PANEL    = "#FFFFFF"
BG_CANVAS   = "#D0D5DD"

C_WHITE     = "#FFFFFF"
C_LIT       = "#FFF8DC"
C_BULB_BG   = "#FFC107"
C_BULB_RING = "#E65100"
C_CONFLICT  = "#FFCDD2"
C_BLACK     = "#263238"
C_NUM       = "#FFFFFF"
C_BORDER    = "#B0BEC5"
C_RAY       = "#FFD54F"

BTN_BG      = "#1B2A4A"
BTN_FG      = "#FFFFFF"
BTN_HOV     = "#2E4070"
BTN_ACT     = "#0D47A1"

OK_COL      = "#2E7D32"
ERR_COL     = "#C62828"
WARN_COL    = "#E65100"

PANEL_W     = 240
CELL_MIN    = 32
CELL_MAX    = 90
PAD         = 2


# ── Fenêtre de génération de grille ──────────────────────────────────────────
class DialogGenerateur(tk.Toplevel):
    """
    Fenêtre modale qui s'affiche au lancement (et sur le bouton "Nouvelle grille").
    Permet de choisir un niveau ou une taille personnalisée, puis génère
    la grille directement dans l'interface sans passer par un fichier.
    """

    # Labels et paramètres des niveaux prédéfinis
    _NIVEAUX_LABELS = [
        ("🟢  Très facile   (5 × 5)",  "tres_facile"),
        ("🟡  Facile        (6 × 6)",  "facile"),
        ("🟠  Moyen         (7 × 7)",  "moyen"),
        ("🔴  Difficile     (8 × 8)",  "difficile"),
        ("⚫  Expert        (10 × 10)", "expert"),
        ("⚙️   Personnalisé",           "custom"),
    ]

    def __init__(self, parent, callback_generer):
        super().__init__(parent)
        self.title("Nouvelle grille — Light Up")
        self.resizable(False, False)
        self.configure(bg=BG_APP)
        self.grab_set()          # rend la fenêtre modale
        self.focus_set()

        self._callback = callback_generer

        self._construire()
        self._centrer(parent)
        self.protocol("WM_DELETE_WINDOW", self._annuler)

    # ── Construction ──────────────────────────────────────────────────────────

    def _construire(self):
        # En-tête
        tk.Label(
            self, text="🎲  Nouvelle grille",
            bg=BG_HEADER, fg="#FFFFFF",
            font=("Helvetica", 16, "bold"),
            padx=20, pady=14
        ).pack(fill=tk.X)

        corps = tk.Frame(self, bg=BG_APP)
        corps.pack(fill=tk.BOTH, expand=True, padx=28, pady=14)

        tk.Label(
            corps, text="Choisissez un niveau de difficulté :",
            bg=BG_APP, fg=BG_HEADER,
            font=("Helvetica", 12, "bold")
        ).pack(anchor="w", pady=(0, 10))

        # Boutons radio
        self._niveau_var = tk.StringVar(value="moyen")
        for label, val in self._NIVEAUX_LABELS:
            tk.Radiobutton(
                corps, text=label,
                variable=self._niveau_var, value=val,
                bg=BG_APP, fg="#263238",
                activebackground=BG_APP,
                selectcolor=BG_APP,
                font=("Helvetica", 11),
                command=self._on_choix
            ).pack(anchor="w", pady=2)

        # Section taille personnalisée (cachée par défaut)
        self._frame_custom = tk.Frame(corps, bg="#EEF2F6")
        tk.Label(
            self._frame_custom, text="Lignes :",
            bg="#EEF2F6", fg=BG_HEADER, font=("Helvetica", 11)
        ).grid(row=0, column=0, padx=(8, 4), pady=6, sticky="e")
        self._spin_lignes = tk.Spinbox(
            self._frame_custom, from_=4, to=20, width=4,
            font=("Helvetica", 11), justify="center"
        )
        self._spin_lignes.delete(0, "end")
        self._spin_lignes.insert(0, "8")
        self._spin_lignes.grid(row=0, column=1, padx=(0, 16), pady=6)

        tk.Label(
            self._frame_custom, text="Colonnes :",
            bg="#EEF2F6", fg=BG_HEADER, font=("Helvetica", 11)
        ).grid(row=0, column=2, padx=(0, 4), pady=6, sticky="e")
        self._spin_cols = tk.Spinbox(
            self._frame_custom, from_=4, to=20, width=4,
            font=("Helvetica", 11), justify="center"
        )
        self._spin_cols.delete(0, "end")
        self._spin_cols.insert(0, "8")
        self._spin_cols.grid(row=0, column=3, padx=(0, 8), pady=6)

        # Séparateur
        tk.Frame(corps, bg="#CFD8DC", height=1).pack(fill=tk.X, pady=14)

        # Boutons Générer / Annuler
        btn_frame = tk.Frame(corps, bg=BG_APP)
        btn_frame.pack(fill=tk.X)

        BoutonPlat_func = None   # sera résolu après la définition de BoutonPlat

        self._btn_gen = tk.Label(
            btn_frame, text="⚡  Générer la grille",
            bg=BTN_BG, fg=BTN_FG,
            font=("Helvetica", 12, "bold"),
            cursor="hand2", padx=14, pady=10, relief="flat"
        )
        self._btn_gen.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6))
        self._btn_gen.bind("<Button-1>", lambda _: self._generer())
        self._btn_gen.bind("<Enter>",    lambda _: self._btn_gen.config(bg=BTN_HOV))
        self._btn_gen.bind("<Leave>",    lambda _: self._btn_gen.config(bg=BTN_BG))

        btn_annuler = tk.Label(
            btn_frame, text="✕  Annuler",
            bg="#78909C", fg=BTN_FG,
            font=("Helvetica", 11),
            cursor="hand2", padx=14, pady=10, relief="flat"
        )
        btn_annuler.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(6, 0))
        btn_annuler.bind("<Button-1>", lambda _: self._annuler())
        btn_annuler.bind("<Enter>",    lambda _: btn_annuler.config(bg="#546E7A"))
        btn_annuler.bind("<Leave>",    lambda _: btn_annuler.config(bg="#78909C"))

        # Message de statut (affiché pendant la génération)
        self._lbl_statut = tk.Label(
            self, text="",
            bg=BG_APP, fg=OK_COL,
            font=("Helvetica", 10, "italic")
        )
        self._lbl_statut.pack(pady=(0, 8))

    # ── Logique ───────────────────────────────────────────────────────────────

    def _on_choix(self):
        if self._niveau_var.get() == "custom":
            self._frame_custom.pack(fill=tk.X, pady=(0, 8))
        else:
            self._frame_custom.pack_forget()

    def _generer(self):
        if not _GEN_OK:
            import tkinter.messagebox as mb
            mb.showerror("Erreur",
                         "generateur_grille.py introuvable.\n"
                         "Placez-le dans le même dossier que lightup_gui.py.",
                         parent=self)
            return

        niveau = self._niveau_var.get()

        if niveau == "custom":
            try:
                lignes = int(self._spin_lignes.get())
                cols   = int(self._spin_cols.get())
            except ValueError:
                self._lbl_statut.config(text="⚠ Valeurs invalides.", fg=ERR_COL)
                return
            ratio_n   = 0.18
            ratio_num = 0.55
        else:
            lignes, cols, ratio_n, ratio_num = NIVEAUX[niveau]

        self._lbl_statut.config(
            text=f"Génération d'une grille {lignes}×{cols}…", fg=WARN_COL
        )
        self.update_idletasks()

        try:
            puzzle, _ = generer_grille(lignes, cols, ratio_n, ratio_num)
        except Exception as e:
            self._lbl_statut.config(text=f"Échec : {e}", fg=ERR_COL)
            return

        self.destroy()
        self._callback(puzzle)

    def _annuler(self):
        self.destroy()

    def _centrer(self, parent):
        self.update_idletasks()
        pw = parent.winfo_width()  or 1100
        ph = parent.winfo_height() or 720
        px = parent.winfo_rootx()
        py = parent.winfo_rooty()
        w  = self.winfo_reqwidth()
        h  = self.winfo_reqheight()
        x  = px + (pw - w) // 2
        y  = py + (ph - h) // 2
        self.geometry(f"+{x}+{y}")


# ── Bouton stylé ─────────────────────────────────────────────────────────────
class BoutonPlat(tk.Label):
    def __init__(self, parent, text, command, **kw):
        super().__init__(
            parent, text=text,
            bg=BTN_BG, fg=BTN_FG,
            font=("Helvetica", 11),
            cursor="hand2",
            padx=14, pady=10,
            anchor="w",           # texte aligné à gauche
            relief="flat",
            **kw
        )
        self._cmd     = command
        self._enabled = True
        self.bind("<Enter>",    self._activer_survol)
        self.bind("<Leave>",    self._desactiver_survol)
        self.bind("<Button-1>", self._cliquer)

    def _activer_survol(self, _=None):
        if self._enabled:
            self.config(bg=BTN_HOV)

    def _desactiver_survol(self, _=None):
        if self._enabled:
            self.config(bg=BTN_BG)
        else:
            self.config(bg="#90A4AE")

    def _cliquer(self, _=None):
        if self._enabled and self._cmd:
            self.config(bg=BTN_ACT)
            self.after(120, self._desactiver_survol)
            self._cmd()

    def definir_active(self, val: bool):
        self._enabled = val
        self.config(bg=BTN_BG if val else "#90A4AE",
                    fg=BTN_FG if val else "#CFD8DC",
                    cursor="hand2" if val else "arrow")


# ═════════════════════════════════════════════════════════════════════════════
class LightUpApp:

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Light Up — Akari")
        self.root.geometry("1100x720")
        self.root.minsize(800, 560)
        self.root.configure(bg=BG_APP)
        self.root.resizable(True, True)

        self.grid:      dict = {}
        self.rows:      int  = 0
        self.cols:      int  = 0
        self.grid_path: str  = ""
        self.cell_size: int  = 56

        self.user_bulbs:     set = set()
        self.solution_bulbs: set = set()
        self.mode: str           = "interactive"

        # ── Chronomètre ───────────────────────────────────────────────────
        self._timer_start:   float = 0.0
        self._timer_running: bool  = False
        self._timer_job            = None   # identifiant after()

        self._construire_interface()

        # Ouvrir la fenêtre de génération automatiquement au lancement
        if _GEN_OK:
            self.root.after(200, self._ouvrir_generateur)

    # ── Construction ──────────────────────────────────────────────────────────

    def _construire_interface(self):
        # ── En-tête ───────────────────────────────────────────────────────────
        header = tk.Frame(self.root, bg=BG_HEADER, height=64)
        header.pack(side=tk.TOP, fill=tk.X)
        header.pack_propagate(False)

        tk.Label(
            header,
            text="💡  Light Up — Akari",
            bg=BG_HEADER, fg="#FFFFFF",
            font=("Helvetica", 18, "bold")
        ).pack(side=tk.LEFT, padx=24, pady=16)

        # Chronomètre dans l'en-tête (à droite)
        self.timer_var = tk.StringVar(value="⏱  00:00")
        tk.Label(
            header,
            textvariable=self.timer_var,
            bg=BG_HEADER, fg="#90CAF9",
            font=("Courier", 15, "bold")
        ).pack(side=tk.RIGHT, padx=24)

        # ── Barre de statut en bas, placée d'abord pour rester visible ────────
        self.status_var = tk.StringVar(value="Ouvrez une grille pour commencer.")
        tk.Label(
            self.root, textvariable=self.status_var,
            bg="#DDE3EA", fg="#37474F",
            font=("Helvetica", 10), anchor=tk.W, padx=12, pady=5
        ).pack(side=tk.BOTTOM, fill=tk.X)

        # ── Corps principal ───────────────────────────────────────────────────
        body = tk.Frame(self.root, bg=BG_APP)
        body.pack(fill=tk.BOTH, expand=True, padx=14, pady=12)

        # Panneau latéral à droite, placé avant le canvas pour garder sa largeur.
        panel = tk.Frame(body, bg=BG_PANEL, width=PANEL_W, bd=1, relief="solid")
        panel.pack(side=tk.RIGHT, fill=tk.Y, padx=(12, 0))
        panel.pack_propagate(False)
        self._construire_panneau(panel)

        # Canvas (grille) à gauche
        canvas_frame = tk.Frame(body, bg=BG_CANVAS, bd=1, relief="solid")
        canvas_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.canvas = tk.Canvas(canvas_frame, bg=BG_CANVAS,
                                highlightthickness=0, cursor="crosshair")
        hbar = tk.Scrollbar(canvas_frame, orient=tk.HORIZONTAL,
                            command=self.canvas.xview)
        vbar = tk.Scrollbar(canvas_frame, orient=tk.VERTICAL,
                            command=self.canvas.yview)
        self.canvas.configure(xscrollcommand=hbar.set,
                              yscrollcommand=vbar.set)
        hbar.pack(side=tk.BOTTOM, fill=tk.X)
        vbar.pack(side=tk.RIGHT,  fill=tk.Y)
        self.canvas.pack(fill=tk.BOTH, expand=True)
        self.canvas.bind("<Button-1>", self._gerer_clic)

        self.root.bind("<Configure>", self._gerer_redimensionnement)

    def _construire_panneau(self, panel):
        # ── Section Actions ───────────────────────────────────────────────────
        tk.Label(panel, text="Actions", bg=BG_PANEL, fg=BG_HEADER,
                 font=("Helvetica", 12, "bold")).pack(pady=(20, 8), padx=18, anchor="w")

        self.btn_gen   = BoutonPlat(panel, "🎲  Nouvelle grille",    self._ouvrir_generateur)
        self.btn_open  = BoutonPlat(panel, "📂  Ouvrir un fichier",  self._ouvrir_fichier)
        self.btn_solve = BoutonPlat(panel, "⚙️  Résoudre",           self._resoudre)
        self.btn_check = BoutonPlat(panel, "✔  Vérifier",            self._verifier)
        self.btn_reset = BoutonPlat(panel, "↺  Réinitialiser",       self._reinitialiser)
        self.btn_rules = BoutonPlat(panel, "📖  Règles du jeu",       self._afficher_regles)

        for btn in (self.btn_gen, self.btn_open, self.btn_solve, self.btn_check,
                    self.btn_reset, self.btn_rules):
            btn.pack(fill=tk.X, padx=14, pady=3)

        # Désactivés tant qu'aucune grille n'est chargée.
        self.btn_solve.definir_active(False)
        self.btn_check.definir_active(False)
        self.btn_reset.definir_active(False)

        # ── Séparateur ────────────────────────────────────────────────────────
        tk.Frame(panel, bg="#CFD8DC", height=1).pack(fill=tk.X, padx=14, pady=14)

        # ── Section Résultat ──────────────────────────────────────────────────
        tk.Label(panel, text="Résultat", bg=BG_PANEL, fg=BG_HEADER,
                 font=("Helvetica", 12, "bold")).pack(anchor="w", padx=18)

        self.result_frame = tk.Frame(panel, bg=BG_PANEL)
        self.result_frame.pack(fill=tk.BOTH, expand=True, padx=18, pady=8)

        self._ajouter_ligne_resultat("En attente…", "#90A4AE")

    def _effacer_resultats(self):
        for w in self.result_frame.winfo_children():
            w.destroy()

    def _ajouter_ligne_resultat(self, text: str, color: str = "#37474F"):
        tk.Label(
            self.result_frame, text=text,
            bg=BG_PANEL, fg=color,
            font=("Helvetica", 10),
            wraplength=PANEL_W - 28,
            justify="left", anchor="w"
        ).pack(anchor="w", pady=2)

    # ── Chronomètre ───────────────────────────────────────────────────────────

    def _demarrer_chronometre(self):
        self._timer_start   = time.time()
        self._timer_running = True
        self._actualiser_chronometre()

    def _arreter_chronometre(self):
        self._timer_running = False
        if self._timer_job:
            self.root.after_cancel(self._timer_job)
            self._timer_job = None

    def _reinitialiser_chronometre(self):
        self._arreter_chronometre()
        self.timer_var.set("⏱  00:00")

    def _actualiser_chronometre(self):
        if not self._timer_running:
            return
        elapsed = int(time.time() - self._timer_start)
        m, s    = divmod(elapsed, 60)
        h, m    = divmod(m, 60)
        if h:
            self.timer_var.set(f"⏱  {h:02d}:{m:02d}:{s:02d}")
        else:
            self.timer_var.set(f"⏱  {m:02d}:{s:02d}")
        self._timer_job = self.root.after(1000, self._actualiser_chronometre)

    # ── Fenêtre des règles ────────────────────────────────────────────────────

    def _afficher_regles(self):
        win = tk.Toplevel(self.root)
        win.title("Règles du jeu — Light Up (Akari)")
        win.geometry("480x500")
        win.configure(bg=BG_APP)
        win.resizable(False, False)

        tk.Label(
            win, text="💡  Règles du jeu",
            bg=BG_HEADER, fg="#FFFFFF",
            font=("Helvetica", 16, "bold"),
            padx=20, pady=14
        ).pack(fill=tk.X)

        frame = tk.Frame(win, bg=BG_APP)
        frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=16)

        rules = [
            ("🎯  Objectif",
             "Éclairer toutes les cases blanches de la grille en plaçant\n"
             "des ampoules."),
            ("⬛  Cases noires",
             "Les cases noires bloquent la lumière. Une ampoule\n"
             "ne peut pas être posée dessus."),
            ("🔢  Cases numérotées",
             "Un chiffre sur une case noire indique exactement combien\n"
             "d'ampoules doivent être placées dans les cases blanches\n"
             "directement adjacentes (haut, bas, gauche, droite)."),
            ("💡  Ampoules",
             "Une ampoule éclaire toute sa ligne et toute sa colonne\n"
             "jusqu'à ce qu'elle rencontre une case noire ou le bord."),
            ("🚫  Règle de conflit",
             "Deux ampoules ne peuvent pas se voir mutuellement.\n"
             "Elles ne doivent pas être sur la même ligne ou colonne\n"
             "sans case noire entre elles."),
            ("✅  Victoire",
             "La grille est résolue lorsque toutes les cases blanches\n"
             "sont éclairées ET qu'aucune règle n'est violée."),
        ]

        for title, body in rules:
            tk.Label(
                frame, text=title,
                bg=BG_APP, fg=BG_HEADER,
                font=("Helvetica", 12, "bold"),
                anchor="w"
            ).pack(fill=tk.X, pady=(10, 1))
            tk.Label(
                frame, text=body,
                bg=BG_APP, fg="#37474F",
                font=("Helvetica", 11),
                justify="left", anchor="w"
            ).pack(fill=tk.X, padx=8)

        BoutonPlat(win, "Fermer", win.destroy).pack(pady=16, padx=20, fill=tk.X)

    # ── Actions ───────────────────────────────────────────────────────────────

    def _ouvrir_generateur(self):
        """Ouvre la fenêtre de choix de difficulté / génération."""
        DialogGenerateur(self.root, self._charger_grille_generee)

    def _charger_grille_generee(self, puzzle: list):
        """
        Reçoit une grille générée (liste de listes), la sauvegarde dans un
        fichier temporaire, puis la charge exactement comme _ouvrir_fichier.
        """
        # Sauvegarde dans un fichier temporaire réutilisable
        dossier = _EXAMPLES_DIR
        os.makedirs(dossier, exist_ok=True)
        chemin_tmp = os.path.join(dossier, "_gen_courant.txt")

        with open(chemin_tmp, "w") as f:
            for ligne in puzzle:
                f.write(" ".join(ligne) + "\n")

        # Charger via le chemin (réutilise toute la logique existante)
        try:
            grid, rows, cols = analyser_grille(chemin_tmp)
        except Exception as e:
            messagebox.showerror("Erreur", str(e))
            return

        self.grid_path      = chemin_tmp
        self.grid           = grid
        self.rows           = rows
        self.cols           = cols
        self.user_bulbs     = set()
        self.solution_bulbs = set()
        self.mode           = "interactive"

        self._adapter_taille_case()
        self.btn_solve.definir_active(True)
        self.btn_check.definir_active(True)
        self.btn_reset.definir_active(True)

        self._reinitialiser_chronometre()
        self._demarrer_chronometre()

        self.status_var.set(
            f"Grille générée {rows}×{cols} — cliquez pour poser des ampoules."
        )
        self._effacer_resultats()
        self._ajouter_ligne_resultat(
            f"✨ Grille {rows}×{cols} générée automatiquement.", "#1565C0"
        )
        self._redessiner()

    def _ouvrir_fichier(self):
        path = filedialog.askopenfilename(
            title="Ouvrir une grille Light Up",
            filetypes=[("Fichiers texte", "*.txt"), ("Tous", "*.*")]
        )
        if not path:
            return
        try:
            grid, rows, cols = analyser_grille(path)
        except Exception as e:
            messagebox.showerror("Erreur de lecture", str(e))
            return

        self.grid_path      = path
        self.grid           = grid
        self.rows           = rows
        self.cols           = cols
        self.user_bulbs     = set()
        self.solution_bulbs = set()
        self.mode           = "interactive"

        self._adapter_taille_case()
        self.btn_solve.definir_active(True)
        self.btn_check.definir_active(True)
        self.btn_reset.definir_active(True)

        self._reinitialiser_chronometre()
        self._demarrer_chronometre()

        self.status_var.set(f"Grille {rows}×{cols} — cliquez pour poser des ampoules.")
        self._effacer_resultats()
        self._ajouter_ligne_resultat(f"Grille {rows}×{cols} chargée.", "#1565C0")
        self._redessiner()

    def _resoudre(self):
        if not self.grid:
            return
        self.btn_solve.definir_active(False)
        self.btn_check.definir_active(False)
        self._effacer_resultats()
        self._ajouter_ligne_resultat("Résolution en cours…", "#E65100")
        self.status_var.set("Résolution SAT en cours…")
        self.root.update_idletasks()
        threading.Thread(target=self._travail_resolution, daemon=True).start()

    def _travail_resolution(self):
        try:
            bulbs = resoudre_grille(self.grid_path)
        except Exception as e:
            self.root.after(0, self._erreur_resolution, str(e))
            return
        self.root.after(0, self._fin_resolution, bulbs)

    def _fin_resolution(self, bulbs):
        self.btn_solve.definir_active(True)
        self.btn_check.definir_active(True)
        self._effacer_resultats()

        if bulbs is None:
            self.status_var.set("Aucune solution — grille UNSAT.")
            self._ajouter_ligne_resultat("❌  UNSAT", ERR_COL)
            self._ajouter_ligne_resultat("Cette grille n'a pas de solution.", ERR_COL)
            messagebox.showinfo("UNSAT", "Cette grille n'a pas de solution.")
            return

        self.solution_bulbs = bulbs
        self.user_bulbs     = set()
        self.mode           = "solution"
        self._arreter_chronometre()
        elapsed = self.timer_var.get().replace("⏱  ", "")
        self.status_var.set(f"Solution trouvée — {len(bulbs)} ampoule(s).")
        self._ajouter_ligne_resultat("✅  Solution trouvée", OK_COL)
        self._ajouter_ligne_resultat(f"{len(bulbs)} ampoule(s) placée(s).", OK_COL)
        self._ajouter_ligne_resultat(f"⏱  Temps : {elapsed}", "#5C6BC0")
        self._redessiner()

    def _erreur_resolution(self, msg):
        self.btn_solve.definir_active(True)
        self.btn_check.definir_active(True)
        self._effacer_resultats()
        self._ajouter_ligne_resultat("❌  Erreur solveur", ERR_COL)
        self._ajouter_ligne_resultat(msg, ERR_COL)
        self.status_var.set("Erreur lors de la résolution.")

    def _verifier(self):
        if not self.grid:
            return
        bulbs  = self.user_bulbs if self.mode == "interactive" else self.solution_bulbs
        errors = self._erreurs(bulbs)
        whites = [k for k, v in self.grid.items() if v == "W"]
        lit    = _calculer_cases_eclairees(self.grid, self.rows, self.cols, bulbs)
        unlit  = [w for w in whites if w not in lit]

        self._effacer_resultats()

        if not errors and not unlit:
            self._arreter_chronometre()
            elapsed = self.timer_var.get().replace("⏱  ", "")
            self._ajouter_ligne_resultat("✅  Toutes les règles sont respectées !", OK_COL)
            self._ajouter_ligne_resultat(f"{len(bulbs)} ampoule(s), {len(whites)} cases éclairées.", OK_COL)
            self._ajouter_ligne_resultat(f"⏱  Temps : {elapsed}", "#5C6BC0")
            self.status_var.set("✅  Solution valide !")
        else:
            for msg in errors:
                self._ajouter_ligne_resultat(f"❌  {msg}", ERR_COL)
            if unlit:
                self._ajouter_ligne_resultat(f"⚠  {len(unlit)} case(s) non éclairée(s).", WARN_COL)
            self.status_var.set(f"{len(errors) + (1 if unlit else 0)} problème(s) détecté(s).")

        self._redessiner()

    def _reinitialiser(self):
        self.user_bulbs     = set()
        self.solution_bulbs = set()
        self.mode           = "interactive"
        self._reinitialiser_chronometre()
        self._demarrer_chronometre()
        self._effacer_resultats()
        self._ajouter_ligne_resultat("Grille réinitialisée.", "#1565C0")
        self.status_var.set("Réinitialisé — cliquez pour poser des ampoules.")
        self._redessiner()

    # ── Clic interactif ───────────────────────────────────────────────────────

    def _gerer_clic(self, event):
        if not self.grid or self.mode == "solution":
            return
        cx  = self.canvas.canvasx(event.x)
        cy  = self.canvas.canvasy(event.y)
        W   = self.cell_size
        col = int(cx // W)
        row = int(cy // W)          # ligne 0 en haut, comme dans _rectangle_case

        if not (0 <= row < self.rows and 0 <= col < self.cols):
            return
        if self.grid.get((row, col)) != "W":
            return

        pos = (row, col)
        if pos in self.user_bulbs:
            self.user_bulbs.discard(pos)
        else:
            self.user_bulbs.add(pos)

        self._redessiner()
        self._mettre_a_jour_statut_interactif()

    def _mettre_a_jour_statut_interactif(self):
        bulbs  = self.user_bulbs
        errors = self._erreurs(bulbs)
        whites = [k for k, v in self.grid.items() if v == "W"]
        lit    = _calculer_cases_eclairees(self.grid, self.rows, self.cols, bulbs)
        n_lit  = sum(1 for w in whites if w in lit)

        if errors:
            self.status_var.set("⚠  " + errors[0])
        else:
            self.status_var.set(
                f"{len(bulbs)} ampoule(s) — {n_lit}/{len(whites)} cases éclairées."
            )

    # ── Vérification des règles ───────────────────────────────────────────────

    def _conflits(self, bulbs: set) -> set:
        conflict = set()
        lst = sorted(bulbs)
        for i, (r1, c1) in enumerate(lst):
            for r2, c2 in lst[i+1:]:
                if r1 == r2:
                    if not any(self.grid.get((r1, c)) != "W"
                               for c in range(min(c1, c2)+1, max(c1, c2))):
                        conflict |= {(r1, c1), (r2, c2)}
                elif c1 == c2:
                    if not any(self.grid.get((r, c1)) != "W"
                               for r in range(min(r1, r2)+1, max(r1, r2))):
                        conflict |= {(r1, c1), (r2, c2)}
        return conflict

    def _erreurs(self, bulbs: set) -> list[str]:
        errors = []
        conflict = self._conflits(bulbs)
        if conflict:
            errors.append(f"{len(conflict)} ampoule(s) se voient mutuellement.")

        for (r, c), cell in self.grid.items():
            if isinstance(cell, int):
                adj = sum(1 for dr, dc in [(1,0),(-1,0),(0,1),(0,-1)]
                          if (r+dr, c+dc) in bulbs)
                if adj > cell:
                    errors.append(f"Case ({r},{c}) k={cell} : {adj} voisines (trop).")
        return errors

    def _cases_numerotees_invalides(self, bulbs: set) -> set:
        bad = set()
        for (r, c), cell in self.grid.items():
            if isinstance(cell, int):
                adj = sum(1 for dr, dc in [(1,0),(-1,0),(0,1),(0,-1)]
                          if (r+dr, c+dc) in bulbs)
                if adj > cell:
                    bad.add((r, c))
        return bad

    # ── Dessin ────────────────────────────────────────────────────────────────

    def _adapter_taille_case(self):
        if not self.rows or not self.cols:
            self.cell_size = 56
            return
        self.root.update_idletasks()
        w = self.canvas.winfo_width()  or 660
        h = self.canvas.winfo_height() or 560
        s = min(w // self.cols, h // self.rows)
        self.cell_size = max(CELL_MIN, min(CELL_MAX, s))

    def _gerer_redimensionnement(self, _=None):
        if self.grid:
            self._adapter_taille_case()
            self._redessiner()

    def _rectangle_case(self, r, c):
        # La ligne 0 est en haut, comme dans le fichier de grille.
        W  = self.cell_size
        x0 = c * W + PAD
        y0 = r * W + PAD
        return x0, y0, x0 + W - 2*PAD, y0 + W - 2*PAD

    def _centre_case(self, r, c):
        x0, y0, x1, y1 = self._rectangle_case(r, c)
        return (x0+x1)/2, (y0+y1)/2

    def _redessiner(self):
        self.canvas.delete("all")
        if not self.grid:
            return

        active   = self.solution_bulbs if self.mode == "solution" else self.user_bulbs
        conflict = self._conflits(active)
        bad_nums = self._cases_numerotees_invalides(active)
        lit      = _calculer_cases_eclairees(self.grid, self.rows, self.cols, active)

        W = self.cell_size
        self.canvas.configure(
            scrollregion=(0, 0, self.cols * W, self.rows * W)
        )

        # ── Cellules ──────────────────────────────────────────────────────────
        for (r, c), cell in self.grid.items():
            x0, y0, x1, y1 = self._rectangle_case(r, c)

            if cell == "W":
                if (r, c) in conflict:
                    fill = C_CONFLICT
                elif (r, c) in active:
                    fill = C_BULB_BG
                elif (r, c) in lit:
                    fill = C_LIT
                else:
                    fill = C_WHITE
                self.canvas.create_rectangle(
                    x0, y0, x1, y1, fill=fill, outline=C_BORDER, width=1
                )
            else:
                # Case noire (numérotée ou non)
                num_err = (r, c) in bad_nums
                fill    = "#B71C1C" if num_err else C_BLACK
                self.canvas.create_rectangle(
                    x0, y0, x1, y1, fill=fill, outline="#1A1A1A", width=1
                )
                if isinstance(cell, int):
                    cx, cy = (x0+x1)/2, (y0+y1)/2
                    fs = max(10, int(W * 0.38))
                    self.canvas.create_text(
                        cx, cy, text=str(cell),
                        fill=C_NUM, font=("Helvetica", fs, "bold")
                    )

        # ── Rayons ────────────────────────────────────────────────────────────
        self._dessiner_rayons(active)

        # ── Ampoules ──────────────────────────────────────────────────────────
        for pos in active:
            self._dessiner_ampoule(*pos, conflict=(pos in conflict))

    def _dessiner_rayons(self, bulbs: set):
        lw = max(2, self.cell_size // 16)
        for (r, c) in bulbs:
            cx, cy = self._centre_case(r, c)
            for dr, dc in [(1,0),(-1,0),(0,1),(0,-1)]:
                nr, nc         = r+dr, c+dc
                last_r, last_c = r, c
                while (0 <= nr < self.rows and 0 <= nc < self.cols
                       and self.grid.get((nr, nc)) == "W"):
                    last_r, last_c = nr, nc
                    nr += dr; nc += dc
                if (last_r, last_c) == (r, c):
                    continue
                tx, ty = self._centre_case(last_r, last_c)
                self.canvas.create_line(
                    cx, cy, tx, ty,
                    fill=C_RAY, width=lw, dash=(6, 3), capstyle=tk.ROUND
                )

    def _dessiner_ampoule(self, r, c, conflict=False):
        x0, y0, x1, y1 = self._rectangle_case(r, c)
        W  = self.cell_size
        cx, cy = (x0+x1)/2, (y0+y1)/2
        m  = W * 0.18

        ring_col = "#C62828" if conflict else C_BULB_RING
        self.canvas.create_oval(
            x0+m, y0+m, x1-m, y1-m,
            fill=C_BULB_RING if not conflict else "#FF5252",
            outline=ring_col,
            width=max(1, W//20)
        )
        # Éclats rayonnants
        r_in  = (W/2 - m) * 0.92
        r_out = r_in + max(3, W * 0.13)
        for deg in range(0, 360, 45):
            a = math.radians(deg)
            self.canvas.create_line(
                cx + r_in  * math.cos(a), cy + r_in  * math.sin(a),
                cx + r_out * math.cos(a), cy + r_out * math.sin(a),
                fill=ring_col, width=max(1, W//28)
            )


# ─────────────────────────────────────────────────────────────────────────────
def main():
    root = tk.Tk()
    app  = LightUpApp(root)
    if len(sys.argv) == 2 and os.path.isfile(sys.argv[1]):
        root.after(150, lambda: app._ouvrir_fichier())
    root.mainloop()


if __name__ == "__main__":
    main()
