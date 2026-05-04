import os
import sys
import unittest


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src")
if SRC not in sys.path:
    sys.path.insert(0, SRC)

from projet_light_up import (
    creer_inverse_num_cases,
    creer_numero_cases,
    genere_clauses_eclairage,
    genere_clauses_non_conflit,
    recupere_grille,
)


class TestEncodingAkari(unittest.TestCase):
    def test_grille_exemple_chargee_et_encodee(self):
        grille = recupere_grille("examples/grilles/01_tres_facile_5x5.txt")
        dico_case = creer_numero_cases(grille)
        inv_dico = creer_inverse_num_cases(dico_case)

        clauses_eclairage = genere_clauses_eclairage(dico_case, grille, inv_dico)
        clauses_non_conflit = genere_clauses_non_conflit(dico_case, grille, inv_dico)

        self.assertGreater(len(dico_case), 0)
        self.assertEqual(len(clauses_eclairage), len(dico_case))
        self.assertTrue(all(clause[-1] == 0 for clause in clauses_eclairage))
        self.assertTrue(all(clause[-1] == 0 for clause in clauses_non_conflit))


if __name__ == "__main__":
    unittest.main()
