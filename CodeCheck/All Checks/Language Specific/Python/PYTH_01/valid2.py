# UndCC_Valid
import collections.abc
import enum
from typing import TYPE_CHECKING

try:
  import threading
except ImportError:
  import dummy_threading as threading

from used import valid as str
from used import valid as OnlyAnnotated

if TYPE_CHECKING:
  from used import valid as TypeOnly
  import unused as TypeOnlyModule

__all__ = ['enum']


def f(a: collections.abc.Sequence, b: "OnlyAnnotated", c: "TypeOnly", d: "TypeOnlyModule") -> None:
  isinstance(a, collections.abc.Sequence)
  threading.RLock()
  str(b)

from used import (
    first,
    second,
)
x: "first" = second
