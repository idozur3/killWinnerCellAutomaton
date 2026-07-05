# ============================================================
#  simulation.py  –  Cellular automaton logic (Kill the Winner)
# ============================================================
#
#  Rules implemented (exactly per assignment spec)
#  ------------------------------------------------
#  1. Reproduction (push model, parent-driven):
#       Each bacterium checks its 8 neighbours. If at least one
#       is empty it attempts to colonise one with probability P_x.
#       Conflict resolution: if multiple parents target the same
#       empty cell, exactly one wins uniformly at random.
#
#  2. Virus awakening (density-dependent):
#       A Strain-A cell with ≥ K neighbours that are also Strain-A
#       transitions to Inhibited. k > 8 → virus never activates.
#
#  3. Scheduled death:
#       An Inhibited cell lives exactly one generation, then
#       becomes Empty. This is the ONLY death mechanism in the spec.
#
#  Extension (optional, off by default):
#  4. Crowding mortality (density-dependent):
#       A living cell dies with per-strain probability P when it has
#       at least N same-type neighbours (intraspecific competition).
#       N = 0 makes it density-independent (always active). Independent
#       of the virus; prevents freezing. All P == 0 -> exact spec.
#
#  Synchronous update order:
#       Step 1 – Inhibited → Empty
#       Step 2 – Virus awakening  (reads OLD grid)
#       Step 3 – Reproduction     (reads OLD grid)
#       Step 4 – Write all changes simultaneously
#
# ============================================================

import numpy as np
import pandas as pd
import os
from collections import deque
from config import *

# Eight Moore-neighbourhood offsets (dy, dx)
_OFFSETS = [(-1,-1),(-1,0),(-1,1),(0,-1),(0,1),(1,-1),(1,0),(1,1)]

HISTORY_MAXLEN = 2000   # cap to avoid unbounded memory growth


