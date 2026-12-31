# Trailing whitespace
x = 1  # UndCC_Valid
x = 1 # UndCC_Violation - trailing space after the comment 
x = 2  # UndCC_Violation - trailing spaces    
y = 3  # UndCC_Violation - trailing tab	
z = 3  # UndCC_Violation - trailing form feed then space  
z = 4  # UndCC_Valid
    # UndCC_Violation - comment line with trailing spaces  
z = 5  # UndCC_Valid - trailing form feed
s = """text
"""  # UndCC_Valid

# Single space around assignment, augmented assignment, comparisons, Booleans
i = i + 1  # UndCC_Valid
submitted += 1  # UndCC_Valid
i=i + 1  # UndCC_Violation
i =i + 1  # UndCC_Violation
i= i + 1  # UndCC_Violation
i=  i + 1  # UndCC_Violation
i  = i + 1  # UndCC_Valid - extra spaces are checked by Pet Peeves
i =  i + 1  # UndCC_Valid
i	= i + 1  # UndCC_Valid
i = \
    1  # UndCC_Valid
submitted  += 1  # UndCC_Violation
ok = a  == b  # UndCC_Violation
submitted +=1  # UndCC_Violation
submitted+= 1  # UndCC_Violation
ok = a==b  # UndCC_Violation
ok = a<b  # UndCC_Violation
ok = a>=b  # UndCC_Violation
ok = a != b  # UndCC_Valid
ok = a in(1, 2)  # UndCC_Violation
ok = a not in(1, 2)  # UndCC_Violation
ok = (a)is not(b)  # UndCC_Violation
ok = (a)and(b)  # UndCC_Violation
ok = a is not b and c not in d or not e  # UndCC_Valid
ok = not(a)  # UndCC_Violation
ok = (not a)  # UndCC_Valid
ok = (a
      and b)  # UndCC_Valid - line break before the operator
ok = (a ==
      b)  # UndCC_Valid - line break after the operator
x = 1 + \
    2  # UndCC_Valid

# Same whitespace on both sides, never more than one space
x = x*2 - 1  # UndCC_Valid
hypot2 = x*x + y*y  # UndCC_Valid
c = (a+b) * (a-b)  # UndCC_Valid
x = x * 2 - 1  # UndCC_Valid - judgment, not checked
c = (a + b) * (a - b)  # UndCC_Valid - judgment, not checked
x = x*2 -1  # UndCC_Violation
x = x *2  # UndCC_Violation
x = x  * 2  # UndCC_Violation
x = x  *  2  # UndCC_Violation
x = -1  # UndCC_Valid - unary
x = a[-1] + f(-1, *args, **kw)  # UndCC_Valid - unary
x = 2**-1  # UndCC_Valid
x = (y:= 1)  # UndCC_Violation

# Annotations
def munge1(input: AnyStr): ...  # UndCC_Valid
def munge2() -> PosInt: ...  # UndCC_Valid
def munge3(input:AnyStr): ...  # UndCC_Violation
def munge4()->PosInt: ...  # UndCC_Violation
def munge5(input :AnyStr): ...  # UndCC_Violation
def munge6(input:  AnyStr): ...  # UndCC_Violation


# Keyword arguments and defaults
def complex(real, imag=0.0):  # UndCC_Valid
    return magic(r=real, i=imag)  # UndCC_Valid


def complex2(real, imag = 0.0):  # UndCC_Violation
    return magic(r = real, i=imag)  # UndCC_Violation


def munge7(sep: AnyStr = None): ...  # UndCC_Valid
def munge8(input: AnyStr, sep: AnyStr = None, limit=1000): ...  # UndCC_Valid
def munge9(input: AnyStr=None): ...  # UndCC_Violation
def munge9a(input: AnyStr  =  None): ...  # UndCC_Valid
def munge9b(input: AnyStr =None): ...  # UndCC_Violation
def munge9c(input, limit  =  1): ...  # UndCC_Violation
def munge10(input: AnyStr, limit = 1000): ...  # UndCC_Violation
def munge11(a, /, b, *, c=1): ...  # UndCC_Valid
def munge12(f=lambda x: x, d={1: 2}): ...  # UndCC_Valid
def munge13(f=lambda x = 1: x): ...  # UndCC_Violation
def gen[T](a: T = None): ...  # UndCC_Valid - type parameters
def gen2[T](a: T=None, b = 1): ...  # UndCC_Violation


class Base(metaclass=Meta):  # UndCC_Valid
    pass


class Base2(metaclass = Meta):  # UndCC_Violation
    pass


f = lambda a=1: a  # UndCC_Valid
f = lambda a = 1: a  # UndCC_Violation
f=lambda a=1: a  # UndCC_Violation
print(f'{x=}')  # UndCC_Valid

# Compound statements
if foo == 'blah':  # UndCC_Valid
    do_blah_thing()
do_one()  # UndCC_Valid
do_one(); do_two(); do_three()  # UndCC_Violation
do_one();  # UndCC_Valid - no second statement
if foo == 'blah': do_blah_thing()  # UndCC_Violation(0)
for x in lst: total += x  # UndCC_Violation(0)
while t < 10: t = delay()  # UndCC_Violation(0)
if foo == 'blah': do_blah_thing()  # UndCC_Violation
else: do_non_blah_thing()  # UndCC_Violation
try: something()  # UndCC_Violation
finally: cleanup()  # UndCC_Violation
if foo == 'blah': one(); two(); three()  # UndCC_Violation
with open(f) as g: g.read()  # UndCC_Violation
if x: y = {1: 2}  # UndCC_Violation(0)
if (n := 10) > 5: pass  # UndCC_Violation(0)
if n := 10: pass  # UndCC_Violation(0)
if x:  # UndCC_Valid - comment only
    pass
class Empty: pass  # UndCC_Violation
class Proto: ...  # UndCC_Valid


async def runner():
    async for x in y: pass  # UndCC_Violation(0)
    async with a: pass  # UndCC_Violation


x: int = 1  # UndCC_Valid - variable annotation
x: int  = 1  # UndCC_Valid
x: int=1  # UndCC_Violation


def matcher(command):
    match command:  # UndCC_Valid
        case 1: return 1  # UndCC_Violation
        case [a, b]: pass  # UndCC_Violation
        case -1:  # UndCC_Valid
            pass
        case _:  # UndCC_Valid
            pass
    match = 1  # UndCC_Valid - a name
    case: int = 2  # UndCC_Valid - a name
    match += case  # UndCC_Valid - a name
    return match
d = {'a': 1, 'b': lambda: 2}  # UndCC_Valid
