#!/usr/bin/env python3
"""Report byte-identical files in a folder tree, and files already present in
source-records/. Run this on a new batch of vet documents BEFORE adding any
of them, so the same record is never ingested twice.

    python scripts/find_duplicates.py "C:\\path\\to\\new batch"
    python scripts/find_duplicates.py "C:\\path\\to\\new batch" --against source-records/izzy

Nothing is moved or deleted — it only prints.
"""
import hashlib
import sys
from collections import defaultdict
from pathlib import Path


def sha1(p, chunk=1 << 20):
    h = hashlib.sha1()
    with open(p, "rb") as f:
        while True:
            b = f.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def main(argv):
    if not argv:
        print(__doc__)
        return 1
    folder = Path(argv[0])
    against = None
    if "--against" in argv:
        against = Path(argv[argv.index("--against") + 1])
    known = {}
    if against:
        for p in against.rglob("*"):
            if p.is_file():
                known[sha1(p)] = p
    groups = defaultdict(list)
    for p in sorted(folder.rglob("*")):
        if p.is_file() and p.name.lower() != "desktop.ini":
            groups[sha1(p)].append(p)
    dup_sets = {h: ps for h, ps in groups.items() if len(ps) > 1}
    print(f"{sum(len(v) for v in groups.values())} files, {len(groups)} unique by content\n")
    if dup_sets:
        print("DUPLICATE SETS (same bytes, keep one):")
        for ps in dup_sets.values():
            for i, p in enumerate(ps):
                print(("  keep  " if i == 0 else "  dup   ") + str(p.relative_to(folder)))
            print()
    if against:
        already = [(ps[0], known[h]) for h, ps in groups.items() if h in known]
        if already:
            print(f"ALREADY IN {against} (skip these):")
            for p, k in already:
                print(f"  {p.relative_to(folder)}  ==  {k.name}")
            print()
        new = [ps[0] for h, ps in groups.items() if h not in known]
        print(f"NEW to {against}: {len(new)} file(s)")
        for p in new:
            print("  " + str(p.relative_to(folder)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
