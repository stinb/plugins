# Library for all shared tasks plugins and scripts


import dataclasses
import functools
import re
from dataclasses import dataclass
from enum import Enum

import Modules
import understand
from understand import Arch, CFNode, Db, Ent, Ref


def _aborted(isAborted) -> bool:
    return isAborted is not None and isAborted()


class DictResult(Enum):
    NotInDict = 0
    NotInDb = 1


# Make calls to the database, but with a cache
class DbCache:
    def __init__(self):
        self.entEntsCache: dict[str, list[Ent]] = dict()
        self.entRefCache: dict[str, Ref | DictResult] = dict()
        self.useSitesCache: dict[int, dict[tuple[int, int], list[Ref]]] = dict()

    # Useby refs of ent from functions, by file and line
    def useSites(self, ent: Ent, fileId: int, line: int) -> list[Ref]:
        sites = self.useSitesCache.get(ent.id())
        if sites == None:
            sites = dict()
            for ref in ent.refs('Useby'):
                if checkIsCallable(ref.ent()):
                    sites.setdefault((ref.file().id(), ref.line()), []).append(ref)
            self.useSitesCache[ent.id()] = sites
        return sites.get((fileId, line), [])

    # Call ent.ents
    def entEnts(self, ent: Ent, refKind: str = '', entKind: str = '') -> list[Ent]:
        key: str = f'{ent.id()} "{refKind}" "{entKind}"'
        value: list[Ent] | None = self.entEntsCache.get(key)
        if value == None:
            value = ent.ents(refKind, entKind)
            self.entEntsCache[key] = value
            return value
        return value

    # Call ent.ref
    def entRef(self, ent: Ent, refKind: str = '', entKind: str = '') -> Ref | None:
        key = f'{ent.id()} "{refKind}" "{entKind}"'
        value: Ref | DictResult = self.entRefCache.get(key, DictResult.NotInDict)
        if value == DictResult.NotInDict:
            ref = ent.ref(refKind, entKind)
            if ref == None:
                self.entRefCache[key] = DictResult.NotInDb
                return None
            self.entRefCache[key] = ref
            return ref
        elif value == DictResult.NotInDb:
            return None
        return value


@dataclass
class InventoryItem:
    name: str
    unit_price: float
    quantity_on_hand: int = 0


@dataclass
class Option:
    # Used in the CLI and in these scripts
    key: str
    # Used in graph options
    name: str
    choices: list[str]
    default: str


# Ref kinds and ent kinds
FUN_REF_KINDS = 'Call, Assign FunctionPtr'
FUN_REF_KINDS_OPTION_PTR = ', Use Ptr'
FUN_REF_KINDS_OPTION_OVERRIDE = ', Overriddenby'
FUN_REF_KINDS_OPTION_INSTANCEOF = ', Instanceof'
OBJ_ENT_KINDS = 'Object'
OBJ_REF_KINDS = 'Modify, Set, Use'
OBJ_REF_KINDS_OPTION = ', Deref Call'

# Patterns to look for in sub-architectures
TASK_FIELDS = ('priority', 'core')

# Option keys
DEPTH = 'depth'
FILTER_MODIFY_SET_ONLY = 'filterModifySetOnly'
FILTER_USE_ONLY = 'filterUseOnly'
FUNCTION_INSTANCES = 'functionInstances'
MEMBER_FUNCTIONS = 'memberFunctions'
MEMBER_OBJECT_PARENTS = 'memberObjectParents'
MEMBER_OBJECTS = 'memberObjects'
OBJECTS = 'objects'
OVERRIDES = 'overrides'
REFERENCE = 'reference'
FUNCTION_POINTER = 'functionPointer'
POINTERS_TO_GLOBALS = 'pointersToGlobals'
ARRAY_MEMBERS = 'arrayMembers'

# Option values and choices of values
OPTION_BOOL_TRUE = 'On'
OPTION_BOOL_FALSE = 'Off'
OPTION_BOOL_CHOICES = [OPTION_BOOL_TRUE, OPTION_BOOL_FALSE]
OPTION_DEPTH_CHOICES = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', '10', 'All']

# Options used in all shared tasks plugins and scripts
COMMON_OPTIONS = (
    Option(DEPTH, 'Depth', OPTION_DEPTH_CHOICES, 'All'),
    Option(FILTER_MODIFY_SET_ONLY, 'Filter out modify/set only', OPTION_BOOL_CHOICES, OPTION_BOOL_FALSE),
    Option(FILTER_USE_ONLY, 'Filter out use only', OPTION_BOOL_CHOICES, OPTION_BOOL_FALSE),
    Option(FUNCTION_INSTANCES, 'Instance references', OPTION_BOOL_CHOICES, OPTION_BOOL_FALSE),
    Option(FUNCTION_POINTER, 'Function pointers', OPTION_BOOL_CHOICES, OPTION_BOOL_FALSE),
    Option(MEMBER_FUNCTIONS, 'Member functions', ['Longer name', 'Long name', 'Name'], 'Long name'),
    Option(MEMBER_OBJECT_PARENTS, 'Member object parents', OPTION_BOOL_CHOICES, OPTION_BOOL_TRUE),
    Option(MEMBER_OBJECTS, 'Member objects', ['Long name', 'Name', 'Off'], 'Long name'),
    Option(OBJECTS, 'Objects', ['All', 'Shared only'], 'All'),
    Option(OVERRIDES, 'Overrides', OPTION_BOOL_CHOICES, OPTION_BOOL_FALSE),
    Option(POINTERS_TO_GLOBALS, 'Pointers to globals', OPTION_BOOL_CHOICES, OPTION_BOOL_FALSE),
    Option(ARRAY_MEMBERS, 'Array members', OPTION_BOOL_CHOICES, OPTION_BOOL_FALSE),
    Option(REFERENCE, 'Reference', ['All', 'Simple'], 'All'),
)


def checkIsCallable(ent: Ent) -> bool:
    if ent.kind().check('Function, Procedure, Subroutine, Method'):
        return True
    if ent.ref('Callby, Assignby FunctionPtr'):
        return True
    return False


def refComparatorFn(a: Ref, b: Ref) -> int:
    aLine = a.line()
    bLine = b.line()
    if aLine < bLine:
        return -1
    if aLine > bLine:
        return 1
    aColumn = a.column()
    bColumn = b.column()
    if aColumn < bColumn:
        return -1
    if aColumn > bColumn:
        return 1
    return 0
refComparator = functools.cmp_to_key(refComparatorFn)


def refStr(ref: Ref) -> str:
    if ref.isforward():
        return f'{ref.scope().id()} {ref.kind().longname()} {ref.ent().id()} {ref.file().id()} {ref.line()} {ref.column()}'
    return f'{ref.ent().id()} {ref.kind().inv().longname()} {ref.scope().id()} {ref.file().id()} {ref.line()} {ref.column()}'


def getLongName(ent: Ent, options: dict[str, str | bool], cache: 'DbCache | None' = None) -> str:
    result = ent.name()

    # Member function
    entKind = ent.kind()
    if entKind.check('Member Function'):
        if MEMBER_FUNCTIONS not in options:
            return ent.name()
        optionValue = options[MEMBER_FUNCTIONS]
        if optionValue == 'Longer name':
            return getLongerName(ent)
        elif optionValue == 'Long name':
            return ent.longname()
        else:
            return ent.name()
    # Member object parent
    elif entKind.check('Member Object'):
        # Member reached through a pointer assigned to a global: annotate with
        # the candidate source(s), e.g. ptr(gDat.ST2, gDat.ST3).mem_C
        if options.get(POINTERS_TO_GLOBALS):
            sources = pointerToGlobalSources(cache or DbCache(), ent)
            if sources:
                return formatPointerMember(ent, sources)
        if MEMBER_OBJECTS not in options:
            return ent.name()
        optionValue = options[MEMBER_OBJECTS]
        if optionValue == 'Long name':
            return ent.longname()

    return result


def getLongerName(ent: Ent) -> str:
    longname = ent.longname()

    parent = ent.parent()
    if not parent:
        return longname

    parentTypes = parent.ents('Typed')
    if len(parentTypes) != 1:
        return longname

    return f'{parentTypes[0].name()}::{longname}'


def getFnRefKinds(options: dict[str, str | bool] | None = None) -> str:
    refKinds = FUN_REF_KINDS
    if not options:
        return refKinds
    if options[FUNCTION_POINTER]:
        refKinds += FUN_REF_KINDS_OPTION_PTR
    if options[OVERRIDES]:
        refKinds += FUN_REF_KINDS_OPTION_OVERRIDE
    if options[FUNCTION_INSTANCES]:
        refKinds += FUN_REF_KINDS_OPTION_INSTANCEOF
    return refKinds


