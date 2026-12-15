def fun(a): # UndCC_Violation
    b = 0 # UndCC_Valid
    print(b)

module_level = 0 # UndCC_Valid - not a local

def set_only():
    c = 1 # UndCC_Violation - set but never read

class Account:
    @property
    def balance(self):
        total = self.base # UndCC_Valid
        return total
