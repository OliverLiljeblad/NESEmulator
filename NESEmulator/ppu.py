# cython: language_level=3, boundscheck=False, wraparound=False, cdivision=True
# cython: initializedcheck=False, nonecheck=False, overflowcheck=False, infer_types=True
# NESEmulator/ppu.py
# From Computer Science from Scratch
# Copyright 2024 David Kopec
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http:#www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
from array import array
from NESEmulator.rom import ROM
import numpy as np

SPR_RAM_SIZE = 256
NAMETABLE_SIZE = 2048
PALETTE_SIZE = 32
NES_WIDTH = 256
NES_HEIGHT = 240
NES_PALETTE = [0x7C7C7C, 0x0000FC, 0x0000BC, 0x4428BC, 0x940084, 0xA80020,
               0xA81000, 0x881400, 0x503000, 0x007800, 0x006800, 0x005800,
               0x004058, 0x000000, 0x000000, 0x000000, 0xBCBCBC, 0x0078F8,
               0x0058F8, 0x6844FC, 0xD800CC, 0xE40058, 0xF83800, 0xE45C10,
               0xAC7C00, 0x00B800, 0x00A800, 0x00A844, 0x008888, 0x000000,
               0x000000, 0x000000, 0xF8F8F8, 0x3CBCFC, 0x6888FC, 0x9878F8,
               0xF878F8, 0xF85898, 0xF87858, 0xFCA044, 0xF8B800, 0xB8F818,
               0x58D854, 0x58F898, 0x00E8D8, 0x787878, 0x000000, 0x000000,
               0xFCFCFC, 0xA4E4FC, 0xB8B8F8, 0xD8B8F8, 0xF8B8F8, 0xF8A4C0,
               0xF0D0B0, 0xFCE0A8, 0xF8D878, 0xD8F878, 0xB8F8B8, 0xB8F8D8,
               0x00FCFC, 0xF8D8F8, 0x000000, 0x000000]

# Pre-convert to tuple for faster indexing
_NES_PALETTE = tuple(NES_PALETTE)


