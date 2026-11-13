#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "$0")" && pwd)
if [ "$#" -eq 0 ]; then
    set -- blank_slate blank_slate_dongle chocv paintbrush toucan viterbi sofle keyball61
fi
for name in "$@"; do
    case "$name" in
        blank_slate|blank_slate_dongle|chocv|paintbrush|toucan|viterbi|sofle|keyball61) ;;
        *) printf 'Unknown keyboard: %s\n' "$name" >&2; exit 2 ;;
    esac
    workspace="$root/.build/$name"
    mkdir -p "$workspace"
    rm -rf "$workspace/config"
    cp -R "$root/$name/config" "$workspace/config"
    image=zmkfirmware/zmk-build-arm:stable
    if [ "$name" = paintbrush ] || [ "$name" = viterbi ] || [ "$name" = sofle ]; then image=zmkfirmware/zmk-build-arm:3.5; fi
    docker run --rm -v "$workspace:/work" -w /work -e KEYBOARD="$name" "$image" bash -euo pipefail -c '
        if [ ! -f .west/config ]; then west init -l config; fi
        west update --narrow -o=--depth=1
        west zephyr-export
        build() {
            local label="$1" board="$2" shield="$3"
            shift 3
            local args=(-DZMK_CONFIG=/work/config)
            if [ -n "$shield" ]; then args+=("-DSHIELD=$shield"); fi
            west build -p always -d "build/$label" -s zmk/app -b "$board" -- "${args[@]}" "$@"
            case "$label" in
                *_settings_reset) grep -qx "CONFIG_ZMK_SETTINGS_RESET_ON_START=y" "build/$label/zephyr/.config" ;;
                blank_slate_peripheral) grep -qx "CONFIG_ZMK_SPLIT=y" "build/$label/zephyr/.config"; grep -qx "# CONFIG_ZMK_SPLIT_ROLE_CENTRAL is not set" "build/$label/zephyr/.config" ;;
                halcyon_dongle) grep -qx "CONFIG_ZMK_SPLIT_ROLE_CENTRAL=y" "build/$label/zephyr/.config"; grep -qx "CONFIG_ZMK_FEATURE_BRAILLE=y" "build/$label/zephyr/.config" ;;
                *_right) grep -qx "CONFIG_ZMK_SPLIT=y" "build/$label/zephyr/.config" ;;
                *_left) grep -qx "CONFIG_ZMK_SPLIT=y" "build/$label/zephyr/.config"; grep -qx "CONFIG_ZMK_SPLIT_ROLE_CENTRAL=y" "build/$label/zephyr/.config"; grep -qx "CONFIG_ZMK_FEATURE_BRAILLE=y" "build/$label/zephyr/.config" ;;
                *) grep -qx "CONFIG_ZMK_FEATURE_BRAILLE=y" "build/$label/zephyr/.config" ;;
            esac
            mkdir -p firmware
            cp "build/$label/zephyr/zmk.uf2" "firmware/$label.uf2"
        }
        case "$KEYBOARD" in
            blank_slate) build blank_slate blank_slate/nrf52840/zmk "" ;;
            blank_slate_dongle)
                build halcyon_dongle halcyon_dongle/nrf52840/zmk blank_slate_dongle
                build blank_slate_peripheral blank_slate/nrf52840/zmk "" -DCONFIG_ZMK_SPLIT=y -DCONFIG_ZMK_SPLIT_ROLE_CENTRAL=n -DCONFIG_ZMK_USB=n
                build halcyon_dongle_settings_reset halcyon_dongle/nrf52840/zmk settings_reset
                build blank_slate_settings_reset blank_slate/nrf52840/zmk settings_reset
                ;;
            chocv) build chocv mikoto@7.2.0 chocv ;;
            paintbrush) build paintbrush_left nice_nano_v2 qbf_paintbrush_left; build paintbrush_right nice_nano_v2 qbf_paintbrush_right ;;
            toucan) build toucan_left xiao_ble//zmk "toucan_left rgbled_adapter"; build toucan_right xiao_ble//zmk "toucan_right rgbled_adapter" ;;
            viterbi) build viterbi_left nice_nano_v2 viterbi_left; build viterbi_right nice_nano_v2 viterbi_right ;;
            keyball61) build keyball61_left nice_nano/nrf52840/zmk keyball61_left; build keyball61_right nice_nano/nrf52840/zmk keyball61_right ;;
            sofle) build sofle_left nice_nano_v2 sofle_left; build sofle_right nice_nano_v2 sofle_right ;;
        esac
    '
    mkdir -p "$root/$name/firmware"
    cp "$workspace"/firmware/* "$root/$name/firmware/"
done