def getFnOrObjRefs(
        cache: DbCache,
        function: Ent,
        enableDisableFunctions: dict[Ent, dict[str, bool | Ent]],
        options: dict[str, str | bool] | None = None) -> list[Ref]:

    refKinds = getFnRefKinds(options)

    refs = function.refs(refKinds)
    refs += globalObjRefs(cache, function, options)
    for ref in function.refs('Use', 'Macro'):
        if ref.ent() in enableDisableFunctions:
            refs.append(ref)
    refs.sort(key=refComparator)
    return refs


def entHasMembers(ent: Ent) -> bool:
    for entType in ent.ents('Typed'):
        if entType.ref('Define', 'Member Object'):
            return True
    return False


# Recursively see if this entity is a (unique instance of a) member object of a
# global object
def isMemberOfGlobal(cache: DbCache, ent: Ent) -> bool:
    return isGeneralMemberOfGlobal(cache, ent) or isUniqueMemberOfGlobal(cache, ent)


# Recursively see if this entity is a member object of a global object
def isGeneralMemberOfGlobal(cache: DbCache, ent: Ent) -> bool:
    parent = ent.parent()
    if not parent:
        return False

    parentKind = parent.kind()
    if parentKind.check('Global Object'):
        return True
    elif parentKind.check('Member Object') and isMemberOfGlobal(cache, parent):
        return True

    return False


# Recursively see if this entity is a unique instance of a member object of a
# global object
def isUniqueMemberOfGlobal(cache: DbCache, ent: Ent) -> bool:
    parentType = ent.parent()
    if not parentType:
        return False

    if cache.entRef(parentType, 'Typedby', 'Object'):
        return True

    for parentInstance in cache.entEnts(parentType, 'Typedby', 'Member Object'):
        if isMemberOfGlobal(cache, parentInstance):
            return True

    return False


# Members accessed through a pointer (e.g. ptr->mem_E where ptr = &gDat.ST3) are
# recorded against the pointer's member (ptr.mem_E), not against the global. When
# the pointer is assigned a global (or member of a global), return those globals
# as the candidate source(s) for the member. The pointer may be assigned more
# than one address, so the result is a list of candidates.
def pointerToGlobalSources(cache: DbCache, ent: Ent) -> list[Ent]:
    if not ent.kind().check('Member Object'):
        return []
    parent = ent.parent()
    if not parent:
        return []

    sources: list[Ent] = []
    seen: set[int] = set()
    for ref in parent.refs('Assign Ptr'):
        src = ref.ent()
        if src.id() in seen:
            continue
        srcKind = src.kind()
        if srcKind.check('Global Object') \
        or (srcKind.check('Member Object') and isMemberOfGlobal(cache, src)):
            seen.add(src.id())
            sources.append(src)

    sources.sort(key=lambda e: e.longname())
    return sources


def isPointerMemberToGlobal(cache: DbCache, ent: Ent) -> bool:
    return bool(pointerToGlobalSources(cache, ent))


# Build the annotated label ptr(gDat.ST2, gDat.ST3).mem_C for a pointer member
def formatPointerMember(ent: Ent, sources: list[Ent]) -> str:
    parent = ent.parent()
    pointerName = parent.longname() if parent else ent.name()
    sourceStr = ', '.join(src.longname() or src.name() for src in sources)
    entLongname = ent.longname()
    if parent and entLongname.startswith(pointerName):
        suffix = entLongname[len(pointerName):]
    else:
        suffix = '.' + ent.name()
    return f'{pointerName}({sourceStr}){suffix}'


# Element type of an array object, resolved through typedefs to the underlying
# record type (so it matches a type member's parent struct). Global arrays carry
# a direct Typed ref; member-object arrays (e.g. gDat.ST2) only expose it through
# their Instanceof type member, so fall back to that.
def arrayElementType(ent: Ent) -> Ent | None:
    typeText = ent.type()
    typed = ent.ents('Typed')
    elem = typed[0] if typed else None
    if elem is None:
        # Member-array instances expose the array type via their Instanceof member
        for instance in ent.ents('Instanceof'):
            instanceTyped = instance.ents('Typed')
            if instanceTyped:
                typeText = instance.type()
                elem = instanceTyped[0]
                break

    # Only arrays (T[...]) qualify; a pointer (T*) also carries a Typed ref to
    # its pointee but must not be treated as an array.
    if not typeText or '[' not in typeText:
        return None

    seen: set[int] = set()
    while elem and elem.id() not in seen and elem.kind().check('Typedef Type'):
        seen.add(elem.id())
        nextType = elem.ents('Typed')
        if not nextType:
            break
        elem = nextType[0]
    return elem


def memberAccessKind(ref: Ref) -> str | None:
    kindname = ref.kind().longname()
    if 'Modify' in kindname:
        return 'Modify'
    if 'Set' in kindname:
        return 'Set'
    if 'Use' in kindname:
        return 'Use'
    return None


# Array element member accesses (e.g. gDat.ST2[1].mem_C). Understand records
# these against the struct *type* member (STRUCT2::mem_C), not a per-element
# instance, alongside a same-line Deref to the array object. Pair them to
# synthesize an index-agnostic (array, member) access. Best-effort: the link is
# same-line co-location and array elements are not distinguished.
def arrayMemberAccesses(function: Ent) -> list[tuple[Ent, Ent, str, Ref]]:
    typeMemberRefs: list[tuple[Ref, Ent, str]] = []
    derefByLine: dict[int, list[tuple[Ref, Ent]]] = dict()
    for ref in function.refs():
        kindname = ref.kind().longname()
        ent = ref.ent()
        if 'Deref' in kindname:
            # Require a real array instance: array-typed (not a pointer) and not
            # a bare type member (parent must be an object/file, not a Type).
            parent = ent.parent()
            if ent.kind().check('Object') and arrayElementType(ent) is not None \
            and not (parent and parent.kind().check('Type')):
                derefByLine.setdefault(ref.line(), []).append((ref, ent))
        elif ent.kind().check('Member Object'):
            parent = ent.parent()
            if parent and parent.kind().check('Type'):
                kind = memberAccessKind(ref)
                if kind:
                    typeMemberRefs.append((ref, ent, kind))

    results: list[tuple[Ent, Ent, str, Ref]] = []
    for ref, member, kind in typeMemberRefs:
        memberType = member.parent()
        candidates = []
        for derefRef, array in derefByLine.get(ref.line(), []):
            elemType = arrayElementType(array)
            if elemType and elemType.id() == memberType.id():
                candidates.append((derefRef, array))
        if not candidates:
            continue
        # The array deref appears before the member textually; prefer the
        # nearest one at or before the member's column.
        preceding = [c for c in candidates if c[0].column() <= ref.column()]
        if preceding:
            chosen = max(preceding, key=lambda c: c[0].column())
        else:
            chosen = min(candidates, key=lambda c: c[0].column())
        results.append((chosen[1], member, kind, ref))
    return results


def globalObjRefs(cache: DbCache, function: Ent, options: dict[str, str | bool] | None = None) -> list[Ref]:
    result = []

    # Get options
    memberObjectParents = not options or MEMBER_OBJECT_PARENTS not in options \
        or options[MEMBER_OBJECT_PARENTS]
    memberObjects = not options or MEMBER_OBJECTS not in options \
        or options[MEMBER_OBJECTS] != 'Off'

    functions = [function]
    if not options or not options[FUNCTION_INSTANCES]:
         functions += function.ents('Instanceof')

    for otherFunction in functions:
        # Global objects
        refKinds = OBJ_REF_KINDS
        if options and options[FUNCTION_POINTER] == 'On':
            refKinds += OBJ_REF_KINDS_OPTION

        for ref in otherFunction.refs(refKinds, 'Global Object'):
            if not memberObjectParents and entHasMembers(ref.ent()):
                continue
            result.append(ref)
        # Members of global objects, and (optionally) members reached through a
        # pointer assigned to a global
        pointersToGlobals = bool(options and options.get(POINTERS_TO_GLOBALS))
        if memberObjects or pointersToGlobals:
            for ref in otherFunction.refs(refKinds, 'Member Object'):
                ent = ref.ent()
                if memberObjects and isMemberOfGlobal(cache, ent):
                    result.append(ref)
                elif pointersToGlobals and isPointerMemberToGlobal(cache, ent):
                    result.append(ref)

    result.sort(key=refComparator)
    return result


