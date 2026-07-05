import pygame
import numpy as np
import sys
import os
import math
import subprocess
from config import *
from simulation import Simulation


# ─────────────────────────────────────────────────────────────
#  Layout metrics  (compact so the whole window fits small screens)
# ─────────────────────────────────────────────────────────────
PANEL_W   = 300          # fixed panel width (pixels)
PAD       = 15           # horizontal padding inside panel
BTN_H     = 30           # button height
BTN_GAP   = 7            # gap between sibling buttons
GAP       = 5            # generic vertical gap
SEC_H     = 14           # plain section-header height


# ─────────────────────────────────────────────────────────────
#  Palette  ("lab console" theme — intentionally distinct)
# ─────────────────────────────────────────────────────────────
C_BG        = (  6,   8,  12)
C_PANEL     = ( 15,  17,  26)
C_PANEL_HI  = ( 21,  24,  36)
C_CARD      = ( 27,  31,  46)
C_TRACK     = ( 34,  39,  56)
C_BORDER    = ( 43,  49,  70)
C_BORDER_HV = ( 96, 108, 146)

C_TEXT      = (234, 238, 248)
C_DIM       = (140, 149, 176)
C_HINT      = ( 84,  92, 120)

C_ACCENT    = (122, 132, 255)   # indigo – global accent

# semantic
C_GREEN     = ( 76, 214, 138)
C_YELLOW    = (242, 197,  72)
C_DARK_YELLOW = (176, 138,  32)
C_RED       = (236,  86,  86)
C_PURPLE    = (188, 122, 244)

# zone accents (the three parameter groups)
C_REPRO     = ( 84, 214, 168)   # mint   – reproduction
C_VIRUS     = (140, 148, 255)   # violet – virus
C_FACTOR    = (255, 150,  74)   # orange – other factors

# strain colours (must match the simulation grid & graph)
C_A         = (200,  50,  50)
C_B         = ( 50, 100, 200)
C_INH       = (130, 130, 150)
C_EMPTY     = ( 48,  52,  66)
C_EMPTY_TXT = (150, 156, 174)


# ─────────────────────────────────────────────────────────────
#  Value formatters
# ─────────────────────────────────────────────────────────────
def _k_color(k):
    if k == 0:  return C_RED
    if k >= 9:  return C_DIM
    return C_VIRUS

def _k_note(k):
    if k == 0:  return "always awake", C_RED
    if k >= 9:  return "virus disabled", C_DIM
    return None, None

def _cn_label(n):
    return str(int(n))

def _cp_label(p):
    return f"{p:.2f}"


# ─────────────────────────────────────────────────────────────
#  Fonts  (new family — clearly different typography)
# ─────────────────────────────────────────────────────────────
def _sysfont(names, size, bold=False):
    for n in names:
        try:
            f = pygame.font.SysFont(n, size, bold=bold)
            if f: return f
        except Exception:
            pass
    return pygame.font.SysFont(None, size, bold=bold)

class Fonts:
    def __init__(self):
        pygame.font.init()
        # Bahnschrift / condensed technical stack — distinct from Segoe UI
        sans = ["Bahnschrift", "Franklin Gothic Medium", "Tahoma",
                "Verdana", "DejaVu Sans", "Arial"]
        mono = ["Cascadia Mono", "Consolas", "Lucida Console",
                "DejaVu Sans Mono", "Courier New"]
        self.h1     = _sysfont(sans, 20, bold=True)
        self.h2     = _sysfont(sans, 15, bold=True)
        self.badge  = _sysfont(sans, 11, bold=True)
        self.label  = _sysfont(sans, 12)
        self.labb   = _sysfont(sans, 12, bold=True)
        self.small  = _sysfont(sans, 10)
        self.hint   = _sysfont(sans, 9)
        self.mono   = _sysfont(mono, 11)
        self.monob  = _sysfont(mono, 11, bold=True)


# ─────────────────────────────────────────────────────────────
#  Primitive helpers
# ─────────────────────────────────────────────────────────────
def blit(surf, text, pos, font, color, align="left"):
    s  = font.render(text, True, color)
    x, y = pos
    if align == "right":  x -= s.get_width()
    if align == "center": x -= s.get_width() // 2
    surf.blit(s, (x, y))
    return s.get_width(), s.get_height()

def alpha_rect(surf, color, rect, alpha, r=6):
    if rect.width <= 0 or rect.height <= 0:
        return
    t = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
    pygame.draw.rect(t, (*color, alpha), t.get_rect(), border_radius=r)
    surf.blit(t, rect.topleft)

def _lum(c):
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]

def _mix(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c)


# ─────────────────────────────────────────────────────────────
#  Composite widgets  (new visual language)
# ─────────────────────────────────────────────────────────────
def _code_badge(surf, x, y, text, accent, fonts):
    """Small rounded code chip (e.g. P_A / K / N) drawn before a name."""
    w = fonts.badge.size(text)[0] + 10
    r = pygame.Rect(x, y, w, 15)
    alpha_rect(surf, accent, r, 55, r=4)
    pygame.draw.rect(surf, _mix(accent, 0.85), r, 1, border_radius=4)
    blit(surf, text, (r.centerx, r.y + 2), fonts.badge, accent, align="center")
    return w

def _value_chip(surf, right, y, text, color, fonts):
    """Rounded value chip aligned to `right`."""
    w = fonts.monob.size(text)[0] + 12
    r = pygame.Rect(right - w, y, w, 16)
    alpha_rect(surf, color, r, 34, r=8)
    pygame.draw.rect(surf, _mix(color, 0.85), r, 1, border_radius=8)
    blit(surf, text, (r.centerx, r.y + 2), fonts.monob, color, align="center")


