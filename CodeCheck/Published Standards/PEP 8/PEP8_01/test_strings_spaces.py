# Tabs inside multi-line strings in a file indented with spaces
TEXT = """first
	second
"""
NAME = 'x'
FTEXT = f"""first
	{NAME}
	second
"""


def hello():
    print("hello")  # UndCC_Violation(1)


def documented():
    """Summary.

	Tabbed text.
	"""


def tabbed():
	print("hello")  # UndCC_Violation(0)
