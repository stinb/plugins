"""
Find unused variables and functions in a file.

Each function returns the define or declare reference that found the entity,
so a caller can count entities, report one violation per entity at that
reference, or follow the entity's other references to its lines.
"""

import re

import understand
import und_lib.kind_util as kind_util
from special_member_function import is_special_member_function

# VHDL reads a signal by mapping it to a port or waiting on it. Modifying a
# variable, as in "x++" or "x += n", only reads it to write it back, so a
# counter nothing else reads is unused; one whose value is used, as in
# "y = x++", also has a use.
READ_REF_KINDS = ("useby, addr useby, callby, mapby, waitby,"
  "deref useby, deref setby, deref modifyby")

# Some parsers record "x.member = 1", C#'s "x.Event += handler", Pascal's
# "p^ := 1", or Fortran's "x%member = 1", as a set or modify of x rather than a use, so one followed by
# these is really a read of the variable. The C and C++ parser records a use
# of x whenever a member is read, so there a write through a member is only a
# write.
MEMBER_ACCESS = frozenset([".", "->", "?.", "[", "^", "%"])

# Objects that aren't reported: a Pascal resourcestring is read by
# translation tools, an Ada task or protected object runs or is entered
# without being read, an Ada external object is defined outside the
# project, and reading or writing a property can run its accessors, or
# implement an interface. Parameters are reported by none of these
# functions; a C++ template's non-type parameters are counted as locals.
SKIPPED_OBJECT_KIND_STR = ("pascal resourcestring, ada task, ada protected,"
  "ada external, unknown, basic property, csharp property, pascal property,"
  "c objc property, python attribute property")

ENUMERATOR_KIND_STR = ("c enumerator ~unknown ~unresolved,"
  "pascal enumerator local ~unknown ~unresolved,"
  "ada enumeration literal ~unknown ~unresolved")

ADA_EXCEPTION_KIND_STR = "ada exception ~object ~unknown ~unresolved"

# Ada records a use of an enumeration literal or an exception as a Ref. A
# representation clause names a literal without using it.
ADA_USE_KINDS = ("useby, refby ~representation, raiseby, handleby, renameby,"
  "instanceof copy, instance copy")

# Ada aspects that map an object onto hardware or make every access to it
# observable.
VOLATILE_ASPECTS = frozenset(["address", "volatile", "atomic",
  "volatile_full_access"])

# Ada aspects that fix a record's layout or interface it to other code, so
# its components can be read without being named, as raw memory.
ADA_LAYOUT_ASPECTS = frozenset(["pack", "size", "object_size", "alignment",
  "bit_order", "scalar_storage_order", "unchecked_union", "convention",
  "volatile", "atomic", "volatile_full_access", "import", "export"])

# Lexemes to read through an Ada record declaration looking for its aspects.
MAX_RECORD_LEXEMES = 5000

# Java serialization reads serialVersionUID by reflection.
IGNORED_MEMBER_NAMES = frozenset(["serialVersionUID"])

# A declaration that runs on this long without a ";" wasn't parsed as
# expected, so it's treated as ending where it starts.
MAX_DECLARATION_LINES = 50

# Calls to constructors and destructors are followed only this deep when
# deciding whether creating or destroying an object runs code.
MAX_CALL_DEPTH = 5

# Names the parsers reserve for variables nobody is meant to read, such as C++
# range-for temporaries.
IGNORED_VARIABLE_NAMES = frozenset(["...", "[unnamed]"])


# Ada records Proc'Access and Proc'Address as refby, and instantiating a
# generic subprogram as instance.
FUNCTION_USE_KINDS = "callby, useby, specializeby, renameby, refby, instance"

# Ada gives a subprogram body a "declare body" reference rather than "define".
FUNCTION_DEFINE_KINDS = "define, declare body"

# Declarations the compiler makes up or that "= delete" removes aren't written
# as code anyone could delete.
FUNCTION_DECLARE_KINDS = "declare ~implicit ~delete ~body"

# C# accessors are reached through their property, indexer or event.
CSHARP_ACCESSOR_NAMES = frozenset(["get", "set", "init", "add", "remove"])

# The runtime calls a C# method with one of these attributes around
# serialization.
CSHARP_SERIALIZATION_CALLBACKS = frozenset(["OnDeserialized", "OnDeserializing",
  "OnSerialized", "OnSerializing"])

# Methods the Enum machinery calls on a Python Enum subclass.
PYTHON_ENUM_HOOKS = frozenset(["_generate_next_value_", "_missing_"])

# Tokens after which a "function" keyword starts an expression rather than a
# declaration. Code that leaves out semicolons can put a declaration after
# ")" or a name, so only tokens that must be followed by an expression count.
WEB_EXPRESSION_CONTEXTS = frozenset(["=", "(", ",", ":", "[", "?", "!", "||",
  "&&", "??", "||=", "&&=", "??=", "=>", "return", "new", "typeof", "void",
  "yield", "await"])

# Methods Java serialization calls by reflection.
JAVA_SERIALIZATION_METHODS = frozenset(["writeObject", "readObject",
  "readObjectNoData", "writeReplace", "readResolve"])

# Calling conventions for callers outside Pascal, such as COM interfaces and
# Windows callbacks.
PASCAL_EXTERNAL_CONVENTIONS = frozenset(["stdcall", "safecall"])

# Routine directives to look through after a Pascal heading, such as
# "overload; stdcall;".
MAX_DIRECTIVES = 12

# A function the one it overrides can call: Visual Basic gives an Overrides,
# Overridable, MustOverride or NotOverridable method one of these kinds rather
# than Virtual.
VIRTUAL_KIND_STR = ("virtual, basic overridable, basic mustoverride,"
  "basic notinheritable")

# Tokens to read through a Visual Basic method heading looking for Handles.
MAX_HEADING_LEXEMES = 200

# Lambdas, Rust closures and unnamed functions are used where they're
# written, Ada tasks and protected objects run or are entered without being
# called, a Fortran
# main program or block data unit is linked in rather than called, a VHDL
# process runs concurrently, a VHDL architecture is bound to its entity, and a
# Pascal unit or program isn't a routine.
SKIPPED_FUNCTION_KINDS = ("lambda, unnamed, rust closure, ada task, ada protected,"
  "fortran main, fortran block data, vhdl process, vhdl architecture, "
  "pascal compunit")

# How much visibility outside its own file an unused entity can have and still
# be reported.
VISIBILITY_ALL = "all"
# Not one with a shared declaration: a C or C++ entity that isn't private and
# is declared or defined in a header.
VISIBILITY_SHARED = "shared"
# Only one with limited visibility, which code outside the project couldn't
# use.
VISIBILITY_LIMITED = "limited"

