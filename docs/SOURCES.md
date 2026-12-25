# Where what is in this game came from

Everything not named here was made for the game, by the programs in `Tools` or by hand.

| What | From | Licence | Where it is |
|------|------|---------|-------------|
| Bodies, faces, skin, hair, clothes, shoes and hats of the people | MakeHuman base mesh and system assets, assembled with MPFB 2.0.17 | CC0 1.0 | `Assets/Models/People`, `Assets/Textures/People` |
| How the people move | Derived from the CMU Graphics Lab Motion Capture Database, in the BVH conversion at github.com/una-dinosauria/cmu-mocap. Put on another skeleton, cut, looped, kept in place by `Tools/moves.py`. The files of the database are not in this repository. | Free to use, also in products; the database itself is not to be passed on | `Assets/Models/People/Moves.glb` |
| Photographs of brick, stone, wood, metal, ground; skies; a bench, crates, a barrel, a tyre, a lamp; and in the windows of the shops the fruit, the cakes, the furniture, the barber's chairs, the clocks and what else a pawnbroker has | Poly Haven | CC0 1.0 | `Assets/Textures/Ground`, `Assets/Textures/Facades` (made of them; `windows.jpg` is drawings of the models), `Assets/Textures/Sky`, `Assets/Models/Props` |
| The voices | Spoken by Piper (MIT) with voices of its `en_US-libritts_r-medium` model, which was trained on LibriTTS-R | CC BY 4.0 (the voice model) | `Assets/Voices` |
| Type | Limelight, Abril Fatface, Bebas Neue, Playfair Display SC, Federo, Lobster, Rye, Old Standard, Monoton, Gravitas One, Bowlby One, Anton, Pinyon Script (SIL Open Font Licence 1.1); Ultra, Special Elite (Apache 2.0) | as named | `Assets/Fonts` (five of them), and as letters in `Assets/Textures/Signs.jpg` |

**The motion capture data** asks for this acknowledgement: *The data used in this project was obtained from
mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217.*

**The voices** are synthetic. No person spoke these lines; the model that speaks them was trained on recordings of
public-domain audiobooks read by volunteers (LibriVox, by way of LibriTTS-R).

The names on the signs of Port Merrow, of its streets, shops, cars and people are made up. Should one of them be that of
a real firm or person, it is by chance.
