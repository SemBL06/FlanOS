---
title: "mouse module"
description: "FlanLang actions in the mouse module."
---

# `mouse`

FlanLang mouse module actions.

## Actions

### `click`

Click the left, right, or middle mouse button (`type`, default left). Returns the normalized button name, or no value if HID is unavailable.

**Arguments:** `type='left'`.

**Returns:** The action result, as described above.

### `hold`

Hold the left, right, or middle mouse button. The button may be positional or passed as `type`; returns the normalized button name or no value on failure.

**Arguments:** `type`, `*positional`.

**Returns:** The action result, as described above.

### `move`

Move by integer x/y deltas, or use a named position such as center, top_left, or bottom_right. Returns the resulting x/y delta dictionary; invalid positions or unavailable HID return no value.

**Arguments:** `x=0`, `y=0`, `position=None`.

**Returns:** The action result, as described above.

### `release`

Release the left, right, or middle mouse button. Use `all` to release every held button; returns the normalized button name or no value on failure.

**Arguments:** `type`, `*positional`.

**Returns:** The action result, as described above.

### `scroll`

Runs the scroll action and returns its result.

**Arguments:** `amount=0`.

**Returns:** The action result, as described above.