class Rules:
  """
  Which unused entities are reported. The defaults are what the unused-code
  metrics count; the Unused Code report sets them from its options.
  """
  def __init__(self, visibility=VISIBILITY_LIMITED, implicit_uses=True,
      effects=True, deleted=True):
    self.visibility = visibility
    # Allow constructors, operators and anything in a template, which can be
    # called from inside a template without any recorded call.
    self.implicit_uses = implicit_uses
    # Allow objects whose creation or destruction has an effect: one whose
    # class has a destructor, a global whose creation runs code, and a
    # volatile object.
    self.effects = effects
    # Allow a private special member function that's declared and never
    # defined, the old way to delete one.
    self.deleted = deleted

METRIC_RULES = Rules()

# Options that set Rules, so every plugin that offers them uses the same ids
# and text, and a saved configuration means the same rules in each
OPT_VISIBILITY = "allow_visible_entities"
OPT_DELETED = "allow_deleted_entities"
OPT_IMPLICIT = "allow_implicit_uses"
OPT_EFFECTS = "allow_effects"

VISIBILITY_TEXT = "Allow entities that other code could use"
DELETED_TEXT = 'Allow "deleted" entities'
IMPLICIT_TEXT = "Allow constructors, operators and template members"
EFFECTS_TEXT = "Allow objects whose creation or destruction has an effect"

VISIBILITY_CHOICES = {
  "None": VISIBILITY_ALL,
  "Those with a shared declaration": VISIBILITY_SHARED,
  "All without limited visibility": VISIBILITY_LIMITED,
}

def define_options(options, defaults=METRIC_RULES):
  """Define the options, set to the rules in defaults."""
  visibility = next(text for text, value in VISIBILITY_CHOICES.items()
    if value == defaults.visibility)
  options.choice(OPT_VISIBILITY, VISIBILITY_TEXT, list(VISIBILITY_CHOICES),
    visibility)
  options.checkbox(OPT_DELETED, DELETED_TEXT, defaults.deleted)
  options.checkbox(OPT_IMPLICIT, IMPLICIT_TEXT, defaults.implicit_uses)
  options.checkbox(OPT_EFFECTS, EFFECTS_TEXT, defaults.effects)

def rules_from_options(options):
  """Return the Rules the options set."""
  return Rules(
    visibility=VISIBILITY_CHOICES.get(options.lookup(OPT_VISIBILITY),
      METRIC_RULES.visibility),
    implicit_uses=bool(options.lookup(OPT_IMPLICIT)),
    effects=bool(options.lookup(OPT_EFFECTS)),
    deleted=bool(options.lookup(OPT_DELETED)))

def passes_visibility(ent, rules, has_limited_visibility):
  """
  True if rules allow reporting ent, given has_limited_visibility, the test
  for whether code outside the project could use it.
  """
  if rules.visibility == VISIBILITY_ALL:
    return True
  if rules.visibility == VISIBILITY_SHARED:
    language = ent.language()
    # Ada and VHDL declare everything another unit can use in a package
    # spec, Pascal in a unit's interface section, and Python by leaving the
    # leading underscore off a name, so their shared declarations are exactly
    # the ones without limited visibility.
    if language in ("Ada", "Pascal", "Python", "VHDL"):
      return has_limited_visibility(ent)
    # C# and Java have no headers; code outside the assembly or package can
    # use a public or protected member.
    if language in ("C#", "Java"):
      return not ent.kind().check("public, protected")
    # Other files can use a Web class's public or protected members and what
    # a module exports.
    if language == "Web":
      return not (ent.kind().check("public, protected") or
        ent.refs("definein export, declarein export"))
    # A module is Fortran's shared declaration: any unit can use what it
    # makes public. A procedure outside a module is like a C function in a
    # source file.
    if language == "Fortran":
      return has_limited_visibility(ent) or not fortran_module(ent)
    return not has_shared_declaration(ent)
  return has_limited_visibility(ent)

def fortran_module(ent):
  """Return the Fortran module that ent is declared in, or None."""
  ent = ent.parent()
  while ent and not ent.kind().check("file"):
    if ent.kind().check("module"):
      return ent
    ent = ent.parent()
  return None

def is_instance_copy(ent):
  """True for the copy of a generic's declaration in an Ada instance, which
  can't be removed without changing the generic."""
  return bool(ent.refs("instanceof copy, instance copy"))

def has_shared_declaration(ent):
  """True if ent isn't private and is declared or defined in a header."""
  if ent.kind().check("private"):
    return False
  return any(ref.file().kind().check("header file")
    for ref in ent.refs("definein, declarein"))

def unused_variables(file, lexers=None, rules=METRIC_RULES):
  """Return the define or declare references in file of each local, global
  and member variable that nothing reads."""
  if lexers is None:
    lexers = {}
  return (unused_local_variables(file, lexers, rules) +
    unused_global_variables(file, lexers, rules) +
    unused_member_variables(file, lexers, rules))

def unused_local_variables(file, lexers=None, rules=METRIC_RULES):
  """Return the define or declare reference of each local variable in file
  that nothing reads."""
  if lexers is None:
    lexers = {}
  return [ref for ref in object_refs(file.filerefs("define, declare",
      kind_util.OBJECT_KIND_STR_WITH_UNRESOLVED))
    if is_local(ref.ent()) and is_unused_local_reference(ref, lexers, rules)]

def unused_function_local_variables(func, lexers=None, rules=METRIC_RULES):
  """Return the define or declare reference of each local variable of func
  that nothing reads."""
  if lexers is None:
    lexers = {}
  return [ref for ref in object_refs(func.refs("define, declare",
      kind_util.OBJECT_KIND_STR_WITH_UNRESOLVED))
    if is_local(ref.ent()) and is_unused_local_reference(ref, lexers, rules)]

def object_refs(refs):
  """
  Return one of refs for each object they define or declare, preferring a
  define, such as a C global's definition over its extern declaration. An
  Ada object can be declared in both a specification and a body. Skipped
  kinds, and unresolved objects other than C and C++ globals, are left out,
  as are objects of a scope the project doesn't define, such as the result
  of a Fortran interface body for an external function.
  """
  found = {}
  for ref in refs:
    var = ref.ent()
    if var.kind().check(SKIPPED_OBJECT_KIND_STR):
      continue
    if var.kind().check("unresolved") and var.language() != "C++":
      continue
    parent = var.parent()
    if parent and parent.kind().check("unresolved"):
      continue
    first = found.get(var)
    if first is None or (ref.kind().check("define") and
        not first.kind().check("define")):
      found[var] = ref
  return list(found.values())

