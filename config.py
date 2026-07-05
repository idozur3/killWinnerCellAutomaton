# ============================================================
#  config.py  –  Shared constants for Kill the Winner CA
# ============================================================

# ── Grid ────────────────────────────────────────────────────
GRID_WIDTH  = 200
GRID_HEIGHT = 200
WRAP        = True          # wrap-around (toroidal) boundary

# ── Cell-state constants ─────────────────────────────────────
EMPTY     = 0
STRAIN_A  = 1   # fast-growing, carries dormant prophage
STRAIN_B  = 2   # slow-growing, immune
INHIBITED = 3   # Strain-A whose virus just awoke; dies next generation

# ── Initial densities ────────────────────────────────────────
INIT_DENSITY_A = 0.02   # 2 % of grid seeded with Strain A
INIT_DENSITY_B = 0.02   # 2 % of grid seeded with Strain B

# ── Default simulation parameters ────────────────────────────
# These values produce stable coexistence (Kill-the-Winner regime).
# K=9 disables the virus entirely (max Moore neighbours = 8).
DEFAULT_P_A = 0.80   # reproduction probability for Strain A
DEFAULT_P_B = 0.20   # reproduction probability for Strain B
DEFAULT_K   = 4      # A-neighbour threshold for virus awakening

# ── Extension: crowding mortality (density-dependent anti-freeze) ─
# A living cell dies with a per-strain probability when it is crowded
# by at least N same-type neighbours (intraspecific competition /
# starvation). This is independent of the virus and continually
# reopens empty cells, preventing the automaton from freezing.
#   N (threshold) = 0  -> mortality is always active (density-
#                         independent, runs throughout the whole sim).
#   N = 1..8           -> only crowded cells die.
#   P (probability) = 0-> that strain has no spontaneous mortality.
# All probabilities 0 -> exact assignment spec (the only death
# mechanism is then the scheduled Inhibited -> Empty).
DEFAULT_CROWD_N_A = 0      # Strain-A crowding threshold (same-type neighbours)
DEFAULT_CROWD_P_A = 0.0    # Strain-A death probability when crowded
DEFAULT_CROWD_N_B = 0      # Strain-B crowding threshold (same-type neighbours)
DEFAULT_CROWD_P_B = 0.0    # Strain-B death probability when crowded
CROWD_N_MAX       = 8      # max Moore neighbours
CROWD_P_MAX       = 1.0    # probability slider upper bound

# ── Display ──────────────────────────────────────────────────
CELL_SIZE   = 4          # pixels per cell  (200*4 = 800 px grid)
PANEL_WIDTH = 280        # side-panel width in pixels
FPS         = 30

# ── Colours (RGB) ────────────────────────────────────────────
COLOR_BG        = (15,  15,  15)
COLOR_PANEL_BG  = (30,  30,  40)
COLOR_TEXT      = (220, 220, 220)
COLOR_BTN       = (55,  55,  75)
COLOR_BTN_HOV   = (80,  80, 110)

COLOR_EMPTY     = (50,  50,  50)    # dark grey  (distinct from inhibited)
COLOR_STRAIN_A  = (200,  50,  50)   # red
COLOR_STRAIN_B  = ( 50, 100, 200)   # blue
COLOR_INHIBITED = (  0,   0,   0)   # true black  (as specified in assignment)

# Graph line colours match the cell colours exactly
COLOR_A_PLOT = COLOR_STRAIN_A
COLOR_B_PLOT = COLOR_STRAIN_B

# ── Batch-runner settings ─────────────────────────────────────
BATCH_GENERATIONS = 500   # generations per headless run
BATCH_RUNS        = 10    # number of independent replicates