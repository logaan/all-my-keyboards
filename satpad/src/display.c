#include <string.h>

#include <zephyr/device.h>
#include <zephyr/drivers/display.h>
#include <zephyr/init.h>
#include <zephyr/kernel.h>

#include <zmk/activity.h>
#include <zmk/events/activity_state_changed.h>
#include <zmk/events/keycode_state_changed.h>
#include <zmk/hid.h>

#define OLED_NODE DT_CHOSEN(zephyr_display)
#define WIDTH DT_PROP(OLED_NODE, width)
#define HEIGHT DT_PROP(OLED_NODE, height)

static const struct device *const oled = DEVICE_DT_GET(OLED_NODE);
static uint8_t frame[WIDTH * HEIGHT / 8];

static const struct display_buffer_descriptor frame_desc = {
    .buf_size = sizeof(frame), .width = WIDTH, .height = HEIGHT, .pitch = WIDTH,
};

/* Display in portrait at 270 degrees, as in the author's QMK firmware. */
static void pixel(unsigned int x, unsigned int y) {
    const unsigned int col = WIDTH - 1 - y;
    frame[(x / 8) * WIDTH + col] |= BIT(x % 8);
}

struct glyph {
    char letter;
    uint8_t rows[7];
};

static const struct glyph glyphs[] = {
    {'A', {14, 17, 17, 31, 17, 17, 17}},
    {'C', {14, 17, 16, 16, 16, 17, 14}},
    {'D', {30, 17, 17, 17, 17, 17, 30}},
    {'G', {14, 17, 16, 23, 17, 17, 14}},
    {'P', {30, 17, 17, 30, 16, 16, 16}},
    {'S', {15, 16, 16, 14, 1, 1, 30}},
    {'T', {31, 4, 4, 4, 4, 4, 4}},
};

static void draw_char(char letter, unsigned int x, unsigned int y, bool inverted) {
    for (size_t i = 0; i < ARRAY_SIZE(glyphs); i++) {
        if (glyphs[i].letter != letter) {
            continue;
        }

        for (unsigned int row = 0; row < 8; row++) {
            uint8_t bits = row < 7 ? glyphs[i].rows[row] : 0;
            for (unsigned int col = 0; col < 6; col++) {
                bool lit = col < 5 && (bits & BIT(4 - col));
                if (lit != inverted) {
                    pixel(x + col, y + row);
                }
            }
        }
        return;
    }
}

static void redraw(uint8_t mods) {
    static const uint8_t masks[] = {
        MOD_LSFT | MOD_RSFT, MOD_LCTL | MOD_RCTL, MOD_LALT | MOD_RALT, MOD_LGUI | MOD_RGUI,
    };

    memset(frame, 0, sizeof(frame));
    for (size_t i = 0; i < 3; i++) {
        draw_char("SAT"[i], 6 * i, 0, false);
        draw_char("PAD"[i], 12 + 6 * i, 8, false);
    }
    for (size_t i = 0; i < ARRAY_SIZE(masks); i++) {
        draw_char("SCAG"[i], 6 + 6 * i, 112, (mods & masks[i]) != 0);
    }
}

static void update_oled(struct k_work *work) {
    static bool awake;
    static uint8_t shown_mods;

    if (!device_is_ready(oled)) {
        return; /* The panel is optional. */
    }
    if (zmk_activity_get_state() != ZMK_ACTIVITY_ACTIVE) {
        if (awake && display_blanking_on(oled) == 0) {
            awake = false;
        }
        return;
    }

    uint8_t mods = zmk_hid_get_explicit_mods();
    if (!awake || mods != shown_mods) {
        redraw(mods);
        if (display_write(oled, 0, 0, &frame_desc, frame) == 0) {
            shown_mods = mods;
            if (!awake && display_blanking_off(oled) == 0) {
                awake = true;
            }
        }
    }
}

static K_WORK_DELAYABLE_DEFINE(oled_work, update_oled);

static int oled_init(void) {
    k_work_schedule(&oled_work, K_MSEC(10));
    return 0;
}

SYS_INIT(oled_init, APPLICATION, CONFIG_APPLICATION_INIT_PRIORITY);

static int oled_event(const zmk_event_t *event) {
    const struct zmk_keycode_state_changed *key = as_zmk_keycode_state_changed(event);
    if (as_zmk_activity_state_changed(event) ||
        (key && (key->explicit_modifiers || is_mod(key->usage_page, key->keycode)))) {
        /* Read HID state in work after the keycode event has been handled. */
        k_work_reschedule(&oled_work, K_MSEC(10));
    }
    return ZMK_EV_EVENT_BUBBLE;
}

ZMK_LISTENER(satpad_oled, oled_event);
ZMK_SUBSCRIPTION(satpad_oled, zmk_activity_state_changed);
ZMK_SUBSCRIPTION(satpad_oled, zmk_keycode_state_changed);
