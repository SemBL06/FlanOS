from core.storage.files import atomic_write, resolve_read_path


LIST_SEPARATOR = "|"
LIST_PREFIX = "@list:"
STRING_PREFIX = "@str:"


def escape_list_value(value):
    return str(value).replace("\\", "\\\\").replace(LIST_SEPARATOR, "\\" + LIST_SEPARATOR)


def split_list_value(value):
    result = []
    current = ""
    escaped = False
    i = 0

    while i < len(value):
        char = value[i]
        i += 1
        if escaped:
            current += char
            escaped = False
        elif char == "\\":
            escaped = True
        elif char == LIST_SEPARATOR:
            result.append(current)
            current = ""
        else:
            current += char

    if escaped:
        current += "\\"
    result.append(current)
    return result


def stringify(value):
    if value is None:
        return ""
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, list):
        parts = []
        i = 0
        while i < len(value):
            parts.append(escape_list_value(stringify(value[i])))
            i += 1
        return LIST_PREFIX + LIST_SEPARATOR.join(parts)

    text = str(value)
    if LIST_SEPARATOR in text or text.startswith(LIST_PREFIX) or text.startswith(STRING_PREFIX):
        return STRING_PREFIX + text
    return text


def parse_scalar(value):
    if value == "":
        return ""
    if value.startswith(STRING_PREFIX):
        return value[len(STRING_PREFIX):]
    if value.startswith(LIST_PREFIX):
        parts = split_list_value(value[len(LIST_PREFIX):])
        result = []
        i = 0
        while i < len(parts):
            result.append(parse_scalar(parts[i]))
            i += 1
        return result

    # Read files written by older FlanOS versions.
    if LIST_SEPARATOR in value:
        parts = value.split(LIST_SEPARATOR)
        result = []
        i = 0
        while i < len(parts):
            result.append(parse_scalar(parts[i]))
            i += 1
        return result
    if value == "true":
        return True
    if value == "false":
        return False
    try:
        return int(value)
    except:
        return value


def escape_field(value):
    text = stringify(value)
    if "," in text or '"' in text or "\n" in text or "\r" in text:
        return '"' + text.replace('"', '""') + '"'
    return text


def parse_csv_line(line):
    row = []
    current = ""
    in_quotes = False
    i = 0

    while i < len(line):
        char = line[i]

        if in_quotes:
            if char == '"':
                if i + 1 < len(line) and line[i + 1] == '"':
                    current += '"'
                    i += 2
                    continue
                in_quotes = False
                i += 1
                continue

            current += char
            i += 1
            continue

        if char == '"':
            in_quotes = True
            i += 1
            continue

        if char == ",":
            row.append(current)
            current = ""
            i += 1
            continue

        current += char
        i += 1

    row.append(current)
    return row


def load_rows(filepath, limit=None):
    rows = []
    record = ""
    in_quotes = False

    try:
        with open(resolve_read_path(filepath), "r") as f:
            for raw in f:
                line = raw.rstrip("\n").rstrip("\r")
                if line == "" and not record:
                    continue

                if record:
                    record += "\n"
                record += line

                i = 0
                while i < len(line):
                    if line[i] == '"':
                        if in_quotes and i + 1 < len(line) and line[i + 1] == '"':
                            i += 2
                            continue
                        in_quotes = not in_quotes
                    i += 1

                if not in_quotes:
                    rows.append(parse_csv_line(record))
                    record = ""
                    if limit is not None and len(rows) >= limit:
                        break
    except:
        return []

    if record:
        rows.append(parse_csv_line(record))

    return rows


def read_csv(filepath):
    rows = load_rows(filepath)
    if not rows:
        return []

    headers = rows[0]
    result = []
    i = 1

    while i < len(rows):
        row = rows[i]
        item = {}
        j = 0
        while j < len(headers):
            header = headers[j]
            value = ""
            if j < len(row):
                value = parse_scalar(row[j])
            item[header] = value
            j += 1
        result.append(item)
        i += 1

    return result


def collect_headers(existing_rows, new_rows):
    headers = []
    seen = {}

    def add_header(name):
        if name not in seen:
            seen[name] = True
            headers.append(name)

    i = 0
    while i < len(existing_rows):
        row = existing_rows[i]
        for key in row:
            add_header(key)
        i += 1

    i = 0
    while i < len(new_rows):
        row = new_rows[i]
        for key in row:
            add_header(key)
        i += 1

    return headers


def normalize_row(value):
    if isinstance(value, dict):
        return value

    if isinstance(value, list):
        row = {}
        i = 0
        while i < len(value):
            row["value%s" % i] = value[i]
            i += 1
        return row

    return {"value": value}


def append_csv(filepath, value):
    to_add = []

    if isinstance(value, list):
        i = 0
        while i < len(value):
            to_add.append(normalize_row(value[i]))
            i += 1
    else:
        to_add.append(normalize_row(value))

    header_rows = load_rows(filepath, limit=1)
    existing_headers = header_rows[0] if header_rows else []
    new_headers = collect_headers([], to_add)
    can_append = bool(existing_headers)
    i = 0
    while i < len(new_headers):
        if new_headers[i] not in existing_headers:
            can_append = False
            break
        i += 1

    if can_append:
        with open(filepath, "a") as f:
            write_rows(f, existing_headers, to_add, include_header=False)
        return to_add

    rows = read_csv(filepath) if existing_headers else []
    headers = collect_headers(rows, to_add)

    def write(f):
        write_rows(f, headers, rows + to_add, include_header=True)

    atomic_write(filepath, write)
    return to_add


def write_rows(f, headers, rows, include_header=True):
    if include_header:
        header_line = []
        i = 0
        while i < len(headers):
            header_line.append(escape_field(headers[i]))
            i += 1
        f.write(",".join(header_line) + "\n")

    i = 0
    while i < len(rows):
        row = rows[i]
        fields = []
        j = 0
        while j < len(headers):
            fields.append(escape_field(row.get(headers[j], "")))
            j += 1
        f.write(",".join(fields) + "\n")
        i += 1
