"""Tests for the reproducible portable-test dependency inventory.

The inventory is what makes a reduced selection defensible, so these tests pin
its conservative direction: an unresolved dependency is always selected, a
literal dynamic load is still an edge, and a format group is only isolated when
every changed path belongs to it.
"""
# SPDX-FileCopyrightText: Copyright (c) 2026 Michael A. Hall
# SPDX-License-Identifier: GPL-3.0-or-later

from pathlib import Path
import sys
import tempfile
import textwrap
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import ci_test_dependencies as dependencies  # noqa: E402

GRAPH = dependencies.DependencyGraph(ROOT)


class InventoryCoverageTests(unittest.TestCase):
    def test_every_portable_test_module_is_a_node(self):
        discovered = {
            path.stem for path in (ROOT / "tests/portable").glob("test*.py")
        }
        self.assertEqual(set(GRAPH.tests), discovered)

    def test_every_contract_test_exists(self):
        for name in dependencies.CONTRACT_TESTS:
            with self.subTest(name=name):
                self.assertIn(name, GRAPH.tests)

    def test_inventory_is_serialisable_and_names_its_limits(self):
        inventory = GRAPH.inventory()
        self.assertEqual(inventory["schema_version"], 1)
        self.assertEqual(inventory["contract_tests"],
                         list(dependencies.CONTRACT_TESTS))
        self.assertTrue(inventory["unresolved_dependency_tests"])
        self.assertIn("calendar", inventory["isolated_groups"])
        self.assertIn("tests", inventory["test_modules"]["test_calendar"]
                      ["path"])

    def test_changed_module_requires_its_importers(self):
        required = GRAPH.required_tests(
            ["src/deskmate_formats/calendar/personal.py"]
        )
        self.assertIn("test_calendar", required)
        self.assertIn("test_calendar_sdk", required)
        self.assertIn("test_repository_audit", required)
        self.assertNotIn("test_telecom_modem", required)

    def test_changed_test_requires_itself(self):
        required = GRAPH.required_tests(["tests/portable/test_worksheet_native.py"])
        self.assertIn("test_worksheet_native", required)

    def test_prose_change_requires_documentation_consumers_only(self):
        required = GRAPH.required_tests(
            ["docs/research/ci-performance-baseline-001-20261129.md"]
        )
        self.assertIn("test_reference_pages", required)
        self.assertIn("test_repository_audit", required)
        self.assertLess(len(required), 40)
        self.assertNotIn("test_telecom_modem", required)

    def test_unresolved_dependency_tests_are_always_required(self):
        required = GRAPH.required_tests(["docs/research/anything.md"])
        for name in GRAPH.globals:
            with self.subTest(name=name):
                self.assertIn(name, required)

    def test_fixture_module_load_is_an_edge(self):
        required = GRAPH.required_tests(["tools/inspect_dosimage.py"])
        self.assertIn("test_dosimage", required)

    def test_path_literals_record_a_dependency(self):
        self.assertIn(
            "test_reference_pages",
            GRAPH.tests_reading("docs/site/page-map.json"),
        )
        self.assertIn(
            "test_repository_audit", GRAPH.required_tests(["LICENSING.md"]),
        )


class GroupIsolationTests(unittest.TestCase):
    def test_group_is_found_for_its_own_source_and_test(self):
        self.assertEqual(
            GRAPH.group_for(["src/deskmate_formats/corkboard.py"]), "corkboard"
        )
        self.assertEqual(
            GRAPH.group_for([
                "src/deskmate_formats/corkboard.py",
                "tests/portable/test_corkboard.py",
            ]),
            "corkboard",
        )

    def test_group_is_refused_for_shared_or_mixed_changes(self):
        for paths in (
            ["src/deskmate_formats/database.py"],
            ["pyproject.toml"],
            ["src/deskmate_formats/corkboard.py", "docs/research/foo.md"],
            ["src/deskmate_formats/corkboard.py", "src/deskmate_formats/draw.py"],
            ["tests/fixtures/application-generated/corkboard/x.cln"],
            ["tools/ci_scope.py"],
        ):
            with self.subTest(paths=paths):
                self.assertIsNone(GRAPH.group_for(paths))

    def test_groups_do_not_overlap(self):
        owners = {}
        for group, definition in dependencies.ISOLATED_GROUPS.items():
            for prefix in definition["sources"]:
                self.assertNotIn(prefix, owners)
                owners[prefix] = group

    def test_group_closure_is_smaller_than_the_suite(self):
        for group, definition in dependencies.ISOLATED_GROUPS.items():
            with self.subTest(group=group):
                closure = GRAPH.tests_depending_on({
                    name for name, path in GRAPH.source.items()
                    if path.startswith(definition["sources"])
                    or path in definition["sources"]
                })
                self.assertTrue(closure)
                self.assertLess(len(closure), len(GRAPH.tests) / 2)


class SyntheticGraphTests(unittest.TestCase):
    def build(self, files):
        directory = tempfile.mkdtemp()
        root = Path(directory)
        for relative, content in files.items():
            path = root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(textwrap.dedent(content), encoding="utf-8")
        return dependencies.DependencyGraph(root)

    def test_computed_dynamic_import_is_unresolved(self):
        graph = self.build({
            "src/deskmate_formats/__init__.py": "",
            "src/deskmate_formats/reader.py": "",
            "tests/portable/test_computed.py": """
                import importlib
                name = "deskmate_formats.reader"
                module = importlib.import_module(name)
            """,
        })
        self.assertIn("test_computed", graph.globals)

    def test_literal_dynamic_import_is_an_edge(self):
        graph = self.build({
            "src/deskmate_formats/__init__.py": "",
            "src/deskmate_formats/reader.py": "",
            "tests/portable/test_literal.py": """
                import importlib
                module = importlib.import_module("deskmate_formats.reader")
            """,
        })
        self.assertEqual(graph.globals, [])
        self.assertIn("test_literal", graph.required_tests(
            ["src/deskmate_formats/reader.py"]
        ))

    def test_relative_imports_resolve_inside_the_package(self):
        graph = self.build({
            "src/deskmate_formats/__init__.py": "",
            "src/deskmate_formats/app/__init__.py": "",
            "src/deskmate_formats/app/codec.py": "",
            "src/deskmate_formats/app/reader.py": """
                from . import codec
            """,
            "tests/portable/test_app.py": """
                from deskmate_formats.app import reader
            """,
        })
        self.assertIn("deskmate_formats.app.codec",
                      graph.dependencies["deskmate_formats.app.reader"])
        self.assertIn("test_app", graph.required_tests(
            ["src/deskmate_formats/app/codec.py"]
        ))

    def test_ordinary_prose_mention_is_not_an_import(self):
        graph = self.build({
            "src/deskmate_formats/__init__.py": "",
            "src/deskmate_formats/reader.py": "",
            "tests/portable/test_prose.py": '''
                """See src/deskmate_formats/reader.py for details."""
            ''',
        })
        self.assertNotIn("deskmate_formats.reader",
                         graph.dependencies["test_prose"])


if __name__ == "__main__":
    unittest.main()
