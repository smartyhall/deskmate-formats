#!/usr/bin/env python3
"""Derive which portable tests depend on which source files, and prove it.

Static import analysis alone is not enough to decide that a change can be tested
narrowly: tests also reach code through subprocess command lines, CLI module
names, helper modules in ``tests/portable`` and repository path literals. This
module records every dependency edge it can derive, marks the shapes it cannot
resolve, and answers the two questions the CI classifier needs:

* which portable test modules are required for a set of changed paths;
* whether a change is confined to one qualified file-format group, so that a
  reduced selection is defensible at all.

Anything the analysis cannot resolve is treated as a dependency on everything.
That is deliberate: over-selecting costs runner minutes, under-selecting costs a
regression that a required check reported as tested.

Usage::

    python tools/ci_test_dependencies.py inventory   # print the inventory JSON
    python tools/ci_test_dependencies.py groups      # print per-group closures
    python tools/ci_test_dependencies.py select -- <path> [<path> ...]
"""
# SPDX-FileCopyrightText: Copyright (c) 2026 Michael A. Hall
# SPDX-License-Identifier: GPL-3.0-or-later
from __future__ import annotations

import ast
import json
from pathlib import Path
import re
import sys

SOURCE_PACKAGE = "deskmate_formats"
SOURCE_DIRECTORY = "src/deskmate_formats"
TEST_DIRECTORY = "tests/portable"
TOOLS_DIRECTORY = "tools"
FIXTURE_DIRECTORY = "tests/fixtures"

# Repository roots a test may name in a path literal. A literal that is exactly
# one of these, or starts with one and a slash, records a dependency on that
# subtree: the test reads repository content below it.
REPOSITORY_ROOTS = (
    "src",
    "tests",
    "docs",
    "tools",
    "website",
    "qualification",
    "deployment",
    "examples",
    "experiments",
    "ops",
)

# The portable tests every reduced selection runs. They are the repository's
# cross-cutting contracts: licensing and publication content, the reference page
# map, the documented format-readiness claims, and the CI selection machinery
# itself. A reduced selection that omitted one of these would be reporting a
# scope it never checked.
CONTRACT_TESTS = (
    "test_repository_audit",
    "test_reference_pages",
    "test_format_readiness",
    "test_ci_scope",
    "test_ci_selection_manifest",
    "test_ci_test_dependencies",
    "test_ci_workflows",
)

# Call shapes that load code at run time. When the target is a string literal the
# literal scan already records the dependency; when it is computed the analysis
# cannot see what was imported, so the test is required by every selection.
DYNAMIC_LOAD_CALLS = frozenset({
    "import_module",
    "spec_from_file_location",
    "run_module",
    "__import__",
    "walk_packages",
    "iter_modules",
})

# Constructs that inspect a computed directory tree rather than a literal path.
UNRESOLVED_MARKERS = (
    "os.walk(",
    "pkgutil.walk_packages",
)

# Reviewed file-format groups eligible for a reduced selection (T1). A change is
# confined to one of these only when every changed path lies under one of its
# source prefixes or is one of its own test modules; the selected set is then the
# reverse import closure of the changed modules, which is computed rather than
# listed. `rationale` is published in the manifest so the reduction is explained
# rather than implied.
ISOLATED_GROUPS = {
    "calendar": {
        "sources": ("src/deskmate_formats/calendar/",),
        "rationale": "the Calendar format package and its own tests",
    },
    "addressbook": {
        "sources": ("src/deskmate_formats/addressbook/",),
        "rationale": "the Address Book format package and its own tests",
    },
    "telecom": {
        "sources": ("src/deskmate_formats/telecom/",),
        "rationale": "the transfer-protocol package and its own tests",
    },
    "draw": {
        "sources": (
            "src/deskmate_formats/draw.py",
            "src/deskmate_formats/draw_writer.py",
        ),
        "rationale": "the Draw reader and writer and their own tests",
    },
    "filer": {
        "sources": (
            "src/deskmate_formats/filer.py",
            "src/deskmate_formats/filer_writer.py",
            "src/deskmate_formats/filer_graphics.py",
        ),
        "rationale": "the Filer reader, writer and graphics helpers and their tests",
    },
    "worksheet": {
        "sources": (
            "src/deskmate_formats/worksheet.py",
            "src/deskmate_formats/worksheet_writer.py",
        ),
        "rationale": "the Worksheet reader and writer and their own tests",
    },
    "text": {
        "sources": ("src/deskmate_formats/text.py",),
        "rationale": "the Text reader and its own tests",
    },
    "corkboard": {
        "sources": ("src/deskmate_formats/corkboard.py",),
        "rationale": "the Corkboard reader and writer and their own tests",
    },
    "print-companion": {
        "sources": ("src/deskmate_formats/print_companion.py",),
        "rationale": "the Print Companion decoder and its own tests",
    },
}

