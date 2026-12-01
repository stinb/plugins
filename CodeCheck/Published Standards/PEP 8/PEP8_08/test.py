"""Module docstring."""  # UndCC_Valid

a = 'single'  # UndCC_Violation(double)
b = 'single'  # UndCC_Violation(double)
c = 'single'  # UndCC_Violation(double)
d = "double"  # UndCC_Violation(single,consistent)
e = ''  # UndCC_Violation(double)
f = ""  # UndCC_Violation(single,consistent)

# Contains the other quote character
g = "it's"  # UndCC_Valid
h = 'say "hi"'  # UndCC_Valid
i = "it's \"x\""  # UndCC_Valid - both quote characters
x = 1  # UndCC_Valid - comment with 'quotes' and "quotes"

# Backslashes the other quote character would avoid
j = 'don\'t'  # UndCC_Violation
k = "say \"hi\""  # UndCC_Violation
l = 'it\'s "x"'  # UndCC_Valid - other quote also present
m = r'don\'t'  # UndCC_Violation(double) - raw string, no escape rule
n = 'back\\'  # UndCC_Violation(double) - escaped backslash, not a quote
o = 'a\\\'b'  # UndCC_Violation - escaped backslash then escaped quote
p = b'don\'t'  # UndCC_Violation - bytes
q = f'don\'t {a}'  # UndCC_Violation - f-string
q2 = rf'don\'t {a}'  # UndCC_Violation(double) - raw f-string

# Prefixes
r1 = rb'x'  # UndCC_Violation(double)
r2 = Rb"x"  # UndCC_Violation(single,consistent)
r3 = f'{a}'  # UndCC_Violation(double)
r4 = rf"{a}"  # UndCC_Violation(single,consistent)
r5 = u'x'  # UndCC_Violation(double)
r6 = f'{a["k"]}'  # UndCC_Valid - contains double quotes
r7 = f"{a['k']}"  # UndCC_Valid - contains single quotes

# Triple-quoted
t1 = '''text'''  # UndCC_Violation
t2 = """text"""  # UndCC_Valid
t3 = '''say "hi"'''  # UndCC_Valid - ends with a double quote
t4 = '''has """ inside'''  # UndCC_Valid
t5 = r'''raw'''  # UndCC_Violation
t6 = '''don't'''  # UndCC_Violation
t7 = f'''{a}'''  # UndCC_Violation


def func():
    '''Docstring.'''  # UndCC_Violation
    return 'x'  # UndCC_Violation(double)


# Implicit concatenation
s1 = ('a'  # UndCC_Violation(double)
      "b")  # UndCC_Violation(single,consistent)

# Python 3.12 f-string reusing its quote character
s2 = f"{a["k"]}"  # UndCC_Violation(single,consistent)
