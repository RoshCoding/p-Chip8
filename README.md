# p-Chip8
## History of the Chip 8 System:
The Chip 8 system was developed in 1977 for the COSMAC VIP as a simple way to write programs and games for the computer. It utilized hexadecimal instructions, instead of machine language, which could be easily interpreted by the system. The Chip 8 spread to other systems, but eventually petered out by 1984. In 1990, newer versions of the system, like the Chip 48 and the SUPER-Chip extension saw use.

## System Hardware:
The Chip 8 system is generally used as a first introduction to emulation, usually because of its simplistic hardware design that can reflect the way most systems work, while skipping out on more complex items like graphics and audio.
The Chip 8 consists of:
- 4 kB of RAM
- a 64 x 32 monochrome display
- A program counter (PC) for pointing at the current instruction in memory
- A 16-bit index register for pointing at locations in memory
- A stack for 16-bit addresses
- An 8-bit delay and sound timer
- 16 8-bit registers from 0 to F, or V0 to VF (VF is often used as a flag register, for cases such as carry flags)

## Emulation:
An emulator is designed to emulate hardware through the use of a higher level programming language, which enables the execution of ROM files, or files of machine code that were designed for interpretation by the original hardware. This enables a variety of different uses, such as reverse engineering, testing functionality and processes, preserving history, and more.
The p-Chip8 emulator is designed to emulate the Chip 8 system using Python, with the Pygame library used to create a visual interface. 

The emulator "visualizes" the real hardware through the use of class attributes. Opcodes are defined as class methods and set in a reference table that is partially sorted by matching initial 4 bits. The emulator reads ROM files and then runs the information in the file through the emulated hardware (instanced with an object of the created Chip8 class), which enables execution of the ROM file without the use of the actual hardware.

**NOTE:** The p-Chip8 emulator does **NOT** come with built in audio support. Additionally, it does not come with a User Interface, so ROM files must be run from the command line with `python main.py <path to ROM>`. Please note that the code is not without its issues, and may be unable to perfectly execute some ROM files as would be seen with the original hardware. Finally, the p-Chip8 emulator does **NOT** provide any ROM files, as those may be considered copyright material. 
The emulator and any individuals associated with its creation do **NOT** support or condone piracy or the illegal acquisition of ROM files or any copyrighted material. This project is made strictly for educational purposes alone.

## Requirements:
- Python 3.10 or newer
- [pygame-ce](https://pypi.org/project/pygame-ce/), a maintained version of Pygame that is imported under the same name
- A Chip 8 ROM file (not included), up to 3,584 bytes in size

## Installation:
1. Download the project:
   ```
   git clone https://github.com/RoshCoding/p-Chip8.git
   cd p-Chip8
   ```
2. Create and activate a virtual environment:
   ```
   python -m venv .venv
   source .venv/bin/activate
   ```
   On Windows, activate it with `.venv\Scripts\activate` instead.
3. Install pygame-ce:
   ```
   pip install pygame-ce
   ```
   If the original `pygame` package is already installed in the same environment, remove it first with `pip uninstall pygame`, as the two conflict.

## Usage:
Run the emulator with the path to a ROM file. Use quotes if the path contains spaces:
```
python main.py path/to/rom.ch8
```
Press `Escape` or close the window to quit. If the ROM cannot be loaded, or does something the emulator cannot recover from, a message is printed in the terminal and the emulator closes.

Games that run too fast or too slow can be adjusted by changing `CYCLES_PER_FRAME` near the top of `main.py`. The default of 10 runs about 600 instructions per second.

## Controls:
The Chip 8 uses a 16-key keypad, which is mapped to the left side of the keyboard:
```
Chip 8 keypad      Keyboard
 1  2  3  C        1  2  3  4
 4  5  6  D        Q  W  E  R
 7  8  9  E        A  S  D  F
 A  0  B  F        Z  X  C  V
```
Each ROM decides which keys it uses. When a ROM waits for a key, the input is registered once the key is released.

## Compatibility:
The emulator supports the standard Chip 8 instructions, but not the SUPER-Chip extensions. Some ROMs may behave differently because these details do not match the original COSMAC VIP:
- The `8xy1`, `8xy2` and `8xy3` instructions do not reset VF
- `Fx55` and `Fx65` do not change the index register
- `8xy6` and `8xyE` shift Vx directly and ignore Vy
- Sprites wrap around the edges of the screen instead of being cut off
- Drawing does not wait for the next screen refresh

## Tests:
The tests run without opening a window:
```
python -m unittest
```

## Screenshots:
Screenshot of Particles demo ROM:
<img width="1116" height="562" alt="image" src="https://github.com/user-attachments/assets/854da173-4c4d-46f5-81d2-c6eec77f2d72" />

Screenshot of Maze demo ROM:
<img width="1118" height="556" alt="image" src="https://github.com/user-attachments/assets/5773d052-5cfd-4c2f-b9bb-1c108c1f2fef" />
