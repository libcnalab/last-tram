"""Who lives in Port Merrow. MakeHuman's sliders go from 0 to 1; tints multiply the pictures of the clothes."""
# The suit of the pack is nearly black: a colour is how much of each light it gives back, and may be more than it does.
GREY, BROWN, NAVY, CHARCOAL, TAN, OLIVE, WINE, SLATE = (2.4, 2.4, 2.5), (2.3, 1.7, 1.25), (0.95, 1.1, 1.9), (1.15, 1.15, 1.2), (3.3, 2.8, 2.0), (1.7, 1.9, 1.25), (2.2, 0.8, 0.9), (1.5, 1.75, 2.2)
SUIT, SHIRT, JACKET, OVERALL = 'male_elegantsuit01', 'male_casualsuit03', 'male_casualsuit05', 'male_worksuit01'
def man(name, age, skin, clothes, tints=None, hat='fedora01', hair='short02', **more):
    wear = list(clothes) + ([hat] if hat and hat.startswith('fedora') else [])
    return dict(name=name, gender=0.97, age=age, skin=skin, clothes=wear, hair=hair, tints=tints or {}, caps={hat: more.pop('capColour', (0.06, 0.07, 0.12))} if hat and not hat.startswith('fedora') else {}, **more)
def woman(name, age, skin, wear, hair='waved', hat=None, kind='cloche', **more):
    """@param wear The colour of the skirt, that of the blouse, and its pattern: see blouse in people.py. @param hair 'waved' or 'knot': see dressed_hair in people.py. @param hat The colour of a bell of felt, or none. @param kind Another hat than that: see HATS in people.py."""
    return dict(name=name, gender=0.03, age=age, skin=skin, clothes=['female_elegantsuit01', 'shoes04'], hair={'waved': 'long01', 'knot': 'ponytail01'}[hair], style=hair, caps={kind: hat} if hat else {}, wear=wear, eyebrows='eyebrow002', **more)
# The colour of their eyes, those of nobody named here being brown: see EYES in people.py.
LOOKS = dict(Emil='hazel', Marchetti='dark', Nico='dark', Leo='blue', Silas='grey', Hobbs='blue', Petey='green', Clara='brown', Rourke='green', Pike='grey', Ada='blue', Gunman1='brown', Gunman2='hazel', Gunman3='blue', Cop1='hazel', Cop2='grey',
             Man1='blue', Man2='dark', Man3='green', Man4='dark', Man5='grey', Man6='dark', Lady1='blue', Lady2='hazel', Lady3='dark', Lady4='grey', Nurse='blue')
# The cloth of the suits is dark in its picture and the felt of the hats is not: one tint for both made hats like china.
def suit(tint, hat=None): felt = hat or tuple(round(v * 0.42, 3) for v in tint); return {SUIT: tint, 'fedora01': felt, 'fedora_cocked': felt}