def is_local(var):
  """True for a local variable, or for a C++ template's non-type parameter,
  which only the template can use."""
  return (kind_util.object_scope(var) == "local" or
    var.kind().check("c templateparameter"))

def is_reported_object(var, scope):
  """True if var is a global or member of the given scope that isn't a
  parameter, such as a VHDL port or an Ada generic's formal object, which are
  interfaces."""
  if (kind_util.object_scope(var) != scope or
      var.kind().check(kind_util.PARAMETER_KIND_STR)):
    return False
  # A JavaScript property outside a class is usually one assigned to an
  # object, such as a request's headers, rather than a declared field.
  if scope == "member" and var.language() == "Web":
    parent = var.parent()
    return bool(parent) and parent.kind().check(kind_util.CLASS_KIND_STR)
  return True

def is_unused_local_reference(ref, lexers, rules):
  """True if nothing reads the local variable that ref defines or declares,
  and the declaration was written in the source."""
  var = ref.ent()
  return (is_written_name(file_lexer(ref.file(), lexers), ref) and
    is_unused_local_variable(var, lexers, rules))

def is_unused_local_variable(var, lexers=None, rules=METRIC_RULES):
  """
  True if nothing reads local variable var. Pass the same lexers dictionary
  to each call for variables in the same file, so the file is lexed at most
  once.
  """
  if is_instance_copy(var):
    return False
  # Ada requires a loop variable even when the body doesn't read it.
  if var.kind().check("loop"):
    return False
  # Python marks a deliberately unused name, such as one a tuple unpacks,
  # with a leading underscore, as JavaScript and TypeScript do, whose
  # compiler doesn't report one as unused.
  if var.language() in ("Python", "Web") and var.name().startswith("_"):
    return False
  # A Pascal function returns the value assigned to its implicit Result.
  if var.language() == "Pascal" and var.name().lower() == "result":
    return False
  if var.language() == "Fortran" and is_fortran_result(var):
    return False
  return (is_unread(var, lexers, rules) and
    not (rules.effects and has_destructor(var)))

def is_fortran_result(var):
  """True for the variable a Fortran function's RESULT clause names, which
  the caller reads. It's defined on the function's own heading."""
  func = var.parent()
  if not func or not func.kind().check("function"):
    return False
  heading = func.ref("definein")
  define = var.ref("definein")
  return bool(heading and define and heading.file() == define.file() and
    heading.line() == define.line())

def is_unread(var, lexers=None, rules=METRIC_RULES):
  """True if nothing reads variable var. Writes alone don't count."""
  name = var.name()
  if name in IGNORED_VARIABLE_NAMES:
    return False
  # Python marks a throwaway variable "_", and the runtime reads names such
  # as __all__ and __slots__. In C#, "_" is a discard, as in "out int _".
  language = var.language()
  # A name like _fields_ is read by the runtime, such as by ctypes or Enum.
  if language == "Python" and (name == "_" or name.startswith("__") or
      (len(name) > 2 and name.startswith("_") and name.endswith("_"))):
    return False
  if language == "C#" and name == "_":
    return False
  if var.refs(READ_REF_KINDS) or (rules.effects and is_volatile(var, lexers)):
    return False
  # Assigning to a reference changes the variable it refers to.
  if (var.type() or "").endswith("&") and var.refs("setby ~init, modifyby"):
    return False
  if var.language() == "C++":
    return True
  if lexers is None:
    lexers = {}
  for setref in var.refs("setby ~init, modifyby"):
    if is_member_write(file_lexer(setref.file(), lexers), setref):
      return False
  return True

def is_volatile(var, lexers=None):
  """
  True if writing var has an effect of its own: a C or C++ volatile object,
  or an Ada object with an address clause or a Volatile or Atomic aspect,
  such as a hardware register.
  """
  if "volatile" in (var.type() or "").split():
    return True
  if var.language() != "Ada":
    return False
  ref = var.ref("declarein")
  if not ref:
    return False
  lex = file_lexer(ref.file(), lexers if lexers is not None else {})
  end = declaration_end(lex, ref)
  lexeme = lex.lexeme(ref.line(), ref.column()) if lex else None
  while lexeme and (lexeme.line_begin(), lexeme.column_begin()) <= end:
    if lexeme.text().lower() in VOLATILE_ASPECTS:
      return True
    lexeme = lexeme.next(ignore_whitespace=True, ignore_comments=True)
  return False

def file_lexer(file, lexers):
  if file not in lexers:
    try:
      lexers[file] = file.lexer(lookup_ents=False)
    except understand.UnderstandError:
      lexers[file] = None
  return lexers[file]

def has_destructor(var):
  """
  True for a C++ object whose class declares a destructor. Such an object,
  like a lock guard, does its work when it is created and destroyed, so it is
  not unused just because nothing reads it.
  """
  if var.language() != "C++":
    return False
  for cls in class_types(var):
    for member in cls.ents("define, declare", "member function"):
      if member.name().startswith("~"):
        return True
  return False

def is_member_write(lex, setref):
  if not lex:
    return False
  lexeme = lex.lexeme(setref.line(), setref.column())
  if not lexeme:
    return False
  nxt = lexeme.next(ignore_whitespace=True)
  return bool(nxt) and nxt.text() in MEMBER_ACCESS

def unused_global_variables(file, lexers=None, rules=METRIC_RULES):
  """
  Return the define or declare reference of each global variable in file
  that nothing reads and that rules allow reporting.
  """
  if lexers is None:
    lexers = {}
  result = []
  for ref in object_refs(file.filerefs("define, declare",
      kind_util.OBJECT_KIND_STR_WITH_UNRESOLVED)):
    var = ref.ent()
    if not is_reported_object(var, "global"):
      continue
    # A C or C++ global is reported where it's defined, unless the project
    # never defines it and it has only extern declarations.
    if (var.language() == "C++" and not ref.kind().check("define") and
        not var.kind().check("unresolved")):
      continue
    if (is_written_name(file_lexer(file, lexers), ref) and
        passes_visibility(var, rules,
          lambda var: object_has_limited_visibility(var, ref)) and
        is_unused_global_variable(var, lexers, rules)):
      result.append(ref)
  return result

