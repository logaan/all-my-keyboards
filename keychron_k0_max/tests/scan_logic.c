#include <assert.h>
#include "../config/boards/shields/k0_max/scan_logic.h"

int main(void) {
    unsigned shift_register = 0;
    for (int step = 0; step < 6; step++) shift_register = ((shift_register << 1) | k0_shift_bit(step)) & 31;
    for (int col = 0; col < 5; col++) {
        assert(shift_register == (31U ^ (1U << col)));
        shift_register = ((shift_register << 1) | k0_shift_bit(col + 6)) & 31;
    }
    struct k0_debounce state = {0};
    for (int sample = 0; sample < 5; sample++) {
        assert(!k0_debounce_key(&state, 1, 0, true));
        assert(!k0_debounce_key(&state, 3, 4, true));
    }
    assert(k0_debounce_key(&state, 1, 0, true));
    assert(k0_debounce_key(&state, 3, 4, true));
    assert(!k0_debounce_key(&state, 1, 0, false));
    assert(!k0_debounce_key(&state, 1, 0, true));
    for (int sample = 0; sample < 5; sample++) assert(!k0_debounce_key(&state, 1, 0, false));
    assert(k0_debounce_key(&state, 1, 0, false));
    assert(state.stable[3] == (1U << 4));
    return 0;
}