PATH_LITERAL = re.compile(
    r"^(?:" + "|".join(REPOSITORY_ROOTS) + r")(?:/|$)"
)
MODULE_LITERAL = re.compile(
    r"(?<![\w.])" + re.escape(SOURCE_PACKAGE) + r"\.[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*"
)


def _relative(root: Path, path: Path) -> str:
    return path.relative_to(root).as_posix()


def source_modules(root: Path) -> dict[str, str]:
    """Map dotted module name to repository-relative path for ``src``."""
    modules: dict[str, str] = {}
    base = Path(root) / "src"
    for path in sorted((base / SOURCE_PACKAGE).rglob("*.py")):
        parts = list(path.relative_to(base).with_suffix("").parts)
        if parts[-1] == "__init__":
            parts = parts[:-1]
        if parts:
            modules[".".join(parts)] = _relative(root, path)
    return modules


def _test_files(root: Path) -> list[Path]:
    directory = Path(root) / TEST_DIRECTORY
    return sorted(path for path in directory.glob("*.py"))


def _parse(path: Path) -> ast.Module:
    try:
        return ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    except SyntaxError:  # pragma: no cover - a broken test file is not selectable
        return ast.Module(body=[], type_ignores=[])


def _dotted_context(name: str, is_package: bool) -> str:
    if is_package:
        return name
    return name.rpartition(".")[0]


def module_aliases(*tables: dict[str, str]) -> dict[str, str]:
    """Map repository-qualified dotted names onto graph node names.

    ``tests/portable`` and ``tools`` are namespace directories, not packages, so
    a test can reach a sibling as ``test_calendar``, as
    ``tests.portable.test_calendar`` or as ``from tools.archive import
    document_catalog``. The graph keys every test, helper and tool by stem; this
    table lets a package-qualified import resolve to that same node instead of
    being dropped. A stem shared by two files stays unaliased rather than
    guessing which file the import meant.
    """
    aliases: dict[str, str] = {}
    for table in tables:
        seen: dict[str, list[str]] = {}
        for name, path in table.items():
            seen.setdefault(Path(path).stem, []).append(name)
        for name, path in table.items():
            if len(seen[Path(path).stem]) != 1:
                continue
            parts = list(Path(path).with_suffix("").parts)
            if parts and parts[-1] == "__init__":
                parts = parts[:-1]
            if parts:
                aliases[".".join(parts)] = name
    return aliases


def _alias_target(candidate: str, aliases: dict[str, str]) -> str | None:
    """Return the node a dotted candidate names, allowing a member suffix.

    ``from tools.archive.document_catalog import SCHEMA`` builds the candidate
    ``tools.archive.document_catalog.SCHEMA``; the longest dotted prefix that is
    a module in the inventory is the dependency that import reaches.
    """
    parts = candidate.split(".")
    for cut in range(len(parts), 0, -1):
        node = aliases.get(".".join(parts[:cut]))
        if node is not None:
            return node
    return None