# Caller, use ref and use kind where a pointer was assigned, e.g. update(&g)
def pointerAssignSite(cache: DbCache, src: Ent, assignRef: Ref) -> tuple[Ent, Ref, str] | None:
    sites = cache.useSites(src, assignRef.file().id(), assignRef.line())
    if not sites:
        return None
    ref = next((r for r in sites if r.column() == assignRef.column()), sites[0])
    return (ref.ent(), ref, ref.kind().longname())


def pointerLevel(ent: Ent) -> int:
    return (ent.freetext('UnderlyingType') or ent.type() or '').count('*')


# Globals a pointer may point to, with the call sites that passed it. Only
# callers visited from root count.
def pointerTargets(
        cache: DbCache,
        visited: set[str],
        root: Ent,
        pointer: Ent,
        path: list[tuple[Ent, Ref]],
        seen: set[int]) -> list[tuple[Ent, list[tuple[Ent, Ref]]]]:
    results = []
    for assignRef in pointer.refs('Assign Ptr ~Deref'):
        src = assignRef.ent()
        site = pointerAssignSite(cache, src, assignRef)
        if not site:
            continue
        caller, siteRef, siteKind = site
        if f'{root.id()} {caller.id()}' not in visited:
            continue
        srcPath = path + [(caller, siteRef)]
        srcKind = src.kind()
        addrTaken = 'Addr' in siteKind
        isArray = '[' in (src.type() or '')
        # Follow p and &p[i], not *pp
        if srcKind.check('Parameter, Local Object'):
            if not addrTaken and not isArray and src.id() not in seen \
            and pointerLevel(src) == pointerLevel(pointer):
                results += pointerTargets(cache, visited, root, src, srcPath, seen | {src.id()})
            continue
        # A global pointer's value points elsewhere
        if not addrTaken and not isArray:
            continue
        # &arr[i] points into arr; arr[i] of a pointer array points elsewhere
        if not addrTaken and 'Deref' in siteKind \
        and pointerLevel(pointer) <= pointerLevel(src):
            continue
        if srcKind.check('Global Object') \
        or (srcKind.check('Member Object') and isMemberOfGlobal(cache, src)):
            results.append((src, srcPath))
    return results


def addObjEdge(
        tasks: dict,
        incoming: dict,
        outgoing: dict,
        edgeInfo: dict,
        root: Ent,
        scope: Ent,
        ent: Ent,
        kindname: str,
        ref: Ref) -> dict:
    edgeKey = f'{scope.id()} {ent.id()}'
    if edgeKey not in edgeInfo:
        edgeInfo[edgeKey] = {
            'root': scope in tasks,
            'scope': scope,
            'ent': ent,
            'kindnames': set(),
            'from': set(),
            'filtered': False,
            'ref': ref,
            'direct': False,
            'pointerPaths': [],
        }
    edgeObj = edgeInfo[edgeKey]
    edgeObj['kindnames'].add(kindname)
    edgeObj['from'].add(root)

    incoming.setdefault(ent, set()).add(edgeKey)
    outgoing.setdefault(scope, set()).add(edgeKey)
    return edgeObj


# Edges for *p = x where a caller passed &global. Runs after the traversal.
def addPointerDerefEdges(
        cache: DbCache,
        visited: set[str],
        tasks: dict,
        incoming: dict,
        outgoing: dict,
        edgeInfo: dict,
        pointerDerefs: list[tuple[Ent, Ent, Ref]],
        options: dict[str, str | bool],
        isAborted=None):
    targetsCache: dict[tuple[int, int], list[tuple[Ent, list[tuple[Ent, Ref]]]]] = dict()
    for root, fun, ref in pointerDerefs:
        if _aborted(isAborted):
            return
        kindname = memberAccessKind(ref)
        if not kindname:
            continue
        pointer = ref.ent()
        key = (root.id(), pointer.id())
        if key not in targetsCache:
            targetsCache[key] = pointerTargets(cache, visited, root, pointer, [], {pointer.id()})
        scope = root if options[REFERENCE] == 'Simple' else fun
        for target, sites in targetsCache[key]:
            edgeObj = addObjEdge(tasks, incoming, outgoing, edgeInfo, root, scope, target, kindname, ref)
            edgeObj['pointerPaths'].append([(fun, ref)] + sites)


def getEdgeInfo(
        cache: DbCache,
        visited: set[str],
        tasks: dict,
        incoming: dict,
        outgoing: dict,
        edgeInfo: dict,
        arrayMemberEdges: dict,
        pointerDerefs: list[tuple[Ent, Ent, Ref]],
        root: Ent,
        fun: Ent,
        options: dict[str, str | bool],
        depth: int,
        isAborted=None):

    if _aborted(isAborted):
        return

    # Base case: visiting a function again from the same root
    funKey = f'{root.id()} {fun.id()}'
    if funKey in visited:
        return
    visited.add(funKey)

    # Base case: max depth
    maxDepth = options[DEPTH]
    if maxDepth != 'All' and depth >= maxDepth:
        return

    # References to global objects
    for ref in globalObjRefs(cache, fun, options):
        scope = root if options[REFERENCE] == 'Simple' else fun
        ent = ref.ent()

        kindname = ref.kind().longname()
        if 'Use' in kindname:
            kindname = 'Use'
        elif 'Set' in kindname:
            kindname = 'Set'
        elif 'Modify' in kindname:
            kindname = 'Modify'
        elif 'Call' in kindname:
            kindname = 'Call'

        edgeObj = addObjEdge(tasks, incoming, outgoing, edgeInfo, root, scope, ent, kindname, ref)
        edgeObj['direct'] = True

    # Resolved to globals by addPointerDerefEdges
    if options.get(POINTERS_TO_GLOBALS):
        for ref in fun.refs('Deref Set, Deref Modify, Deref Use', 'Parameter, Local Object'):
            pointerDerefs.append((root, fun, ref))

    # Array element member accesses (e.g. gDat.ST2[].mem_C). Kept in a separate
    # collection: these are informational-only synthetic (array, member) nodes
    # that do not participate in shared/protected, lockset, or filtering.
    if options.get(ARRAY_MEMBERS):
        scope = root if options[REFERENCE] == 'Simple' else fun
        for array, member, kindname, ref in arrayMemberAccesses(fun):
            key = f'{scope.id()} {array.id()} {member.id()}'
            edge = arrayMemberEdges.get(key)
            if not edge:
                edge = {
                    'root': scope in tasks,
                    'scope': scope,
                    'array': array,
                    'member': member,
                    'displayName': f'{array.longname()}[].{member.name()}',
                    'kindnames': set(),
                    'from': set(),
                    'ref': ref,
                }
                arrayMemberEdges[key] = edge
            edge['kindnames'].add(kindname)
            edge['from'].add(root)

    # Function calls
    refKinds = getFnRefKinds(options)

    for call in fun.refs(refKinds, '~Unknown', True):
        if options[REFERENCE] == 'All':
            scope = call.scope()
            ent = call.ent()

            edgeKey = f'{scope.id()} {ent.id()}'

            # Add to edge info
            if edgeKey not in edgeInfo:
                edgeInfo[edgeKey] = {
                    'root': scope in tasks,
                    'scope': scope,
                    'ent': ent,
                    'kindnames': set(),
                    'from': set(),
                    'filtered': False,
                    'ref': call,
                }
            edgeInfo[edgeKey]['from'].add(root)

            # Add to incoming node edges
            if ent not in incoming:
                incoming[ent] = set()
            incoming[ent].add(edgeKey)

            # Add to outgoing node edges
            if scope not in outgoing:
                outgoing[scope] = set()
            outgoing[scope].add(edgeKey)

            # Recurse into function-pointer call targets. For a struct-member
            # pointer (e.g. schedule->CallFunction) the assignment is on the
            # type member, reached via Instanceof, not on the instance.
            funcptr = call.ent()
            targets = [r.ent() for r in funcptr.refs("Assignby FunctionPtr")]
            if funcptr.kind().check("Object"):
                for inst in funcptr.refs("Instanceof"):
                    targets += [r.ent() for r in inst.ent().refs("Assign FunctionPtr")]
            for target in targets:
                getEdgeInfo(cache, visited, tasks, incoming, outgoing,
                            edgeInfo, arrayMemberEdges, pointerDerefs, root, target, options, depth + 1, isAborted)

        getEdgeInfo(cache, visited, tasks, incoming, outgoing, edgeInfo, arrayMemberEdges, pointerDerefs, root, call.ent(), options, depth + 1, isAborted)


