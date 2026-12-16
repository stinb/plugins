# Shared

Python modules that plugins import. Understand puts this folder on the module
search path, so a plugin anywhere under `plugins` can import from it.

Don't add a module directly to `Shared`; put it in a subfolder, so every
import names where its module lives: `import und_lib.kind_util` points here,
but a bare `import Modules` could be anywhere. The modules already in
`Shared`, such as the CodeCheck helpers in `Modules.py`, predate this rule.

These rules are for new code. Don't move or rename an existing module just to
follow them: users customize plugins by copying them, and their copies import
shared modules by name, so a move breaks every copy that imports it.

## Where new shared code goes

If a plugin's behavior is defined in a shared file, so that you couldn't
meaningfully change the plugin without editing the shared file, the plugins
and the shared file are one family. They go together in a folder under
`Solutions`. This holds only if every plugin that uses the file is a wrapper
around it: if a plugin could meaningfully change while still importing it,
the file is general enough to share.

Otherwise, the file goes in a subfolder of `Shared`. `und_lib` is for general
utilities: code any plugin could use to compute its own result, such as
listing a target's functions, finding unused code, grouping companion files,
or reading the Git cache. Shared code that isn't a general utility goes in
another subfolder, named for what it holds.

For example, `Solutions/unusedCode/unused_code.py` decides the Unused Code
report's categories and how its counts are cached, so the report, its chart
and the unused-code metrics are a family in `Solutions/unusedCode`. They all
call `und_lib/unused.py` to find the unused code, as some CodeCheck checks do.

A family's shared file moves to `und_lib` once code outside the family needs
it, as `git_util.py` and `duplicates.py` did.

## Changing a shared module

Find the module's callers with `grep -rn "<module>" plugins`, including the
checks under `CodeCheck`, and check that each still gets what it expects.

Users' copies of plugins may import the module too. That isn't a reason to
keep old behavior or add compatibility code: a user can get the version they
need from the plugin repository. But weigh it before a change that breaks
every copy at once, such as removing or renaming the module.

## Solutions folders

Only some `Solutions` folders are solutions that users see: those whose
plugins have a `Solution:` tag and a manager page in a `.doc` folder. The
folder itself is how the source tree keeps a family together.

A plugin imports a file from its own folder by its bare name, such as
`import unused_code`. Understand adds the plugin's folder to the end of the
module search path only while the plugin file runs, and Python keeps each
imported module under its name. So:

- Give each module a name no other `Solutions` folder, `Shared` module or
  Python standard library module uses. Otherwise, a plugin may import a
  different module with the same name.
- Import modules from the plugin's folder at the top of the plugin file, not
  inside a function, which runs after the folder is off the search path.

## Testing

Test plugins through Understand, with `ent.metric()`, `db.inspect()`,
`db.report()`, `db.draw()` or `db.automatic_arch()`, from a script that
doesn't import the plugins' shared modules itself. If the script imports a
module first, Python reuses it, which hides a plugin whose own import of that
module is broken.
