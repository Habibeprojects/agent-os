#!/usr/bin/env python3
"""Shared helpers for the booklens v4 scripts: the canonical-vault check and small I/O.

The expected vault uses the PARA layout. The shelf is
`30 Resources/Book Notes/` and the declaration is `90 System/CANONICAL-VAULT.md`.

Why a declaration file rather than a marker file. A marker copied along with the vault would
pass in the wrong copy. The declaration records the vault's own absolute path; the check walks
up from the target, finds the declaration, and requires the recorded path to equal the
directory it was found in. A copied declaration records a path that no longer matches, so it
fails, and nothing is written into a stale copy (Drive syncs, backups, exports).
"""
import io
import os
import re
import sys

DECLARATION = os.path.join("90 System", "CANONICAL-VAULT.md")
SHELF = os.path.join("30 Resources", "Book Notes")
HUB_PREFIX = "\U0001F4D5"
SHELF_INDEX = "Bookshelf.md"

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except (AttributeError, ValueError):
    pass


class VaultError(Exception):
    pass


def read(path):
    with io.open(path, encoding="utf-8", errors="replace") as f:
        return f.read()


def write(path, text):
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def _same_path(a, b):
    return os.path.normcase(os.path.normpath(os.path.abspath(a))) == \
           os.path.normcase(os.path.normpath(os.path.abspath(b)))


def find_vault(target):
    """Return the canonical vault root that contains `target`, or raise VaultError."""
    here = os.path.abspath(target)
    if os.path.isfile(here):
        here = os.path.dirname(here)
    probe = here
    while True:
        decl = os.path.join(probe, DECLARATION)
        if os.path.isfile(decl):
            m = re.search(r"^vault-path:\s*(.+?)\s*$", read(decl), re.M)
            if not m:
                raise VaultError("%s has no `vault-path:` line." % decl)
            if not _same_path(m.group(1), probe):
                raise VaultError(
                    "Refusing to run. %s declares the canonical vault as\n  %s\n"
                    "but it was found in\n  %s\nThis is a copied declaration inside a "
                    "non-canonical vault." % (decl, m.group(1), probe))
            return probe
        parent = os.path.dirname(probe)
        if parent == probe:
            raise VaultError(
                "Refusing to run. No %s above\n  %s\nbooklens only writes into the canonical "
                "vault. If this is the live vault, create the declaration first." % (DECLARATION, here))
        probe = parent


def require_shelf_book(book_dir):
    """The book folder must sit directly inside 30 Resources/Book Notes of the canonical vault."""
    vault = find_vault(book_dir)
    shelf = os.path.join(vault, SHELF)
    if not _same_path(os.path.dirname(os.path.abspath(book_dir)), shelf):
        raise VaultError("Refusing to run. A book folder must live directly in\n  %s\nnot\n  %s"
                         % (shelf, os.path.abspath(book_dir)))
    return vault


def chapter_files(book_dir):
    return sorted(f for f in os.listdir(book_dir)
                  if re.match(r"^\d\d-.+\.md$", f) and not f.startswith("00-"))


def frontmatter(text):
    """Return (dict of scalar frontmatter keys, body). Lists are returned as raw strings."""
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    if not m:
        return {}, text
    fm = {}
    for line in m.group(1).splitlines():
        k = re.match(r"^([A-Za-z_-]+):\s*(.*)$", line)
        if k:
            fm[k.group(1)] = k.group(2).strip().strip('"')
    return fm, m.group(2)
