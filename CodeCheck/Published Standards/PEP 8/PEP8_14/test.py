# Inline comments separated by two spaces and starting with "# "
x = 1  # UndCC_Valid
y = x + 1      # UndCC_Valid - more than two spaces
z = 2	 # UndCC_Valid - a tab and a space
attr = 3  #: UndCC_Valid - Sphinx attribute comment
bare = 4  #

# Fewer than two spaces before the comment
a = 1 # UndCC_Violation
b = 2# UndCC_Violation
c = 3	# UndCC_Violation - a single tab

# Wrong start
d = 4  #UndCC_Violation
e = 5  #!UndCC_Violation
f = 6  ## UndCC_Violation
f2 = 6  ##UndCC_Violation
g = 7  #  UndCC_Violation - two spaces after #
h = 8  #:  UndCC_Violation - two spaces after #:


def func(arg1,  # UndCC_Valid - inside brackets
         arg2): # UndCC_Violation
    text = """
    not a comment # inside a string
    """ # UndCC_Violation - after a multi-line string
    total = (arg1 +  # UndCC_Valid
             arg2)  #UndCC_Violation
    return [
        # UndCC_Valid - a comment on its own line is a block comment
        total, text,
    ]


value = 1 + \
    2  # UndCC_Valid - after a backslash continuation
#UndCC_Valid - block comments are not checked here
