"""Direct tests for shared helpers the validator CLIs cannot reach with chosen input."""

import sys
import unittest

from _helpers import SCRIPTS

sys.path.insert(0, str(SCRIPTS))
import validation_common as vc  # noqa: E402


class FenceTests(unittest.TestCase):
    def test_line_count_is_preserved(self):
        text = "a\n```x\nb\n```\nc\n~~~\nd\n~~~\ne"
        out = vc._strip_fenced_code_blocks(text)
        self.assertEqual(len(out.split("\n")), len(text.split("\n")))
        self.assertEqual(out.split("\n")[0], "a")
        self.assertEqual(out.split("\n")[4], "c")
        self.assertEqual(out.split("\n")[8], "e")

    def test_longer_fence_needs_longer_close(self):
        text = "````\n```\n## inside\n````\n## outside"
        self.assertEqual(vc.extract_h2_headers(text), ["outside"])

    def test_unclosed_fence_hides_the_rest(self):
        self.assertEqual(vc.extract_h2_headers("## one\n```\n## two\n"), ["one"])

    def test_inline_triple_backticks_are_not_a_fence(self):
        self.assertEqual(vc.extract_h2_headers("```X``` is inline\n## real"), ["real"])


class CommentTests(unittest.TestCase):
    def test_line_count_is_preserved(self):
        text = "a\n<!-- x\n## b\n-->\nc <!-- y --> d\n## e"
        out = vc._strip_fenced_code_blocks(text).split("\n")
        self.assertEqual(len(out), len(text.split("\n")))
        self.assertEqual(out[5], "## e")

    def test_headings_in_comments_are_ignored(self):
        text = "<!-- ## one -->\n<!--\n## two\n# three\n-->\n## four"
        self.assertEqual(vc.extract_h2_headers(text), ["four"])
        self.assertEqual(vc.extract_h1_headers(text), [])

    def test_whole_closing_line_is_part_of_the_comment(self):
        for text in ("<!-- c -->## Bogus", "<!--\nc\n-->## Bogus", "<!-- c -->\n"):
            with self.subTest(text=text):
                self.assertEqual(vc.extract_h2_headers(text), [])
        self.assertEqual(vc.extract_h1_headers("<!-- c --># Rogue H1"), [])
        self.assertEqual(vc.extract_h2_headers("<!-- a\n--> ## still comment"), [])

    def test_text_after_a_closed_comment_line_can_not_open_a_fence(self):
        self.assertEqual(vc.extract_h2_headers("<!-- c -->```\n## real\n"), ["real"])

    def test_heading_after_a_closed_comment_line_is_checked(self):
        self.assertEqual(vc.extract_h2_headers("<!-- a -->\n## real"), ["real"])

    def test_short_forms_close_at_once(self):
        for opener in ("<!-->", "<!--->"):
            with self.subTest(opener=opener):
                self.assertEqual(vc.extract_h2_headers(f"{opener}\n## Bogus"), ["Bogus"])
                self.assertEqual(vc.extract_h2_headers(f"  {opener}## Hidden"), [])
                self.assertEqual(vc.extract_h2_headers(f"x {opener} y\n## Bogus"), ["Bogus"])

    def test_opener_must_start_the_line(self):
        cases = {
            "Some text <!-- note\n## Rogue\n-->": ["Rogue"],
            "Open with `<!--`.\n\n## Bogus\n\nClose with `-->`.": ["Bogus"],
            "### Sub <!-- note\n\n## Bogus\n\n-->": ["Bogus"],
            "| `<!--` | opens |\n\n## Bogus": ["Bogus"],
            "    <!-- indented code\n## Bogus": ["Bogus"],
            "> <!-- in a quote\n## Bogus": ["Bogus"],
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(vc.extract_h2_headers(text), expected)
        self.assertEqual(vc.extract_h1_headers("Some text <!-- note\n# Rogue H1\n-->"), ["Rogue H1"])

    def test_unclosed_mid_line_marker_is_left_in_place(self):
        self.assertEqual(vc.extract_h2_headers("## Abstract <!-- note"), ["Abstract <!-- note"])

    def test_opener_may_be_indented_up_to_three_spaces(self):
        self.assertEqual(vc.extract_h2_headers("   <!--\n## hidden\n-->\n## shown"), ["shown"])

    def test_fence_info_string_comment_marker_carries_no_state(self):
        self.assertEqual(vc.extract_h2_headers("```html <!-- example\n<p>x</p>\n```\n\n## after"), ["after"])

    def test_unclosed_comment_hides_the_rest(self):
        self.assertEqual(vc.extract_h2_headers("## one\n<!-- never closed\n## two"), ["one"])

    def test_comment_marker_in_fence_is_code(self):
        self.assertEqual(vc.extract_h2_headers("```\n<!--\n```\n## after"), ["after"])


class LicenseTextTests(unittest.TestCase):
    def test_names_license_is_token_based(self):
        yes = ["CC-BY-4.0", "under CC-BY-4.0.", "(CC-BY-4.0)", "`CC-BY-4.0`", "a/CC-BY-4.0"]
        no = ["CC-BY-4.0-NC", "XCC-BY-4.0", "CC-BY-4.0.html", "CC-BY-4.01", "9CC-BY-4.0", "cc-by-4.0"]
        for text in yes:
            with self.subTest(text=text):
                self.assertTrue(vc._names_license(text, "CC-BY-4.0"))
        for text in no:
            with self.subTest(text=text):
                self.assertFalse(vc._names_license(text, "CC-BY-4.0"))

    def test_visible_text_drops_comments_and_unrendered_link_syntax(self):
        lines = ["<!-- a", "b -->kept", "x [t][l] y [u](http://z) w", "", "[l]: http://q"]
        text = vc._visible_text(lines)
        self.assertIn("kept", text)
        self.assertIn("x t y [u] w", text)
        self.assertNotIn("http", text)

    def test_definition_label_cannot_cross_lines(self):
        self.assertIn("CC-BY-4.0", vc._visible_text(["[a", "b]: CC-BY-4.0"]))

    def test_unmatched_brackets_are_scanned_in_linear_time(self):
        import time
        start = time.perf_counter()
        vc._visible_text(["[" * 40000])
        self.assertLess(time.perf_counter() - start, 2.0)

    def test_visible_text_keeps_fenced_code_verbatim(self):
        text = vc._visible_text(["```", "<!-- keep -->", "[a](b)", "```"])
        self.assertEqual(text, "```\n<!-- keep -->\n[a](b)\n```")


class FrontmatterTests(unittest.TestCase):
    def test_unclosed_frontmatter(self):
        fm, _, _, err = vc.parse_frontmatter("---\nA: 1\n")
        self.assertIsNone(fm)
        self.assertIsNone(err)

    def test_bare_question_mark_is_quoted_for_loading(self):
        fm, _, _, _ = vc.parse_frontmatter("---\nCIP: ?\n---\nbody")
        self.assertEqual(fm, {"CIP": "?"})

    def test_duplicate_key_reports_file_line(self):
        _, _, raw, _ = vc.parse_frontmatter("---\nA: 1\nB: 2\nA: 3\n---\n")
        self.assertEqual(vc.find_duplicate_keys(raw), [("A", 4)])


class NumberTests(unittest.TestCase):
    def test_all_zero_string_gets_positive_integer_guidance(self):
        errors = vc.validate_number_field({"CIP": "000"}, "CIP")
        self.assertEqual(len(errors), 1)
        self.assertIn("must be a positive integer", errors[0])

    def test_boolean_is_rejected(self):
        self.assertTrue(vc.validate_number_field({"CIP": True}, "CIP"))

    def test_placeholders_are_case_insensitive(self):
        for value in ("?", "TBD", "tbd", "Pending", "UNASSIGNED"):
            with self.subTest(value=value):
                self.assertEqual(vc.validate_number_field({"CIP": value}, "CIP"), [])


class LabelEntryTests(unittest.TestCase):
    def test_non_cip_label_accepts_any_url(self):
        self.assertEqual(vc.validate_label_entries(["Forum: https://example.com"], "Discussions", ["CIP"]), [])

    def test_cps_label_in_cps_document_is_not_semantically_checked(self):
        # A CPS validates only CIP labels, so a CPS-labelled entry is just a label.
        self.assertEqual(vc.validate_label_entries(["CPS-0001?: https://example.com"], "Discussions", ["CIP"]), [])

    def test_label_url_shape(self):
        errors = vc.validate_label_url_format([42, {"a": "b", "c": "d"}, "no url here"], "Discussions", "x")
        self.assertEqual(len(errors), 3)


if __name__ == "__main__":
    unittest.main()
