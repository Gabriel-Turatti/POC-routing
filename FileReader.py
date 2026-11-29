import re

def getline(file):
    txt = file.readline()
    txt = txt[:-2] # Removes \n and ;
    return txt




def getCircuit(filename):
    with open(filename, 'r') as f:
        # pre-processor, removes trash
        while True:
            line = getline(f)
            if line == "OPENQASM 2.0":
                break
        

        # processor
        QuantumRegisters = {}
        Q = 0
        idd = 0
        Circuit = []
        while True:
            try:
                line = getline(f)
                if line == '':
                    break
            except EOFError:
                break
            command = re.split(r'[ ,]', line)
            if command[0] == "include":
                continue
            elif command[0] == "qreg":
                command[1] = command[1].strip(']')
                name, qtd = command[1].split('[')
                qtd = int(qtd)
                Q += qtd
                QuantumRegisters[name] = [0]*qtd
                for i in range(qtd):
                    QuantumRegisters[name][i] = idd
                    idd += 1
                continue
            elif command[0] == "creg":
                continue
            elif command[0] == "measure":
                continue
            elif command[0] == "barrier":
                continue
                

            if command[0] not in ["sx", "id", "x", "cx"]:
                gate, theta = command[0].split('(')
            else:
                gate = command[0]
            if gate in ["rxx", "rzz", "cx"]:
                Column = [""]*Q

                command[1] = command[1].strip(']')
                name, index = command[1].split('[')
                index = int(index)
                Column[QuantumRegisters[name][index]] = gate # to-do if theta is relevant, put it somewhere here

                command[2] = command[2].strip(']')
                name, index = command[2].split('[')
                index = int(index)
                Column[QuantumRegisters[name][index]] = gate
                Circuit.append(Column)
                continue
            if gate in ["rz", "ry", "rx", "sx"]:
                Column = [""]*Q
                command[1] = command[1].strip(']')
                name, index = command[1].split('[')
                index = int(index)
                Column[QuantumRegisters[name][index]] = gate
                Circuit.append(Column)
                continue

    return Circuit













