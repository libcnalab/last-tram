"""Tools/readme_txt.py README.md linux|windows: what lies beside the game, for whoever has unpacked it. The keys are those of the README."""
import re, sys, textwrap

source, system = open(sys.argv[1], encoding='utf-8').read(), sys.argv[2]
plain = lambda words: re.sub(r'\s+', ' ', re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', words).replace('`', '').replace('**', '')).strip()
wrap = lambda words, first='', rest='': textwrap.fill(plain(words), 92, initial_indent=first, subsequent_indent=rest)

def table(title):
    """The rows of the table that begins with that word, the key on the left."""
    found = re.search(r'^\| ' + re.escape(title) + r' \| \|\n\|[-|]+\|\n((?:\|.*\n)+)', source, re.M)
    if not found: sys.exit(f'README.md has no table "{title}" any more: Tools/readme_txt.py takes the keys from it')
    out = [title.upper(), '']
    for row in found.group(1).splitlines():
        key, does = (plain(cell) for cell in row.strip('|').split('|', 1)); out.append(textwrap.fill(does.rstrip('| '), 92, initial_indent=f'  {key:<28}' if len(key) <= 27 else f'  {key}\n' + ' ' * 30, subsequent_indent=' ' * 30))
    return out + ['']

slow = re.search(r'^\*\*If the game is slow\*\*.*?(?=\n\n)', source, re.M | re.S)
if not slow: sys.exit('README.md no longer says what to do when the game is slow')
start = {'linux': ['Start ./LastTram. It needs nothing installed but a graphics driver with OpenGL ES 3, and a system not older than Ubuntu 24.04, Fedora 39 or Debian 13.', './add-to-menu.sh puts it among the programs of your desktop, and ./add-to-menu.sh --remove takes it out.'],
         'windows': ['Start LastTram.exe. It needs Windows 10 or later and nothing installed. Windows may warn that it does not know who made this program: it is not signed.', 'Unpack all of it first: it does not run out of the zip file.']}[system]
out = ['LAST TRAM', 'A story of Port Merrow, 1931. All of it is made up.', '']
for words in start: out += [wrap(words), '']
out += table('On foot') + table('At the wheel') + table('On a gamepad') + table('Always') + [wrap(slow.group(0)), '', wrap('Whose work is in this game, and on what terms, is in Licenses and in Licenses/SOURCES.md.')]
print('\n'.join(out))