def filterIncomingEdges(
        incoming: dict,
        outgoing: dict,
        edgeInfo: dict,
        ent: Ent,
        options: dict[str, str | bool]):

    # Object
    if ent.kind().check(OBJ_ENT_KINDS):
        # Get all kindnames for incoming edges
        allEdgeKindnames = set()
        for edgeKey in incoming[ent]:
            edgeObj = edgeInfo[edgeKey]
            allEdgeKindnames.update(edgeObj['kindnames'])

        # See if the object should be filtered out
        filtered = False
        if options[FILTER_USE_ONLY] and 'Set' not in allEdgeKindnames and 'Modify' not in allEdgeKindnames \
        or options[FILTER_MODIFY_SET_ONLY] and 'Use' not in allEdgeKindnames:
            filtered = True

    # Function
    else:
        # Get all outgoing edges
        filtered = True
        for edgeKey in outgoing[ent]:
            edgeObj = edgeInfo[edgeKey]
            if not edgeObj['filtered']:
                filtered = False
                break

    # Base case: stop filtering out edges
    if not filtered or ent not in incoming:
        return

    # Filter out all incoming edges
    for edgeKey in incoming[ent]:
        edgeObj = edgeInfo[edgeKey]
        edgeObj['filtered'] = True

    # Recurse for all scope nodes of incoming edges
    for edgeKey in incoming[ent]:
        edgeObj = edgeInfo[edgeKey]
        scope = edgeObj['scope']
        filterIncomingEdges(incoming, outgoing, edgeInfo, scope, options)


def parseArch(arch: Arch) -> tuple[dict[Ent, dict[str, str]], dict[Ent, dict[str, bool | Ent]], set[str]]:
    tasks: dict[Ent, dict[str, str]] = dict()
    enableDisableFunctions: dict[Ent, dict[str, bool | Ent]] = dict() # inner dict is {'disable': bool, 'other': Ent, 'group': str}
    foundFields = set()

    # Parse the architecture
    for group in arch.children():
        name = group.name().lower()
        # ARCH_NAME/.*interrupt.*/GROUP_NAME/.*disable.*/FUNCTION_NAME
        # ARCH_NAME/.*interrupt.*/GROUP_NAME/.*enable.*/FUNCTION_NAME
        if 'interrupt' in name or 'control' in name:
            for interruptPair in group.children():
                disableAndEnableGroups = interruptPair.children()
                if len(disableAndEnableGroups) != 2:
                    continue
                disable = None
                enable = None
                for disableOrEnableGroup in disableAndEnableGroups:
                    name = disableOrEnableGroup.name().lower()
                    ents = disableOrEnableGroup.ents(False)
                    if len(ents) != 1:
                        continue
                    ent = ents[0]
                    if not ent.kind().check('Function, Macro'):
                        continue
                    if 'disable' in name or re.search(r'\b(acquire|lock)', name):
                        disable = ent
                    elif 'enable' in name or re.search(r'\b(release|unlock)', name):
                        enable = ent
                if not disable or not enable:
                    continue
                enableDisableFunctions[disable] = {'disable': True, 'other': enable, 'group': interruptPair.name()}
                enableDisableFunctions[enable] = {'disable': False, 'other': disable, 'group': interruptPair.name()}

        # ARCH_NAME/.*priority.*/INTEGER/FUNCTION_NAME
        elif 'task' in name or any(field in name for field in TASK_FIELDS):
            # Priority/Core groups
            field = next((field for field in TASK_FIELDS if field in name), '')
            foundFields.add(field)
            for fieldGroup in group.children():
                # Tasks
                for ent in fieldGroup.ents(True):
                    if not checkIsCallable(ent):
                        continue
                    if ent not in tasks:
                        tasks[ent] = dict()
                    tasks[ent][field] = fieldGroup.name()

            # Tasks
            for ent in group.ents(False):
                if ent in tasks or not checkIsCallable(ent):
                    continue
                tasks[ent] = dict()
    return (tasks, enableDisableFunctions, foundFields)


def buildEdgeInfo(
        db: Db,
        arch: Arch,
        options: dict[str, str | bool],
        isAborted=None) -> tuple[dict, dict, dict, set[str], set[str]] | None:

    # Setup data for getEdgeInfo
    cache: DbCache = DbCache()
    visited: set[str] = set() # strings are constructed like `funKey``
    incoming = dict() # { ent: set, ... }
    outgoing = dict() # { ent: set, ... }
    edgeInfo = dict() # { edgeKey: {
                      #     'root': boolean,
                      #     'scope': ent,
                      #     'ent': ent,
                      #     'kindnames': set,
                      #     'from': set,
                      #     'filtered': boolean,
                      #     'ref': ref,
                      #     'direct': boolean,
                      #     'pointerPaths': list,
                      #     'pointerLocked': boolean,
                      # }, ... }
    arrayMemberEdges = dict() # { key: { 'scope', 'array', 'member',
                              #     'displayName', 'kindnames', 'from', 'ref',
                              #     'root' }, ... } - informational-only
    pointerDerefs: list[tuple[Ent, Ent, Ref]] = [] # (root, function, deref ref)
    tasks, enableDisableFunctions, foundFields = parseArch(arch)

    # Get the refs going to each object/function
    for ent in tasks.keys():
        getEdgeInfo(cache, visited, tasks, incoming, outgoing, edgeInfo, arrayMemberEdges, pointerDerefs, ent, ent, options, 0, isAborted)
    addPointerDerefEdges(cache, visited, tasks, incoming, outgoing, edgeInfo, pointerDerefs, options, isAborted)
    if _aborted(isAborted):
        return None

    # See which edges are filtered out
    if options[FILTER_MODIFY_SET_ONLY] or options[FILTER_USE_ONLY]:
        for edgeObj in edgeInfo.values():
            if _aborted(isAborted):
                return None
            ent = edgeObj['ent']
            if ent.kind().check(OBJ_ENT_KINDS):
                filterIncomingEdges(incoming, outgoing, edgeInfo, ent, options)

    # Traverse with the new implementation to find interrupt-disabled references
    disable_fns: set[Ent] = set()
    enable_fns: set[Ent] = set()
    for ent, value in enableDisableFunctions.items():
        if value['disable']:
            disable_fns.add(ent)
        else:
            enable_fns.add(ent)
    traversal_options = TraversalOptions(
        called_by_depth = None,
        disable_fns = disable_fns,
        enable_fns = enable_fns,
        function_instances = bool(options[FUNCTION_INSTANCES]),
        overrides = bool(options[OVERRIDES]),
        unresolved = True,
    )
    objects: list[Ent] = []
    for edge_obj in edgeInfo.values():
        ent = edge_obj['ent']
        if ent.kind().check(OBJ_ENT_KINDS):
            objects.append(ent)

    if options[REFERENCE] == 'All':
        interruptDisabledRefs = find_interrupt_disabled_refs(traversal_options, objects, isAborted)
    else:
        interruptDisabledRefs = set()
        traversal = traverse_by_many_objects(traversal_options, objects, isAborted)
        if _aborted(isAborted):
            return None
        for pair in find_interrupt_disabled_pairs_simple(traversal, objects):
            interruptDisabledRefs.add(str(pair))

    # Decide whether each object is shared using lockset intersection:
    # an object is shared iff reached from more than one task root AND no
    # single lock is held on every access. Replaces the prior "any lock
    # held = protected" heuristic which mistook different mutexes for
    # equivalent protection (stinb/und-issues#680).
    sharedObjects = classify_shared_objects(edgeInfo, tasks, enableDisableFunctions, isAborted)
    if _aborted(isAborted):
        return None
    for edgeObj in edgeInfo.values():
        ent = edgeObj['ent']
        edgeObj['shared'] = sharedObjects.get(ent, False)

    # If shared only, then delete edges to non-shared objects
    if options[OBJECTS] == 'Shared only':
        for edgeKey, edgeObj in edgeInfo.copy().items():
            scope = edgeObj['scope']
            ent = edgeObj['ent']
            # Skip if not at the end
            if ent in outgoing:
                continue
            # Skip if not a shared object
            if edgeObj['shared'] or not ent.kind().check(OBJ_ENT_KINDS):
                continue
            # Delete incoming edges leading to a dead end
            edgeKeysToDeleteStack: list[str] = [edgeKey]
            while edgeKeysToDeleteStack:
                # Pop the edge from the stack
                edgeKey = edgeKeysToDeleteStack.pop()
                scope = edgeInfo[edgeKey]['scope']
                ent = edgeInfo[edgeKey]['ent']
                # If there are no other outgoing edges (siblings)
                if len(outgoing[scope]) == 1:
                    # Push the incoming edges to the stack
                    for otherEdgeKey in incoming.get(scope, ()):
                        edgeKeysToDeleteStack.append(otherEdgeKey)
                # Delete the edge
                outgoing[scope].remove(edgeKey)
                incoming[ent].remove(edgeKey)
                del edgeInfo[edgeKey]

    # Array members are informational-only and have no shared classification,
    # so omit them when only shared objects are requested.
    arrayMemberList = []
    if options[OBJECTS] != 'Shared only':
        arrayMemberList = list(arrayMemberEdges.values())

    return (edgeInfo, tasks, incoming, interruptDisabledRefs, foundFields, arrayMemberList)


