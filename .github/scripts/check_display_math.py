#!/usr/bin/env python3
# Check display math the way cips.cardano.org parses it. The site renders every
# Markdown file under a CIP or CPS folder with remark-math, whose display blocks
# follow the micromark-extension-math rules:
#
#   * a block opens on a line of two or more $ followed by text with no other $;
#     that text is discarded, so math written after the opening $$ is lost
#   * a block closes only on a line holding nothing but at least as many $ as
#     opened it, so a closing $$ that shares its line with math is not a close
#   * a block that never closes swallows the rest of the page as math
#
# GitHub renders all three without complaint. On the site the last two carry
# later $$ fences into KaTeX, which fails on them (cardano-foundation/cf-cip-frontend
# issue 79). The fix in every case is to put each $$ fence on a line of its own.
#
# Pass the files to check, or nothing to check every CIP and CPS Markdown file.
import glob
import re
import sys

QUOTE = re.compile(r"^(?:\s*>)+")
CODE_OPEN = re.compile(r"(`{3,})[^`]*|(~{3,}).*")
MATH_OPEN = re.compile(r"(\${2,})([^$]*)")
DOLLARS_ONLY = re.compile(r"\$+")


def broken_blocks(path):
    with open(path, encoding="utf-8") as f:
        lines = f.read().split("\n")
    hits = []
    code = None  # fence of the open code block
    math = None  # (line number, $ count) of the open display block
    for no, line in enumerate(lines, 1):
        s = QUOTE.sub("", line).strip()
        if math:
            start, size = math
            fence = DOLLARS_ONLY.fullmatch(s)
            if fence and len(s) >= size:
                math = None
            elif fence:
                hits.append((no, f"closing {s} is shorter than the {'$' * size} "
                                 f"that opened the block on line {start}, so it "
                                 f"does not close it"))
                math = None
            elif "$" * size in s:
                hits.append((no, f"closing {'$' * size} shares its line with "
                                 f"content, so the block opened on line {start} "
                                 f"does not close; put {'$' * size} on its own line"))
                math = None
            continue
        if code:
            if s.startswith(code) and not s.lstrip(code[0]).strip():
                code = None
            continue
        m = CODE_OPEN.fullmatch(s)
        if m:
            code = m.group(1) or m.group(2)
            continue
        m = MATH_OPEN.fullmatch(s)
        if m:
            math = (no, len(m.group(1)))
            if m.group(2).strip():
                hits.append((no, f"text after the opening {m.group(1)} is "
                                 f"dropped from the rendered math; move it to "
                                 f"the next line"))
    if math:
        hits.append((math[0], "display math opened here never closes, so the "
                              "rest of the page renders as math"))
    return hits


def main():
    paths = sys.argv[1:] or sorted(glob.glob("CIP-*/**/*.md", recursive=True)
                                   + glob.glob("CPS-*/**/*.md", recursive=True))
    bad = False
    for path in paths:
        for line, message in broken_blocks(path):
            bad = True
            print(f"{path}:{line} {message}")
    if bad:
        print("display math guard failed")
        sys.exit(1)
    print(f"display math guard clean ({len(paths)} files)")


if __name__ == "__main__":
    main()