def imported_names(
    tree: ast.Module, name: str, is_package: bool, known: set[str],
    aliases: dict[str, str] | None = None,
) -> set[str]:
    """Resolve the imports of one module against the set of known node names.

    Absolute imports keep the dotted name GitHub checks out; relative imports are
    resolved against the importing module's package. A ``from package import
    submodule`` resolves to ``package.submodule`` when that module exists and to
    ``package`` otherwise, because both are real dependencies. ``aliases`` maps
    repository-qualified names (``tests.portable.test_x``, ``tools.a.b``) onto
    the stem-keyed node the graph uses for that file.
    """
    found: set[str] = set()

    def consider(candidate: str) -> None:
        for suffix in ("", ".__init__"):
            probe = candidate + suffix
            if probe in known:
                found.add(probe)
                return
        if aliases:
            node = _alias_target(candidate, aliases)
            if node is not None:
                found.add(node)
                return
        parent = candidate.rpartition(".")[0]
        if parent in known:
            found.add(parent)

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                consider(alias.name)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                context = _dotted_context(name, is_package).split(".")
                drop = node.level - 1
                if drop:
                    context = context[: len(context) - drop] if drop else context
                base = ".".join(part for part in context if part)
                if node.module:
                    base = f"{base}.{node.module}" if base else node.module
            else:
                base = node.module or ""
            if base:
                consider(base)
            for alias in node.names:
                if alias.name == "*":
                    continue
                candidate = f"{base}.{alias.name}" if base else alias.name
                consider(candidate)
    return found


def _package_initializers(names: set[str], known: set[str]) -> set[str]:
    """Return every known package initializer these imports execute.

    Importing a leaf module such as ``calendar/personal.py`` runs each package
    initializer above it first, and a package initializer can change behaviour
    for every consumer below it. A leaf-only edge would miss that: a change
    confined to a package ``__init__.py`` would then reach no test at all. Each
    known dotted prefix is recorded, so absolute imports, relative imports and
    literal dynamic imports all obtain the same initializer edges.
    """
    found: set[str] = set()
    for name in names:
        parts = name.split(".")
        for cut in range(len(parts) - 1, 0, -1):
            candidate = ".".join(parts[:cut])
            if candidate in known:
                found.add(candidate)
    return found


def _strings(tree: ast.Module) -> list[str]:
    values: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            values.append(node.value)
    return values


def _module_mentions(
    strings: list[str], modules: dict[str, str],
) -> set[str]:
    """Return source modules named in string literals.

    This catches the shapes static imports miss: ``python -m
    deskmate_formats.supervisor.procedures``, a CLI module name built into a
    command list, and a reader chosen by name at run time.
    """
    found: set[str] = set()
    for name, path in modules.items():
        if value_names_module(strings, name, path):
            found.add(name)
    return found


def value_names_module(strings: list[str], name: str, path: str) -> bool:
    """Return True when a literal names exactly this module.

    Only a full dotted name counts. Matching a bare package prefix would make
    every literal containing ``deskmate_formats`` a dependency on every module
    in the package, which is how a repository path in a test's source came to
    look like an import of five unrelated format readers.
    """
    accepted = {
        name,
        path,
        Path(path).name,
        name + " ",
    }
    for value in strings:
        text = value.strip()
        if text in accepted:
            return True
        if text.startswith(name + " "):
            return True
        match = MODULE_LITERAL.fullmatch(text)
        if match is not None and match.group(0) == name:
            return True
    return False


def _file_mentions(strings: list[str], table: dict[str, str]) -> set[str]:
    """Return helper or tool modules a literal loads by name or path.

    ``importlib.import_module('calendar_dialog_state')`` and
    ``spec_from_file_location('box_client', .../tools/86box_client.py)`` both
    reach a module without an import statement. Their literal is the dependency.
    Only dynamic-load arguments are passed here: an ordinary literal that merely
    names a file (a docstring, a message, a documented example) is not an import,
    and treating it as one turns prose into a dependency on unrelated modules.
    """
    found: set[str] = set()
    names = {name for name in table}
    for value in strings:
        text = value.strip()
        for name in names:
            if text in (name, name + ".py", table[name]):
                found.add(name)
                break
    return found


def _call_literals(node: ast.Call) -> list[str]:
    """Return every string literal inside a call's arguments.

    A load target is often assembled from literals inside a path expression
    (``Path(__file__).parents[2] / "tools" / "86box_client.py"``), so the whole
    argument subtree is inspected rather than only direct constants.
    """
    values: list[str] = []
    for argument in node.args:
        for inner in ast.walk(argument):
            if isinstance(inner, ast.Constant) and isinstance(inner.value, str):
                values.append(inner.value)
    return values


