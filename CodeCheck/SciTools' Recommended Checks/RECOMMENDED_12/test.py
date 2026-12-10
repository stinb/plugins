def dead(a):
    return a
    a += 1   # UndCC_Violation

def alive(a):
    return a   # UndCC_Valid

def with_finally(a):
    try:
        return a
    finally:
        print("cleanup")   # UndCC_Valid

def raise_in_try(e):
    try:
        raise e
    finally:   # UndCC_FalsePos
        e = None

def nested(a):
    try:
        try:
            return a
        finally:
            print("inner")   # UndCC_Valid
    finally:   # UndCC_FalsePos
        print("outer")
