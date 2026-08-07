# Confidence rules — panel pricing

Every row gets a confidence and a remark. The score is anchored to **how certain
the chosen reference is**, not to how much we would like it to be right.

| Score | Meaning | Typical case |
|---|---|---|
| **100%** | Exactly one priced part matches the stated spec | `CONTROL MCB / 6A, SP, 10 kA, C CURVE` → `A9N1P06CGN` @ ₹535 |
| **100%** | `INBUILT` — the item ships with the breaker | motor mechanism / closing coil / shunt release on an ACB → MRP 0 |
| **90%** | One part after applying a documented domain default | MCCB adjustable-vs-fixed overload: the BOM does not say, `ADJ` assumed, remark says so |
| **75%** | Several parts fit, all at the same price | price is safe, reference needs confirming |
| **75%** | Resolved, but the BOM contradicted itself | `TM BASED, WITH LSIG` — LSIG wins (only electronic does LSIG), flagged |
| **60%** | Parent breaker inferred from the feeder header text rather than a breaker row | the header is known to lie (PCC:173) |
| **50%** | Several parts fit at *different* prices | spec is under-specified; the cheapest is proposed and the alternatives listed |
| **40%** | The part is listed but this price list does not price it | ComPact NSX MCCBs — all "On Request" |
| **40%** | ACB composed from base + adder, breaking series not in the list | ENW `H` series absent; price must be confirmed |
| **REVIEW** | No match at all | accessory with no parent breaker; TeSys contactors |
| **N/A** | Out of scope — not priced, and correctly so | non-Schneider make; fabrication / labour / transport rows |

## The rule that matters

**Propose, don't assert.** Below 100% the model is still filled in — a reviewer can
act on "here is my candidate, I am 50% sure, and here are the three alternatives
with their prices"; they can do nothing with a blank cell. The confidence and the
remark carry the doubt.

The one unacceptable outcome is a **confident wrong answer**. If a row scores 100%
and disagrees with a human, that is a bug and must be investigated before shipping
the numbers — it is how MCC:185 (the `TM BASED / LSIG` contradiction) was found.

## N/A is a real answer, not a failure

~75% of a panel BOM is TEKNIC LEDs, ELMEX terminals, BRACO lugs, REPUTED CTs and
wire. No price list exists for any of them. Reporting `N/A — no price list
ingested for this make` is correct behaviour. Inventing a plausible number is not.