class PPU:
    def __init__(self, rom: ROM):
        self.rom = rom
        # PPU memory
        self.spr = array('B', [0] * SPR_RAM_SIZE)  # sprite RAM
        self.nametables = array('B', [0] * NAMETABLE_SIZE)  # nametable RAM
        self.palette = array('B', [0] * PALETTE_SIZE)  # palette RAM
        # Registers
        self.addr = 0  # main PPU address register
        self.addr_write_latch = False
        self.status = 0
        self.spr_address = 0
        # Variables controlled by PPU control registers
        self.nametable_address = 0
        self.address_increment = 1
        self.spr_pattern_table_address = 0
        self.background_pattern_table_address = 0
        self.generate_nmi = False
        self.show_background = False
        self.show_sprites = False
        self.left_8_sprite_show = False
        self.left_8_background_show = False
        # Internal helper variables
        self.buffer2007 = 0
        self.scanline = 0
        self.cycle = 0
        # Pixels for screen
        self.display_buffer = np.zeros((NES_WIDTH, NES_HEIGHT), dtype=np.uint32)
        # Frame-complete flag for the main loop
        self.frame_ready = False
        self.nmi_pending = False

    def run_cycles(self, cycles):
        """Advance PPU by 'cycles' PPU clocks. Sets frame_ready/nmi_pending."""
        scanline = self.scanline
        cycle = self.cycle
        for _ in range(cycles):
            if scanline == 240 and cycle == 256:
                if self.show_background:
                    self.draw_background()
                if self.show_sprites:
                    self.draw_sprites(False)
                self.frame_ready = True
            elif scanline == 241 and cycle == 1:
                self.status |= 0b10000000  # set vblank
                if self.generate_nmi:
                    self.nmi_pending = True
            elif scanline == 261 and cycle == 1:
                self.status |= 0b00011111
            cycle += 1
            if cycle > 340:
                cycle = 0
                scanline += 1
                if scanline > 261:
                    scanline = 0
        self.scanline = scanline
        self.cycle = cycle

    # Keep step() for backward compatibility (tests use cpu.step() alone)
    def step(self):
        if (self.scanline == 240) and (self.cycle == 256):
            if self.show_background:
                self.draw_background()
            if self.show_sprites:
                self.draw_sprites(False)
            self.frame_ready = True
        if (self.scanline == 241) and (self.cycle == 1):
            self.status |= 0b10000000  # set vblank
            if self.generate_nmi:
                self.nmi_pending = True
        if (self.scanline == 261) and (self.cycle == 1):
            self.status |= 0b00011111

        self.cycle += 1
        if self.cycle > 340:
            self.cycle = 0
            self.scanline += 1
            if self.scanline > 261:
                self.scanline = 0

    def draw_background(self):
        # Cache attribute lookups for inner loop speed
        nametable_address = self.nametable_address
        attribute_table_address = nametable_address + 960
        bg_pt_addr = self.background_pattern_table_address
        read_mem = self.read_memory
        palette = self.palette
        nes_pal = _NES_PALETTE
        db = self.display_buffer
        bg_color = nes_pal[palette[0]]

        for y in range(30):
            y8 = y * 8
            y_block_bit = y & 0x02
            attry_base = (y >> 2) * 8
            row_base = nametable_address + y * 32
            for x in range(32):
                x8 = x * 8
                nametable_entry = read_mem(row_base + x)
                attr_addr = attribute_table_address + attry_base + (x >> 2)
                attribute_entry = read_mem(attr_addr)
                block = y_block_bit | ((x & 0x02) >> 1)
                if block == 0:
                    attribute_bits = (attribute_entry & 0x03) << 2
                elif block == 1:
                    attribute_bits = attribute_entry & 0x0C
                elif block == 2:
                    attribute_bits = (attribute_entry & 0x30) >> 2
                else:
                    attribute_bits = (attribute_entry & 0xC0) >> 4

                tile_base = bg_pt_addr + nametable_entry * 16
                for fine_y in range(8):
                    low = read_mem(tile_base + fine_y)
                    high = read_mem(tile_base + 8 + fine_y)
                    y_pos = y8 + fine_y
                    # Fast path: entirely transparent row
                    if (low | high) == 0:
                        for fine_x in range(8):
                            db[x8 + fine_x, y_pos] = bg_color
                        continue
                    for fine_x in range(8):
                        shift = 7 - fine_x
                        pixel_low = ((low >> shift) & 1) | (((high >> shift) & 1) << 1)
                        if pixel_low == 0:
                            db[x8 + fine_x, y_pos] = bg_color
                        else:
                            db[x8 + fine_x, y_pos] = nes_pal[palette[pixel_low | attribute_bits]]

    def draw_sprites(self, background_transparent: bool):
        spr = self.spr
        read_mem = self.read_memory
        nes_pal = _NES_PALETTE
        db = self.display_buffer
        spr_pt_addr = self.spr_pattern_table_address
        left_8_spr = self.left_8_sprite_show
        left_8_bg = self.left_8_background_show
        show_bg = self.show_background
        show_spr = self.show_sprites

        for i in range(SPR_RAM_SIZE - 4, -4, -4):
            y_position = spr[i]
            if y_position == 0xFF:
                continue
            attrs = spr[i + 2]
            background_sprite = bool((attrs >> 5) & 1)
            x_position = spr[i + 3]
            flip_y = bool((attrs >> 7) & 1)
            flip_x = bool((attrs >> 6) & 1)
            index = spr[i + 1]
            bit3and2 = (attrs & 3) << 2
            sprite_base = spr_pt_addr + index * 16

            for sprite_line in range(8):
                y = y_position + sprite_line
                if y >= NES_HEIGHT:
                    break
                actual_line = (7 - sprite_line) if flip_y else sprite_line
                bit0s = read_mem(sprite_base + actual_line)
                bit1s = read_mem(sprite_base + actual_line + 8)
                if (bit0s | bit1s) == 0:
                    continue  # transparent row

                for dx in range(8):
                    x = x_position + dx
                    if x >= NES_WIDTH:
                        break
                    x_loc = dx if flip_x else (7 - dx)
                    bit1and0 = (((bit1s >> x_loc) & 1) << 1) | ((bit0s >> x_loc) & 1)
                    if bit1and0 == 0:
                        continue

                    if (i == 0) and (not background_transparent) and (not (x < 8 and (
                            not left_8_spr or not left_8_bg))
                            and show_bg and show_spr):
                        self.status |= 0b01000000

                    if background_sprite and not background_transparent:
                        continue

                    color = read_mem(0x3F10 + (bit3and2 | bit1and0))
                    db[x, y] = nes_pal[color]

    def read_register(self, address: int) -> int:
        if address == 0x2002:
            self.addr_write_latch = False
            current = self.status
            self.status &= 0b01111111  # clear vblank on read
            return current
        elif address == 0x2004:
            return self.spr[self.spr_address]
        elif address == 0x2007:
            if (self.addr % 0x4000) < 0x3F00:
                value = self.buffer2007
                self.buffer2007 = self.read_memory(self.addr)
            else:
                value = self.read_memory(self.addr)
                self.buffer2007 = self.read_memory(self.addr - 0x1000)
            self.addr += self.address_increment
            return value
        else:
            raise LookupError(f"Error: Unrecognized PPU read {address:X}")

    def write_register(self, address: int, value: int):
        if address == 0x2000:
            self.nametable_address = (0x2000 + (value & 0b00000011) * 0x400)
            self.address_increment = 32 if (value & 0b00000100) else 1
            self.spr_pattern_table_address = (((value & 0b00001000) >> 3) * 0x1000)
            self.background_pattern_table_address = (((value & 0b00010000) >> 4) * 0x1000)
            self.generate_nmi = bool(value & 0b10000000)
        elif address == 0x2001:
            self.show_background = bool(value & 0b00001000)
            self.show_sprites = bool(value & 0b00010000)
            self.left_8_background_show = bool(value & 0b00000010)
            self.left_8_sprite_show = bool(value & 0b00000100)
        elif address == 0x2003:
            self.spr_address = value
        elif address == 0x2004:
            self.spr[self.spr_address] = value
            self.spr_address += 1
        elif address == 0x2005:
            pass
        elif address == 0x2006:
            if not self.addr_write_latch:
                self.addr = (self.addr & 0x00FF) | ((value & 0xFF) << 8)
            else:
                self.addr = (self.addr & 0xFF00) | (value & 0xFF)
            self.addr_write_latch = not self.addr_write_latch
        elif address == 0x2007:
            self.write_memory(self.addr, value)
            self.addr += self.address_increment
        else:
            raise LookupError(f"Error: Unrecognized PPU write {address:X}")

    def read_memory(self, address: int) -> int:
        address = address % 0x4000
        if address < 0x2000:
            return self.rom.read_cartridge(address)
        elif address < 0x3F00:
            address = (address - 0x2000) % 0x1000
            if self.rom.vertical_mirroring:
                address = address % 0x0800
            else:
                if (address >= 0x400) and (address < 0xC00):
                    address = address - 0x400
                elif address >= 0xC00:
                    address = address - 0x800
            return self.nametables[address]
        elif address < 0x4000:
            address = (address - 0x3F00) % 0x20
            if (address > 0x0F) and ((address % 0x04) == 0):
                address = address - 0x10
            return self.palette[address]
        else:
            raise LookupError(f"Error: Unrecognized PPU read at {address:X}")

    def write_memory(self, address: int, value: int):
        address = address % 0x4000
        if address < 0x2000:
            return self.rom.write_cartridge(address, value)
        elif address < 0x3F00:
            address = (address - 0x2000) % 0x1000
            if self.rom.vertical_mirroring:
                address = address % 0x0800
            else:
                if (address >= 0x400) and (address < 0xC00):
                    address = address - 0x400
                elif address >= 0xC00:
                    address = address - 0x800
            self.nametables[address] = value
        elif address < 0x4000:
            address = (address - 0x3F00) % 0x20
            if (address > 0x0F) and ((address % 0x04) == 0):
                address = address - 0x10
            self.palette[address] = value
        else:
            raise LookupError(f"Error: Unrecognized PPU write at {address:X}")
