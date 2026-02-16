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
