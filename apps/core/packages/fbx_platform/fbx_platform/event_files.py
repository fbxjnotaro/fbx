from __future__ import annotations

import csv
import io
import zipfile
from datetime import date, datetime
from typing import Any, NamedTuple

from openpyxl import Workbook, load_workbook

from fbx_platform.event_input import EVENT_COLUMNS, EventInputError, RowError

MAX_ROWS = 500
SHEET_NAME = "events"
_MAGIC = "#FBX_EVENTS"
# Files made before free_offer existed.
_COLUMNS_WITHOUT_OFFER = tuple(column for column in EVENT_COLUMNS if column != "free_offer")


class SheetRow(NamedTuple):
    sheet_row: int
    values: dict[str, Any]

TEMPLATE_EXAMPLE: dict[str, str] = {
    "external_id": "lake-yoga-2027-06-05",
    "source_locale": "en",
    "title": "Morning yoga by the lake",
    "description": "All levels welcome. Bring a mat.",
    "location": "Seequai, Rapperswil-Jona",
    "latitude": "47.2267",
    "longitude": "8.8184",
    "from_datetime": "2027-06-05T08:00",
    "to_datetime": "2027-06-05T09:00",
    "timezone": "Europe/Zurich",
    "is_all_day": "0",
    "price_cents": "0",
    "currency": "CHF",
    "member_limit": "20",
    "is_public": "1",
    "kind": "wellness",
    "tags": "yoga;outdoor",
    "free_entry": "1",
    "free_food": "0",
    "free_drink": "1",
    "free_offer": "Free tea after the class, while supplies last.",
    "source_name": "",
    "source_url": "",
    "organizer_email": "",
    "commission_bps": "0",
    "recurrence_rule": "",
    "active": "1",
}

def _fail(message: str, row: int | None = None) -> EventInputError:
    return EventInputError([RowError(row=row, field=None, message=message)])


def read_event_file(filename: str, content: bytes) -> list[SheetRow]:
    name = filename.lower()
    if name.endswith(".csv"):
        lines = _csv_lines(content)
    elif name.endswith(".xlsx"):
        lines = _xlsx_lines(content)
    else:
        raise _fail("Upload a .csv or .xlsx file")
    return _table_rows(lines)


def _csv_lines(content: bytes) -> list[tuple[int, list[str]]]:
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise _fail("Save the CSV as UTF-8") from None
    return list(enumerate(csv.reader(io.StringIO(text)), start=1))


def _xlsx_lines(content: bytes) -> list[tuple[int, list[str]]]:
    try:
        workbook = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    except (zipfile.BadZipFile, KeyError, OSError):
        raise _fail("Could not read this Excel file") from None
    if SHEET_NAME not in workbook.sheetnames:
        raise _fail(f"The workbook needs a sheet named '{SHEET_NAME}'")
    sheet = workbook[SHEET_NAME]
    lines = [
        (number, [_cell_text(value) for value in values])
        for number, values in enumerate(sheet.iter_rows(values_only=True), start=1)
    ]
    workbook.close()
    return lines


def _cell_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def _table_rows(lines: list[tuple[int, list[str]]]) -> list[SheetRow]:
    lines = [
        (number, [cell.strip() for cell in cells])
        for number, cells in lines
        if any(cell.strip() for cell in cells)
    ]
    file_timezone = None
    if lines and lines[0][1][0].startswith(_MAGIC):
        _, magic = lines.pop(0)
        settings = dict(part.split("=", 1) for part in magic[1:] if "=" in part)
        file_timezone = settings.get("timezone")
    if not lines:
        raise _fail("The file has no header row")

    header_row, header = lines.pop(0)
    while header and not header[-1]:
        header.pop()
    if tuple(header) not in (EVENT_COLUMNS, _COLUMNS_WITHOUT_OFFER):
        missing = [column for column in EVENT_COLUMNS if column not in header]
        unexpected = [column for column in header if column not in EVENT_COLUMNS]
        details = "".join(
            f" {label}: {', '.join(columns)}."
            for label, columns in (("Missing", missing), ("Unexpected", unexpected))
            if columns
        )
        raise _fail(f"Columns must match the template exactly.{details or ' Check the order.'}", header_row)
    if not lines:
        raise _fail("The file has no event rows")
    if len(lines) > MAX_ROWS:
        raise _fail(f"Import at most {MAX_ROWS} events per file")

    rows: list[SheetRow] = []
    for number, cells in lines:
        raw = {column: cell for column, cell in zip(header, cells) if cell}
        if file_timezone and "timezone" not in raw:
            raw["timezone"] = file_timezone
        rows.append(SheetRow(sheet_row=number, values=raw))
    return rows


def template_csv() -> bytes:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(EVENT_COLUMNS)
    writer.writerow([TEMPLATE_EXAMPLE[column] for column in EVENT_COLUMNS])
    return buffer.getvalue().encode("utf-8")


def template_xlsx() -> bytes:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = SHEET_NAME
    sheet.append(EVENT_COLUMNS)
    sheet.append([_typed(TEMPLATE_EXAMPLE[column]) for column in EVENT_COLUMNS])
    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def _typed(text: str) -> int | float | str | None:
    """Numbers as numbers so Excel does not flag 'number stored as text'."""
    if not text:
        return None
    for cast in (int, float):
        try:
            return cast(text)
        except ValueError:
            pass
    return text
