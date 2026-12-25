"""Those who speak in the game: each line is said by Piper (MIT) with a voice of its libritts_r model (CC BY 4.0), once, and kept.

The voices are taken from ~/deps/piper-voices and spoken with ~/deps/venvs/piper; what is said is in Assets/Voices.
"""
import hashlib, subprocess, wave
import numpy as np
from scipy import signal
from .project import ASSETS, DEPS, sidecar

PIPER = DEPS / 'venvs' / 'piper' / 'bin' / 'piper'; MODEL = DEPS / 'piper-voices' / 'en_US-libritts_r-medium.onnx'
# Who: the speaker of the model, how slowly they speak, and what they are called under the picture.
CAST = {'Emil': (21, 1.0, 'Emil'), 'Emil38': (21, 1.14, ''), 'Nico': (28, 0.96, 'Nico'), 'Leo': (36, 1.0, 'Leo'), 'Marchetti': (27, 1.16, 'Mr. Marchetti'), 'Silas': (26, 1.15, 'Silas Crane'),
        'Hobbs': (48, 1.05, 'Old Hobbs'), 'Petey': (35, 0.94, 'Petey'), 'Clara': (4, 1.02, 'Clara'), 'Ada': (9, 1.04, 'Miss Lindqvist'), 'Rourke': (31, 1.06, 'Rourke'), 'Pike': (42, 1.04, 'Inspector Pike'),
        'Farmer': (51, 1.05, 'Mr. Ashdown'), 'Baker': (44, 1.0, 'Mr. Winters'), 'Tailor': (70, 1.08, 'Mr. Rosen'), 'Druggist': (55, 1.0, 'Mr. Doyle'), 'Cop': (32, 1.0, 'Officer'), 'Thug': (53, 1.0, "Rourke's man"), 'Barman': (6, 1.0, 'Barman'), 'Driver': (7, 1.0, 'Driver'),
        'Passer': (44, 0.98, 'Passer-by'), 'PasserLady': (4, 0.94, 'Passer-by'), 'Mobster': (53, 1.06, 'Man in a dark coat'),
        'Driver': (55, 0.88, 'Driver')}
# What the town has to say to whoever speaks to it: how things are, where things are, and to be let alone. The game
# reads the same lines from Source/City.hpp, so that what is heard is what is written.
HELLO = ['Excuse me.', 'Good day to you.', 'A word, if you have a moment.', 'Pardon me.']
TOWN = ['Morning.', 'Have you a light? No? Never mind.', 'Mind the streetcar. It does not mind you.', 'Forty cents an hour, and glad of it, the way things are.',
        "If it is a doctor you want, Saint Bride's is on the island, at the north end.", 'Voss on Quay Street mends anything with wheels. He is on the island, by the water.',
        "Harlow sells a gun to anybody with the money. On the island, round the back of Voss's.", 'Petrol? There are pumps on Chapel Street, and more at the garage on the island.',
        'Market Street goes under the river now. Since twenty-seven. I still take the bridge.', 'Keep under forty past the Ninth Precinct, mister. They have a new car.',
        'They say the Blue Heron serves more than coffee. I would not know.', 'Those men in the long cars are best let alone. You did not hear that from me.',
        'The boats? Coal for the gas works, mostly. Up the river and down again.', 'It will rain on the lake by evening. It always does.',
        'I have nothing to say to you.', 'Do I know you? I think not.', 'The elevated is quicker, if you can bear the stairs.', 'Shore Road on a Sunday, that is the place to be. If you have a car that goes.',
        'A cab? Drive one yourself. There is always somebody who wants to be somewhere else.', 'My brother went out to Loon Corners. He says the air is free there, and nothing else is.']
