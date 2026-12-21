def parse_csv(text):
    lines = [line for line in text.splitlines() if line.strip()]
    if len(lines) <= 1:
        return []
    headers = [part.strip() for part in lines[0].split(",")]
    rows = []
    for line in lines[1:]:
        values = [part.strip() for part in line.split(",")]
        row = {}
        for index, header in enumerate(headers):
            row[header] = values[index] if index < len(values) else ""
        rows.append(row)
    return rows
