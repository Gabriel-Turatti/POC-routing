import ket
import math


p = ket.Process()
Qs = p.alloc(2)



# ket.RXX(math.pi/2, Qs[0], Qs[1])
# ket.CNOT(Qs[0], Qs[1])
# ket.S(Qs[0])
# ket.H(Qs[0])
# ket.H(Qs[0])
# ket.S(Qs[0])
# ket.CNOT(Qs[0], Qs[1])

# truck = ket.dump(Qs)
# print(truck.show())



ket.H(Qs[0])
# RXX 
ket.RY(math.pi/2, Qs[0])
ket.RXX(math.pi/2, Qs[0], Qs[1])
ket.RY(-math.pi/2, Qs[0])

ket.RX(-math.pi/2, Qs[1])
ket.RZ(-math.pi/2, Qs[0])
ket.RY(math.pi/2, Qs[0])
ket.RY(math.pi/2, Qs[1])

# ~~~
truck = ket.dump(Qs)
print(truck.show())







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



