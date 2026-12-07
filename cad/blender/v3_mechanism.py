"""MONO v3 - springs, catch, wire, card retention and rise time. Plain Python, no bpy.

Units: N, mm, s and MPa, except inside rise_time, which integrates in SI.
Every function takes the Layout (L) and the Params (p) it is judged against.
"""
import math
from dataclasses import dataclass

G_MUSIC_WIRE = 79000.0      # MPa, shear modulus
E_PETG = 2000.0             # MPa
GRAVITY = 9.81              # m/s2
PIVOT_R = 1.2               # mm, radius of the Ø2.4 pivot pin
PIVOT_LOAD = 1.1            # N, wire and return-spring load on the pivot, besides the pin force


@dataclass(frozen=True)
class Spring:
    d: float
    od: float
    n_coils: int
    k: float
    free_len: float
    ti: float

    @property
    def sut_mpa(self):
        return 2211.0 * self.d ** -0.145

    def force(self, length):
        return self.ti + self.k * (length - self.free_len)

    def shear_mpa(self, force):
        D = self.od - self.d
        C = D / self.d
        wahl = (4 * C - 1) / (4 * C - 4) + 0.615 / C
        return 8 * force * D * wahl / (math.pi * self.d ** 3)


def spring(L, p):
    """One of the two extension springs, its coil count rounded to hit the home and top targets."""
    D = p.spring_od - p.spring_d
    per_coil = G_MUSIC_WIRE * p.spring_d ** 4 / (8 * D ** 3)
    k_target = (p.pair_home - p.pair_top) / (2 * L.travel)
    n = round(per_coil / k_target)
    return Spring(p.spring_d, p.spring_od, n, per_coil / n, (n + 1) * p.spring_d + 2 * p.spring_hook, p.spring_ti)


def spring_length(L, state, notch=1):
    home = L.hooks[notch] - L.ear_home[1]
    return home if state == "home" else home - L.travel


def pair_force(L, p, state, notch=1):
    return 2 * spring(L, p).force(spring_length(L, state, notch))


def stack_weight(p, n_cards):
    return GRAVITY * (p.m_carriage + n_cards * p.m_card) / 1000.0


def catch_force(L, p, n_cards=6):
    """Load on the ledge with the wallet upside down: springs plus the stack's weight."""
    return pair_force(L, p, "home") + stack_weight(p, n_cards)


def pin_release_force(L, p, n_cards=6):
    th = math.radians(p.undercut_deg)
    return catch_force(L, p, n_cards) * (math.sin(th) + p.mu * math.cos(th))


def long_arm(L):
    return L.pin.x_lock - L.x_wire


def wire_force_needed(L, p):
    f = pin_release_force(L, p)
    return f / p.lever_ratio + p.return_n + p.mu * (f + PIVOT_LOAD) * PIVOT_R / long_arm(L)


def wire_strain(L, p, full_swing=False):
    stroke = p.pin_travel if full_swing else p.engage + p.rel_clr
    return stroke * p.lever_ratio / L.wire_len


def return_spring_force(L, p):
    """The return spring's own pull, hooked to the long arm at ret_post.x."""
    return p.return_n * long_arm(L) / (L.pin.x_lock - L.ret_post[0])


def nub_stiffness(L, p):
    h = L.pocket_d - 0.1 - p.nub_slot
    return 3 * E_PETG * (h * p.rail ** 3 / 12) / p.nub_len ** 3


def nub_friction(L, p):
    return 2 * p.mu * nub_stiffness(L, p) * p.nub_interference


def damping(L, p):
    """N s/m for both ears: grease sheared in the ears' running gaps."""
    area_mm2 = p.ear_l * (L.pocket_d - 2 * p.fit) + 2 * p.ear_l * (p.channel - 2 * p.fit)
    return 2 * p.grease_pa_s * area_mm2 * 1e-6 / (p.fit * 1e-3)


def rise_time(L, p, n_cards, dt=1e-5):
    """Seconds from release to the top stop, upright, integrating m a = 2F - m g - friction - c v."""
    s = spring(L, p)
    home = spring_length(L, "home")
    m = (p.m_carriage + n_cards * p.m_card) / 1000.0
    weight = GRAVITY * m
    friction = nub_friction(L, p) if n_cards else 0.0
    c = damping(L, p)
    x = v = t = 0.0
    while x < L.travel * 1e-3:
        net = 2 * s.force(home - x * 1e3) - weight - friction - c * v
        if net <= 0 and v <= 0:
            return math.inf
        v += net / m * dt
        x += v * dt
        t += dt
    return t


def lever_root_stress(L, p, wire_n=3.0):
    return wire_n * long_arm(L) / (p.lever_t * p.lever_root ** 2 / 6)
