#ifndef SISYPHUS_PWM_RX_H
#define SISYPHUS_PWM_RX_H
#include <stdint.h>
#include <stdbool.h>

/* Active-high comparator. One frame per state. No allocation or hardware I/O. */
typedef void (*pwm_emit)(void *context, uint32_t index, int32_t symbol,
                         uint32_t mismatch, uint32_t candidate);

typedef struct {
    uint32_t n, os, length, wanted, tick, skip, used, highs, width;
    int32_t best;
    uint32_t complete; /* emitted symbol count, including -1 erasures */
    uint32_t anchor, spikes;
    bool high, candidate, locked, finished;
    pwm_emit emit;
    void *context;
} pwm_rx;

bool pwm_init(pwm_rx *s, uint32_t sf, uint32_t ticks_per_chip, uint32_t count,
              uint32_t first_tick, unsigned first_level, pwm_emit emit, void *context);

/* Feed each transition in chronological order. The final call repeats the
 * current level at the exclusive end tick. Extend timer rollovers upstream. */
bool pwm_update(pwm_rx *s, uint32_t tick, unsigned level);
#endif