def checkIsFunctionPointer(ent: Ent) -> bool:
    if not ent.kind().check('Parameter, Object'):
        return False
    t = ent.freetext('UnderlyingType')
    t = re.sub(r'\b(const|restrict|volatile)\s*', '', t or '')
    return bool(re.search(r'\(\*+\)\(', t))


# ------------------
# New implementation
# ------------------


FN_REF_KIND = (
    'ada call,'
    'c call ~inactive, c use ptr ~inactive,'
    'cobol call,'
    'csharp call, csharp use ptr,'
    'fortran call,'
    'java call,'
    'jovial call, jovial asm use,'
    'pascal call,'
    'vhdl call,'
    'php call')

FN_REF_KIND_INVERSE = (
    'ada callby,'
    'c callby ~inactive, c useby ptr ~inactive,'
    'cobol callby,'
    'csharp callby, csharp useby ptr,'
    'fortran callby,'
    'java callby,'
    'jovial callby, jovial asm useby,'
    'pascal callby,'
    'vhdl callby,'
    'php callby')

OBJ_REF_KIND_INVERSE = 'setby, useby, modifyby, definein'


@dataclass
class FnAndObj:
    fn: Ent
    obj: Ent

    def __hash__(self):
        return hash((self.fn, self.obj))

    def __str__(self):
        return f'{self.fn.id()} {self.obj.id()}'


@dataclass
class TraversedEdge:
    ref: Ref # ent is tail/source, scope is head/destination
    interrupt_protected: bool # Interrupts are disabled before this reference, drawn with dashes


@dataclass
class TraversedNode:
    incoming: list[TraversedEdge]
    outgoing: list[TraversedEdge]


@dataclass
class TraversalOptions:
    called_by_depth: int | None
    disable_fns: set[Ent]
    enable_fns: set[Ent]
    function_instances: bool
    overrides: bool
    unresolved: bool


# See which function and object pairs are interrupt-protected
def find_interrupt_disabled_pairs_simple(traversal: dict[Ent, TraversedNode], global_objects: list[Ent]) -> set[FnAndObj]:
    pairs_protected: dict[FnAndObj, bool] = {}

    to_visit: list[tuple[TraversedNode, bool]] = []

    for obj in global_objects:
        to_visit.clear()
        to_visit.append((traversal[obj], False))
        while to_visit:
            (scope_node, protected) = to_visit.pop()
            for edge in scope_node.incoming:
                fn = edge.ref.ent()
                fn_and_obj = FnAndObj(fn, obj)
                pair_protected = protected or edge.interrupt_protected
                if not pair_protected and pairs_protected.get(fn_and_obj):
                    pairs_protected[fn_and_obj] = False
                else:
                    pairs_protected[fn_and_obj] = pair_protected
                to_visit.append((traversal[fn], pair_protected))

    result: set[FnAndObj] = set()
    for pair, protected in pairs_protected.items():
        if protected:
            result.add(pair)
    return result


# Get references (transformed by refStr) that are interrupt-protected
def find_interrupt_disabled_refs(options: TraversalOptions, global_objects: list[Ent], isAborted=None) -> set[str]:
    result: set[str] = set()
    traversal = traverse_by_many_objects(options, global_objects, isAborted)
    for node in traversal.values():
        for edge in node.incoming:
            if not edge.interrupt_protected:
                continue
            result.add(refStr(edge.ref))
    return result


# Pointer accesses are checked per call site
def edgeInterruptProtected(edgeObj: dict, interruptDisabledRefs: set[str], simple: bool) -> bool:
    if edgeObj.get('direct', True):
        if simple:
            key = str(FnAndObj(edgeObj['scope'], edgeObj['ent']))
        else:
            key = refStr(edgeObj['ref'])
        if key not in interruptDisabledRefs:
            return False
    return edgeObj.get('pointerLocked', True)


def is_directly_interrupt_protected(disable_fns: set[Ent], enable_fns: set[Ent], fn_with_ref: Ent, ref: Ref) -> bool:
    # Get all interrupt disables and interrupt enables in this function
    disable_refs: list[Ref] = []
    enable_refs: list[Ref] = []
    for call in lock_call_refs(fn_with_ref, FN_REF_KIND, disable_fns | enable_fns):
        called = call.ent()
        if called in disable_fns:
            disable_refs.append(call)
        elif called in enable_fns:
            enable_refs.append(call)
    if not disable_refs:
        return False

    cfg = fn_with_ref.control_flow_graph()
    if not cfg:
        return False
    nodes = cfg.nodes()

    # Find the enable nodes
    enable_nodes: set[CFNode] = set()
    for enable_ref in enable_refs:
        enable_node = ref_to_node(nodes, enable_ref)
        if enable_node:
            enable_nodes.add(enable_node)

    stack: list[CFNode] = []
    seen: set[CFNode] = set()

    # For each interrupt disable, see if the reference is after it
    for disable_ref in disable_refs:
        disable_node = ref_to_node(nodes, disable_ref)
        if not disable_node:
            continue

        stack.clear()
        stack.append(disable_node)
        seen.clear()
        seen.add(disable_node)
        while stack:
            node = stack.pop()
            # Skip if interrupts are enabled
            if node in enable_nodes:
                continue
            # Found it
            if Modules.refInNode(ref, node):
                return True
            # Recurse
            for child in node.children():
                if child in seen:
                    continue
                seen.add(child)
                stack.append(child)

    return False


# Disable/enable pairs can be macros, which are used rather than called
def lock_call_refs(fn: Ent, ref_kinds: str, lock_ents) -> list[Ref]:
    return fn.refs(ref_kinds) + [ref for ref in fn.refs('c use ~inactive', 'macro')
                                 if ref.ent() in lock_ents]


def ref_to_node(nodes: list[CFNode], ref: Ref) -> CFNode | None:
    for node in nodes:
        if Modules.refInNode(ref, node):
            return node
    return None


def traverse_by_object(options: TraversalOptions, global_object: Ent) -> dict[Ent, TraversedNode]:
    return traverse_by_many_objects(options, [global_object])


def traverse_by_many_objects(options: TraversalOptions, global_objects: list[Ent], isAborted=None) -> dict[Ent, TraversedNode]:
    result: dict[Ent, TraversedNode] = dict()

    fn_ref_kind = FN_REF_KIND_INVERSE
    if options.function_instances:
        fn_ref_kind += ', instance'
    if options.overrides:
        fn_ref_kind += ', overrides'

    depth = options.called_by_depth if options.called_by_depth != None else -2
    ent_kind = '' if options.unresolved else '~unresolved ~unknown ~undefined'

    global_object_set = set(global_objects)
    current_level = global_objects.copy()
    visited = set()

    directly_interrupt_protected: list[Ref] = []

    while current_level and depth != -1:
        next_level = []
        # Each destination
        for head_ent in current_level:
            if _aborted(isAborted):
                return result
            # Avoid visiting head nodes multiple times
            if head_ent in visited:
                continue
            visited.add(head_ent)

            incoming_for_head: list[TraversedEdge] = []

            # Get references
            if head_ent in global_object_set:
                refs = head_ent.refs(OBJ_REF_KIND_INVERSE, ent_kind, False)
            else:
                refs = head_ent.refs(fn_ref_kind, ent_kind, False)

            # Each source
            for ref in refs:
                protected = is_directly_interrupt_protected(options.disable_fns, options.enable_fns, ref.ent(), ref)
                if protected:
                    directly_interrupt_protected.append(ref)

                tail_ent = ref.ent()
                edge = TraversedEdge(ref, protected)
                incoming_for_head.append(edge)
                next_level.append(tail_ent)

                # Add outgoing edge
                node = result.get(tail_ent)
                if not node:
                    result[tail_ent] = TraversedNode([], [edge])
                else:
                    node.outgoing.append(edge)

            # Add incoming edges in one batch
            if incoming_for_head:
                node = result.get(head_ent)
                if not node:
                    result[head_ent] = TraversedNode(incoming_for_head, [])
                else:
                    node.incoming += incoming_for_head

        # End of loop over current level
        current_level = next_level
        if depth >= 0:
            depth -= 1

    # Traverse the structure and mark references as interrupt-protected
    to_visit = []
    for ref in directly_interrupt_protected:
        to_visit.append(ref.scope())
    while to_visit:
        tail = result[to_visit.pop()]
        if any(not edge.interrupt_protected for edge in tail.incoming):
            continue
        for edge in tail.outgoing:
            if edge.interrupt_protected:
                continue
            edge.interrupt_protected = True
            to_visit.append(edge.ref.scope())

    return result


