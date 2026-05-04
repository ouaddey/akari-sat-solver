"""
Auteurs :
- Sarra Ouaddey
- Andrianina Rasoloarison
- Valentin Sauzede
- Princia Juanita Tokan
"""

from sat_solveur import * 
from projet_light_up import *

CNF_OUTPUT = "lightup.cnf"

def affiche(grille, inv_dico):
    """Affiche grille avec numéros des cases éclairables"""
    print("\n=== GRILLE NUMÉROTÉE ===")
    for i in range(len(grille)):
        ligne = []
        for j in range(len(grille[0])):
            if grille[i][j] == '.':
                num = inv_dico[(i,j)]
                ligne.append(f" {num:2d}")
            else:
                ligne.append(f"  {grille[i][j]}")
        print(' '.join(ligne))
    print()

def lire_dimacs ( nom_fichier ) :
    """
    on veut recuperer le nombre de clause et de variable dans un fichier
    dimacs 
    """
    with open( nom_fichier , 'r' ) as fichier :
        premiere_ligne = fichier.readline()   # lit UNE ligne
        # découpe par espaces -> ['p', 'cnf', '9', '25']
        parties = premiere_ligne.split()

        nb_vars = int(parties[2])   

        clauseS = []
        
        # après readline(), fichier continue depuis la 2e ligne    
        for ligne in fichier :
            
            # découper la ligne en entiers
            nombres = list(map(int, ligne.split())) 

            #par slicing on enleve le dernier element de chaque clause
            #car on n'a pas besoin du 0
            # vu que c'est v1 v2 ... vn 0 
            clause = nombres[:-1]
            
            clauseS.append(clause)

            
        return nb_vars, clauseS

def afficher_solution(assignation, dico_case, inv_dico , grille):

    print("\n=== SOLUTION ===")
    
    for i in range(len(grille)):
        ligne = []
        for j in range(len(grille[0])):
            if grille[i][j] == '.' :
                num = inv_dico[(i,j)]
                if assignation[num] == True :
                    ligne.append('A')
                else :
                    ligne.append('.')
            else :
                # case noire/numleroté on garde tel quel
                ligne.append(grille[i][j])
                
        print(' '.join(ligne))



def main():
    nom_fichier = input("Entrez le nom du fichier grille : ")
    grille = recupere_grille(nom_fichier)
    dico_case = creer_numero_cases(grille)
    inv_dico = creer_inverse_num_cases(dico_case)

    # Collecte TOUTES les clauses
    toutes_clauses = []

    # .extend car les fonction genere_... renvoie une liste de liste
    # et on souhaite mettre ensemble le contenu de tout les gennere_...

    # 1. Eclairage complète
    toutes_clauses.extend(genere_clauses_eclairage(dico_case, grille, inv_dico))

    # 2. Non-conflit
    toutes_clauses.extend(genere_clauses_non_conflit(dico_case, grille, inv_dico))

    # 3. Cases noires numérotées
    for i in range(len(grille)):
        for j in range(len(grille[0])):
            if grille[i][j] != '.' and grille[i][j] != '#':
                # car nos fonctions renvoie les clauses pour
                # une case noire , maintenant il faut le faire pour
                # toute les cases noires
                k = int(grille[i][j])
                voisins_ortho = recupere_voisin_ortho(i, j, grille, inv_dico)
                toutes_clauses.extend(genere_clauses_numerique(k, voisins_ortho))

    # affichage
    # ===== SAUVEGARDE DIMACS =====
    with open(CNF_OUTPUT, 'w') as f:
        print("p cnf", len(dico_case), len(toutes_clauses), file=f)
        for clause in toutes_clauses:
            print(*clause, file=f)
    print(f"Fichier {CNF_OUTPUT} créé !")

    nb_vars, clauseS = lire_dimacs(CNF_OUTPUT)
    assignation = walksat(clauseS, nb_vars, max_iter=100000, p=0.3)
    if assignation != None:
        afficher_solution(assignation, dico_case, inv_dico, grille)
    else:
        print("Pas de solution")


if __name__ == "__main__":
    main()
