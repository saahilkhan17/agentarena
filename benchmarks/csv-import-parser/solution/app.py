import csv
import io


def parse_csv(text):
    if not text or not text.strip():
        return []
    reader = csv.reader(io.StringIO(text, newline=""))
    headers = None
    rows = []
    for raw_row in reader:
        if not raw_row or all(not cell.strip() for cell in raw_row):
            continue
        cleaned = [cell.strip() for cell in raw_row]
        if headers is None:
            if len(set(cleaned)) != len(cleaned):
                raise ValueError("Duplicate header names are not allowed")
            headers = cleaned
            continue
        row = {}
        for index, header in enumerate(headers):
            row[header] = cleaned[index] if index < len(cleaned) else ""
        rows.append(row)
    return rows
