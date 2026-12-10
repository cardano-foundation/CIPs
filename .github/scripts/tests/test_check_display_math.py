"""CLI tests for check_display_math.py.

The cases mirror how the site's renderer (remark-math 6 with rehype-katex 7)
treats display math. Each case lists the line numbers the script must flag.
"""

import unittest

from _helpers import TempDirCase, run_script

# name: (file content, expected flagged line numbers)
CASES = {
    "01-control-own-lines": (
        'Intro.\n\n$$\na = 1,\nb = 2\n$$\n\nText after the block with inline $x$.\n\n$$\nz = 1\n$$\n\nFinal paragraph.\n',
        [],
    ),
    "02-cip201-shape-both-content": (
        'Intro.\n\n$$a = 1,\nb = 2$$\n\nText after the block with inline $x$.\n\n$$\nz = 1\n$$\n\nFinal paragraph.\n',
        [3, 4],
    ),
    "03-open-own-close-content": (
        'Intro.\n\n$$\na = 1,\nb = 2$$\n\nText after the block with inline $x$.\n\n$$\nz = 1\n$$\n\nFinal paragraph.\n',
        [5],
    ),
    "04-open-content-close-own": (
        'Intro.\n\n$$a = 1,\nb = 2\n$$\n\nText after the block with inline $x$.\n\n$$\nz = 1\n$$\n\nFinal paragraph.\n',
        [3],
    ),
    "05-unclosed-open-own": (
        'Intro.\n\n$$\na = 1,\nb = 2\n\nText after the block.\n\nFinal paragraph.\n',
        [3],
    ),
    "06-unclosed-open-content": (
        'Intro.\n\n$$a = 1,\nb = 2\n\nText after the block.\n\nFinal paragraph.\n',
        [3, 3],
    ),
    "07-close-content-trailing-punct": (
        'Intro.\n\n$$a = 1,\nb = 2$$.\n\nText after the block with inline $x$.\n\n$$\nz = 1\n$$\n\nFinal paragraph.\n',
        [3, 4],
    ),
    "08-interrupts-paragraph": (
        'Intro line directly above\n$$a = 1,\nb = 2$$\n\nText after the block with inline $x$.\n\n$$\nz = 1\n$$\n\nFinal paragraph.\n',
        [2, 3],
    ),
    "09-list-item-open-own-close-content": (
        '* item\n\n  $$\n  a = 1,\n  b = 2$$\n\nText after the block with inline $x$.\n\n$$\nz = 1\n$$\n\nFinal paragraph.\n',
        [5],
    ),
    "10-triple-dollar-open": (
        'Intro.\n\n$$$\na = 1\n$$\n\nText after the block with inline $x$.\n\n$$\nz = 1\n$$\n\nFinal paragraph.\n',
        [5],
    ),
    "11-control-single-line": (
        'Intro.\n\n$$a = 1$$\n\nText after the block with inline $x$.\n\n$$\nz = 1\n$$\n\nFinal paragraph.\n',
        [],
    ),
    "12-control-inline-spanning-lines": (
        'Where $$a = 1,\nb = 2$$ holds.\n\nText after the block with inline $x$.\n\n$$\nz = 1\n$$\n\nFinal paragraph.\n',
        [],
    ),
    "13-control-code-fence": (
        '```latex\n$$a = 1,\nb = 2$$\n```\n\nText after the block with inline $x$.\n\n$$\nz = 1\n$$\n\nFinal paragraph.\n',
        [],
    ),
    "14-control-trailing-space-closer": (
        'Intro.\n\n$$\na = 1\n$$   \n\nText after the block with inline $x$.\n\n$$\nz = 1\n$$\n\nFinal paragraph.\n',
        [],
    ),
}


class DisplayMathTests(TempDirCase):
    def flagged(self, text):
        path = self.write("CIP-XXXX", text, name="case.md")
        result = run_script("check_display_math.py", str(path))
        lines = []
        for out_line in result.stdout.splitlines():
            if out_line.startswith(str(path) + ":"):
                lines.append(int(out_line[len(str(path)) + 1:].split(" ", 1)[0]))
        return result, lines

    def test_cases(self):
        for name, (text, expected) in CASES.items():
            with self.subTest(case=name):
                result, lines = self.flagged(text)
                # Compare the set of flagged lines: how many messages one line gets is not pinned.
                self.assertEqual(set(lines), set(expected), result.stdout)
                self.assertEqual(result.returncode, 1 if expected else 0)

    def test_messages_name_the_problem(self):
        expectations = {
            "02-cip201-shape-both-content": "text after the opening",
            "03-open-own-close-content": "shares its line with content",
            "05-unclosed-open-own": "never closes",
        }
        for name, fragment in expectations.items():
            with self.subTest(case=name):
                result, _ = self.flagged(CASES[name][0])
                self.assertIn(fragment, result.stdout)

    def test_math_inside_blockquotes_is_checked(self):
        text = "> Intro.\n>\n> $$\n> a = 1,\n> b = 2$$\n"
        result, lines = self.flagged(text)
        self.assertEqual(lines, [5], result.stdout)

    def test_blockquote_depth_is_ignored(self):
        _, lines = self.flagged("> > $$\n> > a = 1\n")
        self.assertEqual(lines, [1])

    def test_tilde_fence_hides_math(self):
        _, lines = self.flagged("~~~latex\n$$\na = 1\n~~~\n\nText.\n")
        self.assertEqual(lines, [])

    def test_tilde_fence_closes_before_later_math(self):
        _, lines = self.flagged("~~~\ncode\n~~~\n\n$$\na = 1\n")
        self.assertEqual(lines, [5])

    def test_files_are_checked_independently(self):
        good = self.write("CIP-XXXX", CASES["01-control-own-lines"][0], name="good.md")
        bad = self.write("CIP-YYYY", CASES["05-unclosed-open-own"][0], name="bad.md")
        result = run_script("check_display_math.py", str(good), str(bad))
        self.assertEqual(result.returncode, 1)
        self.assertIn(f"{bad}:3", result.stdout)
        self.assertNotIn(f"{good}:", result.stdout)

    def test_no_arguments_scans_cip_and_cps_folders_from_cwd(self):
        self.write("CIP-0001", CASES["05-unclosed-open-own"][0])
        self.write("CPS-0001", CASES["01-control-own-lines"][0])
        self.write("elsewhere", CASES["05-unclosed-open-own"][0])
        result = run_script("check_display_math.py", cwd=self.tmp)
        self.assertEqual(result.returncode, 1)
        self.assertIn("CIP-0001/README.md:3", result.stdout)
        self.assertNotIn("elsewhere", result.stdout)

    def test_no_arguments_clean_tree(self):
        self.write("CIP-0001", CASES["01-control-own-lines"][0])
        result = run_script("check_display_math.py", cwd=self.tmp)
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertNotIn("CIP-0001/README.md:", result.stdout)


if __name__ == "__main__":
    unittest.main()