class Simulation:
    def __init__(self, p_a=DEFAULT_P_A, p_b=DEFAULT_P_B, k=DEFAULT_K,
                 crowd_n_a=DEFAULT_CROWD_N_A, crowd_p_a=DEFAULT_CROWD_P_A,
                 crowd_n_b=DEFAULT_CROWD_N_B, crowd_p_b=DEFAULT_CROWD_P_B):
        self.p_a        = self._sanitize_prob(p_a)
        self.p_b        = self._sanitize_prob(p_b)
        self.k          = self._sanitize_k(k)
        # Extension: per-strain density-dependent crowding mortality.
        self.crowd_n_a  = self._sanitize_neighbors(crowd_n_a)
        self.crowd_p_a  = self._sanitize_prob(crowd_p_a)
        self.crowd_n_b  = self._sanitize_neighbors(crowd_n_b)
        self.crowd_p_b  = self._sanitize_prob(crowd_p_b)
        self.generation = 0

        self.grid = self._init_grid()

        self.history_a         = deque([int(np.sum(self.grid == STRAIN_A))],  maxlen=HISTORY_MAXLEN)
        self.history_b         = deque([int(np.sum(self.grid == STRAIN_B))],  maxlen=HISTORY_MAXLEN)
        self.history_inhibited = deque([int(np.sum(self.grid == INHIBITED))], maxlen=HISTORY_MAXLEN)
        self.history_empty     = deque([int(np.sum(self.grid == EMPTY))],     maxlen=HISTORY_MAXLEN)

    # ----------------------------------------------------------
    #  Validation helpers
    # ----------------------------------------------------------
    @staticmethod
    def _sanitize_k(k):
        """
        k = 0 : every Strain-A cell inhibited unconditionally (always-on lysis)
        k 1-8 : density-dependent lysis
        k > 8 : virus disabled (max Moore neighbours = 8)
        Negatives clamped to 0.
        """
        return int(round(max(0, k)))

    @staticmethod
    def _sanitize_prob(p):
        return float(max(0.0, min(1.0, p)))

    @staticmethod
    def _sanitize_neighbors(n):
        """Crowding threshold, clamped to the valid Moore range 0..8."""
        return int(round(max(0, min(8, n))))

    # ----------------------------------------------------------
    #  Initialisation
    # ----------------------------------------------------------
    def _init_grid(self):
        grid  = np.zeros((GRID_HEIGHT, GRID_WIDTH), dtype=np.int8)
        total = GRID_HEIGHT * GRID_WIDTH

        n_a = max(0, min(total,       int(total * INIT_DENSITY_A)))
        n_b = max(0, min(total - n_a, int(total * INIT_DENSITY_B)))

        if n_a + n_b == 0:
            return grid

        indices = np.random.choice(total, n_a + n_b, replace=False)
        flat    = grid.ravel()
        flat[indices[:n_a]] = STRAIN_A
        flat[indices[n_a:]] = STRAIN_B
        return flat.reshape((GRID_HEIGHT, GRID_WIDTH))

    def reset(self, p_a=None, p_b=None, k=None,
              crowd_n_a=None, crowd_p_a=None, crowd_n_b=None, crowd_p_b=None):
        if p_a       is not None: self.p_a       = self._sanitize_prob(p_a)
        if p_b       is not None: self.p_b       = self._sanitize_prob(p_b)
        if k         is not None: self.k         = self._sanitize_k(k)
        if crowd_n_a is not None: self.crowd_n_a = self._sanitize_neighbors(crowd_n_a)
        if crowd_p_a is not None: self.crowd_p_a = self._sanitize_prob(crowd_p_a)
        if crowd_n_b is not None: self.crowd_n_b = self._sanitize_neighbors(crowd_n_b)
        if crowd_p_b is not None: self.crowd_p_b = self._sanitize_prob(crowd_p_b)

        self.generation = 0
        self.grid = self._init_grid()

        self.history_a         = deque([int(np.sum(self.grid == STRAIN_A))],  maxlen=HISTORY_MAXLEN)
        self.history_b         = deque([int(np.sum(self.grid == STRAIN_B))],  maxlen=HISTORY_MAXLEN)
        self.history_inhibited = deque([int(np.sum(self.grid == INHIBITED))], maxlen=HISTORY_MAXLEN)
        self.history_empty     = deque([int(np.sum(self.grid == EMPTY))],     maxlen=HISTORY_MAXLEN)

    # ----------------------------------------------------------
    #  Internal helpers
    # ----------------------------------------------------------
    def _roll(self, arr, dy, dx):
        """Shift array by (dy, dx) with wrap-around."""
        return np.roll(np.roll(arr, dy, axis=0), dx, axis=1)

    def _count_neighbors(self, mask):
        """Count Moore neighbours satisfying boolean mask."""
        count = np.zeros((GRID_HEIGHT, GRID_WIDTH), dtype=np.int16)
        for dy, dx in _OFFSETS:
            count += self._roll(mask, dy, dx).astype(np.int16)
        return count

    # ----------------------------------------------------------
    #  Reproduction helper  (push / parent-driven model)
    # ----------------------------------------------------------
    def _reproduction_mask(self, parent_mask, empty_mask, prob):
        """
        Return boolean mask of empty cells colonised this step.

        For each of the 8 directions each parent independently
        attempts to colonise the neighbour in that direction (if
        empty) with probability `prob`.  When multiple parents
        compete for the same cell, one winner is chosen uniformly
        at random via random weights (equivalent to uniform choice).
        """
        H, W         = GRID_HEIGHT, GRID_WIDTH
        claim_count  = np.zeros((H, W), dtype=np.int16)
        claim_weight = np.zeros((H, W), dtype=np.float32)

        for dy, dx in _OFFSETS:
            shifted = self._roll(parent_mask, dy, dx)
            attempt = (shifted & empty_mask &
                       (np.random.random((H, W)).astype(np.float32) < prob))
            weight  = np.random.random((H, W)).astype(np.float32) * attempt
            claim_count  += attempt.astype(np.int16)
            claim_weight += weight

        return empty_mask & (claim_count > 0)

    # ----------------------------------------------------------
    #  One simulation step  (fully synchronous)
    # ----------------------------------------------------------
    def step(self):
        old = self.grid
        new = old.copy()

        # ── Step 1: Scheduled death — Inhibited → Empty ──────────
        new[old == INHIBITED] = EMPTY

        # ── Masks from OLD grid ───────────────────────────────────
        empty_mask = (old == EMPTY)
        a_mask     = (old == STRAIN_A)
        b_mask     = (old == STRAIN_B)

        # ── Step 1b: Crowding mortality (extension, anti-freeze) ────
        # Density-dependent, per-strain, independent of the virus:
        # a cell dies with probability P_x when it has >= N_x same-type
        # neighbours. N_x = 0 makes it always active (density-
        # independent). Freed cells prevent the automaton from freezing.
        # All P == 0 -> block skipped, RNG stream untouched (exact spec).
        dead_mask = None
        if self.crowd_p_a > 0.0 or self.crowd_p_b > 0.0:
            roll     = np.random.random((GRID_HEIGHT, GRID_WIDTH))
            dead_mask = np.zeros((GRID_HEIGHT, GRID_WIDTH), dtype=bool)
            if self.crowd_p_a > 0.0:
                a_neigh   = self._count_neighbors(a_mask)   # same-type A count
                dead_mask |= a_mask & (a_neigh >= self.crowd_n_a) & (roll < self.crowd_p_a)
            if self.crowd_p_b > 0.0:
                b_neigh   = self._count_neighbors(b_mask)   # same-type B count
                dead_mask |= b_mask & (b_neigh >= self.crowd_n_b) & (roll < self.crowd_p_b)
            new[dead_mask] = EMPTY
            # Dead cells no longer reproduce nor awaken their virus.
            a_mask = a_mask & ~dead_mask
            b_mask = b_mask & ~dead_mask

        # ── Step 2: Virus awakening (density-dependent) ───────────
        # Only Strain-A neighbours count; Inhibited cells are a
        # different state and do NOT inflate the neighbour count.
        # k=0: unconditional lysis — inhibit every Strain-A cell.
        # k>8: virus disabled — no cell has more than 8 neighbours.
        if self.k == 0:
            inhibit_mask = a_mask
            new[inhibit_mask] = INHIBITED
        elif self.k <= 8:
            inhibit_mask = a_mask & (self._count_neighbors(a_mask) >= self.k)
            new[inhibit_mask] = INHIBITED
        else:
            inhibit_mask = np.zeros((GRID_HEIGHT, GRID_WIDTH), dtype=bool)

        active_a = a_mask & ~inhibit_mask

        # ── Step 3: Reproduction ──────────────────────────────────
        # Cells freed by inhibited-death this step are also valid targets.
        target_empty = empty_mask | (old == INHIBITED)
        if dead_mask is not None:
            # Cells freed by spontaneous mortality can be recolonised too.
            target_empty = target_empty | dead_mask

        col_a = self._reproduction_mask(active_a, target_empty, self.p_a)
        col_b = self._reproduction_mask(b_mask,   target_empty, self.p_b)

        # Cross-strain conflict: one random winner per contested cell
        both = col_a & col_b
        if np.any(both):
            rand_c = np.random.random((GRID_HEIGHT, GRID_WIDTH))
            a_wins = both & (rand_c < 0.5)
            b_wins = both & ~a_wins
            col_a  = (col_a & ~both) | a_wins
            col_b  = (col_b & ~both) | b_wins

        # ── Step 4: Write (only into cells still empty in new) ────
        new[col_a & (new == EMPTY)] = STRAIN_A
        new[col_b & (new == EMPTY)] = STRAIN_B

        self.grid = new
        self.generation += 1

        # ── History ───────────────────────────────────────────────
        self.history_a.append(        int(np.sum(self.grid == STRAIN_A)))
        self.history_b.append(        int(np.sum(self.grid == STRAIN_B)))
        self.history_inhibited.append(int(np.sum(self.grid == INHIBITED)))
        self.history_empty.append(    int(np.sum(self.grid == EMPTY)))

    # ----------------------------------------------------------
    #  Statistics
    # ----------------------------------------------------------
    def counts(self):
        return {
            'A':         int(np.sum(self.grid == STRAIN_A)),
            'B':         int(np.sum(self.grid == STRAIN_B)),
            'inhibited': int(np.sum(self.grid == INHIBITED)),
            'empty':     int(np.sum(self.grid == EMPTY)),
        }

    def is_extinct(self, strain):
        if strain == 'A': return int(np.sum(self.grid == STRAIN_A)) == 0
        if strain == 'B': return int(np.sum(self.grid == STRAIN_B)) == 0
        raise ValueError("strain must be 'A' or 'B'")

    def is_frozen(self, prev_grid):
        """True if grid is identical to prev_grid (no cell changed)."""
        return np.array_equal(prev_grid, self.grid)

    # ----------------------------------------------------------
    #  CSV logging
    # ----------------------------------------------------------
    def save_logs(self, run_id, filename="simulation_results.csv"):
        ha = list(self.history_a)
        hb = list(self.history_b)
        hi = list(self.history_inhibited)
        he = list(self.history_empty)
        n  = min(len(ha), len(hb), len(hi), len(he))
        if n == 0:
            return

        df = pd.DataFrame({
            'Run_ID':     [run_id] * n,
            'Generation': range(n),
            'Strain_A':   ha[:n],
            'Strain_B':   hb[:n],
            'Inhibited':  hi[:n],
            'Empty':      he[:n],
            'P_A':        [self.p_a]      * n,
            'P_B':        [self.p_b]      * n,
            'K':          [self.k]        * n,
            'Crowd_N_A':  [self.crowd_n_a] * n,
            'Crowd_P_A':  [self.crowd_p_a] * n,
            'Crowd_N_B':  [self.crowd_n_b] * n,
            'Crowd_P_B':  [self.crowd_p_b] * n,
        })
        header = not os.path.isfile(filename)
        df.to_csv(filename, mode='a', header=header, index=False)
        print(f"[Log] Run {run_id} ({n} generations) appended to '{filename}'")

        # Also write a compact per-run parameters table capturing the
        # values (esp. the "other factors" crowding parameters) exactly
        # as they were set at the moment this run/plot was recorded.
        self._save_params_table(run_id, n, ha[:n], hb[:n], hi[:n], he[:n])

    def _save_params_table(self, run_id, n, ha, hb, hi, he,
                           filename="simulation_parameters.csv"):
        total = GRID_HEIGHT * GRID_WIDTH
        crowd_a = f"{self.crowd_p_a:.2f} @ N>={self.crowd_n_a}" if self.crowd_p_a > 0 else "off"
        crowd_b = f"{self.crowd_p_b:.2f} @ N>={self.crowd_n_b}" if self.crowd_p_b > 0 else "off"
        row = pd.DataFrame([{
            'Run_ID':                 run_id,
            'Generations':            n,
            'P_A':                    self.p_a,
            'P_B':                    self.p_b,
            'K':                      self.k,
            'OtherFactor_N_A':        self.crowd_n_a,
            'OtherFactor_P_A':        self.crowd_p_a,
            'OtherFactor_N_B':        self.crowd_n_b,
            'OtherFactor_P_B':        self.crowd_p_b,
            'OtherFactor_A_summary':  crowd_a,
            'OtherFactor_B_summary':  crowd_b,
            'Final_A_pct':            round(ha[-1] / total * 100, 2),
            'Final_B_pct':            round(hb[-1] / total * 100, 2),
        }])
        header = not os.path.isfile(filename)
        row.to_csv(filename, mode='a', header=header, index=False)
        print(f"[Log] Run {run_id} parameters appended to '{filename}'")