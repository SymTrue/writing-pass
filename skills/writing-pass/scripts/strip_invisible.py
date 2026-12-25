"""Remove invisible Unicode characters from a text file (Claude's own cleaner, stdlib only).

Usage: python -X utf8 strip_invisible.py FILE [--check]
Keeps the joiner and variation selector that emoji need. Turns odd spaces into normal spaces.
--check reports only and exits 1 if anything was found.
"""
import argparse
import re
import sys
import unicodedata
from pathlib import Path

HIDDEN = re.compile(
    "[\u00ad\u034f\u061c\u115f\u1160\u17b4\u17b5\u180e\u200b\u200c\u200e\u200f"
    "\u202a-\u202e\u2060-\u2064\u2066-\u206f\u3164\ufeff\uffa0"
    "\U000e0000-\U000e007f]"
)
# zero width joiner and emoji variation selector: hidden only when not next to a symbol
JOINERS = re.compile("(?<=[A-Za-z0-9 .,])[\u200d\ufe00-\ufe0f]|[\u200d\ufe00-\ufe0f](?=[A-Za-z])")
ODD_SPACES = re.compile("[\u00a0\u2000-\u200a\u202f\u205f\u3000]")


def clean(text):
    found = [m.group() for rx in (HIDDEN, JOINERS, ODD_SPACES) for m in rx.finditer(text)]
    text = ODD_SPACES.sub(" ", JOINERS.sub("", HIDDEN.sub("", text)))
    return text, found


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("file")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    p = Path(a.file)
    original = p.read_bytes().decode("utf-8")
    cleaned, found = clean(original)
    if not found:
        print("strip_invisible: 0 hidden characters")
        return 0
    names = sorted({f"U+{ord(c):04X} {unicodedata.name(c, '?')}" for c in found})
    print(f"strip_invisible: {len(found)} hidden characters: " + "; ".join(names))
    if a.check:
        return 1
    p.write_bytes(cleaned.encode("utf-8"))
    print("cleaned in place")
    return 0


if __name__ == "__main__":
    sys.exit(main())
