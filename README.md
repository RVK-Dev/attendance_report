Attendance Report Generator

Generates a logically valid variation of a scanned attendance report PDF, preserving the original layout and structure while replacing the time data with deterministically transformed values (same input + same seed = same output).

Two report types are supported:

	Type A	Type B
Looks like	Wide table: date, day, place, in, out, break, total, 100% / 125% / 150% / Shabbat hours	Monthly "employee card": in, out, total, notes + summary box (days, hours, rate, pay)
Non-working days	Not listed	Listed as empty rows
Summary	Computed from the rows	Updated by the difference to the original
Quick Start
bash
# Install (requires Python 3.10+)
pip install -e ".[dev]"

# Process a single PDF
attendance-report input_pdfs/report.pdf -o output/

# Multiple PDFs, HTML only (--html-only is a shortcut for --format html)
attendance-report input_pdfs/*.pdf --format html -o output/

# Choose the output format (pdf is the default)
attendance-report report.pdf --format html

# A different variation (the default seed is 0)
attendance-report report.pdf --seed 5

# Verbose logging
attendance-report report.pdf -v

Each input report.pdf produces report_v<seed>.pdf (and the intermediate report_v<seed>.html) in the output folder. The input file is never modified. A small footer on the generated page marks it as a generated variation.

System requirements (outside pip)
What	Why	Notes
Tesseract with Hebrew and English data (heb, eng)	OCR	Hebrew for the text of type A, English for digits (dates, type B cells). Check with tesseract --list-langs
Edge, Chrome or Chromium	HTML to PDF	Not needed with --html-only

No Poppler is needed: PDF pages are rendered to images with PyMuPDF (a Python package).

Windows: install Tesseract (the UB Mannheim build) and tick Hebrew in the installer. Download eng.traineddata into C:\Program Files\Tesseract-OCR\tessdata. If Tesseract is not on PATH, the default install folder is detected automatically, or set TESSERACT_CMD to the full path of tesseract.exe. PowerShell does not expand *.pdf, so the program expands wildcards itself.

Linux: sudo apt install tesseract-ocr tesseract-ocr-heb tesseract-ocr-eng chromium fonts-liberation

With Docker
bash
# Build the image once (installs Tesseract, Hebrew + English data, Chromium, Python deps)
docker build -t attendance-report .

# Process a single PDF
docker run --rm \
  -v "$(pwd)/input_pdfs:/app/input_pdfs" \
  -v "$(pwd)/output:/app/output" \
  attendance-report /app/input_pdfs/report.pdf -o /app/output

# Run tests inside the container
docker run --rm --entrypoint pytest attendance-report tests/

# Interactive shell for debugging
docker run --rm -it --entrypoint bash attendance-report

PowerShell (Windows): use ${PWD} instead of $(pwd):

powershell
docker run --rm `
  -v "${PWD}/input_pdfs:/app/input_pdfs" `
  -v "${PWD}/output:/app/output" `
  attendance-report /app/input_pdfs/report.pdf -o /app/output

The image's entry point is attendance-report, so pytest and bash are run with --entrypoint. Tests that need the real PDFs are skipped when input_pdfs/ is not mounted.

Why Docker

The problem. The project depends on Python, tesseract-ocr (an external binary), the Hebrew and English language packs, a headless browser for PDF output, and several Python packages. Without Docker every person must install them manually (different on Mac, Windows and Linux), remember the language packs, and hope nothing conflicts with other projects. This is the classic "works on my machine" problem.

What Docker does. It packages the operating system libraries, system binaries, Python and the Python packages into one portable image. Everyone who runs it gets an identical environment.

Benefit	In practice
Reproducibility	Everyone runs in the same environment
Isolation	No conflicts with other Python projects
No setup friction	docker build once, then it works
CI/CD ready	The same image can run in GitHub Actions or GitLab CI

Files go in and out through volume mounts (-v). The container itself is stateless: it reads from the mounted input_pdfs/ and writes to the mounted output/. Real input files are never baked into the image (.dockerignore).

How it works
PDF
 |  OCR (per type)            parsing/ocr.py, date_ocr.py, table_cells.py
 v
raw text  --classify-->  ReportType (A or B)         parsing/classifier.py
 |  parse                     parsing/type_a_parser.py, type_b_parser.py
 v
AttendanceReport   <-- the only object the rest of the code knows
 |  check invariants          domain/invariants.py
 |  transform (seeded)        transformation/
 |  check invariants again
 v
AttendanceReport (new object)
 |  render                    generation/html_renderer.py (+ one layout per type)
 v
HTML  -->  PDF (headless Edge/Chrome)                 generation/pdf_export.py

AttendanceReport, AttendanceRow and ReportSummary (domain/models.py) are frozen dataclasses: a transformation can never modify the original, it has to build a new report. The renderer receives only a report object and knows nothing about OCR or parsing.

OCR: what each type needed
Classification: Hebrew OCR on the whole page, then a score from several signs (a title word plus structural signs such as the number of decimals per line). A tie raises an error instead of guessing.
Type A: Hebrew OCR reads the numbers well but garbles dates, so dates are read separately with English OCR over the whole page (clean digits), matched to rows by order and validated (same count, increasing). The weekday is derived from the date. The column order in the OCR text differs between files (the engine reads some pages right-to-left, some left-to-right), so the parser knows both orders. The place of work is garbled differently on every row, so it is decided by majority and each row gets it if its own word is similar enough.
Type B: table lines make normal OCR unreliable (lost dots and colons, / read as a digit). The page is read cell by cell: table lines are detected (OpenCV), cells are found between them, and each cell is read alone with a restricted character set. The parser then repairs the rest using the rules below.
Correctness

Rules that must hold for every report (domain/invariants.py, each one has a test; the summary check is chosen by report type through a registry):

exit is after entry; total = exit - entry - break
the hours of a row, split by 100% / 125% / 150% / Shabbat, add up to its total (type A)
dates increase; the weekday matches the date; Shabbat hours only fall on a Saturday
the summary equals the sum of the rows (type B: also hours x rate = total pay)

They are used in two places: on the parsed original (a violation there means an OCR error that was not caught) and on the transformed report (a violation there means a rule broke it, and the program stops instead of writing a wrong file). For type B the parser also uses the first rule to repair OCR errors: when entry, exit and total do not agree, it chooses the cheapest set of character changes that makes them agree (swapping similar-looking digits such as 3/8 is cheap). Dates of type B are rebuilt from the sequence of days in the month.

Determinism

All randomness comes from random.Random(seed), an instance that belongs to the run (never the global random). Every row draws the same number of random values whether or not they are used, so changing one rule does not shift the results of other rows. Same file + same seed gives an identical output; a different seed gives a different variation.

Transformation rules
No Shabbat: type A removes Shabbat rows (days without work are not listed); type B empties a Saturday row that has hours.
Shift: entry and exit move together (up to +-30 minutes, steps of 5), the length of the day stays.
Length change: exit moves by +-15/30 minutes and the total is recomputed. In type A the hours stay in the column they were in (100% stays 100%).
After every change the summary is rebuilt: from the rows (A), or by the difference to the original (B, because the original summaries are not always exactly the sum of their rows).
Project layout
attendance_report/
  cli.py                      command line; builds the parts (reader, transform, renderer) and hands them to the runner
  runner.py                   processes one file: read, check, transform, check, render, write. Creates nothing itself
  config.py                   every number and threshold of the project, and TransformRules
  errors.py                   AttendanceError and its small hierarchy
  domain/                     models, invariants, summaries, calendar and time helpers (no I/O)
    timeutil.py               the only place that converts between time, minutes and text
  parsing/
    parser_base.py            BaseParser: parse() = parse_rows -> build_summary -> header_fields
    type_a_parser.py          TypeAParser(BaseParser)
    type_b_parser.py          TypeBParser(BaseParser)
    parsers.py                PARSERS registry: get_parser(report_type)
    classifier.py             SCORERS registry: one scoring function per type
    pipeline.py               INPUT_READERS registry + read_report(pdf)
    ocr.py                    the only module that imports the OCR engine and the PDF library
    date_ocr.py, table_cells.py, preprocess.py, text_utils.py
  transformation/
    base.py                   Transformer (the flow) + TransformStrategy (what differs per type)
    type_a_strategy.py, type_b_strategy.py
    rules.py                  small rules: remove_shabbat, shift_row, change_length
    transformer.py            STRATEGIES registry: get_transformer(report_type), transform()
  generation/
    html_renderer.py          page shell + LAYOUTS registry
    type_a_layout.py, type_b_layout.py
    writers.py                WRITERS registry: one writer per output format (html, pdf)
    pdf_export.py             HTML -> PDF with headless Edge/Chrome
tests/                        pytest; fixtures hold OCR output (with its noise) as text

Template Method (parsing): BaseParser.parse() fixes the order of the steps; each type fills in parse_rows and build_summary. Strategy (transformation): the Transformer runs the same flow for every report, and the three steps that depend on the type (drop_shabbat, change_length, rebuild_summary) are delegated to a strategy object chosen by report type. There is no if type outside the registries.

Tests
bash
pytest                 # everything
pytest tests/test_type_b_parser.py -v

Tests that need the real PDFs (input_pdfs/) are skipped if the files are missing. Parser tests run on saved OCR text, so they do not need Tesseract.

Configuration and errors
config.py holds every number: transformation rules (TransformRules: shift range and step, probability of a length change, allowed deltas), classifier threshold, location thresholds, repair weights for type B, the comparison tolerance of the invariants, OCR resolution. Changing a rule is one line in one file.
errors.py: AttendanceError is the root; ClassificationError, ParseError, InvariantError and RenderError extend it. The CLI prints a short message for these and continues with the next file. Any other exception is a bug and gets a full traceback with -v.
Adding a new report type ("type C")

Nothing existing needs an if/elif: every step picks its implementation from a dictionary.

Step	New code	One line added in
1. A name for the type		ReportType (domain/models.py)
2. Recognize it	a scoring function	SCORERS (parsing/classifier.py)
3. Read the PDF	a reader function	INPUT_READERS (parsing/pipeline.py)
4. Parse	a class extending BaseParser (parse_rows, build_summary)	PARSERS (parsing/parsers.py)
5. Check	a summary check function	SUMMARY_CHECKS (domain/invariants.py)
6. Transform	a class extending TransformStrategy	STRATEGIES (transformation/transformer.py)
7. Render	a layout class	LAYOUTS (generation/html_renderer.py)
8. Tests	fixtures with the type's OCR output	

runner.py, cli.py, base.py and parser_base.py do not change.

Adding an output format

Write a function (html, destination) -> Path in generation/writers.py and add one line to WRITERS. The --format option of the CLI is built from that dictionary.

Known limitations
The notes column of type B is not read (it is rendered empty).
Type A bonus and travel are read only if their labels are recognized; otherwise they show as —.
Dates of type B are rebuilt from the sequence and assume the table starts on the first of a month.
Only the first page of each PDF is checked for the layout; multi-page documents are read page by page but are not tested.
The output is a faithful re-creation (fonts and spacing are not pixel-identical to the scan).
Privacy

Attendance reports contain data about real people. input_pdfs/ and output/ are excluded from the Docker image; consider excluding them from version control as well.