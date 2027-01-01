# Continuation line aligned with spaces after the tab
def hello():
	print("hello",  # UndCC_Violation(0)
	      "bye")  # UndCC_Violation(1)
