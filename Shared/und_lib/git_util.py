# Utility file for getting git information, used by git plugins.
import datetime
import os
import understand
import subprocess

def runProcessInDir(args, wd):
  startinfo = None
  if os.name == 'nt':
    startinfo = subprocess.STARTUPINFO()
    startinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
  try:
    out = subprocess.run(args, check=True, capture_output=True, cwd=wd, text=True, startupinfo=startinfo, encoding='latin-1')
  except Exception as e:
    return None, None # no repository ?
  return out.stdout, wd

def fileToListFromCache(plugin, und_cache, db, key):
  fileToList = dict()
  for file in db.ents("file ~unknown ~unresolved"):
    if plugin.is_aborted():
      return dict()
    keyList = und_cache.value(ent=file,key=key)
    if keyList:
      fileToList[file] = keyList
  return fileToList

ROOT_OPTION_TEXT = "Use Root Repository Commits"

def defineRootOption(options):
  """
  Add the option to use the root repository's commits, where a commit that
  updates a submodule counts as one commit that changed the submodule's files.
  """
  options.checkbox("root", ROOT_OPTION_TEXT, False)

def useRoot(plugin):
  return bool(plugin.options().lookup("root"))

ROOT_ID_PREFIX = "GitRootRepo"

def withRootIds(ids):
  """
  Return the metric ids followed by their root repository versions.
  """
  return list(ids) + [rootId(id) for id in ids]

def rootId(id):
  # GitCommits -> GitRootRepoCommits
  return ROOT_ID_PREFIX + id[len("Git"):]

def isRootId(id):
  return id.startswith(ROOT_ID_PREFIX)

def baseId(id):
  return "Git" + id[len(ROOT_ID_PREFIX):] if isRootId(id) else id

def rootName(id, name):
  return name + " (Root Repository)" if isRootId(id) else name

def repositoryDescription(id, baseName, description):
  """
  Add a paragraph saying which repository the commits are relative to, with a
  link to the other version of the metric. It goes before the "See also"
  paragraph if there is one.
  """
  link = '<a href="und://plugin/metric/{}">{}</a>'
  if isRootId(id):
    paragraph = ("<p>Commits are relative to the root repository, so files in "
      "submodules count as changed when an update of the submodule in the root "
      "repository changes them. For commits relative to each file's own "
      "repository, use " + link.format(baseId(id), baseName) + ".</p>\n")
  else:
    paragraph = ("<p>Commits are relative to each file's own repository. For "
      "commits relative to the root repository, where files in submodules count "
      "as changed when the root repository updates the submodule, use "
      + link.format(rootId(id), rootName(rootId(id), baseName)) + ".</p>\n")

  seeAlso = description.rfind("<p>See also")
  if seeAlso == -1:
    return description + "\n" + paragraph
  return description[:seeAlso] + paragraph + description[seeAlso:]

def rootDrawOptions(plugin):
  # Graph option strings name options by their text
  return ROOT_OPTION_TEXT + "=on" if useRoot(plugin) else ""

def cacheKeyFor(key, root):
  # The cache's keys for root repository commits start with "top"
  return "top" + key if root else key

def fileToListFromPlugin(plugin, db, cacheKey, root=False):
  if not hasGit(plugin):
    return dict()
  return fileToListFromCache(plugin, plugin.cache("Git"), db, cacheKeyFor(cacheKey, root))

def gitAuthors(plugin, db, root=False):
  return fileToListFromPlugin(plugin, db, "authors", root)

def gitHashes(plugin, db, root=False):
  return fileToListFromPlugin(plugin, db, "commits", root)

def gitIsoDates(plugin, db, root=False):
  return fileToListFromPlugin(plugin, db, "dates", root)

def hasGit(plugin):
  # The Git cache is empty if the project's repository wasn't found
  return hasattr(plugin, "cache") and plugin.cache("Git") and not plugin.cache("Git").is_empty()

def targetToFileList(target):
  files = []
  if target:
    if isinstance(target, understand.Db):
      files = target.ents("file ~unknown ~unresolved")
    elif isinstance(target, understand.Arch):
      for file in target.ents(True):
        if file.kind().check("file ~unknown ~unresolved"):
          files.append(file)
    elif target.kind().check("file ~unknown ~unresolved"):
      files.append(target)
  return files