def object_has_limited_visibility(var, ref):
  """True if no code outside the project could use global variable var,
  declared at ref."""
  language = var.language()
  if language == "C++":
    return global_has_limited_visibility(var)
  if language == "Ada":
    return ada_global_has_limited_visibility(var, ref)
  if language == "Fortran":
    return fortran_has_limited_visibility(var)
  # One declared in a unit's implementation section is a Local kind.
  if language == "Pascal":
    return var.kind().check("local")
  if language == "Python":
    name = var.name()
    return name.startswith("_") and not name.startswith("__")
  # A VHDL object in a package is visible to other units unless it's
  # declared only in the package body.
  if language == "VHDL":
    parent = var.parent()
    if not parent or not parent.kind().check("package"):
      return True
    return not var.refs("declarein ~body")
  return False

def fortran_has_limited_visibility(ent):
  """True if ent is private to its Fortran module or is declared inside a
  procedure."""
  return ent.kind().check("local") or bool(ent.refs("definein private,"
    "declarein private, definein bind private, declarein bind private"))

def ada_global_has_limited_visibility(var, ref):
  """
  True if Ada object or record component var, declared at ref, is declared
  in a package body, possibly inside a package nested in that body, so no
  other unit can see it. One in a spec, including its private part, is
  visible to child units.
  """
  file = ref.file()
  ent = var.parent()
  while ent and not ent.kind().check("file"):
    bodies = {r.file() for r in ent.refs("declarein body")}
    specs = {r.file() for r in ent.refs("declarein spec")}
    if file in bodies and file not in specs:
      return True
    ent = ent.parent()
  return False

def global_has_limited_visibility(var):
  """
  True if no other file could use C or C++ global variable var: it's static,
  in an unnamed namespace, or a C++ const, and isn't defined in a header or
  declared extern.
  """
  define = var.ref("definein")
  # A header shares its globals with every file that includes it.
  if not define or define.file().kind().check("header file"):
    return False
  if var.refs("declarein"):
    return False
  if var.kind().check("static") or is_file_local_scope(var.parent()):
    return True
  # A namespace-scope const has internal linkage in C++ but not in C.
  return (define.file().file_type() not in ("C", "Objective-C") and
    is_const_object(var))

def is_const_object(var):
  """True if var itself is const, rather than something it points to."""
  text = (var.type() or "").strip()
  if text.endswith("const"):
    return True
  return text.startswith("const ") and "*" not in text and "&" not in text

def is_unused_global_variable(var, lexers=None, rules=METRIC_RULES):
  """
  True if nothing reads global variable var and creating it runs no code. A
  global lives until the program exits, so unlike a local, having a
  destructor doesn't make it used; running code when it's created or
  destroyed does, as for a registrar or a cleanup object.
  """
  if is_instance_copy(var) or (rules.implicit_uses and is_in_template(var)):
    return False
  return (is_unread(var, lexers, rules) and
    not (rules.effects and runs_code(var, lexers)))

def runs_code(var, lexers=None):
  return bool(initializer_call(var, lexers) or special_member_call(var))

def initializer_call(var, lexers=None):
  """
  Return the function whose result initializes var, as in
  "static bool registered = Register();". Assignments after the declaration
  don't count.
  """
  define = var.ref("definein, declarein")
  if not define:
    return None
  lex = file_lexer(define.file(), lexers if lexers is not None else {})
  start = (define.line(), define.column())
  end = declaration_end(lex, define)
  def within(ref):
    return (ref.file() == define.file() and
      start <= (ref.line(), ref.column()) <= end)
  for ref in var.refs("assign ~functionptr", "function ~lambda"):
    if within(ref):
      return ref.ent()
  # Ada records a call in an initializer on the enclosing package instead,
  # and C++ records a constructor call on the enclosing file.
  for ref in define.ent().refs("call ~inactive"):
    callee = ref.ent()
    if within(ref) and (not is_special_member(callee) or calls_code(callee)):
      return callee
  return None

def declaration_end(lex, ref):
  """
  Return the line and column of the ";" that ends the declaration at ref, or
  ref's own position if it can't be found.
  """
  lexeme = lex.lexeme(ref.line(), ref.column()) if lex else None
  depth = 0
  while lexeme and lexeme.line_begin() < ref.line() + MAX_DECLARATION_LINES:
    text = lexeme.text()
    if text in ("(", "[", "{"):
      depth += 1
    elif text in (")", "]", "}"):
      depth -= 1
    elif text == ";" and depth <= 0:
      return (lexeme.line_begin(), lexeme.column_begin())
    lexeme = lexeme.next(ignore_whitespace=True, ignore_comments=True)
  return (ref.line(), ref.column())

def special_member_call(var):
  """
  Return a user-written constructor or destructor of var's class, or of one
  of its bases, that calls something.
  """
  for cls in class_types(var):
    for func in cls.ents("define, declare", "member function"):
      if is_special_member(func) and calls_code(func):
        return func
  return None

def class_types(var):
  """
  Return the class of the object var holds and its bases, following
  typedefs. A pointer, reference or function doesn't hold an object, so it
  has none.
  """
  # The underlying type text resolves typedefs, so these are ruled out without
  # following type references.
  text = re.sub(r"(\s*\[[^\]]*\])+$", "",
    (var.freetext("UnderlyingType") or var.type() or "").strip())
  if text.endswith(("*", "&", ")")):
    return []
  seen = []
  todo = [ref.ent() for ref in var.refs("typed")]
  while todo:
    ent = todo.pop()
    if ent in seen:
      continue
    seen.append(ent)
    if ent.kind().check("typedef, alias"):
      todo += [ref.ent() for ref in ent.refs("typed")]
    elif ent.kind().check("class, struct, union"):
      todo += [ref.ent() for ref in ent.refs("base")]
  return [ent for ent in seen if ent.kind().check("class, struct, union")]

def is_special_member(func):
  parent = func.parent()
  return bool(parent) and func.name() in (parent.name(), "~" + parent.name())

def calls_code(func, depth=0):
  """
  True if func is user-written and calls something. A call to a constructor
  or destructor only counts if that one calls something in turn, so a
  constructor that just runs an empty base constructor doesn't.
  """
  # Implicit and "= default" functions have no definition.
  if depth > MAX_CALL_DEPTH or not func.refs("definein"):
    return False
  for ref in func.refs("call ~inactive"):
    callee = ref.ent()
    if not is_special_member(callee) or calls_code(callee, depth + 1):
      return True
  return False

def unused_member_variables(file, lexers=None, rules=METRIC_RULES):
  """
  Return the define or declare reference of each member variable in file
  that nothing reads and that rules allow reporting.
  """
  if lexers is None:
    lexers = {}
  result = []
  for ref in object_refs(file.filerefs("define, declare",
      kind_util.OBJECT_KIND_STR)):
    var = ref.ent()
    if (is_reported_object(var, "member") and
        is_written_name(file_lexer(file, lexers), ref) and
        passes_visibility(var, rules,
          lambda var: member_has_limited_visibility(var, lexers)) and
        is_unused_member_variable(var, lexers, rules)):
      result.append(ref)
  return result

