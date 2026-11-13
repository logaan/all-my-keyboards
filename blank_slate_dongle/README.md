# Blank Slate with Halcyon dongle

A separate copy of `blank_slate`, retaining its QWERTY and braille keymap.
The Blank Slate is a single BLE peripheral; the Halcyon is the central and
outputs keystrokes over USB. Braille processing runs on the dongle.
The original `blank_slate/` configuration is unchanged.

## Build

From the repository root (requires Docker):

```sh
./build-firmware.sh blank_slate_dongle
```

The pinned ZMK and braille revisions are in `config/west.yml`.
The Halcyon board definition is vendored from splitkb's
[zmk-halcyon-module](https://github.com/splitkb/zmk-halcyon-module/tree/2af6327984010bd89fd94f082f715f671ea057d7/boards/splitkb/halcyon_dongle)
at commit `2af6327984010bd89fd94f082f715f671ea057d7` (MIT, original SPDX headers
retained). Two splitkb-fork-only Kconfig assignments are omitted so it builds
against this repository's upstream ZMK revision.
Outputs are written to `blank_slate_dongle/firmware/`:

| File | Device / purpose |
| --- | --- |
| `halcyon_dongle.uf2` | Halcyon USB central |
| `blank_slate_peripheral.uf2` | Blank Slate wireless peripheral |
| `halcyon_dongle_settings_reset.uf2` | Clear the dongle's saved settings/bonds |
| `blank_slate_settings_reset.uf2` | Clear the keyboard's saved settings/bonds |

## Flash and pair

1. Enter each device's UF2 bootloader (double-tap reset).
2. Flash its corresponding `*_settings_reset.uf2` and let it boot to clear
   previous bonds. **This erases saved settings on that device.**
3. Re-enter the bootloader and flash its normal firmware from the table above.
   On macOS, the dongle bootloader mounts as `/Volumes/HALCYON`.
4. Leave the dongle plugged into USB, then power-cycle the Blank Slate. They
   pair automatically; do not pair the keyboard in the computer's Bluetooth UI.
5. Test ordinary keys and braille mode using the existing braille-mode key.

The keyboard cannot type directly over USB or host Bluetooth in this peripheral
configuration: it needs the dongle. To return to standalone operation, reset its
settings and flash `blank_slate/firmware/blank_slate.uf2`.

## Keymap

Edit `config/blank_slate.keymap`; `config/blank_slate_dongle.keymap` includes it.
Rebuild and flash the dongle when changing key bindings. The dongle overlay
matches the keyboard's physical layout and folded electrical matrix; update
both definitions together if changing the hardware layout.

References:
- https://docs.splitkb.com/product-guides/halcyon-dongle/firmware
- https://zmk.dev/docs/development/hardware-integration/dongle