def targetAuthorCounts(plugin, target, root=False):
  """
  Return a dictionary from author name to counts and the total number of commits
  """
  authors = dict()
  if not hasGit(plugin):
    return authors, 0
  und_cache = plugin.cache("Git")
  commits = set()
  for file in targetToFileList(target):
    fileCommits = und_cache.value(key=cacheKeyFor("commits", root), ent=file, value=[])
    fileAuthors = und_cache.value(key=cacheKeyFor("authors", root), ent=file, value=[])
    if plugin.is_aborted():
      return dict(), 0
    for commit, author in zip(fileCommits, fileAuthors):
      if commit not in commits:
        commits.add(commit)
        authors[author] = authors.get(author, 0) + 1
  return authors, len(commits)

def cache_vals(cacheKey, und_cache, file, root=False):
  if isinstance(cacheKey, str):
    return und_cache.value(key=cacheKeyFor(cacheKey, root), ent=file, value=[])
  lists = []
  for key in cacheKey:
    lists.append(und_cache.value(key=cacheKeyFor(key, root), ent=file, value=[]))
  return tuple(zip(*lists))

def targetGitValues(plugin, target, cacheKey, root=False):
  """
  If there are multiple files, return a set of values. Otherwise, return the
  list of values.
  """
  if not hasGit(plugin):
    return []
  und_cache = plugin.cache("Git")
  files = targetToFileList(target)
  if len(files) == 1:
    return cache_vals(cacheKey, und_cache, files[0], root)

  values = set()
  for file in files:
    if plugin.is_aborted():
      return set()
    for val in cache_vals(cacheKey, und_cache, file, root):
      values.add(val)
  return values

def kindstringHasGit(plugin, entkindstr):
  if not hasGit(plugin):
    return False

  # Kind check if requested
  if entkindstr:
    my_kinds = set(understand.Kind.list_entity("file ~unknown ~unresolved"))
    test_kinds = set(understand.Kind.list_entity(entkindstr))
    return len(my_kinds.intersection(test_kinds)) > 0

  return True

def coupledCommitCounts(plugin, file, root=False):
  """
  Return the number of commits that changed file, and a dictionary from each
  other file to the number of those commits that also changed it. Requires the
  Git cache. With root, the commits are the root repository's, and a commit
  that updated a submodule includes the files it changed in the submodule.
  """
  cache = plugin.cache("Git")
  commits = set(cache.value(ent=file, key=cacheKeyFor("commits", root), value=[]))
  filesKey = commitFilesKey(root)
  counts = dict()
  for commit in commits:
    if plugin.is_aborted():
      return 0, dict()
    for other in cache.value(key=filesKey + commit, value=[]):
      if other != file:
        counts[other] = counts.get(other, 0) + 1
  return len(commits), counts

def commitFilesKey(root):
  # Files changed in the commit's own repository, or with root, also the files
  # a root repository commit changed in submodules
  return "files:" if root else "directfiles:"

def daysSinceModifiedLineDict(file, db):
  # Run from the file's folder so git finds the repository that holds the
  # file, including a submodule
  blame, wd = runProcessInDir(["git", "blame", "-p", file.longname()], os.path.dirname(file.longname()))
  if not blame:
    return dict()

  commitToAge = dict()
  lineToCommit = dict()
  today = datetime.date.today()
  nextLineIsHeader = True
  curCommit = None
  for line in blame.splitlines():
    if nextLineIsHeader:
      # CommitHash OriginalLineNum CurLineNum OptionalLineCount
      parts = line.strip().split()
      curCommit = parts[0]
      lineToCommit[int(parts[2])] = curCommit
      nextLineIsHeader = False
    elif line.startswith('\t'):
      nextLineIsHeader = True
    elif line.startswith("author-time"):
      # Maybe try to parse the time zone? It's not an argument for date
      # so it probably isn't necessary for days past
      d = datetime.date.fromtimestamp(int(line.split()[-1]))
      delta = today - d
      commitToAge[curCommit] = delta.days

  lineToAge = dict()
  for line, commit in lineToCommit.items():
    if commit in commitToAge:
      lineToAge[line] = commitToAge[commit]
  return lineToAge

