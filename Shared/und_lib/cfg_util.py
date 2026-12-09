"""
Helpers for control flow graphs: telling statements from the nodes that only
mark a statement's shape, finding unreachable statements, and following
if/else-if chains.
"""

import understand

# Control flow nodes that mark the shape of a statement instead of being a
# statement themselves. Anything starting with "end-" is also implicit.
IMPLICIT_KINDS = frozenset([
  "start",
  "end",
  "else",
  "elsif",
  "select-else",
  "else-where",
  "else-where-cond",
  "try-else",
  "while-for-else",
  "loop",
  "block-begin",
  "accept-block-begin",
  "do-while",
  "repeat-until",
  "until",
  "passive-implicit",
])

# Labels the control flow graph uses for the branch not taken. Languages
# differ, so accept both spellings.
FALSE_LABELS = frozenset(["no", "false"])

def is_implicit(kind):
  """
  True if a control flow node marks the shape of a statement instead of
  being a statement itself.
  """
  return kind in IMPLICIT_KINDS or kind.startswith("end-")

# A return out of a try goes to a finally only through a deferred edge, so
# without them a finally after a try that always returns looks unreachable.
ALL_EDGES = understand.CFNode_Normal | understand.CFNode_Deferred

def reachable_nodes(cfg):
  """Return the set of nodes some path from the start of cfg arrives at."""
  reached = set()
  start = cfg.start()
  toVisit = [start] if start else []
  while toVisit:
    node = toVisit.pop()
    if node in reached:
      continue
    reached.add(node)
    toVisit.extend(node.children(ALL_EDGES))
  return reached

def unreachable_nodes(owner, lex=None):
  """
  Return the statements in owner's control flow graph that no path from the
  start reaches. owner is a function, or a file whose language gives code
  outside functions its own graph. lex is a lexer for the file the graph is
  in; without one, the file is lexed only if there are unreachable nodes to
  check.
  """
  cfg = owner.control_flow_graph()
  if not cfg or not cfg.start():
    return []
  reached = reachable_nodes(cfg)
  candidates = [node for node in cfg.nodes()
    if node not in reached and not is_implicit(node.kind())]
  if not candidates:
    return []
  if lex is None:
    lex = definition_lexer(owner)
  return [node for node in candidates if not is_empty_statement(lex, node)]

def definition_lexer(owner):
  if owner.kind().check("file"):
    file = owner
  else:
    ref = owner.ref("definein, body declarein")
    file = ref.file() if ref else None
  if not file:
    return None
  try:
    return file.lexer(lookup_ents=False)
  except understand.UnderstandError:
    return None

def is_empty_statement(lex, node):
  """
  True for a node that is only a stray ";", such as one after a macro that
  ends in a block. It is not code, even though the graph has a node for it.
  """
  if not lex or node.line_begin() is None or node.column_begin() is None:
    return False
  if node.line_begin() != node.line_end():
    return False
  lexeme = lex.lexeme(node.line_begin(), node.column_begin())
  return bool(lexeme) and lexeme.text() == ";" and (
    node.column_end() is None or node.column_end() - node.column_begin() <= 1)

def false_branch(node):
  """
  Return the child a conditional falls through to when its condition fails,
  or None if the graph does not label the branches.
  """
  for child in node.children():
    label = node.child_label(child)
    if label and label.lower() in FALSE_LABELS:
      return child
  return None

def is_else_if(lexer, innerIf):
  """
  True if the conditional inside an else is written "else if" rather than
  opening a block, as in "else { if (x) ... }" or Pascal's "else begin if".
  The control flow graph is the same shape either way, so the source is the
  only thing that tells them apart.
  """
  line = innerIf.line_begin()
  if not lexer or line is None:
    return False

  # An else and its if are usually on one line, but allow for a wrapped one.
  previous = None
  for lexeme in lexer.lexemes(max(1, line - 2), line):
    if lexeme.token() in ("Whitespace", "Newline", "Comment"):
      continue
    if (lexeme.text().lower() == "if" and lexeme.line_begin() == line and
        previous is not None and previous.text().lower() == "else"):
      return True
    previous = lexeme
  return False
