from Structure import Topology
from FileReader import getCircuit
# from NAASC import DAGCircuit
# from POC import DAGCircuit
from POCassisted import DAGCircuit
from BatchTester import generateGrid
import time
import pygame


pygame.init()
pygame.display.set_caption('Project Circuit')




# filename = "circuitSimples.qasm"
# filename = "mod5mils_65.qasm"
filename = "grover-noancilla_nativegates_ibm_qiskit_opt2_9.qasm" # (X)
# filename = "grover-noancilla_nativegates_ionq_qiskit_opt2_9.qasm" # ( )
# filename = "grover-noancilla_nativegates_quantinuum_qiskit_opt2_9.qasm" # ( )
# filename = "debug.qasm" # ( )


INF = 999999999


# 3x3 Grid Topology
# V = [0, 1, 2, 3, 4, 5, 6, 7, 8]
# E = [
#     [0, 1, INF, 1, INF, INF, INF, INF, INF],
#     [1, 0, 1, INF, 1, INF, INF, INF, INF],
#     [INF, 1, 0, INF, INF, 1, INF, INF, INF],
#     [1, INF, INF, 0, 1, INF, 1, INF, INF],
#     [INF, 1, INF, 1, 0, 1, INF, 1, INF],
#     [INF, INF, 1, INF, 1, 0, INF, INF, 1],
#     [INF, INF, INF, 1, INF, INF, 0, 1, INF],
#     [INF, INF, INF, INF, 1, INF, 1, 0, 1],
#     [INF, INF, INF, INF, INF, 1, INF, 1, 0],
# ]

# 9-Free-Lunch Topology
# V = [0, 1, 2, 3, 4, 5, 6, 7, 8]
# E = [
#     [0, 1, 1, 1, 1, 1, 1, 1, 1],
#     [1, 0, 1, 1, 1, 1, 1, 1, 1],
#     [1, 1, 0, 1, 1, 1, 1, 1, 1],
#     [1, 1, 1, 0, 1, 1, 1, 1, 1],
#     [1, 1, 1, 1, 0, 1, 1, 1, 1],
#     [1, 1, 1, 1, 1, 0, 1, 1, 1],
#     [1, 1, 1, 1, 1, 1, 0, 1, 1],
#     [1, 1, 1, 1, 1, 1, 1, 0, 1],
#     [1, 1, 1, 1, 1, 1, 1, 1, 0],
# ]

# To-Maximize-Happiness Topology
# V = [0, 1, 2, 3, 4, 5, 6, 7, 8]
# E = [
#     [0, 1, 1, 1, 1, 1, 1, INF, INF],
#     [1, 0, 1, 1, 1, 1, 1, 1, INF],
#     [1, 1, 0, 1, 1, 1, 1, 1, 1],
#     [1, 1, 1, 0, 1, 1, 1, 1, 1],
#     [1, 1, 1, 1, 0, 1, 1, 1, 1],
#     [1, 1, 1, 1, 1, 0, 1, 1, 1],
#     [1, 1, 1, 1, 1, 1, 0, 1, 1],
#     [INF, 1, 1, 1, 1, 1, 1, 0, 1],
#     [INF, INF, 1, 1, 1, 1, 1, 1, 0],
# ]

# 4-graph topology
# V = [0, 1, 2, 3]
# E = [
#     [0, 1, 1, INF],
#     [1, 0, INF, 1],
#     [1, INF, 0, 1],
#     [INF, 1, 1, 0],
# ]


# G = Topology(V, E)



G = generateGrid(3)


dag = DAGCircuit()
params = {
    "Lookahead": 9, # Lookahead as it seems to be implemented on SABRE
    "dumbahead": 13, # My alternative version because i think the other is bad
    "SuperLookahead": 2, # Tentei inventar um novo tipo de lookahead híbrido mas por enquanto ele ta meio ruim, acho que só tem bug msm
    "ExtendWeight": 0.45, # Peso da extended layer (SABRE)
    "Decay": 0.0010, # Decay pra não utilizar os mesmos qubits sempre (SABRE)

    "experimentTimes": 100,
    "experimentSize": 100,

    "PreventiveCancel": True, # Ideia de colocar Swaps adjacentes a CXs recem adaptadas para se aproveitar do cancelamento
    "ThreeFold": True, # Faz a ida e volta 3 vezes para melhorar o mapeamento inicial (SABRE)
    "Quadratic": False, # Ideia: Calcula a distancia entre os qubits de uma porta de forma quadrática
    "PermuteLayer": False, # NOT IMPLEMENTED YET
    "Sight": True, # True = dumbahead, False = Lookahead

    "SortK": 0, # Ideia: Escolha uma entre as K+1 melhores candidatas SWAPS
    "Repeat": 100, # Repete o circuito R vezes, pega o mínimo e a média.

    "Visual": False, # Usa o Pygames pra mostrar uma interface do circuito sendo compilado. WASD pra mover, T e R para mudar velociade de compilação.
}
if dag.configurate(G, params):
    print("Error! Too big")

dag.qasm_to_dag("Benchmarks/" + filename)





# stats1 = dag.stats(False)
time1 = time.perf_counter()
dag.manager(G)
time2 = time.perf_counter()
timeFinal = time2-time1
# stats2 = dag.stats(True)

# print(f"Total 2q Gates: {stats2[1]} ({stats1[1]} + {stats2[1]-stats1[1]})")
# print(f"Total depth: {stats2[2]} ({stats1[2]} + {stats2[2]-stats1[2]})")
# print(f"Time: {timeFinal}s")

dag.validate()
dag.dag_to_qasm("Adapted Circuits/" + filename)











# Stack de problemas (SOLVED!!!)
# (X) Swap Cancelation
# (X) Swap movement
# (X) Nodes very close to the swap are not being mapped correctly because of order of adaptation.
    # (X) (guess what) Barrier right in front of a Swap not being affected by Swap
# (X) Nodenext

# python -m venv my-venv
# my-venv/bin/pip install some-python-library
# cx [q0-9,\[\];]+\ncx [q0-9,\[\];]+\ncx [q0-9,\[\];]+





