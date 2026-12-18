def used():
  return 1


def _unused_function():  # UndCC_Violation
  return 2


def f():
  set_only = 1  # UndCC_Violation
  read = used()
  return read


import ctypes


class Layout(ctypes.Structure):
  _fields_ = [("a", ctypes.c_int)]  # UndCC_Valid


import enum


class Color(enum.Enum):
  RED = 1

  @classmethod
  def _missing_(cls, value):  # UndCC_Valid
    return cls.RED
