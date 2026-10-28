#define DT_DRV_COMPAT keychron_k0_kscan
#include <zephyr/device.h>
#include <zephyr/drivers/gpio.h>
#include <zephyr/drivers/kscan.h>
#include <zephyr/kernel.h>
#include <zephyr/sys/atomic.h>
#include "scan_logic.h"

struct k0_config {
    struct gpio_dt_spec rows[6];
    struct gpio_dt_spec data;
    struct gpio_dt_spec clock;
    struct gpio_dt_spec latch;
};

struct k0_data {
    const struct device *dev;
    kscan_callback_t callback;
    struct k_work_delayable work;
    atomic_t enabled;
    struct k0_debounce debounce;
};

static void shift(const struct k0_config *cfg, int bit) {
    gpio_pin_set_dt(&cfg->data, bit);
    gpio_pin_set_dt(&cfg->clock, 1);
    k_busy_wait(1);
    gpio_pin_set_dt(&cfg->clock, 0);
    gpio_pin_set_dt(&cfg->latch, 1);
    k_busy_wait(1);
    gpio_pin_set_dt(&cfg->latch, 0);
}

static void scan(struct k_work *work) {
    struct k0_data *data = CONTAINER_OF(k_work_delayable_from_work(work), struct k0_data, work);
    const struct device *dev = data->dev;
    const struct k0_config *cfg = dev->config;
    if (!atomic_get(&data->enabled)) return;
    uint8_t current[6] = {0};
    for (int step = 0; step < 6; step++) shift(cfg, k0_shift_bit(step));
    for (int col = 0; col < 5; col++) {
        k_busy_wait(10);
        for (int row = 0; row < 6; row++) {
            if (gpio_pin_get_dt(&cfg->rows[row]) > 0) current[row] |= BIT(col);
        }
        shift(cfg, k0_shift_bit(col + 6));
    }
    for (int row = 0; row < 6; row++) {
        for (int col = 0; col < 5; col++) {
            bool pressed = (current[row] & BIT(col)) != 0;
            if (k0_debounce_key(&data->debounce, row, col, pressed) && atomic_get(&data->enabled)) {
                data->callback(dev, row, col, pressed);
            }
        }
    }
    if (atomic_get(&data->enabled)) k_work_reschedule(&data->work, K_MSEC(1));
}

static int configure(const struct device *dev, kscan_callback_t callback) {
    if (!callback) return -EINVAL;
    ((struct k0_data *)dev->data)->callback = callback;
    return 0;
}

static int enable(const struct device *dev) {
    struct k0_data *data = dev->data;
    if (!data->callback) return -EINVAL;
    atomic_set(&data->enabled, 1);
    k_work_reschedule(&data->work, K_NO_WAIT);
    return 0;
}

static int disable(const struct device *dev) {
    struct k0_data *data = dev->data;
    atomic_set(&data->enabled, 0);
    k_work_cancel_delayable(&data->work);
    return 0;
}

static int init(const struct device *dev) {
    const struct k0_config *cfg = dev->config;
    struct k0_data *data = dev->data;
    data->dev = dev;
    for (int i = 0; i < 6; i++) {
        if (!gpio_is_ready_dt(&cfg->rows[i])) return -ENODEV;
        int err = gpio_pin_configure_dt(&cfg->rows[i], GPIO_INPUT | GPIO_PULL_UP);
        if (err) return err;
    }
    const struct gpio_dt_spec *outputs[] = {&cfg->data, &cfg->clock, &cfg->latch};
    for (int i = 0; i < 3; i++) {
        if (!gpio_is_ready_dt(outputs[i])) return -ENODEV;
        int err = gpio_pin_configure_dt(outputs[i], GPIO_OUTPUT_INACTIVE);
        if (err) return err;
    }
    k_work_init_delayable(&data->work, scan);
    return 0;
}

static const struct kscan_driver_api api = {
    .config = configure,
    .enable_callback = enable,
    .disable_callback = disable,
};

static struct k0_data data;
static const struct k0_config config = {
    .rows = {GPIO_DT_SPEC_INST_GET_BY_IDX(0, row_gpios, 0), GPIO_DT_SPEC_INST_GET_BY_IDX(0, row_gpios, 1), GPIO_DT_SPEC_INST_GET_BY_IDX(0, row_gpios, 2), GPIO_DT_SPEC_INST_GET_BY_IDX(0, row_gpios, 3), GPIO_DT_SPEC_INST_GET_BY_IDX(0, row_gpios, 4), GPIO_DT_SPEC_INST_GET_BY_IDX(0, row_gpios, 5)},
    .data = GPIO_DT_SPEC_INST_GET(0, data_gpios),
    .clock = GPIO_DT_SPEC_INST_GET(0, clock_gpios),
    .latch = GPIO_DT_SPEC_INST_GET(0, latch_gpios),
};
DEVICE_DT_INST_DEFINE(0, init, NULL, &data, &config, POST_KERNEL, CONFIG_KERNEL_INIT_PRIORITY_DEVICE, &api);
