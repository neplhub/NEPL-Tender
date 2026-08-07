# clients

One folder per client. Inside each client, one folder per tender or job. Inside
each job, always the same three folders.

```
clients/<CLIENT>/<TENDER OR JOB>/
  workspace.json          client, job, the short name used in file names, and
                          the record of every version sent
  Input/                  what the client sent, exactly as received -- tender,
                          BOQ, drawings, photos. Nothing writes here.
    Vendor Quotes/        quotes we asked a vendor for during the job
  Working/                where the calculating happens, and re-happens
    Categorization/       Cables/       Termination/
    Earthing/             Panels/       Point Wiring/
  Output/                 what we send. One file per version: R0, R1, R2...
    (same six folders)
```

## The three rules

1. **All calculating happens in `Working/`.** Never in Input, never in Output.
2. **`Output/` is only filled by `promote.py`.** Nothing else writes there.
3. **A revised version is:** run the calculation again on the same Working file,
   then promote again. It becomes the next R number, and the version already sent
   stays exactly as it was.

## Starting a job

```bash
# from .claude/skills/client-workspace/scripts/
python new_job.py "<abs>/clients" "ADANI" "Adani Hyderabad R3" \
    --input "<the client's BOQ and drawings>"
```

Safe to run again — it only fills in what is missing.

## Sending a finished sheet

```bash
python promote.py "<abs>/clients/ADANI/Adani Hyderabad R3" termination
```

It picks the next R number, copies the sheet and its report under one name, and
records it in `workspace.json`.

---

**Price books are not in here.** `pricing/`, `panels/panel-master.xlsx` and every
`price-lists/` folder are shared across all clients and stay where they are.

**Jobs from before 2026-08-07 are not in here either.** They are still in
`panels/jobs/`, `Point Wiring/jobs/`, `cables/Categorized/`, `tenders/priced/` and
`tenders/categorized/`, and they stay there — several are reference files the
accuracy checks point straight at. Full detail: the `# Client workspace` section
of `CLAUDE.md`, and
`.claude/skills/client-workspace/references/workspace-layout.md`.
