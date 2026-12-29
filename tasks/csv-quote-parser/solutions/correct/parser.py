"""RFC-4180 CSV parser."""
import csv
import io


def parse_csv(text):
    """Parse CSV text into a list of rows (each row is a list of strings)."""
    if not text:
        return []
    return list(csv.reader(io.StringIO(text, newline="")))
