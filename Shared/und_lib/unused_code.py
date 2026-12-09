"""
Find the unused functions and variables in each file, with the options of the
Unused Code report, for the report and its chart.
"""

import understand
import und_lib.kind_util as kind_util
import und_lib.unused as unused

OPT_VISIBILITY = "allow_visible_entities"
OPT_DELETED = "allow_deleted_entities"
OPT_IMPLICIT = "allow_implicit_uses"
OPT_EFFECTS = "allow_effects"

VISIBILITY_TEXT = "Allow entities that other code could use"
DELETED_TEXT = 'Allow "deleted" entities'
IMPLICIT_TEXT = "Allow constructors, operators and template members"
EFFECTS_TEXT = "Allow objects whose creation or destruction has an effect"

VISIBILITY_CHOICES = {
  "None": unused.VISIBILITY_ALL,
  "Those with a shared declaration": unused.VISIBILITY_SHARED,
  "All without limited visibility": unused.VISIBILITY_LIMITED,
}

# Each kind of unused entity, in the order counts are cached.
CATEGORIES = (
  ("functions", "Unused Functions"),
  ("subprograms", "Unused Subprograms"),
  ("local_variables", "Unused Local Variables"),
  ("global_variables", "Unused Global Variables"),
  ("member_variables", "Unused Member Variables"),
)

# Languages that call their functions subprograms, as the CountDeclSubprogram
# metric does, and those that call them functions, as CountDeclFunction does.
SUBPROGRAM_LANGUAGES = frozenset(["Ada", "Basic", "Fortran", "Jovial",
  "Pascal", "VHDL"])
FUNCTION_LANGUAGES = frozenset(["Assembly", "C++", "C#", "Java", "Python",
  "Rust", "Web"])

# Languages with global variables, and with member variables, fields or
# record components, that the unused-variable rules check.
GLOBAL_LANGUAGES = frozenset(["Ada", "C++", "Fortran"])
MEMBER_LANGUAGES = frozenset(["Ada", "Basic", "C++", "C#", "Fortran", "Java",
  "Pascal"])

def define_options(options, defaults=unused.METRIC_RULES):
  """Define the options, set to the rules in defaults."""
  visibility = next(text for text, value in VISIBILITY_CHOICES.items()
    if value == defaults.visibility)
  options.choice(OPT_VISIBILITY, VISIBILITY_TEXT, list(VISIBILITY_CHOICES),
    visibility)
  options.checkbox(OPT_DELETED, DELETED_TEXT, defaults.deleted)
  options.checkbox(OPT_IMPLICIT, IMPLICIT_TEXT, defaults.implicit_uses)
  options.checkbox(OPT_EFFECTS, EFFECTS_TEXT, defaults.effects)

def rules_from_options(options):
  return unused.Rules(
    visibility=VISIBILITY_CHOICES.get(options.lookup(OPT_VISIBILITY),
      unused.METRIC_RULES.visibility),
    implicit_uses=bool(options.lookup(OPT_IMPLICIT)),
    effects=bool(options.lookup(OPT_EFFECTS)),
    deleted=bool(options.lookup(OPT_DELETED)))

def options_string(options):
  """Return options in the "Text=Value" form a graph's options accept, to draw
  a chart with the same choices."""
  def onoff(name):
    return "On" if options.lookup(name) else "Off"
  return ";".join([
    VISIBILITY_TEXT + "=" + options.lookup(OPT_VISIBILITY),
    DELETED_TEXT + "=" + onoff(OPT_DELETED),
    IMPLICIT_TEXT + "=" + onoff(OPT_IMPLICIT),
    EFFECTS_TEXT + "=" + onoff(OPT_EFFECTS),
  ])

def cache_id(rules):
  return "UnusedCode2:{}:{}:{}:{}".format(rules.visibility,
    int(rules.implicit_uses), int(rules.effects), int(rules.deleted))

def target_files(target):
  """Return the files of target, a database or an architecture, leaving out
  standard library files."""
  if isinstance(target, understand.Arch):
    ents = [ent for ent in target.ents(True)
      if ent.kind().check("file ~unknown ~unresolved")]
  else:
    ents = target.ents("file ~unknown ~unresolved")
  return [file for file in ents if not kind_util.is_standard(file)]

def target_categories(files):
  """Return the categories that apply to the languages of files."""
  languages = {file.language() for file in files}
  result = []
  for category, label in CATEGORIES:
    if category == "functions" and not languages & FUNCTION_LANGUAGES:
      continue
    if category == "subprograms" and not languages & SUBPROGRAM_LANGUAGES:
      continue
    if category == "global_variables" and not languages & GLOBAL_LANGUAGES:
      continue
    if category == "member_variables" and not languages & MEMBER_LANGUAGES:
      continue
    result.append((category, label))
  return result

def function_category(ent):
  if ent.language() in SUBPROGRAM_LANGUAGES:
    return "subprograms"
  return "functions"

def file_entities(file, rules):
  """
  Return (category, entity, line) for each unused entity that belongs to
  file: the file where it's defined, or where it's declared if it's never
  defined. A function declared in a header and defined in a source file
  belongs only to the source file.
  """
  lexers = {}
  found = {
    "functions": unused.unused_functions(file, rules),
    "local_variables": unused.unused_local_variables(file, lexers, rules),
    "global_variables": unused.unused_global_variables(file, lexers, rules),
    "member_variables": unused.unused_member_variables(file, lexers, rules),
  }
  result = []
  seen = set()
  for category, _ in CATEGORIES:
    for ref in found.get(category, []):
      ent = ref.ent()
      if ent in seen:
        continue
      home = (ent.ref("definein") or ent.ref("declarein body") or
        ent.ref("declarein"))
      if home and home.file() != file:
        continue
      seen.add(ent)
      if category == "functions":
        category = function_category(ent)
      result.append((category, ent, home.line() if home else ref.line()))
  return result

def file_counts(file, rules, cache=None):
  """Return a dictionary with the number of unused entities of each category
  that belong to file."""
  if cache:
    values = cache.value(ent=file)
    if values is not None:
      return dict(zip((category for category, _ in CATEGORIES), values))
  counts = dict.fromkeys((category for category, _ in CATEGORIES), 0)
  for category, _, _ in file_entities(file, rules):
    counts[category] += 1
  if cache:
    cache.insert([counts[category] for category, _ in CATEGORIES], ent=file)
  return counts

def target_counts(target, rules, cache=None, is_aborted=None):
  """
  Return (file, counts) for each file in target, a database or an
  architecture, or None if is_aborted returns True first. Counts found in
  cache aren't computed again.
  """
  result = []
  for file in target_files(target):
    if is_aborted and is_aborted():
      return None
    result.append((file, file_counts(file, rules, cache)))
  return result
