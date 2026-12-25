#!/usr/bin/env python3
"""Puts the windows of the shops, which Tools/blender/windows.py drew into build/windows, on one sheet.

    python3 Tools/windows.py [DIRECTORY]
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import windows
from kit.pictures import store

source = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / 'build' / 'windows'
sheet = Image.new('RGB', (windows.SIDE, windows.SIDE))
for name in windows.KINDS: sheet.paste(Image.open(source / f'{name}.png').convert('RGB').resize((windows.W, windows.H), Image.LANCZOS), windows.place(name))
store(windows.SHEET + '.jpg', np.asarray(sheet, np.float32) / 255, 86)
store(windows.SHEET + '_e.jpg', np.asarray(sheet.resize((windows.SIDE // 2,) * 2, Image.LANCZOS), np.float32) / 255, 84)
