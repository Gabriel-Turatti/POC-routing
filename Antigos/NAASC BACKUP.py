from SABRE import *
import re
import copy
import random

# NAASC considers three otimizations:
    # C2q = two-qubit resynthesis
    # Ccommute1 = ??
    # Ccommute2 = ??

def getline(file):
    txt = file.readline()
    txt = txt[:-2] # Removes \n and ;
    return txt

class Node():
    def __init__(self, id, op, targets, theta = 0, ctargets = -1):
        self.next = []
        self.previous = []
        self.op = op
        self.theta = theta
        self.thetas = [theta]
        self.targets = targets # Which lines are affected
        self.ctargets = ctargets # Classic registers
        self.adaptedTargets = [] # Hardware qubits being affected, filled after circuit adaptation.
        self.id = id
        self.adapted = False





class DAGCircuit():
    def __init__(self):
        self.nodes = []
        self.front = []
        self.extended = []
        self.LastLine = []
        self.Q = 0
        self.C = 0

        self.initM = {}
        self.M = {} # Line -> Qubit
        self.rM = {}
        self.lastAdapted = {}
        self.nextid = 0


        self.lookAhead = 15
        self.W = 0.5
        self.delta = 0.001


        self.cancelUses = 1
    def configurate(self, lookAhead, W, delta, D):
        self.lookAhead = lookAhead
        self.W = W
        self.delta = delta
        self.D = D
        self.Q = len(self.D)
    def stats(self):
        Q1gate = 0
        Q2gate = 0
        depth = 0
        depthTracker = [0]*self.Q
        for node in self.nodes:
            if node.op == "barrier":
                continue
            elif len(node.targets) == 1:
                Q1gate += node.op.count('-') + 1
                depthTracker[node.targets[0]] += node.op.count('-') + 1
            elif len(node.targets) == 2:
                Q2gate += 1
                Q0 = node.targets[0]
                Q1 = node.targets[1]
                depthBig = max(depthTracker[Q0], depthTracker[Q1]) + 1
                depthTracker[Q0] = depthBig
                depthTracker[Q1] = depthBig
        depth = max(depthTracker)
        return [Q1gate+Q2gate, Q2gate, depth]

    def addNode(self, node, place = None): # "place" is the gate right after where the new gate will be
        
        # if node.targets[0] == 8 and node.theta == "-pi/256)" and node.id > 1800:
        #     print(node.id)
        if place:
            index = self.nodes.index(place)
            Qs = copy.deepcopy(node.targets)

            temp = index-1
            while temp != 0:
                nodePrevious = self.nodes[temp]
                temp -= 1
                for Q in nodePrevious.targets:
                    if Q in Qs:
                        for nodeNext in nodePrevious.next:
                            if Q in nodeNext.targets:
                                if node in node.next:
                                    print("ILEGAL!!")
                                node.next.append(nodeNext)
                                nodeNext.previous.remove(nodePrevious)
                                nodeNext.previous.append(node)
                                nodePrevious.next.remove(nodeNext)
                        if node in nodePrevious.next:
                            print("Prohibited!!")
                        nodePrevious.next.append(node)
                        node.previous.append(nodePrevious)
                        for Q2 in nodePrevious.targets:
                            if Q2 in Qs:
                                Qs.remove(Q2)
                        break
                if len(Qs) == 0:
                    break
            if temp == 0:
                Qs = copy.deepcopy(node.targets)
                for nodeNext in node.next:
                    for Q in nodeNext.targets:
                        if Q in Qs:
                            Qs.remove(Q)
                temp = index
                while temp < len(self.nodes):
                    if len(Qs) == 0:
                        break
                    nodeNext = self.nodes[temp]
                    temp += 1
                    for Q in nodeNext.targets:
                        if Q in Qs:
                            if node in node.next:
                                print("ILEGAL!!")
                            node.next.append(nodeNext)
                            nodeNext.previous.append(node)
                            for Q2 in nodeNext.targets:
                                if Q2 in Qs:
                                    Qs.remove(Q2)
                            break

            self.nodes.insert(index, node)
        else:
            self.nodes.append(node)
            front = True
            for q in node.targets:
                increase = (q+1)-len(self.LastLine)
                while increase > 0:
                    self.LastLine.append(None)
                    increase -= 1
                    self.Q += 1

                gateNode = self.LastLine[q]
                if gateNode:
                    front = False
                    node.previous.append(gateNode)
                    if node not in gateNode.next:
                        gateNode.next.append(node)
                self.LastLine[q] = node

            if front:
                self.front.append(node)



    def removeNode(self, i):
        node = self.nodes.pop(i)

        for Q in node.adaptedTargets:
            if node == self.lastAdapted[Q]:
                self.lastAdapted[Q] = None
                for node2 in node.previous:
                    if Q in node2.adaptedTargets:
                        self.lastAdapted[Q] = node2
                        break


        # Bug: Need to take next of next of next... to fill the hole.
        # if node.id == 60043:
        #     print("WEeeWOO")
        for nodePrevious in node.previous:
            nodePrevious.next.remove(node)
            for node2 in node.next:
                for Q in node2.targets:
                    if Q in nodePrevious.targets:
                        if node2 in nodePrevious.next:
                            print("Warning! NodePrevious is hungry")
                        nodePrevious.next.append(node2)
                        break

        for nodeNext in node.next:
            nodeNext.previous.remove(node)
            for node2 in node.previous:
                for Q in node2.targets:
                    if Q in nodeNext.targets:
                        if node2 in nodeNext.previous:
                            print("Warning! NodeNext is hungry")
                        nodeNext.previous.append(node2)
                        break


    def SwapInsert(self, direction, place = None): # inserts swaps, tries to bring it earlier in circuit to cancel with other cnots.
        # Direciton is a Physical qubit alignment
        if place:
            index = self.nodes.index(place)
        else:
            index = len(self.nodes)
        Q0, Q1 = direction # Relevant Physical Qubits
        # index -= 1 # Start trailing back searching gates for cancelation
        cancelation = False
        cost = 3
        while index != -1:
            # if self.cancelUses <= 0:
            #     break
            nodePrevious = self.nodes[index]
            if len(nodePrevious.adaptedTargets) == 0:
                index -= 1
                continue
            for Q in nodePrevious.adaptedTargets:
                if Q in direction:
                    break
            else:
                index -= 1
                continue

            blockage = False
            if nodePrevious.op == "barrier":
                for Q in nodePrevious.adaptedTargets:
                    if Q in direction:
                        blockage = True
                        break
            elif len(nodePrevious.adaptedTargets) == 2:
                if nodePrevious.op == "cx":
                    if nodePrevious.adaptedTargets == direction and False: # Found the cancelation cnot
                        cancelation = True
                        cost = 1
                        self.cancelUses -= 1
                        break
                    else: # Semantically checks if it is possible to swap previous cnots.
                        blockage = False
                        for Q in nodePrevious.adaptedTargets:
                            if Q in direction:
                                blockage = True
                        if blockage:
                            blockage = False
                            Q0g = nodePrevious.adaptedTargets[0]
                            Q1g = nodePrevious.adaptedTargets[1]
                            if Q0g == Q0:
                                if self.D[Q1][Q1g] <= 1:
                                    nodePrevious.adaptedTargets[0] = Q1
                                    # nodePrevious.targets[0] = self.rM[Q1]
                                else:
                                    blockage = True
                            elif Q0g == Q1:
                                if self.D[Q0][Q1g] <= 1:
                                    nodePrevious.adaptedTargets[0] = Q0
                                    # nodePrevious.targets[0] = self.rM[Q0]
                                else:
                                    blockage = True
                            if not blockage and Q1g == Q0:
                                if self.D[Q1][Q0g] <= 1:
                                    nodePrevious.adaptedTargets[1] = Q1
                                    # nodePrevious.targets[1] = self.rM[Q1]
                                else:
                                    blockage = True
                            elif Q1g == Q1:
                                if self.D[Q0][Q0g] <= 1:
                                    nodePrevious.adaptedTargets[1] = Q0
                                    # nodePrevious.targets[1] = self.rM[Q0]
                                else:
                                    blockage = True


                        if blockage:
                            index += 1
                            break
                elif nodePrevious.op == "rxx": # Unite with previous function
                    blockage = False
                    for Q in nodePrevious.adaptedTargets:
                        if Q in direction:
                            blockage = True
                    if blockage:
                        blockage = False
                        Q0g = nodePrevious.adaptedTargets[0]
                        Q1g = nodePrevious.adaptedTargets[1]
                        if Q0g == Q0:
                            if self.D[Q1][Q1g] <= 1:
                                nodePrevious.adaptedTargets[0] = Q1
                                nodePrevious.targets[0] = self.rM[Q1]
                            else:
                                blockage = True
                        elif Q0g == Q1:
                            if self.D[Q0][Q1g] <= 1:
                                nodePrevious.adaptedTargets[0] = Q0
                                nodePrevious.targets[0] = self.rM[Q0]
                            else:
                                blockage = True
                        if not blockage and Q1g == Q0:
                            if self.D[Q1][Q0g] <= 1:
                                nodePrevious.adaptedTargets[1] = Q1
                                nodePrevious.targets[1] = self.rM[Q1]
                            else:
                                blockage = True
                        elif Q1g == Q1:
                            if self.D[Q0][Q0g] <= 1:
                                nodePrevious.adaptedTargets[1] = Q0
                                nodePrevious.targets[1] = self.rM[Q0]
                            else:
                                blockage = True
                elif nodePrevious.op == "swap":
                    pass
                else:
                    raise TypeError(f"New operation not identified: {nodePrevious.op}")
            elif len(nodePrevious.adaptedTargets) == 1:
                pass
                # Single Qubit gate, just change it's place, it doesn't impact the circuit
                # Q = nodePrevious.adaptedTargets[0]
                # if Q == Q0:
                #     nodePrevious.adaptedTargets[0] = Q1
                #     # nodePrevious.targets[0] = self.rM[Q1]
                # elif Q == Q1:
                #     nodePrevious.adaptedTargets[0] = Q0
                #     # nodePrevious.targets[0] = self.rM[Q0]

            if blockage:
                index += 1
                break
            index -= 1

        if index == 0 and False:
            return -99

        place = self.nodes[index]







        # stunned = [] # Don't change a gate twice in the swap
        # for Q in direction:
        #     if Q == Q0: Qnew = Q1
        #     if Q == Q1: Qnew = Q0
        #     nodeBack = self.lastAdapted[Q]
            
        #     indexNode = self.nodes.index(nodeBack)
        #     indexPlace = self.nodes.index(place)
        #     while indexNode > indexPlace: # Possible bug if a cnot has both qubits inside direction, shouldn't happen because it would not be front layer, but i can't prove it
        #         if nodeBack.id == 25:
        #             print("Break down break down")
        #         if nodeBack not in stunned:
        #             nodeBack.adaptedTargets.remove(Q)
        #             nodeBack.adaptedTargets.append(Qnew)
        #             stunned.append(nodeBack)
        #         for nodeBackBack in nodeBack.previous:
        #             if Q in nodeBackBack.adaptedTargets:
        #                 newBack = nodeBackBack
        #                 break
        #         self.lastAdapted[Q] = newBack
        #         nodeBack = newBack
        # for Q in direction:
        #     for nodeBack in stunned:
        #         if Q not in nodeBack.adaptedTargets:
        #             continue
                
        #         indexNode = self.nodes.index(nodeBack)
        #         indexLast = self.nodes.index(self.lastAdapted[Q])
        #         if not self.lastAdapted[Q] or indexNode > indexLast:
        #             self.lastAdapted[Q] = nodeBack

        
        # Weird bug fixxer (REALLY SUBOPTIMAL, to-do make it better)
        i = index+1
        while i < len(self.nodes):
            node2 = self.nodes[i]
            if Q0 in node2.adaptedTargets:
                qn = node2.adaptedTargets.index(Q0)
                node2.adaptedTargets[qn] = Q1
            i += 1
        i = index+1
        while i < len(self.nodes):
            node2 = self.nodes[i]
            if Q1 in node2.adaptedTargets:
                qn = node2.adaptedTargets.index(Q1)
                node2.adaptedTargets[qn] = Q0
            i += 1








        # print(direction)

        if cancelation:
            self.removeNode(index)
            place = self.nodes[index]
        else:
            nodeCnot = Node(self.nextid, 'cx', copy.deepcopy(direction))
            nodeCnot.adaptedTargets = copy.deepcopy(direction)
            nodeCnot.targets = [self.rM[x] for x in nodeCnot.adaptedTargets]
            nodeCnot.adapted = True
            # self.nextid += 1
            # self.addNode(nodeCnot, place)



        nodeCnot = Node(self.nextid, 'cx', copy.deepcopy(direction[::-1]))
        nodeCnot.adaptedTargets = copy.deepcopy(direction[::-1])
        nodeCnot.targets = [self.rM[x] for x in nodeCnot.adaptedTargets]
        nodeCnot.adapted = True
        # self.nextid += 1
        # self.addNode(nodeCnot, place)



        nodeCnot = Node(self.nextid, 'cx', copy.deepcopy(direction))
        nodeCnot.adaptedTargets = copy.deepcopy(direction)
        nodeCnot.targets = [self.rM[x] for x in nodeCnot.adaptedTargets]
        nodeCnot.adapted = True
        # self.nextid += 1
        # self.addNode(nodeCnot, place)


        nodeWarning = Node(self.nextid, "swap", copy.deepcopy(direction), 0, -2)
        nodeWarning.adaptedTargets = copy.deepcopy(direction)
        nodeWarning.targets = [self.rM[x] for x in nodeWarning.adaptedTargets]
        nodeWarning.adapted = True
        self.nextid += 1
        self.addNode(nodeWarning, place)


        return cost





    def resolveNode(self, node):
        node.adapted = True
        for Q in node.adaptedTargets: # Keep updated "Farthes gate adapted" for each qubit
            indexNode = self.nodes.index(node)
            if not self.lastAdapted[Q]:
                indexLast = -1
            else:
                indexLast = self.nodes.index(self.lastAdapted[Q])
            if indexNode > indexLast:
                self.lastAdapted[Q] = node


        self.front.remove(node)
        for nodeNext in node.next:
            include = True
            for nodePrevious in nodeNext.previous:
                if not nodePrevious.adapted:
                    include = False
            if include:
                self.front.append(nodeNext)
                if nodeNext.adapted:
                    self.resolveNode(nodeNext)
    def qasm_to_dag(self, file):
        with open(file, 'r') as f:
            # pre-processor, removes trash
            while True:
                line = getline(f)
                if line == "OPENQASM 2.0":
                    break
            

            # processor
            QuantumRegisters = {}
            ClassicRegisters = {}
            Q = 0
            quid = 0
            cid = 0
            gateid = 0
            while True:
                try:
                    line = getline(f)
                    if line == '':
                        break
                except EOFError:
                    break
                command = re.split(r'[ ,]', line) # This is a regex for breaking the line when SPACE or COMMA are found.
                if command[0] == "include":
                    continue
                elif command[0] == "qreg":
                    command[1] = command[1].strip(']')
                    name, qtd = command[1].split('[')
                    qtd = int(qtd)
                    Q += qtd
                    QuantumRegisters[name] = [0]*qtd
                    for i in range(qtd):
                        QuantumRegisters[name][i] = quid
                        quid += 1
                    continue
                elif command[0] == "creg":
                    command[1] = command[1].strip(']')
                    name, qtd = command[1].split('[')
                    qtd = int(qtd)
                    Q += qtd
                    ClassicRegisters[name] = [0]*qtd
                    for i in range(qtd):
                        ClassicRegisters[name][i] = cid
                        cid += 1
                    continue

                    

                theta = 0
                if command[0] not in ["sx", "id", "x", "z", "y", "h", "cx", "rxx", "rzz", "barrier", "measure"]:
                    gate, theta = command[0].split('(')
                else:
                    gate = command[0]
                if gate in ["rxx", "rzz", "cx"]:
                    command[1] = command[1].strip(']')
                    name, index = command[1].split('[')
                    index = int(index)
                    q1 = QuantumRegisters[name][index]

                    command[2] = command[2].strip(']')
                    name, index = command[2].split('[')
                    index = int(index)
                    q2 = QuantumRegisters[name][index]
                    node = Node(gateid, gate, [q1, q2], theta)
                    self.addNode(node)
                    gateid += 1
                    continue
                elif gate in ["rz", "ry", "rx", "sx", "x", "z", "y", "h"]:
                    command[1] = command[1].strip(']')
                    name, index = command[1].split('[')
                    index = int(index)
                    q1 = QuantumRegisters[name][index]
                    node = Node(gateid, gate, [q1], theta)
                    self.addNode(node)
                    gateid += 1
                    continue
                elif gate in ["barrier"]:
                    qubits = []
                    i = 1
                    while i < len(command): # Breaks barrier q[1], q[2], q[3] into [barrier, q[1], q[2], q[3]] into [q, 1], [q, 2]
                        qubit = command[i]
                        qubit = qubit.strip(']')
                        name, index = qubit.split('[')
                        index = int(index)
                        q = QuantumRegisters[name][index]
                        i += 1
                        qubits.append(q)

                    node = Node(gateid, gate, qubits, 0)
                    self.addNode(node)
                    gateid += 1
                    continue
                elif gate in ["measure"]:
                    # measure q[0] -> meas[0];
                    # [measure, q[0], ->, meas[0]]


                    command[1] = command[1].strip(']')
                    name, index = command[1].split('[')
                    index = int(index)
                    q1 = QuantumRegisters[name][index]

                    command[3] = command[3].strip(']')
                    name, index = command[3].split('[')
                    index = int(index)
                    c1 = ClassicRegisters[name][index]
                    node = Node(gateid, gate, [q1], 0, c1)
                    self.addNode(node)
                    gateid += 1
                    continue
                else:
                    raise TypeError(f"New operation not identified: {gate}")

        Qs = 0
        Cs = 0
        for qreg in QuantumRegisters:
            for q in QuantumRegisters[qreg]:
                Qs += 1
        for creg in ClassicRegisters:
            for c in ClassicRegisters[creg]:
                Cs += 1
        self.Q = Qs
        self.C = Cs
        self.nextid = gateid
        self.calculateExtended()
    def dag_to_qasm(self, file):


        TrueLens = copy.deepcopy(self.initrM)
        # 408621573
        # 154806372


        with open(file, 'w') as f:
            f.write("OPENQASM 2.0;\n")
            f.write(f"qreg q[{self.Q}];\n")
            f.write(f"creg c[{self.C}];\n")
            for node in self.nodes:
                if node.op == "swap":
                    Q0, Q1 = node.adaptedTargets
                    bucket = TrueLens[Q0]
                    TrueLens[Q0] = TrueLens[Q1]
                    TrueLens[Q1] = bucket
                    f.write(f"// SWAP: {Q0}/{Q1}\n")
                    continue
                i = 0
                while i < len(node.adaptedTargets):
                    node.adaptedTargets[i] = TrueLens[node.adaptedTargets[i]]
                    i += 1



                operations = []
                if '-' in node.op:
                    ops = node.op.split('-')
                    i = 0
                    while i < len(ops):
                        op = ops[i]
                        operations.append([op, node.thetas[i]])
                        i += 1
                else:
                    operations.append([node.op, node.theta])
                for op in operations:
                    if op[0] == "measure":
                        f.write(f"{op[0]} q[{node.adaptedTargets[0]}] -> c[{node.ctargets}]")
                    else:
                        if op[1] == 0:
                            f.write(f"{op[0]} ")
                        else:
                            f.write(f"{op[0]}({op[1]} ")
                        first = True
                        for Q in node.adaptedTargets:
                            if not first:
                                f.write(",")
                            first = False
                            f.write(f"q[{Q}]")
                    f.write(";\n")
            
            
            
            # f.write(f"// line -> physical\n")
            # for i in range(self.Q):
            #     f.write(f"// {i} -> {self.M[i]}\n")


    def validate(self):
        for node in self.nodes:
            if not node.adapted:
                raise ZeroDivisionError("WHAT??? Not Adapted!")
            if len(node.adaptedTargets) == 2 and node.op != "barrier":
                Q0 = node.adaptedTargets[0]
                Q1 = node.adaptedTargets[1]
                if self.D[Q0][Q1] == 1:
                    continue
                else:
                    raise TypeError(f"Invalid Mapping!") 

        print("All good!")
        return True
    def calculateExtended(self):
        temp = self.lookAhead
        extendedTotal = [] # All layers except the front layer: 2, 3, 4, ..., N
        extendedN = self.front # Current Layer of gates N
        extendedN1 = [] # Next Layer (N+1) of gates that have dependencies on layer N
        while temp > 0:
            temp -= 1

            for node in extendedN:
                for node2 in node.next:
                    if node2 not in extendedN1:
                        extendedN1.append(node2)
                    if node2 not in extendedTotal:
                        extendedTotal.append(node2)

            extendedN = extendedN1
            extendedN1 = []

        self.extended = extendedTotal
    def manager(self, D):
        self.pass_Optimize1qGates()
        
        floyd_warshall(D)

        randomMap = []

        mapp = [X for X in range(self.Q)]
        random.seed(1406)
        random.shuffle(mapp)

        for i in range(self.Q):
            self.M[i] = mapp[i]
        for i in D.V:
            self.rM[i] = mapp.index(i)
            self.lastAdapted[i] = None
        self.initM = copy.deepcopy(self.M)
        self.initrM = copy.deepcopy(self.rM)
        self.run_nassc()
    def pass_Optimize1qGates(self): # Merges 1-gates, ignores 2-gates
        lastRelevantNode = [None]*len(self.LastLine)
        for node in self.nodes:
            if len(node.targets) == 1 and node.op != "barrier":
                Q = node.targets[0]
                if lastRelevantNode[Q]:
                    lastRelevantNode[Q].op += '-' + node.op
                    lastRelevantNode[Q].thetas.append(node.theta)
                    node.id = -1
                else:
                    lastRelevantNode[Q] = node
            else:
                for Q in node.targets:
                    lastRelevantNode[Q] = None

        i = 0
        while i < len(self.nodes):
            if self.nodes[i].id == -1:
                self.removeNode(i)
                i -= 1
            i += 1


    def run_nassc(self):
        decay = [1]*self.Q

        swapCount = 0
        swapCost = 0
        while self.front != []:
            execute_gate_list = []
            for node in self.front:
                # if node.id == 1938:
                #     print("Stop!")
                if len(node.targets) == 1 or node.op == "barrier":
                    execute_gate_list.append(node)
                elif len(node.targets) == 2:
                    l1 = node.targets[0]
                    l2 = node.targets[1]
                    Q1 = self.M[l1]
                    Q2 = self.M[l2]

                    if Q1 == -1 and Q2 == -1:
                        for key in self.D.V:
                            if self.rM[key] == -1:
                                Q1 = key
                                self.M[l1] = Q1
                                self.rM[Q1] = l1
                                break
                    if Q1 != -1 and Q2 == -1:
                        minD = 999999999
                        place = -1
                        for key in self.D.V:
                            if self.D[Q1][key] <= minD and self.rM[key] == -1:
                                place = key
                                minD = self.D[Q1][key]
                        Q2 = place
                        self.M[l2] = Q2
                        self.rM[Q2] = l2
                    if Q1 == -1 and Q2 != -1:

                        minD = 999999999
                        place = -1
                        for key in self.D.V:
                            if self.D[Q2][key] <= minD and self.rM[key] == -1:
                                place = key
                                minD = self.D[Q2][key]
                        
                        Q1 = place
                        self.M[l1] = Q1
                        self.rM[Q1] = l1


                    if self.D[Q1][Q2] == 1:
                        execute_gate_list.append(node)



            if execute_gate_list != []: # Execute gates which are ready to be executed
                for node in execute_gate_list:
                    # if node.id % 5000 == 0:
                    #     Q0 = random.randrange(0, 8)
                    #     Q1 = random.randrange(0, 8)
                    #     if Q0 != Q1:
                    #         self.SwapInsert([Q0, Q1], node)
                    #         swapApply(self.M, self.rM, [Q0, Q1])
                    
                    # if node.id == 20000:
                    #     Q0 = 1
                    #     Q1 = 7
                    #     if Q0 != Q1:
                    #         self.SwapInsert([Q0, Q1], node)
                    #         swapApply(self.M, self.rM, [Q0, Q1])
                    # if node.id == 25:
                    #     Q0 = 7
                    #     Q1 = 4
                    #     self.SwapInsert([Q0, Q1], node)
                    #     swapApply(self.M, self.rM, [Q0, Q1])
                    for tgt in node.targets:
                        node.adaptedTargets.append(self.M[tgt])
                    self.resolveNode(node)
                    # if node.op == "cx" and len(self.front) > 0: # Preventive
                    #     NotApplyCost = self.eval()


                    #     swap = node.adaptedTargets
                    #     swapApply(self.M, self.rM, swap)
                    #     ApplyCost = self.eval() + 1
                    #     swapApply(self.M, self.rM, swap)

                    #     if ApplyCost < NotApplyCost:
                    #         swapApply(self.M, self.rM, swap)


                self.calculateExtended()
                continue
            else: # Insert SWAP
                score = {}

                # Obtain SWAPs
                SWAP_candidate_list = []
                for node in self.front:
                    l1 = node.targets[0]
                    l2 = node.targets[1]
                    Q1 = self.M[l1]
                    Q2 = self.M[l2]

                    for v in self.D.V:
                        if self.D[Q1][v] == 1:
                            SWAP_candidate_list.append([[Q1, v], node]) # physical qubits that must swap
                        if self.D[Q2][v] == 1:
                            SWAP_candidate_list.append([[Q2, v], node])


                # Evaluate swaps
                s = 0
                for swap in SWAP_candidate_list:
                    swapApply(self.M, self.rM, swap[0])

                    value, direction = self.cancelationEval(swap[0], swap[1]) # Identifies if a Swap can cancel with something behind it.
                    score[s] = (self.eval() + value)*max(decay[swap[0][0]], decay[swap[0][1]]) # Evaluate it

                    s += 1
                    swapApply(self.M, self.rM, swap[0])


                # Find the SWAP with minimal score
                record = 9999999
                min_swap = 0
                for key in score:
                    if score[key] < record:
                        min_swap = key
                        record = score[key]
                swap = SWAP_candidate_list[min_swap]


                # Insertion of the swap on the dag
                cost = self.SwapInsert(swap[0], swap[1])

                if cost == -99:
                    swapApply(self.initM, self.initrM, swap[0])
                    swapApply(self.M, self.rM, swap[0])
                else:
                    swapApply(self.M, self.rM, swap[0])
                    swapCount += cost
                    decay[swap[0][0]] += self.delta
                    decay[swap[0][1]] += self.delta

                # print("Try me")



        print(f"Total Cnots inserted: {swapCount}")

    def eval(self):
        priceF = 0
        for node in self.front:
            if len(node.targets) == 2:
                Q1 = self.M[node.targets[0]]
                Q2 = self.M[node.targets[1]]
                priceF += 3*self.D[Q1][Q2]
        priceF = priceF/len(self.front)


        priceE = 0
        for node in self.extended:
            if len(node.targets) == 2:
                Q1 = self.M[node.targets[0]]
                Q2 = self.M[node.targets[1]]
                priceE += self.D[Q1][Q2]
        sizeE = len(self.extended)
        if sizeE > 0:
            priceE = priceE*self.W/sizeE
        else:
            priceE = 0

        return (priceE + priceF)
    def cancelationEval(self, Qs, place):
        index = self.nodes.index(place)
        # First qubit in list is control, second qubit is target. Let's test both of them to see which is more efficient
        swap0 = copy.deepcopy(Qs) # Again, those are physical qubits, not lines
        swap1 = copy.deepcopy(Qs)[::-1]

        Cancel0 = 0
        Cancel1 = 0
        temp = index-1
        while temp != 0:
            node = self.nodes[temp]
            temp -= 1
            if node.op == "cx":
                if node.adaptedTargets == []: # This gate comes before in the list, but not before in the dag, therefore ignore it
                    continue # The only reason for it to not be adapted yet is that it does not come before the gate we are currently looking, therefore it is irrelevant
                if node.adaptedTargets == swap0:
                    Cancel0 += 2
                    break
                elif node.adaptedTargets == swap1:
                    Cancel1 += 2
                    break
            elif node.op == "rxx":
                pass
            elif node.op == "barrier":
                break
            elif node.op == "swap": # DEBUG REASONS
                continue
            elif len(node.targets) == 1:
                continue
            else:
                raise TypeError(f"New operation not identified: {node.op}")

        if Cancel0 >= Cancel1:
            return Cancel0, 3
        else:
            return Cancel1, 1












































































