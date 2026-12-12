#!/usr/bin/env python3
"""Build assets/packages.json from every packages/<name>/DEBIAN/control file.

Run from the repository root:  python3 scripts/gen-packages-json.py
"""
import json
import os
import sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
PKG_DIR = os.path.join(ROOT, "packages")
OUT = os.path.join(ROOT, "assets", "packages.json")


def parse_control(path):
    fields, long_desc, last = {}, [], None
    with open(path, encoding="utf-8", errors="replace") as fh:
        for raw in fh:
            line = raw.rstrip("\n")
            if not line.strip():
                continue
            if line[0] in " \t":
                if last == "Description":
                    long_desc.append(line.strip())
                elif last:
                    fields[last] = f"{fields[last]} {line.strip()}".strip()
                continue
            if ":" not in line:
                continue
            key, value = line.split(":", 1)
            last = key.strip()
            fields[last] = value.strip()
    short = fields.get("Description", "")
    description = " ".join(long_desc).strip() or short
    return {
        "name": fields.get("Package", ""),
        "version": fields.get("Version", ""),
        "section": (fields.get("Section") or "other").strip().lower(),
        "title": short or fields.get("Package", ""),
        "description": description,
        "depends": fields.get("Depends", ""),
        "homepage": fields.get("Homepage", ""),
    }


def main():
    if not os.path.isdir(PKG_DIR):
        sys.exit(f"no packages/ directory in {os.path.abspath(ROOT)}")

    packages = []
    for name in sorted(os.listdir(PKG_DIR)):
        control = os.path.join(PKG_DIR, name, "DEBIAN", "control")
        if not os.path.isfile(control):
            continue
        entry = parse_control(control)
        if entry["name"]:
            packages.append(entry)

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(packages, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    print(f"wrote {OUT} with {len(packages)} package(s)")


if __name__ == "__main__":
    main()
