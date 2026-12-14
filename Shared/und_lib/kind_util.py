import understand

# These kind strings are designed to be non-overlapping. So things
# like "Web Javascript Function Class" that could match FUNCTION_KIND_STR
# or CLASS_KIND_STRING are excluded from both. Use the FUNCTION_LIKE_KIND_STR /
# CLASS_LIKE_KIND_STR to allow overlaps.

FUNCTION_KIND_STR_WITH_UNRESOLVED=("ada entry, ada function, ada procedure, ada protected, ada task,"
  "basic method,"
  "c function,"
  "csharp method,"
  "fortran block data, fortran function, fortran interface, fortran program, fortran subroutine,"
  "java method,"
  "jovial subroutine,"
  "pascal compunit, pascal function, pascal procedure,"
  "python function,"
  "rust closure, rust function,"
  "vhdl procedure, vhdl function, vhdl process, vhdl architecture,"
  "web ~class function, web method")
FUNCTION_KIND_STR=("ada entry ~unresolved ~unknown, ada function ~unresolved ~unknown, ada procedure ~unresolved ~unknown, ada protected ~unresolved ~unknown, ada task ~unresolved ~unknown,"
  "basic method ~unresolved ~unknown,"
  "c function ~unresolved ~unknown,"
  "csharp method ~unresolved ~unknown,"
  "fortran block data ~unresolved ~unknown, fortran function ~unresolved ~unknown, fortran interface ~unresolved ~unknown, fortran program ~unresolved ~unknown, fortran subroutine ~unresolved ~unknown,"
  "java method ~unresolved ~unknown,"
  "jovial subroutine ~unresolved ~unknown,"
  "pascal compunit ~unresolved ~unknown, pascal function ~unresolved ~unknown, pascal procedure ~unresolved ~unknown,"
  "python function ~unresolved ~unknown,"
  "rust closure ~unresolved ~unknown, rust function ~unresolved ~unknown,"
  "vhdl procedure ~unresolved ~unknown, vhdl function ~unresolved ~unknown, vhdl process ~unresolved ~unknown, vhdl architecture ~unresolved ~unknown,"
  "web ~class function ~unresolved ~unknown, web method ~unresolved ~unknown")
FUNCTION_LIKE_KIND_STR = FUNCTION_KIND_STR + ", web javascript function class ~unresolved ~unknown"
FUNCTION_LIKE_KIND_STR_WITH_UNRESOLVED = FUNCTION_KIND_STR_WITH_UNRESOLVED + ", web javascript function class"

CLASS_LANGUAGES=["Basic", "C++", "C#", "Java", "Pascal", "Python", "Web"]
CLASS_KIND_STR_WITH_UNRESOLVED=("basic module, basic type,"
  "c class, c struct, c union,"
  "csharp type,"
  "java file, java type, java package,"
  "pascal class, pascal interface,"
  "python class,"
  "web javascript class ~function, web php class, web php interface, web php trait")
CLASS_KIND_STR=("basic module ~unresolved, basic type ~unresolved,"
  "c class ~unresolved, c struct ~unresolved, c union ~unresolved,"
  "csharp type ~unresolved,"
  "java type ~unresolved, java package ~unresolved,"
  "pascal class ~unresolved, pascal interface ~unresolved,"
  "python class ~unresolved,"
  "web javascript class ~function ~unresolved, web php class ~unresolved, web php interface ~unresolved, web php trait ~unresolved")
CLASS_LIKE_KIND_STR = CLASS_KIND_STR + ", web javascript function class ~unresolved, java file ~unresolved"
CLASS_LIKE_KIND_STR_WITH_UNRESOLVED = CLASS_KIND_STR_WITH_UNRESOLVED + ", web javascript function class, java file"

FILE_KIND_STR_WITH_UNRESOLVED="file"
FILE_KIND_STR="file ~unresolved ~unknown"

# It's still possible to not be able to create a lexer for resolved
# files or functions if the file is out of date.
LEXER_ENTS_KIND_STR=FUNCTION_KIND_STR+","+FILE_KIND_STR

PYTHON_PACKAGE_KIND_STR="python package ~unknown"

# Objects, including locals and parameters. A Fortran Parameter is a named
# constant; Fortran's parameters are dummy arguments. A Pascal object type is
# a type, not an object.
OBJECT_KINDS=["ada object", "ada component", "ada parameter",
  "basic variable", "basic field", "basic property", "basic parameter", "basic const",
  "c object", "c parameter", "c objc property",
  "csharp variable", "csharp field", "csharp property", "csharp parameter", "csharp local ~function ~method",
  "fortran variable", "fortran parameter", "fortran dummy argument",
  "java variable", "java parameter",
  "jovial variable", "jovial parameter",
  "pascal variable ~sql", "pascal field", "pascal property", "pascal parameter ~sql", "pascal const",
  "python variable", "python attribute ~function", "python parameter",
  "rust variable", "rust field", "rust parameter", "rust const",
  "vhdl variable", "vhdl signal", "vhdl constant", "vhdl port", "vhdl parameter", "vhdl field", "vhdl fileobject",
  "web javascript variable", "web javascript predefined object", "web javascript property", "web javascript parameter ~type",
  "web php variable", "web php property", "web php parameter", "web php constant"]
