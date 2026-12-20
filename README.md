# Sisyphus

Sisyphus turns a LoRa chirp into a pulse whose width encodes the symbol.
This artifact includes the receiver model and board
designs for the receiver described in our [MobiCom 2024 paper](https://doi.org/10.1145/3636534.3690686)
and [IEEE Transactions on Networking extension](https://doi.org/10.1109/TON.2025.3648008).

The MATLAB model lets you reproduce the receiver simulations before fabricating
a board. You can trace a chirp through the analog front end to the decoded
symbol and compare filter settings and detection thresholds on the same noisy
frames. This makes it easier to decide which designs to test on the bench.

<p align="center">
  <a href="cmos65/reference/az4.png"><img src="cmos65/reference/az4.png" width="520" alt="Full layout of the RX65_AZ4 receiver with the active circuitry across the center"></a>
  <br>
  <sub>RX65_AZ4 · A 65 nm CMOS follow-up to the discrete prototype. <a href="cmos65/README.md">Circuit and simulation results</a></sub>
</p>

## Quick start

From the repository root in MATLAB (tested with R2024b), run

```matlab
run_reproduction();
assertSuccess(runtests('tests'))
```

Outputs go to `results/`. Communications Toolbox enables the optional coded packet tests.

## Firmware and CMOS

With Python 3.9+ and a C99 compiler, run the decoder tests and generate the
RX65_AZ4 layout and schematic scripts and CDL netlist in `results/cmos65/source/`.

```sh
python3 tools/check_replay.py
python3 cmos65/physical/generate.py
```

## Repository guide

### Receiver boards

The table lists the current design files for each receiver.

| Board | Receive path | Design files |
| --- | --- | --- |
| [Base](hardware/base/) | Diode detector, amplifier, and comparator | [Schematic](hardware/base/LoRaRX.SchDoc) · [PCB](hardware/base/LoRaRX.PcbDoc) |
| [Amplified](hardware/amp/) | Adds two 2N3904 transistor stages | [Schematic](hardware/amp/LoRaRX.SchDoc) · [PCB](hardware/amp/LoRaRX.PcbDoc) |
| Switchable | Adds an SPDT switch and MOSFET power control | [KiCad PCB](hardware/switchable/LoRaRX-HMC536.kicad_pcb) |

For the switchable receiver, use a separate 3.3 V domain for TP1 and SW_MCU. High selects the amplifier and low selects the bypass.

### Firmware

| File | Purpose |
| --- | --- |
| [`firmware/pwm_rx.h`](firmware/pwm_rx.h) | Decoder state, initialization, and symbol callback interface |
| [`firmware/pwm_rx.c`](firmware/pwm_rx.c) | Decodes timestamped comparator transitions into LoRa symbols |
| [`firmware/replay.c`](firmware/replay.c) | Replays a CSV of timer edges on a host computer |
| [`tools/check_replay.py`](tools/check_replay.py) | Builds the C decoder and checks it against generated test cases |

### MATLAB and CMOS

| Path | Purpose |
| --- | --- |
| [`run_reproduction.m`](run_reproduction.m) | Runs the link and receiver simulations |
| [`run_receiver.m`](run_receiver.m) · [`analyze_capture.m`](analyze_capture.m) | Simulates continuous frames and decodes captured pulse edges |
| [`+sisyphus/`](+sisyphus/) | Chirp generation, analog front-end models, synchronization, and pulse decoding |
| [`private/`](private/) | Link simulation, coded packet trials, and plotting helpers |
| [`tests/`](tests/) | MATLAB unit tests for the link and receiver |
| [`check_phy.m`](check_phy.m) · [`third_party/LoRaPHY/`](third_party/LoRaPHY/) | Interoperability checks against LoRaPHY |
| [`cmos65/`](cmos65/) | Circuit connectivity, Virtuoso cell generation, and Spectre netlisting |
| [`cmos65/physical/`](cmos65/physical/) | [Generate](cmos65/physical/generate.py) the RX65_AZ4 schematic and layout scripts, testbench, and CDL netlist |
| [`cmos65/reference/`](cmos65/reference/) | Layout preview and checksums for the generated design files |
