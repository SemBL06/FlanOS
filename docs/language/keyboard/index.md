---
title: "keyboard module"
description: "FlanLang actions in the keyboard module."
---

# `keyboard`

FlanLang keyboard module actions.

## Actions

### `hold`

Hold one or more named keys. Keys may be positional or supplied with `key`; names are case-insensitive. Aliases include CTRL/CONTROL, ESC/ESCAPE, DEL/DELETE, RETURN/ENTER, GUI/WIN/SUPER/WINDOWS, and arrow shorthand. Returns the normalized key names, or no value if the HID backend fails.

**Arguments:** `key`, `*positional`.

**Returns:** The action result, as described above.

### `press`

Press one or more named keys. Keys may be positional or supplied with `key`; names are case-insensitive. Aliases include CTRL/CONTROL, ESC/ESCAPE, DEL/DELETE, RETURN/ENTER, GUI/WIN/SUPER/WINDOWS, and arrow shorthand. `delay` is the press duration in milliseconds (default 40). Returns normalized key names, or no value if the HID backend fails.

**Arguments:** `key`, `delay`, `*positional`.

**Returns:** The action result, as described above.

### `print`

Runs the print action and returns its result.

**Arguments:** `text=''`.

**Returns:** The action result, as described above.

### `release`

Release one or more named keys. Use `all` to release every held key. Keys accept the same aliases as `press`; returns normalized key names, or no value if the HID backend fails.

**Arguments:** `key`, `*positional`.

**Returns:** The action result, as described above.