def _dynamic_load_targets(tree: ast.Module) -> list[str]:
    """Return the literal targets of dynamic loads performed by this module."""
    targets: list[str] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        if _call_name(node) not in DYNAMIC_LOAD_CALLS:
            continue
        targets.extend(_call_literals(node))
    return targets


def _path_prefixes(strings: list[str]) -> set[str]:
    prefixes: set[str] = set()
    for value in strings:
        text = value.replace("\\", "/").strip()
        if PATH_LITERAL.match(text):
            prefixes.add(text.rstrip("/"))
    return prefixes


def _call_name(node: ast.Call) -> str | None:
    function = node.func
    if isinstance(function, ast.Name):
        return function.id
    if isinstance(function, ast.Attribute):
        return function.attr
    return None


def _unresolved(
    tree: ast.Module, text: str, known_targets: set[str],
) -> list[str]:
    """Return the reasons this module's dependency shape resists analysis.

    A dynamic load whose target is a literal naming a known module is not a gap:
    that literal is an edge in its own right. Only a load whose target is
    computed, or names nothing in the inventory, is unresolvable.
    """
    reasons = [marker for marker in UNRESOLVED_MARKERS if marker in text]
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        name = _call_name(node)
        if name not in DYNAMIC_LOAD_CALLS:
            continue
        literals = [value.strip() for value in _call_literals(node)]
        resolved = any(
            value in known_targets or Path(value).name in known_targets
            for value in literals
            if value
        )
        if not resolved:
            reasons.append(f"computed dynamic load: {name}")
    return reasons


def _text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


