"""Shared fixtures and a subprocess runner for the script tests."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

# Keep imports of the scripts under test from writing .pyc files into the repository.
sys.dont_write_bytecode = True

SCRIPTS = Path(__file__).resolve().parent.parent
REPO = SCRIPTS.parent.parent

CIP_TEXT = """\
---
CIP: "?"
Title: Minimal Test Proposal
Category: Tools
Status: Proposed
Authors:
    - John Doe <john.doe@email.domain>
Implementors: []
Discussions:
    - Original PR: https://github.com/cardano-foundation/CIPs/pull/1
Created: 2026-01-01
License: CC-BY-4.0
---

## Abstract

Text.

## Motivation: Why is this CIP necessary?

Text.

## Specification

Text.

## Rationale: How does this CIP achieve its goals?

Text.

## Path to Active

### Acceptance Criteria

Text.

### Implementation Plan

Text.

## Copyright

This CIP is licensed under [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/legalcode).
"""

CPS_TEXT = """\
---
CPS: "?"
Title: Minimal Test Problem
Category: Tools
Status: Open
Authors:
    - John Doe <john.doe@email.domain>
Proposed Solutions: []
Discussions:
    - Original PR: https://github.com/cardano-foundation/CIPs/pull/1
Created: 2026-01-01
License: CC-BY-4.0
---

## Abstract

Text.

## Problem

Text.

## Use Cases

Text.

## Goals

Text.

## Open Questions

Text.

## Copyright

This CPS is licensed under [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/legalcode).
"""


def run_script(name, *args, cwd=None, env=None):
    """Run a script in .github/scripts through its CLI and return the result.

    GITHUB_ACTIONS is removed from the environment so that output goes to the same
    streams on a developer machine and in CI; pass env to set it deliberately.
    -B keeps the run from writing .pyc files into the repository.
    """
    if env is None:
        env = {k: v for k, v in os.environ.items() if k != "GITHUB_ACTIONS"}
    return subprocess.run(
        [sys.executable, "-B", str(SCRIPTS / name), *args],
        capture_output=True, text=True, cwd=cwd, timeout=60, env=env,
    )


def mutate(text, old, new, count=1):
    """Replace old with new in text, failing loudly if old is absent."""
    if old not in text:
        raise AssertionError(f"fixture does not contain {old!r}")
    return text.replace(old, new, count)


class TempDirCase(unittest.TestCase):
    """Gives each test a private temporary directory outside the repository."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)

    def write(self, folder, text, name="README.md", binary=False):
        d = self.tmp / folder
        d.mkdir(parents=True, exist_ok=True)
        p = d / name
        if binary:
            p.write_bytes(text)
        else:
            p.write_text(text, encoding="utf-8", newline="")
        return p


class ValidatorCase(TempDirCase):
    """Base for the CIP and CPS validator tests."""

    script = None
    default_folder = None
    base_text = None

    def check(self, text, folder=None, binary=False):
        path = self.write(folder or self.default_folder, text, binary=binary)
        return run_script(self.script, str(path))

    def assertPasses(self, result):
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("passed validation", result.stderr)

    def assertFails(self, result, *fragments):
        self.assertEqual(result.returncode, 1, result.stderr)
        for fragment in fragments:
            self.assertIn(fragment, result.stderr)
