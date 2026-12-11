"""Each template, with its placeholders filled and one license uncommented, must pass its validator."""

import unittest

from _helpers import REPO, TempDirCase, mutate, run_script

GITHUB = REPO / ".github"


class TemplateDriftTests(TempDirCase):
    def run_template(self, template, script, folder):
        text = (GITHUB / template).read_text(encoding="utf-8")
        # Fill the only placeholders the validators reject: the date and the PR number.
        text = mutate(text, "Created: YYYY-MM-DD", "Created: 2026-01-01")
        text = mutate(text, "/pull/?", "/pull/1")
        # The Copyright comment says to uncomment the license in use; do that for CC-BY-4.0.
        kind = template.split("-")[0]
        line = f"<!-- This {kind} is licensed under [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/legalcode). -->"
        text = mutate(text, line, line[len("<!-- "):-len(" -->")])
        path = self.write(folder, text)
        return run_script(script, str(path))

    def test_cip_template_passes_with_placeholders_filled(self):
        result = self.run_template("CIP-TEMPLATE.md", "validate-cip.py", "CIP-XXXX")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_cps_template_passes_with_placeholders_filled(self):
        result = self.run_template("CPS-TEMPLATE.md", "validate-cps.py", "CPS-XXXX")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_templates_as_shipped_name_no_license(self):
        # Both license lines ship inside comments, so the author must uncomment one.
        for template, script, folder in (("CIP-TEMPLATE.md", "validate-cip.py", "CIP-XXXX"),
                                         ("CPS-TEMPLATE.md", "validate-cps.py", "CPS-XXXX")):
            with self.subTest(template=template):
                text = (GITHUB / template).read_text(encoding="utf-8")
                text = mutate(mutate(text, "Created: YYYY-MM-DD", "Created: 2026-01-01"), "/pull/?", "/pull/1")
                result = run_script(script, str(self.write(folder, text)))
                self.assertEqual(result.returncode, 1)
                self.assertIn("must name an approved license", result.stderr)

    def test_cip_template_unfilled_date_is_rejected(self):
        text = (GITHUB / "CIP-TEMPLATE.md").read_text(encoding="utf-8")
        path = self.write("CIP-XXXX", mutate(text, "/pull/?", "/pull/1"))
        result = run_script("validate-cip.py", str(path))
        self.assertEqual(result.returncode, 1)
        self.assertIn("'Created' must be an ISO 8601 date", result.stderr)


if __name__ == "__main__":
    unittest.main()