class DependencyGraph:
    """Nodes, dependency edges and the derived selections over them."""

    def __init__(self, root: Path | str = Path(".")) -> None:
        self.root = Path(root)
        self.source = source_modules(self.root)
        self.source_by_path = {path: name for name, path in self.source.items()}
        self.tests: dict[str, str] = {}
        self.helpers: dict[str, str] = {}
        self.tools: dict[str, str] = {}
        self.fixture_modules: dict[str, str] = {}
        self.aliases: dict[str, str] = {}
        for path in _test_files(self.root):
            relative = _relative(self.root, path)
            if path.name.startswith("test"):
                self.tests[path.stem] = relative
            else:
                self.helpers[path.stem] = relative
        tools_directory = self.root / TOOLS_DIRECTORY
        if tools_directory.is_dir():
            for path in sorted(tools_directory.rglob("*.py")):
                self.tools[path.stem] = _relative(self.root, path)
        fixtures_directory = self.root / FIXTURE_DIRECTORY
        if fixtures_directory.is_dir():
            for path in sorted(fixtures_directory.rglob("*.py")):
                self.fixture_modules[path.stem] = _relative(self.root, path)

        # Package-qualified spellings of the same file. Built before the scan so
        # every import edge is resolved against one table.
        self.aliases = module_aliases(
            self.tests, self.helpers, self.tools, self.fixture_modules,
        )

        self.dependencies: dict[str, set[str]] = {}
        self.paths: dict[str, set[str]] = {}
        self.unresolved: dict[str, list[str]] = {}
        self.strings: dict[str, list[str]] = {}

        known = (
            set(self.source) | set(self.tests) | set(self.helpers)
            | set(self.tools) | set(self.fixture_modules)
        )
        # Values a dynamic-load literal may name and still be resolvable: a dotted
        # module, a bare module stem, a file name, or a repository path.
        targets = set(known)
        for path in (
            list(self.source.values()) + list(self.tests.values())
            + list(self.helpers.values()) + list(self.tools.values())
            + list(self.fixture_modules.values())
        ):
            targets.add(path)
            targets.add(Path(path).name)
        for name in list(self.helpers) + list(self.tools) + list(self.fixture_modules):
            targets.add(name + ".py")
        for name, relative in self.source.items():
            path = self.root / relative
            text = _text(path)
            tree = _parse(path)
            is_package = path.name == "__init__.py"
            strings = _strings(tree)
            edges = imported_names(tree, name, is_package, known, self.aliases)
            edges |= _module_mentions(strings, self.source)
            loads = _dynamic_load_targets(tree)
            edges |= _file_mentions(loads, self.helpers)
            edges |= _file_mentions(loads, self.tools)
            edges |= _file_mentions(loads, self.fixture_modules)
            edges.discard(name)
            # A module also executes its own package initializers when imported.
            self.dependencies[name] = edges | _package_initializers(
                edges | {name}, known,
            )
            self.strings[name] = strings
            self.paths[name] = _path_prefixes(strings)
            self.unresolved[name] = _unresolved(tree, text, targets)

        for table in (self.tests, self.helpers, self.tools, self.fixture_modules):
            for name, relative in table.items():
                path = self.root / relative
                text = _text(path)
                tree = _parse(path)
                edges = imported_names(
                    tree, name, False, known, self.aliases,
                )
                strings = _strings(tree)
                edges |= _module_mentions(strings, self.source)
                loads = _dynamic_load_targets(tree)
                edges |= _file_mentions(loads, self.helpers)
                edges |= _file_mentions(loads, self.tests)
                edges |= _file_mentions(loads, self.tools)
                edges |= _file_mentions(loads, self.fixture_modules)
                edges.discard(name)
                self.dependencies[name] = edges | _package_initializers(
                    edges, known,
                )
                self.strings[name] = strings
                self.paths[name] = _path_prefixes(strings)
                self.unresolved[name] = _unresolved(tree, text, targets)

        self.reverse: dict[str, set[str]] = {name: set() for name in known}
        for name, edges in self.dependencies.items():
            for edge in edges:
                self.reverse.setdefault(edge, set()).add(name)

        # Every test whose dependency shape resists static resolution is required
        # by every selection. This is the conservative answer to "the analysis
        # cannot see how this test reaches code".
        self.globals = sorted(
            name for name in self.tests if self.unresolved.get(name)
        )

    # -- queries ---------------------------------------------------------

    def test_names(self) -> list[str]:
        return sorted(self.tests)

    def dependents(self, seeds: set[str]) -> set[str]:
        """Return every node that depends on any seed, transitively."""
        seen: set[str] = set()
        stack = list(seeds)
        while stack:
            node = stack.pop()
            for parent in self.reverse.get(node, ()):
                if parent not in seen:
                    seen.add(parent)
                    stack.append(parent)
        return seen

    def tests_depending_on(self, seeds: set[str]) -> set[str]:
        return self.dependents(seeds) & set(self.tests)

    def tests_reading(self, path: str) -> set[str]:
        """Return the tests whose path literals contain this changed path."""
        found: set[str] = set()
        for name, prefixes in self.paths.items():
            if name not in self.tests:
                continue
            for prefix in prefixes:
                if path == prefix or path.startswith(prefix + "/"):
                    found.add(name)
                    break
        return found

    def required_tests(self, changed: list[str] | set[str]) -> set[str]:
        """Return every test module the dependency analysis requires.

        A changed source, helper or tool module contributes its reverse import
        closure. A changed test is selected and is *also* a seed: portable tests
        export helpers other tests import (``test_telecom_verify_transfer``
        reuses ``build_image`` from ``test_telecom_fatdisk``), so a change to one
        test module must bring its importers with it even when no production
        module changed. A changed data path contributes the tests that name it.
        Tests with unresolved dependency shapes are always included.
        """
        required: set[str] = set(CONTRACT_TESTS) & set(self.tests)
        required |= set(self.globals)
        seeds: set[str] = set()
        for path in sorted(set(changed)):
            if path in self.source_by_path:
                seeds.add(self.source_by_path[path])
            elif path in self.tests.values():
                name = self._test_for_path(path)
                required.add(name)
                seeds.add(name)
            else:
                for table in (self.helpers, self.tools, self.fixture_modules):
                    if path in table.values():
                        seeds.add(self._stem_for_path(table, path))
                required |= self.tests_reading(path)
        required |= self.tests_depending_on(seeds)
        return required

    @staticmethod
    def _stem_for_path(table: dict[str, str], path: str) -> str:
        for name, relative in table.items():
            if relative == path:
                return name
        raise KeyError(path)

    def _test_for_path(self, path: str) -> str:
        for name, relative in self.tests.items():
            if relative == path:
                return name
        raise KeyError(path)

    def group_for(self, changed: list[str] | set[str]) -> str | None:
        """Return the one isolated group that contains every changed path."""
        changed = sorted(set(changed))
        matches: list[str] = []
        for group, definition in ISOLATED_GROUPS.items():
            prefixes = definition["sources"]
            closure = self.tests_depending_on(
                {name for name, path in self.source.items()
                 if path.startswith(tuple(prefixes))
                 or path in prefixes}
            )
            owned_tests = {
                self.tests[name] for name in closure if name in self.tests
            }
            owned_helpers = {
                self.helpers[name]
                for name in self.dependents(
                    {name for name, path in self.source.items()
                     if path.startswith(tuple(prefixes))
                     or path in prefixes}
                )
                if name in self.helpers
            }
            inside = all(
                path.startswith(prefixes)
                or path in owned_tests
                or path in owned_helpers
                for path in changed
            )
            if inside:
                matches.append(group)
        return matches[0] if len(matches) == 1 else None

    def inventory(self) -> dict:
        """Return the reproducible, machine-readable dependency inventory."""
        return {
            "schema_version": 2,
            "generator": "tools/ci_test_dependencies.py",
            "contract_tests": list(CONTRACT_TESTS),
            "module_aliases": dict(sorted(self.aliases.items())),
            "unresolved_dependency_tests": list(self.globals),
            "unresolved_markers": list(UNRESOLVED_MARKERS),
            "isolated_groups": {
                group: {
                    "sources": list(definition["sources"]),
                    "rationale": definition["rationale"],
                    "tests": sorted(
                        self.tests_depending_on(
                            {name for name, path in self.source.items()
                             if path.startswith(tuple(definition["sources"]))
                             or path in definition["sources"]}
                        )
                    ),
                }
                for group, definition in ISOLATED_GROUPS.items()
            },
            "source_modules": {
                name: {
                    "path": path,
                    "imports": sorted(self.dependencies.get(name, set())),
                    "path_references": sorted(self.paths.get(name, set())),
                }
                for name, path in sorted(self.source.items())
            },
            "test_modules": {
                name: {
                    "path": path,
                    "imports": sorted(
                        edge for edge in self.dependencies.get(name, set())
                    ),
                    "path_references": sorted(self.paths.get(name, set())),
                    "unresolved": list(self.unresolved.get(name, [])),
                }
                for name, path in sorted(self.tests.items())
            },
            "helper_modules": {
                name: {
                    "path": path,
                    "imports": sorted(self.dependencies.get(name, set())),
                }
                for name, path in sorted(self.helpers.items())
            },
        }


