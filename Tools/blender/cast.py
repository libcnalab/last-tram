"""Who lives in Port Merrow. MakeHuman's sliders go from 0 to 1; tints multiply the pictures of the clothes."""
# The suit of the pack is nearly black: a colour is how much of each light it gives back, and may be more than it does.
GREY, BROWN, NAVY, CHARCOAL, TAN, OLIVE, WINE, SLATE = (2.4, 2.4, 2.5), (2.3, 1.7, 1.25), (0.95, 1.1, 1.9), (1.15, 1.15, 1.2), (3.3, 2.8, 2.0), (1.7, 1.9, 1.25), (2.2, 0.8, 0.9), (1.5, 1.75, 2.2)
SUIT, SHIRT, JACKET, OVERALL = 'male_elegantsuit01', 'male_casualsuit03', 'male_casualsuit05', 'male_worksuit01'
def man(name, age, skin, clothes, tints=None, hat='fedora01', hair='short02', **more):
    wear = list(clothes) + ([hat] if hat and hat.startswith('fedora') else [])
    return dict(name=name, gender=0.97, age=age, skin=skin, clothes=wear, hair=hair, tints=tints or {}, caps={hat: more.pop('capColour', (0.06, 0.07, 0.12))} if hat and not hat.startswith('fedora') else {}, **more)
def woman(name, age, skin, tint, hair='bob02', **more):
    return dict(name=name, gender=0.03, age=age, skin=skin, clothes=['female_elegantsuit01', 'shoes05'], hair=hair, tints={'female_elegantsuit01': tint}, eyebrows='eyebrow002', **more)
def suit(tint, hat=None): return {SUIT: tint, 'fedora01': hat or tuple(v * 0.9 for v in tint), 'fedora_cocked': hat or tuple(v * 0.9 for v in tint)}

