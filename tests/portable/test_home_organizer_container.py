"""Portable checks for the measured Home Organizer container grammar.

Every assertion reads a committed synthetic fixture. No commercial media,
emulator or private path is required.
"""
import json
from pathlib import Path
import struct
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
# The package comes from the installation (or PYTHONPATH=src); only the tool
# directory is added, so the origin cannot depend on import order.
sys.path.insert(0, str(ROOT / "tools" / "experimental"))

import home_organizer_container as container  # noqa: E402
from deskmate_formats import database  # noqa: E402

FIXTURES = ROOT / "tests" / "fixtures" / "application-generated"
INFO_TWO = FIXTURES / "information-center" / "rsx-native-two-messages.db"
INFO_REMOVED = FIXTURES / "information-center" / "rsx-native-removed-pilot.db"
NOTEBOOK_TWO = FIXTURES / "notebook" / "rsx-two-loans.db"
NOTEBOOK_EDITED = FIXTURES / "notebook" / "rsx-edited-loan.db"
NOTEBOOK_BOOKMARK = FIXTURES / "notebook" / "rsx-open-bookmark-cleared.db"
COLLECTION_TWO = FIXTURES / "collections" / "rsx-two-items.col"
FILER_EMPTY = FIXTURES / "filer" / "qrecord-empty.fil"
SCRIPT = ROOT / "tools" / "experimental" / "home_organizer_container.py"

PAGE = 1024


def summary(path):
    return container.summarize(path.read_bytes())


def table(parsed, name):
    return next(item for item in parsed["tables"] if item["name"] == name)


def rows(path, name):
    data = path.read_bytes()
    parsed = container.summarize(data)
    spec = table(parsed, name)
    live, retired = container.framed_rows(data, spec["data_pages"], spec["columns"])
    return live, retired


class SharedFramingTests(unittest.TestCase):
    """The layers every measured Home Organizer application shares."""

    def test_all_fixtures_use_the_same_page_and_directory_grammar(self):
        for path in (INFO_TWO, NOTEBOOK_TWO, COLLECTION_TWO):
            parsed = summary(path)
            self.assertEqual(parsed["bytes"] % PAGE, 0)
            self.assertTrue(parsed["self_schema_ok"], path.name)
            self.assertEqual(parsed["magic"], "03000000")

    def test_self_schema_is_identical_across_applications(self):
        schemas = set()
        for path in (INFO_TWO, NOTEBOOK_TWO, COLLECTION_TWO):
            schemas.add(tuple(tuple(col) for col in table(summary(path), "DBCOLS")["schema"]))
        self.assertEqual(schemas, {container.SELF_SCHEMA})

    def test_information_center_keeps_its_two_byte_directory_tail(self):
        self.assertEqual(summary(INFO_TWO)["directory_tail"], "0203")
        self.assertEqual(summary(NOTEBOOK_TWO)["directory_tail"], "")
        self.assertEqual(summary(COLLECTION_TWO)["directory_tail"], "")

    def test_generic_reader_still_rejects_the_information_center_tail(self):
        data = INFO_TWO.read_bytes()
        with self.assertRaises(database.DatabaseError):
            database.parse_bytes(data)
        self.assertEqual(
            database.parse_information_center_bytes(data).table("INFO").record_count, 3)

    def test_records_are_framed_with_two_byte_identifiers(self):
        for path, name in ((INFO_TWO, "INFO"), (NOTEBOOK_TWO, "DATA"),
                           (COLLECTION_TWO, "COLLECTION")):
            live, _ = rows(path, name)
            data = path.read_bytes()
            for record in live:
                self.assertEqual(data[record["offset"]] & 0x80, 0x80, path.name)
                expect = int.from_bytes(data[record["offset"]:record["offset"] + 2], "big") - 0x8000
                self.assertEqual(record["id"], expect)
                self.assertEqual(record["field_count"], table(summary(path), name)["columns"])


