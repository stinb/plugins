# UndCC_Valid
from __future__ import annotations
import os.path
import abc
import functools
import json
import logging
import enum
import unused as un
from used import *
from used import valid, valid as other

__all__ = ['json']


class A(abc.ABC):
  pass


@functools.wraps(valid)
def f(x=os.path.sep):
  return other(x)


class E(enum.Enum):
  a = 1


log: logging.Logger = None
print(un)
