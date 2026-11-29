from Structure import Topology
from SABRE import SABRE_capsule
from FileReader import getCircuit


filename = "grover-noancilla_nativegates_ibm_qiskit_opt2_9.qasm"
# filename = "grover-noancilla_nativegates_ionq_qiskit_opt2_9.qasm"
# filename = "grover-noancilla_nativegates_quantinuum_qiskit_opt2_9.qasm"
C = getCircuit("MQTBench/" + filename)


# Topology
INF = 999999999
V = [0, 1, 2, 3, 4, 5, 6, 7, 8]
E = [
    [0, 1, INF, 1, INF, INF, INF, INF, INF],
    [1, 0, 1, INF, 1, INF, INF, INF, INF],
    [INF, 1, 0, INF, INF, 1, INF, INF, INF],
    [1, INF, INF, 0, 1, INF, 1, INF, INF],
    [INF, 1, INF, 1, 0, 1, INF, 1, INF],
    [INF, INF, 1, INF, 1, 0, INF, INF, 1],
    [INF, INF, INF, 1, INF, INF, 0, 1, INF],
    [INF, INF, INF, INF, 1, INF, 1, 0, 1],
    [INF, INF, INF, INF, INF, 1, INF, 1, 0],
]
G = Topology(V, E)



# Algorithm
mapping, C, sizeOfCircuit, sizeOfInteraction, swaps, timer = SABRE_capsule(C, G)



with open("Adapted Circuits/"+filename, "w") as f:
    f.write(f"Size of Topology: {len(V)}\n")
    f.write(f"Size of Circuit: {sizeOfCircuit}\n")
    f.write(f"Size of Interaction: {sizeOfInteraction}\n")
    f.write(f"Swaps Added: {swaps}\n")
    f.write(f"Time: {timer}\n")
    for key in mapping:
        string = str(key)
        string += "-"
        string += str(mapping[key])
        string += '\n'
        f.write(string)
    for column in C:
        for q in column:
            if q == "cx" or q == "%":
                string = "|".join(column)
                string[:-2]
                string += "\n"
                f.write(string)
                # i += 1
                break