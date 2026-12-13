---
title: "Optional Commands"
description: "What the example SD modules add, from Wi-Fi and HTTP to keyboards and tiny websites."
order: 33
sitemap:
  lastmod: "2026-07-30"
  changefreq: "monthly"
  priority: "0.7"
---

# Optional commands

The example `sdcard/modules/` folder is the toy cupboard. Copy only what your project needs.

| Module | Adds | Typical first call |
|---|---|---|
| `clock` | RTC/date and time helpers | `clock get` |
| `csv` | small table files | `csv append "log.csv" value` |
| `fetch` | HTTP client and listener | `fetch get url="http://..."` |
| `wifi` | Wi-Fi communication provider | `comm scan wifi seconds=2` |
| `bluetooth` | BLE communication provider | `comm scan bluetooth seconds=2` |
| `keyboard` | USB HID keyboard control | `keyboard print "hello"` |
| `mouse` | USB HID mouse control | `mouse move x=20 y=0` |
| `rfid` | RFID helper commands | `rfid contact` |
| `website` | tiny on-device HTTP website | `website start website="Website1"` |
| `demo` | extension test/example | `demo ping "hello"` |

## Communication providers

Wi-Fi and Bluetooth register under the stable `comm` API. Their modules load on
the first matching `comm` request, so unused radio providers do not initialize
during startup:

```fl
set providers to (comm list)
set networks to (comm scan wifi seconds=2)
set vendor to (comm get wifi vendor network=selected)
```

Provider-specific options vary. Wi-Fi credentials come from `/config/main.yml`.

## HTTP

```fl
set result to (fetch get url="http://example.com/data.json")
set code to (fetch status)
set value to (fetch response field="name")
fetch post url="http://example.com/score" value=score
```

`fetch listen` can accept simple incoming requests; see `sdcard/scripts/fetch_post_example/` for a working example.

## USB HID warning, because reality exists

Keyboard and mouse use MicroPython's runtime USB device support. On an RP2 board, use MicroPython firmware that provides `machine.USBDevice` (v1.24 or newer). Copy the full contents of `sdcard/` to the card root; this includes the required MicroPython USB libraries under `/drivers/usb/`, so the Pico does not need internet access or a separate package install.

FlanOS keeps the built-in USB serial interface enabled while adding keyboard and mouse interfaces; the USB connection may briefly re-enumerate the first time a HID command runs. Text typing supports ASCII with a selectable host keyboard layout. Set `keyboard.layout` in `/config/main.yml` to `us` for US QWERTY or `be` for Belgian AZERTY. The default is `us`; `azerty` and `belgian` are accepted aliases for `be`. This selects the layout active on the connected computer, not the Pico's keycaps. Restart FlanOS after changing it. If firmware support is missing, or the bundled files are absent, FlanOS logs the cause and links to [FlanOS HID setup](https://flanos.forageek.com).

For a Belgian AZERTY host, add or update this section in `/config/main.yml`:

```yaml
keyboard:
  layout: "be"
```

For an older SD card, update its `/drivers/` directory from the current `sdcard/drivers/`. As a manual recovery option, a host with `mpremote` can install the keyboard package and its USB dependencies to the Pico:

```powershell
mpremote connect COM3 mip install usb-device-keyboard
```

### Keyboard: open the Rickroll

This sends real keystrokes to the connected computer. Run it only when you want to open the video on that computer; it needs an internet connection and a default browser.

```fl
keyboard press key=SUPER key=R delay=80
system sleep 500
keyboard print "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
keyboard press key=ENTER
```

### Mouse: move and scroll

These commands move the host cursor 20 pixels to the right, then scroll down:

```fl
mouse move x=20 y=0
mouse scroll amount=-2
```

Test keyboard typing in an empty text editor first. HID commands control the connected computer, so check each script before running it.

Private helper files such as `_wifi_runtime.py` support public modules and are not called from FlanLang.
