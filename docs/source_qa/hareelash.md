# Source QA - Hareelash (printer register)

**Register:** `data/registers/hareelash.csv` (PRINTER_001 to PRINTER_020)
**Checked on:** 2026-12-17 (Sri Lanka time)
**Checked by:** Rusandu, covering Hareelash's Checkpoint 1 source-QA task (with AI assistance; see AI-use log)
**Result:** 5 of 20 rows spot-checked. All 5 verified. **No register edits needed**, so this note is submitted instead of CSV changes.

## Why only a spot check

All 20 rows were already approved in Hansith's register review
(commit `62088fd`, "Review and validate source registers for 106 approved documents").
No rows are pending, so this task checks a sample of 5 against the original
sources, as the task guide allows ("up to 5 ... or fewer if none remain").

The sample covers both publishers and the main categories:
2 Ubuntu Desktop help pages and 3 CUPS (OpenPrinting) pages.

## How each row was checked

1. **Source URL:** opened the registered URL and confirmed it loads (not 404).
2. **Title and topic:** compared the page's own title/heading with the register title.
3. **Format:** confirmed the source is HTML, as registered.
4. **Licence evidence:** opened the registered `license_url` and confirmed the licence named there.
5. **Local file integrity:** computed SHA-256 of the local file at the register's
   `local_path` and compared it with `SHA256SUMS.txt` in the printer document pack
   (`_hareelash_pack_metadata/`). For Ubuntu rows, also compared it with the file
   downloaded from the registered GitHub commit.

## Results

| ID | Source URL loads | Official title (from source) | Format | Licence evidence | Local file SHA-256 (first 16) | Integrity |
|---|---|---|---|---|---|---|
| PRINTER_001 | Yes (HTTP 200, pinned commit `c4f2160`) | Set up a local printer | HTML ✓ | `legal.html` at the same commit: CC BY-SA 4.0 ✓ | `bdc9332403479546` | Byte-identical to upstream file; matches pack checksum ✓ |
| PRINTER_007 | Yes (HTTP 200, pinned commit `c4f2160`) | Cancel, pause or release a print job | HTML ✓ | Same `legal.html`: CC BY-SA 4.0 ✓ | `38b72a19d8ad59bc` | Byte-identical to upstream file; matches pack checksum ✓ |
| PRINTER_010 | Yes | Command-Line Printer Administration | HTML ✓ | CUPS licence page: Apache 2.0 with CUPS exceptions for GPLv2 ✓ | `6f44978a70a0badf` | Matches pack checksum; local title matches live page ✓ |
| PRINTER_014 | Yes | Using Network Printers | HTML ✓ | Same CUPS licence page ✓ | `81fc3de7ece7a506` | Matches pack checksum; local title matches live page ✓ |
| PRINTER_020 | Yes | lpstat(1) | HTML ✓ | Same CUPS licence page ✓ | `3468da9555bc2786` | Matches pack checksum; local title matches live page ✓ |

All 5 pages show content matching their registered topic and service (printer).

## Observations (no change made; for Hansith to decide)

1. **Register titles add a problem description.** Example: register says
   "Set up a local printer — printer not detected"; the official title is
   "Set up a local printer". Not wrong, but citations in the chatbot will show the
   longer register title. Optional: keep the official title and move the problem
   wording to `category`.
2. **`collected_by` is Hansith, not Hareelash,** for all 20 rows. The pack README
   says the same. Ownership of this register should be confirmed by Hansith.
3. **`published_date` is blank** for all 5 checked rows, and `product_version`
   is blank for the CUPS rows. Not required for ingestion; can stay blank.
4. **CUPS local files are not verbatim copies of the live web pages.** The pack
   README says they were built from the pinned official CUPS website sources
   (HTML fragments wrapped in a page; `drivers.md` rendered to HTML). Their titles
   match the live pages, and their checksums match the pack. Ubuntu files are
   verbatim upstream.

## Unresolved items

None blocking. The 15 unchecked rows (PRINTER_002–006, 008, 009, 011–013, 015–019)
remain as approved in Hansith's review; they were not re-checked here.

## Ingestion check

With all approved team files in place, `python -m src.ingestion.run` ingested all
20 printer documents (part of 129/129 approved documents, 2,718 chunks in total,
run on 2026-12-16).
