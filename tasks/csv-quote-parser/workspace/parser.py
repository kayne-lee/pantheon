"""Simple CSV parser."""


def parse_csv(text):
    """Parse CSV text into a list of rows (each row is a list of strings)."""
    if not text:
        return []
    rows = []
    for line in text.splitlines():
        rows.append(line.split(","))
    return rows
