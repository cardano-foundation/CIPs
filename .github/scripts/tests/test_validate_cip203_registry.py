"""CLI tests for validate-cip203-registry.py.

Registries and payload definitions are built here, so the tests do not depend on the
live CIP-0203/registry.json. Payload definitions are only read from local files.
"""

import copy
import json
import os
import unittest

from _helpers import TempDirCase, run_script

SCRIPT = "validate-cip203-registry.py"

BASE_ENTRIES = [
    {
        "scheme": 0, "id": 30, "name": "Alpha", "status": "active",
        "maintainers": ["alice"], "repository": "https://example.com/alpha",
        "payload_documentation": None, "payload_definition": None,
        "registered": "2026-01-01", "retired": None, "description": "First node",
    },
    {
        "scheme": 0, "id": 31, "name": "Beta", "status": "active",
        "maintainers": ["bob", "carol"], "repository": "https://example.com/beta",
        "payload_documentation": None, "payload_definition": None,
        "registered": "2026-01-02", "retired": None, "description": "Second node",
    },
]


def field(name, type_="integer", bits=(0, 3), **extra):
    return dict(name=name, type=type_, bits=list(bits), **extra)


class RegistryTests(TempDirCase):
    def setUp(self):
        super().setUp()
        self.entries = copy.deepcopy(BASE_ENTRIES)

    def put(self, name, data, raw=False):
        path = self.tmp / name
        text = data if raw else json.dumps(data, indent=2) + "\n"
        path.write_text(text, encoding="utf-8", newline="")
        return str(path)

    def run_with(self, entries, *extra):
        return run_script(SCRIPT, "--registry", self.put("head.json", entries), *extra)

    def base_file(self, entries=None):
        return self.put("base.json", BASE_ENTRIES if entries is None else entries)

    def assertRejected(self, result, *fragments):
        self.assertEqual(result.returncode, 1, result.stderr)
        for fragment in fragments:
            self.assertIn(fragment, result.stderr)

    # Registry rules

    def test_valid_registry_passes(self):
        result = self.run_with(self.entries)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Validation passed", result.stderr)

    def test_duplicate_scheme_and_id(self):
        dup = copy.deepcopy(self.entries[1])
        dup["name"] = "Another Name"
        self.entries.append(dup)
        self.assertRejected(self.run_with(self.entries), "each (scheme, id) pair must be unique")

    def test_duplicate_name(self):
        dup = copy.deepcopy(self.entries[1])
        dup["id"] = 200
        self.entries.append(dup)
        self.assertRejected(self.run_with(self.entries), "one id per implementation")

    def test_duplicate_name_ignores_case_and_spacing(self):
        dup = copy.deepcopy(self.entries[1])
        dup.update(id=200, name="alpha")
        self.entries.append(dup)
        self.assertRejected(self.run_with(self.entries), "one id per implementation")

    def test_reserved_ids(self):
        for ident in (0, 5, 15, 255):
            with self.subTest(id=ident):
                self.entries[0]["id"] = ident
                self.assertRejected(self.run_with(self.entries), f"id {ident} is reserved")

    def test_edge_assignable_ids_pass(self):
        for ident in (16, 254):
            with self.subTest(id=ident):
                self.entries[0]["id"] = ident
                self.assertEqual(self.run_with(self.entries).returncode, 0)

    def test_undefined_scheme(self):
        self.entries[0]["scheme"] = 1
        self.assertRejected(self.run_with(self.entries), "scheme 1 is not defined")

    def test_schema_violation_unknown_status(self):
        self.entries[0]["status"] = "paused"
        self.assertRejected(self.run_with(self.entries), 'entry [0] (scheme 0, id 30, "Alpha"): status:')

    def test_schema_violation_missing_field(self):
        del self.entries[0]["maintainers"]
        self.assertRejected(self.run_with(self.entries), 'entry [0] (scheme 0, id 30, "Alpha")')

    def test_schema_violation_unknown_field(self):
        self.entries[1]["extra"] = 1
        self.assertRejected(self.run_with(self.entries), 'entry [1] (scheme 0, id 31, "Beta")')

    def test_registry_must_be_an_array(self):
        self.assertRejected(run_script(SCRIPT, "--registry", self.put("h.json", {})), "(document root)")

    def test_documentation_without_definition_is_rejected(self):
        self.entries[0]["payload_documentation"] = "https://example.com/docs"
        self.assertRejected(self.run_with(self.entries), "payload_documentation")

    def test_retired_without_date(self):
        self.entries[0]["status"] = "retired"
        self.assertRejected(self.run_with(self.entries), "no retirement date is set")

    def test_active_with_retirement_date(self):
        self.entries[0]["retired"] = "2026-12-01"
        self.assertRejected(self.run_with(self.entries), "an active entry has retired set to null")

    def test_retired_date_before_registered_date(self):
        self.entries[0].update(status="retired", retired="2025-12-31")
        self.assertRejected(self.run_with(self.entries), "is earlier than registered date")

    def test_retired_on_registered_date_passes(self):
        self.entries[0].update(status="retired", retired="2026-01-01")
        self.assertEqual(self.run_with(self.entries).returncode, 0)

    def test_name_with_surrounding_whitespace(self):
        self.entries[0]["name"] = " Alpha"
        self.assertRejected(self.run_with(self.entries), "name has leading or trailing whitespace")

    def test_description_with_surrounding_whitespace(self):
        self.entries[0]["description"] = "First node "
        self.assertRejected(self.run_with(self.entries), "description has leading or trailing whitespace")

    def test_blank_name_and_description(self):
        self.entries[0]["name"] = "  "
        self.entries[1]["description"] = ""
        self.assertRejected(self.run_with(self.entries), "name must not be empty", "description must not be empty")

    def test_float_id_and_scheme(self):
        text = json.dumps(self.entries, indent=2).replace('"id": 30', '"id": 30.0').replace(
            '"scheme": 0,\n    "id": 31', '"scheme": 0.0,\n    "id": 31')
        result = run_script(SCRIPT, "--registry", self.put("h.json", text, raw=True))
        self.assertRejected(result, "id must be written as a whole number", "scheme must be written as a whole number")

    def test_string_id_is_a_schema_error(self):
        self.entries[0]["id"] = "30"
        self.assertRejected(self.run_with(self.entries), "entry [0]", "id:")

    def test_line_endings(self):
        lf = json.dumps(self.entries, indent=2) + "\n"
        cases = {"CRLF": (lf.replace("\n", "\r\n"), 1), "lone CR": (lf.replace("\n", "\r"), 1), "LF": (lf, 0)}
        for name, (text, code) in cases.items():
            with self.subTest(endings=name):
                result = run_script(SCRIPT, "--registry", self.put("h.json", text, raw=True))
                self.assertEqual(result.returncode, code, result.stderr)
                if code:
                    self.assertIn("file must use LF line endings", result.stderr)

    def test_line_ending_rule_applies_only_to_the_registry_file(self):
        crlf = json.dumps(self.entries, indent=2).replace("\n", "\r\n") + "\r\n"
        base = self.put("base.json", crlf, raw=True)
        result = self.run_with(self.entries, "--base", base)
        self.assertEqual(result.returncode, 0, result.stderr)
        doc = json.dumps({"definition_format": 0, "fields": [field("a")]}, indent=2).replace("\n", "\r\n")
        result = run_script(SCRIPT, "--payload-definition", self.put("pd.json", doc, raw=True))
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_invalid_json(self):
        result = run_script(SCRIPT, "--registry", self.put("broken.json", "[ {", raw=True))
        self.assertRejected(result, "invalid JSON")

    def test_duplicate_json_key(self):
        result = run_script(SCRIPT, "--registry", self.put("dup.json", '[{"id": 1, "id": 2}]\n', raw=True))
        self.assertRejected(result, 'duplicate key "id"')

    def test_nan_is_rejected(self):
        result = run_script(SCRIPT, "--registry", self.put("nan.json", '[{"id": NaN}]\n', raw=True))
        self.assertRejected(result, "NaN is not valid JSON")

    def test_missing_registry_file(self):
        result = run_script(SCRIPT, "--registry", str(self.tmp / "absent.json"))
        self.assertRejected(result, "cannot read file")

    # Comparison with a base registry

    def test_base_with_changed_id_reports_removed_entry(self):
        head = copy.deepcopy(self.entries)
        head[0]["id"] = 250
        self.assertRejected(self.run_with(head, "--base", self.base_file()), "was removed")

    def test_base_with_removed_entry(self):
        result = self.run_with(self.entries[1:], "--base", self.base_file())
        self.assertRejected(result, "registry entries are never deleted")

    def test_base_retired_entry_cannot_be_reactivated(self):
        base = copy.deepcopy(self.entries)
        base[0].update(status="retired", retired="2026-12-01")
        result = self.run_with(self.entries, "--base", self.base_file(base))
        self.assertRejected(result, "a retired identifier is never reassigned")

    def test_base_identical_passes(self):
        result = self.run_with(self.entries, "--base", self.base_file())
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_base_added_entry_is_noted(self):
        new = copy.deepcopy(self.entries[0])
        new.update(id=201, name="Brand New Node")
        result = self.run_with(self.entries + [new], "--base", self.base_file())
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("added: entry", result.stdout)

    def test_base_changed_entry_is_noted(self):
        head = copy.deepcopy(self.entries)
        head[0]["description"] = "Changed text"
        result = self.run_with(head, "--base", self.base_file())
        self.assertIn("changed: entry [0]", result.stdout)
        self.assertIn("description", result.stdout)

    def test_base_that_is_not_a_list_is_skipped_with_a_warning(self):
        result = self.run_with(self.entries, "--base", self.put("base.json", {"not": "a list"}))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("the base registry is not a JSON array", result.stderr)

    def test_unlisted_author_changing_entry_only_warns(self):
        head = copy.deepcopy(self.entries)
        head[0]["description"] = "Changed text"
        result = self.run_with(head, "--base", self.base_file(), "--author", "stranger")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("not one of its listed maintainers", result.stderr)

    def test_listed_maintainer_changing_entry_does_not_warn(self):
        head = copy.deepcopy(self.entries)
        head[0]["description"] = "Changed text"
        result = self.run_with(head, "--base", self.base_file(), "--author", "ALICE")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("listed maintainers", result.stderr)

    # CI annotations

    def test_github_actions_annotations(self):
        self.entries[0]["id"] = 5
        env = dict(os.environ, GITHUB_ACTIONS="true")
        result = run_script(SCRIPT, "--registry", self.put("h.json", self.entries), env=env)
        self.assertEqual(result.returncode, 1)
        self.assertIn("::error file=", result.stdout)
        self.assertIn("title=CIP-0203 registry::", result.stdout)
        self.assertNotIn("ERROR:", result.stderr)


