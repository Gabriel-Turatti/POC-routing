from SABRE import *
import re
import copy
import random
import pygame
import sys

displayW = 1600
displayH = 900
clock = pygame.time.Clock()



# NAASC considers three otimizations:
    # C2q = two-qubit resynthesis
    # Ccommute1 = ??
    # Ccommute2 = ??

class Screen():
    def __init__(self):
        self.shiftX = 0
        self.shiftY = 0
        self.offset = 0
        self.screen = pygame.display.set_mode((displayW, displayH))
    def escrever(self, texto, tam, pos, color):
        largeText = pygame.font.Font('freesansbold.ttf', tam)
        TextSurf = largeText.render(texto, True, color)
        TextRect = TextSurf.get_rect()
        TextRect.center = ((pos[0], pos[1]))
        self.screen.blit(TextSurf, TextRect)

    def control(self, dag):
        keys = pygame.key.get_pressed()
        pos = pygame.mouse.get_pos()
        # self.mouse.x = pos[0]+self.shiftX
        # self.mouse.y = pos[1]+self.shiftY
        for event in pygame.event.get():
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.quit()
                if event.key == pygame.K_r:
                    dag.speedcap -= 5
                    if dag.speedcap < 1:
                        dag.speedcap = 1
                if event.key == pygame.K_t:
                    dag.speedcap += 5

        if keys[pygame.K_w]:
            self.shiftY -= 25
        if keys[pygame.K_s]:
            self.shiftY += 25
        if keys[pygame.K_d]:
            self.offset += 5
        if keys[pygame.K_a]:
            self.offset -= 5
    def draw(self, dag):
        self.screen.fill((255, 255, 255))
        x = -self.shiftX
        y = -self.shiftY
        for Q in range(dag.Q):
            pygame.draw.line(self.screen, (0, 0, 0), (x, y), (x+2500, y), 3)
            y += 30

        temp = self.offset
        xQu = [0]*dag.Q
        while temp < 0:
            for i in range(dag.Q):
                xQu[i] += 10
            temp += 1

        self.drawAlls(dag, temp, xQu)
        self.escrever(f"Speed: {100/dag.speedcap:.2f}", 15, (displayW/2, 20), (0, 0, 0))


    def drawAlls(self, dag, temp, xQu):
        # pygame.draw.line(self.screen, (255, 0, 255) , (x, -self.shiftY), (x, 800-self.shiftY), 8)

        distance = xQu[0]
        while temp < len(dag.nodes):
            node = dag.nodes[temp]
            temp += 1
            if distance > displayW:
            # if max(xQu) > displayW:
                break


            color = (0, 0, 0)
            if node.flipped:
                color = (150, 0, 190)
            elif node.killed:
                color = (0, 255, 255)
            elif node.artificial:
                color = (0, 0, 255)
            elif node.adapted:
                color = (0, 255, 0)
            else:
                if node in dag.extended:
                    color = (50, 50, 100)
                    if len(node.targets) == 2:
                        L0 = node.targets[0]
                        L1 = node.targets[1]
                        Q0 = dag.M[L0]
                        Q1 = dag.M[L1]
                        if dag.D[Q0][Q1] > 1:
                            color = (255, 150, 50)
                elif node in dag.front:
                    color = (50, 150, 50)
                    if len(node.targets) == 2:
                        L0 = node.targets[0]
                        L1 = node.targets[1]
                        Q0 = dag.M[L0]
                        Q1 = dag.M[L1]
                        if dag.D[Q0][Q1] > 1:
                            color = (150, 50, 100)

            if len(node.targets) == 1:
                if node.adapted:
                    Q = node.adaptedTargets[0]
                else:
                    Q = dag.M[node.targets[0]]
                x = distance
                y = 30*Q -self.shiftY
                distance += 20
                pygame.draw.rect(self.screen, color, [x, y-8, 16, 16], 2)
                self.escrever(f"{node.op}", 12, (x+8, y), (0, 0, 255))
            elif node.op == "cx":
                # x = max(xQu[node.targets[0]], xQu[node.targets[1]])
                # xQu[node.targets[0]] = x+20
                # xQu[node.targets[1]] = x+20
                
                if node.adapted:
                    Q1 = node.adaptedTargets[0]
                    Q2 = node.adaptedTargets[1]
                else:
                    Q1 = dag.M[node.targets[0]]
                    Q2 = dag.M[node.targets[1]]
                x = distance +8
                distance += 20
                # x += 8
                y1 = 30*Q1 -self.shiftY
                y2 = 30*Q2 -self.shiftY
                pygame.draw.line(self.screen, color, (x, y1), (x, y2), 6)
                pygame.draw.circle(self.screen, color, (x, y1), 6)
                pygame.draw.rect(self.screen, color, (x-8, y2-8, 16, 16))
            else:
                break


    def drawAdapted(self, dag, temp, xQu):
        while temp < len(dag.adaptedNodes):
            node = dag.adaptedNodes[temp]
            temp += 1
            if max(xQu) > displayW:
                break

            color = (0, 0, 0)
            if node.adapted:
                color = (0, 255, 0)
            if len(node.targets) == 1:
                x = xQu[node.targets[0]]
                y = 30*node.targets[0] -self.shiftY
                xQu[node.targets[0]] += 20
                pygame.draw.rect(self.screen, color, [x, y-8, 16, 16], 2)
                self.escrever(f"{node.op}", 12, (x+8, y), (0, 0, 255))
            elif node.op == "cx":
                if node.artificial:
                    color = (0, 0, 255)
                x = 0
                indexA = node.targets[0]
                indexB = node.targets[1]
                if indexA > indexB:
                    temp = indexA
                    indexA = indexB
                    indexB = temp

                for i in range(indexA, indexB+1):
                    if xQu[i] > x:
                        x = xQu[i]
                for i in range(indexA, indexB+1):
                    xQu[i] = x+20
                x += 8
                y1 = 30*node.targets[0] -self.shiftY
                y2 = 30*node.targets[1] -self.shiftY
                pygame.draw.line(self.screen, color, (x, y1), (x, y2), 6)
                pygame.draw.circle(self.screen, color, (x, y1), 6)
                pygame.draw.rect(self.screen, color, (x-8, y2-8, 16, 16))
            else:
                break

    def drawRaws(self, dag, temp, xQu):
        while temp < len(dag.nodes):
            node = dag.nodes[temp]
            temp += 1
            if max(xQu) > displayW:
                break

            color = (0, 0, 0)
            if node.adapted:
                color = (255, 0, 0)
            if len(node.targets) == 1:
                x = xQu[node.targets[0]]
                y = 30*node.targets[0] -self.shiftY
                xQu[node.targets[0]] += 20
                pygame.draw.rect(self.screen, color, [x, y-8, 16, 16], 2)
                self.escrever(f"{node.op}", 12, (x+8, y), (0, 0, 255))
            elif node.op == "cx":
                x = max(xQu[node.targets[0]], xQu[node.targets[1]])
                xQu[node.targets[0]] = x+20
                xQu[node.targets[1]] = x+20
                x += 8
                y1 = 30*node.targets[0] -self.shiftY
                y2 = 30*node.targets[1] -self.shiftY
                pygame.draw.line(self.screen, color, (x, y1), (x, y2), 6)
                pygame.draw.circle(self.screen, color, (x, y1), 6)
                pygame.draw.rect(self.screen, color, (x-8, y2-8, 16, 16))
            else:
                break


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
        # self.qubitHotline = {}
        self.id = id
        self.adapted = False
        self.artificial = False
        self.flipped = False
        self.killed = False
        self.front = False
        self.index = 0


