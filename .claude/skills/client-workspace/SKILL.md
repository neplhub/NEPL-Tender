---
name: client-workspace
description: >-
  Set up the folder for a new client job, and send a finished sheet from Working
  to Output as the next version. Use whenever the user says "new job for
  <client>", "new client", "start a new tender", "set up the job folder", "create
  the client folder", or, at the other end, "promote this", "send this one",
  "finalize the gland sheet", "this is ready to go out", "make this R1". Owns the
  standard layout every pricing skill files its work into --
  clients/<CLIENT>/<JOB>/Input, Working and Output -- and the running record of
  which versions were sent and when. It does no pricing itself.
---

# Client workspace

One folder per client job, the same three folders every time, so a tender is in
one place instead of spread across `tenders/`, `panels/jobs/`, `Point Wiring/jobs/`
and `cables/Categorized/`. This skill only makes folders and copies finished
files; the five pricing categories do the actual work.

## The layout

```
clients/<CLIENT>/<TENDER OR JOB>/
  workspace.json       client, job, the short name used in file names, and the
                       list of every version sent
  Input/               what the client sent, exactly as received. Nothing
                       writes here -- it is the record of what we were given.
    Vendor Quotes/     quotes we asked a vendor for during the job
  Working/<kind>/      where every calculation actually runs, and re-runs
                       `_backups/` appears here on its own, which is correct
  Output/<kind>/       what we send. One file per version, R0, R1, R2...
```

`<kind>` is one of six, and the folder names are fixed:
`Categorization`, `Cables`, `Termination`, `Earthing`, `Panels`, `Point Wiring`.

## Paths (this project)
- All client jobs: `clients/`
- Scripts: `.claude/skills/client-workspace/scripts/`
- Run them from the scripts/ dir (so `import workspacelib` works), passing
  absolute paths.
- Price books are **not** here. `pricing/*.xlsx`, `panels/panel-master.xlsx` and
  every `price-lists/` folder are shared across all clients and stay where they
  are.

## The three rules

1. **Every calculation runs on the copy in `Working/<kind>/`.** Never on `Input/`,
   never on `Output/`. Several pricing scripts edit a sheet directly and rewrite
   their own columns each run -- that is correct, and Working is where it belongs.
2. **`Output/` is written by `promote.py` and by nothing else.** A file in Working
   carries no version number; version numbers exist only in Output.
3. **A revised version is: run the calculation again on the same Working file,
   then promote again.** It becomes the next R number. Working holds one live
   sheet per kind of work; Output builds up the history.

## Commands

```bash
# from .claude/skills/client-workspace/scripts/
python workspacelib.py                                  # self-test, 45 checks

# start a job -- safe to run again, only fills in what is missing
python new_job.py "<abs>/clients" "<CLIENT>" "<TENDER OR JOB>" \
    [--slug SHORTNAME] [--kind TENDER|JOB] [--categories cables,panels] \
    [--input "<a client file or folder>" ...] [--dry-run]

# send a finished sheet -- works out the next R number itself
python promote.py "<abs>/clients/<CLIENT>/<JOB>" <kind of work> \
    [--file "<the sheet>"] [--report "<the report>"] [--note "..."] [--dry-run]
```

## Procedure

**Starting a job**
1. Ask the client name and what the job is called, if not already clear.
2. Run `new_job.py`. Pass the client's files with `--input` and they land in
   `Input/` for you.
3. Tell the user the short name it picked -- that is what appears in every
   finished file name from now on.

**Sending a finished sheet**
1. Check the calculation is done and its gates passed. Promoting is the act of
   saying "this is what we send".
2. Run `promote.py` for that kind of work. It finds the sheet and its report,
   picks the next R number, copies both under one name, and records it.
3. Tell the user which R number it became and where it is.

## Rules & guardrails

- **Never write into `Output/` by hand or with any other script.** If a number is
  wrong, fix it in Working, re-run the calculation, promote again. The version
  already sent stays intact -- that is the whole point of keeping them.
- **The short name is fixed once**, when the job is created, and stored in
  `workspace.json`. Do not re-derive it per run: the same panel job is called
  `DHIPL-VASAI SITE IT PANEL` in one old version and `DHIPL-VASAI` in the next,
  and that is exactly what this prevents.
- **No tags on a version number.** `R2`, never `R2-GA`. What is in a sheet is
  visible from its tabs.
- **A report always travels with its sheet**, under the same name. Sending numbers
  without the reasoning behind them is the failure this whole system exists to
  avoid. `promote.py` warns loudly when it cannot find one.
- **`promote.py` refuses rather than guessing**: a sheet open in Excel (copying it
  would send the last saved state, not what is on screen), a file inside a
  `_backups` folder, an unknown kind of work, or two sheets in one Working folder
  with no `--file` to say which.
- **Jobs made before 2026-08-07 stay where they are** -- `panels/jobs/`,
  `Point Wiring/jobs/`, `cables/Categorized/`, `tenders/priced/`. Do not migrate
  them. Several are reference files that accuracy checks in four skills point
  straight at, and two of them hold a job that was still being worked on. See the
  frozen-folders list in `CLAUDE.md`.
- **`workspace.json` is not point wiring's `job.json`.** That one records pricing
  answers (which pipe, the lumpsum, vendor rates) and keeps its own name inside
  `Working/Point Wiring/`. This one records where things live and what was sent.
- Long paths bite on Windows. `new_job.py` caps the client and job names and warns
  when the folder path is getting long.

`references/workspace-layout.md` has a full worked example of a tender that
touches all five kinds of pricing, and says which file goes in which folder.
