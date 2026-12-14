"""CLI tests for validate-cip.py."""

import unittest

from _helpers import CIP_TEXT, ValidatorCase, mutate, run_script


class ValidateCipTests(ValidatorCase):
    script = "validate-cip.py"
    default_folder = "CIP-XXXX"

    def broken(self, old, new, folder=None):
        return self.check(mutate(CIP_TEXT, old, new), folder)

    # Happy paths

    def test_minimal_valid_cip_passes(self):
        self.assertPasses(self.check(CIP_TEXT))

    def test_unassigned_number_with_pr_link_passes(self):
        text = mutate(CIP_TEXT, "pull/1\n", "pull/1234\n")
        self.assertPasses(self.check(text, "CIP-????"))

    def test_word_placeholder_passes(self):
        self.assertPasses(self.broken('CIP: "?"', "CIP: TBD"))

    def test_assigned_number_in_padded_folder_passes(self):
        self.assertPasses(self.broken('CIP: "?"', "CIP: 88", "CIP-0088"))

    def test_five_digit_number_has_no_padding(self):
        self.assertPasses(self.broken('CIP: "?"', "CIP: 10001", "CIP-10001"))

    def test_optional_solution_to_in_place_passes(self):
        url = "https://github.com/cardano-foundation/CIPs/pull/9"
        text = mutate(CIP_TEXT, "Created:", f"Solution To:\n    - CPS-0016?: {url}\nCreated:")
        self.assertPasses(self.check(text))

    def test_inactive_status_with_reason_passes(self):
        self.assertPasses(self.broken("Status: Proposed", "Status: Inactive (superseded)"))

    def test_optional_section_before_copyright_passes(self):
        self.assertPasses(self.broken("## Copyright", "## References\n\nText.\n\n## Copyright"))

    # Header

    def test_header_field_order(self):
        text = mutate(CIP_TEXT, "Title: Minimal Test Proposal\nCategory: Tools\n",
                      "Category: Tools\nTitle: Minimal Test Proposal\n")
        self.assertFails(self.check(text), "Header fields are not in the correct order")

    def test_solution_to_out_of_position(self):
        url = "https://github.com/cardano-foundation/CIPs/pull/9"
        text = mutate(CIP_TEXT, "License:", f"Solution To:\n    - CPS-0016?: {url}\nLicense:")
        self.assertFails(self.check(text), "Header fields are not in the correct order")

    def test_extra_header_field(self):
        self.assertFails(self.broken("License:", "Extra: yes\nLicense:"),
                         "Unknown header field(s): 'Extra'")

    def test_missing_header_field(self):
        self.assertFails(self.broken("Implementors: []\n", ""),
                         "Missing required header field(s): 'Implementors'")

    def test_bare_question_mark_number(self):
        self.assertFails(self.broken('CIP: "?"', "CIP: ?"),
                         "'CIP' has an unquoted '?' value")

    def test_bare_question_mark_title(self):
        self.assertFails(self.broken("Title: Minimal Test Proposal", "Title: ?"),
                         "'Title' has an unquoted '?' value")

    def test_double_question_mark_number(self):
        self.assertFails(self.broken('CIP: "?"', 'CIP: "??"'), "must be a positive integer")

    def test_leading_zeros_unquoted(self):
        # YAML reads 0010 as the integer 8, so only the raw-line check can see the zeros.
        result = self.broken('CIP: "?"', "CIP: 0010", "CIP-0008")
        self.assertFails(result, "must not have leading zeros")
        self.assertEqual(result.stderr.count("\n  - "), 1, result.stderr)

    def test_leading_zeros_quoted(self):
        self.assertFails(self.broken('CIP: "?"', 'CIP: "0088"', "CIP-0088"),
                         "must not have leading zeros")

    def test_zero_number(self):
        self.assertFails(self.broken('CIP: "?"', "CIP: 0"), "must be a positive integer")

    def test_number_must_match_folder(self):
        self.assertFails(self.broken('CIP: "?"', "CIP: 88", "CIP-0089"),
                         "does not match the CIP number 88")

    def test_numbered_folder_must_be_padded(self):
        self.assertFails(self.broken('CIP: "?"', "CIP: 32", "CIP-032"),
                         "is not zero-padded to 4 digits")

    def test_unassigned_number_still_needs_padded_folder(self):
        self.assertFails(self.check(CIP_TEXT, "CIP-032"), "is not zero-padded to 4 digits")

    def test_discussions_without_upstream_pr(self):
        text = CIP_TEXT.replace("https://github.com/cardano-foundation/CIPs/pull/1",
                                "https://example.com/forum/1")
        self.assertFails(self.check(text), "'Discussions' must include at least one pull request link")

    def test_discussions_pr_in_wrong_repository(self):
        text = CIP_TEXT.replace("cardano-foundation/CIPs/pull/1", "someone/else/pull/1")
        self.assertFails(self.check(text), "'Discussions' must include at least one pull request link")

    def test_merged_label_with_question_mark(self):
        url = "https://github.com/cardano-foundation/CIPs/tree/master/CIP-0030"
        text = mutate(CIP_TEXT, "Discussions:\n", f"Discussions:\n    - CIP-0030?: {url}\n")
        self.assertFails(self.check(text), "Merged document should not have '?' suffix")

    def test_invalid_status(self):
        self.assertFails(self.broken("Status: Proposed", "Status: Draft"), "'Status' must be")

    def test_inactive_status_needs_reason(self):
        self.assertFails(self.broken("Status: Proposed", "Status: Inactive"), "'Status' must be")

    def test_invalid_category(self):
        self.assertFails(self.broken("Category: Tools", "Category: Gadgets"), "'Category' must be one of")

    def test_title_over_100_characters(self):
        self.assertFails(self.broken("Minimal Test Proposal", "A" * 101),
                         "'Title' must be at most 100 characters")

    def test_authors_entry_without_email(self):
        self.assertFails(self.broken("John Doe <john.doe@email.domain>", "John Doe"),
                         "must be in the form 'Name <email>'")

    def test_bad_created_date(self):
        self.assertFails(self.broken("Created: 2026-01-01", "Created: 01/01/2026"),
                         "'Created' must be an ISO 8601 date")

    def test_impossible_created_date(self):
        self.assertFails(self.broken("Created: 2026-01-01", "Created: 2026-13-01"),
                         "Could not parse the YAML frontmatter")

    def test_invalid_license(self):
        self.assertFails(self.broken("License: CC-BY-4.0", "License: MIT"), "'License' must be one of")

    def test_license_near_miss_gets_a_hint(self):
        self.assertFails(self.broken("License: CC-BY-4.0", "License: cc-by-4.0"),
                         "did you mean 'CC-BY-4.0'?")

    def test_duplicate_header_key(self):
        self.assertFails(self.broken("Status: Proposed", "Status: Proposed\nStatus: Active"),
                         "Duplicate header key 'Status'")

    def test_duplicate_author_entry(self):
        dup = "    - John Doe <john.doe@email.domain>\n"
        self.assertFails(self.broken(dup, dup + dup), "duplicates entry 1")

    def test_missing_frontmatter(self):
        body = CIP_TEXT.split("---\n", 2)[2]
        self.assertFails(self.check(body), "Missing or invalid YAML frontmatter")

    def test_trailing_whitespace_on_header_line(self):
        self.assertFails(self.broken("License: CC-BY-4.0\n", "License: CC-BY-4.0  \n"),
                         "Header line has trailing whitespace")

    def test_crlf_line_endings(self):
        data = CIP_TEXT.replace("\n", "\r\n").encode()
        self.assertFails(self.check(data, binary=True), "Windows line endings (CRLF)")

    def test_old_mac_line_endings(self):
        data = CIP_TEXT.replace("\n", "\r").encode()
        self.assertFails(self.check(data, binary=True), "old Mac line endings (CR)")

    # Sections

    def test_missing_h2(self):
        self.assertFails(self.broken("## Specification\n\nText.\n\n", ""),
                         "Missing required sections: Specification")

    def test_extra_h2(self):
        self.assertFails(self.broken("## Copyright", "## Bonus\n\nText.\n\n## Copyright"),
                         "Unknown section: 'Bonus'")

    def test_out_of_order_h2(self):
        text = mutate(CIP_TEXT, "## Abstract\n\nText.\n\n", "")
        text = mutate(text, "## Copyright", "## Abstract\n\nText.\n\n## Copyright")
        self.assertFails(self.check(text), "Sections are not in the correct order")

    def test_h2_wrong_capitalization(self):
        self.assertFails(self.broken("## Abstract", "## abstract"),
                         "Section 'abstract' has incorrect capitalization")

    def test_h1_in_body(self):
        self.assertFails(self.broken("## Abstract", "# Title\n\n## Abstract"),
                         "H1 headings are not allowed. Found: Title")

    def test_h1_inside_code_fence_is_ignored(self):
        text = mutate(CIP_TEXT, "## Abstract\n\nText.",
                      "## Abstract\n\n```text\n# not a heading\n## Not a section\n```")
        self.assertPasses(self.check(text))

    def test_open_questions_as_h2(self):
        self.assertFails(self.broken("## Copyright", "## Open Questions\n\nText.\n\n## Copyright"),
                         "'Open Questions' is not a valid CIP section")

    def test_optional_section_after_copyright(self):
        text = CIP_TEXT + "\n## References\n\nText.\n"
        self.assertFails(self.check(text), "appears after 'Copyright'")

    def test_optional_section_before_path_to_active(self):
        text = mutate(CIP_TEXT, "## Path to Active", "## References\n\nText.\n\n## Path to Active")
        self.assertFails(self.check(text), "Optional section 'References' appears before required section")

    def test_path_to_active_missing_subsection(self):
        text = mutate(CIP_TEXT, "### Implementation Plan\n\nText.\n\n", "")
        self.assertFails(self.check(text), "missing required subsections: Implementation Plan")

    def test_copyright_must_name_license(self):
        self.assertFails(self.broken("This CIP is licensed under [CC-BY-4.0]", "This CIP is licensed under [Apache-2.0]"),
                         "'Copyright' section must reference the License abbreviation 'CC-BY-4.0'")

    def test_license_named_outside_copyright_does_not_count(self):
        text = mutate(CIP_TEXT, "## Abstract\n\nText.", "## Abstract\n\nCC-BY-4.0")
        text = mutate(text, "This CIP is licensed under [CC-BY-4.0]", "No license named")
        result = self.check(text)
        self.assertFails(result, "'Copyright' section must name an approved license")
        self.assertNotIn("must reference the License", result.stderr)

    # Solution To against the filesystem

    def test_solution_to_candidate_for_existing_folder(self):
        url = "https://github.com/cardano-foundation/CIPs/pull/9"
        text = mutate(CIP_TEXT, "Created:", f"Solution To:\n    - CPS-0016?: {url}\nCreated:")
        path = self.write("CIP-XXXX", text)
        (self.tmp / "CPS-0016").mkdir()
        result = run_script(self.script, str(path))
        self.assertFails(result, "indicates a candidate but CPS-0016 folder exists")

    # Implementors

    def test_implementors_accepts_na_and_contact_lists(self):
        for value in ("Implementors: N/A",
                      "Implementors:\n    - Project Catalyst <https://projectcatalyst.io/>",
                      "Implementors:\n    - Jane Roe <jane@example.com>"):
            with self.subTest(value=value):
                self.assertPasses(self.broken("Implementors: []", value))

    def test_implementors_other_string(self):
        self.assertFails(self.broken("Implementors: []", "Implementors: nobody"),
                         "'Implementors' must be 'N/A'")

    def test_implementors_entry_without_contact(self):
        self.assertFails(self.broken("Implementors: []", "Implementors:\n    - Jane Roe"),
                         "'Implementors' entry 1: must be in the form 'Name <email-or-URI>'")

    def test_implementors_wrong_type(self):
        self.assertFails(self.broken("Implementors: []", "Implementors: 5"),
                         "'Implementors' does not match any accepted form")

    def test_duplicate_implementor_entry(self):
        entry = "    - Jane Roe <jane@example.com>\n"
        self.assertFails(self.broken("Implementors: []\n", "Implementors:\n" + entry + entry),
                         "'Implementors' entry 2 duplicates entry 1")

    # Solution To

    SOL = "https://github.com/cardano-foundation/CIPs"

    def solution(self, entries, folder=None):
        return self.check(mutate(CIP_TEXT, "Created:", f"Solution To:\n{entries}\nCreated:"), folder)

    def test_solution_to_merged_forms_pass(self):
        entries = (f"    - CPS-0016: {self.SOL}/tree/master/CPS-0016\n"
                   f"    - CPS-0017 | A Title: {self.SOL}/blob/master/CPS-0017\n"
                   f"    - CPS-0018?: {self.SOL}/pull/5\n"
                   f"    - CPS-0019: {self.SOL}/pull/6")
        self.assertPasses(self.solution(entries))

    def test_solution_to_dict_form_passes(self):
        text = mutate(CIP_TEXT, "Created:",
                      f"Solution To:\n    - {{CPS-0016: {self.SOL}/tree/master/CPS-0016}}\nCreated:")
        self.assertPasses(self.check(text))

    def test_solution_to_label_shape(self):
        self.assertFails(self.solution(f"    - Problem: {self.SOL}/pull/5"),
                         "label must be 'CPS-NNNN'")

    def test_solution_to_cip_label_is_not_a_cps(self):
        self.assertFails(self.solution(f"    - CIP-0016: {self.SOL}/pull/5"),
                         "label must be 'CPS-NNNN'")

    def test_solution_to_needs_label_and_url(self):
        self.assertFails(self.solution("    - CPS-0016"), "must be in the form 'CPS-NNNN[?] [| optional title]: URL'")

    def test_solution_to_number_needs_four_digits(self):
        self.assertFails(self.solution(f"    - CPS-16: {self.SOL}/pull/5"),
                         "zero-padded to at least 4 digits")

    def test_solution_to_number_must_be_positive(self):
        self.assertFails(self.solution(f"    - CPS-0000: {self.SOL}/pull/5"),
                         "refer to a positive number")

    def test_solution_to_url_must_be_github_cips(self):
        self.assertFails(self.solution("    - CPS-0016: https://example.com/CPS-0016"),
                         "URL must be a GitHub CIPs repository link")

    def test_solution_to_url_in_other_repository(self):
        self.assertFails(self.solution("    - CPS-0016: https://github.com/other/repo/pull/5"),
                         "URL must be a GitHub CIPs repository link")

    def test_solution_to_candidate_requires_pr_url(self):
        self.assertFails(self.solution(f"    - CPS-0016?: {self.SOL}/tree/master/CPS-0016"),
                         "indicates a candidate (in PR), so URL must be a pull-request URL")

    def test_solution_to_label_must_match_url_referent(self):
        self.assertFails(self.solution(f"    - CPS-0016: {self.SOL}/tree/master/CPS-0017"),
                         "does not match URL referent 'CPS-0017'")

    def test_solution_to_must_not_be_empty(self):
        text = mutate(CIP_TEXT, "Created:", "Solution To: []\nCreated:")
        self.assertFails(self.check(text), "'Solution To' must contain at least 1 entry")

    def test_duplicate_solution_to_entry(self):
        entry = f"    - CPS-0016: {self.SOL}/pull/5\n"
        self.assertFails(self.solution(entry + entry.rstrip("\n")), "'Solution To' entry 2 duplicates entry 1")

    # Discussions

    PR = "https://github.com/cardano-foundation/CIPs/pull/1"

    def test_discussions_entry_needs_label_and_url(self):
        self.assertFails(self.broken(f"Discussions:\n", "Discussions:\n    - Forum post\n"),
                         "'Discussions' entry 1: must be in the form 'Label: URL'")

    def test_discussions_entry_url_must_be_http(self):
        self.assertFails(self.broken(f"Discussions:\n", "Discussions:\n    - Forum: not-a-url\n"),
                         "'Discussions' entry 1: must be in the form 'Label: URL'")

    def test_discussions_must_not_be_empty(self):
        text = mutate(CIP_TEXT, f"Discussions:\n    - Original PR: {self.PR}\n", "Discussions: []\n")
        self.assertFails(self.check(text), "'Discussions' must contain at least 1 entry")

    def test_discussions_cps_labels_are_accepted(self):
        for label in ("CPS-0016?", "CPS-0016"):
            url = f"{self.PR.rsplit('/', 2)[0]}/pull/9" if label.endswith("?") else \
                "https://github.com/cardano-foundation/CIPs/tree/master/CPS-0016"
            with self.subTest(label=label):
                self.assertPasses(self.broken("Discussions:\n", f"Discussions:\n    - {label}: {url}\n"))

    def test_discussions_cps_label_needs_github_url(self):
        self.assertFails(self.broken("Discussions:\n", "Discussions:\n    - CPS-0016: https://example.com/x\n"),
                         "label 'CPS-0016' requires a GitHub CIPs repository URL")

    def test_discussions_cip_label_needs_github_url(self):
        self.assertFails(self.broken("Discussions:\n", "Discussions:\n    - CIP-0030: https://example.com/x\n"),
                         "label 'CIP-0030' requires a GitHub CIPs repository URL")

    def test_duplicate_key_inside_a_discussions_entry(self):
        text = mutate(CIP_TEXT, f"    - Original PR: {self.PR}\n",
                      f"    - Original PR: {self.PR}\n      Original PR: {self.PR}2\n")
        self.assertFails(self.check(text), "Duplicate header key 'Original PR'")

    def test_duplicate_discussions_entry(self):
        line = f"    - Original PR: {self.PR}\n"
        self.assertFails(self.broken(line, line + line), "'Discussions' entry 2 duplicates entry 1")

    # Authors, Title and Created

    def test_authors_must_not_be_empty(self):
        text = mutate(CIP_TEXT, "Authors:\n    - John Doe <john.doe@email.domain>\n", "Authors: []\n")
        self.assertFails(self.check(text), "'Authors' must contain at least 1 entry")

    def test_empty_title(self):
        self.assertFails(self.broken("Title: Minimal Test Proposal", "Title: ''"), "'Title' must not be empty")

    def test_title_of_exactly_100_characters_passes(self):
        self.assertPasses(self.broken("Minimal Test Proposal", "A" * 100))

    def test_created_shapes_are_rejected(self):
        for value in ("2026-1-1", "01-01-2026", "2026/01/01", "2026-01-01T10:00:00", "tomorrow", "20260101"):
            with self.subTest(created=value):
                self.assertFails(self.broken("Created: 2026-01-01", f"Created: {value}"),
                                 "'Created' must be an ISO 8601 date")

    # License in the Copyright section, read as rendered

    CC = "This CIP is licensed under [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/legalcode)."

    def lic(self, body, header="CC-BY-4.0"):
        text = mutate(CIP_TEXT, self.CC, body)
        return self.check(mutate(text, "License: CC-BY-4.0", f"License: {header}"))

    DEFS = "[CC-BY-4.0]: https://example.com/cc\n[Apache-2.0]: https://example.com/apache"

    def test_link_reference_label_is_not_visible_text(self):
        # Visible text says Apache-2.0; the unused CC-BY-4.0 definition must not rescue the header.
        result = self.lic(f"This CIP is licensed under [Apache-2.0][].\n\n{self.DEFS}")
        self.assertFails(result, "must reference the License abbreviation 'CC-BY-4.0'")

    def test_link_reference_with_explicit_label_keeps_link_text_only(self):
        result = self.lic(f"This CIP is licensed under [Apache-2.0][CC-BY-4.0].\n\n{self.DEFS}")
        self.assertFails(result, "must reference the License abbreviation 'CC-BY-4.0'")
        self.assertPasses(self.lic(f"This CIP is licensed under [CC-BY-4.0][terms].\n\n[terms]: https://example.com"))

    def test_link_reference_definitions_do_not_count(self):
        result = self.lic("This CIP has [terms][t].\n\n[t]: https://example.com/CC-BY-4.0")
        self.assertFails(result, "must name an approved license")

    def test_inline_link_destination_does_not_count(self):
        result = self.lic("See [the terms](https://example.com/CC-BY-4.0).")
        self.assertFails(result, "must name an approved license")
        result = self.lic("See [the terms](https://example.com/page_(CC-BY-4.0)).")
        self.assertFails(result, "must name an approved license")

    def test_link_text_and_bare_urls_count(self):
        self.assertPasses(self.lic("See [CC-BY-4.0](https://example.com/terms)."))
        self.assertPasses(self.lic("See https://spdx.org/licenses/CC-BY-4.0 for the terms."))

    def test_text_after_a_closing_comment_on_the_same_line_is_visible(self):
        self.assertPasses(self.lic("<!-- note --> This CIP is licensed under CC-BY-4.0."))

    def test_text_after_a_multi_line_comment_closing_line_is_visible(self):
        self.assertPasses(self.lic("<!-- note\nmore --> This CIP is licensed under CC-BY-4.0."))

    def test_comment_opened_mid_line_and_closed_later_in_the_paragraph_is_removed(self):
        result = self.lic("This CIP is licensed under CC-BY-4.0. <!-- was\nApache-2.0 -->", header="Apache-2.0")
        self.assertFails(result, "must reference the License abbreviation 'Apache-2.0'")

    def test_fenced_code_counts_as_visible_text(self):
        self.assertPasses(self.lic("```text\nSPDX-License-Identifier: CC-BY-4.0\n```"))

    def test_comment_marker_inside_fenced_code_is_kept(self):
        self.assertPasses(self.lic("```html\n<!-- CC-BY-4.0 -->\n```"))

    def test_indented_code_counts_as_visible_text(self):
        self.assertPasses(self.lic("    SPDX-License-Identifier: CC-BY-4.0"))

    def test_license_must_match_as_a_whole_token(self):
        for body in ("Licensed under CC-BY-4.0-NC.", "Licensed under XCC-BY-4.0.",
                     "Licensed under CC-BY-4.0.html pages.", "Licensed under CC-BY-4.01."):
            with self.subTest(body=body):
                self.assertFails(self.lic(body), "must name an approved license")
        self.assertFails(self.lic("Licensed under Apache-2.0-or-later.", header="Apache-2.0"),
                         "must name an approved license")

    def test_sentence_final_period_still_matches(self):
        self.assertPasses(self.lic("Licensed under CC-BY-4.0."))
        self.assertPasses(self.lic("Licensed under (CC-BY-4.0), or `CC-BY-4.0`"))

    def test_unapproved_header_license_reports_only_the_header_error(self):
        result = self.lic("This CIP is licensed under CC-BY-4.0.", header="MIT")
        self.assertFails(result, "'License' must be one of")
        self.assertNotIn("must reference the License abbreviation", result.stderr)

    def test_no_license_named_reports_one_copyright_error(self):
        result = self.lic("Nothing here.")
        self.assertFails(result, "must name an approved license")
        self.assertNotIn("must reference the License abbreviation", result.stderr)

    def test_only_the_first_copyright_section_is_read(self):
        text = mutate(CIP_TEXT, self.CC, "Nothing here.") + "\n## Copyright\n\nCC-BY-4.0\n"
        self.assertFails(self.check(text), "must name an approved license")

    def test_license_in_a_later_section_does_not_count(self):
        text = mutate(CIP_TEXT, self.CC, "Nothing here.") + "\n## Appendix\n\nCC-BY-4.0\n"
        self.assertFails(self.check(text), "must name an approved license")

    def test_link_definitions_without_a_space_after_the_colon(self):
        body = ("This CIP is licensed under [Apache-2.0][].\n\n"
                "[CC-BY-4.0]:https://creativecommons.org/licenses/by/4.0/legalcode\n"
                "[Apache-2.0]:https://www.apache.org/licenses/LICENSE-2.0")
        self.assertFails(self.lic(body), "must reference the License abbreviation 'CC-BY-4.0'")

    def test_link_definition_with_the_destination_on_the_next_line(self):
        self.assertFails(self.lic("See [terms][t].\n\n[t]:\n  https://example.com/CC-BY-4.0"),
                         "must name an approved license")
        self.assertFails(self.lic("See [terms][t].\n\n[t]:\nhttps://example.com/CC-BY-4.0"),
                         "must name an approved license")

    def test_link_definition_with_an_empty_destination(self):
        self.assertFails(self.lic("See [terms][t].\n\n[CC-BY-4.0]:"), "must name an approved license")

    def test_merged_definition_styles_still_pass(self):
        styles = {
            "CPS-0016": "This CIP is licensed under [CC-BY-4.0].\n\n"
                        "[CIP-0013]:https://github.com/cardano-foundation/CIPs/tree/master/CIP-0013\n\n"
                        "[CIP-0013-payment]:https://example.com/a",
            "CIP-0122": "This CIP is licensed under [CC-BY-4.0](http://www.example.com/x).\n\n"
                        "[mlabs-impl]: https://github.com/mlabs-haskell/plutus-integer-bytestring\n"
                        "[lattice]: https://example.com/Lattice_(order)",
            "CIP-0134": "This CIP is licensed under [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/legalcode).\n\n"
                        "[CIP-0013]:https://github.com/cardano-foundation/CIPs/blob/master/CIP-0013/\n"
                        "[x509]:https://datatracker.ietf.org/doc/html/rfc5280",
        }
        for name, body in styles.items():
            with self.subTest(style=name):
                self.assertPasses(self.lic(body))

    def test_footnote_text_is_visible(self):
        self.assertPasses(self.lic("Samples are noted.[^1]\n\n[^1]: Licensed under CC-BY-4.0."))

    def test_html_tag_attributes_do_not_count(self):
        for body in ('Licensed under <a href="https://spdx.org/licenses/CC-BY-4.0">the license</a>.',
                     '<img alt="CC-BY-4.0" src="x.svg">',
                     '<img alt="a>b CC-BY-4.0" src="x.svg" />',
                     '![CC-BY-4.0](badge.svg)',
                     '![badge][b]\n\n[b]: badge.svg',
                     '[![CC-BY-4.0](badge.svg)](https://example.com)'):
            with self.subTest(body=body):
                self.assertFails(self.lic(body), "must name an approved license")

    def test_text_between_html_tags_counts(self):
        self.assertPasses(self.lic('<a href="https://example.com">CC-BY-4.0</a>'))
        self.assertPasses(self.lic('<p>Licensed under <b>CC-BY-4.0</b></p>'))
        self.assertPasses(self.lic("Licensed under CC-BY-4.0<br>and other terms"))

    def test_autolinks_are_not_tags(self):
        self.assertPasses(self.lic("Licensed: <https://spdx.org/licenses/CC-BY-4.0>"))
        self.assertPasses(self.lic("Licensed: <mailto:CC-BY-4.0@example.com>"))

    def test_license_only_inside_a_comment_fails(self):
        self.assertFails(self.broken(self.CC, f"<!-- {self.CC} -->"),
                         "'Copyright' section must name an approved license")

    def test_license_in_a_multi_line_comment_fails(self):
        self.assertFails(self.broken(self.CC, f"<!--\n{self.CC}\n-->"),
                         "'Copyright' section must name an approved license")

    def test_license_outside_a_comment_passes_with_a_comment_present(self):
        self.assertPasses(self.broken(self.CC, f"{self.CC}\n\n<!-- Apache-2.0 -->"))

    def test_both_licenses_named_passes(self):
        self.assertPasses(self.broken(self.CC, f"{self.CC}\nIt may also be used under Apache-2.0."))

    def test_both_licenses_named_passes_for_either_header_value(self):
        text = mutate(CIP_TEXT, self.CC, f"{self.CC}\nIt may also be used under Apache-2.0.")
        self.assertPasses(self.check(mutate(text, "License: CC-BY-4.0", "License: Apache-2.0")))

    def test_no_approved_license_named_fails(self):
        for body in ("No license is named.", "This CIP is licensed under MIT."):
            with self.subTest(body=body):
                self.assertFails(self.broken(self.CC, body), "'Copyright' section must name an approved license")

    def test_header_license_must_be_among_those_named(self):
        result = self.broken(self.CC, "This CIP is licensed under Apache-2.0.")
        self.assertFails(result, "must reference the License abbreviation 'CC-BY-4.0'")
        self.assertNotIn("must name an approved license", result.stderr)

    # HTML comments

    def test_headings_inside_single_line_comment_are_ignored(self):
        self.assertPasses(self.broken("## Specification", "<!-- ## Bonus -->\n\n## Specification"))

    def test_headings_inside_multi_line_comment_are_ignored(self):
        comment = "<!--\n## Bonus\n# Title\n-->\n\n"
        self.assertPasses(self.broken("## Specification", comment + "## Specification"))

    def test_heading_with_trailing_comment_is_still_that_heading(self):
        self.assertPasses(self.broken("## Abstract", "## Abstract <!-- note -->"))

    def test_real_heading_after_a_comment_is_still_checked(self):
        comment = "<!--\n## Hidden\n-->\n\n## Bonus\n\nText.\n\n"
        self.assertFails(self.broken("## Specification", comment + "## Specification"),
                         "Unknown section: 'Bonus'")

    def test_real_heading_on_the_line_after_a_closing_marker_is_checked(self):
        self.assertFails(self.broken("## Specification", "<!-- x\n-->\n## Bonus\n\n## Specification"),
                         "Unknown section: 'Bonus'")

    def test_comment_inside_a_code_fence_does_not_hide_later_headings(self):
        fence = "```text\n<!-- not a comment\n```\n\n## Bonus\n\nText.\n\n"
        self.assertFails(self.broken("## Specification", fence + "## Specification"),
                         "Unknown section: 'Bonus'")

    def test_fence_marker_inside_a_comment_does_not_open_a_fence(self):
        text = "<!-- ```text -->\n\n## Bonus\n\nText.\n\n"
        self.assertFails(self.broken("## Specification", text + "## Specification"), "Unknown section: 'Bonus'")

    def test_required_heading_inside_a_comment_does_not_count(self):
        text = self.broken("## Specification", "<!--\n## Specification\n-->")
        self.assertFails(text, "Missing required sections")

    def test_comment_lines_before_a_heading_do_not_break_it(self):
        # Blanking keeps the document shape, so a heading right after a comment still counts.
        text = mutate(CIP_TEXT, "## Abstract", "<!--\n\n\n-->\n## Abstract")
        self.assertPasses(self.check(text))

    def test_inline_comment_markers_in_prose_do_not_hide_sections(self):
        for text in ("Use `<!--` to open an HTML comment.",
                     "| `<!--` | opens a comment |\n| --- | --- |",
                     "```html <!-- example\n<p>x</p>\n```\n\ntext"):
            with self.subTest(text=text):
                self.assertPasses(self.broken("## Specification\n\nText.", f"## Specification\n\n{text}"))

    def test_marker_not_at_line_start_does_not_comment_out_a_heading(self):
        text = "Some text <!-- note\n# Rogue H1\n-->"
        self.assertFails(self.broken("## Specification\n\nText.", f"## Specification\n\n{text}"),
                         "H1 headings are not allowed. Found: Rogue H1")

    def test_heading_text_on_a_closing_comment_line_is_hidden(self):
        self.assertPasses(self.broken("## Abstract", "<!-- c -->## Bogus\n\n## Abstract"))
        self.assertPasses(self.broken("## Abstract", "<!-- c --># Rogue H1\n\n## Abstract"))

    def test_heading_on_a_closing_comment_line_does_not_count(self):
        self.assertFails(self.broken("## Copyright", "<!-- -->## Copyright"),
                         "Missing required sections: Copyright")

    # CLI behavior

    def test_missing_file(self):
        result = run_script(self.script, str(self.tmp / "CIP-0001" / "README.md"))
        self.assertFails(result, "File not found")

    def test_no_arguments(self):
        result = run_script(self.script)
        self.assertEqual(result.returncode, 1)
        self.assertIn("Usage: validate-cip.py", result.stderr)

    def test_path_outside_cip_folder(self):
        self.assertFails(self.check(CIP_TEXT, "notes"), "does not indicate a CIP document")

    def test_several_files_reports_each(self):
        good = self.write("CIP-XXXX", CIP_TEXT)
        bad = self.write("CIP-YYYY", mutate(CIP_TEXT, "Status: Proposed", "Status: Draft"))
        result = run_script(self.script, str(good), str(bad))
        self.assertFails(result, "Validation failed for 1 file(s)", "'Status' must be")


if __name__ == "__main__":
    unittest.main()
