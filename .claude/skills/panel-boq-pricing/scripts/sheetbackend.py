"""One workbook interface, two backends: a Google Sheet or a local .xlsx.

The pricing engine (`find_header`, `walk`, `price_row`) never knew where its
grid came from -- it takes a list-of-lists and gives back a list-of-lists. Only
`main()` was welded to gspread. This module is that weld, made swappable:

    book = open_book("https://docs.google.com/.../d/<id>")   # Google Sheet
    book = open_book("C:/…/DS-COSTING_…_R0.xlsx")            # local workbook

Both expose the same six calls, so `fill_panel_sheet` and `detect_panel_items`
are backend-blind.

Which one you get is decided by the target itself -- a path that exists on disk
and ends .xlsx/.xlsm is a workbook, anything else is a Sheet. No flag to forget.
"""
import os
import re

_SHEET_ID_RE = re.compile(r"/d/([\w-]+)")
_XLSX_EXT = (".xlsx", ".xlsm")


def open_book(target, service_account=None):
    t = (target or "").strip().strip('"')
    if t.lower().endswith(_XLSX_EXT):
        if not os.path.exists(t):
            raise FileNotFoundError(f"No such workbook: {t}")
        return XlsxBook(t)
    return GSheetBook(t, service_account)


def col_letter(n):
    """0-based column index -> A1 letter."""
    s = ""
    while n >= 0:
        s = chr(n % 26 + 65) + s
        n = n // 26 - 1
    return s


# --------------------------------------------------------------------------
class GSheetBook:
    kind = "gsheet"

    def __init__(self, target, service_account=None):
        import sheetio
        self._sheetio = sheetio
        self.ss = sheetio.open_sheet(sheetio.get_client(service_account), target)
        self.title = self.ss.title

    def tab_names(self):
        return [w.title for w in self.ss.worksheets()]

    def read_grid(self, tab):
        return self._sheetio.read_grid(self.ss.worksheet(tab))

    def write_matrix_at(self, tab, values, start_col):
        self._sheetio.write_matrix_at(self.ss.worksheet(tab), values,
                                      col_letter(start_col))

    def write_cells(self, tab, cells):
        """cells: [(row_1based, col_0based, value), ...] -- one batch call."""
        if not cells:
            return
        self.ss.worksheet(tab).batch_update(
            [{"range": f"{col_letter(c)}{r}", "values": [[v]]}
             for r, c, v in cells], value_input_option="RAW")

    def format(self, tabs):
        import format_panel_columns as FMT
        FMT.apply(self.ss, tabs)

    def save(self):
        pass            # every write already went to the server

    def location(self):
        return f"https://docs.google.com/spreadsheets/d/{self.ss.id}"


# --------------------------------------------------------------------------
class XlsxBook:
    kind = "xlsx"

    def __init__(self, path):
        import openpyxl
        self.path = path
        # data_only=False keeps the sheet's formulas (TOTAL QTY, block subtotals)
        # alive -- reading with data_only would hand back None for every one of
        # them and saving would then erase the lot.
        self.wb = openpyxl.load_workbook(path)
        self.title = os.path.basename(path)

    def tab_names(self):
        return list(self.wb.sheetnames)

    def read_grid(self, tab):
        ws = self.wb[tab]
        return [["" if c.value is None else str(c.value) for c in row]
                for row in ws.iter_rows()]

    def write_matrix_at(self, tab, values, start_col):
        ws = self.wb[tab]
        for r, row in enumerate(values, 1):
            for c, v in enumerate(row):
                if v == "":
                    continue
                ws.cell(r, start_col + 1 + c).value = v

    def write_cells(self, tab, cells):
        """cells: [(row_1based, col_0based, value), ...]"""
        ws = self.wb[tab]
        for r, c, v in cells:
            ws.cell(r, c + 1).value = v

    def format(self, tabs):
        import format_panel_xlsx as FMTX
        FMTX.apply(self.wb, tabs)

    def save(self):
        self.wb.save(self.path)

    def location(self):
        return self.path