def draw_status_banner(surf, rect, text, color, gen_text, fonts, tick):
    alpha_rect(surf, color, rect, 26, r=8)
    pygame.draw.rect(surf, _mix(color, 0.8), rect, 1, border_radius=8)
    pygame.draw.rect(surf, color, pygame.Rect(rect.x, rect.y, 6, rect.height),
                     border_radius=3)
    t = 0.5 + 0.5 * math.sin(tick * 0.12)
    pygame.draw.circle(surf, _mix(color, 0.45 + 0.55 * t),
                       (rect.x + 24, rect.centery), int(4 + 2 * t))
    blit(surf, text, (rect.x + 38, rect.centery - 7), fonts.labb, color)
    blit(surf, gen_text, (rect.right - 12, rect.centery - 6),
         fonts.mono, C_DIM, align="right")


def draw_section_header(surf, x, y, w, text, fonts, accent):
    pygame.draw.rect(surf, accent, pygame.Rect(x, y + 2, 7, 7), border_radius=2)
    tw, _ = blit(surf, text.upper(), (x + 13, y - 1), fonts.badge, accent)
    uy = y + 13
    pygame.draw.line(surf, _mix(accent, 0.4), (x + 13 + tw + 8, uy), (x + w, uy))


def draw_zone_card(surf, rect, accent, title, fonts, hdr_y):
    alpha_rect(surf, accent, rect, 13, r=12)
    pygame.draw.rect(surf, _mix(accent, 0.5), rect, 1, border_radius=12)
    pygame.draw.rect(surf, accent,
                     pygame.Rect(rect.x, rect.y + 8, 4, rect.height - 16),
                     border_radius=2)
    hx = rect.x + 13
    pygame.draw.rect(surf, accent, pygame.Rect(hx, hdr_y + 2, 7, 7), border_radius=2)
    tw, _ = blit(surf, title.upper(), (hx + 13, hdr_y - 1), fonts.badge, accent)
    uy = hdr_y + 13
    pygame.draw.line(surf, _mix(accent, 0.35),
                     (hx + 13 + tw + 8, uy), (rect.right - 13, uy))


def _slider_track(surf, rect, value, lo, hi, accent, disabled):
    denom = hi - lo
    ratio = max(0.0, min(1.0, (value - lo) / denom if denom else 0.0))
    cyc   = rect.centery
    pygame.draw.rect(surf, C_BORDER if disabled else C_TRACK,
                     pygame.Rect(rect.x, cyc - 3, rect.width, 6), border_radius=3)
    fw = int(rect.width * ratio)
    if not disabled and fw > 0:
        pygame.draw.rect(surf, accent,
                         pygame.Rect(rect.x, cyc - 3, fw, 6), border_radius=3)
    hx = rect.x + fw
    if disabled:
        pygame.draw.rect(surf, C_BORDER,
                         pygame.Rect(hx - 4, cyc - 7, 8, 14), border_radius=3)
    else:
        knob = pygame.Rect(hx - 5, cyc - 9, 10, 18)
        alpha_rect(surf, accent, knob.inflate(10, 6), 45, r=9)
        pygame.draw.rect(surf, accent, knob, border_radius=4)
        pygame.draw.rect(surf, C_TEXT,
                         pygame.Rect(hx - 1, cyc - 5, 2, 10), border_radius=1)


def draw_slider_bare(surf, rect, value, lo, hi, accent, disabled=False):
    _slider_track(surf, rect, value, lo, hi, accent, disabled)


def draw_slider(surf, rect, value, lo, hi, code, name, val_str,
                accent, fonts, disabled=False, note=None, note_color=None):
    """Slider with a code badge, a readable name, and a value chip.

    Optional `note` (e.g. 'always awake') is drawn under the track."""
    name_c = C_HINT if disabled else C_TEXT
    val_c  = C_HINT if disabled else accent
    ly = rect.y - 20
    bw = _code_badge(surf, rect.x, ly, code, C_HINT if disabled else accent, fonts)
    blit(surf, name, (rect.x + bw + 8, ly + 1), fonts.label, name_c)
    _value_chip(surf, rect.right, ly - 1, val_str, val_c, fonts)
    _slider_track(surf, rect, value, lo, hi, C_BORDER if disabled else accent, disabled)
    if note:
        blit(surf, note, (rect.x, rect.centery + 7), fonts.hint,
             note_color or C_HINT)


