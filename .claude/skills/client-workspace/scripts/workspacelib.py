"""workspacelib.py -- the one table that says where a client job's files live.

    python workspacelib.py            # self-test

Imported by `new_job.py` and `promote.py` and by NOTHING else. It is deliberately
NOT copied into the pricing skills the way `pricelib`/`panellib`/`termlib`/`pwlib`
are: every pricing script takes its paths as arguments and does not know or care
where a job sits, and that is the reason this whole layout costs no engine change.
Teaching them the layout would throw that away -- and would break the jobs that
stay in the old folders, and the accuracy gates that point at fixed reference
files outside `clients/`.

The layout:

    clients/<CLIENT>/<JOB>/
      workspace.json          this file's business
      Input/                  the client's own bytes, verbatim. Nothing writes here.
        Vendor Quotes/        quotes we asked a vendor for during the job
      Working/<Category>/     where every calculation actually runs
      Output/<Category>/      the frozen deliverable, one file per revision
"""
from __future__ import annotations

import json
import os
import re
from datetime import datetime

SCHEMA = 1

# The six kinds of work. Slug (what you type) -> folder name (what gets created).
# The folder name for point wiring keeps the space and title case, matching the
# repo's own `Point Wiring/` -- CLAUDE.md warns that two folders differing only by
# a space and a hyphen is a Windows trap, so there is exactly one spelling here.
CATEGORIES = {
    "categorization": "Categorization",
    "cables": "Cables",
    "termination": "Termination",
    "earthing": "Earthing",
    "panels": "Panels",
    "point-wiring": "Point Wiring",
}

# Folder name -> the token that starts a finished file's name.
# `DS-COSTING` is the team's own word and is left exactly as it is.
ARTEFACTS = {
    "Categorization": "CATEGORIZED",
    "Cables": "CABLE-PRICING",
    "Termination": "GLAND-PRICING",
    "Earthing": "EARTHING",
    "Panels": "DS-COSTING",
    "Point Wiring": "POINT-WIRING",
}

# Sub-folders inside Input/. `Vendor Quotes` is new: the categorization step routes
# rows to "Action-2 (Vendor Quotation)" and the answers had nowhere to be filed.
INPUT_SUBFOLDERS = ("Vendor Quotes",)

# Names that mean "this is not a deliverable" wherever they appear in a path.
BACKUP_DIR = "_backups"

MAX_CLIENT = 24
MAX_JOB = 40
MAX_SLUG = 20
# Windows stops at 260 characters unless long paths are switched on. Warn well
# before that, because the longest thing appended later is a timestamped backup
# name inside Working/<Category>/_backups/.
WARN_ROOT_LEN = 120

DO_NOT_EDIT = """# Output -- do not edit, do not save into

Everything in here was put here by `promote.py`, and every file is a version we
sent (or are about to send). Nothing else may write into this folder.

If a number is wrong, fix it in `Working/<Category>/`, run the calculation again,
then promote again -- that becomes the next R number and leaves the version we
already sent intact.
"""


# --------------------------------------------------------------------------
# names
# --------------------------------------------------------------------------

def slugify(name, cap=MAX_SLUG):
    """A short, stable token for file names: capitals, dashes, no spaces.

    Fixed ONCE when the job is created and stored in workspace.json, because
    deriving it fresh each time is how `DHIPL-VASAI SITE IT PANEL` became
    `DHIPL-VASAI` between R1 and R2 of the same job.
    """
    s = re.sub(r"[^A-Za-z0-9]+", "-", (name or "").upper()).strip("-")
    if len(s) <= cap:
        return s
    cut = s[:cap]
    # Prefer a whole word, but never return something uselessly short.
    if "-" in cut[1:] and cut.rfind("-") >= cap // 2:
        cut = cut[:cut.rfind("-")]
    return cut.strip("-")


