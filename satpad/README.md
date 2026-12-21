# SatPad

ZMK firmware for the [SatPad](https://github.com/hazels-garage/satpad) with a
nice!nano v2. It uses the same pinned ZMK revision as ChocV and Keyball61.

The shield targets the PCB marked `SatPad.2`. Its pin assignments follow the
[Rev2 KiCad PCB](https://github.com/hazels-garage/satpad/blob/bf767cb934942a3d20623c89e3d86db712b19439/output/pcbs/satpad.kicad_pcb)
and the [author’s QMK matrix](https://github.com/jasonhazel/qmk_firmware/blob/hazel/satpad/keyboards/hazel/satpad/info.json).
The electrical matrix has seven rows and six columns; the right-hand switch
positions use reversed column order. The OLED uses PCB nets D1 (SDA) and D0
(SCL), wired to the standard Pro Micro I²C pins.

The [author's ZMK keymap](https://github.com/jasonhazel/zmk-config/tree/satpad)
keeps its stock bindings, with two added combos: **F + J** sends Space
without a scroll wheel, and **Q + P + Z + /** (the four corners) enters the
UF2 bootloader. The optional wheel still clicks for Space and rotates for
Up/Down. There is no braille mode.

For unpowered PCB troubleshooting, open [`diode-test.html`](diode-test.html)
in a browser for interactive probe placement and a 30-switch checklist.

The optional 128×32 SSD1306 OLED uses the PCB's I²C connection (address
`0x3c`). The [author's QMK display](https://github.com/jasonhazel/qmk_firmware/blob/hazel/satpad/keyboards/hazel/satpad/satpad.c)
is recreated in portrait orientation: a SAT/PAD title and S/C/A/G indicators
that invert for active modifiers. The stock ZMK keymap has no modifier or
Caps Word bindings, so the indicators are normally inactive.

## Build and flash

The [SatPad firmware workflow](https://github.com/logaan/all-my-keyboards/actions/workflows/satpad.yml)
builds changes to this directory and can also be run manually. From a
successful run, download and extract the `satpad-firmware` artifact. The
`satpad-keymap` artifact contains a Keymap Drawer SVG generated from the
same ZMK keymap and physical layout.

Press the four corner keys together or double-tap reset, then copy
`satpad.uf2` to the `NICENANO` bootloader volume.
The board disconnects and reboots automatically.
