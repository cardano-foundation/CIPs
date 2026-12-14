"""CLI tests for check-links.py, internal links only (no network)."""

import importlib.util
import unittest

from _helpers import SCRIPTS, TempDirCase, run_script


class CheckLinksTests(TempDirCase):
    def check(self, *paths):
        return run_script("check-links.py", "--internal-only", *map(str, paths))

    def test_relative_link_and_anchor_pass(self):
        self.write("CIP-XXXX", "# Other\n\n## Some Heading\n", name="other.md")
        path = self.write(
            "CIP-XXXX",
            "[file](other.md)\n[anchor](other.md#some-heading)\n[local](#intro)\n\n## Intro\n",
        )
        result = self.check(path)
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("0 broken", result.stdout)

    def test_missing_file_fails(self):
        path = self.write("CIP-XXXX", "[gone](missing.md)\n")
        result = self.check(path)
        self.assertEqual(result.returncode, 1)
        self.assertIn("broken internal link 'missing.md'", result.stdout)
        self.assertIn("line 1", result.stdout)

    def test_missing_anchor_fails(self):
        self.write("CIP-XXXX", "## Real\n", name="other.md")
        path = self.write("CIP-XXXX", "ok\n[a](other.md#nope)\n")
        result = self.check(path)
        self.assertEqual(result.returncode, 1)
        self.assertIn("broken anchor 'other.md#nope'", result.stdout)
        self.assertIn("line 2", result.stdout)

    def test_missing_same_file_anchor_fails(self):
        path = self.write("CIP-XXXX", "[x](#nowhere)\n\n## Here\n")
        result = self.check(path)
        self.assertEqual(result.returncode, 1)
        self.assertIn("broken anchor '#nowhere'", result.stdout)

    def test_reference_style_definition_is_checked(self):
        path = self.write("CIP-XXXX", "[ref][r]\n\n[r]: nothing-here.md\n")
        result = self.check(path)
        self.assertEqual(result.returncode, 1)
        self.assertIn("broken internal link 'nothing-here.md'", result.stdout)

    def test_user_content_anchor_prefix_is_accepted(self):
        path = self.write("CIP-XXXX", "[a](#user-content-intro)\n\n## Intro\n")
        self.assertEqual(self.check(path).returncode, 0)

    def test_user_content_prefix_does_not_hide_a_missing_heading(self):
        path = self.write("CIP-XXXX", "[a](#user-content-nope)\n\n## Intro\n")
        self.assertEqual(self.check(path).returncode, 1)

    def test_html_id_and_name_anchors_are_accepted(self):
        self.write("CIP-XXXX", '<a name="Custom-Name"></a>\n<div id="box">x</div>\n', name="other.md")
        path = self.write("CIP-XXXX", "[a](other.md#custom-name)\n[b](other.md#box)\n")
        result = self.check(path)
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_unknown_html_anchor_fails(self):
        self.write("CIP-XXXX", '<a name="there"></a>\n', name="other.md")
        path = self.write("CIP-XXXX", "[a](other.md#not-there)\n")
        self.assertEqual(self.check(path).returncode, 1)

    def test_links_inside_code_are_ignored(self):
        path = self.write("CIP-XXXX", "`[x](missing.md)`\n\n```text\n[y](missing2.md)\n```\n")
        self.assertEqual(self.check(path).returncode, 0)

    def test_duplicate_heading_gets_numbered_slug(self):
        path = self.write("CIP-XXXX", "[a](#same-1)\n\n## Same\n\n## Same\n")
        self.assertEqual(self.check(path).returncode, 0)

    def test_external_links_are_skipped(self):
        path = self.write("CIP-XXXX", "[x](https://invalid.invalid/page)\n<https://invalid.invalid/>\n")
        result = self.check(path)
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_mailto_is_skipped(self):
        path = self.write("CIP-XXXX", "[x](mailto:someone@example.com)\n")
        self.assertEqual(self.check(path).returncode, 0)

    def test_directory_argument_checks_every_markdown_file(self):
        self.write("CIP-XXXX", "[ok](#a)\n\n## A\n", name="one.md")
        self.write("CIP-XXXX", "[bad](missing.md)\n", name="two.md")
        result = self.check(self.tmp / "CIP-XXXX")
        self.assertEqual(result.returncode, 1)
        self.assertIn("two.md", result.stdout)
        self.assertIn("2 file(s)", result.stdout)

    def test_missing_path_is_a_usage_error(self):
        result = self.check(self.tmp / "nope.md")
        self.assertEqual(result.returncode, 2)
        self.assertIn("no such file or directory", result.stderr)


class GithubSlugTests(unittest.TestCase):
    """The slug function is not reachable with chosen input through the CLI alone."""

    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location("check_links", SCRIPTS / "check-links.py")
        cls.mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.mod)

    def test_slug_rules(self):
        cases = {
            "Some Heading": "some-heading",
            "Why not CIP-68?": "why-not-cip-68",
            "[Link](http://x) text": "link-text",
            "A & B": "a--b",
        }
        for heading, slug in cases.items():
            with self.subTest(heading=heading):
                self.assertEqual(self.mod.github_slug(heading, {}), slug)


if __name__ == "__main__":
    unittest.main()