LAW = ['Move along.', 'Keep it under forty, and we shall get on.', 'I have my eye on you.', 'Nothing to see here.', 'If you have lost something, the precinct is on Market Street.', 'A quiet night is all I ask.']
MOB = ['Walk on, friend.', 'You did not see us.', 'It is a fine evening. Do not spoil it.', 'You are in my light.', 'Ask at the Heron. Or better, do not ask.']
# What one can ask whoever has answered, in the order of the keys, and what is said to it by somebody in the street, by
# an officer and by one of the mob. True wherever it is asked: which way it is, the arrow shows.
ASK = ['Where would I find a doctor?', 'Who mends a car about here?', 'Where does a man buy a gun?', 'Where do I get petrol?']
WAY = ["Saint Bride's, on the island, at the north end. They mend you first and ask afterwards.", 'You want Voss, on Quay Street, on the island. He mends anything with wheels.',
       "Not from me, you did not hear it. Harlow's, on the island, round the back of Voss's.", 'The nearest pumps? That way. You cannot miss them.']
BEAT = ["Saint Bride's, on the island. Walk in, if you can walk.", 'Voss, on Quay Street. Tell him to look at your brakes as well.', 'I shall forget you asked me that. Once.', 'The pumps are that way. Pay before you drive off.']
COAT = ["Saint Bride's. You may need it sooner than you think.", 'Voss, on the island. He does not talk, and nor do you.', 'Harlow, behind the garage on the island. Bring money and no names.', 'Do I look like a signpost? That way.']
# Whoever has said one of these does not want to be asked anything.
SHY = ['I have nothing to say to you.', 'Do I know you? I think not.']
# Whoever has his car taken from him: he will not have it, 0 to 3; he gives it up, 4 to 6; he has it back, 7 and 8; it is gone, 9.
OWNER = ['Hey! That is my car!', 'Oh no, you do not!', 'Get your hands off my car!', 'Stop, thief! Stop him!', 'All right! Take it! Take it!',
         'Do not shoot! It is only a car.', 'Enough! I have had enough.', 'And stay out of it!', 'Find yourself another one!', 'I shall remember your face, mister!']
def chatter():
    """Every one of those lines, spoken. @return For each sound the name it has in a scene, and its file."""
    out = []
    for letter, who, lines in (('H', 'Emil', HELLO), ('T', 'Passer', TOWN), ('F', 'PasserLady', TOWN), ('L', 'Cop', LAW), ('M', 'Mobster', MOB), ('D', 'Driver', OWNER),
                               ('Q', 'Emil', ASK), ('A', 'Passer', WAY), ('B', 'PasserLady', WAY), ('C', 'Cop', BEAT), ('G', 'Mobster', COAT)):
        for k, words in enumerate(lines): out.append((f'Chat {letter}{k}', say(who, words)[0]))
    return out

SAID = set()     # Every sound that was asked for: `lips.export` writes how a mouth moves to each.
def say(who, words):
    """@return The name of the sound below Assets/Voices, and how long it lasts."""
    speaker, slow, _ = CAST[who]; name = f'{who.lower()}_{hashlib.sha1((who + words).encode()).hexdigest()[:10]}'; path = ASSETS / 'Voices' / (name + '.wav')
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True); raw = path.with_suffix('.raw.wav')
        subprocess.run([str(PIPER), '-m', str(MODEL), '-s', str(speaker), '--length-scale', str(slow), '-f', str(raw)], input=words.encode(), capture_output=True, check=True)
        with wave.open(str(raw)) as file: x = np.frombuffer(file.readframes(file.getnframes()), '<i2').astype(float) / 32768; rate = file.getframerate()
        raw.unlink()
        # As from a throat and not from a wire: a little of the highs off, the loud parts held, the ends soft.
        b, a = signal.butter(2, [70, 7000], 'bandpass', fs=rate); x = signal.lfilter(b, a, x); x = np.tanh(x * 1.6 / max(np.abs(x).max(), 1e-6)) * 0.8
        n = int(0.01 * rate); x[:n] *= np.linspace(0, 1, n); x[-n:] *= np.linspace(1, 0, n)
        with wave.open(str(path), 'wb') as file: file.setnchannels(1); file.setsampwidth(2); file.setframerate(rate); file.writeframes((x * 32767).astype('<i2').tobytes())
    sidecar(path, 'SoundEffect', 'CNA.SoundEffectImporter'); SAID.add(name)
    with wave.open(str(path)) as file: return name, file.getnframes() / file.getframerate()
