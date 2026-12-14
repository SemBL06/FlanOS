---
title: "display module"
description: "FlanLang actions in the display module."
---

# `display`

FlanLang display module actions.

## Actions

### `available`

Runs the available action and returns its result.

**Returns:** The action result, as described above.

### `clear`

Runs the clear action and returns its result.

**Returns:** The action result, as described above.

### `effect`

Choose a text effect: type, blink, show, scroll, or none. `duration` is milliseconds; `seconds` is an alternative duration. Returns the selected effect and duration.

**Arguments:** `type`, `duration`, `seconds`, `*positional`.

**Returns:** The action result, as described above.

### `image`

Runs the image action and returns its result.

**Arguments:** `image`, `x`, `y`, `position`, `*positional`.

**Returns:** The action result, as described above.

### `invert`

Runs the invert action and returns its result.

**Returns:** The action result, as described above.

### `print`

Runs the print action and returns its result.

**Arguments:** `text`, `x`, `y`, `position`, `*positional`.

**Returns:** The action result, as described above.

### `shapes`

Draw a BOX shape with optional text and coordinates. `position` accepts corner and center names such as top_left or center. Returns the shape payload sent to the active display.

**Arguments:** `shape`, `text`, `x`, `y`, `position`, `*positional`.

**Returns:** The action result, as described above.