PEOPLE = [
    # Those with a name.
    man('Emil', 0.38, 'young_caucasian_male', [SUIT, 'shoes03'], suit(BROWN), muscle=0.62, height=0.62, hairTint=(0.22, 0.15, 0.1), eyebrows='eyebrow010'),
    man('Marchetti', 0.66, 'middleage_caucasian_male', [SUIT, 'shoes03'], suit(CHARCOAL), hat=None, hair='short04', weight=0.82, muscle=0.4, height=0.5, hairTint=(0.55, 0.55, 0.56)),
    man('Nico', 0.34, 'young_caucasian_male2', [SUIT, 'shoes04'], suit(GREY), hat='fedora_cocked', weight=0.38, height=0.58, hairTint=(0.1, 0.08, 0.07)),
    man('Leo', 0.42, 'young_caucasian_male', [JACKET, 'shoes01'], {JACKET: (1.5, 1.2, 0.9)}, hat='flatcap', capColour=(0.24, 0.2, 0.16), weight=0.7, muscle=0.8, height=0.7, hairTint=(0.5, 0.36, 0.2)),
    man('Silas', 0.78, 'old_caucasian_male', [SUIT, 'shoes03'], suit(NAVY), hat=None, hair='short04', weight=0.3, height=0.45, hairTint=(0.7, 0.7, 0.7)),
    man('Hobbs', 0.84, 'old_caucasian_male', [OVERALL, 'shoes01'], {OVERALL: (0.55, 0.5, 0.45)}, hat='flatcap', capColour=(0.2, 0.2, 0.2), hair='short04', weight=0.55, height=0.42, hairTint=(0.75, 0.75, 0.75)),
    man('Petey', 0.3, 'young_caucasian_male2', [OVERALL, 'shoes01'], {OVERALL: (0.6, 0.62, 0.66)}, hat='flatcap', capColour=(0.3, 0.25, 0.2), weight=0.4, height=0.52, hairTint=(0.6, 0.4, 0.2)),
    woman('Clara', 0.36, 'young_caucasian_female', ((0.2, 0.17, 0.17), (0.42, 0.1, 0.13), 'plain'), 'waved', hairTint=(0.16, 0.1, 0.08), height=0.55),
    man('Rourke', 0.6, 'middleage_caucasian_male', [SUIT, 'shoes03'], suit(OLIVE), weight=0.72, muscle=0.6, height=0.66, hairTint=(0.6, 0.3, 0.16)),
    man('Pike', 0.56, 'middleage_caucasian_male', [SUIT, 'shoes04'], suit(TAN), weight=0.5, height=0.6, hairTint=(0.3, 0.26, 0.22)),
    woman('Ada', 0.4, 'young_caucasian_female2', ((0.24, 0.29, 0.36), (0.84, 0.8, 0.72), 'stripes'), 'knot', hairTint=(0.45, 0.3, 0.16), height=0.5),
    # The hired, and the law.
    man('Gunman1', 0.4, 'young_caucasian_male', [SUIT, 'shoes03'], suit(SLATE), weight=0.55, hairTint=(0.14, 0.1, 0.08)),
    man('Gunman2', 0.5, 'middleage_caucasian_male', [SUIT, 'shoes04'], suit(OLIVE, (0.9, 0.9, 0.9)), hat='fedora_cocked', weight=0.66),
    man('Gunman3', 0.36, 'young_caucasian_male2', [JACKET, 'shoes01'], {JACKET: (0.8, 0.8, 0.85)}, hat='flatcap', capColour=(0.16, 0.16, 0.16), muscle=0.7),
    man('Cop1', 0.42, 'young_caucasian_male2', [SUIT, 'shoes03'], {SUIT: (0.7, 0.8, 1.5)}, hat='policecap', weight=0.55),
    man('Cop2', 0.56, 'middleage_caucasian_male', [SUIT, 'shoes03'], {SUIT: (0.7, 0.8, 1.5)}, hat='policecap', weight=0.7, hairTint=(0.4, 0.3, 0.2)),
    # Those who pass by.
    man('Man1', 0.5, 'middleage_caucasian_male', [SUIT, 'shoes03'], suit(GREY), weight=0.6),
    man('Man2', 0.36, 'young_african_male', [SUIT, 'shoes04'], suit(BROWN), hair='afro01', hairTint=(0.08, 0.07, 0.06)),
    man('Man3', 0.45, 'young_caucasian_male', [SHIRT, 'shoes01'], {SHIRT: (0.8, 0.72, 0.6)}, hat='flatcap', capColour=(0.3, 0.26, 0.2), weight=0.5),
    man('Man4', 0.42, 'middleage_african_male', [OVERALL, 'shoes01'], {OVERALL: (0.6, 0.6, 0.62)}, hat='flatcap', capColour=(0.2, 0.2, 0.22), hair='afro01', muscle=0.75, hairTint=(0.08, 0.07, 0.06)),
    man('Man5', 0.8, 'old_caucasian_male', [SUIT, 'shoes03'], suit(CHARCOAL), hair='short04', weight=0.45, height=0.42, hairTint=(0.8, 0.8, 0.8)),
    man('Man6', 0.33, 'young_asian_male', [JACKET, 'shoes01'], {JACKET: (1.7, 1.5, 1.1)}, hat=None, hair='short01', hairTint=(0.06, 0.05, 0.05)),
    woman('Lady1', 0.34, 'young_caucasian_female', ((0.16, 0.2, 0.31), (0.2, 0.27, 0.42), 'dots'), 'waved', hat=(0.06, 0.1, 0.2), hairTint=(0.62, 0.46, 0.24)),
    woman('Lady2', 0.55, 'middleage_caucasian_female', ((0.3, 0.23, 0.17), (0.72, 0.62, 0.48), 'plain'), 'knot', hat=(0.2, 0.07, 0.06), hairTint=(0.4, 0.33, 0.28), weight=0.62),
    woman('Lady3', 0.3, 'young_african_female', ((0.36, 0.2, 0.13), (0.83, 0.72, 0.5), 'checks'), 'waved', hairTint=(0.09, 0.075, 0.07)),
    woman('Lady4', 0.74, 'old_caucasian_female', ((0.13, 0.13, 0.145), (0.3, 0.3, 0.33), 'dots'), 'knot', hat=(0.05, 0.05, 0.055), hairTint=(0.7, 0.69, 0.67), weight=0.6, height=0.4),
    # Who sits at the desk of St. Bride's.
    woman('Nurse', 0.42, 'middleage_caucasian_female', ((0.8, 0.8, 0.78), (0.84, 0.84, 0.82), 'plain'), 'knot', hat=(0.7, 0.7, 0.69), kind='nursecap', hairTint=(0.3, 0.2, 0.13), weight=0.5),
]
for person in PEOPLE: person['eyes'] = LOOKS.get(person['name'], 'brown')
# Leather, and what is seen above it: stockings, or the socks of those who work.
for person in PEOPLE:
    if person.get('wear'): person['shoes'] = ((0.13, 0.1, 0.09), (0.66, 0.5, 0.4) if 'african' not in person['skin'] else (0.3, 0.2, 0.15))
    elif 'shoes01' in person['clothes']: person['shoes'] = ((0.2, 0.135, 0.09), (0.2, 0.19, 0.18))
# How high MakeHuman's slider has to stand for each to be as tall as people were: men from 1.66 to 1.88 metres, women from 1.55 to
# 1.65. The same place of it makes somebody of thirty taller by a head than somebody of twenty.
TALL = dict(Marchetti=0.5, Nico=0.636, Leo=0.673, Silas=0.45, Hobbs=0.42, Petey=0.65, Clara=0.635, Rourke=0.621, Pike=0.572, Ada=0.594, Gunman1=0.592, Gunman2=0.55, Gunman3=0.615, Cop1=0.599, Cop2=0.55, Man1=0.539, Man2=0.627, Man3=0.55, Man4=0.601, Man5=0.42, Man6=0.612, Lady1=0.638, Lady2=0.55, Lady3=0.686, Lady4=0.418, Nurse=0.58)
for person in PEOPLE: person['height'] = TALL.get(person['name'], person.get('height', 0.55))