PEOPLE = [
    # Those with a name.
    man('Emil', 0.38, 'young_caucasian_male', [SUIT, 'shoes03'], suit(BROWN), muscle=0.62, height=0.62, hairTint=(0.22, 0.15, 0.1), eyebrows='eyebrow010'),
    man('Marchetti', 0.66, 'middleage_caucasian_male', [SUIT, 'shoes03'], suit(CHARCOAL), hat=None, hair='short04', weight=0.82, muscle=0.4, height=0.5, hairTint=(0.55, 0.55, 0.56)),
    man('Nico', 0.34, 'young_caucasian_male2', [SUIT, 'shoes04'], suit(GREY), hat='fedora_cocked', weight=0.38, height=0.58, hairTint=(0.1, 0.08, 0.07)),
    man('Leo', 0.42, 'young_caucasian_male', [JACKET, 'shoes02'], {JACKET: (1.5, 1.2, 0.9)}, hat='flatcap', capColour=(0.24, 0.2, 0.16), weight=0.7, muscle=0.8, height=0.7, hairTint=(0.5, 0.36, 0.2)),
    man('Silas', 0.78, 'old_caucasian_male', [SUIT, 'shoes03'], suit(NAVY), hat=None, hair='short03', weight=0.3, height=0.45, hairTint=(0.7, 0.7, 0.7)),
    man('Hobbs', 0.84, 'old_caucasian_male', [OVERALL, 'shoes02'], {OVERALL: (0.55, 0.5, 0.45)}, hat='flatcap', capColour=(0.2, 0.2, 0.2), hair='short03', weight=0.55, height=0.42, hairTint=(0.75, 0.75, 0.75)),
    man('Petey', 0.3, 'young_caucasian_male2', [OVERALL, 'shoes02'], {OVERALL: (0.6, 0.62, 0.66)}, hat='flatcap', capColour=(0.3, 0.25, 0.2), weight=0.4, height=0.52, hairTint=(0.6, 0.4, 0.2)),
    woman('Clara', 0.36, 'young_caucasian_female', WINE, 'bob02', hairTint=(0.12, 0.08, 0.07), height=0.55),
    man('Rourke', 0.6, 'middleage_caucasian_male', [SUIT, 'shoes03'], suit(OLIVE), weight=0.72, muscle=0.6, height=0.66, hairTint=(0.6, 0.3, 0.16)),
    man('Pike', 0.56, 'middleage_caucasian_male', [SUIT, 'shoes04'], suit(TAN), weight=0.5, height=0.6, hairTint=(0.3, 0.26, 0.22)),
    woman('Ada', 0.4, 'young_caucasian_female2', SLATE, 'bob01', hairTint=(0.45, 0.3, 0.16), height=0.5),
    # The hired, and the law.
    man('Gunman1', 0.4, 'young_caucasian_male', [SUIT, 'shoes03'], suit(SLATE), weight=0.55, hairTint=(0.14, 0.1, 0.08)),
    man('Gunman2', 0.5, 'middleage_caucasian_male', [SUIT, 'shoes04'], suit(OLIVE, (0.9, 0.9, 0.9)), hat='fedora_cocked', weight=0.66),
    man('Gunman3', 0.36, 'young_caucasian_male2', [JACKET, 'shoes02'], {JACKET: (0.8, 0.8, 0.85)}, hat='flatcap', capColour=(0.16, 0.16, 0.16), muscle=0.7),
    man('Cop1', 0.42, 'young_caucasian_male2', [SUIT, 'shoes03'], {SUIT: (0.7, 0.8, 1.5)}, hat='policecap', weight=0.55),
    man('Cop2', 0.56, 'middleage_caucasian_male', [SUIT, 'shoes03'], {SUIT: (0.7, 0.8, 1.5)}, hat='policecap', weight=0.7, hairTint=(0.4, 0.3, 0.2)),
    # Those who pass by.
    man('Man1', 0.5, 'middleage_caucasian_male', [SUIT, 'shoes03'], suit(GREY), weight=0.6),
    man('Man2', 0.36, 'young_african_male', [SUIT, 'shoes04'], suit(BROWN), hair='afro01', hairTint=(0.08, 0.07, 0.06)),
    man('Man3', 0.45, 'young_caucasian_male', [SHIRT, 'shoes02'], {SHIRT: (0.8, 0.72, 0.6)}, hat='flatcap', capColour=(0.3, 0.26, 0.2), weight=0.5),
    man('Man4', 0.42, 'middleage_african_male', [OVERALL, 'shoes02'], {OVERALL: (0.6, 0.6, 0.62)}, hat='flatcap', capColour=(0.2, 0.2, 0.22), hair='afro01', muscle=0.75, hairTint=(0.08, 0.07, 0.06)),
    man('Man5', 0.8, 'old_caucasian_male', [SUIT, 'shoes03'], suit(CHARCOAL), hair='short03', weight=0.45, height=0.42, hairTint=(0.8, 0.8, 0.8)),
    man('Man6', 0.33, 'young_asian_male', [JACKET, 'shoes02'], {JACKET: (1.7, 1.5, 1.1)}, hat=None, hair='short01', hairTint=(0.06, 0.05, 0.05)),
    woman('Lady1', 0.34, 'young_caucasian_female', (1.3, 1.5, 2.0), 'bob01', hairTint=(0.6, 0.45, 0.2)),
    woman('Lady2', 0.55, 'middleage_caucasian_female', (2.0, 1.7, 1.3), 'bob02', hairTint=(0.4, 0.36, 0.34), weight=0.62),
    woman('Lady3', 0.3, 'young_african_female', (2.2, 1.3, 1.0), 'bob02', hairTint=(0.06, 0.05, 0.05)),
    woman('Lady4', 0.74, 'old_caucasian_female', (1.0, 1.0, 1.15), 'bob01', hairTint=(0.8, 0.8, 0.8), weight=0.6, height=0.4),
]
