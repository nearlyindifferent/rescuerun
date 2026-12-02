# Rescue Runner — a Scratch 3.0 STEM game

**Rescue Runner** is a flood-rescue game made entirely with Scratch 3.0 blocks.
Collect **10 emergency supplies** before the rising floodwater reaches the top of the screen!

The finished game is the file **`Rescue_Runner.sb3`**.

## How to open it
1. Go to <https://scratch.mit.edu/projects/editor/>
2. **File → Load from your computer** → choose `Rescue_Runner.sb3`
3. Click the **green flag** 🏁 (above the stage) and press **SPACE** on the title card.

Nothing else is needed: no extensions, no internet services, no custom JavaScript.
Every script is made of normal Scratch blocks that you can open, read and change.

## How to play
| Key | What it does |
|---|---|
| **← / →** | run left / right |
| **SPACE** (or **↑**) | jump |

* Run and jump to each **red emergency supply crate** (it glows and floats).
* Each crate adds **1** to your score. The scoreboard at the top shows `0/10` … `10/10`.
* The flood **rises slowly** (under 1½ minutes from bottom to top) and the water gets darker the higher it climbs.
  Wading through water slows you down, and an alarm sounds when it gets high.
* **Get 10 supplies → YOU DID IT!** — **Water reaches the top → FLOODED!**
* Press **SPACE** on the end screen to play again. (The green flag also resets everything.)

Tips: each tower on the left and right is a staircase: wooden balcony → deck → roof, one jump apart. The supplies are always somewhere you can reach.
**If the water gets deep (about 30 px over your feet) it lifts you up and you swim on the surface** — you can never be pulled under. Jump out of the water to climb onto the decks and roofs.

## The four sprites
| Sprite | What it does |
|---|---|
| **Rescue Runner** | The player. 25 costumes: standing, a 12-picture walking cycle, jump, fall, cheer, worried and an 8-picture swimming loop (artwork made with an image generator, then cut out and aligned by the build script). Reads the arrow keys and SPACE, falls with gravity, lands on the street, balconies, decks and roofs. When the water is deep it floats and swims on the surface. Cheers when you win. |
| **Emergency Supply** | The crate. Appears at one of 9 reachable places (kept in two lists), bobs and glows, and when the runner touches it: +1 score, a star-burst, then it pops up somewhere new. Never appears under water or right on top of you. |
| **Rising Water** | The flood. 6 wave costumes make the surface move. Every frame it rises a tiny bit and gets darker. If it reaches the top, it announces **Game Lost**. It also owns the 8 **splash** pictures: when the runner enters the water a *clone* of this sprite plays the splash at the runner's feet and then deletes itself (still only four sprites in the project). |
| **Game Controller** | The referee. Shows the title card, the scoreboard (11 costumes: `Score 0` … `Score 10`), the win and lose screens, plays the music and jingles, and handles restarting. It can only end the game once, so a win and a loss can never both happen. |

The **Stage** holds the *Flooded Village* backdrop (a picture made with an image generator, with the wooden balconies and decks drawn exactly where the code lets the runner stand) — no extra sprites were used for scenery.

## Variables and messages (for the presentation)
| Variable | Meaning |
|---|---|
| `Score` | how many supplies you have collected (0 → 10) |
| `Water Level` | height of the water surface (−145 at the start … 172 = top of the screen) |
| `Game State` | `title`, `playing`, `won` or `lost` — every loop checks it, so everything stops when the game ends |
| `Vertical Speed` | how fast the runner is moving up (+) or down (−): jump = +14, gravity = −1 every frame |

Broadcast messages: **Start Game**, **Supply Collected**, **Game Won**, **Game Lost**, plus **Splash Here** (the runner asks the water to make a splash).

### The most important blocks
* **`repeat until <Game State ≠ playing>`** — the runner's main loop: *Move Left Right*, *Jump And Gravity*, *Pick Costume*.
* **Custom blocks** (look in *My Blocks*): `Move Left Right`, `Find Floor`, `Apply Gravity`, `Jump And Gravity`, `Pick Costume`, `Pick Spot`, `Check Spot`, `Collect Supply`, `Start New Game`, `Wait For Restart` … they make the long scripts read like sentences.
* **Swimming:** in *Find Floor*, `if (Water Level − 30) > Floor Y` → `set Floor Y to (Water Level − 30)` and `set Swimming to 1`: the water becomes the floor.
* **Splash:** `create clone of myself` (Rising Water) → `when I start as a clone` plays 8 pictures → `delete this clone`.
* **Gravity:** `change Vertical Speed by -1` then `change y by Vertical Speed`; if `y position < Floor Y` → `set y to Floor Y` and `set Vertical Speed to 0` (the runner can never fall through the ground).
* **Collecting:** `if <touching Rescue Runner?>` → `change Score by 1` → `broadcast Supply Collected`.
* **The flood:** `change Water Level by 0.13` and `go to x: 0 y: Water Level` every frame.
* **Winning / losing:** `if Score = 10 → broadcast Game Won`; `if Water Level > 172 → broadcast Game Lost`.
* **Random supplies:** `pick random 1 to (length of Spot X)` picks a place from a list.
* **Sensing & operators:** `key pressed?`, `touching?`, `join`, `mod`, `floor`, `sin`, `and/or/not`.

Every important script also has a **yellow comment note** attached in the editor that explains it.

## Screenshots
![title](docs/screenshots/1_title.png) ![gameplay](docs/screenshots/2_gameplay.png) ![flood](docs/screenshots/3_flood.png) ![victory](docs/screenshots/4_victory.png) ![defeat](docs/screenshots/5_defeat.png)

## Test summary
See [`docs/TEST_REPORT.md`](docs/TEST_REPORT.md).

## Using your own artwork
Put image-generator sheets with a plain white background in `art_input/` (`walk_sheet.webp` = one row of walking frames, `poses_sheet.webp` = idle, jump, fall, cheer, worried, `swim_sheet.webp` = 8 swimming frames, `splash_sheet.webp` = 8 splash frames, `crate.webp`, and `background.webp` = the 4:3 village picture) and run `python3 build/build.py`.
The script cuts out the white background, splits the frames, sizes them all the same, puts the feet on the ground line and rebuilds the `.sb3`. If `art_input/` is missing it falls back to the built-in vector drawings.

## Rebuilding the project (optional, for developers)
The `.sb3` is generated by Python scripts (no hand-edited binary):
```
python3 build/build.py          # writes Rescue_Runner.sb3
python3 tests/validate_sb3.py   # structural checks
node tests/schema_check.js      # official scratch-parser schema check
node tests/run_tests.js         # plays the game in the real Scratch VM (after: cd tests && npm install)
```
See `docs/` for the seven development loops and the final test report.
