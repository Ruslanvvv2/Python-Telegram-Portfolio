from pathlib import Path
import argparse
import re

from openpyxl import load_workbook


def clean_text(value):
    """Trim extra spaces in text cells without changing other data types."""
    if isinstance(value, str):
        return re.sub(r"\s+", " ", value).strip()
    return value


def clean_workbook(source: Path, destination: Path) -> int:
    workbook = load_workbook(source)
    removed_rows = 0

    for worksheet in workbook.worksheets:
        # Clean text values in all populated cells.
        for row in worksheet.iter_rows():
            for cell in row:
                cell.value = clean_text(cell.value)

        # Remove rows that contain no values, from bottom to top.
        for row_index in range(worksheet.max_row, 0, -1):
            values = [
                worksheet.cell(row=row_index, column=column).value
                for column in range(1, worksheet.max_column + 1)
            ]
            if all(value is None for value in values):
                worksheet.delete_rows(row_index)
                removed_rows += 1

    destination.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(destination)
    return removed_rows


def main():
    parser = argparse.ArgumentParser(
        description="Clean whitespace and remove empty rows in an Excel workbook."
    )
    parser.add_argument("input", type=Path, help="Path to source .xlsx file")
    parser.add_argument(
        "-o", "--output", type=Path, help="Output file (default: <name>_cleaned.xlsx)"
    )
    args = parser.parse_args()

    if not args.input.is_file():
        parser.error(f"Input file not found: {args.input}")
    if args.input.suffix.lower() != ".xlsx":
        parser.error("This demo supports .xlsx files only.")

    output = args.output or args.input.with_name(
        f"{args.input.stem}_cleaned.xlsx"
    )
    if output.resolve() == args.input.resolve():
        parser.error("Output file must be different from the input file.")

    removed_rows = clean_workbook(args.input, output)
    print(f"Done. Cleaned file: {output}")
    print(f"Empty rows removed: {removed_rows}")


if __name__ == "__main__":
    main()
