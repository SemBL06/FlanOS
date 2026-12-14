---
title: "bluetooth module"
description: "FlanLang actions in the bluetooth module."
---

# `bluetooth`

FlanLang comm_bluetooth module actions.

## Actions

### `get`

Runs the get action and returns its result. Common fields include name, addr, addr_type, type, rssi, and adv_type; `vendor` resolves the address vendor.

**Arguments:** `device`, `*positional`.

**Returns:** The action result, as described above.

### `scan`

Runs the scan action and returns its result.

**Arguments:** `duration=None`, `seconds=None`.

**Returns:** The action result, as described above.
