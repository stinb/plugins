# Inside parentheses, brackets or braces
spam(ham[1], {eggs: 2})  # UndCC_Valid
spam( ham[1], {eggs: 2})  # UndCC_Violation
spam(ham[ 1], {eggs: 2})  # UndCC_Violation
spam(ham[1], { eggs: 2})  # UndCC_Violation
spam(ham[1], {eggs: 2} )  # UndCC_Violation
spam(ham[1 ], {eggs: 2})  # UndCC_Violation
spam(ham[1], {eggs: 2 })  # UndCC_Violation
spam(  # UndCC_Valid - comment after the opener
    ham[1],
    {eggs: 2}  # UndCC_Valid - indentation is not checked
)  # UndCC_Valid
empty = ( )  # UndCC_Violation

# Trailing comma
foo = (0,)  # UndCC_Valid
bar = (0, )  # UndCC_Violation
baz = [0, ]  # UndCC_Violation
qux = {0, }  # UndCC_Violation
foo = (0,  # UndCC_Valid
       )  # UndCC_Valid

# Before a comma, semicolon, or colon
if x == 4: print(x, y); x, y = y, x  # UndCC_Valid
if x == 4 : print(x)  # UndCC_Violation
print(x , y)  # UndCC_Violation
x = 1 ; y = 2  # UndCC_Violation
d = {'a' : 1}  # UndCC_Violation
f = lambda a : a  # UndCC_Violation
items = [
    1
    , 2  # UndCC_Valid - leading comma on its own line
]
n = (y := 10)  # UndCC_Valid


def annotated(a : int) -> int:  # UndCC_Violation
    return a


# Slices
ham[1:9], ham[1:9:3], ham[:9:3], ham[1::3], ham[1:9:]  # UndCC_Valid
ham[lower:upper], ham[lower:upper:], ham[lower::step]  # UndCC_Valid
ham[lower+offset : upper+offset]  # UndCC_Valid
ham[: upper_fn(x) : step_fn(x)], ham[:: step_fn(x)]  # UndCC_Valid
ham[lower + offset : upper + offset]  # UndCC_Valid
ham[lower + offset:upper + offset]  # UndCC_Violation
ham[1: 9]  # UndCC_Violation
ham[1 :9]  # UndCC_Violation
ham[1:9 :3]  # UndCC_Violation
ham[1 : 9:3]  # UndCC_Violation - colons differ
ham[lower : : step]  # UndCC_Violation
ham[ : upper]  # UndCC_Violation
ham[lower + offset :]  # UndCC_Valid - upper omitted
ham[x - 1:]  # UndCC_Violation
ham[a if b else c:d]  # UndCC_Violation
ham[f(a + b):c]  # UndCC_Valid - operator is in a call
ham[1:2, ::3]  # UndCC_Valid
ham[1:2, a + b]  # UndCC_Valid - operator in another dimension
ham[1 :2, 3:4]  # UndCC_Violation
ham[{1 : 2}[1]]  # UndCC_Violation - dictionary colon
ham[lambda a: a]  # UndCC_Valid
ham[lambda a : a]  # UndCC_Violation
ham[(y := 1)]  # UndCC_Valid
[1, 2][0:1]  # UndCC_Valid
lst = [a for a in range(3) if a]  # UndCC_Valid

# Before the parenthesis of a call or bracket of an index
spam(1)  # UndCC_Valid
spam (1)  # UndCC_Violation
dct['key'] = lst[index]  # UndCC_Valid
dct ['key'] = lst[index]  # UndCC_Violation
dct['key'] = lst [index]  # UndCC_Violation
spam(1) (2)  # UndCC_Violation
'abc' [0]  # UndCC_Violation
x = y if z else (1)  # UndCC_Valid - keyword
for i in [1, 2]: pass  # UndCC_Valid - keyword
x = [y, (1)]  # UndCC_Valid
z = (1, 2) + (3, 4)  # UndCC_Valid


@decorator (1)  # UndCC_Violation
def spaced (a):  # UndCC_Valid - definition, not a call
    pass


class Spaced (object):  # UndCC_Valid - definition, not a call
    pass


def matcher(command):
    match (command):  # UndCC_Valid - soft keyword
        case [a, b]:  # UndCC_Valid - soft keyword
            pass
    match = [1]
    case = match [0]  # UndCC_Violation


# Alignment
x = 1  # UndCC_Valid
long_variable = 3  # UndCC_Valid
x             = 1  # UndCC_Violation
long_variable =  3  # UndCC_Violation
x	= 1  # UndCC_Violation - tab
x +=  1  # UndCC_Violation
x = a  + b  # UndCC_Violation
x = a ==  b  # UndCC_Violation
x //= b  # UndCC_Valid
x **= 2  # UndCC_Valid
x >>=  2  # UndCC_Violation
x = (y  := 1)  # UndCC_Violation
x = 1  # UndCC_Valid - two spaces before a comment


def arrow() ->  int:  # UndCC_Violation
    return 1


s = 'a  =  b ( 1 )'  # UndCC_Valid - inside a string


# Unary operators
m = [[1,  -1],  # UndCC_Valid
     [-1,  1]]  # UndCC_Valid
r = 1 if a else  -1  # UndCC_Valid
u = [a,  ~b], [a,  +b]  # UndCC_Valid
p = (a, *  b)  # UndCC_Valid
ham[a, - 1:]  # UndCC_Valid - unary minus is not a spaced operator
x = None  - 1  # UndCC_Violation


def unary(*  args):  # UndCC_Valid
    return  -1  # UndCC_Valid


async def waiter(z):
    y = await (z)  # UndCC_Valid
    return y


total = (a
         +  b)  # UndCC_Violation
total = (a
         -  b)  # UndCC_Violation
total = (a,
         -  b)  # UndCC_Valid - unary after a comma
total = (a  # comment
         *  b)  # UndCC_Violation
total = a \
    +  b  # UndCC_Violation
total = a
-  b  # UndCC_Valid - new statement
