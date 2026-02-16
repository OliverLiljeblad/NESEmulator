# NESEmulator/__main__.py
# From Computer Science from Scratch
# Copyright 2024 David Kopec
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
import sys
import os
from argparse import ArgumentParser
from NESEmulator.rom import ROM
import pygame
from timeit import default_timer as timer

# Try Cython-optimized modules, fall back to pure Python
try:
    from NESEmulator.ppu_opt import PPU, NES_WIDTH, NES_HEIGHT
    from NESEmulator.cpu_opt import CPU
    _USING_CYTHON = True
except ImportError:
    from NESEmulator.ppu import PPU, NES_WIDTH, NES_HEIGHT
    from NESEmulator.cpu import CPU
    _USING_CYTHON = False


def run(rom: ROM, name: str):
    pygame.init()
    screen = pygame.display.set_mode((NES_WIDTH, NES_HEIGHT), 0, 24)
    pygame.display.set_caption(f"NES Emulator - {os.path.basename(name)}")

    ppu = PPU(rom)
    cpu = CPU(ppu, rom)
    ticks = 0
    frame_count = 0
    fps_timer = timer()
    current_fps = 0.0

    # FPS overlay
    font = pygame.font.SysFont('Arial', 14)
    last_fps_text = None
    fps_surface = None

    while True:
        # Run CPU+PPU until a frame is ready
        while not ppu.frame_ready:
            cpu.step()
            new_ticks = cpu.cpu_ticks - ticks
            ppu.run_cycles(new_ticks * 3)

            if ppu.nmi_pending:
                ppu.nmi_pending = False
                cpu.trigger_NMI()

            ticks += new_ticks

        ppu.frame_ready = False

        # Handle input once per frame
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                sys.exit()
            if event.type not in (pygame.KEYDOWN, pygame.KEYUP):
                continue
            pressed = event.type == pygame.KEYDOWN
            key = event.key
            if key == pygame.K_LEFT:
                cpu.joypad1.left = pressed
            elif key == pygame.K_RIGHT:
                cpu.joypad1.right = pressed
            elif key == pygame.K_UP:
                cpu.joypad1.up = pressed
            elif key == pygame.K_DOWN:
                cpu.joypad1.down = pressed
            elif key == pygame.K_x:
                cpu.joypad1.a = pressed
            elif key == pygame.K_z:
                cpu.joypad1.b = pressed
            elif key == pygame.K_s:
                cpu.joypad1.start = pressed
            elif key == pygame.K_a:
                cpu.joypad1.select = pressed

        # Render
        pygame.surfarray.blit_array(screen, ppu.display_buffer)

        # FPS counter
        frame_count += 1
        now = timer()
        elapsed = now - fps_timer
        if elapsed >= 1.0:
            current_fps = frame_count / elapsed
            frame_count = 0
            fps_timer = now
            fps_text = f'{current_fps:.0f} FPS'
            if fps_text != last_fps_text:
                last_fps_text = fps_text
                fps_surface = font.render(fps_text, True, (0, 255, 0), (0, 0, 0))

        if fps_surface is not None:
            screen.blit(fps_surface, (4, 4))
        pygame.display.flip()


if __name__ == "__main__":
    if _USING_CYTHON:
        print("Using Cython-optimized modules")
    else:
        print("Using pure Python (run 'python setup.py build_ext --inplace' for Cython)")

    file_parser = ArgumentParser("NESEmulator")
    file_parser.add_argument("rom_file",
                             help="An NES game file in iNES format.")
    arguments = file_parser.parse_args()
    game = ROM(arguments.rom_file)
    run(game, arguments.rom_file)
