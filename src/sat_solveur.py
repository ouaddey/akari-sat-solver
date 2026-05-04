"""

==================================================
================ SAT SOLVEUR =====================
==================================================

Auteurs :
- Sarra Ouaddey
- Andrianina Rasoloarison
- Valentin Sauzede
- Princia Juanita Tokan

"""

import random 

def evalue_clause ( clause , assignation ) :
    """
    clause est une liste de clause ex : [1 , -3 , 4]
    assignation est le dico avec les assignations :
    assignation : {1 : True , 2 : True , 3 : False... } 
    """
 
    for v in clause :
        if v > 0 and assignation[v] == True:
            return True
        elif v < 0 and assignation[-v] == False : 
            return True
    return False

def clauses_fausses(clauseS, assignation):
    """
    recoit des clauses et un dico d'assignation
    renvoie la liste des clauses qui sont fausse

    par exemple on a [ [a],[b],[c] ]
    si les clauses [a] et [c] vallent faux pour assignation
    alors on renvoie [ [a],[c] ]

    car on a une liste de clause separé par des "et"
    donc si on veut trouver une solution il faut que tout soit vrai

    sauf que pour les "et" dès qu'il y en a un qui est faux alors
    tout vaut faux

    donc on veut prendre tout les faux pour les mettres à vrai 
    """

    i=0
    lg = len ( assignation )
    fausses = []
    for clause in clauseS :
        if evalue_clause (  clause , assignation ) == False :
            fausses.append ( clause )
    return fausses


def choix_deterministe ( clause , clauseS , assignation ):
    """
    recoit une clause
    pour chaque litteral de la clause on va inverser son assignation

    si c'etait positif on met a negatif

    et on regarde combien de clause fausse il nous donne avec
    clauses_fausses ( clauseS, assignation )

    et on dira que la meilleure variable c'est le litteral avec qui on
    aura le plus petit nombre de clauses fausses

    et là ça nous fais un choix deterministe car on va l'inverser apres dans
    le sat solveur apres et ça sera plus pratique qu'un choix au hasard
    
    """
    meilleur_var = None
    meilleur_score = float ('inf')

    for litteral in clause :
        var = abs(litteral)

        #inverser pour tester le score 
        assignation[var] = not assignation[var]

        score = len( clauses_fausses (clauseS , assignation) )

        #on remet a sa valeur 
        assignation[var] = not assignation[var]

        if score < meilleur_score :
            meilleur_score = score
            meilleur_var = var

    return meilleur_var
    

def walksat (clauseS , nb_vars , max_iter = 100000 , p= 0.3) :

    """
    Sat solveur selon l'aide du sujet 
    """
    assignation = {}
    for i in range ( 1,nb_vars +1 ) :
        assignation[i] = random.choice([True,False])
        

    i=0
    
    # liste des clauses fausses : 
    l_clause_fausses = clauses_fausses ( clauseS , assignation )
    
    lg = len (l_clause_fausses)
    
    while lg > 0 and i < max_iter :
        
        #choisir une clause fausse au hasard : 
        clause = random.choice (l_clause_fausses )

        #avoir un nombre au hasard entre 0 et 1 
        x=random.random()

        if x<= p :
            y = random.choice ( clause ) 
        else :
            y = choix_deterministe ( clause , clauseS , assignation )
            
        #inverser l'assignation
        y = abs ( y ) 
        assignation[y] = not assignation[y] 

        l_clause_fausses = clauses_fausses ( clauseS , assignation )
        lg = len ( l_clause_fausses)
        i+=1
        
    if lg == 0 :
        return assignation
    else :
        return None 















    

            