OBJECT_KIND_STR_WITH_UNRESOLVED=", ".join(OBJECT_KINDS)
OBJECT_KIND_STR=", ".join(kind + " ~unknown ~unresolved" for kind in OBJECT_KINDS)

# Objects the language predefines, such as JavaScript's console, Pascal's
# True and Fortran's OUTPUT_UNIT. They're objects, but no code declares them,
# so a caller looking for the project's own state may want to skip them.
PREDEFINED_OBJECT_KIND_STR=("fortran intrinsic variable, pascal predeclared variable,"
  "web javascript predefined object")

# Objects that are members of a class, record or other type whatever scope
# they're declared in, such as JavaScript's "this.x" in a constructor function
MEMBER_OBJECT_KIND_STR=("ada component, basic field, basic property, c member, c objc property,"
  "csharp field, csharp property, fortran variable component, java variable member,"
  "jovial component, pascal field, pascal property, python attribute, rust field,"
  "vhdl field, web property")

# Parameter kinds, which in Pascal also say Global or Local. A parameter is a
# "parameter", whether of a subprogram, a renaming or a procedural type,
# unless what it parameterizes is a unit whose code shares it: a VHDL entity,
# an Ada generic package or a class template.
PARAMETER_KIND_STR=("ada parameter, basic parameter, c parameter, c templateparameter,"
  "csharp parameter, fortran dummy argument, java parameter, jovial parameter,"
  "pascal parameter, python parameter, rust parameter, rust genericparameter,"
  "vhdl parameter, vhdl port, vhdl generic, web parameter")
SHARED_PARAMETER_SCOPE_KIND_STR=("ada package, c class, c struct, c union,"
  "rust struct, rust union, rust enum, rust trait, vhdl entity")

# Scopes whose objects are locals: subprograms, but not a Pascal unit, whose
# variables are global, a VHDL architecture, whose signals its processes
# share, or an Ada protected object, whose data its operations share.
LOCAL_SCOPE_KIND_STR=(FUNCTION_KIND_STR_WITH_UNRESOLVED +
  ", vhdl block, web javascript function class")
NOT_LOCAL_SCOPE_KIND_STR="pascal compunit, vhdl architecture, ada protected"

# Scopes whose objects are members
MEMBER_SCOPE_KIND_STR=(CLASS_KIND_STR_WITH_UNRESOLVED +
  ", ada protected, ada type, rust struct, rust union, rust enum, rust trait,"
  "vhdl architecture, vhdl entity")

def can_contain_functions(target):
  return isinstance(target, understand.Db) or \
         isinstance(target, understand.Arch) or \
         (isinstance(target, understand.Ent) and \
           (target.kind().check(FILE_KIND_STR) or \
            target.kind().check(CLASS_KIND_STR) or \
            target.kind().check(PYTHON_PACKAGE_KIND_STR)))

def list_functions(target, arch_recursive=True, include_unresolved=False, exclude_standard=False):
  kstr = FUNCTION_KIND_STR_WITH_UNRESOLVED if include_unresolved else FUNCTION_KIND_STR
  return list_by_kind(target, kstr, arch_recursive=arch_recursive, exclude_standard=exclude_standard, expand_classes=True)

def can_contain_classes(target, db=None, test_ents=True):
  if db is None and isinstance(target, understand.Db):
    db = target
  if db:
    # If db is known, check languages
    dblangs = db.language()
    if not any(lang in dblangs for lang in CLASS_LANGUAGES):
      return False

  return isinstance(target, understand.Db) or \
         isinstance(target, understand.Arch) or \
         (isinstance(target, understand.Ent) and \
           (target.kind().check(FILE_KIND_STR) or \
            target.kind().check(PYTHON_PACKAGE_KIND_STR)) and \
           (not test_ents or len(list_classes(target)) > 0))

def list_classes(target, arch_recursive=True, include_unresolved=False, exclude_standard=False):
  kstr = CLASS_KIND_STR_WITH_UNRESOLVED if include_unresolved else CLASS_KIND_STR
  return list_by_kind(target, kstr, arch_recursive=arch_recursive, exclude_standard=exclude_standard)

def can_contain_files(target):
  return isinstance(target, understand.Db) or \
         isinstance(target, understand.Arch) or \
         (isinstance(target, understand.Ent) and \
            target.kind().check(PYTHON_PACKAGE_KIND_STR))

