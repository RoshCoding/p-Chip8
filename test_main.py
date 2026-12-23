"""Tests for the CHIP-8 emulator. Run with: python -m unittest"""
import contextlib
import io
import os
import tempfile
import unittest
from unittest import mock

# Run pygame without opening a window
os.environ["SDL_VIDEODRIVER"] = "dummy"

import pygame

import main


def make(*opcodes):
    chip8 = main.Chip8()
    chip8.load_fontset()
    for i, opcode in enumerate(opcodes):
        chip8.memory[0x200 + i * 2] = opcode >> 8
        chip8.memory[0x201 + i * 2] = opcode & 0xFF
    return chip8


def run(*opcodes, **state):
    """Execute each opcode once, after setting any given attributes."""
    chip8 = make(*opcodes)
    for name, value in state.items():
        setattr(chip8, name, value)
    for _ in opcodes:
        chip8.Cycle()
    return chip8


class ArithmeticTests(unittest.TestCase):
    # Opcode suffix -> (expected result, expected VF)
    MATH = {
        0x4: lambda a, b: ((a + b) % 256, int(a + b > 255)),
        0x5: lambda a, b: ((a - b) % 256, int(a >= b)),
        0x6: lambda a, b: (a // 2, a % 2),
        0x7: lambda a, b: ((b - a) % 256, int(b >= a)),
        0xE: lambda a, b: ((a * 2) % 256, int(a >= 128)),
    }

    def execute(self, chip8, opcode, x, a, y, b):
        chip8.registers[x] = a
        chip8.registers[y] = b
        chip8.opcode = opcode
        chip8.dispatch8(opcode)(opcode)

    def test_every_operand_pair(self):
        chip8 = make()
        for op, expected in self.MATH.items():
            for a in range(256):
                for b in range(256):
                    self.execute(chip8, 0x8120 | op, 1, a, 2, b)
                    actual = (chip8.registers[1], chip8.registers[0xF])
                    self.assertEqual(actual, expected(a, b), (hex(op), a, b))

    def test_vf_as_vx_keeps_flag(self):
        chip8 = make()
        for op, expected in self.MATH.items():
            for a in range(256):
                for b in range(0, 256, 5):
                    self.execute(chip8, 0x8F20 | op, 0xF, a, 2, b)
                    self.assertEqual(chip8.registers[0xF], expected(a, b)[1], (hex(op), a, b))

    def test_vf_as_vy_is_read_before_flag_is_set(self):
        chip8 = make()
        for op, expected in self.MATH.items():
            for a in range(0, 256, 5):
                for b in range(256):
                    self.execute(chip8, 0x81F0 | op, 1, a, 0xF, b)
                    actual = (chip8.registers[1], chip8.registers[0xF])
                    self.assertEqual(actual, expected(a, b), (hex(op), a, b))

    def test_add_byte_wraps_without_touching_vf(self):
        chip8 = run(0x6F07, 0x60FF, 0x7002)
        self.assertEqual(chip8.registers[0], 1)
        self.assertEqual(chip8.registers[0xF], 7)

    def test_logic_ops(self):
        self.assertEqual(run(0x60CC, 0x61AA, 0x8011).registers[0], 0xEE)
        self.assertEqual(run(0x60CC, 0x61AA, 0x8012).registers[0], 0x88)
        self.assertEqual(run(0x60CC, 0x61AA, 0x8013).registers[0], 0x66)


class FlowTests(unittest.TestCase):
    def test_skips(self):
        cases = [
            (0x3005, 5, True), (0x3005, 6, False),
            (0x4005, 5, False), (0x4005, 6, True),
            (0x5010, 0, True), (0x5010, 1, False),
            (0x9010, 0, False), (0x9010, 1, True),
        ]
        for opcode, v0, skipped in cases:
            chip8 = run(opcode, registers=[v0] + [0] * 15)
            self.assertEqual(chip8.pc, 0x204 if skipped else 0x202, hex(opcode))

    def test_call_and_return(self):
        chip8 = make(0x2204, 0x0000, 0x00EE)
        chip8.Cycle()
        self.assertEqual((chip8.pc, chip8.stack_pointer), (0x204, 1))
        chip8.Cycle()
        self.assertEqual((chip8.pc, chip8.stack_pointer), (0x202, 0))

    def test_stack_errors_stop_execution(self):
        with self.assertRaisesRegex(main.Chip8Error, "underflow"):
            run(0x00EE)
        chip8 = make(0x2200)  # Calls itself forever
        for _ in range(16):
            chip8.Cycle()
        with self.assertRaisesRegex(main.Chip8Error, "overflow"):
            chip8.Cycle()

    def test_program_counter_bounds(self):
        run(0x1FFE).Cycle()  # The last valid instruction address
        for chip8 in (run(0x1FFF), run(0x60FF, 0xBFFF)):
            with self.assertRaisesRegex(main.Chip8Error, "outside memory"):
                chip8.Cycle()


class MemoryTests(unittest.TestCase):
    def test_access_wraps_at_end_of_memory(self):
        chip8 = run(0x60FE, 0xAFFF, 0xF033)
        self.assertEqual([chip8.memory[i] for i in (0xFFF, 0, 1)], [2, 5, 4])

        chip8 = run(0x6011, 0x6122, 0xAFFF, 0xF155, 0x6000, 0x6100, 0xF165)
        self.assertEqual([chip8.memory[i] for i in (0xFFF, 0)], [0x11, 0x22])
        self.assertEqual(chip8.registers[:2], [0x11, 0x22])

        run(0xAFFF, 0xD00F)  # Must not raise

    def test_index_add(self):
        self.assertEqual(run(0xA300, 0x6005, 0xF01E).index, 0x305)

    def test_rom_size_limit(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "rom.ch8")
            with open(path, "wb") as f:
                f.write(b"\xAB" * 3584)
            chip8 = main.Chip8()
            chip8.load_rom(path)
            self.assertEqual((chip8.memory[0x200], chip8.memory[0xFFF]), (0xAB, 0xAB))
            with open(path, "ab") as f:
                f.write(b"\xAB")
            with self.assertRaisesRegex(main.Chip8Error, "too large"):
                main.Chip8().load_rom(path)


class DisplayTests(unittest.TestCase):
    def test_font(self):
        glyphs = [tuple(main.fontset[i:i + 5]) for i in range(0, 80, 5)]
        self.assertEqual(len(set(glyphs)), 16)
        self.assertEqual(glyphs[0xD], (0xE0, 0x90, 0x90, 0x90, 0xE0))

    def test_font_address(self):
        self.assertEqual(run(0x600D, 0xF029).index, 0x50 + 0xD * 5)
        self.assertEqual(run(0x601D, 0xF029).index, 0x50 + 0xD * 5)

    def test_draw_collide_and_clear(self):
        chip8 = make(0xF029, 0xD005, 0xD005, 0xD005, 0x00E0)
        chip8.Cycle()
        chip8.Cycle()
        self.assertEqual((sum(chip8.display), chip8.registers[0xF]), (14, 0))
        chip8.Cycle()
        self.assertEqual((sum(chip8.display), chip8.registers[0xF]), (0, 1))
        chip8.Cycle()
        chip8.Cycle()
        self.assertEqual(sum(chip8.display), 0)


class InputTests(unittest.TestCase):
    def test_key_skips_use_low_nibble(self):
        pressed = [0] * 16
        pressed[5] = 1
        for value in (0x05, 0xF5):
            self.assertEqual(run(0x6000 | value, 0xE09E, keypad=pressed).pc, 0x206)
            self.assertEqual(run(0x6000 | value, 0xE0A1, keypad=pressed).pc, 0x204)

    def test_wait_for_key_needs_press_and_release(self):
        for key in range(16):
            chip8 = make(0xF30A, 0xF40A)
            for _ in range(5):
                chip8.Cycle()
            self.assertEqual(chip8.pc, 0x200)
            chip8.keypad[key] = 1
            for _ in range(5):
                chip8.Cycle()
            self.assertEqual(chip8.pc, 0x200)
            chip8.keypad[key] = 0
            for _ in range(5):
                chip8.Cycle()
            # The second wait must not be satisfied by the same press
            self.assertEqual((chip8.registers[3], chip8.pc), (key, 0x202))


class TimerTests(unittest.TestCase):
    def test_timers_only_change_in_update_timers(self):
        chip8 = run(0x6002, 0xF015, 0xF018, 0x6000, 0x6000)
        self.assertEqual((chip8.delay_timer, chip8.sound_timer), (2, 2))
        for expected in (1, 0, 0):
            chip8.update_timers()
            self.assertEqual((chip8.delay_timer, chip8.sound_timer), (expected, expected))


class MainLoopTests(unittest.TestCase):
    def run_main(self, rom, events=None, frames=10):
        """Run main() with a ROM, posting events[frame] after each drawn frame."""
        events = events or {}
        created = []
        self.frame = 0
        self.screen = None

        class RecordedChip8(main.Chip8):
            def __init__(self):
                super().__init__()
                created.append(self)

        def flip():
            self.frame += 1
            self.screen = pygame.display.get_surface().copy()
            for event_type, key in events.get(self.frame, []):
                pygame.event.post(pygame.event.Event(event_type, key=key))
            if self.frame >= frames:
                pygame.event.post(pygame.event.Event(pygame.QUIT))

        output = io.StringIO()
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "rom.ch8")
            with open(path, "wb") as f:
                f.write(b"".join(op.to_bytes(2, "big") for op in rom))
            with mock.patch.object(main, "Chip8", RecordedChip8), \
                    mock.patch.object(main.sys, "argv", ["main.py", path]), \
                    mock.patch.object(pygame.display, "flip", flip), \
                    contextlib.redirect_stdout(output):
                code = main.main()
        return created[0], code, output.getvalue()

    def test_speed_and_timer_rate(self):
        # Set the delay timer to 255, then count loop iterations in V1
        chip8, code, _ = self.run_main([0x60FF, 0xF015, 0x7101, 0x1204], frames=10)
        self.assertEqual(code, 0)
        self.assertGreaterEqual(self.frame, 10)
        self.assertEqual(chip8.delay_timer, 255 - self.frame)
        self.assertEqual(chip8.registers[1], (self.frame * main.CYCLES_PER_FRAME - 2) // 2)

    def test_pixels_are_drawn(self):
        self.run_main([0x6000, 0xF029, 0xD005, 0x1206], frames=2)
        self.assertEqual(self.screen.get_at((5, 5))[:3], (255, 255, 255))
        self.assertEqual(self.screen.get_at((15, 15))[:3], (0, 0, 0))

    def test_every_keyboard_key(self):
        self.assertEqual(sorted(main.KEY_MAP.values()), list(range(16)))
        for key, value in main.KEY_MAP.items():
            events = {2: [(pygame.KEYDOWN, key)], 4: [(pygame.KEYUP, key)]}
            chip8, _, _ = self.run_main([0x63FF, 0xF30A, 0x1204], events, frames=6)
            self.assertEqual((chip8.registers[3], chip8.pc), (value, 0x204))

    def test_escape_quits(self):
        _, code, _ = self.run_main([0x1200], {3: [(pygame.KEYDOWN, pygame.K_ESCAPE)]}, frames=50)
        self.assertEqual(code, 0)
        self.assertLess(self.frame, 10)

    def test_program_error_stops_cleanly(self):
        _, code, output = self.run_main([0x00EE], frames=50)
        self.assertEqual(code, 1)
        self.assertEqual(self.frame, 1)
        self.assertEqual(output.count("\n"), 1)
        self.assertIn("Stack underflow", output)

    def test_bad_arguments(self):
        for argv, expected in ((["main.py"], 2), (["main.py", "/no/such/rom"], 1)):
            with mock.patch.object(main.sys, "argv", argv), \
                    contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertEqual(main.main(), expected)
            self.assertTrue(output.getvalue())


if __name__ == "__main__":
    unittest.main()
