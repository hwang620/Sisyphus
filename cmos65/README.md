# RX65_AZ4 · A self-calibrating 65 nm CMOS receiver

RX65_AZ4 extends the discrete Sisyphus receiver to 65 nm CMOS. It keeps the
pulse-width interface and replaces two external bias voltages with on-chip
offset sampling. At startup, a feedback switch closes while the RF input is
quiet. A capacitor stores the offset, and a timer then opens the switch and
enables the output buffer. The decoder timestamps the falling edge of each
pulse at half the supply voltage.

[Full layout](reference/az4.png) · [Circuit](physical/az_cell.py) · [Layout generator](physical/layout.py)

The 149.085 × 118.4 µm core (0.01765 mm²) contains 27 MOS transistors, six MIM
capacitors and two polysilicon resistor arrays. Cell-level verification found
no violations across 1,338 DRC checks. All three LVS comparisons matched.

## Post-layout simulation

**At 0.50 V, the receiver consumed 19.05 pJ from cold start through one symbol.**
The Spectre simulations used the extracted core at the typical process corner
(TT), 27 °C. A 50 Ω source supplied two in-phase chirps at 433 MHz
(SF7, 125 kHz bandwidth) with a summed available power of −45 dBm. Both runs decoded
symbol 48 correctly.

| Supply | Startup energy (360 µs) | Mean RX power (1,024 µs) | RX energy | Total energy |
| --- | ---: | ---: | ---: | ---: |
| 0.48 V | 3.61 pJ | 9.85 nW | 10.08 pJ | 13.69 pJ |
| 0.50 V | 4.98 pJ | 13.74 nW | 14.07 pJ | 19.05 pJ |

The energy figures include the startup timer and output buffer. Supply
conversion, external pulse timing and digital decoding are excluded.

### Why use 0.50 V?

The lower supply saved energy, but device mismatch made the shortest pulse
(symbol 127) harder to decode. We tested both voltages with the same 24 local
mismatch samples. Eight also covered the transition from symbol 1 to 127.

| Supply | Ready by 360 µs | Symbol 127 decoded | Both symbols decoded (1 → 127) |
| --- | ---: | ---: | ---: |
| 0.48 V | 19/24 | 12/24 | 4/8 |
| 0.50 V | 24/24 | 24/24 | 8/8 |

The RF tests began after 720 µs, by which time every sample had completed
startup. The misses at 0.48 V persisted even with that extra time, so we use
0.50 V for functional demonstrations.

## Generate the design files

From the repository root, run with Python 3.9 or later:

```sh
python cmos65/physical/generate.py
```

The [generator](physical/generate.py) writes Virtuoso SKILL scripts, a CDL
netlist and the device configuration to `results/cmos65/source/RX65_AZ4/`.
It checks the layout script, netlist and configuration against the
[hashes from the extraction run](reference/design_sha256.json).

To inspect the two operating points in Virtuoso, use `tb.il` for 0.48 V and
`tb50.il` for 0.50 V. These are schematic testbenches. Repeating the
post-layout simulations requires a licensed 65 nm PDK, parasitic extraction
and Spectre.
