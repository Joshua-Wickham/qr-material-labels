"""QR code material labels: build the payload, print the labels, validate scans.

Each label carries a compact, pipe-delimited payload that a handheld scanner
reads in one pass, instead of an operator keying item, lot and quantity:

    MAT1|<item>|<lot>|<qty>|<uom>|<locator>|<received YYYY-MM-DD>|<check>

The last field is a check value (CRC-32 of the other fields), so a
damaged or hand-edited label is rejected at scan time rather than posting a
bad transaction to the ERP.

Usage:
    python src/labels.py print data/materials.csv --out docs/labels.pdf
    python src/labels.py check "MAT1|MAT-10001|L245001|25|KG|A-01-1|2026-12-07|A310FB5C"
"""

from __future__ import annotations

import argparse
import csv
import zlib
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from reportlab.graphics import renderPDF
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas

VERSION = "MAT1"
SEP = "|"


class LabelError(ValueError):
    """Raised when a scanned payload is not a valid material label."""


@dataclass(frozen=True)
class Material:
    item: str
    lot: str
    qty: float
    uom: str
    locator: str
    received: date
    description: str = ""

    def fields(self) -> list[str]:
        qty = f"{self.qty:g}"
        return [VERSION, self.item, self.lot, qty, self.uom, self.locator, self.received.isoformat()]


def checksum(fields: list[str]) -> str:
    return f"{zlib.crc32(SEP.join(fields).encode()):08X}"


def encode(m: Material) -> str:
    for f in m.fields():
        if SEP in f:
            raise LabelError(f"field contains the separator '{SEP}': {f!r}")
    f = m.fields()
    return SEP.join(f + [checksum(f)])


def decode(payload: str) -> Material:
    parts = payload.strip().split(SEP)
    if len(parts) != 8 or parts[0] != VERSION:
        raise LabelError("not a material label (wrong format or version)")
    *fields, check = parts
    if checksum(fields) != check.upper():
        raise LabelError("check value does not match - label is damaged or was edited")
    _, item, lot, qty, uom, locator, received = fields
    try:
        q = float(qty)
        d = date.fromisoformat(received)
    except ValueError as e:
        raise LabelError(f"bad quantity or date: {e}") from None
    if q <= 0:
        raise LabelError("quantity must be positive")
    return Material(item, lot, q, uom, locator, d)


def validate_against_master(m: Material, master: dict[str, dict]) -> list[str]:
    """Business checks a scan must pass before it is posted to the ERP."""
    problems = []
    rec = master.get(m.item)
    if rec is None:
        problems.append(f"item {m.item} is not in the item master")
    else:
        if rec["uom"] != m.uom:
            problems.append(f"UOM {m.uom} does not match item master UOM {rec['uom']}")
        if rec.get("lot_controlled") == "Y" and not m.lot:
            problems.append("item is lot controlled but the label has no lot")
    return problems


def read_materials(path: Path) -> list[Material]:
    with path.open(newline="") as f:
        return [Material(r["item"], r["lot"], float(r["qty"]), r["uom"], r["locator"],
                         date.fromisoformat(r["received"]), r.get("description", "")) for r in csv.DictReader(f)]


def print_labels(materials: list[Material], out: Path) -> None:
    """4 x 2 inch thermal-printer labels, one per page (standard Zebra stock)."""
    w, h = 4 * inch, 2 * inch
    out.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(out), pagesize=(w, h))
    c.setTitle("Material labels")
    for m in materials:
        payload = encode(m)
        qr = QrCodeWidget(payload, barLevel="M")
        x0, y0, x1, y1 = qr.getBounds()
        size = 1.7 * inch
        d = Drawing(size, size, transform=[size / (x1 - x0), 0, 0, size / (y1 - y0), 0, 0])
        d.add(qr)
        renderPDF.draw(d, c, 0.1 * inch, 0.15 * inch)

        x = 1.95 * inch
        c.setFont("Helvetica-Bold", 14)
        c.drawString(x, h - 0.38 * inch, m.item)
        c.setFont("Helvetica", 8)
        c.drawString(x, h - 0.55 * inch, (m.description or "")[:30])
        rows = [("LOT", m.lot), ("QTY", f"{m.qty:g} {m.uom}"), ("LOC", m.locator), ("RCVD", m.received.isoformat())]
        for i, (k, v) in enumerate(rows):
            y = h - (0.85 + 0.25 * i) * inch
            c.setFont("Helvetica", 7)
            c.drawString(x, y, k)
            c.setFont("Helvetica-Bold", 11)
            c.drawString(x + 0.38 * inch, y, v)
        c.setLineWidth(0.5)
        c.rect(0.04 * inch, 0.04 * inch, w - 0.08 * inch, h - 0.08 * inch)
        c.showPage()
    c.save()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("print", help="print labels for every row of a materials CSV")
    p.add_argument("csv", type=Path)
    p.add_argument("--out", type=Path, default=Path("docs/labels.pdf"))
    k = sub.add_parser("check", help="validate one scanned payload")
    k.add_argument("payload")
    a = ap.parse_args()
    if a.cmd == "print":
        mats = read_materials(a.csv)
        print_labels(mats, a.out)
        print(f"Printed {len(mats)} labels to {a.out}")
    else:
        try:
            print("OK", decode(a.payload))
        except LabelError as e:
            raise SystemExit(f"REJECTED: {e}")


if __name__ == "__main__":
    main()
