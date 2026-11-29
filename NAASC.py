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
        self.adaptedNodes = []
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


        self.cancelUses = 15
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


        # to-do, when adding a node, how does the node next get calculated? shouldn't there be a while True moving foward?
        if place:
            index = self.nodes.index(place)
            Qs = copy.deepcopy(node.targets)
            temp = index-1
            while temp >= 0:
                nodePrevious = self.nodes[temp]
                temp -= 1

                for Q in Qs:
                    if Q in nodePrevious.targets:
                        nextt = None
                        for nodeNext in nodePrevious.next:
                            if Q in nodeNext.targets and nodeNext != node and (not nextt or self.nodes.index(nodeNext) < self.nodes.index(nextt)):
                                nextt = nodeNext
                        if not nextt:
                            continue
                        if nextt not in node.next:
                            node.next.append(nextt)
                        if node not in nextt.previous:
                            nextt.previous.append(node)
                        if nodePrevious in nextt.previous:
                            nextt.previous.remove(nodePrevious)
                            nodePrevious.next.remove(nextt)
                        if node not in nodePrevious.next:
                            nodePrevious.next.append(node)
                        if nodePrevious not in node.previous:
                            node.previous.append(nodePrevious)
                for Q in nodePrevious.targets:
                    if Q in Qs:
                        Qs.remove(Q)


                # for Q in nodePrevious.targets:
                #     if Q in Qs:
                #         for nodeNext in nodePrevious.next:
                #             if Q in nodeNext.targets:
                #                 if node in node.next:
                #                     print("ILEGAL!!")
                #                 node.next.append(nodeNext)
                #                 nodeNext.previous.remove(nodePrevious)
                #                 nodeNext.previous.append(node)
                #                 nodePrevious.next.remove(nodeNext)
                #         if node in nodePrevious.next:
                #             print("Prohibited!!")
                #         nodePrevious.next.append(node)
                #         node.previous.append(nodePrevious)
                #         for Q2 in nodePrevious.targets:
                #             if Q2 in Qs:
                #                 Qs.remove(Q2)
                #         break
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
            if node.adapted:
                self.adaptedNodes.append(node)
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
        # Tip: This function is also used to unite 1-gates into a single gate
        node = self.nodes.pop(i)
        if node.adapted:
            index = self.adaptedNodes.index(node)
            self.adaptedNodes.pop(index)

        for Q in node.adaptedTargets:
            if node == self.lastAdapted[Q]:
                self.lastAdapted[Q] = None
                for node2 in node.previous:
                    if Q in node2.adaptedTargets:
                        self.lastAdapted[Q] = node2
                        break
        
        # if node.id == 2714:
            # print("Now")

        for Q in node.targets:
            
            prev = None
            for node2 in node.previous:
                if Q in node2.targets and (not prev or self.nodes.index(node2) > self.nodes.index(prev)):
                    prev = node2
            nextt = None
            for node2 in node.next:
                if Q in node2.targets and (not nextt or self.nodes.index(node2) < self.nodes.index(nextt)):
                    nextt = node2
            

            # to-do - Analyze this
            if prev:
                if node in prev.next:
                    prev.next.remove(node)
            if nextt:
                if node in nextt.previous:
                    nextt.previous.remove(node)
            if prev and nextt:
                prev.next.append(nextt)
                nextt.previous.append(prev)
            else:
                print("teste")
            

        node.next = []
        node.previous = []


    def SwapInsert(self, direction, place = None): # inserts swaps, tries to bring it earlier in circuit to cancel with other cnots.
        # Direciton is a Physical qubit alignment


        # if place:
        #     index = self.nodes.index(place)
        # else:
        #     index = len(self.nodes)
        # Q0, Q1 = direction # Relevant Physical Qubits
        # index -= 1 # Start trailing back searching gates for cancelation
        # cancelation = False
        # cost = 3 # swap = 3CX
        # while index != -1:
        #     nodePrevious = self.nodes[index]
        #     if len(nodePrevious.adaptedTargets) == 0:
        #         index -= 1
        #         continue
        #     for Q in nodePrevious.adaptedTargets:
        #         if Q in direction:
        #             break
        #     else:
        #         index -= 1
        #         continue

        #     blockage = False
        #     if nodePrevious.op == "barrier":
        #         for Q in nodePrevious.adaptedTargets:
        #             if Q in direction:
        #                 blockage = True
        #                 break
        #     elif len(nodePrevious.adaptedTargets) == 2:
        #         if nodePrevious.op == "cx":
        #             if nodePrevious.adaptedTargets == direction: # Found the cancelation cnot
        #                 # if self.cancelUses > 0:
        #                 cancelation = True
        #                 cost = 1 #This Swap will cost only one Cx

        #                 # self.cancelUses -= 1
        #                 break
        #             else: # Semantically checks if it is possible to swap previous cnots.
        #                 blockage = False
        #                 for Q in nodePrevious.adaptedTargets:
        #                     if Q in direction:
        #                         blockage = True
        #                 if blockage:
        #                     blockage = False
        #                     Q0g = nodePrevious.adaptedTargets[0]
        #                     Q1g = nodePrevious.adaptedTargets[1]
        #                     if Q0g == Q0:
        #                         if self.D[Q1][Q1g] > 1:
        #                             blockage = True
        #                     elif Q0g == Q1:
        #                         if self.D[Q0][Q1g] > 1:
        #                             blockage = True
        #                     if not blockage and Q1g == Q0:
        #                         if self.D[Q1][Q0g] > 1:
        #                             blockage = True
        #                     elif Q1g == Q1:
        #                         if self.D[Q0][Q0g] > 1:
        #                             blockage = True


        #                 if blockage:
        #                     break
        #         elif nodePrevious.op == "rxx": # Unite with previous function
        #             blockage = False
        #             for Q in nodePrevious.adaptedTargets:
        #                 if Q in direction:
        #                     blockage = True
        #             if blockage:
        #                 index += 1
        #                 break
        #         elif nodePrevious.op == "swap":
        #             break
        #         else:
        #             raise TypeError(f"New operation not identified: {nodePrevious.op}")
        #     elif len(nodePrevious.adaptedTargets) == 1:
        #         pass
        #         # 1-Qubit gate, just change it's place, it doesn't impact the circuit
        #         # This is already being done by the weird bug fixxer, so no need for it here.
        #         # Q = nodePrevious.adaptedTargets[0]
        #         # if Q == Q0:
        #         #     nodePrevious.adaptedTargets[0] = Q1
        #         #     # nodePrevious.targets[0] = self.rM[Q1]
        #         # elif Q == Q1:
        #         #     nodePrevious.adaptedTargets[0] = Q0
        #         #     # nodePrevious.targets[0] = self.rM[Q0]

        #     if blockage:
        #         break
        #     index -= 1






        Q0, Q1 = direction # Relevant Physical Qubits
        index = len(self.adaptedNodes) - 1
        cancelation = False
        cost = 3 # swap = 3CX
        while index != -1:
            nodePrevious = self.adaptedNodes[index]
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
                    if nodePrevious.adaptedTargets == direction: # Found the cancelation cnot
                        # if self.cancelUses > 0:
                        cancelation = True
                        cost = 1 #This Swap will cost only one Cx

                        # self.cancelUses -= 1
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
                                if self.D[Q1][Q1g] > 1:
                                    blockage = True
                            elif Q0g == Q1:
                                if self.D[Q0][Q1g] > 1:
                                    blockage = True
                            if not blockage and Q1g == Q0:
                                if self.D[Q1][Q0g] > 1:
                                    blockage = True
                            elif Q1g == Q1:
                                if self.D[Q0][Q0g] > 1:
                                    blockage = True


                        if blockage:
                            break
                elif nodePrevious.op == "rxx": # Unite with previous function
                    blockage = False
                    for Q in nodePrevious.adaptedTargets:
                        if Q in direction:
                            blockage = True
                    if blockage:
                        index += 1
                        break
                elif nodePrevious.op == "swap":
                    break
                else:
                    raise TypeError(f"New operation not identified: {nodePrevious.op}")
            elif len(nodePrevious.adaptedTargets) == 1:
                pass
                # 1-Qubit gate, just change it's place, it doesn't impact the circuit
                # This is already being done by the weird bug fixxer, so no need for it here.
                # Q = nodePrevious.adaptedTargets[0]
                # if Q == Q0:
                #     nodePrevious.adaptedTargets[0] = Q1
                #     # nodePrevious.targets[0] = self.rM[Q1]
                # elif Q == Q1:
                #     nodePrevious.adaptedTargets[0] = Q0
                #     # nodePrevious.targets[0] = self.rM[Q0]

            if blockage:
                break
            index -= 1








        # possible bug: Inserting on the self.nodes does not imply inserting in the correct place, even if fact-checked by adaptedNodes.



        index += 1
        # if index < len(self.adaptedNodes):
        place = self.adaptedNodes[index]

        # place = self.nodes[index]




        

        # for node2 in self.nodes:
        #     if node2.id == 1571:
        #         if node2.adapted:
        #             print(node2.id)
        #         else:
        #             break


        i = index
        stunned = []
        while i < len(self.adaptedNodes):
            node2 = self.adaptedNodes[i] 




            if Q0 in node2.adaptedTargets:
                stunned.append(node2)
                qn = node2.adaptedTargets.index(Q0)
                if Q1 in node2.adaptedTargets:
                    qn2 = node2.adaptedTargets.index(Q1)
                    node2.adaptedTargets[qn2] = Q0

                node2.adaptedTargets[qn] = Q1

                if len(node2.targets) == 2:
                    if not self.validateSwap(node2, direction):
                        node2.adaptedTargets = []
                        node2.adapted = False 
                        # Wakarmi, essa mensagem é para você
                        # FUDEU, vc vai ter que fazer a merda cagada voltar pro CU, i'm so sorry
                        # Tenta colocar o node de volta no front

            i += 1
        i = index
        while i < len(self.adaptedNodes):
            node2 = self.adaptedNodes[i]
            
            


            if Q1 in node2.adaptedTargets and node2 not in stunned:
                qn = node2.adaptedTargets.index(Q1)
                if Q0 in node2.adaptedTargets:
                    qn2 = node2.adaptedTargets.index(Q0)
                    node2.adaptedTargets[qn2] = Q1
                node2.adaptedTargets[qn] = Q0

            i += 1



        # for node2 in self.nodes:
        #     if node2.id == 1571:
        #         if node2.adapted:
        #             print(node2.id)
        #         else:
        #             break





        # Weird bug fixxer (Less suboptimal)
        # Bug?: if a 2-gate shares both qubits with the proposed swap, it will turn [4, 7] into [4, 4] for example, but i don't think that is possible to normally happen since it implies the gate is rightside of the adaptation target, and therefore couldn't be adaapted yet.
        # Wakarmi, this message is only for you. This guy | was completely wrong, i don't know why, there are two possibilities. There is another thing wrong causing the impossible scenario, or the scecnario isn't impossible, i'm going to try assuming it is possible, change it back if you wanna check the other branch of the timeline



        # i = index
        # stunned = []
        # while i < len(self.nodes):
        #     node2 = self.nodes[i] 




        #     if Q0 in node2.adaptedTargets:
        #         stunned.append(node2)
        #         qn = node2.adaptedTargets.index(Q0)
        #         if Q1 in node2.adaptedTargets:
        #             qn2 = node2.adaptedTargets.index(Q1)
        #             node2.adaptedTargets[qn2] = Q0

        #         node2.adaptedTargets[qn] = Q1

        #         if len(node2.targets) == 2:
        #             if not self.validateSwap(node2, direction):
        #                 node2.adaptedTargets = []
        #                 node2.adapted = False 
        #                 # Wakarmi, essa mensagem é para você
        #                 # FUDEU, vc vai ter que fazer a merda cagada voltar pro CU, i'm so sorry
        #                 # Tenta colocar o node de volta no front

        #     i += 1
        # i = index
        # while i < len(self.nodes):
        #     node2 = self.nodes[i]
            
            


        #     if Q1 in node2.adaptedTargets and node2 not in stunned:
        #         qn = node2.adaptedTargets.index(Q1)
        #         if Q0 in node2.adaptedTargets:
        #             qn2 = node2.adaptedTargets.index(Q0)
        #             node2.adaptedTargets[qn2] = Q1
        #         node2.adaptedTargets[qn] = Q0

        #     i += 1

        # for node2 in self.nodes:
        #     if node2.id == 70 and node2.adapted and node2.adaptedTargets != [6, 3]:
        #         print("GERENTEE!!!")
        #     if node2.id > 100 and node2.id < 15000:
        #         break




        if index == 0:
            return -99




        # if self.nextid == 28534:
        #     print("aaaaaaaa")


        # print(direction)
        # if self.cancelUses == 0:
        #     print("Manager please!")


        if cancelation:
            index -= 1
            nodeRemove = self.adaptedNodes[index]
            indexRemove = self.nodes.index(nodeRemove)
            self.removeNode(indexRemove)
            place = self.nodes[indexRemove]
        else:
            nodeCnot = Node(self.nextid, 'cx', copy.deepcopy(direction))
            nodeCnot.adaptedTargets = copy.deepcopy(direction)
            nodeCnot.targets = [self.rM[x] for x in nodeCnot.adaptedTargets]
            nodeCnot.adapted = True
            self.nextid += 1
            self.addNode(nodeCnot, place)
            self.adaptedNodes.insert(index, nodeCnot)



        nodeCnot = Node(self.nextid, 'cx', copy.deepcopy(direction[::-1]))
        nodeCnot.adaptedTargets = copy.deepcopy(direction[::-1])
        nodeCnot.targets = [self.rM[x] for x in nodeCnot.adaptedTargets]
        nodeCnot.adapted = True
        self.nextid += 1
        self.addNode(nodeCnot, place)
        self.adaptedNodes.insert(index, nodeCnot)



        nodeCnot = Node(self.nextid, 'cx', copy.deepcopy(direction))
        nodeCnot.adaptedTargets = copy.deepcopy(direction)
        nodeCnot.targets = [self.rM[x] for x in nodeCnot.adaptedTargets]
        nodeCnot.adapted = True
        self.nextid += 1
        self.addNode(nodeCnot, place)
        self.adaptedNodes.insert(index, nodeCnot)


        # nodeWarning = Node(self.nextid, "swap", copy.deepcopy(direction), 0, -2)
        # nodeWarning.adaptedTargets = copy.deepcopy(direction)
        # nodeWarning.targets = [self.rM[x] for x in nodeWarning.adaptedTargets]
        # nodeWarning.adapted = True
        # self.nextid += 1
        # self.addNode(nodeWarning, place)


        # for node3 in self.nodes:
        #     if (len(node3.previous) > 2 or len(node3.next) > 2) and node3.op != "barrier":
        #         print("POLICIA!!!")

        return cost





    def resolveNode(self, node):
        if node.adapted:
            print("PROHIBITED!")
        for Q in node.adaptedTargets: # Keep updated "Farthes gate adapted" for each qubit
            indexNode = self.nodes.index(node)
            if not self.lastAdapted[Q]:
                indexLast = -1
            else:
                indexLast = self.nodes.index(self.lastAdapted[Q])
            if indexNode > indexLast:
                self.lastAdapted[Q] = node


        self.front.remove(node)
        if not node.adapted:
            self.adaptedNodes.append(node)
        node.adapted = True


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
                if node.op == "cx" and node.adaptedTargets[0] == node.adaptedTargets[1]:
                    print("GERENTE!!!")
                # if node.op == "swap":
                #     Q0, Q1 = node.adaptedTargets
                #     bucket = TrueLens[Q0]
                #     TrueLens[Q0] = TrueLens[Q1]
                #     TrueLens[Q1] = bucket
                #     # f.write(f"// SWAP: {Q0}/{Q1}\n")
                #     continue
                # i = 0
                # while i < len(node.adaptedTargets):
                #     node.adaptedTargets[i] = TrueLens[node.adaptedTargets[i]]
                #     i += 1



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

        if self.Q > len(D):
            return -1
        self.run_nassc()
        return 0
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

        AdaptedGates = 0
        AllGates = len(self.nodes)
        milestone = 0
        while self.front != []:

            if AdaptedGates/AllGates > milestone:
                print(f"Processing: {100*AdaptedGates/AllGates:.2f}%")
                milestone += 0.01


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
                    if not node.adapted:
                        for tgt in node.targets:
                            node.adaptedTargets.append(self.M[tgt])
                        AdaptedGates += 1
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
                            SWAP_candidate_list.append([[v, Q1], node])
                        if self.D[Q2][v] == 1:
                            SWAP_candidate_list.append([[Q2, v], node])
                            SWAP_candidate_list.append([[v, Q2], node])


                # Evaluate swaps
                s = 0
                for swap in SWAP_candidate_list:
                    swapApply(self.M, self.rM, swap[0]) # swap[0] identifies the direction, swap[1] identifies the place

                    value = self.cancelationEval(swap[0], swap[1]) # Identifies if a Swap can cancel with something behind it.
                    score[s] = (3-value + self.eval())*max(decay[swap[0][0]], decay[swap[0][1]]) # Evaluate it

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
                    AdaptedGates += cost
                    AllGates += cost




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
                priceE += 3*self.D[Q1][Q2]
        sizeE = len(self.extended)
        if sizeE > 0:
            priceE = priceE*self.W/sizeE
        else:
            priceE = 0

        return (priceE + priceF)
    def cancelationEval(self, Qs, place):
        index = self.nodes.index(place)
        Cancel = 0 # How much score you save by canceling this swap with others Cxs
        swap0 = copy.deepcopy(Qs)
        # First qubit in list is control, second qubit is target. Let's test both of them to see which is more efficient



        # check = copy.deepcopy(Qs) # Again, those are physical qubits, not lines
        # temp = index

        # sizetotal = len(self.nodes)
        # while temp != sizetotal and len(check) > 0:
        #     node = self.nodes[temp]
        #     temp += 1
        #     if len(node.targets) > 1:
        #         if node.adapted and len(node.targets) == 2 and node.op != "barrier":
        #             if not self.validateSwap(node, swap0):
        #                 Cancel -= 1
        #                 return Cancel
        #         else:
        #             swapApply(self.M, self.rM, Qs)
        #             for Q in node.targets:
        #                 if self.M[Q] in check:
        #                     check.remove(self.M[Q])
        #             swapApply(self.M, self.rM, Qs)
                


        temp = len(self.adaptedNodes) -1
        while temp > 0:
            node = self.adaptedNodes[temp]
            temp -= 1
            if node.op == "cx":
                if node.adaptedTargets == []: # This gate comes before in the list, but not before in the dag, therefore ignore it
                    continue # The only reason for it to not be adapted yet is that it does not come before the gate we are currently looking, therefore it is irrelevant
                elif node.adaptedTargets == swap0:
                    Cancel += 2
                    break
                else:
                    if not self.validateSwap(node, swap0):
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


        # temp = index-1
        # while temp != 0:
        #     node = self.nodes[temp]
        #     temp -= 1
        #     if node.op == "cx":
        #         if node.adaptedTargets == []: # This gate comes before in the list, but not before in the dag, therefore ignore it
        #             continue # The only reason for it to not be adapted yet is that it does not come before the gate we are currently looking, therefore it is irrelevant
        #         elif node.adaptedTargets == swap0:
        #             Cancel += 2
        #             break
        #         else:
        #             if not self.validateSwap(node, swap0):
        #                 break


        #     elif node.op == "rxx":
        #         pass
        #     elif node.op == "barrier":
        #         break
        #     elif node.op == "swap": # DEBUG REASONS
        #         continue
        #     elif len(node.targets) == 1:
        #         continue
        #     else:
        #         raise TypeError(f"New operation not identified: {node.op}")



        if temp <= 0:
            Cancel = 3

        return Cancel

    def validateSwap(self, node, swap):
        Q0 = node.adaptedTargets[0]
        Q1 = node.adaptedTargets[1]
        Q0s = swap[0]
        Q1s = swap[1]

        if Q0 == Q0s and self.D[Q1s][Q1] != 1:
            return False
        if Q0 == Q1s and self.D[Q0s][Q1] != 1:
            return False
        if Q1 == Q0s and self.D[Q0][Q1s] != 1:
            return False
        if Q1 == Q1s and self.D[Q0][Q0s] != 1:
            return False
        return True











































































