from Structure import Topology
from FileReader import getCircuit
from POC import DAGCircuit
import time
from os import listdir
from os.path import isfile, join

INF = 999999999

# filename = "circuitSimples.qasm"
filename = "grover-noancilla_nativegates_ibm_qiskit_opt2_9.qasm" # (X)
# filename = "grover-noancilla_nativegates_ionq_qiskit_opt2_9.qasm" # ( )
# filename = "grover-noancilla_nativegates_quantinuum_qiskit_opt2_9.qasm" # ( )





def generateGrid(N): # Generates a common household grid NxN.
    Sv = N*N
    V = []
    E = []
    for i in range(Sv):
        V.append(i)
        E.append([INF]*Sv)
        E[i][i] = 0
    for i in range(Sv):
        if (i+1) % N != 0:
            E[i][i+1] = 1
            E[i+1][i] = 1
        if i+N < Sv:
            E[i+N][i] = 1
            E[i][i+N] = 1

    G = Topology(V, E, f"Grid {N}x{N}")
    return G

def Tokyo(): # To-do: get common topologies
    V = []
    E = []
    G = Topology(V, E)
    return G
def Poughkeepsie():
    V = []
    E = []
    G = Topology(V, E)
    return G
def Cambridge():
    V = []
    E = []
    G = Topology(V, E)
    return G
def Montreal():
    V = []
    E = []
    G = Topology(V, E)
    return G
def Almaden():
    V = []
    E = []
    G = Topology(V, E)
    return G
def Rochester():
    V = []
    E = []
    G = Topology(V, E)
    return G
def Manhattan():
    V = []
    E = []
    G = Topology(V, E)
    return G



def getFiles(folder):
    files = [f for f in listdir(folder) if isfile(join(folder, f))]
    return files





def MegaTester(folder, folderResult, filealldata):



    TestTime1 = time.perf_counter()


    Topologies = []
    for N in range(3, 7):
        Topologies.append(generateGrid(N))
    # Add other topologies later.

    testfiles = getFiles(folder)

    # Automatize this part in the future, to test all of them.
    params = {
        "Lookahead": 10,
        "ExtendWeight": 0.8,
        "Decay": 0.0010,

        "PreventiveCancel": True,
        "ThreeFold": False,
        "Quadratic": True,

        "PermuteLayer": False,
    }

    Var_lookahead = [7, 8, 9, 10, 11]
    Var_weight = [0.45, 0.5, 0.55, 0.65, 0.75]
    Var_decay = [0.0012, 0.0015, 0.0017, 0.0019, 0.0021]
    Var_preventive = [True]
    Var_threefold = [False, True]
    Var_quadratic = [False, True]


    
    with open(filealldata, "w") as Res:
        Res.write("This is the final result of a Batch of benchmark tests.\n")


    ntest = 0
    
    first = 3
    for F in testfiles:
        if first:
            first -= 1
            continue
        ntest += 1

        F = "grover-noancilla_nativegates_ibm_qiskit_opt2_9.qasm"

        
        dag = DAGCircuit()
        dag.qasm_to_dag(folder + "/" + F)
        for G in Topologies:
            if dag.configurate(G, params): # If too big returns True
                continue

        with open(filealldata, "a") as Res:
            Res.write(f"\nTest #{ntest}. {G.name} -> {F}\n\n")


        for prev in Var_preventive:
            for three in Var_threefold:
                for quad in Var_quadratic:
                    for look in Var_lookahead:
                        for weight in Var_weight:
                            for decay in Var_decay:
                                params = {
                                    "Lookahead": look,
                                    "ExtendWeight": weight,
                                    "Decay": decay,
                            
                                    "PreventiveCancel": prev,
                                    "ThreeFold": three,
                                    "Quadratic": quad,
                                }
                                with open(filealldata, "a") as Res:
                                    Res.write(f"Lookahead: {params["Lookahead"]}.\n")
                                    Res.write(f"Weight: {params["ExtendWeight"]}.\n")
                                    Res.write(f"Decay: {params["Decay"]}.\n")
                                    Res.write(f"PreventiveCancel: {params["PreventiveCancel"]}.\n")
                                    Res.write(f"ThreeFold: {params["ThreeFold"]}.\n")
                                    Res.write(f"Quadratic: {params["Quadratic"]}.\n")
                                    Res.write(f"\n")


                                dag = DAGCircuit()
                                dag.qasm_to_dag(folder + "/" + F)
                                dag.configurate(G, params)
                                    
                                print(f"Now Testing: {prev}-{three}-{quad} / ({look})({weight})({decay}).")
                                
                                stats1 = dag.stats(False)
                                time1 = time.perf_counter()
                                v = dag.manager(G)
                                time2 = time.perf_counter()
                                timeFinal = time2-time1
                                stats2 = dag.stats(True)

                                if v == -1:
                                    continue

                                with open(filealldata, "a") as Res:
                                    Res.write(f"Total 2-Gates: {stats2[1]} ({stats1[1]} + {stats2[1]-stats1[1]})\n")
                                    Res.write(f"Total Depth: {stats2[2]} ({stats1[2]} + {stats2[2]-stats1[2]})\n")
                                    Res.write(f"Time: {timeFinal}s\n")


                                # dag.validate()
                                # dag.dag_to_qasm(folderResult + "/" + F)

                                # Cleans dag
                                # dag.reverseDag()
                                # dag.reverseDag()

        break




    TestTime2 = time.perf_counter()

    print(f"Total Testing time: {TestTime2-TestTime1}")



# MegaTester("Benchmarks", "Adapted Circuits", "finalResult.txt")

















