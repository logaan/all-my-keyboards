#pragma once
#include <stdbool.h>
#include <stdint.h>

struct k0_debounce {
    uint8_t stable[6];
    uint8_t last[6];
    uint8_t count[6][5];
};

static bool k0_debounce_key(struct k0_debounce *state, int row, int col, bool pressed) {
    uint8_t mask = (uint8_t)(1U << col);
    bool previous = (state->last[row] & mask) != 0;
    if (pressed == previous) {
        if (state->count[row][col] < 5) state->count[row][col]++;
    } else {
        state->count[row][col] = 0;
    }
    if (pressed) state->last[row] |= mask;
    else state->last[row] &= (uint8_t)~mask;
    if (state->count[row][col] != 5 || pressed == ((state->stable[row] & mask) != 0)) return false;
    if (pressed) state->stable[row] |= mask;
    else state->stable[row] &= (uint8_t)~mask;
    return true;
}

static int k0_shift_bit(int step) {
    return step == 5 ? 0 : 1;
}
