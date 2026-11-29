from Structure import Topology
from SABRE import SABRE_capsule
from NAASC import DAGCircuit







# Circuit
Q = 4
C = [
    ['H', 'H', 'H', 'H'],
    ['', '', 'c', 'X'],
    ['', 'Z', 'Z', 'Z'],
    ['c', 'X', '', ''],
    ['', 'X', '', 'c'],
    ['', '', 'X', 'c'],
    ['', 'X', '', 'c'],
    ['X', '', 'c', ''],
    ['X', '', '', 'c'],
]


# Topology
INF = 999999999
V = [0, 1, 2, 3, 4]
E = [
    [0, 1, 1, INF, INF],
    [1, 0, INF, 1, INF],
    [1, INF, 0, 1, INF],
    [INF, 1, 1, 0, 1],
    [INF, INF, INF, 1, 0],
]
# E = {
#     0: {0:   0, 1:   1, 2:   1, 3: INF, 4: INF},
#     1: {0:   1, 1:   0, 2: INF, 3:   1, 4: INF},
#     2: {0:   1, 1: INF, 2:   0, 3:   1, 4: INF},
#     3: {0: INF, 1:   1, 2:   1, 3:   0, 4:   1},
#     4: {0: INF, 1: INF, 2: INF, 3:   1, 4:   0},
# }
G = Topology(V, E)




# Test
print('---- BEFORE')
for line in C:
    print(line)
print('----')




# Algorithm
mapping, C = SABRE_capsule(C, G)



print(mapping)
print('---- AFTER')
for line in C:
    print(line)
print('----')