def member_has_limited_visibility(var, lexers=None):
  """
  True if only its own class could use member variable var: it's private,
  or its class is defined only in a C++ source file. A struct with no member
  functions is treated as a data layout, whose fields are needed even when
  nothing names them. An Ada record component is limited when its record
  type is declared in a package body and isn't a data layout, and a Fortran
  component when its derived type is private and isn't a data layout.
  """
  if var.language() == "Ada":
    ref = var.ref("declarein")
    return (bool(ref) and ada_global_has_limited_visibility(var, ref) and
      not is_ada_layout_record(var.parent(), lexers))
  if var.language() == "Fortran":
    # A component of a private type is visible only in its module, unless
    # the type lays out memory for C or a SEQUENCE association.
    parent = var.parent()
    return (bool(parent) and fortran_has_limited_visibility(parent) and
      not is_fortran_layout_type(parent, lexers))
  if var.kind().check("private ~protected"):
    return True
  parent = var.parent()
  # A VHDL architecture's signals and constants are visible only inside it.
  if var.language() == "VHDL":
    return bool(parent) and parent.kind().check("architecture")
  if var.language() == "Python":
    name = var.name()
    return name.startswith("_") and not name.startswith("__")
  return (var.language() == "C++" and bool(parent) and
    has_member_functions(parent) and is_file_local_scope(parent))

def is_fortran_layout_type(dtype, lexers=None):
  """True if Fortran derived type dtype is BIND(C) or has a SEQUENCE
  statement, so its components can be read as raw memory without being
  named."""
  define = dtype.ref("definein")
  if not define:
    return False
  lex = file_lexer(define.file(), lexers if lexers is not None else {})
  lexeme = lex.lexeme(define.line(), define.column()) if lex else None
  # Back up to the TYPE keyword so a BIND(C) before the name is seen.
  while lexeme and lexeme.text().lower() != "type":
    lexeme = lexeme.previous(ignore_whitespace=True, ignore_comments=True)
  count = 0
  while lexeme and count < MAX_RECORD_LEXEMES:
    text = lexeme.text().lower()
    if text in ("bind", "sequence"):
      return True
    if text in ("contains", "end", "endtype"):
      return False
    lexeme = lexeme.next(ignore_whitespace=True, ignore_comments=True)
    count += 1
  return False

def is_ada_layout_record(record, lexers=None):
  """
  True if Ada record type record lays out memory: it has a representation
  clause or a layout aspect, or it's converted with Unchecked_Conversion.
  Its components can then be read as raw memory without being named.
  """
  if not record:
    return False
  if record.refs("representation refby"):
    return True
  for ref in record.refs("instanceactualfor"):
    for generic in ref.ent().refs("instanceof"):
      if generic.ent().name().lower() == "unchecked_conversion":
        return True
  if lexers is None:
    lexers = {}
  for ref in record.refs("declarein"):
    if ada_record_aspects(file_lexer(ref.file(), lexers), ref) & ADA_LAYOUT_ASPECTS:
      return True
  return False

def ada_record_aspects(lex, ref):
  """Return the lowercase identifiers in the aspects of the Ada record
  declaration at ref, between its "end record" or "null record" and ";"."""
  lexeme = lex.lexeme(ref.line(), ref.column()) if lex else None
  previous = None
  in_record = False
  for _ in range(MAX_RECORD_LEXEMES):
    if not lexeme:
      return set()
    text = lexeme.text().lower()
    if text == "record":
      if previous in ("end", "null"):
        break
      in_record = True
    # A declaration that isn't a record definition, such as a private type's
    # partial view, ends at its ";".
    elif text == ";" and not in_record:
      return set()
    previous = text
    lexeme = lexeme.next(ignore_whitespace=True, ignore_comments=True)
  names = set()
  while lexeme and lexeme.text() != ";":
    if lexeme.token() == "Identifier":
      names.add(lexeme.text().lower())
    lexeme = lexeme.next(ignore_whitespace=True, ignore_comments=True)
  return names

def has_member_functions(cls):
  if cls.kind().check("class"):
    return True
  for ref in cls.refs("define, declare ~implicit", "member function"):
    return True
  return False

def unused_enumerators(file, lexers=None):
  """
  Return the define or declare reference of each enumerator in file that
  nothing uses and that code outside the project couldn't use: one in a C or
  C++ source file rather than a header, in a Pascal unit's implementation
  section, or in an Ada package body. These aren't counted as unused
  variables, because like the fields of a data layout, an enumerator nobody
  names can still matter, such as a value a protocol defines.
  """
  if lexers is None:
    lexers = {}
  result = []
  for ref in file.filerefs("define, declare", ENUMERATOR_KIND_STR, True):
    ent = ref.ent()
    if (is_written_name(file_lexer(file, lexers), ref) and
        enumerator_has_limited_visibility(ent, ref) and
        not is_used_declaration(ent)):
      result.append(ref)
  return result

def enumerator_has_limited_visibility(ent, ref):
  language = ent.language()
  if language == "Ada":
    return ada_global_has_limited_visibility(ent, ref)
  if language == "Pascal":
    return True
  return not ref.file().kind().check("header file")

def unused_exceptions(file, lexers=None):
  """
  Return the declare reference of each Ada exception in file that nothing
  raises, handles or names, and that's declared in a subprogram or a package
  body.
  """
  if lexers is None:
    lexers = {}
  result = []
  for ref in file.filerefs("declare", ADA_EXCEPTION_KIND_STR, True):
    ent = ref.ent()
    if ((ref.scope().kind().check(kind_util.FUNCTION_KIND_STR) or
        ada_global_has_limited_visibility(ent, ref)) and
        not is_used_declaration(ent)):
      result.append(ref)
  return result

def is_used_declaration(ent):
  if ent.language() == "Ada":
    return bool(ent.refs(ADA_USE_KINDS))
  return bool(ent.refs(READ_REF_KINDS))

def is_unused_member_variable(var, lexers=None, rules=METRIC_RULES):
  # A member lives as long as its object, so like a local, one whose class
  # has a destructor can hold a resource, such as a scope guard.
  if var.name() in IGNORED_MEMBER_NAMES or is_instance_copy(var):
    return False
  if rules.implicit_uses and is_in_template(var):
    return False
  return (is_unread(var, lexers, rules) and
    not (rules.effects and has_destructor(var)) and
    not is_read_with_object(var, lexers))

