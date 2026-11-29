
class Topology():
    def __init__(self, V, E, name = ""):
        self.V = V
        self.E = E
        self.name = name
    def __len__(self):
        return len(self.V)
    def __getitem__(self, key):
        return self.E[key]
    def __setitem__(self, key, value):
        self.E[key] = value
    def __str__(self):
        string = ""
        string += '-----\n'
        for v in self.V:
            string += str(self.E[v])
            string += '\n'
        string += '-----\n'
        return string
