# Spaces inside multi-line strings in a file indented with tabs
TEXT = """first
    second
"""


def hello():
	print("hello")  # UndCC_Violation(0)


def documented():
	"""Summary.

    Text indented with spaces.
    """


def spaced():
    print("hello")  # UndCC_Violation(1)
