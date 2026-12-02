"""Shared game layout (Scratch stage coordinates: x -240..240, y -180..180).

Both the artwork (backdrop) and the Scratch scripts use these numbers, so the
platforms you SEE are exactly the platforms the code lets you stand on.
"""

STAGE_W, STAGE_H = 480, 360

GROUND_Y = -115          # y position of the player's feet on the street
WATER_START = -145       # Water Level when a game starts: already visible on the street edge
WATER_TOP = 172          # if the water surface reaches this, the player loses
WATER_RATE = 0.13        # Water Level gained per frame (30 frames/s): ~83 s from start to top

JUMP_SPEED = 14          # Vertical Speed given by a jump (reaches ~91 px)
GRAVITY = 1
MAX_FALL = 12
WALK_SPEED = 5
WADE_SPEED = 3           # speed while the feet are under water
LEDGE_GRAB = 12          # how far below a platform top still counts as landing

SUPPLIES_TO_WIN = 10

# (name, left x, right x, top y)  -- stand-on platforms, lowest first.
# They match the picture in art_input/background.webp: a tall tower on each side
# (wooden decks stick out of it like stairs, and its roof is the top step) and a low
# shop in the middle.  Each step is one jump (70-77 px) above the one before.
PLATFORMS = [
    ("Left balcony",  -232, -150, -45),
    ("Right balcony",  150,  232, -45),
    ("Left deck",     -200, -100,  25),
    ("Right deck",     100,  200,  25),
    ("Right roof",     127,  238,  95),
    ("Left roof",     -238, -127, 102),
]

SWIM_DEPTH = 30          # once the water is deeper than this over the floor, the runner floats and swims

# Supply spots: (x, y of the package centre)
HOVER = 40
SPOTS = [
    (-150, GROUND_Y + HOVER),
    (-50,  GROUND_Y + HOVER),
    (50,   GROUND_Y + HOVER),
    (150,  GROUND_Y + HOVER),
    (-190, -45 + HOVER),
    (195,  -45 + HOVER),
    (-150, 25 + HOVER),
    (150,  25 + HOVER),
    (-180, 102 + HOVER),
    (183,  95 + HOVER),
]

# Supply geometry.  The runner is ~79 px tall; a supply's glow reaches GLOW px from
# its centre and bobs +-BOB px.  With HOVER = 40 a platform supply is easy to grab
# while standing on that platform, but a runner standing on the level below (70 px
# lower, helmet at +8) cannot touch it: 40 - 22 - 3 = 15 px above the platform.
RUNNER_HEIGHT = 79
GLOW = 22
BOB = 3
# a spot is "within reach of the runner's body" when (spot y - runner feet y) is in:
REACH_BELOW = -(GLOW + BOB)                 # supply is below the runner's feet by more than this -> safe
REACH_ABOVE = RUNNER_HEIGHT + GLOW + BOB    # supply is above the runner's helmet by more than this -> safe


FEET_REACH = 8           # how far the feet may overhang a platform edge and still stand on it
SCREEN_EDGE = 225        # the runner cannot walk past this x
RUNNER_START_X = -10      # open street (nothing low overhead), centre of the screen

ONE_LEVEL = 100          # the next supply is at most this far (up/down) from the runner: about one step (70-77 px)

WALK_FRAMES = 12          # pictures in the walking cycle (set from the artwork when it is imported)