def is_read_with_object(var, lexers=None):
  """
  True for a C or C++ data layout member whose object is read whole, such as
  when it's passed or assigned by value, which reads every member. A class
  with member functions isn't a layout: its private state can still be dead.
  """
  parent = var.parent()
  if (var.language() != "C++" or not parent or
      not parent.kind().check("struct, union, class") or
      has_member_functions(parent)):
    return False
  if lexers is None:
    lexers = {}
  for ref in parent.refs("typedby"):
    obj = ref.ent()
    type_text = obj.type() or ""
    if (not obj.kind().check("object") or type_text.endswith(("*", "&")) or
        "[" in type_text):
      continue
    for use in obj.refs("useby"):
      lex = file_lexer(use.file(), lexers)
      lexeme = lex.lexeme(use.line(), use.column()) if lex else None
      after = lexeme.next(ignore_whitespace=True) if lexeme else None
      if after is not None and after.text() not in MEMBER_ACCESS:
        return True
  return False

def unused_functions(file, rules=METRIC_RULES):
  """
  Return the references in file that define or declare a function that is
  never used and that rules allow reporting. A function declared in a header
  and defined elsewhere has a reference in each file, and one that is
  declared but never defined still has its declarations.
  """
  result = []
  unused = {}
  lexers = {}
  for ref in file.filerefs(FUNCTION_DEFINE_KINDS + "," + FUNCTION_DECLARE_KINDS,
      kind_util.FUNCTION_KIND_STR_WITH_UNRESOLVED):
    func = ref.ent()
    if func not in unused:
      unused[func] = is_unused_function(func, lexers, rules)
    if unused[func] and is_written_name(file_lexer(file, lexers), ref):
      result.append(ref)
  return result

def is_unused_function(func, lexers=None, rules=METRIC_RULES):
  if func.kind().check(SKIPPED_FUNCTION_KINDS):
    return False
  # A virtual function can be called through the one it overrides.
  if func.kind().check(VIRTUAL_KIND_STR):
    return False
  name = func.name()
  if (func.language() == "Python" and len(name) > 2 and
      name.startswith("_") and name.endswith("_")):
    return False
  if func.language() == "Basic" and is_basic_called_implicitly(func, lexers):
    return False
  if func.language() == "C#" and is_csharp_called_implicitly(func, lexers):
    return False
  if func.language() == "Java" and is_java_called_implicitly(func):
    return False
  if func.language() == "Web" and (is_web_accessor(func, lexers) or
      is_web_function_expression(func, lexers)):
    return False
  if func.language() == "Pascal" and is_pascal_called_implicitly(func, lexers):
    return False
  if rules.implicit_uses and is_implicitly_used(func):
    return False
  if rules.deleted and is_deleted(func):
    return False
  return (passes_visibility(func, rules, has_limited_visibility) and
    not is_function_used(func))

def is_implicitly_used(func):
  """
  True for a function that can be called without any recorded call:
  operators, which syntax and library templates such as std::sort invoke;
  constructors, which templates such as make_unique and emplace_back call;
  anything in a template, where calls through names that depend on a
  template parameter aren't resolved; and Python special methods, such as
  __eq__ and __iter__, and Enum hooks, which syntax and protocols call.
  """
  name = func.name()
  if name.startswith("operator") or is_in_template(func):
    return True
  if func.language() == "Python" and (
      (name.startswith("__") and name.endswith("__")) or
      name in PYTHON_ENUM_HOOKS):
    return True
  parent = func.parent()
  if parent and func.name() == parent.name():
    return True
  # An inherited constructor ("using Base::Base") belongs to the derived class.
  scopes = func.longname().split("::")
  return len(scopes) > 1 and scopes[-1] == scopes[-2]

def is_deleted(func):
  """True for a private special member function that's never defined, the way
  to delete one before C++11, or a private Java constructor with no
  parameters, the way to keep a class from being instantiated."""
  if func.language() == "Java":
    return (func.kind().check("private constructor") and
      not func.ents("define", "parameter"))
  return (func.kind().check("private") and not func.refs("definein") and
    is_special_member_function(func))

def is_web_accessor(func, lexers=None):
  """True for a JavaScript or TypeScript "get x()" or "set x()" accessor, in a
  class or an object literal, which is reached through its property rather
  than called."""
  if func.name() not in ("get", "set") or func.kind().check("method"):
    return False
  ref = func.ref("definein")
  lex = file_lexer(ref.file(), lexers if lexers is not None else {}) if ref else None
  lexeme = lex.lexeme(ref.line(), ref.column()) if lex else None
  name = lexeme.next(ignore_whitespace=True, ignore_comments=True) if lexeme else None
  paren = name.next(ignore_whitespace=True, ignore_comments=True) if name else None
  return bool(paren) and paren.text() == "(" and name.text() != "("

def is_web_function_expression(func, lexers=None):
  """
  True for a JavaScript function written as an expression, such as
  "return function f() {...}" or "res.send = function send() {...}", rather
  than as a declaration. The expression that contains it uses it: returns it,
  assigns it or passes it. An arrow function bound with "const f = ..." is
  used by its name, like a declaration.
  """
  if func.kind().check("method"):
    return False
  ref = func.ref("definein")
  lex = file_lexer(ref.file(), lexers if lexers is not None else {}) if ref else None
  lexeme = lex.lexeme(ref.line(), ref.column()) if lex else None
  if not lexeme:
    return False
  def previous(lexeme):
    return lexeme.previous(ignore_whitespace=True, ignore_comments=True)
  keyword = previous(lexeme)
  if keyword and keyword.text() == "*":
    keyword = previous(keyword)
  if not keyword or keyword.text() != "function":
    return False
  before = previous(keyword)
  if before and before.text() == "async":
    before = previous(before)
  return bool(before) and before.text() in WEB_EXPRESSION_CONTEXTS

def is_java_called_implicitly(func):
  """
  True for a Java method called without a call written in the project: one
  the compiler generates, such as an enum's values() and valueOf(); an
  abstract or interface method, called through the classes that implement
  it; a native method, which is implemented outside Java; or a serialization
  method, which ObjectOutputStream and
  ObjectInputStream call.
  """
  kind = func.kind()
  if kind.check("implicit, abstract, external"):
    return True
  parent = func.parent()
  if parent and parent.kind().check("interface"):
    return True
  return func.name() in JAVA_SERIALIZATION_METHODS

