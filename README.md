# NES Emulator (Standalone)

A standalone extraction of the NES emulator from the *ComputerScienceFromScratch* project.

This repo contains only the NES emulator and the files needed to run, benchmark, and test it.

## Included

- `NESEmulator/`
  - `__main__.py`
  - `cpu.py`
  - `ppu.py`
  - `rom.py`
  - `Games/` (sample ROMs)
  - `Tests/` (CPU test ROMs + reference logs)
- `tests/test_nesemulator.py`
- `benchmark_nes.py`
- `setup.py` (Cython build)
- `requirements.txt`
- `LICENSE`

## Requirements

- Python 3.11+
- macOS / Linux / Windows

## Quick Start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python setup.py build_ext --inplace
python -m NESEmulator NESEmulator/Games/brix.nes
```

## Controls

- Arrow keys: D-pad
- `X`: A button
- `Z`: B button
- `S`: Start
- `A`: Select

## Run another game

```bash
python -m NESEmulator NESEmulator/Games/Chase.nes
```

## Benchmark

```bash
python benchmark_nes.py NESEmulator/Games/brix.nes 600
```

## Performance (Before vs Now)

Measured on the same machine while benchmarking this project:

| Stage | Approx FPS |
|---|---:|
| Original baseline (pure Python) | ~23 FPS |
| First Cython pass | ~32 FPS |
| Optimized pure Python loop/rendering | ~49 FPS |
| Current Cython build (brix.nes) | ~67.7 FPS |
| Current Cython build (Chase.nes) | ~60.6 FPS |

### Summary

- Started around **23 FPS**
- Now runs around **60–68 FPS** with Cython (depending on game)
- This is about **2.6x to 3x faster** than the original baseline

## How it got faster (simple explanation)

The biggest gains came from reducing Python overhead in tight loops:

1. **Batched PPU stepping**
  - Instead of advancing one PPU cycle at a time in Python, cycles are processed in batches.
2. **Main loop cleanup**
  - Input/events are handled once per frame instead of per CPU instruction.
3. **Hot path caching**
  - Frequently used lookups in render loops are cached as local variables.
4. **Background/sprite render fast paths**
  - Transparent rows/pixels are skipped faster where possible.
5. **Cython on top of Python optimizations**
  - After making Python-side improvements, Cython pushes performance over 60 FPS.

## Verify performance yourself

Run these commands and compare results:

```bash
# brix benchmark
python benchmark_nes.py NESEmulator/Games/brix.nes 600

# Chase benchmark
python benchmark_nes.py NESEmulator/Games/Chase.nes 600
```

## Run tests

```bash
python -m unittest tests.test_nesemulator -v
```

## Publish to your own GitHub repo

After creating an empty GitHub repo, run:

```bash
cd /path/to/NESEmulator_release
git init
git add .
git commit -m "Initial standalone NES emulator"
git branch -M main
git remote add origin https://github.com/<your-user>/<your-repo>.git
git push -u origin main
```

If your remote already exists, use:

```bash
git remote set-url origin https://github.com/<your-user>/<your-repo>.git
git push -u origin main
```
