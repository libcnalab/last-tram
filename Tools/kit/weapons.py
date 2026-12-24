"""What people have in their hands. Each lies along +Z from where the hand holds it."""
from .shapes import Material, Shape

STEEL = Material('gunmetal', colour=(0.06, 0.065, 0.07), rough=0.35, metal=0.9)
WOOD = Material('stock', colour=(0.2, 0.1, 0.05), rough=0.55)
def make():
    s = Shape()      # A pistol of the army's pattern.
    s.box(STEEL, (-0.014, 0.0, -0.04), (0.014, 0.034, 0.17), 1.0); s.box(STEEL, (-0.012, -0.1, -0.035), (0.012, 0.005, 0.0), 1.0); s.box(WOOD, (-0.016, -0.09, -0.033), (0.016, -0.01, -0.003), 1.0)
    s.rod(STEEL, (0, -0.012, 0.015), (0, -0.03, 0.03), 0.004, 4); s.rod(STEEL, (0, 0.017, 0.17), (0, 0.017, 0.185), 0.007, 6); s.save('Weapons/Pistol')
    s = Shape()      # The gun with the drum.
    s.box(STEEL, (-0.02, 0.0, -0.1), (0.02, 0.05, 0.3), 1.0); s.rod(STEEL, (0, 0.03, 0.3), (0, 0.03, 0.56), 0.011, 8); s.lathe(STEEL, [(-0.03, 0.0), (-0.03, 0.085), (0.03, 0.085), (0.03, 0.0)], 14, (0, -0.07, 0.16), axis='x')
    s.box(WOOD, (-0.017, -0.11, -0.08), (0.017, 0.0, -0.04), 1.0); s.box(WOOD, (-0.017, -0.1, 0.3), (0.017, 0.0, 0.34), 1.0); s.box(WOOD, (-0.018, -0.07, -0.42), (0.018, 0.04, -0.1), 1.0); s.save('Weapons/Tommy')
    s = Shape()      # Two barrels, sawn short.
    for x in (-0.012, 0.012): s.rod(STEEL, (x, 0.02, 0.0), (x, 0.02, 0.5), 0.011, 8)
    s.box(STEEL, (-0.024, -0.005, -0.06), (0.024, 0.045, 0.06), 1.0); s.box(WOOD, (-0.02, -0.08, -0.3), (0.02, 0.03, -0.05), 1.0); s.box(WOOD, (-0.022, -0.02, 0.1), (0.022, 0.012, 0.3), 1.0); s.save('Weapons/Shotgun')
    s = Shape(); s.lathe(WOOD, [(-0.1, 0.0), (-0.1, 0.02), (-0.08, 0.016), (0.25, 0.02), (0.6, 0.033), (0.72, 0.03), (0.74, 0.0)], 10, axis='z'); s.save('Weapons/Bat')
