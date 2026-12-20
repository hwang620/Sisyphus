#include "pwm_rx.h"

bool pwm_init(pwm_rx *s, uint32_t sf, uint32_t os, uint32_t count,
              uint32_t first_tick, unsigned level, pwm_emit emit, void *context)
{
    if (!s || !emit || sf < 7 || sf > 12 || os < 4 || os > 4096 ||
        !count || level > 1) return false;
    *s = (pwm_rx){0};
    s->best = INT32_MIN;
    s->n = 1u << sf;
    s->os = os;
    s->length = s->n * os;
    s->wanted = count;
    s->tick = first_tick;
    s->high = level != 0;
    s->emit = emit;
    s->context = context;
    return true;
}

static void consume(pwm_rx *s, uint32_t dt)
{
    /* One constant-level run can span many symbols, including consecutive 0s. */
    uint32_t skip = dt < s->skip ? dt : s->skip;
    s->skip -= skip;
    dt -= skip;
    while (dt && s->complete < s->wanted) {
        uint32_t left = s->length - s->used;
        uint32_t part = dt < left ? dt : left;
        uint32_t end = s->used + part;
        /* The score 2*high_ticks-prefix_length is monotone inside a run.
         * Check the last chip boundary of a high run, the first of a low run. */
        uint32_t k = s->high ? end / s->os : s->used / s->os + 1;
        uint32_t pos = k * s->os;
        if (pos > s->used && pos <= end) {
            uint32_t high = s->highs + (s->high ? pos - s->used : 0u);
            int32_t score = (int32_t)(2u * high) - (int32_t)pos;
            if (score > s->best) {
                s->best = score;
                s->width = k;
            }
        }
        if (s->high) s->highs += part;
        s->used = end;
        dt -= part;
        if (end == s->length) {
            uint32_t candidate = s->n - s->width;
            int32_t symbol = s->best > 0 ? (int32_t)candidate : -1;
            uint32_t mismatch = s->highs - (s->best > 0 ? (uint32_t)s->best : 0u);
            s->complete++;
            s->emit(s->context, s->complete, symbol, mismatch, candidate);
            s->used = s->highs = s->width = 0;
            s->best = INT32_MIN;
        }
    }
}

bool pwm_update(pwm_rx *s, uint32_t tick, unsigned level)
{
    if (!s || s->finished || tick <= s->tick || level > 1) return false;
    uint32_t dt = tick - s->tick;
    s->finished = (level == (unsigned)s->high);
    if (s->locked) {
        consume(s, dt);
    } else if (s->high && level == 0) {
        if (dt >= s->length/16u) {
            s->anchor = tick;
            s->candidate = true;
            s->spikes = 0;
        } else if (s->candidate) {
            s->spikes += dt;
            if (s->spikes >= s->length/16u) s->candidate = false;
        }
    } else if (!s->high && s->candidate && level == 1) {
        dt = tick - s->anchor;
        uint32_t expected = 32u*s->os + 9u*s->length/4u;
        uint32_t tolerance = s->length/8u;
        if (dt >= expected - tolerance && dt <= expected + tolerance) {
            s->locked = true;
            if (dt < expected) s->skip = expected - dt;
            else consume(s, dt - expected);
        }
    }
    s->tick = tick;
    s->high = level != 0;
    return true;
}
