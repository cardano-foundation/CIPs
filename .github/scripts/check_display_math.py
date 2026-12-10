#!/usr/bin/env python3
# Flag a display math block that spans several lines and carries content on both
# $$ fences, the opening line as $$<content> and the closing line as <content>$$.
# That is the shape that broke CIP-0201 and aborted the cips.cardano.org build in
# cardano-foundation/cf-cip-frontend issue 79. The fix is to put both $$ fences on
# their own lines. A fence that already sits on its own line is left alone.
import glob
import pathlib
import sys


def broken_blocks(path):
    lines = pathlib.Path(path).read_text(encoding="utf-8").split("\n")
    hits, i, n = [], 0, len(lines)
    while i < n:
        s = lines[i].strip()
        # an opening fence that carries content and does not close on its own line
        if s.startswith("$$") and s != "$$" and not (s.endswith("$$") and len(s) > 2):
            j = i + 1
            while j < n and "$$" not in lines[j]:
                j += 1
            if j < n:
                close = lines[j].strip()
                # the closing fence also carries content, both fences on content lines
                if close.endswith("$$") and close != "$$":
                    hits.append(i + 1)
            i = j + 1
            continue
        i += 1
    return hits


def main():
    bad = False
    for path in sorted(glob.glob("**/README.md", recursive=True)):
        for line in broken_blocks(path):
            bad = True
            print(f"{path}:{line} display block carries content on both $$ fences, "
                  f"put each $$ on its own line")
    if bad:
        print("display math guard failed")
        sys.exit(1)
    print("display math guard clean")


if __name__ == "__main__":
    main()