def resolve_category(text):
    """Accept 'point-wiring', 'Point Wiring', 'POINT WIRING' -> 'Point Wiring'.

    Refuses anything else rather than creating the folder. Windows opens
    `Working/Panels` and `Working/panels` as the same folder but a Drive sync
    would fork them, so there is one spelling and it comes from this table.
    """
    t = re.sub(r"[^a-z0-9]+", "-", (text or "").strip().lower()).strip("-")
    if t in CATEGORIES:
        return CATEGORIES[t]
    for slug, disp in CATEGORIES.items():
        if t == re.sub(r"[^a-z0-9]+", "-", disp.lower()).strip("-"):
            return disp
    raise ValueError(
        f"unknown kind of work: {text!r}. One of: "
        + ", ".join(sorted(CATEGORIES)))


def artefact_for(category):
    return ARTEFACTS[resolve_category(category)]


def revision_name(artefact, slug, rev, ext=".xlsx"):
    return f"{artefact}_{slug}_R{rev}{ext}"


_REV_RE_CACHE = {}


def parse_revision(filename, artefact, slug):
    """R number out of a finished file's name, or None if it is not one of ours.

    Deliberately strict: `DS-COSTING_KIRAN-GEMS_R2-GA.xlsx` does NOT parse. The
    old `R2-GA` name is exactly the drift this is meant to stop -- what is in a
    sheet is visible from its tabs and does not belong in the version number.
    """
    key = (artefact, slug)
    if key not in _REV_RE_CACHE:
        _REV_RE_CACHE[key] = re.compile(
            r"^" + re.escape(f"{artefact}_{slug}_R") + r"(\d+)\.xlsx$",
            re.IGNORECASE)
    m = _REV_RE_CACHE[key].match(os.path.basename(filename or ""))
    return int(m.group(1)) if m else None


def next_revision(out_dir, artefact, slug):
    """One past the highest R number already in Output. First one is R0."""
    seen = [r for r in (parse_revision(n, artefact, slug)
                        for n in _listdir(out_dir)) if r is not None]
    return max(seen) + 1 if seen else 0


def _listdir(path):
    try:
        return os.listdir(path)
    except OSError:
        return []


# --------------------------------------------------------------------------
# the job folder
# --------------------------------------------------------------------------

def job_root(clients_root, client, job):
    return os.path.join(clients_root, client, job)


def category_dir(root, kind, category):
    """kind is 'Working' or 'Output'."""
    return os.path.join(root, kind, resolve_category(category))


def expected_dirs(root, categories=None):
    """Every folder a job should have, in creation order."""
    cats = [resolve_category(c) for c in (categories or CATEGORIES.values())]
    dirs = [os.path.join(root, "Input")]
    dirs += [os.path.join(root, "Input", s) for s in INPUT_SUBFOLDERS]
    for kind in ("Working", "Output"):
        dirs.append(os.path.join(root, kind))
        dirs += [os.path.join(root, kind, c) for c in cats]
    return dirs


def is_backup_path(path):
    parts = os.path.normpath(path or "").replace("\\", "/").split("/")
    return BACKUP_DIR in parts


def excel_lock_for(path):
    """The `~$name.xlsx` Excel leaves beside an open workbook, or None.

    Worth checking before copying anything: `shutil.copy2` succeeds against
    Excel's share-read lock, so promoting an open workbook silently freezes the
    last SAVED state into a quote while the real edits sit unsaved in memory.
    """
    d, n = os.path.split(os.path.abspath(path or ""))
    lock = os.path.join(d, "~$" + n)
    return lock if os.path.exists(lock) else None


def path_warnings(root):
    """Non-fatal things about this path that bite on Windows later."""
    out = []
    n = len(os.path.abspath(root))
    if n > WARN_ROOT_LEN:
        out.append(
            f"the job folder path is {n} characters. Windows stops at 260 and "
            f"backup file names add ~60 more -- consider a shorter job name.")
    return out


# --------------------------------------------------------------------------
# workspace.json
# --------------------------------------------------------------------------

def manifest_path(root):
    return os.path.join(root, "workspace.json")


