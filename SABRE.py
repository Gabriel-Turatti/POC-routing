from copy import deepcopy
import time

class DAG():
    def __init__(self, V, Vq, Edag, Edep):
        self.V = V
        self.Vq = Vq # list of two-qubit gates, [[a, b], [a, b], [a, b], ...] With a, b being the corresponding circuit lines of that gate for q1 and q2.
        self.Edag = Edag # Arestas apontando para os gates que dependem dele, como a DAG normalmente seria construida, g1 -> g5, significa que g1 precisa ser executado antes de g5
        self.Edep = Edep # Arestas inversas, para facilitar a busca por dependência. g5 -> g1 significa que g5 depende de g1.
    def get_front(self):
        front = []
        for v in self.V:
            if self.Edep[v] == []:
                front.append(v)
        return front
    def get_extended(self, lookahead):
        front = self.get_front()
        tempExtended = []
        extended = []

        for gate in front:
            for gate2 in self.Edag[gate]:
                if gate2 not in extended:
                    extended.append(gate2)
                if gate2 not in tempExtended:
                    tempExtended.append(gate2)
        
        k = 1
        while k < lookahead:
            k += 1
            newTempExtended = []
            for gate in tempExtended:
                for gate2 in self.Edag[gate]:
                    if gate2 not in newTempExtended:
                        newTempExtended.append(gate2)
                    if gate2 not in extended:
                        extended.append(gate2)
            tempExtended = newTempExtended

        return extended
    def remove_gate(self, g):
        for v in self.Edag[g]:
            self.Edep[v].remove(g)
        self.Edag[g] = []
        self.V.remove(g)

    def __str__(self):
        string = ""
        string += '-----\n'
        string += "Edag: \n"
        for v in self.V:
            string += str(self.Edag[v])
            string += '\n'
        string += "Edep: \n"
        for v in self.V:
            string += str(self.Edep[v])
            string += '\n'
        string += '-----\n'
        return string
    def reverse(self):
        return DAG(self.V, self.Vq, deepcopy(self.Edep), deepcopy(self.Edag))



def floyd_warshall(graph):
    V = len(graph)

    # Add all vertices one by one to
    # the set of intermediate vertices.
    for k in range(V):

        # Pick all vertices as source one by one
        for i in range(V):

            # Pick all vertices as destination
            # for the above picked source
            for j in range(V):

                # If vertex k is on the shortest path from
                # i to j, then update the value of graph[i][j]

                if graph[i][j] > (graph[i][k] + graph[k][j]):
                    graph[i][j] = graph[i][k] + graph[k][j]




def H(DAG, D, M, lookahead, W):
    front = DAG.get_front()
    extended = DAG.get_extended(lookahead)
    priceF = 0

    for gate in front:
        Q1 = M[DAG.Vq[gate][0]]
        Q2 = M[DAG.Vq[gate][1]]
        priceF += D[Q1][Q2]
    priceF = priceF/len(front)


    priceE = 0
    for gate in extended:
        Q1 = M[DAG.Vq[gate][0]]
        Q2 = M[DAG.Vq[gate][1]]
        priceE += D[Q1][Q2]
    sizeE = len(extended)
    if sizeE > 0:
        priceE = priceE*W/sizeE
    else:
        priceE = 0

    return (priceE + priceF)



def swapApply(M, rM, swap):
    Q1 = swap[0]
    Q2 = swap[1]
    l1 = rM[Q1]
    l2 = rM[Q2]
    
    if l1 == -1:
        for key in M:
            if M[key] == -1:
                l1 = key
    if l2 == -1:
        for key in M:
            if M[key] == -1:
                l2 = key
    
    rM[Q2] = l1
    rM[Q1] = l2
    M[l1] = Q2
    M[l2] = Q1


def SABRE(M, rM, D, DAGG, C, lookahead, W, delta):
    # M = give a line, it will return a physical qubit
    # rM = give a physical qubit, it will return you a line


    decay = [1]*len(D)
    F = DAGG.get_front()
    limit = len(C)
    shift = 0
    while F != []:
        execute_gate_list = []
        for gate in F:
            
            # Distance between two qubits that need to interact in a CNOT.
            # "if gate can be executed on device"/"map lines to available qubits"
            l1 = DAGG.Vq[gate][0]
            l2 = DAGG.Vq[gate][1]
            Q1 = M[l1]
            Q2 = M[l2]
            if Q1 == -1 and Q2 == -1:
                for key in D.V:
                    if rM[key] == -1:
                        Q1 = key
                        M[l1] = Q1
                        rM[Q1] = l1
                        break
            if Q1 != -1 and Q2 == -1:
                minD = 999999999
                place = -1
                for key in D.V:
                    if D[Q1][key] <= minD and rM[key] == -1:
                        place = key
                        minD = D[Q1][key]
                Q2 = place
                M[l2] = Q2
                rM[Q2] = l2
            if Q1 == -1 and Q2 != -1:

                minD = 999999999
                place = -1
                for key in D.V:
                    if D[Q2][key] <= minD and rM[key] == -1:
                        place = key
                        minD = D[Q2][key]
                
                Q1 = place
                M[l1] = Q1
                rM[Q1] = l1



            if D[Q1][Q2] == 1:
               execute_gate_list.append(gate)
        if execute_gate_list != []: # Execute possible gates
            for gate in execute_gate_list:
                DAGG.remove_gate(gate)
            F = DAGG.get_front()
            continue
        else: # Insert SWAP
            score = {}

            # Obtain SWAPs
            SWAP_candidate_list = []
            for gate in F:
                l1 = DAGG.Vq[gate][0]
                l2 = DAGG.Vq[gate][1]
                Q1 = M[l1]
                Q2 = M[l2]

                for v in D.V:
                    if D[Q1][v] == 1:
                        SWAP_candidate_list.append([Q1, v, DAGG.Vq[gate][2]]) # physical qubits
                    if D[Q2][v] == 1:
                        SWAP_candidate_list.append([Q2, v, DAGG.Vq[gate][2]])



            # Evaluate swaps
            s = 0
            for swap in SWAP_candidate_list:
                swapApply(M, rM, swap)

                score[s] = H(DAGG, D, M, lookahead, W)*max(decay[swap[0]], decay[swap[1]]) # Evaluate it
                s += 1

                swapApply(M, rM, swap)
            

            # Find the SWAP with minimal score
            record = 9999999
            min_swap = 0
            for key in score:
                if score[key] < record:
                    min_swap = key
                    record = score[key]
            swap = SWAP_candidate_list[min_swap]
            swapApply(M, rM, swap)
            decay[swap[0]] += delta
            decay[swap[1]] += delta

            swap = SWAP_candidate_list[min_swap]
            # print(f"{(swap[2]+shift)}/{limit}")

            c1 = ['']*len(D)
            c1[rM[swap[0]]] = '%'
            c1[rM[swap[1]]] = '%'
            C[swap[2]+shift:swap[2]+shift] = [c1]
            shift += 1 # Basically the amount of Swaps

    print(f"Total Swaps inserted: {shift}")



