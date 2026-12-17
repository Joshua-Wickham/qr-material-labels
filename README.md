
# QR Material Labels

Prints QR code labels for materials and validates them at scan time. Labeling becomes one scan instead of hand-writing a label and keying item, lot and quantity into the ERP.

![Example label](qr-material-labels/docs/label_example.png)

> **All data is synthetic.** The materials and the time study in `qr-material-labels/data/` are made-up samples that demonstrate the method.

## What it does

1. **Encodes** each material as a compact payload a handheld scanner reads in one pass:
   ```
   MAT1|MAT-10001|L245001|25|KG|A-01-1|2026-12-07|A310FB5C
   version | item | lot | qty | UOM | locator | received | check value
   ```
2. **Prints** 4 × 2 inch thermal labels (standard Zebra stock) as a PDF, one per page, with the QR code plus human-readable item, lot, quantity, locator and date.
3. **Validates every scan** before it posts to the ERP:
   * a CRC-32 check value rejects damaged or hand-edited labels
   * format, quantity and date checks
   * item master checks (item exists, UOM matches, lot present on lot-controlled items)
4. **Measures the result** with `time_study.py`, which compares a timed sample of manual vs. QR labeling and reports % time saved and labor hours saved per week.

## Run it

```bash
cd qr-material-labels
pip install -r requirements.txt
python src/labels.py print data/materials.csv --out docs/labels.pdf
python src/labels.py check "MAT1|MAT-10001|L245001|25|KG|A-01-1|2026-12-07|A310FB5C"
python src/time_study.py data/time_study_sample.csv --weekly-volume 1500
pytest
```

Tampering is caught:

```
$ python src/labels.py check "MAT1|MAT-10001|L245001|250|KG|A-01-1|2026-12-07|A310FB5C"
REJECTED: check value does not match - label is damaged or was edited
```

## Measuring the time savings

`qr-material-labels/data/time_study_sample.csv` is a **synthetic** example of the time study format (`sample_id, method, seconds, keying_error`). To get a real number, time 30+ materials each way on the floor and run the script on that file. A result is only worth quoting once it comes from a real study.

## Why I built it

I'm helping implement a QR code material-labeling system in a warehouse, which we project will cut labeling time by about 20%. This project works through the core design questions on my own: what goes in the payload, how to stop a bad scan from becoming a bad ERP transaction, and how to measure the improvement honestly.

**Skills:** Python, QR / barcode encoding, data validation, PDF generation (ReportLab), label design for thermal printers, time-study analysis, automated testing.

**All project files are in the [`qr-material-labels`](qr-material-labels) folder.**
