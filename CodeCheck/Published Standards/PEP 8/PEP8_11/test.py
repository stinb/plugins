import contextlib


def initialize(*args, **kwargs):
    return args, kwargs


class Holder:
    size = 0


# Singleton tuples
FILES = ('setup.cfg',)  # UndCC_Valid
FILES = 'setup.cfg',  # UndCC_Violation
FILES = 'setup.cfg', 'tox.ini'  # UndCC_Valid
FILES = 'setup.cfg', 'tox.ini',  # UndCC_Violation
FILES = 'setup.cfg',; x = 1  # UndCC_Violation
FILES = 'setup.cfg', \
    'tox.ini'  # UndCC_Valid
FILES = ('setup.cfg', )  # UndCC_Valid - whitespace is checked by Pet Peeves
FILES = (('setup.cfg',),)  # UndCC_Valid
total = 0
total += 1,  # UndCC_Violation
first, = FILES  # UndCC_Valid - unpacking doesn't make a tuple
first, \
    = FILES  # UndCC_Valid
Holder.size, = FILES  # UndCC_Valid
both = first, = FILES  # UndCC_Valid
first, = 1,  # UndCC_Violation
[first,] = FILES  # UndCC_Violation - closing delimiter
(first,) = FILES  # UndCC_Valid
first, second = 1, 2  # UndCC_Valid
key = 'a'
table = {('a',): 1}
value = table[key,]  # UndCC_Valid - a one-element tuple index
value = table[(key,)]  # UndCC_Valid
pair = lambda a, b: (a, b)  # UndCC_Valid
single = lambda a,: a  # UndCC_Valid - lambda parameters
call = lambda: 0,  # UndCC_Violation
call = (lambda x, y: x,)  # UndCC_Valid
value = table[lambda x, y: x,]  # UndCC_Valid
call = (lambda x, y: x, 1,)  # UndCC_Violation
call = (lambda x, y=(1, 2): lambda a, b: a,)  # UndCC_Valid
call = lambda x, y=(lambda a, b: a), *z: x  # UndCC_Valid
call = {'a': lambda x, y: x,}  # UndCC_Violation
for item, in [(1,), (2,)]:  # UndCC_Valid
    pass
for item in 1,:  # UndCC_Violation
    pass
for item in (1,):  # UndCC_Valid
    pass
if FILES in (('a',),):  # UndCC_Valid
    pass


def returns():
    return 1,  # UndCC_Violation


def returns_tuple():
    return (1,)  # UndCC_Valid


def yields():
    yield 1,  # UndCC_Violation


async def awaits(arg):
    async for item, in arg:  # UndCC_Valid
        pass
    return await (arg,)  # UndCC_Valid


# Trailing comma on the same line as the closing delimiter
FILES = [
    'setup.cfg',
    'tox.ini',
    ]  # UndCC_Valid
initialize(FILES,
           error=True,
           )  # UndCC_Valid
FILES = ['setup.cfg', 'tox.ini',]  # UndCC_Violation
initialize(FILES, error=True,)  # UndCC_Violation
FILES = ['setup.cfg',]  # UndCC_Violation - a list, not a tuple
FILES = {'setup.cfg',}  # UndCC_Violation
FILES = {'a': 1,}  # UndCC_Violation
FILES = ('setup.cfg', 'tox.ini',)  # UndCC_Violation
initialize(FILES,)  # UndCC_Violation - a call, not a tuple
initialize((FILES,))  # UndCC_Valid
value = table[key, key,]  # UndCC_Violation
FILES = [
    'setup.cfg', 'tox.ini',]  # UndCC_Violation
FILES = ('setup.cfg',  # UndCC_Valid
         )
FILES = ['setup.cfg',  # comment
         ]  # UndCC_Valid


def params(a, b,):  # UndCC_Violation
    return a, b  # UndCC_Valid


def param(a,):  # UndCC_Violation
    return a


class Base:
    pass


class Derived(Base,):  # UndCC_Violation
    pass


def matcher(command):
    match command,:  # UndCC_Violation
        case (1,):  # UndCC_Valid
            pass
        case [1,]:  # UndCC_Violation
            pass
    match (command,):  # UndCC_Valid
        case _:
            pass


with contextlib.suppress(ValueError,):  # UndCC_Violation
    pass
with contextlib.suppress((ValueError,)):  # UndCC_Valid
    pass
del total,  # UndCC_Violation
from os import (path,)  # UndCC_Violation - an import list, not a tuple
from os import (path, sep,)  # UndCC_Violation
from os import (path)  # UndCC_Valid
with (open(__file__) as handle,):  # UndCC_Violation
    pass
with (open(__file__) as handle,
      ):  # UndCC_Valid
    pass


def gen[T,](a: T) -> T:  # UndCC_Violation - type parameters
    return a


class Box[T,]:  # UndCC_Violation
    pass


type Alias[T,] = list[T]  # UndCC_Violation
type = (1,)  # UndCC_Valid
items = type[0,]  # UndCC_Valid
