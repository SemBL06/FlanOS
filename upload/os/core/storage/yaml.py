from core.storage.files import atomic_write, resolve_read_path


def unescape_quoted(value):
    result = ""
    i = 0
    while i < len(value):
        char = value[i]
        if char != "\\" or i + 1 >= len(value):
            result += char
            i += 1
            continue

        next_char = value[i + 1]
        if next_char == "n":
            result += "\n"
        elif next_char == "r":
            result += "\r"
        elif next_char == "t":
            result += "\t"
        else:
            result += next_char
        i += 2

    return result


def parse_scalar(value):
    if value == "{}":
        return {}
    if value == "[]":
        return []
    if value == '""' or value == "''":
        return ""

    if len(value) >= 2:
        if (value[0] == '"' and value[-1] == '"') or (value[0] == "'" and value[-1] == "'"):
            return unescape_quoted(value[1:-1])

    if value == "true":
        return True
    if value == "false":
        return False
    if value == "null":
        return None

    try:
        return int(value)
    except:
        pass

    return value


def format_scalar(value):
    if value is None:
        return "null"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, int):
        return str(value)

    text = str(value)
    text = text.replace("\\", "\\\\")
    text = text.replace("\r", "\\r").replace("\n", "\\n")
    return '"' + text.replace('"', '\\"') + '"'


def load_lines(filepath):
    lines = []

    with open(resolve_read_path(filepath), "r") as f:
        for raw in f:
            line = raw.rstrip("\n").rstrip("\r")

            if not line.strip():
                continue

            stripped = line.lstrip(" ")
            if stripped.startswith("#"):
                continue

            indent = len(line) - len(stripped)
            lines.append((indent, stripped))

    return lines


def parse_node(lines, index, indent):
    if index >= len(lines):
        return None, index

    current_indent, text = lines[index]

    if current_indent != indent:
        return None, index

    if text.startswith("- "):
        return parse_list(lines, index, indent)

    return parse_dict(lines, index, indent)


def parse_dict(lines, index, indent):
    data = {}

    while index < len(lines):
        current_indent, text = lines[index]

        if current_indent < indent:
            break

        if current_indent != indent or text.startswith("- "):
            break

        if ":" not in text:
            index += 1
            continue

        key, value = text.split(":", 1)
        key = key.strip()
        value = value.strip()
        index += 1

        if value:
            data[key] = parse_scalar(value)
            continue

        if index < len(lines) and lines[index][0] > current_indent:
            child, index = parse_node(lines, index, lines[index][0])
            data[key] = child
        else:
            data[key] = {}

    return data, index


def parse_list(lines, index, indent):
    data = []

    while index < len(lines):
        current_indent, text = lines[index]

        if current_indent < indent:
            break

        if current_indent != indent or not text.startswith("- "):
            break

        value = text[2:].strip()
        index += 1

        if value:
            data.append(parse_scalar(value))
            continue

        if index < len(lines) and lines[index][0] > current_indent:
            child, index = parse_node(lines, index, lines[index][0])
            data.append(child)
        else:
            data.append(None)

    return data, index


def load_yaml(filepath):
    try:
        lines = load_lines(filepath)
    except:
        return {}

    if not lines:
        return {}

    if len(lines) == 1 and lines[0][1] in ("{}", "[]"):
        return parse_scalar(lines[0][1])

    data, _ = parse_node(lines, 0, lines[0][0])
    return data


def write_node(f, value, indent):
    prefix = " " * indent

    if isinstance(value, dict):
        for key in value:
            item = value[key]

            if isinstance(item, (dict, list)):
                if item:
                    f.write("%s%s:\n" % (prefix, key))
                    write_node(f, item, indent + 2)
                else:
                    f.write("%s%s: %s\n" % (
                        prefix,
                        key,
                        "[]" if isinstance(item, list) else "{}"
                    ))
            else:
                f.write("%s%s: %s\n" % (prefix, key, format_scalar(item)))
        return

    if isinstance(value, list):
        for item in value:
            if isinstance(item, (dict, list)):
                if item:
                    f.write("%s-\n" % prefix)
                    write_node(f, item, indent + 2)
                else:
                    f.write("%s- %s\n" % (
                        prefix,
                        "[]" if isinstance(item, list) else "{}"
                    ))
            else:
                f.write("%s- %s\n" % (prefix, format_scalar(item)))


def save_yaml(filepath, data):
    def write(f):
        if data == {}:
            f.write("{}\n")
            return
        if data == []:
            f.write("[]\n")
            return
        write_node(f, data, 0)

    atomic_write(filepath, write)
