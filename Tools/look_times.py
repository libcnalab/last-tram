"""How the town looks at each time of the day."""
TIMES = {
    # sky, sky brightness, sun colour, sun strength, sun (yaw, pitch), ambient, fog colour, fog from, fog to, glow, lamps
    'day': ('Day', 1.0, [255, 240, 214, 255], 3.0, (-40, -52), [70, 76, 86, 255], [176, 190, 204, 255], 120, 900, 0.0, False),
    'overcast': ('Overcast', 0.9, [220, 226, 235, 255], 0.9, (-60, -60), [86, 90, 96, 255], [150, 156, 162, 255], 40, 420, 0.25, False),
    'dusk': ('Dusk', 0.8, [255, 150, 90, 255], 1.6, (-110, -12), [60, 56, 70, 255], [150, 110, 100, 255], 60, 600, 1.0, True),
    'night': ('Night', 0.35, [120, 140, 190, 255], 0.22, (-30, -50), [16, 18, 26, 255], [14, 16, 22, 255], 30, 380, 1.6, True),
}
