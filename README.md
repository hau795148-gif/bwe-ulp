# Compute Only What Is Heard: reproducibility package

This package accompanies the paper "Compute Only What Is Heard: A
Listener-Adaptive Speech Bandwidth-Extension Processor With Self-Checking at a
Provably Minimum Rate". It lets a reader recompute the main numbers of the paper
without our hardware, and it contains

- the bit-exact integer reference of both networks in C, for 16- and 48-kHz output,
- the weights and descriptors of all 252 network programs at both rates,
- the predictor, the detector and the policy as integer models,
- the numerical checks of the theorems, and
- the data behind the tables and figures, with the code that recomputes the numbers.

**The hardware description (RTL) is not included**, nor are layouts, netlists,
process files or recorded speech. Power values are post-layout estimates of
designs that have not been fabricated. This package reproduces how the printed
numbers follow from the simulation results, not the power simulations.

## Quick start

You need Linux on a little-endian 64-bit machine, Python 3.10 or later, GCC
and G++ (C++17), Bash, and the OpenSSL headers (`libssl-dev` on
Debian-based systems). The package was tested with Python 3.10.12, GCC 9.5 and OpenSSL 3.0.2.

```bash
python3 -m venv ../venv && . ../venv/bin/activate
pip install -r requirements.txt
python3 run_checks.py
```

The last line of a successful run is `All checks passed`. The run takes
about one minute on a desktop processor with four parallel jobs. Nearly all of this
time is spent in `open/theorems/check.py`, which simulates long streams and
prints little while it works.

