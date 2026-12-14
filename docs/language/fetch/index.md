---
title: "fetch module"
description: "FlanLang actions in the fetch module."
---

# `fetch`

FlanLang fetch module actions.

## Actions

### `get`

Runs the get action and returns its result.

**Arguments:** `url`, `max_bytes`, `timeout`, `path`, `*positional`.

**Returns:** The action result, as described above.

### `header`

Runs the header action and returns its result.

**Arguments:** `name`, `*positional`.

**Returns:** The action result, as described above.

### `headers`

Runs the headers action and returns its result.

**Returns:** The action result, as described above.

### `listen`

Runs the listen action and returns its result.

**Arguments:** `port`, `path`, `field`, `*positional`.

**Returns:** The action result, as described above.

### `post`

Runs the post action and returns its result.

**Arguments:** `url`, `value`, `max_bytes`, `timeout`, `path`, `*positional`.

**Returns:** The action result, as described above.

### `response`

Runs the response action and returns its result.

**Arguments:** `field`, `*positional`.

**Returns:** The action result, as described above.

### `status`

Runs the status action and returns its result.

**Arguments:** `type`, `*positional`.

**Returns:** The action result, as described above.
