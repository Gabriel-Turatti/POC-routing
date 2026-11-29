from ket import *
import math


p = Process()
Qs = p.alloc(9)

path = "Adapted Circuits/grover-noancilla_nativegates_ibm_qiskit_opt2_9.qasm"
# path = "Adapted Circuits/bv_n19.qasm"
# path = "Benchmarks/bv_n19.qasm"
# path = "MQTBench/grover-noancilla_nativegates_ibm_qiskit_opt2_9.qasm"

# path = "Adapted Circuits/circuitSimples.qasm"
# path = "MQTBench/circuitSimples.qasm"
# path = "MQTBench/debugging version.qasm"
# path = "Adapted Circuits/debugging version.qasm"

qasm(Qs, path=path)



# ~~~
truck = sample(Qs, 50000)
od = truck.get()
od = dict(sorted(od.items()))
for key in od:
    print(f"{key}: {od[key]}")







# RXX = 
# H(0) H(1)
# Cnot(0, 1)
# Z(theta, 1)
# Cnot(0, 1)
# H(0) H(1)


# ECR =
# S(0)
# ;X;(1)
# Cnot(0, 1)
# X(0)