def is_csharp_called_implicitly(func, lexers=None):
  """
  True for a C# method that's called without a recorded call: a property,
  indexer or event accessor; an anonymous method, which some parsers don't
  give a lambda kind; an explicit interface implementation, called through
  the interface; a serialization callback; a static constructor, which the
  runtime calls; and a method declared in an interface, which is called
  through its implementations like a virtual method.
  """
  name = func.name()
  parent = func.parent()
  kind = func.kind()
  if kind.check("constructor") and kind.check("static"):
    return True
  if parent and parent.kind().check("interface"):
    return True
  if (name in CSHARP_ACCESSOR_NAMES and parent and
      parent.kind().check("property, indexer, event")):
    return True
  if name.startswith("(anon_"):
    return True
  for ref in func.refs("use attribute"):
    attr = ref.ent().name()
    if attr.endswith("Attribute"):
      attr = attr[:-len("Attribute")]
    if attr in CSHARP_SERIALIZATION_CALLBACKS:
      return True
  # An explicit implementation is declared with its interface's name, as in
  # "void IDisposable.Dispose()".
  define = func.ref("definein, declarein")
  lex = file_lexer(define.file(), lexers if lexers is not None else {}) if define else None
  lexeme = lex.lexeme(define.line(), define.column()) if lex else None
  previous = lexeme.previous(ignore_whitespace=True, ignore_comments=True) if lexeme else None
  return bool(previous) and previous.text() == "."

def is_basic_called_implicitly(func, lexers=None):
  """
  True for a Visual Basic method that's called without a recorded call: an
  event handler a Handles clause attaches; a property or custom event
  accessor, reached through its property or event; and a form's
  InitializeComponent, which the constructor the compiler generates for a
  designer form calls.
  """
  parent = func.parent()
  if parent and parent.kind().check("basic property, basic event"):
    return True
  if func.name() == "InitializeComponent":
    return True
  return has_handles_clause(func, lexers)

def has_handles_clause(func, lexers=None):
  """True if the heading of Visual Basic method func ends with a Handles
  clause, as in "Sub Button1_Click(...) Handles Button1.Click"."""
  ref = func.ref("definein") or func.ref("declarein")
  lex = file_lexer(ref.file(), lexers if lexers is not None else {}) if ref else None
  lexeme = lex.lexeme(ref.line(), ref.column()) if lex else None
  line = ref.line() if ref else 0
  for _ in range(MAX_HEADING_LEXEMES):
    if not lexeme:
      return False
    text = lexeme.text()
    # " _" continues the heading on the next line.
    if text == "_":
      line += 1
    elif lexeme.line_begin() > line:
      return False
    elif text.lower() == "handles":
      return True
    lexeme = lexeme.next(ignore_whitespace=True, ignore_comments=True)
  return False

def is_pascal_called_implicitly(func, lexers=None):
  """
  True for a Pascal routine that's called without a recorded call: a unit's
  Register procedure, which the IDE calls; a method declared in an interface,
  which is called through the classes that implement it; a private method that
  implements an interface method, or that uses a calling convention for
  callers outside Pascal, such as a COM interface; and a method body the
  parser didn't attach to its class, which is named with its class, as in
  "procedure TForm1.Setup;".
  """
  parent = func.parent()
  if func.name() == "Register" and parent and parent.kind().check("unit"):
    return True
  if parent and parent.kind().check("interface"):
    return True
  if implements_interface_method(func):
    return True
  ref = func.ref("declarein") or func.ref("definein")
  lex = file_lexer(ref.file(), lexers if lexers is not None else {}) if ref else None
  if not lex:
    return False
  lexeme = lex.lexeme(ref.line(), ref.column())
  previous = lexeme.previous(ignore_whitespace=True, ignore_comments=True) if lexeme else None
  # Only an unattached body is a routine; an attached method's body, such as
  # an overload's, is named with its class too.
  if (previous and previous.text() == "." and
      not func.kind().check("method")):
    return True
  # Directives follow the ";" that ends the heading, as in
  # "function QueryStatus(...): HRESULT; stdcall;".
  end = declaration_end(lex, ref)
  lexeme = lex.lexeme(end[0], end[1])
  for _ in range(MAX_DIRECTIVES):
    lexeme = lexeme.next(ignore_whitespace=True, ignore_comments=True) if lexeme else None
    if not lexeme or lexeme.text().lower() in ("begin", "var", "const", "end"):
      break
    if lexeme.text().lower() in PASCAL_EXTERNAL_CONVENTIONS:
      return True
  return False

def implements_interface_method(func):
  """True if func's class implements an interface with a method of the same
  name, including through the interface's own bases."""
  parent = func.parent()
  if not parent:
    return False
  todo = [ref.ent() for ref in parent.refs("implement")]
  seen = set()
  while todo:
    iface = todo.pop()
    if iface in seen:
      continue
    seen.add(iface)
    for member in iface.ents("define, declare", "function, procedure, method"):
      if member.name().lower() == func.name().lower():
        return True
    todo += [ref.ent() for ref in iface.refs("base")]
  return False

def is_in_template(ent):
  """
  True if ent is in a template or a specialization of one. Calls through
  names that depend on a template parameter aren't resolved, so these
  functions can be called without any recorded call.
  """
  while ent and not ent.kind().check("file"):
    if ent.kind().check("template") or ent.refs("specialize"):
      return True
    ent = ent.parent()
  return False

def is_written_name(lex, ref):
  """
  False for a C++ declaration a macro wrote, such as the members Qt's Q_OBJECT
  declares. Code that uses them is generated too, so they only look unused.
  """
  if not lex or ref.ent().language() != "C++":
    return True
  lexeme = lex.lexeme(ref.line(), ref.column())
  if not lexeme:
    return False
  name = ref.ent().name()
  text = lexeme.text()
  if text != "operator" or name == text:
    return text == name
  # An operator's name spans several tokens, as in "operator()" or
  # "operator int *"; compare without spaces.
  want = name.replace(" ", "")
  text = ""
  while lexeme and len(text) < len(want):
    text += lexeme.text().replace(" ", "")
    lexeme = lexeme.next(ignore_whitespace=True, ignore_comments=True)
  return text == want

