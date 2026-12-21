#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Block comment at the top level.  # UndCC_Valid
#Missing space.  # UndCC_Violation
#: A Sphinx attribute comment.  # UndCC_Valid
#!Not a shebang.  # UndCC_Violation
## Too many hashes.  # UndCC_Violation
# A line of only # characters, checked by having no annotation:  # UndCC_Valid
###
#  # UndCC_Valid - a paragraph separator
#   Indented text inside the comment.  # UndCC_Valid
#	Tab after the hash.  # UndCC_Violation
import os


def documented():
    # Indented to the level of the code that follows.  # UndCC_Valid
    #
    # Second paragraph.  # UndCC_Valid
    total = 0
# Not indented with the body.  # UndCC_Violation
    total += 1
        # Indented too far.  # UndCC_Violation
    total += 2
    if total:
        total -= 1
        # End of the if block, before a dedent.  # UndCC_Valid
    # Comment for the return.  # UndCC_Valid
    return total
    # End of the function body.  # UndCC_Valid


def nested(items):
    for item in items:
        if item:
            print(item)
        # Between two dedented levels.  # UndCC_Valid
      # Not a block level.  # UndCC_Violation
    return items


def header_then_comment():
# Body comment at column 0.  # UndCC_Violation
    return 1


if os.sep:
    value = 1
    # Before the else.  # UndCC_Valid
else:
    value = 2

items = [
    1,
# Inside brackets, the indentation is not checked.  # UndCC_Valid
    2,
    #Missing space inside brackets.  # UndCC_Violation
]
total = 1 + \
    2
# After a backslash continuation.  # UndCC_Valid
value = 1  #Inline comments are a separate rule.  # UndCC_Valid
value = 2  # An inline comment
           # continued on the next line.  # UndCC_Valid
           # And the line after.  # UndCC_Valid
value = 3  # An inline comment
             # not lined up under it.  # UndCC_Violation
value = 4  # An inline comment

           # after a blank line.  # UndCC_Violation
text = """
#Not a comment, a string.
"""  # UndCC_Valid


class Container:
    value = 1
# Before a top-level definition.  # UndCC_Valid


def last():
    return 1
        # Indented too far at the end of the file.  # UndCC_Violation
