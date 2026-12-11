"""CLI tests for validate-cps.py."""

import unittest

from _helpers import CPS_TEXT, ValidatorCase, mutate, run_script


class ValidateCpsTests(ValidatorCase):
    script = "validate-cps.py"
    default_folder = "CPS-XXXX"

    def broken(self, old, new, folder=None):
        return self.check(mutate(CPS_TEXT, old, new), folder)

    # Happy paths

    def test_minimal_valid_cps_passes(self):
        self.assertPasses(self.check(CPS_TEXT))

    def test_assigned_number_in_padded_folder_passes(self):
        self.assertPasses(self.broken('CPS: "?"', "CPS: 16", "CPS-0016"))

    def test_status_variants_pass(self):
        for status in ("Solved", "Inactive", "Inactive (superseded)"):
            with self.subTest(status=status):
                self.assertPasses(self.broken("Status: Open", f"Status: {status}"))

    def test_proposed_solution_to_merged_cip_passes(self):
        url = "https://github.com/cardano-foundation/CIPs/tree/master/CIP-0088"
        text = mutate(CPS_TEXT, "Proposed Solutions: []", f"Proposed Solutions:\n    - CIP-0088: {url}")
        self.assertPasses(self.check(text))

    def test_optional_section_before_copyright_passes(self):
        self.assertPasses(self.broken("## Copyright", "## References\n\nText.\n\n## Copyright"))

    # Header

    def test_header_field_order(self):
        text = mutate(CPS_TEXT, "Title: Minimal Test Problem\nCategory: Tools\n",
                      "Category: Tools\nTitle: Minimal Test Problem\n")
        self.assertFails(self.check(text), "Header fields are not in the correct order")

    def test_extra_header_field(self):
        self.assertFails(self.broken("License:", "Extra: yes\nLicense:"),
                         "Unknown header field(s): 'Extra'")

    def test_missing_header_field(self):
        self.assertFails(self.broken("Proposed Solutions: []\n", ""),
                         "Missing required header field(s): 'Proposed Solutions'")

    def test_bare_question_mark_number(self):
        self.assertFails(self.broken('CPS: "?"', "CPS: ?"), "'CPS' has an unquoted '?' value")

    def test_leading_zeros(self):
        self.assertFails(self.broken('CPS: "?"', "CPS: 0016", "CPS-0016"),
                         "must not have leading zeros")

    def test_number_must_match_folder(self):
        self.assertFails(self.broken('CPS: "?"', "CPS: 16", "CPS-0017"),
                         "does not match the CPS number 16")

    def test_numbered_folder_must_be_padded(self):
        self.assertFails(self.check(CPS_TEXT, "CPS-016"), "is not zero-padded to 4 digits")

    def test_invalid_status(self):
        self.assertFails(self.broken("Status: Open", "Status: Proposed"), "'Status' must be")

    def test_backticks_in_title(self):
        self.assertFails(self.broken("Minimal Test Problem", "Minimal `Test` Problem"),
                         "'Title' must not contain backticks")

    def test_title_over_100_characters(self):
        self.assertFails(self.broken("Minimal Test Problem", "A" * 101),
                         "'Title' must be at most 100 characters")

    def test_invalid_license(self):
        self.assertFails(self.broken("License: CC-BY-4.0", "License: MIT"), "'License' must be one of")

    def test_bad_created_date(self):
        self.assertFails(self.broken("Created: 2026-01-01", "Created: 01/01/2026"),
                         "'Created' must be an ISO 8601 date")

    def test_proposed_solution_merged_with_question_mark(self):
        url = "https://github.com/cardano-foundation/CIPs/tree/master/CIP-0088"
        text = mutate(CPS_TEXT, "Proposed Solutions: []", f"Proposed Solutions:\n    - CIP-0088?: {url}")
        self.assertFails(self.check(text), "Merged document should not have '?' suffix")

    def test_proposed_solution_label_needs_github_url(self):
        text = mutate(CPS_TEXT, "Proposed Solutions: []",
                      "Proposed Solutions:\n    - CIP-0088: https://example.com/cip88")
        self.assertFails(self.check(text), "requires a GitHub CIPs repository URL")

    def test_duplicate_header_key(self):
        self.assertFails(self.broken("Status: Open", "Status: Open\nStatus: Solved"),
                         "Duplicate header key 'Status'")

    def test_crlf_line_endings(self):
        data = CPS_TEXT.replace("\n", "\r\n").encode()
        self.assertFails(self.check(data, binary=True), "Windows line endings (CRLF)")

    # Sections

    def test_missing_h2(self):
        self.assertFails(self.broken("## Goals\n\nText.\n\n", ""), "Missing required sections: Goals")

    def test_extra_h2(self):
        self.assertFails(self.broken("## Copyright", "## Bonus\n\nText.\n\n## Copyright"),
                         "Unknown section: 'Bonus'")

    def test_out_of_order_h2(self):
        text = mutate(CPS_TEXT, "## Problem\n\nText.\n\n", "")
        text = mutate(text, "## Copyright", "## Problem\n\nText.\n\n## Copyright")
        self.assertFails(self.check(text), "Sections are not in the correct order")

    def test_h2_wrong_capitalization(self):
        self.assertFails(self.broken("## Use Cases", "## Use cases"),
                         "Section 'Use cases' has incorrect capitalization")

    def test_h1_in_body(self):
        self.assertFails(self.broken("## Abstract", "# Title\n\n## Abstract"),
                         "H1 headings are not allowed. Found: Title")

    def test_open_questions_is_required(self):
        self.assertFails(self.broken("## Open Questions\n\nText.\n\n", ""),
                         "Missing required sections: Open Questions")

    def test_optional_section_before_required_section(self):
        self.assertFails(self.broken("## Goals", "## References\n\nText.\n\n## Goals"),
                         "Optional section 'References' appears before required section")

    # Category, Authors, lists, placeholders

    def test_invalid_category(self):
        self.assertFails(self.broken("Category: Tools", "Category: Gadgets"), "'Category' must be one of")

    def test_every_category_passes(self):
        for cat in ("Meta", "Wallets", "Tokens", "Metadata", "Tools", "Plutus", "Ledger",
                    "Consensus", "Network", '"?"'):
            with self.subTest(category=cat):
                self.assertPasses(self.broken("Category: Tools", f"Category: {cat}"))

    def test_authors_entry_without_email(self):
        self.assertFails(self.broken("John Doe <john.doe@email.domain>", "John Doe"),
                         "'Authors' entry 1: must be in the form 'Name <email>'")

    def test_authors_must_not_be_empty(self):
        text = mutate(CPS_TEXT, "Authors:\n    - John Doe <john.doe@email.domain>\n", "Authors: []\n")
        self.assertFails(self.check(text), "'Authors' must contain at least 1 entry")

    def test_discussions_must_not_be_empty(self):
        text = mutate(CPS_TEXT, "Discussions:\n    - Original PR: https://github.com/cardano-foundation/CIPs/pull/1\n",
                      "Discussions: []\n")
        self.assertFails(self.check(text), "'Discussions' must contain at least 1 entry")

    def test_label_url_shape_in_discussions(self):
        self.assertFails(self.broken("Discussions:\n", "Discussions:\n    - Forum post\n"),
                         "'Discussions' entry 1: must be in the form 'Label: URL'")

    def test_label_url_shape_in_proposed_solutions(self):
        self.assertFails(self.broken("Proposed Solutions: []", "Proposed Solutions:\n    - CIP-0088"),
                         "'Proposed Solutions' entry 1: must be in the form 'Label: URL'")

    def test_duplicate_author(self):
        dup = "    - John Doe <john.doe@email.domain>\n"
        self.assertFails(self.broken(dup, dup + dup), "'Authors' entry 2 duplicates entry 1")

    def test_duplicate_proposed_solution(self):
        line = "    - CIP-0088?: https://github.com/cardano-foundation/CIPs/pull/5\n"
        self.assertFails(self.broken("Proposed Solutions: []\n", "Proposed Solutions:\n" + line + line),
                         "'Proposed Solutions' entry 2 duplicates entry 1")

    def test_duplicate_discussions_entry(self):
        line = "    - Original PR: https://github.com/cardano-foundation/CIPs/pull/1\n"
        self.assertFails(self.broken(line, line + line), "'Discussions' entry 2 duplicates entry 1")

    def test_old_mac_line_endings(self):
        data = CPS_TEXT.replace("\n", "\r").encode()
        self.assertFails(self.check(data, binary=True), "old Mac line endings (CR)")

    def test_word_placeholders(self):
        for value in ("unassigned", "pending", "TBD", "tbd"):
            with self.subTest(value=value):
                self.assertPasses(self.broken('CPS: "?"', f"CPS: {value}"))

    def test_other_words_are_not_placeholders(self):
        self.assertFails(self.broken('CPS: "?"', "CPS: soon"), "must be a positive integer")

    # License in the Copyright section, read as rendered

    CC = "This CPS is licensed under [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/legalcode)."

    def lic(self, body, header="CC-BY-4.0"):
        text = mutate(CPS_TEXT, self.CC, body)
        return self.check(mutate(text, "License: CC-BY-4.0", f"License: {header}"))

    def test_link_reference_label_is_not_visible_text(self):
        body = ("This CPS is licensed under [Apache-2.0][].\n\n"
                "[CC-BY-4.0]: https://example.com/cc\n[Apache-2.0]: https://example.com/apache")
        self.assertFails(self.lic(body), "must reference the License abbreviation 'CC-BY-4.0'")

    def test_text_after_a_closing_comment_is_visible(self):
        self.assertPasses(self.lic("<!-- note --> This CPS is licensed under CC-BY-4.0."))

    def test_license_must_match_as_a_whole_token(self):
        self.assertFails(self.lic("Licensed under CC-BY-4.0-NC."), "must name an approved license")

    def test_no_license_named_reports_one_copyright_error(self):
        result = self.lic("Nothing here.")
        self.assertFails(result, "must name an approved license")
        self.assertNotIn("must reference the License abbreviation", result.stderr)

    def test_link_definition_styles_of_merged_cps_still_pass(self):
        body = ("This CPS is licensed under [CC-BY-4.0].\n\n"
                "[CIP-0013]:https://github.com/cardano-foundation/CIPs/tree/master/CIP-0013\n\n"
                "[CC-BY-4.0]:https://creativecommons.org/licenses/by/4.0/legalcode")
        self.assertPasses(self.lic(body))

    def test_image_alt_text_does_not_count(self):
        self.assertFails(self.lic("![CC-BY-4.0](badge.svg)"), "must name an approved license")

    def test_license_only_inside_a_comment_fails(self):
        self.assertFails(self.broken(self.CC, f"<!-- {self.CC} -->"),
                         "'Copyright' section must name an approved license")

    def test_license_outside_a_comment_passes_with_a_comment_present(self):
        self.assertPasses(self.broken(self.CC, f"{self.CC}\n\n<!-- Apache-2.0 -->"))

    def test_both_licenses_named_passes(self):
        self.assertPasses(self.broken(self.CC, f"{self.CC}\nIt may also be used under Apache-2.0."))

    def test_no_approved_license_named_fails(self):
        for body in ("No license is named.", "This CPS is licensed under MIT."):
            with self.subTest(body=body):
                self.assertFails(self.broken(self.CC, body), "'Copyright' section must name an approved license")

    def test_header_license_must_be_among_those_named(self):
        result = self.broken(self.CC, "This CPS is licensed under Apache-2.0.")
        self.assertFails(result, "must reference the License abbreviation 'CC-BY-4.0'")
        self.assertNotIn("must name an approved license", result.stderr)

    def test_both_licenses_named_passes_for_either_header_value(self):
        text = mutate(CPS_TEXT, self.CC, f"{self.CC}\nIt may also be used under Apache-2.0.")
        self.assertPasses(self.check(mutate(text, "License: CC-BY-4.0", "License: Apache-2.0")))

    # HTML comments

    def test_headings_inside_single_line_comment_are_ignored(self):
        self.assertPasses(self.broken("## Goals", "<!-- ## Bonus -->\n\n## Goals"))

    def test_headings_inside_multi_line_comment_are_ignored(self):
        comment = "<!--\n## Bonus\n# Title\n-->\n\n"
        self.assertPasses(self.broken("## Goals", comment + "## Goals"))

    def test_heading_with_trailing_comment_is_still_that_heading(self):
        self.assertPasses(self.broken("## Abstract", "## Abstract <!-- note -->"))

    def test_real_heading_after_a_comment_is_still_checked(self):
        comment = "<!--\n## Hidden\n-->\n\n## Bonus\n\nText.\n\n"
        self.assertFails(self.broken("## Goals", comment + "## Goals"),
                         "Unknown section: 'Bonus'")

    def test_real_heading_on_the_line_after_a_closing_marker_is_checked(self):
        self.assertFails(self.broken("## Goals", "<!-- x\n-->\n## Bonus\n\n## Goals"),
                         "Unknown section: 'Bonus'")

    def test_comment_inside_a_code_fence_does_not_hide_later_headings(self):
        fence = "```text\n<!-- not a comment\n```\n\n## Bonus\n\nText.\n\n"
        self.assertFails(self.broken("## Goals", fence + "## Goals"),
                         "Unknown section: 'Bonus'")

    def test_fence_marker_inside_a_comment_does_not_open_a_fence(self):
        text = "<!-- ```text -->\n\n## Bonus\n\nText.\n\n"
        self.assertFails(self.broken("## Goals", text + "## Goals"), "Unknown section: 'Bonus'")

    def test_required_heading_inside_a_comment_does_not_count(self):
        text = self.broken("## Goals", "<!--\n## Goals\n-->")
        self.assertFails(text, "Missing required sections")

    def test_comment_lines_before_a_heading_do_not_break_it(self):
        # Blanking keeps the document shape, so a heading right after a comment still counts.
        text = mutate(CPS_TEXT, "## Abstract", "<!--\n\n\n-->\n## Abstract")
        self.assertPasses(self.check(text))

    def test_optional_section_after_copyright(self):
        text = CPS_TEXT + "\n## References\n\nText.\n"
        self.assertFails(self.check(text), "Optional section 'References' appears after 'Copyright'",
                         "before 'Copyright'")

    def test_inline_comment_markers_in_prose_do_not_hide_sections(self):
        self.assertPasses(self.broken("## Goals\n\nText.", "## Goals\n\nUse `<!--` to open a comment."))

    def test_heading_text_on_a_closing_comment_line_is_hidden(self):
        self.assertPasses(self.broken("## Goals", "<!--\nc\n-->## Bogus\n\n## Goals"))

    def test_marker_not_at_line_start_does_not_comment_out_a_heading(self):
        self.assertFails(self.broken("## Goals\n\nText.", "## Goals\n\n### Sub <!-- note\n\n## Bogus\n\n-->"),
                         "Unknown section: 'Bogus'")

    # CLI behavior

    def test_missing_file(self):
        result = run_script(self.script, str(self.tmp / "CPS-0001" / "README.md"))
        self.assertFails(result, "File not found")

    def test_no_arguments(self):
        result = run_script(self.script)
        self.assertEqual(result.returncode, 1)
        self.assertIn("Usage: validate-cps.py", result.stderr)

    def test_path_outside_cps_folder(self):
        self.assertFails(self.check(CPS_TEXT, "notes"), "does not indicate a CPS document")


if __name__ == "__main__":
    unittest.main()