def dotted(module: str) -> str:
    return f"tests.portable.{module}"


def selection_dotted(tests: set[str]) -> list[str]:
    return sorted(dotted(name) for name in tests)


def discover_modules(root: Path | str = Path(".")) -> list[str]:
    """Return the manifest name for every portable test module.

    Discovery itself imports these by bare stem; the manifest records the
    package-qualified spelling and ``tools/run_ci_selection.py`` maps it back.
    """
    return selection_dotted({path.stem for path in _test_files(Path(root))})


def _inventory_command() -> int:
    graph = DependencyGraph(Path("."))
    print(json.dumps(graph.inventory(), indent=2, sort_keys=True))
    return 0


def _groups_command() -> int:
    graph = DependencyGraph(Path("."))
    discovered = len(graph.tests)
    for group, definition in ISOLATED_GROUPS.items():
        closure = graph.tests_depending_on(
            {name for name, path in graph.source.items()
             if path.startswith(tuple(definition["sources"]))
             or path in definition["sources"]}
        )
        print(f"{group}: {len(closure)} of {discovered} tests")
        for name in sorted(closure):
            print(f"  {name}")
    print("unresolved (always selected): " + ", ".join(graph.globals))
    return 0


def _select_command(paths: list[str]) -> int:
    graph = DependencyGraph(Path("."))
    required = graph.required_tests(paths)
    for name in selection_dotted(required):
        print(name)
    return 0


def main(argv: list[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    if arguments == ["inventory"]:
        return _inventory_command()
    if arguments == ["groups"]:
        return _groups_command()
    if arguments and arguments[0] == "select":
        return _select_command(arguments[1:])
    print("Usage: ci_test_dependencies.py inventory|groups|select -- <path>...",
          file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