def list_files(target, arch_recursive=True, include_unresolved=False, exclude_standard=False):
  kstr = FILE_KIND_STR_WITH_UNRESOLVED if include_unresolved else FILE_KIND_STR
  return list_by_kind(target, kstr, arch_recursive=arch_recursive, exclude_standard=exclude_standard, expand_files=False)

def list_objects(target, arch_recursive=True, include_unresolved=False, exclude_standard=False):
  """
  Return the objects in target, including locals and parameters; use
  object_scope to tell them apart. A function target gives its own locals and
  parameters.
  """
  kstr = OBJECT_KIND_STR_WITH_UNRESOLVED if include_unresolved else OBJECT_KIND_STR
  # Ada declares objects and parameters, in a spec or a body, rather than
  # defining them. An instance's copies belong to the generic.
  return list_by_kind(target, kstr, arch_recursive=arch_recursive,
    exclude_standard=exclude_standard, expand_classes=True, expand_functions=True,
    file_refkinds="define, separate, ada declare ~instance, vhdl declare")

def object_scope(ent):
  """
  Return "parameter", "local", "global" or "member" for an object, or None if
  ent isn't one
  """
  kind = ent.kind()
  if not kind.check(OBJECT_KIND_STR_WITH_UNRESOLVED):
    return None
  parent = ent.parent()
  local_scope = (parent is not None and parent.kind().check(LOCAL_SCOPE_KIND_STR) and
    not parent.kind().check(NOT_LOCAL_SCOPE_KIND_STR))
  if kind.check(PARAMETER_KIND_STR) and (parent is None or
      not parent.kind().check(SHARED_PARAMETER_SCOPE_KIND_STR)):
    return "parameter"
  if kind.check(MEMBER_OBJECT_KIND_STR):
    return "member"
  # A Global kind is global even when a function declares it, as Python's
  # "global x" does. A Local kind isn't always local: an Ada object in a
  # package body is one, and a Fortran variable in a procedure may not be.
  if kind.check("global"):
    return "global"
  if parent is None:
    return "local" if kind.check("local") else "global"
  if local_scope:
    return "local"
  if parent.kind().check(MEMBER_SCOPE_KIND_STR):
    return "member"
  return "global"

def list_by_kind(target, ent_kind_str, arch_recursive=True, expand_files=True, expand_classes=False, expand_python_packages=True, exclude_standard=False,
    file_refkinds="define, separate, ada declare body, vhdl declare", expand_functions=False):
  """
  Return a list or set of entities matching the entity kind string inside
  the target (database, architecture, or container entity such as a file).
  An expanded function gives what it defines or declares itself, such as its
  locals, but not what its nested functions do.
  """
  if isinstance(target, understand.Db):
    if not exclude_standard:
      return target.ents(ent_kind_str)
    return [ent for ent in target.ents(ent_kind_str) if not is_standard(ent)]

  start = []
  if isinstance(target, understand.Arch):
    start = target.ents(arch_recursive)
  elif isinstance(target, understand.Ent):
    start.append(target)
  else:
    raise Exception("Target must be understand.Db, understand.Arch, or understand.Ent")

  ents = set()
  files = set()
  python_packages = set()
  classes = set()
  functions = set()

  for ent in start:
    if exclude_standard and is_standard(ent):
      continue
    if ent.kind().check(ent_kind_str):
      ents.add(ent)
    elif ent.kind().check(PYTHON_PACKAGE_KIND_STR):
      python_packages.add(ent)
    elif ent.kind().check(FILE_KIND_STR):
      files.add(ent)
    elif ent.kind().check(CLASS_KIND_STR):
      classes.add(ent)
    elif ent.kind().check(FUNCTION_KIND_STR_WITH_UNRESOLVED):
      functions.add(ent)

  if expand_python_packages:
    for ent in python_packages:
      for ref in ent.refs("python contain","file ~unknown ~unresolved",True):
        if exclude_standard and is_standard(ref.ent()):
          continue
        files.add(ref.ent())
        if ref.ent().kind().check(ent_kind_str):
          ents.add(ref.ent())
  if expand_files:
    for ent in files:
      for ref in ent.filerefs(file_refkinds, ent_kind_str, True):
        if not exclude_standard or not is_standard(ref.ent()):
          ents.add(ref.ent())
  if expand_classes:
    for ent in classes:
      for ref in ent.refs("define, declare", ent_kind_str, True):
        if not exclude_standard or not is_standard(ref.ent()):
          ents.add(ref.ent())
  if expand_functions:
    for ent in functions:
      for ref in ent.refs("define, declare ~instance", ent_kind_str, True):
        if not exclude_standard or not is_standard(ref.ent()):
          ents.add(ref.ent())

  return ents

def is_standard(ent):
  lib = ent.library().lower()
  if ent.language() == "VHDL":
    return lib in ("std", "ieee")
  return lib == "standard"