def has_limited_visibility(func):
  """True if only code in the project could call func, so finding no callers
  means it is unused rather than called from elsewhere."""
  parent = func.parent()
  kind = func.kind()
  language = func.language()
  if language == "Python":
    name = func.name()
    return name.startswith("_") and not name.startswith("__")
  if language == "Web":
    # A private member (PHP or TypeScript private, or a JavaScript #name), or
    # a function nested in another function. A method of an object literal
    # leaves the function with its object.
    if kind.check("private"):
      return True
    return (not kind.check("method") and bool(parent) and
      parent.kind().check("function ~class"))
  if language == "VHDL":
    # A subprogram declared in an architecture, a process or another
    # subprogram, or only in a package body, isn't visible to other units.
    if not parent or not parent.kind().check("package"):
      return True
    return not func.refs("declarein ~body")
  if language == "Fortran":
    # An internal procedure is a Local kind. A private module procedure is
    # still as visible as a generic interface or type-bound procedure that
    # names it.
    if not fortran_has_limited_visibility(func):
      return False
    return all(fortran_has_limited_visibility(ref.ent())
      for ref in func.refs("isboundto"))
  if language == "Pascal":
    # A routine declared only in a unit's implementation section, or nested
    # in another routine, is a Local kind. A message handler is virtual and
    # is dispatched by message number.
    if kind.check("virtual, initializer, finalizer"):
      return False
    return kind.check("routine local") or kind.check("method private ~protected")
  if language == "Ada":
    # A subprogram declared only in the body that defines it is visible only
    # there. A library-level subprogram has no enclosing package and is usually
    # a main program.
    if not parent or parent.kind().check("file"):
      return False
    # An expression function can complete a spec declaration in the same spec
    # file, so being in a file with a body doesn't make a declaration private.
    # The file's references are checked rather than the package's, which can
    # name the wrong spec when several files declare child packages.
    bodyFiles = {ref.file() for ref in func.refs("declarein body")}
    for ref in func.refs("declarein ~body"):
      file = ref.file()
      if file not in bodyFiles:
        return False
      for specref in file.filerefs("declare spec file", "ada package"):
        if specref.ent() == parent:
          return False
    return True
  if kind.check("private member"):
    return True
  if kind.check("static") and parent and parent.kind().check("namespace, file"):
    return True
  return language == "C++" and is_file_local_scope(parent)

def is_file_local_scope(ent):
  """
  True if ent, or a scope enclosing it, can't be named from another file: an
  unnamed namespace, a function, or a class defined only in a source file.
  """
  while ent and not ent.kind().check("file"):
    kind = ent.kind()
    if kind.check("unnamed namespace, function"):
      return True
    if kind.check("class, struct, union"):
      files = [ref.file() for ref in ent.refs("definein")]
      if files and not any(f.kind().check("header file") for f in files):
        return True
    ent = ent.parent()
  return False

def is_function_used(func):
  if func.name() == "main" or func.name().startswith("~"):
    return True
  # Fortran calls a FINAL procedure when an object of its type is destroyed.
  if func.refs("declarein bind final"):
    return True
  # Python property accessors are reached through the property, not called.
  if func.name().endswith(("-getter", "-setter", "-deleter")):
    return True
  # An override is called through the method it overrides.
  if func.refs("overrides"):
    return True
  for ref in func.refs(FUNCTION_USE_KINDS):
    if ref.ent() != func:
      return True
  # Python calls such as cls._check() that could mean several classes' methods
  # are recorded on an ambiguous attribute rather than on the method itself.
  for ref in func.refs("hasambiguous"):
    if ref.ent().refs(FUNCTION_USE_KINDS):
      return True
  # A JavaScript function assigned to a property, as in "{ status: f }", is
  # called through the property.
  for ref in func.refs("initial assignby"):
    prop = ref.ent()
    if prop.refs(FUNCTION_USE_KINDS) or any(amb.ent().refs(FUNCTION_USE_KINDS)
        for amb in prop.refs("hasambiguous")):
      return True
  return False

def unused_imports(file, lexers=None):
  """
  Return the import reference in file of each Python import that nothing in
  the file uses. The parser doesn't link every use, so a name that also
  appears as an identifier or inside a string, such as a string annotation or
  __all__, counts as used. Imports in __init__.py, imports from __future__
  and star imports are left out.
  """
  if file.name() == "__init__.py":
    return []
  imports = [ref for ref in file.filerefs("import ~from ~implicit", "", False)
    if ref.line() > 0]
  lexer = file_lexer(file, {} if lexers is None else lexers)
  if not imports or lexer is None:
    return []
  imports.sort(key=lambda ref: (ref.line(), ref.column()))

  # An "as" alias is defined right after the module or name it renames.
  aliases = {}
  for ref in file.filerefs("define", "python alias", False):
    aliases.setdefault(ref.line(), []).append(ref)
  future_lines = {ref.line() for ref in file.filerefs("import from", "", False)
    if ref.ent().name() == "__future__.py"}
  import_lines = {ref.line()
    for ref in file.filerefs("import, import from", "", False)}
  words = None
  result = []
  for index, ref in enumerate(imports):
    if ref.line() in future_lines:
      continue
    lexeme = lexer.lexeme(ref.line(), ref.column())
    if lexeme is None:
      continue
    before = lexeme.previous(ignore_whitespace=True, ignore_comments=True)
    if before and before.text() == "from":
      continue
    ent = ref.ent()
    # The first name after a parenthesis can come back as a space.
    bound = (first_import_component(lexeme) if lexeme.token() == "Identifier"
      else ent.name())
    end = (imports[index + 1].column() if index + 1 < len(imports)
      and imports[index + 1].line() == ref.line() else None)
    for alias in aliases.get(ref.line(), []):
      if alias.column() > ref.column() and (end is None or alias.column() < end):
        ent = alias.ent()
        bound = ent.name()
        break
    if is_used_import(ent, file):
      continue
    if words is None:
      words = words_outside_lines(lexer, import_lines)
    if bound not in words:
      result.append(ref)
  return result

def first_import_component(lexeme):
  """The name an import binds: a for "import a.b.c", whose reference is on c."""
  while True:
    dot = lexeme.previous(ignore_whitespace=True, ignore_comments=True)
    if not dot or dot.text() != ".":
      return lexeme.text()
    name = dot.previous(ignore_whitespace=True, ignore_comments=True)
    if not name or name.token() != "Identifier":
      return lexeme.text()
    lexeme = name

def is_used_import(ent, file):
  # A use through an alias is a use of the alias, not of the name it renames.
  return any(ref.file() == file and not ref.kind().check(
      "importby, import, define, definein, rename, renameby, implicit")
    for ref in ent.refs("", "", False))

def words_outside_lines(lexer, skipped_lines):
  """The identifiers that aren't attributes, and every word in a string, on
  lines other than skipped_lines."""
  words = set()
  before = None
  for lexeme in lexer.lexemes():
    token = lexeme.token()
    if token in ("Whitespace", "Comment"):
      continue
    if lexeme.line_begin() not in skipped_lines:
      if token == "Identifier" and not (before and before.text() == "."):
        words.add(lexeme.text())
      elif token == "String":
        words.update(re.findall(r"\w+", lexeme.text()))
    if token != "Newline":
      before = lexeme
  return words