class DAGCircuit():
    def __init__(self):

        self.nodes = []
        self.adaptedNodes = []
        self.front = []
        self.commutable = []
        self.extended = []

        self.LastLine = []
        self.LastAdapted = []
        self.Q = 0
        self.C = 0

        self.initM = {}
        self.initrM = {}
        self.M = {} # Line -> Qubit
        self.rM = {}
        self.Hotline = {}
        self.nextid = 0


        self.lookAhead = 0
        self.W = 0
        self.delta = 0

        self.indexplace = 0

        self.nodeShift = 0
        self.listSeeds = []

    def configurate(self, D, params):
        self.lookAhead = params["Lookahead"]
        self.W = params["ExtendWeight"]
        self.delta = params["Decay"]
        self.params = params
        self.D = D


        if self.params["Visual"]:
            self.screen = Screen()
        
        if self.Q > len(self.D):
            return True
        return False
    def stats(self, adapted = False):
        Q1gate = 0
        Q2gate = 0
        depth = 0
        depthTracker = [0]*len(self.D)
        if adapted:
            nodes = self.adaptedNodes
        else:
            nodes = self.nodes
        for node in nodes:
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



    def calculateHotline(self):
        for Q in range(self.Q):
            self.Hotline[Q] = [None, None]

        # Starts the hotline, and also defines the first and last nodes.
        for node in self.nodes:
            for Q in range(self.Q):
                node.qubitHotline[Q] = [None, None]
                if not self.Hotline[Q][0]:
                    self.Hotline[Q][0] = node
                self.Hotline[Q][1] = node


        for node in self.nodes:

            # Calculates hotline next for all nodes.
            index = self.nodes.index(node)+1
            while index < len(self.nodes):
                nodenext = self.nodes[index]
                index += 1
                relevant = False
                for Q in nodenext.targets:
                    if Q in node.targets:
                        relevant = True
                if relevant:
                    for Q in nodenext.targets:
                        if not node.qubitHotline[Q][1]:
                            node.qubitHotline[Q][1] = nodenext
                            stop = True
                            for Q2 in range(self.Q):
                                if not node.qubitHotline[Q2][1]:
                                    stop = False
                            if stop:
                                index += len(self.nodes)






            # Calculates hotline previous for all nodes.
            index = self.nodes.index(node)-1
            while index > 0:
                nodeprevious = self.nodes[index]
                index -= 1
                relevant = False
                for Q in nodeprevious.targets:
                    if Q in node.targets:
                        relevant = True
                if relevant:
                    for Q in nodeprevious.targets:
                        if not node.qubitHotline[Q][0]:
                            node.qubitHotline[Q][0] = nodeprevious
                            stop = True
                            for Q2 in range(self.Q):
                                if not node.qubitHotline[Q2][0]:
                                    stop = False
                            if stop:
                                index -= len(self.nodes)
    def qasm_to_dag(self, file):
        ignore1q = False # Debug reasons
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
                    if line == "OPENQASM 2.0" or line[0] == "/":
                        continue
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
                if command[0] in ["sx", "id", "x", "z", "y", "h", "t", "tdg", "cx", "rxx", "rzz", "barrier", "measure"]:
                    gate = command[0]
                else:
                    gate, theta = command[0].split('(')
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
                elif gate in ["rz", "ry", "rx", "sx", "x", "z", "y", "h", "t", "tdg", "u1"]:
                    if ignore1q:
                        continue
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
                elif gate in ["u3"]:
                    if ignore1q:
                        continue
                    theta1 = theta
                    theta2 = command[1]
                    theta3 = command[2]
                    command[3] = command[3].strip(']')
                    name, index = command[3].split('[')

                    
                    index = int(index)
                    q1 = QuantumRegisters[name][index]
                    node = Node(gateid, gate, [q1], [theta1, theta2, theta3])
                    self.addNode(node)
                    gateid += 1
                elif gate in ["u2"]:
                    if ignore1q:
                        continue
                    theta1 = theta
                    theta2 = command[1]
                    command[2] = command[2].strip(']')
                    name, index = command[2].split('[')

                    
                    index = int(index)
                    q1 = QuantumRegisters[name][index]
                    node = Node(gateid, gate, [q1], [theta1, theta2])
                    self.addNode(node)
                    gateid += 1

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
        # self.calculateHotline()
        self.calculateExtended()
    def dag_to_qasm(self, file):


        TrueLens = copy.deepcopy(self.initrM)



        with open(file, 'w') as f:
            f.write("OPENQASM 2.0;\n")
            f.write(f"qreg q[{len(self.D)}];\n")
            f.write(f"creg c[{self.C}];\n")
            for node in self.adaptedNodes:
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
                        elif op[0] == "u2":
                            f.write(f"{op[0]}({op[1][0]},{op[1][1]} ")
                        elif op[0] == "u3":
                            f.write(f"{op[0]}({op[1][0]},{op[1][1]},{op[1][2]} ")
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
    def reverseDag(self):

        self.LastLine = []

        self.clean()
        temp = self.indexplace
        lastNode = [None]*self.Q
        for node in self.nodes:
            node.front = False
            prev = node.previous
            nextt = node.next
            node.previous = nextt
            node.next = prev


            for Q in node.targets:
                lastNode[Q] = node
            temp -= 1
            node.index = temp

        self.nodes = self.nodes[::-1]


        self.front = []
        for node in lastNode:
            if node and node.previous == []:
                self.front.append(node)
                self.addFront(node)

        self.calculateExtended()



    def clean(self):
        self.adaptedNodes = []
        self.LastAdapted = []
        self.front = []


        temp = 0
        firstNodes = [True]*self.Q
        for node in self.nodes:
            node.flipped = False
            node.killed = False
            node.front = False
            if node.artificial:
                continue
            node.adapted = False
            node.adaptedTargets = []
            for Q in node.targets:
                if not firstNodes[Q]:
                    break
                else:
                    firstNodes[Q] = False
            else:
                self.front.append(node)
                self.addFront(node)
            node.index = temp
            temp += 1


        self.nodes = [node for node in self.nodes if not node.artificial]
        self.nodeShift = 0

        self.calculateExtended()






    def addNode(self, node, adapted = False):


        if adapted:
            node.artificial = True
            # for i in range(len(node.targets)):
            #     node.targets[i] = self.rM[node.adaptedTargets[i]]
            self.adaptedNodes.append(node)
        else:
            node.index = self.indexplace
            self.nodes.append(node)
            self.indexplace += 1
            front = True

            for q in node.targets:
                increase = (q+1)-len(self.LastLine)
                while increase > 0:
                    self.LastLine.append(None)
                    self.LastAdapted.append(None)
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
                self.addFront(node)
    def SwapInsert(self, direction, index = -1): # inserts swaps, tries to bring it earlier in circuit to cancel with other cnots.
        nodeCnot = Node(self.nextid, 'cx', copy.deepcopy(direction))
        nodeCnot.adaptedTargets = copy.deepcopy(direction)
        nodeCnot.targets = [self.rM[x] for x in nodeCnot.adaptedTargets]
        nodeCnot.adapted = True
        N1 = nodeCnot
        self.nextid += 1
        self.addNode(nodeCnot, True)
        if self.params["Visual"]:
            self.nodes.insert(index, nodeCnot)



        nodeCnot = Node(self.nextid, 'cx', copy.deepcopy(direction[::-1]))
        nodeCnot.adaptedTargets = copy.deepcopy(direction[::-1])
        nodeCnot.targets = [self.rM[x] for x in nodeCnot.adaptedTargets]
        nodeCnot.adapted = True
        N2 = nodeCnot
        self.nextid += 1
        self.addNode(nodeCnot, True)
        if self.params["Visual"]:
            self.nodes.insert(index+1, nodeCnot)



        nodeCnot = Node(self.nextid, 'cx', copy.deepcopy(direction))
        nodeCnot.adaptedTargets = copy.deepcopy(direction)
        nodeCnot.targets = [self.rM[x] for x in nodeCnot.adaptedTargets]
        nodeCnot.adapted = True
        N3 = nodeCnot
        self.nextid += 1
        self.addNode(nodeCnot, True)
        if self.params["Visual"]:
            self.nodes.insert(index+2, nodeCnot)


        if self.params["Visual"]:
            self.nodeShift += 3



        
        valueA, nodeA = self.commuteQuestion(N1)

        N1.adaptedTargets = N1.adaptedTargets[::-1]
        N2.adaptedTargets = N2.adaptedTargets[::-1]
        N3.adaptedTargets = N3.adaptedTargets[::-1]
        valueB, nodeB = self.commuteQuestion(N1)
        N1.adaptedTargets = N1.adaptedTargets[::-1]
        N2.adaptedTargets = N2.adaptedTargets[::-1]
        N3.adaptedTargets = N3.adaptedTargets[::-1]


        if valueA == -2:
            self.adaptedNodes.remove(N1)
            self.adaptedNodes.remove(nodeA)
            self.AdaptedGates -= 2
            self.AllGates -= 2
            if self.params["Visual"]:
                self.nodes.remove(N1)
                if nodeA.artificial:
                    self.nodes.remove(nodeA)
                else:
                    nodeA.killed = True
        elif valueB == -2:
            N1.adaptedTargets = N1.adaptedTargets[::-1]
            N2.adaptedTargets = N2.adaptedTargets[::-1]
            N3.adaptedTargets = N3.adaptedTargets[::-1]
            self.adaptedNodes.remove(N1)
            self.adaptedNodes.remove(nodeB)
            self.AdaptedGates -= 2
            self.AllGates -= 2
            if self.params["Visual"]:
                self.nodes.remove(N1)
                if nodeB.artificial:
                    self.nodes.remove(nodeB)
                else:
                    nodeB.killed = True


        # nodeWarning = Node(self.nextid, "swap", copy.deepcopy(direction), 0, -2)
        # nodeWarning.adaptedTargets = copy.deepcopy(direction)
        # nodeWarning.targets = [self.rM[x] for x in nodeWarning.adaptedTargets]
        # nodeWarning.adapted = True
        # self.nextid += 1
        # self.addNode(nodeWarning, True)
    def resolveNode(self, node):
        # This is being called for measurement gates, i don't know why but it is clearly a bug
        # if node.adapted:
        #     print("PROHIBITED!")


        self.front.remove(node)
        if not node.adapted:
            self.adaptedNodes.append(node)
        node.adapted = True


        for nodeNext in node.next:
            include = True
            for nodePrevious in nodeNext.previous:
                if not nodePrevious.adapted:
                    include = False
            if include and nodeNext not in self.front:
                self.front.append(nodeNext)
                self.addFront(nodeNext)
                # if len(nodeNext.targets) == 1: # Comment this part if you wanna get the beautiful perfect seed where 3692 is possible.
                #     nodeNext.adaptedTargets.append(self.M[nodeNext.targets[0]])
                #     self.AdaptedGates += 1
                #     self.resolveNode(nodeNext)


        # for i in range(len(node.targets)):
        #     node.targets[i] = self.rM[node.adaptedTargets[i]]



    def validate(self):
        for node in self.adaptedNodes:
            if not node.adapted:
                raise ZeroDivisionError("WHAT??? Not Adapted!")
            if len(node.adaptedTargets) == 2 and node.op != "barrier":
                Q0 = node.adaptedTargets[0]
                Q1 = node.adaptedTargets[1]
                if self.D[Q0][Q1] == 1:
                    continue
                else:
                    raise TypeError(f"Invalid Mapping!") 

        # print("All good!")
        return True
    def calculateExtended(self): # And also calculate Commutable

        if self.params["Sight"]:
            temp = self.params["dumbahead"]

            nodes = self.front
            if nodes == []:
                self.extended = []
                return 
            indexes = [node.index for node in nodes]
            minindex = min(indexes) + self.nodeShift
            maxindex = len(self.nodes)

            nodes = []
            temp2 = minindex
            while temp > 0 and temp2 < maxindex:
                node = self.nodes[temp2]
                if node not in self.front and len(node.targets) > 1:
                    nodes.append(node)
                    temp -= 1
                temp2 += 1




            self.extended = nodes
        else:
            temp = self.lookAhead
            extendedTotal = [] # All layers except the front layer: 2, 3, 4, ..., N
            extendedN = self.front # Current Layer of gates N
            extendedN1 = [] # Next Layer (N+1) of gates that have dependencies on layer N
            commutable1 = []
            while temp > 0:

                if temp == self.lookAhead and self.params["PermuteLayer"]: # Only in first time
                    for node in extendedN:
                        for nodenext in node.next:
                            commutable = True
                            for nodeprev in nodenext.prev:
                                if nodeprev.adapted:
                                    continue
                                if nodeprev not in extendedN:
                                    commutable = False
                                if not self.commute(nodeprev, nodenext):
                                    commutable = False
                            if commutable:
                                commutable1.append(nodenext)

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
            self.commutable = commutable1



    def EvalManager(self):
        layer = []
        for node in self.front+self.extended:
            if len(node.targets) == 2:
                layer.append(node.index + self.nodeShift)
                if len(self.nodes[node.index+self.nodeShift].targets) == 1:
                    print("Warning!")
        qd = 1
        if self.params["Quadratic"]:
            qd = 2

        if self.params["SuperLookahead"] > 0:
            # return self.eval()
            # return self.eval2(layer, qd)
            return self.deepEval2(layer, self.params["SuperLookahead"], qd)
        else:
            # return self.eval(qd)
            return self.eval2(layer, qd)
    def eval(self, qd):
        priceF = 0
        sizeF = 0
        for node in self.front:
            if len(node.targets) == 2:
                Q1 = self.M[node.targets[0]]
                Q2 = self.M[node.targets[1]]
                priceF += 3*pow(self.D[Q1][Q2]-1, qd)
                sizeF += 1
        # sizeF = len(self.front)
        if sizeF == 0:
            priceF = 0
        else:
            priceF = priceF/sizeF


        priceE = 0
        sizeE = 0
        for node in self.extended:
            if len(node.targets) == 2:
                Q1 = self.M[node.targets[0]]
                Q2 = self.M[node.targets[1]]
                priceE += 3*pow(self.D[Q1][Q2]-1, qd)
                sizeE += 1
        # sizeE = len(self.extended)
        if sizeE > 0:
            priceE = priceE*self.W/sizeE
        else:
            priceE = 0

        return (priceE + priceF)
    def eval2(self, layer, qd):
        if layer == []:
            return 0
        priceF = 0
        priceE = 0
        sizeF = 0
        sizeE = 0
        for index in layer:
            node = self.nodes[index]
            Q1 = self.M[node.targets[0]]
            Q2 = self.M[node.targets[1]]
            if node.front:
                priceF += 3*pow(self.D[Q1][Q2]-1, qd)
                sizeF += 1
            else:
                priceE += 3*pow(self.D[Q1][Q2]-1, qd)
                sizeE += 1

        if sizeF == 0:
            priceF = 0
        else:
            priceF = priceF/sizeF
        if sizeE == 0:
            priceE = 0
        else:
            priceE = priceE*self.W/sizeE



        return (priceE + priceF)
    def deepEval(self, layer, qd, qubits, sizeF, sizeE): # Layers ahead, qd=quadratic or not, qubits = Alive qubits that can still be manipulated.
        if layer == []:
            return 0

        costa = 0
        costb = 0

        pos = layer.pop(0)
        node = self.nodes[pos]
        Q1 = self.M[node.targets[0]]
        Q2 = self.M[node.targets[1]]
        distance = self.D[Q1][Q2] # 1 = can execute


        if node in self.front:
            costa += 3*pow(distance-1, qd)/sizeF
        else:
            costa += 3*pow(distance-1, qd)*self.W/sizeE

        if distance != 1:
            qubits[Q1] = False
            qubits[Q2] = False



        costa += self.deepEval(copy.deepcopy(layer), qd, copy.deepcopy(qubits), sizeF, sizeE)
        if qubits[Q1] and qubits[Q2]:
            swapApply(self.M, self.rM, [Q1, Q2])
            costb = self.deepEval(copy.deepcopy(layer), qd, copy.deepcopy(qubits), sizeF, sizeE)
            swapApply(self.M, self.rM, [Q1, Q2])
        else:
            costb += 999999999



        return min(costa, costb)
    def deepEval2(self, layer, superlook, qd): # Layers ahead, qd=quadratic or not, superlook = How many branches down to look.
        if layer == []:
            return 0


        if superlook <= 0:
            # return self.eval(qd)
            return self.eval2(layer, qd)
        else:
            pos = layer[0]
            node = self.nodes[pos]
            Q1 = self.M[node.targets[0]]
            Q2 = self.M[node.targets[1]]
            distance = self.D[Q1][Q2] # 1 = can execute


            if distance > 1:
                scores = {}

                # Obtain SWAPs
                SWAP_candidate_list = []
                for v in self.D.V:
                    if self.D[Q1][v] == 1:
                        SWAP_candidate_list.append([Q1, v]) # physical qubits that must swap
                    if self.D[Q2][v] == 1:
                        SWAP_candidate_list.append([Q2, v])



                # Evaluate swaps
                s = 0
                for swap in SWAP_candidate_list:

                    if Q1 == swap[0]:
                        newQ1 = swap[1]
                        newQ2 = Q2
                    elif Q1 == swap[1]:
                        newQ1 = swap[0]
                        newQ2 = Q2
                    elif Q2 == swap[0]:
                        newQ1 = Q1
                        newQ2 = swap[1]
                    elif Q2 == swap[1]:
                        newQ1 = Q1
                        newQ2 = swap[0]

                    if self.D[newQ1][newQ2] >= distance:
                        continue

                    swapApply(self.M, self.rM, swap)

                    scores[s] = 3+self.deepEval2(copy.deepcopy(layer), superlook-1, qd)

                    s += 1
                    swapApply(self.M, self.rM, swap)


                # Find the SWAP with minimal score
                record = 9999999
                min_swap = 0
                for key in scores:
                    if scores[key] < record:
                        record = scores[key]


                return record
            else:
                layer.pop(0)
                if layer == []:
                    return 0


                tempA = []
                tempF = []
                if not node.adapted:
                    node.adapted = True
                    tempA.append(node)

                node2 = self.nodes[layer[0]]
                if not node2.front:
                    node2.front = True
                    tempF.append(node2)




                costa = self.deepEval2(copy.deepcopy(layer), superlook-1, qd)
                swapApply(self.M, self.rM, [Q1, Q2])
                costb = (1 + self.deepEval2(copy.deepcopy(layer), superlook-1, qd))
                swapApply(self.M, self.rM, [Q1, Q2])


                for nd in tempA:
                    nd.adapted = False
                for nd in tempF:
                    nd.front = False




                return min(costa, costb)




    def manager(self, D):

        floyd_warshall(D)

        # Setting initial mapping
        AllResults = []
        while self.params["Repeat"] > 0:
            self.clean()

            seed = self.experimentStart()
            random.seed(seed)
            self.listSeeds.append(seed)

            mapp = [X for X in range(len(self.D))]
            random.shuffle(mapp)
            for i in range(self.Q):
                self.initM[i] = mapp[i]
            for i in D.V:
                self.initrM[i] = mapp.index(i)
            self.M = copy.deepcopy(self.initM)
            self.rM = copy.deepcopy(self.initrM)


            self.M = copy.deepcopy(self.initM)
            self.rM = copy.deepcopy(self.initrM)
            print(f"{self.params["Repeat"]} Rounds Left")
            self.params["Repeat"] -= 1
            stats1 = self.stats(False)

            # Runs NASSC
            self.run_nassc()

            if self.params["ThreeFold"]:
                self.reverseDag()
                self.initM = copy.deepcopy(self.M)
                self.initrM = copy.deepcopy(self.rM)
                self.run_nassc()

                self.reverseDag()
                self.initM = copy.deepcopy(self.M)
                self.initrM = copy.deepcopy(self.rM)
                self.run_nassc()

            stats2 = self.stats(True)
            AllResults.append((stats2[1]-stats1[1]))




        bestValue = min(AllResults)
        bestIt = AllResults.index(bestValue)

        print(AllResults)
        print(f"Min: {min(AllResults)}")
        print(f"Best seed: {self.listSeeds[bestIt]}")
        print(f"Avg: {sum(AllResults)/len(AllResults)}")
        return 0
    def run_nassc(self, test= False):
        decay = [1]*len(self.D)

        self.swapCount = 0

        self.AdaptedGates = 0
        self.AllGates = len(self.nodes)
        milestone = 0
        CanRetrocede = [True]*self.Q
        self.speedcap = 30
        speed = 0
        while self.front != []:
            if self.params["Visual"]:
                self.screen.control(self)
                self.screen.draw(self)
                clock.tick(30)
                pygame.display.flip()

                if speed < self.speedcap:
                    speed += 1
                    continue
                speed -= self.speedcap

            if test and self.AdaptedGates > self.params["experimentSize"]:
                return
            # if self.AdaptedGates/self.AllGates > milestone:
            #     print(f"Processing: {100*self.AdaptedGates/self.AllGates:.2f}%")
            #     milestone += 0.1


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

                    if not node.adapted:
                        for tgt in node.targets:
                            node.adaptedTargets.append(self.M[tgt])
                            if CanRetrocede[self.M[tgt]] and len(node.targets) > 1:
                                CanRetrocede[self.M[tgt]] = False
                        self.AdaptedGates += 1


                    self.resolveNode(node)

                    self.cancelAction(node, decay) # Tries to immediatly place a swap in front of it to cancel.





                self.calculateExtended()
                continue
            else: # Insert SWAP

                if self.params["PermuteLayer"]:
                    self.consultCommutableLayer()


                score = {}

                # Obtain SWAPs
                SWAP_candidate_list2 = []
                SWAP_candidate_list = []
                for node in self.front:
                    l1 = node.targets[0]
                    l2 = node.targets[1]
                    Q1 = self.M[l1]
                    Q2 = self.M[l2]

                    for v in self.D.V:
                        if self.D[Q1][v] == 1:
                            SWAP_candidate_list2.append([[Q1, v], node]) # physical qubits that must swap
                            SWAP_candidate_list2.append([[v, Q1], node])
                        if self.D[Q2][v] == 1:
                            SWAP_candidate_list2.append([[Q2, v], node])
                            SWAP_candidate_list2.append([[v, Q2], node])


                    


                for swapper in SWAP_candidate_list2:
                    swap = swapper[0]
                    node = swapper[1]
                    l1 = node.targets[0]
                    l2 = node.targets[1]
                    Q1 = self.M[l1]
                    Q2 = self.M[l2]
                    distance = self.D[Q1][Q2]


                    if Q1 == swap[0]:
                        newQ1 = swap[1]
                        newQ2 = Q2
                    elif Q1 == swap[1]:
                        newQ1 = swap[0]
                        newQ2 = Q2
                    elif Q2 == swap[0]:
                        newQ1 = Q1
                        newQ2 = swap[1]
                    elif Q2 == swap[1]:
                        newQ1 = Q1
                        newQ2 = swap[0]

                    if self.D[newQ1][newQ2] >= distance:
                        continue
                    SWAP_candidate_list.append(swapper)

                # Evaluate swaps
                s = 0
                for swap in SWAP_candidate_list:
                    swapApply(self.M, self.rM, swap[0]) # swap[0] identifies the direction, swap[1] identifies the place


                    # score[s] = (3 + self.eval())*max(decay[swap[0][0]], decay[swap[0][1]]) # Evaluate it
                    score[s] = self.EvalManager()*max(decay[swap[0][0]], decay[swap[0][1]]) # Evaluate it

                    s += 1
                    swapApply(self.M, self.rM, swap[0])


                # Find the SWAP with minimal score
                # record = 9999999
                # min_swap = 0
                # for key in score:
                #     if score[key] < record:
                #         min_swap = key
                #         record = score[key]
                # swap = SWAP_candidate_list[min_swap]

                scoreSort = []
                for key in score:
                   scoreSort.append([score[key], key])
                scoreSort = sorted(scoreSort)
                RNG = random.randrange(0, min(len(scoreSort), self.params["SortK"]+1))
                swap = SWAP_candidate_list[scoreSort[RNG][1]]


                # Insertion of the swap on the dag
                for q in swap[0]:
                    if not CanRetrocede[q]:
                        break
                else:
                    for node in self.adaptedNodes:
                        if len(node.targets) > 1:
                            continue
                        else:
                            if node.adaptedTargets[0] == swap[1]:
                                node.adaptedTargets[0] = swap[0]
                            elif node.adaptedTargets[0] == swap[0]:
                                node.adaptedTargets[0] = swap[1]

                    swapApply(self.initM, self.initrM, swap[0])
                    swapApply(self.M, self.rM, swap[0])
                    continue


                for q in swap[0]:
                    CanRetrocede[q] = False
                self.SwapInsert(swap[0], self.nodes.index(swap[1]))


                swapApply(self.M, self.rM, swap[0])
                decay[swap[0][0]] += self.delta
                decay[swap[0][1]] += self.delta
                self.swapCount += 3
                self.AdaptedGates += 3
                self.AllGates += 3



        # print(f"Total Cnots inserted: {self.swapCount}")
    def experimentStart(self):
        bestSeed = random.randrange(sys.maxsize)
        bestValue = 99999999
        for i in range(self.params["experimentTimes"]):
            seed = random.randrange(sys.maxsize)
            random.seed(seed)




            mapp = [X for X in range(len(self.D))]
            random.shuffle(mapp)
            for i in range(self.Q):
                self.initM[i] = mapp[i]
            for i in self.D.V:
                self.initrM[i] = mapp.index(i)
            self.M = copy.deepcopy(self.initM)
            self.rM = copy.deepcopy(self.initrM)


            self.M = copy.deepcopy(self.initM)
            self.rM = copy.deepcopy(self.initrM)

            self.run_nassc(True)

            if self.swapCount < bestValue:
                bestSeed = seed
                bestvalue = self.swapCount
            
            self.clean()
        return bestSeed

    def cancelAction(self, node, decay):
        if node.op == "cx" and self.params["PreventiveCancel"] and len(self.front) > 0:
            # currentCost = self.eval()
            currentCost = self.EvalManager()

            swap = copy.deepcopy(node.adaptedTargets)
            swapApply(self.M, self.rM, swap)
            # preventiveCost = 1+self.eval()
            preventiveCost = 1+self.EvalManager()
            swapApply(self.M, self.rM, swap)

            if preventiveCost <= currentCost:
                nodeCnot = Node(self.nextid, 'cx', copy.deepcopy(node.adaptedTargets))
                nodeCnot.adaptedTargets = copy.deepcopy(node.adaptedTargets)
                nodeCnot.targets = [self.rM[x] for x in nodeCnot.adaptedTargets]
                nodeCnot.adapted = True
                self.nextid += 1
                self.addNode(nodeCnot, True)

                if self.params["Visual"]:
                    index = self.nodes.index(node)
                    self.nodes.insert(index+1, nodeCnot)
                    self.nodeShift += 1

                node.adaptedTargets = node.adaptedTargets[::-1]
                node.flipped = True


                # node.adaptedTargets = node.adaptedTargets[::-1]
                # valueA = self.commuteQuestion(node)
                # node.adaptedTargets = node.adaptedTargets[::-1]

                # nodeCnot.adaptedTargets = nodeCnot.adaptedTargets[::-1]
                # valueB = self.commuteQuestion(node)
                # nodeCnot.adaptedTargets = nodeCnot.adaptedTargets[::-1]

                # if valueA < valueB:
                #     node.adaptedTargets = node.adaptedTargets[::-1]
                #     node.flipped = True
                # else:
                #     nodeCnot.adaptedTargets = nodeCnot.adaptedTargets[::-1]





                swapApply(self.M, self.rM, swap)

                decay[node.adaptedTargets[0]] += self.delta
                decay[node.adaptedTargets[1]] += self.delta
                self.swapCount += 1
                self.AdaptedGates += 1
                self.AllGates += 1

    def commute(self, node1, node2):
        if node2.op == "cx" and node1.op != "cx": # Makes processing easier
            temp = node2
            node2 = node1
            node1 = temp

        type1 = ""
        if node1.op in ["x", "rx", "sx"]:
            type1 = "X"
        elif node1.op in ["z", "rz", "t"]:
            type1 = "Z"
        elif node1.op == "cx":
            type1 = "CX"

        type2 = ""
        if node2.op in ["x", "rx", "sx"]:
            type2 = "X"
        elif node2.op in ["z", "rz", "t"]:
            type2 = "Z"
        elif node2.op == "cx":
            type2 = "CX"



        if type1 == "CX":
            if type2 == "X" and node2.adaptedTargets[0] == node1.adaptedTargets[1]:
                return True
            if type2 == "Z" and node2.adaptedTargets[0] == node1.adaptedTargets[0]:
                return True
            if type2 == "CX" and (node2.adaptedTargets[0] == node1.adaptedTargets[0] or node2.adaptedTargets[1] == node1.adaptedTargets[1]):
                return True
        elif type1 == type2:
            return True

        return False
    def commuteQuestion(self, cnode):

        temp = len(self.adaptedNodes)
        while temp > 0:
            temp -= 1
            nodetemp = self.adaptedNodes[temp]
            if nodetemp == cnode:
                break



        while temp > 0:
            temp -= 1
            nodetemp = self.adaptedNodes[temp]
            if list(set(nodetemp.adaptedTargets) & set(cnode.adaptedTargets)) == []:
                continue
            else:
                if nodetemp.op == "cx" and nodetemp.adaptedTargets == cnode.adaptedTargets:
                    return -2, nodetemp
                elif self.commute(nodetemp, cnode):
                    continue
                else:
                    return 0, None

        return 0, None
        

        # Wakarmi, tenta fazer algum calculo pra tipo, ver se da pra puxar a porta do commutable e executar ela agora.
        # Se ela for 1q, executa
        # Se ela for 2q, ve se da pra executar, se der executa
        # Se não der, ve se o mundo é um lugar melhor com ela antes do que depois

        # ( ) De qualquer forma precisa encontrar alguma forma mística de fazer com que vc puxe ele pra ser executado antes sem ferrar com a ordem toda
        # (X) Talvez adapte as funções que calculam o front e o extended pra pular por cima de uma already adapted

        # ( ) Change evaluation function to take into account prevention

    def addFront(self, node):
        node.front = True
        while True:
            if len(node.targets) == 1 and len(node.next) > 0:
                node = node.next[0]
            else:
                for prev in node.previous:
                    if len(prev.targets) == 2 and not prev.adapted:
                        return
                node.front = True
                return






































































