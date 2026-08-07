# Calculation workbook vs the point-wiring price book

- workbook : `Calculation sheet for point wiring.xlsx` (sheet WORKING)
- price book: `point-wiring-master.xlsx`

## Havells wire, per metre

| item | workbook cell | workbook | price book | change |
|---|---|---|---|---|
| 1.0 sq.mm  (FR, =5690/180) | Q3 | 31.61 | 31.61 | unchanged |
| 1.5 sq.mm  (FR, =8300/180) | Q4 | 46.11 | 46.11 | unchanged |
| 2.5 sq.mm  (FR-LSH, hardcoded 76.0833) | Q5 | 76.08 | 76.08 | unchanged |
| 4.0 sq.mm  (FR, =20300/180) | Q6 | 112.78 | 112.78 | unchanged |
| 6.0 sq.mm  (FR, =30440/180) | Q7 | 169.11 | 169.11 | unchanged |

## Precision conduit, per metre

| item | workbook cell | workbook | price book | change |
|---|---|---|---|---|
| 25 mm conduit LMS | I10 | 30.75 | **32.75** | +6.5% |
| 25 mm conduit MMS | I12 | 35.25 | **37.50** | +6.4% |

## Precision conduit accessories, each

| item | workbook cell | workbook | price book | change |
|---|---|---|---|---|
| 25 mm saddle | I3 | 40.00 | **10.00** | -75.0% |
| 25 mm bend | I4 | 40.00 | **15.00** | -62.5% |
| 25 mm 4-way junction box | I5 | 40.00 | **40.75** | +1.9% |
| 25 mm coupler | I6 | 40.00 | **8.00** | -80.0% |
| 25 mm 1-way junction box | I7 | 40.00 | **46.50** | +16.2% |
| 25 mm 2-way junction box | I8 | 40.00 | **32.00** | -20.0% |
| 25 mm 3-way junction box | I9 | 40.00 | **36.75** | -8.1% |

## Legrand Myrius, each

| item | workbook cell | workbook | price book | change |
|---|---|---|---|---|
| 6A switch 1 way 1M | Z3 | 148.00 | **160.00** | +8.1% |
| 6A switch 2 way 1M | Z4 | 292.00 | 292.00 | unchanged |
| 6A socket 2M | Z5 | 238.00 | **278.00** | +16.8% |
| 6/16A socket 2M | Z6 | 506.00 | **592.00** | +17.0% |
| 16A switch with indicator | Z7 | 418.00 | **468.00** | +12.0% |
| 6A bell push 1M | Z8 | 290.00 | **326.00** | +12.4% |
| fan regulator 100 W | Z9 | 1,144.00 | **1,340.00** | +17.1% |
| 20A DP AC switch | Z10 | 748.00 | **838.00** | +12.0% |
| blanking plate 1M | Z12 | 54.00 | **62.00** | +14.8% |
| 1M cover plate | AF3 | 258.00 | **248.00** | -3.9% |
| 2M cover plate | AF4 | 220.00 | **258.00** | +17.3% |
| 3M cover plate | AF5 | 232.00 | **272.00** | +17.2% |
| 1/2M metal box | AL3 | 170.00 | 170.00 | unchanged |
| 3M metal box | AL4 | 150.00 | **170.00** | +13.3% |

## What the workbook prices and this book deliberately does not

| item | workbook cell | workbook | why not in the book |
|---|---|---|---|
| 25 mm conduit (MS) | J11 | 106.00 | metal conduit, brand BEC/AKG -- no price list exists, so nothing here may answer for it |
| 25 mm conduit (GI) | I13 | 280.00 | metal conduit, brand BEC/AKG -- no price list exists, so nothing here may answer for it |

## Summary

- **21** figures have moved since the workbook was typed
- 7 are unchanged
- 0 could not be matched to a part in the book

Every 'price book' figure above is the printed list price, undiscounted. Note that the three suppliers print three different KINDS of price -- Havells a list price before GST, Legrand an MRP already including GST, Precision a rate whose basis the document does not state -- so they must not be compared or added without converting.