# ---------------
# Lock-set analysis
#
# The binary "any disable called before this ref = protected" notion above
# treats all lock/unlock calls as interchangeable. That's correct for
# interrupt enable/disable pairs (one global gate) but wrong for mutexes,
# where each mutex protects only code that locks the same mutex. The
# helpers below identify each lock by (pair_id, mutex_arg_entity) so that
# two threads holding different mutexes are no longer mistaken for
# coordinated access. See stinb/und-issues#680.
# ---------------


def build_lock_maps(enable_disable_functions: dict[Ent, dict[str, bool | Ent]]):
    """Turn the enableDisableFunctions dict from parseArch into:
      pair_id_map: Ent -> int  (shared by a disable/enable pair)
      acquire_fns: set of disable Ents
      release_fns: set of enable Ents
    """
    pair_id_map: dict[Ent, int] = {}
    acquire_fns: set[Ent] = set()
    release_fns: set[Ent] = set()
    next_id = 0
    for fn, info in enable_disable_functions.items():
        if fn in pair_id_map:
            continue
        other = info['other']
        pair_id_map[fn] = next_id
        pair_id_map[other] = next_id
        next_id += 1
        if info['disable']:
            acquire_fns.add(fn)
            release_fns.add(other)
        else:
            release_fns.add(fn)
            acquire_fns.add(other)
    return pair_id_map, acquire_fns, release_fns


def extract_lock_arg(call_ref: Ref) -> Ent | None:
    """Return the Object entity that is the first argument to a lock/unlock
    call, identified as the only Object with an Addr Use ref on the same
    (caller, file, line). Returns None if zero or multiple candidates."""
    caller = call_ref.scope()
    fid = call_ref.file().id()
    line = call_ref.line()
    candidates = {r.ent() for r in caller.refs('Addr Use', 'Object')
                  if r.file().id() == fid and r.line() == line}
    if len(candidates) == 1:
        return candidates.pop()
    return None


def lock_id_at_call(call_ref: Ref, pair_id_map: dict[Ent, int]):
    """Build the lock_id tuple for a disable/enable call: (pair_id, arg_ent_id
    or None). Returns None if the call's callee isn't a registered
    disable/enable function."""
    pair_id = pair_id_map.get(call_ref.ent())
    if pair_id is None:
        return None
    arg = extract_lock_arg(call_ref)
    return (pair_id, arg.id() if arg else None)


def locks_held_at_ref_locally(fn: Ent, ref: Ref,
                              pair_id_map: dict[Ent, int],
                              acquire_fns: set[Ent],
                              release_fns: set[Ent]) -> set:
    """Within fn, the set of lock_ids that may be held at ref. For each
    lock acquired in fn, DFS from the acquire node through the CFG; if
    the ref is reachable without crossing a release of the same lock, the
    lock is held. Mirrors is_directly_interrupt_protected but per-lock."""
    cfg = fn.control_flow_graph()
    if not cfg:
        return set()
    nodes = cfg.nodes()

    acquires: list = []
    releases: list = []
    for call in lock_call_refs(fn, FN_REF_KIND, pair_id_map):
        callee = call.ent()
        if callee not in pair_id_map:
            continue
        lid = lock_id_at_call(call, pair_id_map)
        if lid is None:
            continue
        node = ref_to_node(nodes, call)
        if not node:
            continue
        if callee in acquire_fns:
            acquires.append((lid, node))
        elif callee in release_fns:
            releases.append((lid, node))

    if not acquires:
        return set()

    held: set = set()
    stack: list = []
    seen: set = set()
    for (lid, acq_node) in acquires:
        release_nodes = {n for (l, n) in releases if l == lid}
        stack.clear()
        stack.append(acq_node)
        seen.clear()
        seen.add(acq_node)
        found = False
        while stack:
            node = stack.pop()
            if node is not acq_node and node in release_nodes:
                continue
            if Modules.refInNode(ref, node):
                found = True
                break
            for child in node.children():
                if child in seen:
                    continue
                seen.add(child)
                stack.append(child)
        if found:
            held.add(lid)
    return held


def compute_reachable_functions(tasks) -> set[Ent]:
    """Forward call-graph reachability from the task roots."""
    reachable: set[Ent] = set(tasks)
    worklist = list(tasks)
    while worklist:
        fn = worklist.pop()
        for call in fn.refs(FN_REF_KIND):
            callee = call.ent()
            if callee not in reachable:
                reachable.add(callee)
                worklist.append(callee)
    return reachable


_LOCKSET_TOP = object()  # sentinel for "no info yet"


def compute_entry_locks(tasks: set[Ent],
                        pair_id_map: dict[Ent, int],
                        acquire_fns: set[Ent],
                        release_fns: set[Ent],
                        isAborted=None) -> dict[Ent, set]:
    """For each function reachable from a task root, the set of lock_ids
    guaranteed held on every entry (intersection over all reachable call
    sites). Task roots have entry locks = empty. Fixpoint iteration
    handles recursion in the call graph."""
    reachable = compute_reachable_functions(tasks)
    entry: dict = {fn: _LOCKSET_TOP for fn in reachable}
    for t in tasks:
        entry[t] = set()

    changed = True
    while changed:
        changed = False
        for fn in reachable:
            if _aborted(isAborted):
                return {}
            if fn in tasks:
                continue
            new_in = _LOCKSET_TOP
            for callby in fn.refs(FN_REF_KIND_INVERSE):
                caller = callby.ent()
                if caller not in reachable:
                    continue
                caller_in = entry[caller]
                if caller_in is _LOCKSET_TOP:
                    continue
                locks_at_site = locks_held_at_ref_locally(
                    caller, callby, pair_id_map, acquire_fns, release_fns)
                contribution = caller_in | locks_at_site
                new_in = contribution if new_in is _LOCKSET_TOP else (new_in & contribution)
            if new_in is _LOCKSET_TOP:
                continue
            if entry[fn] is _LOCKSET_TOP or new_in != entry[fn]:
                entry[fn] = new_in
                changed = True

    for fn, v in list(entry.items()):
        if v is _LOCKSET_TOP:
            entry[fn] = set()
    return entry


def effective_locks_for_path(path: list[tuple[Ent, Ref]],
                             entry_locks: dict[Ent, set],
                             pair_id_map: dict[Ent, int],
                             acquire_fns: set[Ent],
                             release_fns: set[Ent]) -> set:
    """Locks held at path[0]. Each later step is a call site in a caller."""
    locks = set(entry_locks.get(path[-1][0], set()))
    for fn, ref in path:
        locks |= locks_held_at_ref_locally(fn, ref, pair_id_map, acquire_fns, release_fns)
    return locks


def classify_shared_objects(edge_info: dict, tasks: dict,
                            enable_disable_functions: dict, isAborted=None) -> dict[Ent, bool]:
    """Decide per object whether it is shared, using lockset intersection.
    An object is shared iff reached from more than one task root AND the
    intersection of effective-lock-sets across all (unfiltered) accesses
    to it is empty (no single lock is held on every access)."""
    pair_id_map, acquire_fns, release_fns = build_lock_maps(enable_disable_functions)
    entry_locks = compute_entry_locks(
        set(tasks.keys()), pair_id_map, acquire_fns, release_fns, isAborted)

    per_obj_locks: dict = {}
    for edge in edge_info.values():
        if _aborted(isAborted):
            return {}
        ent = edge['ent']
        if not ent.kind().check(OBJ_ENT_KINDS):
            continue
        pointer_locks = [
            effective_locks_for_path(path, entry_locks, pair_id_map, acquire_fns, release_fns)
            for path in edge.get('pointerPaths', ())]
        edge['pointerLocked'] = all(pointer_locks)
        if edge.get('filtered'):
            continue
        lock_sets = pointer_locks
        if edge.get('direct', True):
            direct_path = [(edge['ref'].scope(), edge['ref'])]
            lock_sets = lock_sets + [effective_locks_for_path(
                direct_path, entry_locks, pair_id_map, acquire_fns, release_fns)]
        for eff in lock_sets:
            per_obj_locks.setdefault(ent, []).append((eff, edge['from']))

    shared: dict[Ent, bool] = {}
    for ent, records in per_obj_locks.items():
        roots: set = set()
        for (_, from_roots) in records:
            roots |= from_roots
        if len(roots) < 2:
            shared[ent] = False
            continue
        lock_sets = [s for (s, _) in records]
        intersection = set.intersection(*lock_sets) if lock_sets else set()
        shared[ent] = len(intersection) == 0
    return shared


