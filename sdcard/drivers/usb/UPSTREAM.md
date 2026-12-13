# Bundled USB support

These modules are vendored from MicroPython's `micropython-lib` repository at
commit `aad98b7a124cf8246663626010bc96024ec490ab` (2026-12-13):

- `device/__init__.py` and `device/core.py` from `micropython/usb/usb-device`
- `device/hid.py` from `micropython/usb/usb-device-hid`
- `device/keyboard.py` from `micropython/usb/usb-device-keyboard`

The upstream MIT license is included as `LICENSE`; original copyright notices
remain in each source file. FlanOS supplies its own wheel-capable mouse
interface in `sdcard/drivers/hid.py`, so the upstream mouse package is not
needed.