class PayloadDefinitionTests(TempDirCase):
    def check(self, doc, raw=False):
        path = self.tmp / "payload.json"
        path.write_text(doc if raw else json.dumps(doc), encoding="utf-8")
        return run_script(SCRIPT, "--payload-definition", str(path))

    def assertRejected(self, result, *fragments):
        self.assertEqual(result.returncode, 1, result.stderr)
        for fragment in fragments:
            self.assertIn(fragment, result.stderr)

    def fields_doc(self, *fields):
        return {"definition_format": 0, "fields": list(fields)}

    def test_valid_fields_document_passes(self):
        doc = self.fields_doc(
            field("release", bits=(0, 7)),
            field("ready", "boolean", bits=(8, 8)),
            field("mode", "enum", bits=(9, 10), values={"0": "off", "3": "on"}),
        )
        result = self.check(doc)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Validation passed for 1 payload definition(s)", result.stderr)

    def test_valid_layout_version_document_passes(self):
        doc = {"definition_format": 0, "layout_version": {
            "bits": [20, 21],
            "layouts": {"0": {"fields": [field("a", bits=(0, 3))]}, "1": {"fields": [field("b", bits=(0, 7))]}},
        }}
        self.assertEqual(self.check(doc).returncode, 0)

    def test_not_an_object(self):
        self.assertRejected(self.check([1]), "a payload definition must be a JSON object")

    def test_missing_definition_format(self):
        self.assertRejected(self.check({"fields": []}), "definition_format is required and must be an integer")

    def test_unknown_definition_format(self):
        self.assertRejected(self.check({"definition_format": 99}), "definition_format 99 has no schema")

    def test_fields_and_layout_version_together(self):
        doc = self.fields_doc(field("a"))
        doc["layout_version"] = {"bits": [20, 21], "layouts": {"0": {"fields": [field("a")]}}}
        self.assertRejected(self.check(doc), 'must contain exactly one of "fields" or "layout_version"')

    def test_neither_fields_nor_layout_version(self):
        self.assertRejected(self.check({"definition_format": 0}),
                            'must contain exactly one of "fields" or "layout_version"')

    def test_bit_out_of_payload_range(self):
        self.assertRejected(self.check(self.fields_doc(field("a", bits=(0, 22)))), "fields[0].bits")

    def test_reversed_bits(self):
        self.assertRejected(self.check(self.fields_doc(field("a", bits=(5, 3)))),
                            'fields[0] ("a"): bits [5, 3]: the first value must not exceed the second')

    def test_boolean_must_read_one_bit(self):
        self.assertRejected(self.check(self.fields_doc(field("a", "boolean", bits=(2, 3)))),
                            "a boolean field reads exactly one bit")

    def test_enum_value_must_fit_bit_range(self):
        doc = self.fields_doc(field("m", "enum", bits=(0, 1), values={"4": "too big"}))
        self.assertRejected(self.check(doc), "enum value 4 does not fit in the 2-bit range")

    def test_overlapping_fields(self):
        doc = self.fields_doc(field("a", bits=(0, 4)), field("b", bits=(4, 7)))
        self.assertRejected(self.check(doc), "overlap")

    def test_adjacent_fields_pass(self):
        doc = self.fields_doc(field("a", bits=(0, 3)), field("b", bits=(4, 7)))
        self.assertEqual(self.check(doc).returncode, 0)

    def test_duplicate_field_names(self):
        doc = self.fields_doc(field("a", bits=(0, 1)), field("a", bits=(2, 3)))
        self.assertRejected(self.check(doc), "field names within a layout must be unique")

    def test_reserved_field_name_is_rejected_by_schema(self):
        self.assertRejected(self.check(self.fields_doc(field("id"))), 'fields[0].name')

    def test_reserved_name_differing_in_case_only_warns(self):
        result = self.check(self.fields_doc(field("Id")))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('collides with the reserved name "id"', result.stderr)

    def test_layout_version_bits_reversed(self):
        doc = {"definition_format": 0, "layout_version": {
            "bits": [21, 20], "layouts": {"0": {"fields": [field("a", bits=(0, 3))]}}}}
        self.assertRejected(self.check(doc), "layout_version.bits [21, 20]: the first value must not exceed")

    def test_layout_key_must_fit_version_bits(self):
        doc = {"definition_format": 0, "layout_version": {
            "bits": [21, 21], "layouts": {"2": {"fields": [field("a", bits=(0, 3))]}}}}
        self.assertRejected(self.check(doc), "layout key 2 does not fit in the 1-bit layout_version range")

    def test_field_must_not_overlap_layout_version_bits(self):
        doc = {"definition_format": 0, "layout_version": {
            "bits": [20, 21], "layouts": {"0": {"fields": [field("a", bits=(19, 20))]}}}}
        self.assertRejected(self.check(doc), "overlap the layout_version bits")

    def test_invalid_json_file(self):
        self.assertRejected(self.check("{", raw=True), "invalid JSON")

    def test_missing_file(self):
        result = run_script(SCRIPT, "--payload-definition", str(self.tmp / "none.json"))
        self.assertRejected(result, "cannot read file")

    def test_url_scheme_other_than_http_only_warns(self):
        result = run_script(SCRIPT, "--payload-definition", "ipfs://example")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("cannot fetch ipfs:// URLs", result.stderr)


if __name__ == "__main__":
    unittest.main()