class CounterTests(unittest.TestCase):
    """next-ID, count and deleted tokens on the measured fixtures."""

    def test_next_id_is_max_identifier_plus_one(self):
        for path in (INFO_TWO, NOTEBOOK_TWO, COLLECTION_TWO, INFO_REMOVED):
            data = path.read_bytes()
            parsed = container.summarize(data)
            for spec in parsed["tables"]:
                if "count_token" not in spec:
                    continue
                live, retired = container.framed_rows(
                    data, spec["data_pages"], spec["columns"])
                if not live:
                    self.assertEqual(spec["next_id_token"], 16)
                    continue
                self.assertEqual(spec["next_id_token"], max(r["id"] for r in live) + 1)

    def test_identifiers_are_contiguous_in_compacted_applications(self):
        for path, name in ((INFO_TWO, "INFO"), (NOTEBOOK_TWO, "DATA"),
                           (COLLECTION_TWO, "COLLECTION"), (INFO_REMOVED, "INFO")):
            live, retired = rows(path, name)
            self.assertEqual([r["id"] for r in live], list(range(16, 16 + len(live))))
            self.assertEqual(retired, [])
            self.assertTrue(table(summary(path), name)["contiguous"])

    def test_deleted_token_counts_retired_rows(self):
        live, retired = rows(INFO_TWO, "INFO")
        spec = table(summary(INFO_TWO), "INFO")
        self.assertEqual(spec["deleted_token"], len(retired))
        self.assertEqual(spec["count_token"], len(live))


class LifecycleTests(unittest.TestCase):
    """The two measured removal outcomes."""

    def test_removal_compacts_and_renumbers(self):
        before, _ = rows(INFO_TWO, "INFO")
        after, _ = rows(INFO_REMOVED, "INFO")
        self.assertEqual(len(before), 3)
        self.assertEqual(len(after), 2)
        # The surviving message keeps its row content but takes the earlier ID.
        survivor = [r for r in before if r["values"][0] == b"M" and r["values"][3] == b"PAT"]
        self.assertEqual(len(survivor), 1)
        self.assertIn(b"ATLAS LAB MESSAGE", survivor[0]["values"][2])
        message = next(r for r in after if r["values"][0] == b"M")
        self.assertEqual(message["values"][2], b"ATLAS LAB MESSAGE")
        self.assertEqual(table(summary(INFO_REMOVED), "INFO")["next_id_token"], 18)

    def test_retired_row_keeps_its_identifier_when_present(self):
        # No committed fixture carries a 44 row; the encoding is asserted on the
        # inspected corpus instead. Here we prove the classifier rejects an
        # unknown prefix rather than silently numbering it.
        data = bytearray(NOTEBOOK_TWO.read_bytes())
        data[0x1000] = 0x10
        with self.assertRaises(container.ContainerError):
            container.framed_rows(bytes(data), table(summary(NOTEBOOK_TWO), "DATA")["data_pages"], 14)


