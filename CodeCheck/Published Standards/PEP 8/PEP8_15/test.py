"""Tests for documentation strings."""


def documented():  # UndCC_Valid
    """Return an ex-parrot."""


def undocumented():  # UndCC_Violation
    pass


async def undocumented_async():  # UndCC_Violation
    pass


def one_liner(): return 1  # UndCC_Violation


def inline_doc(): """Return."""  # UndCC_Valid


def commented_only():  # UndCC_Violation - a comment is not a docstring
    # Does something.
    pass


def _private():  # UndCC_Valid - non-public function
    pass


def outer(a: int = 1, b={'k': 2}) -> dict[str, int]:  # UndCC_Valid
    """Return a dict."""

    def inner():  # UndCC_Valid - defined inside a function
        pass

    class Local:  # UndCC_Valid - defined inside a function
        def method(self):  # UndCC_Valid
            pass


class Undocumented(object):  # UndCC_Violation
    def method(self):  # UndCC_Violation
        pass


class Documented:  # UndCC_Valid
    """A documented class."""

    def __init__(self):  # UndCC_Violation - public
        pass

    @property
    def value(self):  # UndCC_Valid
        """The value."""

    @value.setter
    def value(self, new):  # UndCC_Valid - setter
        pass

    @overload
    def get(self, key: str) -> int: ...  # UndCC_Valid - overload stub

    def _no_comment(self,  # UndCC_Violation
            other):
        pass

    def _trailing(self):  # Does something.
        pass

    def _below(self):
        # Does something.
        pass

    def _documented(self):  # UndCC_Valid
        """Does something."""

    # A comment above the def line does not count.
    def _above(self,  # UndCC_Violation
            other):
        pass


class _Hidden:  # UndCC_Valid - non-public class
    def method(self):  # UndCC_Valid - public name in a non-public class
        pass

    def __init__(self):  # UndCC_Valid - dunder in a non-public class
        pass

    def _helper(self,  # UndCC_Violation
                other):
        pass


if True:  # UndCC_Valid
    def conditional():  # UndCC_Violation
        pass


def closing_on_text_line():  # UndCC_Valid
    """Summary.

    More detail."""  # UndCC_Violation


def closing_alone():  # UndCC_Valid
    """Summary.

    More detail.
    """  # UndCC_Valid


def split_one_liner():  # UndCC_Valid
    """Return an ex-parrot.
    """  # UndCC_Violation


def long_one_liner():  # UndCC_Valid
    """
    A single line that is too long to fit beside its quotes within limit.
    """  # UndCC_Valid


def _private_quotes():  # UndCC_Valid
    r"""Summary.

    More detail."""  # UndCC_Violation


def data():  # UndCC_Valid
    """Return data."""
    text = """not a docstring,
    so not checked"""  # UndCC_Valid
    return text
