#!/usr/bin/env python3
"""Benchmark NES emulator performance — runs headless for N frames."""
import sys
from timeit import default_timer as timer
from NESEmulator.rom import ROM

# Try Cython first
try:
    from NESEmulator.ppu_opt import PPU
    from NESEmulator.cpu_opt import CPU
    print("Using Cython-optimized modules")
except ImportError:
    from NESEmulator.ppu import PPU
    from NESEmulator.cpu import CPU
    print("Using pure Python modules")


def benchmark(rom_path: str, num_frames: int = 600):
    rom = ROM(rom_path)
    ppu = PPU(rom)
    cpu = CPU(ppu, rom)
    ticks = 0
    frames = 0
    start = timer()

    while frames < num_frames:
        cpu.step()
        new_ticks = cpu.cpu_ticks - ticks
        ppu.run_cycles(new_ticks * 3)

        if ppu.frame_ready:
            ppu.frame_ready = False
            frames += 1
            if frames % 60 == 0:
                elapsed = timer() - start
                print(f"  Frame {frames}/{num_frames} — {frames / elapsed:.1f} FPS")

        if ppu.nmi_pending:
            ppu.nmi_pending = False
            cpu.trigger_NMI()

        ticks += new_ticks

    total = timer() - start
    fps = num_frames / total
    print(f"\n{'=' * 40}")
    print(f"  Frames: {num_frames}")
    print(f"  Time:   {total:.2f}s")
    print(f"  FPS:    {fps:.1f}  ({fps / 60 * 100:.0f}% of 60)")
    print(f"{'=' * 40}")
    return fps


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python benchmark_nes.py <rom_file> [num_frames]")
        sys.exit(1)
    benchmark(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 600)
