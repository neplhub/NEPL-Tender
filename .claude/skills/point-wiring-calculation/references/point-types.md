# The point types and their switch kits

## THE RULE: the plate and box are sized by the module count

Learned from the Vadodara project sheet — **7 rows for 7**. Add up the modules of the
devices that sit on the board; that total picks the plate and the box.

| device | modules |
|---|---|
| switch (6A 1-way, 6A 2-way, 16A) | **1** |
| bell push | **1** |
| socket (6A or 16A) | **2** |
| fan regulator | **2** |
| DP switch | **2** |

Legrand makes plates in **1, 2, 3, 4, 6, 8, 12** modules and boxes in **1, 3, 4, 6, 8,
12**. A total that falls between them **snaps UP** — there is no 5M or 7M plate, so a
7-module board takes an 8M plate and an 8M box.

Worked against the team's own sheet:

| line | devices | modules | plate / box |
|---|---|---|---|
| 22-a light point | switch 1M | **1** | 1M plate, 1M box |
| 22-d fan point | switch 1M + regulator 2M | **3** | 3M plate, 3M box |
| 22-e 6A switch-socket | switch 1M + socket 2M | **3** | 3M plate, 3M box |
| 22-f 16A switch-socket | switch 1M + socket 2M | **3** | 3M plate, 3M box |
| 22-g bell point | bell push 1M | **1** | 1M plate, 1M box |
| 27 multi-gang board | 2 skt (4M) + 1 skt (2M) + switch (1M) | **7 → 8** | 8M plate, 8M box |

**The column a part sits in is not evidence.** The team puts the 3M box in the column
headed "1M metal box MRP". Read which PART is referenced, never the column name.

## The types

| type | recognised by | switch devices |
|---|---|---|
| `PRIMARY` | "Primary / Full Point", "point wiring", "light point" | 1 switch |
| `SECONDARY` | "Secondary / Half Point", "looped from" | **none**, unless the line names a switch |
| `TWO_WAY_LIGHT` | "Two Way Light Point" | 2-way switch, **whole board ×2** |
| `SWITCHBOARD` | "SITC", "Switchboard" | as stated, ×2 |
| `FAN` | "Fan Point" | switch + fan regulator |
| `BELL` | "Bell", "Call bell point" | bell push **only** — it is the switch |
| `EXHAUST_FAN` | "Exhaust" | switch + 6A socket |
| `AC` | "A.C. Point" | DP switch |
| `SOCKET_6A_POINT` | "6A switch socket" | 6A switch + 6A socket |
| `SOCKET_16A_POINT` | "16A switch socket" | 16A switch + 16A socket |
| `MULTI_GANG` | "N nos. of … and N nos. of …", "on one board" | read from the line |
| `MAIN_LINE` | "Cable wiring", "mains / sub-mains" | none |

## Five more rules the Vadodara sheet settled

**1. 1-way is the default.** 22-a says "One 5A switch" — no mention of two-way — and
the team used the **1-way**. Take the 2-way only when the line says so.

**2. "Two Way" means two switches.** 22-c takes the 2-way switch **×2**, and the plate
and box ×2 as well — a switch at each end. Its **run is also 2× the primary** (12 m
against a 6 m primary).

**3. A secondary point is not switched.** 22-b's switch block is completely empty; it
is operated from the primary. But if the line *does* name a switch it gets one — the
earlier BOQ's L-5 says "2 way switch to be consider". **The description governs.**

**4. The stated rating rounds UP to the part that exists.** Legrand makes no 5A and no
15A. "5A switch" → the **6A** part; "15A switch" and "5/15A socket" → the **16A** parts.
The team does this on every line.

**5. A board can have no run at all.** 22-e, 22-f and 27 have empty wire, conduit and
fitting cells — they are boards, not runs. A missing length is the right answer there,
not a failure, and only the switch block is priced.

## When the line names no wire

Point lines often state no wire size (22-a to 22-g state none). Take, in order:
the job's **primary point wire**, else the SOP house wire **1 sq.mm** — always at
reduced confidence with the assumption named. Vadodara prices every point line off its
1 sq.mm row.
