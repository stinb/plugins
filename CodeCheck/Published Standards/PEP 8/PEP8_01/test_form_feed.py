# A form feed is not a line break
NAME = 'x'  # trailing form feed 


def hello():
	print("hello")  # UndCC_Violation(0)


def spaced():
    print("hello")  # UndCC_Violation(1)