# ---------------
# Lock-order analysis
#
# Tasks that take the same locks in opposite orders can deadlock. Every
# acquire adds held -> acquired edges, and a cycle is reported when its edges
# can be taken by distinct tasks at the same time.
#
# Each edge carries a gate: the locks held on every path where the held lock
# is held. Two tasks that both hold a lock at their edges can't be there at
# once, so a cycle needs edges with pairwise disjoint gates. Held locks are
# tracked per function and task, merging all calling contexts; merging only
# shrinks gates, so it can add reports but never hide one.
#
# A lock state is (always, given): always is the set of locks held on every
# path; given maps each lock held on some path to the locks held on every
# path where it is held (including itself). See stinb/und-issues#703.
# ---------------


# Calls pass held locks on. A function whose address is taken, like a
# callback, runs later wherever it is called, so it is entered with nothing
# held; a task's address isn't followed, since it runs as its own thread.
LOCK_WALK_REF_KIND = (
    'ada call,'
    'c call ~inactive, c use ptr ~inactive,'
    'cobol call,'
    'csharp call, csharp use ptr,'
    'fortran call,'
    'java call,'
    'jovial call,'
    'pascal call,'
    'vhdl call,'
    'php call')

_EMPTY_LOCK_STATE = (frozenset(), {})


@dataclass
class LockOrderEdge:
    held: tuple        # lock_id held at the acquire
    acquired: tuple    # lock_id being acquired
    task: Ent
    gate: frozenset    # lock_ids held on every path where held is held
    refs: list[Ref]    # the acquire calls


@dataclass
class LockCycle:
    locks: list[tuple]                 # lock_ids; edges[i] goes locks[i] -> locks[i + 1]
    edges: list[LockOrderEdge]         # one set of edges that can deadlock
    participants: list[LockOrderEdge]  # every edge in some set that can deadlock


def _meet_lock_states(a, b):
    if a is None:
        return b
    if b is None:
        return a
    given = dict(a[1])
    for lid, gate in b[1].items():
        given[lid] = given[lid] & gate if lid in given else gate
    return (a[0] & b[0], given)


def _acquire_lock_state(state, lid):
    always, given = state
    given = {held: gate | {lid} for held, gate in given.items()}
    given[lid] = always | {lid}
    return (always | {lid}, given)


def _release_lock_state(state, lid):
    always, given = state
    return (always - {lid}, {held: gate - {lid} for held, gate in given.items() if held != lid})


class _FnLockOps:
    """A function's CFG with its lock, unlock and call refs per node, in order."""

    def __init__(self, fn: Ent, pair_id_map, acquire_fns, release_fns, tasks=()):
        self.nodes: list[CFNode] = []
        self.children: list[list[int]] = []
        self.ops: list[list[tuple]] = []  # (kind, lock_id or callee Ent, ref, lock Ent)
        self.start = None
        self.lock_calls = 0  # lock and unlock calls, identified or not
        self.unidentified = 0  # lock and unlock calls whose lock can't be identified
        cfg = fn.control_flow_graph()
        if not cfg:
            return
        self.nodes = cfg.nodes()
        index = {node: i for i, node in enumerate(self.nodes)}
        self.children = [[index[c] for c in node.children() if c in index] for node in self.nodes]
        self.ops = [[] for _ in self.nodes]
        self.start = index.get(cfg.start(), 0)

        for call in sorted(lock_call_refs(fn, LOCK_WALK_REF_KIND, pair_id_map), key=refComparator):
            node = ref_to_node(self.nodes, call)
            if not node:
                continue
            callee = call.ent()
            if callee in acquire_fns or callee in release_fns:
                self.lock_calls += 1
                arg = extract_lock_arg(call)
                if not arg:
                    self.unidentified += 1
                    continue
                kind = 'acquire' if callee in acquire_fns else 'release'
                self.ops[index[node]].append((kind, (pair_id_map[callee], arg.id()), call, arg))
            elif not call.kind().check('Use Ptr'):
                self.ops[index[node]].append(('call', callee, call, None))
            elif callee not in tasks:
                self.ops[index[node]].append(('callback', callee, call, None))

    def run(self, entry, visit):
        """Propagate the entry state through the CFG, then call visit(op, state)
        for every op with the state just before it."""
        if self.start is None:
            return
        state_in: list = [None] * len(self.nodes)
        state_in[self.start] = entry
        worklist = [self.start]
        while worklist:
            i = worklist.pop()
            state = self._through(i, state_in[i])
            for child in self.children[i]:
                merged = _meet_lock_states(state_in[child], state)
                if merged != state_in[child]:
                    state_in[child] = merged
                    worklist.append(child)
        for i, state in enumerate(state_in):
            if state is not None:
                self._through(i, state, visit)

    def _through(self, i, state, visit=None):
        for op in self.ops[i]:
            if visit:
                visit(op, state)
            if op[0] == 'acquire':
                state = _acquire_lock_state(state, op[1])
            elif op[0] == 'release':
                state = _release_lock_state(state, op[1])
        return state


def lock_order_edges(tasks, enable_disable_functions: dict, isAborted=None) -> tuple[list[LockOrderEdge], dict[tuple, Ent], int, int]:
    """Every held -> acquired edge reachable from the task roots, one per
    (held, acquired, task, gate), the lock object for each lock_id, the
    number of lock and unlock calls the tasks reach, and how many of those
    name a lock that can't be identified. Those calls are left out."""
    pair_id_map, acquire_fns, release_fns = build_lock_maps(enable_disable_functions)
    fn_ops: dict[Ent, _FnLockOps] = {}
    lock_ents: dict[tuple, Ent] = {}
    edges: dict[tuple, LockOrderEdge] = {}
    reached: set[Ent] = set()

    def ops_for(fn):
        if fn not in fn_ops:
            fn_ops[fn] = _FnLockOps(fn, pair_id_map, acquire_fns, release_fns, tasks)
        return fn_ops[fn]

    for task in tasks:
        entry: dict = {task: _EMPTY_LOCK_STATE}
        worklist = [task]

        def propagate(op, state):
            if op[0] not in ('call', 'callback'):
                return
            callee = op[1]
            if op[0] == 'callback':
                state = _EMPTY_LOCK_STATE
            merged = _meet_lock_states(entry.get(callee), state)
            if merged != entry.get(callee):
                entry[callee] = merged
                worklist.append(callee)

        while worklist:
            if _aborted(isAborted):
                return [], {}, 0, 0
            fn = worklist.pop()
            ops_for(fn).run(entry[fn], propagate)

        def record(op, state):
            if op[0] != 'acquire':
                return
            acquired = op[1]
            lock_ents[acquired] = op[3]
            for held, gate in state[1].items():
                if held == acquired:
                    continue
                key = (held, acquired, task, gate - {acquired})
                if key not in edges:
                    edges[key] = LockOrderEdge(held, acquired, task, key[3], [])
                edges[key].refs.append(op[2])

        for fn, state in entry.items():
            if _aborted(isAborted):
                return [], {}, 0, 0
            ops_for(fn).run(state, record)
        reached.update(entry)

    for edge in edges.values():
        unique = {refStr(ref): ref for ref in edge.refs}
        edge.refs = sorted(unique.values(), key=refComparator)
    return (list(edges.values()), lock_ents,
            sum(ops_for(fn).lock_calls for fn in reached),
            sum(ops_for(fn).unidentified for fn in reached))