def SABRE_capsule(C, G):
    # Construct mapping structure
    mapping = {} # Give it a line, and it will tell you the qubit.
    reverse_mapping = {} # Give it a qubit, and it will tell you the line.
    lines = len(C[0])
    for l in range(len(G)):
        mapping[l] = -1
        reverse_mapping[l] = -1


    # prepare reverses
    C1 = deepcopy(C)
    rC = deepcopy(C)
    rC.reverse()
    # rDAG = circuitDAG.reverse()
    mapping1 = deepcopy(mapping)
    reverse_mapping1 = deepcopy(reverse_mapping)



    # Get that DAG
    Ls = [-1]*lines
    V = []
    Vq = []
    Edag = {}
    Edep = {}
    g = 0
    column = 0
    for line in C:
        notSingle = False
        affected = [False]*lines
        qg = 0
        for gate in line:
            if gate != "":
                affected[qg] = True
            if gate in ["rxx", "rzz", "cx", "c"]:
                notSingle = True
            qg += 1
        if notSingle:
            V.append(g)
            gate_q = []
            Edag[g] = []
            Edep[g] = []
            for q in range(lines):
                if affected[q]:
                    gate_q.append(q)
                    if Ls[q] != -1:
                        if g not in Edag[Ls[q]]:
                            Edag[Ls[q]].append(g)
                        if Ls[q] not in Edep[g]:
                            Edep[g].append(Ls[q])

                    if affected[q]:
                        Ls[q] = g
            g += 1
            gate_q.append(column)
            Vq.append(gate_q)
        column += 1
    circuitDAG = DAG(deepcopy(V), deepcopy(Vq), deepcopy(Edag), deepcopy(Edep))
    circuitDAG2 = DAG(deepcopy(V), deepcopy(Vq), deepcopy(Edag), deepcopy(Edep))
    

    sizeOfInteraction = len(V)
    sizeOfCircuit = len(C)
    # Get that Reverse DAG
    Ls = [-1]*lines
    V = []
    Vq = []
    Edag = {}
    Edep = {}
    g = 0
    column = 0
    for line in rC:
        notSingle = False
        affected = [False]*lines
        qg = 0
        for gate in line:
            if gate != "":
                affected[qg] = True
            if gate in ["rxx", "rzz", "cx", "c"]:
                notSingle = True
            qg += 1
        if notSingle:
            V.append(g)
            gate_q = []
            Edag[g] = []
            Edep[g] = []
            for q in range(lines):
                if affected[q]:
                    gate_q.append(q)
                    if Ls[q] != -1:
                        if g not in Edag[Ls[q]]:
                            Edag[Ls[q]].append(g)
                        if Ls[q] not in Edep[g]:
                            Edep[g].append(Ls[q])

                    if affected[q]:
                        Ls[q] = g
            g += 1
            gate_q.append(column)
            Vq.append(gate_q)
        column += 1
    rDAG = DAG(V, Vq, Edag, Edep)



    # Transforma o grafo de conectividade num distance matrix, fechando os buracos de conexões inexistentes com conexões que ditam o custo da distância.
    # If you need to know which qubits were originally connected, é só olhar os que tem peso 1.
    floyd_warshall(G)


    # Chamada do método SABRE de fato
    # lookahead = int(input("SABRE's Lookahead: "))
    # W = float(input("Extended layer Weight: "))
    # delta = float(input("decay paramater: "))
    lookahead = 5
    W = 0.5
    delta = 0.001

    start = time.perf_counter()

    SABRE(mapping1, reverse_mapping1, G, circuitDAG, C1, lookahead, W, delta)
    SABRE(mapping1, reverse_mapping1, G, rDAG, rC, lookahead, W, delta)
    initmapping = deepcopy(mapping1)
    SABRE(mapping1, reverse_mapping1, G, circuitDAG2, C, lookahead, W, delta)

    end = time.perf_counter()
    timer = end-start





    swapsCreated = len(C) - sizeOfCircuit


    return initmapping, C, sizeOfCircuit, sizeOfInteraction, swapsCreated, timer



