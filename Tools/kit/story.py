"""What happens in the missions, as the lines of a Sequence. A line `say Who "Words"` is spoken here and gets its voice."""
import re
from . import voices
from .scenes import Asset

def spoken(s, script, parent=None):
    """Gives every `say` of a script its sound, as an entity of the scene. @return The script as the game reads it."""
    out, holder = [], None
    for line in script.strip().splitlines():
        found = re.match(r'\s*say (\w+) "(.*)"\s*$', line)
        if not found: out.append(line.strip()); continue
        who, words = found[1], found[2]; name, seconds = voices.say(who, words)
        if holder is None: holder = s.add('Voices', parent=parent)
        entity = 'V ' + name
        if not any(e['name'] == entity for e in s.entities): s.add(entity, parent=holder, AudioSource={'clip': Asset(f'Voices/{name}.wav'), 'volume': 1.0, 'group': 'Voices'})
        shown = words.replace('"', "'")
        out.append(f'talk {who} {seconds:.2f} {name}')      # Whoever of the scene has that name moves as one who speaks. He who tells it years later is in no scene but his own.
        out.append(f'say "{voices.CAST[who][2]}" "{shown}" {seconds + 0.35:.2f} "{entity}"')
    return '\n'.join(out) + '\n'
