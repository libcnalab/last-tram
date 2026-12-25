"""How the town looks at each time of the day: what the game's own scenes have, for the tools that only look."""
from kit.play import HOURS

# The last one says here whether lamps burn at all; in the scenes it is how many of them light one surface.
TIMES = {hour: (*light[:-1], hour in ('dusk', 'night')) for hour, light in HOURS.items()}
