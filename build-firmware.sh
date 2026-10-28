#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "$0")" && pwd)
if [ "$#" -eq 0 ]; then
    set -- blank_slate chocv paintbrush toucan viterbi sofle keyball61 keychron_k0_max
fi
for name in "$@"; do
    case "$name" in
        blank_slate|chocv|paintbrush|toucan|viterbi|sofle|keyball61|keychron_k0_max) ;;
        *) printf 'Unknown keyboard: %s\n' "$name" >&2; exit 2 ;;
    esac
    workspace="$root/.build/$name"
    mkdir -p "$workspace"
    rm -rf "$workspace/config"
    cp -R "$root/$name/config" "$workspace/config"
    image=zmkfirmware/zmk-build-arm:stable
    if [ "$name" = paintbrush ] || [ "$name" = viterbi ] || [ "$name" = sofle ] || [ "$name" = keychron_k0_max ]; then image=zmkfirmware/zmk-build-arm:3.5; fi
    docker run --rm -v "$workspace:/work" -w /work -e KEYBOARD="$name" "$image" bash -euo pipefail -c '
        if [ ! -f .west/config ]; then west init -l config; fi
        west update --narrow -o=--depth=1
        west zephyr-export
        build() {
            local label="$1" board="$2" shield="$3"
            local args=(-DZMK_CONFIG=/work/config)
            if [ -n "$shield" ]; then args+=("-DSHIELD=$shield"); fi
            west build -p always -d "build/$label" -s zmk/app -b "$board" -- "${args[@]}"
            case "$label" in
                *_right) grep -qx "CONFIG_ZMK_SPLIT=y" "build/$label/zephyr/.config" ;;
                *_left) grep -qx "CONFIG_ZMK_SPLIT=y" "build/$label/zephyr/.config"; grep -qx "CONFIG_ZMK_SPLIT_ROLE_CENTRAL=y" "build/$label/zephyr/.config"; grep -qx "CONFIG_ZMK_FEATURE_BRAILLE=y" "build/$label/zephyr/.config" ;;
                *) grep -qx "CONFIG_ZMK_FEATURE_BRAILLE=y" "build/$label/zephyr/.config" ;;
            esac
            mkdir -p firmware
            if [ "$label" = keychron_k0_max ]; then
                cp "build/$label/zephyr/zmk.bin" "firmware/$label.bin"
            else
                cp "build/$label/zephyr/zmk.uf2" "firmware/$label.uf2"
            fi
        }
        case "$KEYBOARD" in
            blank_slate) build blank_slate blank_slate/nrf52840/zmk "" ;;
            chocv) build chocv mikoto@7.2.0 chocv ;;
            paintbrush) build paintbrush_left nice_nano_v2 qbf_paintbrush_left; build paintbrush_right nice_nano_v2 qbf_paintbrush_right ;;
            toucan) build toucan_left xiao_ble//zmk "toucan_left rgbled_adapter"; build toucan_right xiao_ble//zmk "toucan_right rgbled_adapter" ;;
            viterbi) build viterbi_left nice_nano_v2 viterbi_left; build viterbi_right nice_nano_v2 viterbi_right ;;
            keychron_k0_max) build keychron_k0_max nucleo_l432kc k0_max ;;
            keyball61) build keyball61_left nice_nano/nrf52840/zmk keyball61_left; build keyball61_right nice_nano/nrf52840/zmk keyball61_right ;;
            sofle) build sofle_left nice_nano_v2 sofle_left; build sofle_right nice_nano_v2 sofle_right ;;
        esac
    '
    mkdir -p "$root/$name/firmware"
    cp "$workspace"/firmware/* "$root/$name/firmware/"
done