def draw_link_toggle(surf, rect, linked, fonts, hovered=False):
    """Filled pill toggle that shows the ACTION it performs:
       linked -> "SPLIT"   |   split -> "LINK"."""
    col  = C_GREEN if linked else C_DIM
    fill = _mix(col, 1.15 if hovered else 0.85)
    pygame.draw.rect(surf, fill, rect, border_radius=rect.height // 2)
    pygame.draw.rect(surf, _mix(col, 1.35), rect, 1, border_radius=rect.height // 2)
    txt = "SPLIT" if linked else "LINK"
    tc  = (14, 16, 24) if _lum(fill) > 140 else (255, 255, 255)
    blit(surf, txt, (rect.centerx, rect.centery - 6), fonts.hint, tc, align="center")


def draw_crowd_row(surf, fonts, code, name, linked, link_rect, hover_link,
                   sl_full, sl_a, sl_b, val_a, val_b, lo, hi, fmt,
                   accent, disabled=False):
    F     = fonts
    ly    = link_rect.y
    bw    = _code_badge(surf, sl_full.x, ly, code, C_HINT if disabled else accent, F)
    blit(surf, name, (sl_full.x + bw + 8, ly + 1), F.small,
         C_HINT if disabled else C_TEXT)
    draw_link_toggle(surf, link_rect, linked, F, hover_link)

    if linked:
        c = C_HINT if disabled else accent
        _value_chip(surf, link_rect.x - 8, ly, fmt(val_a), c, F)
        draw_slider_bare(surf, sl_full, val_a, lo, hi,
                         C_BORDER if disabled else accent, disabled)
    else:
        ca = C_HINT if disabled else C_A
        cb = C_HINT if disabled else C_B
        bx = link_rect.x - 8
        wB, _ = blit(surf, f"B {fmt(val_b)}", (bx, ly + 1), F.hint, cb, align="right")
        blit(surf, f"A {fmt(val_a)}", (bx - wB - 8, ly + 1), F.hint, ca, align="right")
        draw_slider_bare(surf, sl_a, val_a, lo, hi, ca, disabled)
        draw_slider_bare(surf, sl_b, val_b, lo, hi, cb, disabled)


def draw_button(surf, rect, text, fonts,
                hovered=False, color=None, disabled=False, icon=None):
    base = color or C_ACCENT
    if disabled:
        pygame.draw.rect(surf, C_CARD, rect, border_radius=8)
        pygame.draw.rect(surf, C_BORDER, rect, 1, border_radius=8)
        tc = C_HINT
    else:
        fill = _mix(base, 1.15 if hovered else 0.95)
        pygame.draw.rect(surf, fill, rect, border_radius=8)
        alpha_rect(surf, (255, 255, 255),
                   pygame.Rect(rect.x + 2, rect.y + 2, rect.width - 4, rect.height // 2 - 1),
                   28 if hovered else 15, r=6)
        pygame.draw.rect(surf, _mix(base, 1.4), rect, 1, border_radius=8)
        pygame.draw.line(surf, _mix(base, 0.55),
                         (rect.x + 6, rect.bottom - 2), (rect.right - 6, rect.bottom - 2))
        tc = (14, 16, 24) if _lum(fill) > 150 else (255, 255, 255)
    label = f"{icon} {text}" if icon else text
    blit(surf, label, (rect.centerx, rect.centery - 8), fonts.labb, tc, align="center")


def draw_speed(surf, r_minus, r_label, r_plus, fps_val, fonts,
               hov_minus, hov_plus):
    """Unified segmented [ − | value | + ] control."""
    outer = r_minus.union(r_plus)
    alpha_rect(surf, C_PANEL_HI, outer, 255, r=9)
    pygame.draw.rect(surf, C_BORDER, outer, 1, border_radius=9)
    for r, sym, hov in [(r_minus, "-", hov_minus), (r_plus, "+", hov_plus)]:
        if hov:
            alpha_rect(surf, C_ACCENT, r.inflate(-4, -4), 55, r=7)
        blit(surf, sym, (r.centerx, r.centery - 9),
             fonts.h2, C_TEXT if hov else C_DIM, align="center")
    pygame.draw.line(surf, C_BORDER, (r_label.x, outer.y + 5), (r_label.x, outer.bottom - 5))
    pygame.draw.line(surf, C_BORDER, (r_label.right, outer.y + 5), (r_label.right, outer.bottom - 5))
    vw, _ = blit(surf, f"{fps_val}", (r_label.centerx - 9, r_label.centery - 8),
                 fonts.h2, C_ACCENT, align="center")
    blit(surf, "FPS", (r_label.centerx + 11, r_label.centery - 4),
         fonts.hint, C_DIM, align="center")


def draw_graph(surf, sim, rect, fonts):
    alpha_rect(surf, C_PANEL_HI, rect, 235, r=9)
    pygame.draw.rect(surf, C_BORDER, rect, 1, border_radius=9)
    total  = GRID_WIDTH * GRID_HEIGHT
    hist_a = list(sim.history_a)[-rect.width:]
    hist_b = list(sim.history_b)[-rect.width:]

    for pct in (25, 50, 75):
        gy = rect.bottom - int(pct / 100 * rect.height)
        pygame.draw.line(surf, _mix(C_BORDER, 0.8), (rect.x, gy), (rect.right, gy))
        blit(surf, f"{pct}%", (rect.x + 4, gy - 9), fonts.hint, C_HINT)

    if len(hist_a) >= 2:
        def to_y(v):
            return rect.bottom - max(1, int(v / total * rect.height))
        for series, col in [(hist_a, C_A), (hist_b, C_B)]:
            pts = [(rect.x + i, to_y(series[i])) for i in range(len(series))]
            pygame.draw.lines(surf, col, False, pts, 2)
        n = len(hist_a)
        pygame.draw.circle(surf, C_A, (rect.x + n - 1, to_y(hist_a[-1])), 3)
        pygame.draw.circle(surf, C_B, (rect.x + n - 1, to_y(hist_b[-1])), 3)
        for val, col in [(hist_a[-1], C_A), (hist_b[-1], C_B)]:
            ly = max(rect.y + 7, min(rect.bottom - 7, to_y(val)))
            blit(surf, f"{val/total*100:.0f}%",
                 (rect.right - 4, ly - 6), fonts.hint, col, align="right")


def draw_pop_overlay(surf, sim, dst, fonts):
    """Population stats overlaid on the top-left of the simulation area."""
    total = GRID_WIDTH * GRID_HEIGHT
    c     = sim.counts()
    rows  = [("Strain A",  c['A'],         C_A),
             ("Strain B",  c['B'],         C_B),
             ("Inhibited", c['inhibited'], C_INH),
             ("Empty",     c['empty'],     C_EMPTY_TXT)]

    w   = 208
    pad = 12
    hdr = 22
    rh  = 26
    h   = hdr + len(rows) * rh + 8
    ox  = dst.x + 14
    oy  = dst.y + 14
    if w > dst.width - 24:            # tiny grid area – skip overlay
        return
    panel = pygame.Rect(ox, oy, w, h)

    alpha_rect(surf, (8, 10, 16), panel, 190, r=11)
    pygame.draw.rect(surf, C_BORDER, panel, 1, border_radius=11)
    pygame.draw.rect(surf, C_ACCENT, pygame.Rect(ox, oy + 8, 4, h - 16), border_radius=2)

    blit(surf, "POPULATION", (ox + pad, oy + 7), fonts.badge, C_ACCENT)
    blit(surf, f"gen {sim.generation:,}", (ox + w - pad, oy + 7),
         fonts.mono, C_DIM, align="right")

    ry = oy + hdr + 2
    bw = w - pad * 2
    for lbl, cnt, col in rows:
        blit(surf, lbl, (ox + pad, ry), fonts.small, col)
        blit(surf, f"{cnt:,}  ·  {cnt/total*100:4.1f}%",
             (ox + w - pad, ry), fonts.monob, col, align="right")
        pygame.draw.rect(surf, C_TRACK,
                         pygame.Rect(ox + pad, ry + 15, bw, 3), border_radius=1)
        fw = int(bw * cnt / total)
        if fw > 0:
            pygame.draw.rect(surf, _mix(col, 0.85),
                             pygame.Rect(ox + pad, ry + 15, fw, 3), border_radius=1)
        ry += rh


def control_overlay_rects(dst):
    """2×2 button grid anchored to the bottom-right of the grid area."""
    bw, bh, g = 120, 30, 8
    tw = bw * 2 + g
    th = bh * 2 + g
    ox = dst.right - tw - 14
    oy = dst.bottom - th - 14
    return (pygame.Rect(ox,          oy,          bw, bh),   # pause
            pygame.Rect(ox + bw + g, oy,          bw, bh),   # reset
            pygame.Rect(ox,          oy + bh + g, bw, bh),   # record
            pygame.Rect(ox + bw + g, oy + bh + g, bw, bh))   # plot


def draw_control_overlay(surf, rects, paused, recording, has_csv, hover, fonts):
    """Control buttons overlaid on the bottom-right of the simulation area."""
    r_pause, r_reset, r_record, r_plot = rects
    u    = r_pause.union(r_plot)
    back = pygame.Rect(u.x - 12, u.y - 25, u.width + 24, u.height + 37)
    alpha_rect(surf, (8, 10, 16), back, 190, r=12)
    pygame.draw.rect(surf, C_BORDER, back, 1, border_radius=12)
    pygame.draw.rect(surf, C_ACCENT,
                     pygame.Rect(back.x, back.y + 8, 4, back.height - 16), border_radius=2)
    blit(surf, "CONTROLS", (back.x + 14, back.y + 7), fonts.badge, C_ACCENT)

    draw_button(surf, r_pause, "Resume" if paused else "Pause", fonts,
                hovered=(hover == "pause"),
                color=C_GREEN if paused else C_YELLOW, disabled=recording)
    draw_button(surf, r_reset, "Reset", fonts,
                hovered=(hover == "reset"), color=C_ACCENT, disabled=recording)
    draw_button(surf, r_record, "Stop" if recording else "Record", fonts,
                hovered=(hover == "record"), color=C_RED)
    plot_dis = (not has_csv) or recording
    draw_button(surf, r_plot, "Plot Record", fonts,
                hovered=(hover == "plot") and not plot_dis,
                color=C_DARK_YELLOW, disabled=plot_dis)


_SPEED_STEPS = [5, 10, 15, 20, 30, 45, 60]


# ─────────────────────────────────────────────────────────────
#  Control panel
# ─────────────────────────────────────────────────────────────
class ControlPanel:
    def __init__(self, panel_x, screen_h, fonts):
        self.panel_x  = panel_x
        self.screen_h = screen_h
        self.fonts    = fonts
        self._build_layout()

    def _build_layout(self):
        px = self.panel_x
        x  = px + PAD
        sw = PANEL_W - PAD * 2
        cx = px + PANEL_W // 2

        CARD_X = px + 8
        CARD_W = PANEL_W - 16
        IN_X   = CARD_X + 13
        IN_W   = CARD_W - 26

        HDR    = 16
        PAD_T  = 6
        PAD_B  = 8

        cy = 8

        # Title
        self.title_pos = (cx, cy);  cy += 22
        cy += 2

        # Status banner
        self.pill_rect = pygame.Rect(x, cy, sw, 26);  cy += 26 + GAP

        # ── Zone 1: Reproduction Parameters  (P_A, P_B) ────────
        top = cy;  cy += PAD_T
        self.repro_hdr_y = cy;  cy += HDR
        self.slider_pa = pygame.Rect(IN_X, cy + 16, IN_W, 10);  cy += 38
        self.slider_pb = pygame.Rect(IN_X, cy + 16, IN_W, 10);  cy += 26
        cy += PAD_B
        self.repro_card = pygame.Rect(CARD_X, top, CARD_W, cy - top)
        cy += GAP

        # ── Zone 2: Virus Parameters  (K, with note line) ──────
        top = cy;  cy += PAD_T
        self.virus_hdr_y = cy;  cy += HDR
        self.slider_k = pygame.Rect(IN_X, cy + 16, IN_W, 10);  cy += 16 + 10 + 14
        cy += PAD_B
        self.virus_card = pygame.Rect(CARD_X, top, CARD_W, cy - top)
        cy += GAP

        # ── Zone 3: Other Factors Parameters  (crowd N, P) ─────
        LINK_W = 44; LINK_H = 16
        half   = (IN_W - 10) // 2
        top = cy;  cy += PAD_T
        self.factor_hdr_y = cy;  cy += HDR
        self.factor_sub_y = cy;  cy += 12

        ty = cy
        self.crowd_thr_link = pygame.Rect(IN_X + IN_W - LINK_W, ty, LINK_W, LINK_H)
        self.slider_thr     = pygame.Rect(IN_X,               ty + 18, IN_W, 10)
        self.slider_thr_a   = pygame.Rect(IN_X,               ty + 18, half, 10)
        self.slider_thr_b   = pygame.Rect(IN_X + IN_W - half, ty + 18, half, 10)
        cy = ty + 40

        py = cy
        self.crowd_prob_link = pygame.Rect(IN_X + IN_W - LINK_W, py, LINK_W, LINK_H)
        self.slider_prob     = pygame.Rect(IN_X,               py + 18, IN_W, 10)
        self.slider_prob_a   = pygame.Rect(IN_X,               py + 18, half, 10)
        self.slider_prob_b   = pygame.Rect(IN_X + IN_W - half, py + 18, half, 10)
        cy = py + 28
        cy += PAD_B
        self.factor_card = pygame.Rect(CARD_X, top, CARD_W, cy - top)
        cy += GAP

        # ── Speed ──────────────────────────────────────────────
        self.spd_hdr_y = cy;  cy += SEC_H
        bsm = (sw - BTN_GAP * 2) // 3
        self.btn_minus = pygame.Rect(x,                       cy, bsm, BTN_H)
        self.lbl_fps   = pygame.Rect(x + bsm + BTN_GAP,       cy, bsm, BTN_H)
        self.btn_plus  = pygame.Rect(x + (bsm + BTN_GAP) * 2, cy, bsm, BTN_H)
        cy += BTN_H + GAP

        # Control buttons live as an overlay on the grid (bottom-right);
        # their rects are assigned each frame in run(). Placeholders here.
        self.btn_pause  = pygame.Rect(0, 0, 0, 0)
        self.btn_reset  = pygame.Rect(0, 0, 0, 0)
        self.btn_record = pygame.Rect(0, 0, 0, 0)
        self.btn_plot   = pygame.Rect(0, 0, 0, 0)

        # ── Graph (only if there's room) + feedback + hints ────
        HINTS_H = 15
        MSG_H   = 14
        gtop = cy
        avail = self.screen_h - gtop - HINTS_H - MSG_H - GAP * 3 - 6
        if avail >= 80:
            self.show_graph  = True
            self.graph_hdr_y = gtop
            gy = gtop + SEC_H
            legend_h = 16
            graph_h  = max(60, self.screen_h - gy - legend_h - MSG_H - HINTS_H - GAP * 3 - 4)
            self.graph_rect = pygame.Rect(px + 8, gy, PANEL_W - 16, graph_h)
            self.legend_y   = gy + graph_h + GAP
        else:
            self.show_graph = False

        self.msg_y   = self.screen_h - HINTS_H - MSG_H
        self.hints_y = self.screen_h - HINTS_H + 1

    # ----------------------------------------------------------
    def draw(self, surf, sim, paused, p_a, p_b, k,
             cn_a, cp_a, cn_b, cp_b, link_thr, link_prob,
             hover_btn, frozen, recording, has_csv, last_plot_msg,
             tick, fps_val):
        F   = self.fonts
        px  = self.panel_x
        x   = px + PAD
        sw  = PANEL_W - PAD * 2
        cx  = px + PANEL_W // 2

        pygame.draw.rect(surf, C_PANEL, pygame.Rect(px, 0, PANEL_W, self.screen_h))
        pygame.draw.rect(surf, C_ACCENT, pygame.Rect(px, 0, PANEL_W, 3))
        pygame.draw.line(surf, C_BORDER, (px, 0), (px, self.screen_h), 1)

        blit(surf, "KILL THE WINNER", self.title_pos, F.h1, C_TEXT, align="center")
        uw = 138
        uy = self.title_pos[1] + 22
        pygame.draw.line(surf, C_ACCENT, (cx - uw // 2, uy), (cx + uw // 2, uy), 2)

        if recording:  pl, pc = "RECORDING", C_RED
        elif frozen:   pl, pc = "FROZEN",    C_PURPLE
        elif paused:   pl, pc = "PAUSED",    C_YELLOW
        else:          pl, pc = "RUNNING",   C_GREEN
        draw_status_banner(surf, self.pill_rect, pl, pc,
                           f"gen {sim.generation:,}", F, tick)

        dis = recording

        # ── Zone 1: Reproduction Parameters ────────────────────
        draw_zone_card(surf, self.repro_card, C_REPRO,
                       "Reproduction Parameters", F, self.repro_hdr_y)
        draw_slider(surf, self.slider_pa, p_a, 0.0, 1.0,
                    "P_A", "reproduce · strain A", f"{p_a:.2f}",
                    C_A, F, disabled=dis)
        draw_slider(surf, self.slider_pb, p_b, 0.0, 1.0,
                    "P_B", "reproduce · strain B", f"{p_b:.2f}",
                    C_B, F, disabled=dis)

        # ── Zone 2: Virus Parameters ───────────────────────────
        draw_zone_card(surf, self.virus_card, C_VIRUS,
                       "Virus Parameters", F, self.virus_hdr_y)
        note, ncol = _k_note(k)
        draw_slider(surf, self.slider_k, k, 0, 9,
                    "K", "virus awakening threshold", str(int(k)),
                    _k_color(k), F, disabled=dis, note=note, note_color=ncol)

        # ── Zone 3: Other Factors Parameters ───────────────────
        draw_zone_card(surf, self.factor_card, C_FACTOR,
                       "Other Factors Parameters", F, self.factor_hdr_y)
        blit(surf, "density-dependent mortality (anti-freeze)",
             (self.factor_card.x + 13, self.factor_sub_y), F.hint, C_HINT)
        draw_crowd_row(surf, F, "N", "crowd threshold", link_thr,
                       self.crowd_thr_link, (hover_btn == "thr_link"),
                       self.slider_thr, self.slider_thr_a, self.slider_thr_b,
                       cn_a, cn_b, 0, 8, _cn_label, C_FACTOR, disabled=dis)
        draw_crowd_row(surf, F, "P", "death chance", link_prob,
                       self.crowd_prob_link, (hover_btn == "prob_link"),
                       self.slider_prob, self.slider_prob_a, self.slider_prob_b,
                       cp_a, cp_b, 0.0, CROWD_P_MAX, _cp_label, C_FACTOR, disabled=dis)

        # ── Speed ──────────────────────────────────────────────
        draw_section_header(surf, x, self.spd_hdr_y, sw, "Speed", F, C_DIM)
        draw_speed(surf, self.btn_minus, self.lbl_fps, self.btn_plus,
                   fps_val, F, hover_btn == "minus", hover_btn == "plus")

        # (Control buttons are drawn as an overlay on the grid, see run().)

        # ── Graph + legend (space permitting) ──────────────────
        if self.show_graph:
            draw_section_header(surf, x, self.graph_hdr_y, sw,
                                "Population History", F, C_DIM)
            draw_graph(surf, sim, self.graph_rect, F)
            legend = [(C_A, "A fast"), (C_B, "B slow"),
                      (C_INH, "Inhibited"), (C_EMPTY, "Empty")]
            col_w = sw // 4
            for i, (col, lbl) in enumerate(legend):
                lx = x + i * col_w
                pygame.draw.rect(surf, col, pygame.Rect(lx, self.legend_y + 2, 9, 9), border_radius=2)
                blit(surf, lbl, (lx + 13, self.legend_y), F.hint, C_DIM)

        if last_plot_msg:
            blit(surf, last_plot_msg, (x, self.msg_y), F.small, C_GREEN)

        blit(surf, "SPACE pause   R reset   F rec   F11 full   +/- speed",
             (cx, self.hints_y), F.hint, C_HINT, align="center")


# ─────────────────────────────────────────────────────────────
#  Grid rendering
# ─────────────────────────────────────────────────────────────
_CELL_COLORS = {
    EMPTY:     COLOR_EMPTY,
    STRAIN_A:  COLOR_STRAIN_A,
    STRAIN_B:  COLOR_STRAIN_B,
    INHIBITED: COLOR_INHIBITED,
}

def grid_to_surface(grid):
    h, w = grid.shape
    rgb  = np.zeros((h, w, 3), dtype=np.uint8)
    for state, color in _CELL_COLORS.items():
        rgb[grid == state] = color
    return pygame.surfarray.make_surface(rgb.transpose(1, 0, 2))


CSV_FILE = "simulation_results.csv"

def _open_plot_thread(run_id=None):
    try:
        arg = "last" if run_id is None else str(run_id)
        if getattr(sys, "frozen", False):
            # Packaged exe: re-invoke ourselves in plotter mode.
            subprocess.Popen([sys.executable, "--plot", arg])
        else:
            subprocess.Popen([sys.executable, "plotter.py", arg])
    except Exception as e:
        print(f"[Plotter] Error: {e}")


def _grid_dst_rect(screen_w, screen_h):
    """Return the pygame.Rect where the grid should be blitted (scaled)."""
    grid_area_w = screen_w - PANEL_W
    grid_area_h = screen_h
    grid_ratio  = GRID_WIDTH / GRID_HEIGHT
    area_ratio  = grid_area_w / grid_area_h
    if area_ratio >= grid_ratio:
        h = grid_area_h
        w = int(h * grid_ratio)
    else:
        w = grid_area_w
        h = int(w / grid_ratio)
    left = (grid_area_w - w) // 2
    top  = (grid_area_h - h) // 2
    return pygame.Rect(left, top, w, h)


def run():
    # Center the window and clamp it strictly inside the visible desktop
    # so it can never spill past the screen edges (title bar + taskbar).
    os.environ.setdefault("SDL_VIDEO_CENTERED", "1")
    pygame.init()
    pygame.display.set_caption("Kill the Winner – Cellular Automaton")

    info    = pygame.display.Info()
    avail_w = info.current_w
    avail_h = info.current_h
    MARGIN_W, MARGIN_H = 24, 84      # window chrome + taskbar allowance

    DESIRED_W = GRID_WIDTH * CELL_SIZE + PANEL_W
    DESIRED_H = 820
    NATIVE_W  = min(DESIRED_W, avail_w - MARGIN_W)
    NATIVE_H  = min(DESIRED_H, avail_h - MARGIN_H)

    is_fs    = False
    screen   = pygame.display.set_mode((NATIVE_W, NATIVE_H), pygame.RESIZABLE)
    sw, sh   = NATIVE_W, NATIVE_H

    clock    = pygame.time.Clock()
    fonts    = Fonts()

    GRID_PX  = GRID_WIDTH * CELL_SIZE
    raw_grid = pygame.Surface((GRID_PX, GRID_PX))

    sim   = Simulation()
    panel = ControlPanel(sw - PANEL_W, sh, fonts)

    paused         = True
    running        = True
    frozen         = False
    recording      = False
    current_run_id = 1
    run_logged     = False   # guard: current run already written to CSV?
    last_plot_msg  = ""
    tick           = 0
    speed_idx      = _SPEED_STEPS.index(FPS) if FPS in _SPEED_STEPS else 4
    cur_fps        = _SPEED_STEPS[speed_idx]

    p_a = float(DEFAULT_P_A)
    p_b = float(DEFAULT_P_B)
    k   = int(DEFAULT_K)
    cn_a = int(DEFAULT_CROWD_N_A);  cp_a = float(DEFAULT_CROWD_P_A)
    cn_b = int(DEFAULT_CROWD_N_B);  cp_b = float(DEFAULT_CROWD_P_B)
    link_thr  = False   # split by default (A / B set independently)
    link_prob = False   # split by default (A / B set independently)

    dragging = None

    def refresh_raw():
        gs = grid_to_surface(sim.grid)
        pygame.transform.scale(gs, (GRID_PX, GRID_PX), raw_grid)

    def rebuild_panel():
        nonlocal panel
        panel = ControlPanel(sw - PANEL_W, sh, fonts)

    refresh_raw()

    # ── Action helpers ────────────────────────────────────────
    def do_reset():
        nonlocal frozen, paused, current_run_id, last_plot_msg, run_logged
        if sim.generation > 0 and not run_logged:
            sim.save_logs(current_run_id)
            last_plot_msg = f"Saved run #{current_run_id}"
            current_run_id += 1
        sim.reset(p_a=p_a, p_b=p_b, k=k,
                  crowd_n_a=cn_a, crowd_p_a=cp_a, crowd_n_b=cn_b, crowd_p_b=cp_b)
        run_logged = False
        frozen = False; paused = True
        refresh_raw()

    def start_recording():
        nonlocal frozen, paused, recording, current_run_id, last_plot_msg, run_logged
        if os.path.isfile(CSV_FILE):
            os.remove(CSV_FILE)
        current_run_id = 1
        sim.reset(p_a=p_a, p_b=p_b, k=k,
                  crowd_n_a=cn_a, crowd_p_a=cp_a, crowd_n_b=cn_b, crowd_p_b=cp_b)
        run_logged = False
        frozen = False; paused = False; recording = True
        last_plot_msg = "Recording…  (F or Stop to finish)"
        refresh_raw()

    def stop_recording():
        # Stop + save only. Plotting is an explicit action via 'Plot Record'
        # so a run is never plotted twice.
        nonlocal paused, recording, current_run_id, last_plot_msg, run_logged
        paused = True; recording = False
        if sim.generation > 0 and not run_logged:
            sim.save_logs(current_run_id)
            last_plot_msg = f"Saved run #{current_run_id}. Click Plot Record to view."
            current_run_id += 1
            run_logged = True
        elif sim.generation == 0:
            last_plot_msg = "Nothing to record (0 generations)."

    def plot_last():
        nonlocal last_plot_msg
        if not os.path.isfile(CSV_FILE): return
        last_plot_msg = "Opening plot…"
        _open_plot_thread(run_id=None)

    def speed_up():
        nonlocal speed_idx, cur_fps
        if speed_idx < len(_SPEED_STEPS) - 1:
            speed_idx += 1; cur_fps = _SPEED_STEPS[speed_idx]

    def speed_dn():
        nonlocal speed_idx, cur_fps
        if speed_idx > 0:
            speed_idx -= 1; cur_fps = _SPEED_STEPS[speed_idx]

    def toggle_fs():
        nonlocal screen, is_fs, sw, sh
        is_fs = not is_fs
        if is_fs:
            screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            screen = pygame.display.set_mode((NATIVE_W, NATIVE_H), pygame.RESIZABLE)
        sw, sh = screen.get_size()
        rebuild_panel()

    # ── Event loop ────────────────────────────────────────────
    while running:
        tick += 1
        mx, my = pygame.mouse.get_pos()
        has_csv = os.path.isfile(CSV_FILE)

        # Grid rect + control-button overlay rects for this frame.
        dst = _grid_dst_rect(sw, sh)
        (panel.btn_pause, panel.btn_reset,
         panel.btn_record, panel.btn_plot) = control_overlay_rects(dst)

        hover_btn = None
        if panel.btn_pause.collidepoint(mx, my):  hover_btn = "pause"
        if panel.btn_reset.collidepoint(mx, my):  hover_btn = "reset"
        if panel.btn_record.collidepoint(mx, my): hover_btn = "record"
        if panel.btn_plot.collidepoint(mx, my):   hover_btn = "plot"
        if panel.btn_minus.collidepoint(mx, my):  hover_btn = "minus"
        if panel.btn_plus.collidepoint(mx, my):   hover_btn = "plus"
        if panel.crowd_thr_link.collidepoint(mx, my):  hover_btn = "thr_link"
        if panel.crowd_prob_link.collidepoint(mx, my): hover_btn = "prob_link"

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.VIDEORESIZE and not is_fs:
                sw, sh = event.w, event.h
                screen = pygame.display.set_mode((sw, sh), pygame.RESIZABLE)
                rebuild_panel()

            elif event.type == pygame.KEYDOWN:
                if   event.key == pygame.K_SPACE:
                    if not recording: paused = not paused
                elif event.key == pygame.K_r:
                    if not recording: do_reset()
                elif event.key == pygame.K_f:
                    if not recording: start_recording()
                    else:             stop_recording()
                elif event.key == pygame.K_F11:
                    toggle_fs()
                elif event.key in (pygame.K_PLUS, pygame.K_EQUALS, pygame.K_KP_PLUS):
                    speed_up()
                elif event.key in (pygame.K_MINUS, pygame.K_KP_MINUS):
                    speed_dn()

            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if   panel.btn_pause.collidepoint(mx, my):
                    if not recording: paused = not paused
                elif panel.btn_reset.collidepoint(mx, my):
                    if not recording: do_reset()
                elif panel.btn_record.collidepoint(mx, my):
                    if not recording: start_recording()
                    else:             stop_recording()
                elif panel.btn_plot.collidepoint(mx, my):
                    if has_csv and not recording: plot_last()
                elif panel.btn_minus.collidepoint(mx, my):
                    speed_dn()
                elif panel.btn_plus.collidepoint(mx, my):
                    speed_up()
                elif panel.crowd_thr_link.collidepoint(mx, my):
                    if not recording:
                        link_thr = not link_thr
                        if link_thr: cn_b = cn_a   # lock B to A on linking
                elif panel.crowd_prob_link.collidepoint(mx, my):
                    if not recording:
                        link_prob = not link_prob
                        if link_prob: cp_b = cp_a

                if not recording:
                    if   panel.slider_pa.inflate(0, 24).collidepoint(mx, my): dragging = 'pa'
                    elif panel.slider_pb.inflate(0, 24).collidepoint(mx, my): dragging = 'pb'
                    elif panel.slider_k.inflate(0, 24).collidepoint(mx, my):  dragging = 'k'
                    elif link_thr and panel.slider_thr.inflate(0, 24).collidepoint(mx, my):
                        dragging = 'thr'
                    elif (not link_thr) and panel.slider_thr_a.inflate(0, 24).collidepoint(mx, my):
                        dragging = 'thr_a'
                    elif (not link_thr) and panel.slider_thr_b.inflate(0, 24).collidepoint(mx, my):
                        dragging = 'thr_b'
                    elif link_prob and panel.slider_prob.inflate(0, 24).collidepoint(mx, my):
                        dragging = 'prob'
                    elif (not link_prob) and panel.slider_prob_a.inflate(0, 24).collidepoint(mx, my):
                        dragging = 'prob_a'
                    elif (not link_prob) and panel.slider_prob_b.inflate(0, 24).collidepoint(mx, my):
                        dragging = 'prob_b'

            elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                dragging = None

            elif event.type == pygame.MOUSEMOTION:
                if dragging and not recording:
                    sl_map = {
                        'pa': (panel.slider_pa, 0.0, 1.0),
                        'pb': (panel.slider_pb, 0.0, 1.0),
                        'k' : (panel.slider_k,  0.0, 9.0),
                        'thr':    (panel.slider_thr,    0.0, 8.0),
                        'thr_a':  (panel.slider_thr_a,  0.0, 8.0),
                        'thr_b':  (panel.slider_thr_b,  0.0, 8.0),
                        'prob':   (panel.slider_prob,   0.0, CROWD_P_MAX),
                        'prob_a': (panel.slider_prob_a, 0.0, CROWD_P_MAX),
                        'prob_b': (panel.slider_prob_b, 0.0, CROWD_P_MAX),
                    }
                    sl, lo, hi = sl_map[dragging]
                    ratio = max(0.0, min(1.0, (mx - sl.x) / sl.width))
                    val   = lo + ratio * (hi - lo)
                    if   dragging == 'pa': p_a = round(val, 2)
                    elif dragging == 'pb': p_b = round(val, 2)
                    elif dragging == 'k':  k   = int(round(val))
                    elif dragging == 'thr':    cn_a = cn_b = int(round(val))
                    elif dragging == 'thr_a':  cn_a = int(round(val))
                    elif dragging == 'thr_b':  cn_b = int(round(val))
                    elif dragging == 'prob':   cp_a = cp_b = round(val, 2)
                    elif dragging == 'prob_a': cp_a = round(val, 2)
                    elif dragging == 'prob_b': cp_b = round(val, 2)

        # Live slider → sim sync
        if not recording:
            sim.p_a      = p_a
            sim.p_b      = p_b
            sim.k        = k
            sim.crowd_n_a = cn_a; sim.crowd_p_a = cp_a
            sim.crowd_n_b = cn_b; sim.crowd_p_b = cp_b

        # Simulation step
        if not paused and not frozen:
            prev   = sim.grid.copy()
            sim.step()
            frozen = sim.is_frozen(prev)
            run_logged = False          # new unsaved data this run
            refresh_raw()
            if frozen and recording:
                stop_recording()

        screen.fill(C_BG)

        # Recompute after any resize this frame (rebuild_panel resets the
        # overlay button rects to placeholders), so drawing stays valid.
        dst = _grid_dst_rect(sw, sh)
        (panel.btn_pause, panel.btn_reset,
         panel.btn_record, panel.btn_plot) = control_overlay_rects(dst)

        scaled = pygame.transform.scale(raw_grid, (dst.width, dst.height))
        screen.blit(scaled, dst.topleft)

        draw_pop_overlay(screen, sim, dst, fonts)
        draw_control_overlay(screen,
                             (panel.btn_pause, panel.btn_reset,
                              panel.btn_record, panel.btn_plot),
                             paused, recording, has_csv, hover_btn, fonts)

        panel.draw(screen, sim, paused, p_a, p_b, k,
                   cn_a, cp_a, cn_b, cp_b, link_thr, link_prob,
                   hover_btn, frozen, recording, has_csv,
                   last_plot_msg, tick, cur_fps)

        pygame.display.flip()
        clock.tick(cur_fps)

    if sim.generation > 0 and not run_logged:
        sim.save_logs(current_run_id)
    pygame.quit()
    sys.exit()
