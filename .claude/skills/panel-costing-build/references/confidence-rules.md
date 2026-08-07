# Confidence and Basis

Every row carries **both**. The confidence says how sure we are; the **Basis**
says *why the row is there at all* — in one line, even at 100%.

## Confidence

| | Meaning | Typical case |
|---|---|---|
| `100%` | The client stated it. | A feeder block header: `client stated: 14 x 63A FP MCB` |
| `90%` | An unambiguous kit component. | `SPREADER LINK` under an MCCB; a wire size with an exact precedent |
| `75%` | Sized from a parametric table. | `2.2KW DOL → 16A MCB` |
| `60%` | Derived arithmetically, or sized from a *nearby* precedent. | `115 kVAr → 200A TP`; "no 315A precedent — sized from the nearest observed (320A)" |
| `REVIEW` | Not derivable. Say so. | No fault level; no kit for the device; the reference sheets disagree about the row |

## Basis

The Basis is what makes a 200-row sheet reviewable. Four shapes:

- `client stated: 5 x 125A FP MCCB (Ventilation Panel, STP-Panel, ...)`
- `auto: standard accessory of the 320A FP MCCB`
- `sized from the 63A feeder` / `no 315A precedent - sized from the nearest observed (320A)`
- `derived: 115 kVAr draws 160A; 1.1x -> next frame = 200A`

A reviewer can act on any of those. They can do nothing with a bare number.

## Propose, don't assert

Below 100% the row is still **filled in**. A low score with a clear reason is a
good outcome; a **confident wrong row is the only unacceptable one**.

The two places we deliberately refuse to propose at all:

- **No fault level (kA)** → the breaker DESCRIPTION is incomplete and every
  affected row is REVIEW. A wrong kA is a wrong breaker.
- **No kit for the device** → the block header is emitted with REVIEW and a basis
  naming the gap. The ATS appears in exactly one workbook in the whole corpus;
  borrowing an MCCB kit for it would look plausible and be wrong.

## REVIEW is a real answer, not a failure

A large part of any panel is genuinely undecidable from a client's feeder list:
the capacitor-stage LED colours (the reference sheets contradict themselves
*within one tab*), the phase barrier on an incomer (author's discretion), the
vacant-way count and the C-channel lump on the GA tab (commercial calls in
the team's own sheets).

Inventing a number for those is the failure. Naming them is the product.

## The GA ladder (since 2026-07-16)

The GENERAL block's quantities now come off the **generated GA tab**
(`panel-ga-build`), live-linked, with their own rung meanings:

| | Meaning |
|---|---|
| `100%` | stated in the job's `ga` block / by the client |
| `90%` | dims confirmed; or a house rule with exact precedent (bar choice at these amps, wiring uplift, MCB ₹/pole) |
| `75%` | synthesized within precedent (proposed layout; nearest-amps bar or labour rate) |
| `REVIEW` | judgment calls (vacant ways, C-channel, enclosure-kg outside the band, unknown labour band) and every engineering flag (short-circuit check, full-neutral policy, transport split) |

Same principle throughout: the GA tab **proposes with a basis**; the flags
mark what an engineer must confirm. A confident wrong busbar is the only
unacceptable outcome.