def new_manifest(client, job, slug=None, kind="TENDER", categories=None):
    return {
        "schema": SCHEMA,
        "client": client,
        "job": job,
        "slug": slug or slugify(job),
        "kind": kind,
        "created": datetime.now().strftime("%Y-%m-%d"),
        "categories": [resolve_category(c)
                       for c in (categories or CATEGORIES.values())],
        "profiles": {},
        "revisions": [],
    }


def read_manifest(root):
    p = manifest_path(root)
    if not os.path.exists(p):
        return None
    with open(p, "r", encoding="utf-8") as fh:
        return json.load(fh)


def write_manifest(root, man):
    with open(manifest_path(root), "w", encoding="utf-8") as fh:
        json.dump(man, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    return manifest_path(root)


def add_revision(man, category, artefact, rev, source, xlsx, report=None,
                 note=None):
    """Append one sent version to the ledger. Paths are stored job-relative."""
    man.setdefault("revisions", []).append({
        "category": resolve_category(category),
        "artefact": artefact,
        "rev": rev,
        "date": datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
        "source": source,
        "file": xlsx,
        "report": report,
        "note": note,
    })
    return man


def rel_to_job(root, path):
    try:
        return os.path.relpath(path, root).replace("\\", "/")
    except ValueError:          # different drive
        return path.replace("\\", "/")


# --------------------------------------------------------------------------
# self-test
# --------------------------------------------------------------------------

def _selftest():
    ok = fail = 0

    def chk(label, got, want):
        nonlocal ok, fail
        if got == want:
            ok += 1
        else:
            fail += 1
            print(f"  FAIL {label}: got {got!r}, want {want!r}")

    def raises(label, fn):
        nonlocal ok, fail
        try:
            fn()
        except Exception:
            ok += 1
            return
        fail += 1
        print(f"  FAIL {label}: expected a refusal, got none")

    # -- the tables agree with each other -----------------------------------
    chk("every category has an artefact",
        sorted(ARTEFACTS), sorted(CATEGORIES.values()))
    chk("artefacts are unique",
        len(set(ARTEFACTS.values())), len(ARTEFACTS))
    chk("six kinds of work", len(CATEGORIES), 6)

    # -- slugs: the real names on disk today --------------------------------
    chk("slug KIRAN GEMS", slugify("KIRAN GEMS"), "KIRAN-GEMS")
    chk("slug Sachin Info - 1", slugify("Sachin Info - 1"), "SACHIN-INFO-1")
    chk("slug IMCC PANEL", slugify("IMCC PANEL"), "IMCC-PANEL")
    chk("slug Gopin", slugify("Gopin"), "GOPIN")
    chk("slug 100TPM", slugify("100TPM"), "100TPM")
    # the one that drifted between R1 and R2 -- now it is cut once, the same way
    chk("slug long name is cut at a word",
        slugify("DHIPL-VASAI SITE IT PANEL"), "DHIPL-VASAI-SITE-IT")
    chk("slug never ends in a dash",
        slugify("Adani Hyderabad ELV -- ").endswith("-"), False)
    chk("slug drops punctuation",
        slugify("BOQ for Electrical & ELV, R3"), "BOQ-FOR-ELECTRICAL")

    # -- categories ---------------------------------------------------------
    chk("slug form", resolve_category("point-wiring"), "Point Wiring")
    chk("display form", resolve_category("Point Wiring"), "Point Wiring")
    chk("shouting form", resolve_category("POINT WIRING"), "Point Wiring")
    chk("spaced form", resolve_category(" cables "), "Cables")
    raises("unknown kind refused", lambda: resolve_category("Glands"))
    raises("empty kind refused", lambda: resolve_category(""))
    chk("termination -> GLAND-PRICING",
        artefact_for("termination"), "GLAND-PRICING")
    chk("panels keep the team's own word",
        artefact_for("Panels"), "DS-COSTING")

    # -- revision names -----------------------------------------------------
    chk("first name", revision_name("GLAND-PRICING", "ADANI-HYD", 0),
        "GLAND-PRICING_ADANI-HYD_R0.xlsx")
    chk("report shares the stem",
        revision_name("EARTHING", "X", 2, ".md"), "EARTHING_X_R2.md")
    chk("parse own name",
        parse_revision("GLAND-PRICING_ADANI-HYD_R7.xlsx",
                       "GLAND-PRICING", "ADANI-HYD"), 7)
    chk("parse is case-insensitive",
        parse_revision("gland-pricing_adani-hyd_r7.xlsx",
                       "GLAND-PRICING", "ADANI-HYD"), 7)
    chk("another job's file is not ours",
        parse_revision("GLAND-PRICING_OTHER_R1.xlsx",
                       "GLAND-PRICING", "ADANI-HYD"), None)
    chk("another kind of work is not ours",
        parse_revision("EARTHING_ADANI-HYD_R1.xlsx",
                       "GLAND-PRICING", "ADANI-HYD"), None)
    # the two real oddities on disk today, both correctly refused
    chk("R2-GA does not parse",
        parse_revision("DS-COSTING_DHIPL_R2-GA.xlsx", "DS-COSTING", "DHIPL"),
        None)
    chk("an ad-hoc backup suffix does not parse",
        parse_revision("DS-COSTING_X_R0_backup-pre-GA-restyle.xlsx",
                       "DS-COSTING", "X"), None)
    chk("a working file has no R and does not parse",
        parse_revision("DS-COSTING_X.xlsx", "DS-COSTING", "X"), None)

    # -- backup / lock guards ----------------------------------------------
    chk("backup path spotted",
        is_backup_path(r"c:\j\Working\Earthing\_backups\a.xlsx"), True)
    chk("backup path spotted with slashes",
        is_backup_path("c:/j/Working/Earthing/_backups/a.xlsx"), True)
    chk("ordinary path is not a backup",
        is_backup_path(r"c:\j\Working\Earthing\a.xlsx"), False)
    chk("a folder merely mentioning backup is not one",
        is_backup_path("c:/j/Working/Cables/my_backups_notes.xlsx"), False)

    # -- folders ------------------------------------------------------------
    root = os.path.join("c:", "clients", "ADANI", "JOB")
    dirs = expected_dirs(root)
    chk("Input, its sub-folder, 2 kinds x (itself + 6) = 17",
        len(dirs), 1 + len(INPUT_SUBFOLDERS) + 2 * (1 + 6))
    chk("vendor quotes folder is inside Input",
        os.path.join(root, "Input", "Vendor Quotes") in dirs, True)
    chk("point wiring folder keeps its space",
        os.path.join(root, "Working", "Point Wiring") in dirs, True)
    chk("a job can be scaffolded for fewer kinds",
        len(expected_dirs(root, ["cables"])), 1 + len(INPUT_SUBFOLDERS) + 4)
    chk("category_dir resolves a slug",
        category_dir(root, "Working", "point-wiring"),
        os.path.join(root, "Working", "Point Wiring"))

    # -- manifest -----------------------------------------------------------
    man = new_manifest("ADANI", "Adani Hyderabad R3")
    chk("manifest slug is derived once",
        man["slug"], "ADANI-HYDERABAD-R3")
    chk("manifest starts empty", man["revisions"], [])
    chk("manifest carries all six", len(man["categories"]), 6)
    add_revision(man, "termination", "GLAND-PRICING", 0,
                 "Working/Termination/a.xlsx",
                 "Output/Termination/GLAND-PRICING_X_R0.xlsx")
    chk("one revision recorded", len(man["revisions"]), 1)
    chk("revision names its kind of work",
        man["revisions"][0]["category"], "Termination")
    chk("job-relative paths",
        rel_to_job(r"c:\j", r"c:\j\Working\Cables\a.xlsx"),
        "Working/Cables/a.xlsx")

    # -- path length --------------------------------------------------------
    chk("a sane path warns about nothing", path_warnings(root), [])
    chk("a silly path warns once",
        len(path_warnings(os.path.join(root, "x" * 200))), 1)

    print(f"workspacelib self-test: {ok}/{ok + fail}")
    return 0 if not fail else 1


if __name__ == "__main__":
    raise SystemExit(_selftest())
