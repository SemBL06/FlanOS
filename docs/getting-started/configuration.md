---
title: "Configure Your Board"
description: "Set storage pins, displays, controls, Wi-Fi, sensors, and actuators in main.yml."
order: 13
sitemap:
  lastmod: "2026-07-30"
  changefreq: "monthly"
  priority: "0.8"
---

# Configure your board

Your device’s control panel is `/config/main.yml`. Start by copying `main.example.yml`; YAML rewards spaces and punishes tabs with mysterious sadness.

## SD card

```yml
storage:
  sd:
    driver: "sd_spi"
    slot: 0
    baudrate: 1000000
    path: "/sd"
    sck: 18
    mosi: 19
    miso: 16
    cs: 17
```

These Pico W defaults use SPI0. Pin values may be numbers or names such as `"GP16"`. FlanOS boots without a card if mounting fails.

## Display and controls

```yml
display:
  main:
    driver: "lcd_i2c"
    sda: 14
    scl: 15
    address: "auto"
    rows: 4
    cols: 20

controls:
  driver: "buttons"
  left: 0
  right: 1
  up: 2
  down: 3
  buttons_active_low: true
```

Change the driver and options to match your display. A missing display disables the menu but does not stop the OS.

### SSD1306 I²C OLED

For a common 128×64 SSD1306 OLED wired to Pico W GP4 (SDA) and GP5 (SCL), use this `display` section instead:

```yml
display:
  main:
    driver: "oled"
    sda: 4
    scl: 5
    address: "0x3C"
    width: 128
    height: 64
    freq: 100000
```

The address is often `0x3C`, but some OLED boards use `0x3D`; use the address printed in the module documentation or set it to `"auto"` to scan the I²C bus. Copy the `sdcard/` contents to the card so FlanOS can load the optional `oled` driver.

## Wi-Fi

```yml
wifi:
  SSID: "YourNetwork"
  Password: "YourPassword"
```

Keep the real file private. Commit changes to `main.example.yml` when adding shareable settings, never your password unless you want the neighbours to become contributors.

## Named inputs and outputs

```yml
input:
  room:
    driver: "dht11"
    pin: 22

output:
```

The key (`room`) is the name used by FlanLang. The `driver` chooses the provider; remaining fields are passed to that driver.

`drivers.path` and `modules.path` normally remain `/programs/drivers` and `/programs/modules`. SD extensions are discovered separately after the card mounts.