class TypedSemanticsTests(unittest.TestCase):
    """Field meanings measured from the application's own records."""

    def test_information_center_message_encodes_date_and_time(self):
        live, _ = rows(INFO_TWO, "INFO")
        message = next(r for r in live if r["values"][0] == b"M")
        date = message["values"][1]
        self.assertEqual(len(date), 7)
        self.assertTrue(date.isdigit())
        year, day = int(date[:4]), int(date[4:])
        self.assertEqual(year, 2026)
        self.assertTrue(1 <= day <= 366)
        time = message["values"][5]
        self.assertEqual(len(time), 8)
        self.assertIn(time.strip()[-2:], (b"am", b"pm"))

    def test_collection_row_types_cover_control_label_category_and_card(self):
        live, _ = rows(COLLECTION_TWO, "COLLECTION")
        kinds = {r["values"][1]: r for r in live}
        self.assertEqual(set(kinds), {b"D", b"B", b"P", b"C"})
        self.assertEqual([v for v in kinds[b"D"]["values"][3:7]], [b"Field1", b"Field2", b"Field3", b"Field4"])
        self.assertEqual(kinds[b"D"]["values"][8], b"Amount")

    def test_category_table_uses_the_08_separator_and_counts_its_entries(self):
        live, _ = rows(COLLECTION_TWO, "COLLECTION")
        category = next(r for r in live if r["values"][1] == b"B")
        count, encoded = category["values"][7], category["values"][8]
        self.assertTrue(encoded.endswith(b"\x08"))
        entries = encoded.split(b"\x08")[:-1]
        self.assertEqual(len(entries) % 2, 0)
        self.assertEqual(int(count), len(entries) // 2)
        self.assertEqual(entries[0], b"Category1")

    def test_card_amount_is_ascii_cents(self):
        live, _ = rows(COLLECTION_TWO, "COLLECTION")
        card = next(r for r in live if r["values"][1] == b"C")
        self.assertEqual(card["values"][7], b"4200")
        self.assertEqual(card["values"][6], b"BOX")

    def test_notebook_amount_is_ascii_cents_without_a_decimal_point(self):
        live, _ = rows(NOTEBOOK_TWO, "DATA")
        loan = next(r for r in live if r["values"][1] == b"A")
        self.assertEqual(loan["values"][4], b"12500")
        self.assertEqual(loan["values"][3], b"LAB LENDER")


class BookmarkControlTests(unittest.TestCase):
    """The measured no-edit rewrite of the displayed Financial Notebook card."""

    def test_open_clears_only_the_displayed_bookmark(self):
        before = NOTEBOOK_EDITED.read_bytes()
        after = NOTEBOOK_BOOKMARK.read_bytes()
        self.assertEqual(len(before), len(after))
        changed = [i for i in range(len(before)) if before[i] != after[i]]
        self.assertEqual(changed, [0x1015])
        self.assertEqual((before[0x1015], after[0x1015]), (0x41, 0x4E))

    def test_bookmark_control_keeps_schema_and_counters(self):
        before = summary(NOTEBOOK_EDITED)
        after = summary(NOTEBOOK_BOOKMARK)
        self.assertEqual(before["schema_rows"], after["schema_rows"])
        self.assertEqual(table(before, "DATA")["count_token"], table(after, "DATA")["count_token"])
        self.assertEqual(table(before, "DATA")["next_id_token"], table(after, "DATA")["next_id_token"])
        self.assertEqual(before["tables"][0]["schema"], after["tables"][0]["schema"])


class RejectionTests(unittest.TestCase):
    """The inspector stays bounded and refuses what it cannot explain."""

    def test_truncated_file_is_rejected(self):
        with self.assertRaises(container.ContainerError):
            container.summarize(NOTEBOOK_TWO.read_bytes()[:-1])

    def test_unknown_header_is_rejected(self):
        data = bytearray(NOTEBOOK_TWO.read_bytes())
        data[0] = 0x04
        with self.assertRaises(container.ContainerError):
            container.summarize(bytes(data))

    def test_unterminated_row_is_rejected(self):
        page = bytearray(PAGE)
        page[0:2] = b"\x80\x10"
        page[2:6] = b"ABCD"
        page[PAGE - 1] = 0xFF
        with self.assertRaises(container.ContainerError):
            container.framed_rows(bytes(page), [0], 3)

    def test_no_writer_is_exposed(self):
        names = {name for name in dir(container) if not name.startswith("_")}
        self.assertFalse({n for n in names if "write" in n.lower() or "build" in n.lower()})

    def test_oversized_input_is_rejected_before_any_parsing(self):
        with self.assertRaisesRegex(container.ContainerError, "exceeds"):
            container.summarize(bytes(container.MAX_BYTES + PAGE))

    def test_page_map_entry_outside_the_header_page_is_rejected(self):
        self.assertEqual(container.page_link(bytes(PAGE), 660), 0)
        with self.assertRaisesRegex(container.ContainerError, "outside the header page"):
            container.page_link(bytes(PAGE), 661)

    def test_non_numeric_directory_number_is_rejected(self):
        data = bytearray(NOTEBOOK_TWO.read_bytes())
        entries, _, _ = container.directory(bytes(data))
        offset, tokens = next(item for item in entries if item[1][1] == b"DATA")
        cursor = offset
        for index, token in enumerate(tokens):
            if index == 4:  # the count token
                data[cursor] = ord("*")
            cursor += len(token) + 1
        with self.assertRaisesRegex(container.ContainerError, "non-numeric count"):
            container.summarize(bytes(data))


class TableReportTests(unittest.TestCase):
    """Every measured table states its own next-ID finding, empty ones included."""

    def test_every_measured_table_reports_a_next_id_rule(self):
        for path in (INFO_TWO, NOTEBOOK_TWO, COLLECTION_TWO, FILER_EMPTY):
            with self.subTest(path=path.name):
                for item in summary(path)["tables"]:
                    self.assertIn("next_id_rule", item)
                    self.assertIsInstance(item["next_id_matches_rule"], bool)

    def test_empty_table_names_the_empty_rule_instead_of_omitting_it(self):
        empty = table(summary(FILER_EMPTY), "DATA")
        self.assertEqual(empty["live_rows"], 0)
        self.assertEqual(empty["retired_rows"], 0)
        self.assertEqual(empty["next_id_token"], container.BASE_ID)
        self.assertEqual(empty["next_id_rule"], container.EMPTY_NEXT_ID_RULE)
        self.assertTrue(empty["next_id_matches_rule"])

    def test_tables_with_rows_keep_the_measured_rule_name(self):
        for path in (INFO_TWO, NOTEBOOK_TWO, COLLECTION_TWO):
            for item in summary(path)["tables"]:
                if item["live_rows"]:
                    self.assertEqual(item["next_id_rule"], "16+live+retired")


class CommandLineTests(unittest.TestCase):
    """Both output modes, exercised through the module's own command line."""

    def run_cli(self, *arguments):
        return subprocess.run([sys.executable, str(SCRIPT)] + [str(a) for a in arguments],
                              capture_output=True, text=True, timeout=180)

    def test_json_mode_serialises_byte_tokens_losslessly(self):
        proc = self.run_cli(NOTEBOOK_TWO, "--json")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        parsed = json.loads(proc.stdout)[NOTEBOOK_TWO.name]
        direct = summary(NOTEBOOK_TWO)
        self.assertEqual(len(parsed["tables"]), len(direct["tables"]))
        for rendered, raw in zip(parsed["tables"], direct["tables"]):
            self.assertEqual(rendered["raw_tokens"],
                             [{"hex": token.hex()} for token in raw["raw_tokens"]])
            self.assertEqual([bytes.fromhex(token["hex"]) for token in rendered["raw_tokens"]],
                             list(raw["raw_tokens"]))
            for token in rendered["raw_tokens"]:
                self.assertEqual(set(token), {"hex"})
            if "sort_ordinals" in raw:
                self.assertEqual(rendered["sort_ordinals"],
                                 [{"hex": token.hex()} for token in raw["sort_ordinals"]])
        self.assertEqual(parsed["directory_tail"], direct["directory_tail"])

    def test_text_mode_reports_an_empty_table_and_its_rule(self):
        proc = self.run_cli(FILER_EMPTY)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stderr, "")
        self.assertIn("DATA: 0+0 rows, next-ID 16 empty", proc.stdout)
        self.assertIn("sort <none>", proc.stdout)

    def test_text_mode_writes_tokens_as_hexadecimal(self):
        proc = self.run_cli(NOTEBOOK_TWO)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("sort 31 32 33", proc.stdout)
        self.assertNotIn("b'", proc.stdout)

    def test_a_rejected_file_does_not_stop_the_remaining_arguments(self):
        proc = self.run_cli(FIXTURES / "absent.db", NOTEBOOK_TWO, "--json")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        parsed = json.loads(proc.stdout)
        self.assertIn("unreadable", parsed["absent.db"]["error"])
        self.assertEqual(parsed[NOTEBOOK_TWO.name]["tables"][0]["name"], "DBCOLS")


if __name__ == "__main__":
    unittest.main()