def _cycles_of_length(adjacency: dict[tuple, set[tuple]], length: int, order: dict, budget: list[int]):
    """Elementary cycles with exactly length nodes, each from its smallest node.
    Each search step spends one from budget[0]; yields None when it runs out."""
    for start in sorted(adjacency, key=order.get):
        path = [start]
        on_path = {start}
        stack = [iter(sorted(adjacency[start], key=order.get))]
        while stack:
            budget[0] -= 1
            if budget[0] < 0:
                yield None
                return
            nxt = next(stack[-1], None)
            if nxt is None:
                stack.pop()
                on_path.discard(path.pop())
                continue
            if nxt == start and len(path) == length:
                yield list(path)
            elif nxt not in on_path and order[nxt] > order[start] and len(path) < length:
                path.append(nxt)
                on_path.add(nxt)
                stack.append(iter(sorted(adjacency[nxt], key=order.get)))


def _pick_cycle_edges(options: list[list[LockOrderEdge]]) -> list[LockOrderEdge] | None:
    """One edge per cycle step, from distinct tasks with disjoint gates."""
    chosen: list[LockOrderEdge] = []

    def search(i: int) -> bool:
        if i == len(options):
            return True
        for edge in options[i]:
            if all(edge.task != other.task and not (edge.gate & other.gate) for other in chosen):
                chosen.append(edge)
                if search(i + 1):
                    return True
                chosen.pop()
        return False

    return chosen if search(0) else None


def find_lock_cycles(edges: list[LockOrderEdge], steps: int = 250_000, isAborted=None) -> tuple[list[LockCycle], bool]:
    """Lock-order cycles that two or more tasks could deadlock on, shortest
    first, and whether the search finished within steps. The budget counts
    steps, not time, so every machine gives the same result."""
    budget = [steps]

    # Only an edge's task and gate matter to the search, and a larger gate
    # for the same task never allows more
    by_pair: dict[tuple, list[LockOrderEdge]] = {}
    for edge in edges:
        by_pair.setdefault((edge.held, edge.acquired), []).append(edge)
    adjacency: dict[tuple, set[tuple]] = {}
    for (held, acquired), group in by_pair.items():
        by_pair[(held, acquired)] = [edge for edge in group if not any(
            other.task == edge.task and other.gate < edge.gate for other in group)]
        adjacency.setdefault(held, set()).add(acquired)
        adjacency.setdefault(acquired, set())

    order = {lid: i for i, lid in enumerate(sorted(adjacency))}
    result: list[LockCycle] = []
    for length in range(2, len(adjacency) + 1):
        for locks in _cycles_of_length(adjacency, length, order, budget):
            if locks is None or _aborted(isAborted):
                return result, False
            options = [by_pair[(locks[i], locks[(i + 1) % length])] for i in range(length)]
            chosen = _pick_cycle_edges(options)
            if not chosen:
                continue
            participants = [edge for i, step in enumerate(options) for edge in step
                            if edge is chosen[i] or _pick_cycle_edges(options[:i] + [[edge]] + options[i + 1:])]
            result.append(LockCycle(locks, chosen, participants))
    return result, True


def lock_order_site_counts(edges: list[LockOrderEdge]) -> dict[tuple, int]:
    """The number of call sites using each (held, acquired) lock order."""
    sites: dict[tuple, set[str]] = {}
    for edge in edges:
        sites.setdefault((edge.held, edge.acquired), set()).update(refStr(ref) for ref in edge.refs)
    return {pair: len(refs) for pair, refs in sites.items()}


def cycle_fix_edge(cycle: LockCycle, site_counts: dict[tuple, int]) -> LockOrderEdge:
    """The cycle edge to reverse: the lock order used at the fewest call sites."""
    return min(reversed(cycle.edges), key=lambda e: site_counts[(e.held, e.acquired)])


def _lock_names(lock_ents: dict[tuple, Ent], enable_disable_functions: dict) -> dict[tuple, str]:
    """A name for each lock_id. Locks sharing a name add whichever of their
    file, enclosing function and lock pair's architecture group differ."""
    pair_id_map, _, _ = build_lock_maps(enable_disable_functions)
    pair_names = {pid: enable_disable_functions[fn]['group'] for fn, pid in pair_id_map.items()}

    def file_name(ent: Ent) -> str:
        ref = ent.ref('Definein') or ent.ref('Declarein')
        return ref.file().relname() if ref else ''

    def function_name(ent: Ent) -> str:
        parent = ent.parent()
        return parent.name() if parent and parent.kind().check('Function') else ''

    by_name: dict[str, list[tuple]] = {}
    for lid, ent in lock_ents.items():
        by_name.setdefault(ent.longname(), []).append(lid)
    names: dict[tuple, str] = {}
    for name, lids in by_name.items():
        parts = [{lid: file_name(lock_ents[lid]) for lid in lids},
                 {lid: function_name(lock_ents[lid]) for lid in lids},
                 {lid: pair_names.get(lid[0], '') for lid in lids}]
        parts = [part for part in parts if len(set(part.values())) > 1]
        for lid in lids:
            extra = [part[lid] for part in parts if part[lid]]
            names[lid] = f'{name} ({", ".join(extra)})' if extra else name
    return names


@dataclass
class LockOrder:
    lock_names: dict[tuple, str]
    groups: dict[tuple, list[Ref]]       # (held, acquired, task) -> its call sites
    cycles: list[LockCycle]              # numbered from 1 in this order
    deadlock_locks: set[tuple]
    deadlock_edges: set[tuple]           # (held, acquired, task) in some cycle
    fix_edges: set[tuple]                # (held, acquired, task) to reverse
    edge_cycles: dict[tuple, list[int]]  # (held, acquired, task) -> cycle numbers
    messages: list[str]                  # shown on the graph
    warnings: list[str]                  # the messages that aren't just nothing found, also exported
    lock_ents: dict[tuple, Ent]


def lock_order(arch: Arch, only_deadlocks: bool = False, isAborted=None) -> LockOrder | None:
    """The lock orders the architecture's tasks use, with their possible
    deadlocks, as shown by the Lock Order graph and table."""
    tasks, enable_disable_functions, _ = parseArch(arch)
    edges, lock_ents, lock_calls, unidentified = lock_order_edges(tasks, enable_disable_functions, isAborted)
    if _aborted(isAborted):
        return None
    cycles, complete = find_lock_cycles(edges, isAborted=isAborted)
    if _aborted(isAborted):
        return None
    names = _lock_names(lock_ents, enable_disable_functions)

    # Number cycles by lock name, since lock_ids change between analyses
    def cycle_key(cycle: LockCycle):
        labels = [names[lid] for lid in cycle.locks]
        start = labels.index(min(labels))
        return (len(labels), labels[start:] + labels[:start])
    cycles.sort(key=cycle_key)

    deadlock_locks: set = set()
    deadlock_edges: set = set()
    fix_edges: set = set()
    edge_cycles: dict[tuple, list[int]] = {}
    site_counts = lock_order_site_counts(edges)
    for number, cycle in enumerate(cycles, 1):
        deadlock_locks.update(cycle.locks)
        fix = cycle_fix_edge(cycle, site_counts)
        for edge in cycle.participants:
            key = (edge.held, edge.acquired, edge.task)
            deadlock_edges.add(key)
            if number not in edge_cycles.setdefault(key, []):
                edge_cycles[key].append(number)
            if (edge.held, edge.acquired) == (fix.held, fix.acquired):
                fix_edges.add(key)

    # One group per lock order and task; the same site can be under several gates
    groups: dict[tuple, dict[str, Ref]] = {}
    for edge in edges:
        key = (edge.held, edge.acquired, edge.task)
        if only_deadlocks and key not in deadlock_edges:
            continue
        sites = groups.setdefault(key, {})
        for ref in edge.refs:
            sites[refStr(ref)] = ref

    messages = []
    found_nothing = []
    if not tasks:
        messages.append('No tasks were found in the architecture.')
    elif not enable_disable_functions:
        messages.append('No lock and unlock functions were found in the architecture.')
    elif not lock_calls:
        messages.append('The tasks never call the lock functions.')
    else:
        if unidentified:
            if unidentified == 1:
                counted = "1 lock call isn't shown because its lock can't be identified."
            else:
                counted = f"{unidentified} lock calls aren't shown because their lock can't be identified."
            messages.append(counted + "\nCheck for headers the analysis couldn't find, or locks passed by pointer.")
        if lock_ents and not edges:
            found_nothing.append('No task takes one lock while holding another.')
        elif not complete:
            messages.append('The deadlock search stopped early, so some possible deadlocks may not be shown.')
        elif only_deadlocks and edges and not cycles:
            found_nothing.append('No possible deadlocks were found.')

    return LockOrder(names,
                     {key: sorted(sites.values(), key=refComparator) for key, sites in groups.items()},
                     cycles, deadlock_locks, deadlock_edges, fix_edges, edge_cycles,
                     messages + found_nothing, messages, lock_ents)