Three checks replay recorded speech and need the file `VCTK-Corpus-0.92.zip`
from [its publisher](https://datashare.ed.ac.uk/items/30e7453c-9ea8-48b4-8e18-f96d0dc62928/full):

```bash
python3 run_checks.py --vctk /path/to/VCTK-Corpus-0.92.zip
```

These replays add a few minutes, because one of them runs with the memory
checks of the compiler.

Every script also runs alone, for example `python3 -B open/results/check.py`.
The file `CHECKS.txt` holds the output of our own complete run.

## Which check supports which statement of the paper

| Statement in the paper | Check |
| --- | --- |
| Retained spectrum identical to the complete computation, every computed bin has a path to the output (Theorems 1 and 2) | `open/poison/check.py`: random noise in all omitted values, 12 cases, integer reference |
| Fewest checks on average for every stream length, 22,100 cases (Theorem 3) | `open/theorems/finite_bound.py`: exact optimization |
| Least energy of the checks for any policy with P1 and P2 (Discussion) | `open/theorems/energy_bound.py` |
| Both promises together need less than 1.6 times the checks of the more expensive one (Corollary 2) | `open/theorems/two_promises.py` |
| Lowest rate of checks 3.02%, blind time 0.31 s, mean miss rate of at most 1.05% in one hour (Theorems 3 and 4) | `open/results/paper_numbers.py` |
| Bound on misses, 45.0% against 0.93% for a sound that reacts to the checks (Theorem 4) | `open/theorems/check.py` |
| Integer predictor and detector | `open/policy/check.py` |
| 0.50 and 1.25 mW, 53.4% below the complete band, 22.4% below the fixed cutoff | `open/energy/listeners.py`: from the selected cutoffs and the energy per cutoff, L3; `open/results/paper_numbers.py` |
| All values belong to one set of weights | `WEIGHTS.sha256`, `open/reference/release_weights.py` |
| 21% saving against fixed cutoffs chosen in hindsight with at most the same mean miss rate | `open/results/paper_numbers.py`, `weights_and_fits/policy/equal_miss.csv` |
| Policies compared at 48 kHz, 5.23, 6.97 and 6.18 uJ per hop, worst miss rates | `open/results/paper_numbers.py` |
| Contribution of each circuit mechanism (Table IV) | `open/results/paper_numbers.py`, data in `open/energy/ablation_circuit.csv` |
| 252 programs, 20 of 2,772 pairs above the fixed cutoff | `open/results/paper_numbers.py`, `open/programs/check.py` |
| Arm, GPU and CPU run the same model bit for bit | `open/benchmarks/` (with the VCTK file) |
| Energy ratios to Arm, CPU and GPU (Fig. 23), 134 times for one Arm core | `open/results/paper_numbers.py` |
| The checks leave at least 96.6% of the saving against the complete band | `open/results/paper_numbers.py`, data in `weights_and_fits/energy/policy_steps.csv` |
| Policy in the five cases with the fixed cutoff, -1.2 to +4.3% | `open/results/paper_numbers.py` |
| 3,472 decisions and 542,400 samples on the routed netlists | totals only, `open/results/netlist_runs.csv` |
| ViSQOL gain of 0.137 and 0.147 on two unseen corpora, 1,008 clips, 95 speakers | `open/results/check.py`: from per-clip scores |
| Scores of AP-BWE, VM-ASR, mdctGAN and NU-Wave 2, telephone filter | `open/results/check.py`: from per-clip scores |
| Weights and operations of both networks at 48 kHz (Table V) | `open/results/network_size.py`: from the descriptors |
| Scores of the networks for bandwidth extension (Table V) | `open/results/networks.py`: 18 pairs from per-clip scores, data in `open/results/networks.csv` |
| Energy per output and input sample, projections to 28 nm (Table VI) | `open/results/paper_numbers.py`, data in `open/energy/processors.csv` |
| Policy equivalent to the complete band in HASPI and HASQI, 44 of 44 | `open/results/check.py`: from per-clip scores |
| Energy differences on two FPGA boards with their intervals | `open/energy/check.py`: from the measured windows |

The per-clip scores were computed with the public tools named in the paper.
The package contains the scores but neither the audio nor the weights of the
other models. UDM+ was scored on 530 of the 1,008 clips of unseen speech, with all
95 speakers, and on all 180 VCTK clips. The simulations of the hardware description, the formal proofs,
the timing and layout checks, and the measurements themselves cannot be
repeated with this package.

## Terms used in the files

- `F-D` is the large network, `F-J` the small one. `G100...` names the other programs.
- A hop is one time step of 5 ms, and `K` is the highest computed frequency bin.
- `policy` is the adaptive cutoff with its checks, `robust` or `fixed` the lowest
  safe fixed cutoff of a listener, and `full` the complete band.
- `N0` to `N7` and `S1` to `S3` are the 11 hearing profiles, where `N0` is normal hearing.
- `routed_16k` and `routed_48k` are the two final layouts. Numbered variants,
  `prior_policy` and `block_probe_policy` are earlier versions, kept as history.
- Corpus `N` is Nigerian English, `A` Latin American Spanish, `V` VCTK, and
  `S` English dialects of the British Isles, used during development.
- Sounds in the policy tables: `clean` speech, `n20`, `n10`, `n5` recorded noise and `w20`, `w10` white noise at
  that signal-to-noise ratio in dB, `b10` babble at 10 dB, `mus` music, `rev` reverberation, `tel` telephone band,
  `m12`, `m24` speech 12 and 24 dB lower.
- `L3` means a model or an estimate, `L4` a simulation or a host test, `L5+`
  data from a layout, and `L12` a measurement on an FPGA board.

In `weights_and_fits/policy/`, the energies at 16 kHz use the energy curve before the
final weights (differences of up to 0.8%); the final values behind Fig. 5 are in
`weights_and_fits/figures/paper/pol.json`.

`weights_and_fits/figures/paper/index.csv` describes each file of paper data.
In `ledger.json`, the entries `steps` and `closed` stem from an earlier way of
counting power and must not be combined with the entries `off`. Names of
circuit instances were replaced by neutral aliases.

## Corpora

The recordings are available from their publishers only:
[VCTK 0.92](https://datashare.ed.ac.uk/items/30e7453c-9ea8-48b4-8e18-f96d0dc62928/full),
[Hi-Fi TTS](https://www.openslr.org/109/),
[EARS](https://github.com/facebookresearch/ears_dataset),
[Nigerian English](https://www.openslr.org/70/),
[English dialects](https://www.openslr.org/83/),
[Chilean Spanish](https://www.openslr.org/71/) and
[Colombian Spanish](https://www.openslr.org/72/).

## Versions

Version 1.1 replaces the factors for glitches and metal fill of the 16-kHz design
by values simulated with the final weights. The estimated power of the large
network at 16 kHz changes from 498 to 501 uW. It also adds the checks of the
energy per input sample, of the price of the checks, and of Fig. 23.
The scores of UDM+ and the check of Corollary 2 are new.

## Licences

Code, documentation and measurement tables are available under the
[Apache License 2.0](LICENSE). Everything in `weights_and_fits/`, that is, the
weights, the fits and the data derived from them, is available for
non-commercial use under [CC BY-NC 4.0](LICENSE-WEIGHTS), because one of the
training corpora carries this restriction. [LICENSES.md](LICENSES.md) lists all
sources. Please cite the paper as given in [CITATION.cff](CITATION.cff).

## Integrity

`verify.py` compares every file with `MANIFEST.csv` and `RESULTS.sha256`, and
`scan.py` searches for private data. Both ignore `.git` and `__pycache__`.
