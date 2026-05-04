"""
===================================
           PROJET LIGHT UP
===================================

Auteurs :
- Sarra Ouaddey
- Andrianina Rasoloarison
- Valentin Sauzede
- Princia Juanita Tokan

Convetions :
cases noires : #
cases numeroté : 1 -> 4
cases libres : .

chaque caractère doit être espacé par des espaces
afin que split fonctionne 

"""

from itertools import combinations

def recupere_grille(nom_fichier) :
    """
    recoit un fichier et renvoie la grille correspondante
    """

    grille = []

    f = open(nom_fichier,'r')

    for ligne in f :
        l = ligne.split() #". . ." devient ['.','.','.']
        grille.append(l)

    f.close()

    return grille

def creer_numero_cases (grille) :

    """
    donne un numero a chaque case
    . . .
    . # .
    . . .

    sera numeroté :

    1 2 3
    4 # 6
    7 8 9
    
    dico = {x :(i,j) }
        
    """
    
    num_cases = {}
    k=1 #la numerotation des cases commence à 1 
    lg_ligne = len ( grille )
    lg_col = len ( grille[0] ) 
    
    for i in range(lg_ligne) :
        for j in range(lg_col) :
            if grille[i][j]=='.' :
                num_cases[k] = (i,j) # ex : case X a pour coordonnee ( i , j )
                k+=1
                
    return num_cases

#=======RECONNAISSANCE DES CASES VOISINES ==============

def creer_inverse_num_cases(num_cases):
    """
    num_cases est un dico 
    { (i,j): cle }


    num_cases = {1:(0,0), 2:(0,1)} 
    inv_dico = {(0,0):1, (0,1):2}

    
    """
    dico = {}
    for cle in num_cases : 
        dico[num_cases[cle]] = cle
    return dico

def voisin_cases (dico_case , case_num ,grille, inv_dico ) :
    """
    recoit le dico des cases, et renvoie les cases qui peuvent etre
    eclairee     

    on veut connaitre les voisins eclairables de case_num 
    
    . . .  les cases eclairable  . . . 
    . # .  de la case 3 sont         .
    . . #

    """
    (i, j) = dico_case[case_num]
    liste_nums = [case_num]
    
    # Gauche
    jj = j - 1
    while jj >= 0 and grille[i][jj] == '.':
        liste_nums.append(inv_dico[(i, jj)])
        jj -= 1
    
    # Droite  
    jj = j + 1
    while jj < len(grille[0]) and grille[i][jj] == '.':
        liste_nums.append(inv_dico[(i, jj)])
        jj += 1
    
    # Haut
    ii = i - 1
    while ii >= 0 and grille[ii][j] == '.':
        liste_nums.append(inv_dico[(ii, j)])
        ii -= 1
    
    # Bas
    ii = i + 1
    while ii < len(grille) and grille[ii][j] == '.':
        liste_nums.append(inv_dico[(ii, j)])
        ii += 1
    
    return sorted(set(liste_nums))

def genere_clauses_eclairage(dico_case, grille, inv_dico):
    """
    Clauses de couverture: chaque case éclairée par au moins une visible
    """
    toutes_clauses = []
    for case in range(1, len(dico_case)+1):
        voisins = voisin_cases(dico_case, case, grille, inv_dico)
        toutes_clauses.append(voisins + [0])
    return toutes_clauses

#================== NON CONFLIT ================ 
def genere_clauses_non_conflit(dico_case, grille, inv_dico):
    """
    Génère TOUTES les clauses ¬Lc ∨ ¬Ld pour paires visibles c < d
    """
    toutes_clauses = []
    for case in range(1, len(dico_case)+1):
        voisins = voisin_cases(dico_case, case, grille, inv_dico)
        for v in voisins:
            if case < v:  # Anti-symétrie
                toutes_clauses.append([-case, -v, 0])
    return toutes_clauses

#================== CASES NOIRES NUMEROTEE ================

def recupere_voisin_ortho (i, j , grille, inv_dico ):
    """
    recoit une case de (i,j) numerotée et une grille et
    renvoie les voisins
    haut bas gauche et droite s'ils existent
    
    """
    voisins_ortho = []
    dirs = [(-1,0),(1,0),(0,-1),(0,1)]  # haut, bas, gauche, droite
    for di,dj in dirs:
        ni, nj = i+di, j+dj
        if 0<=ni<len(grille) and 0<=nj<len(grille[0]) and grille[ni][nj]=='.':
            voisins_ortho.append(inv_dico[(ni,nj)])
    return sorted(set(voisins_ortho))

def genere_clauses_numerique(k, voisins_ortho):
    """
    Là on traite chaque cas où une case est numerotée
    et combien de voisin elle a pourtant
    et donc quelle est la condition a satisfaire
    
    exemple : si elle est nuumerotée a 4
    la condition a satisfaire est
    v1 et v2 et v3 et v4 allumée
    
    """
    toutes_clauses = []  # Liste de clauses
    m = len(voisins_ortho)
    
    if k == 0:
        for v in voisins_ortho:
            toutes_clauses.append([-v, 0])  # Une clause par voisin: ¬v
    
    elif k == m :
        for v in voisins_ortho:
            toutes_clauses.append([v, 0])
        
    elif k == 1:
        #au moins 1
        l=[]
        for v in voisins_ortho :
            l.append(v)
        l.append(0)
        toutes_clauses.append(l)
        
        #au plus 1 
        for i in range(m):
            for j in range(i+1, m):
                toutes_clauses.append([-voisins_ortho[i], -voisins_ortho[j], 0])
    
    elif k == 2:
        #au moins 2
        for groupe in combinations(voisins_ortho, m - 1):
            toutes_clauses.append(list(groupe) + [0])

        
        #au plus 2 : pour chaque triplet au moins 1 des 3 est faux
        for i1 in range(m):
            for i2 in range(i1+1, m):
                for i3 in range(i2+1, m):  # Triplet unique i1<i2<i3
                    vi=voisins_ortho[i1]
                    vj=voisins_ortho[i2]
                    vk=voisins_ortho[i3]
                    toutes_clauses.append([-vi ,-vj, -vk,0])
                
    elif k == 3:
        #au moins 3
        for groupe in combinations(voisins_ortho, m - 2):
            toutes_clauses.append(list(groupe) + [0])
                    
        #au plus 3 : au moins 1 des 4 est faux 
        clause = []
        for v in voisins_ortho :
            clause.append(-v)
        clause.append(0)
        toutes_clauses.append(clause)
    
    return toutes_clauses  # Retourne [[clause1], [clause2], ...]
            
          
