"""Fight choreography engine — anatomically proportional combat poses, kinetic-chain strikes,
multi-phase biomechanical hit reactions (whiplash, gut compression, stagger, guard absorption,
hat inertia jolt, cumulative cheek scuff), hit-stop timing, reach-targeted non-clipping footwork,
strike arcs, noir wet-mist impact bursts, boot-skid splashes, and camera micro-shake."""
from dataclasses import dataclass
import math
import cairo
from engine11 import *
import engine3

def _fk(x, g, d, pose, s, hip_sep=0.0):
    return fk3(x, g, d, sanitize_pose(pose), s)

# ------------------------------------------------------------------ combat pose catalog
COMBAT_POSES = {
    # Balanced orthodox boxing / brawler stance (staggered base, tucked chin, rear & lead fists protecting jaw)
    'guard': dict(
        torso=0.14, neck=0.14,
        ua_n=0.22, la_n=2.08,
        ua_f=0.66, la_f=1.64,
        th_n=-0.28, sh_n=-0.24, ft_n=0.22,
        th_f=0.36, sh_f=-0.38, ft_f=-0.04,
    ),
    # Lead jab (far hand snaps straight out while near rear hand stays glued to jaw)
    'jab_windup': dict(
        torso=0.10, neck=0.12,
        ua_n=0.18, la_n=2.14,
        ua_f=0.46, la_f=1.90,
        th_n=-0.30, sh_n=-0.26, ft_n=0.26,
        th_f=0.40, sh_f=-0.44, ft_f=-0.04,
    ),
    'jab': dict(
        torso=0.22, neck=-0.06,
        ua_n=0.18, la_n=2.16,
        ua_f=1.34, la_f=0.08,
        th_n=-0.38, sh_n=-0.18, ft_n=0.34,
        th_f=0.46, sh_f=-0.46, ft_f=-0.02,
    ),
    # Rear power cross (near hand coils with bent elbow -> drives straight through with rear-heel pivot)
    'cross_windup': dict(
        torso=0.06, neck=0.10,
        ua_n=-0.30, la_n=1.96,
        ua_f=0.72, la_f=1.52,
        th_n=-0.34, sh_n=-0.28, ft_n=0.28,
        th_f=0.38, sh_f=-0.42, ft_f=-0.04,
    ),
    'cross': dict(
        torso=0.30, neck=-0.14,
        ua_n=1.28, la_n=0.06,
        ua_f=0.34, la_f=2.06,
        th_n=-0.46, sh_n=-0.16, ft_n=0.52,
        th_f=0.52, sh_f=-0.54, ft_f=-0.02,
    ),
    # Level-change body cross (knees drop, torso angles forward, near fist drives into solar plexus)
    'body_cross': dict(
        torso=0.42, neck=-0.24,
        ua_n=0.94, la_n=0.08,
        ua_f=0.28, la_f=2.02,
        th_n=-0.42, sh_n=-0.42, ft_n=0.48,
        th_f=0.68, sh_f=-0.80, ft_f=-0.04,
    ),
    # Compact bent-elbow power hook
    'hook_windup': dict(
        torso=0.04, neck=0.10,
        ua_n=-0.38, la_n=1.78,
        ua_f=0.60, la_f=1.66,
        th_n=-0.34, sh_n=-0.30, ft_n=0.28,
        th_f=0.36, sh_f=-0.42, ft_f=-0.04,
    ),
    'hook': dict(
        torso=0.26, neck=-0.08,
        ua_n=1.08, la_n=0.62,
        ua_f=0.24, la_f=2.12,
        th_n=-0.38, sh_n=-0.22, ft_n=0.44,
        th_f=0.48, sh_f=-0.50, ft_f=-0.02,
    ),
    # Rising uppercut (drop level first -> explode upward)
    'uppercut_windup': dict(
        torso=0.36, neck=-0.18,
        ua_n=-0.10, la_n=1.18,
        ua_f=0.52, la_f=1.84,
        th_n=-0.32, sh_n=-0.54, ft_n=0.32,
        th_f=0.66, sh_f=-0.82, ft_f=-0.04,
    ),
    'uppercut': dict(
        torso=-0.04, neck=0.10,
        ua_n=1.16, la_n=1.06,
        ua_f=0.22, la_f=2.10,
        th_n=-0.32, sh_n=-0.14, ft_n=0.44,
        th_f=0.32, sh_f=-0.24, ft_f=-0.02,
    ),
    # Front push kick / teep (3-phase: chamber knee high -> snap extend with torso counterbalance)
    'kick_chamber': dict(
        torso=-0.08, neck=0.12,
        ua_n=0.26, la_n=1.96,
        ua_f=0.58, la_f=1.68,
        th_n=1.42, sh_n=-1.62, ft_n=0.32,
        th_f=-0.06, sh_f=-0.16, ft_f=0.0,
    ),
    'kick_front': dict(
        torso=-0.22, neck=0.20,
        ua_n=-0.20, la_n=1.45,
        ua_f=0.52, la_f=1.84,
        th_n=1.40, sh_n=-0.12, ft_n=-0.38,
        th_f=-0.14, sh_f=-0.16, ft_f=0.0,
    ),
    # Defensive guards & force-absorption frames
    'block_high': dict(
        torso=-0.06, neck=0.22,
        ua_n=0.72, la_n=1.86,
        ua_f=0.82, la_f=1.78,
        th_n=-0.38, sh_n=-0.28, ft_n=0.26,
        th_f=0.34, sh_f=-0.42, ft_f=-0.04,
    ),
    'block_high_absorb': dict(
        torso=-0.16, neck=0.28,
        ua_n=0.56, la_n=2.04,
        ua_f=0.66, la_f=1.96,
        th_n=-0.44, sh_n=-0.38, ft_n=0.22,
        th_f=0.38, sh_f=-0.36, ft_f=-0.08,
    ),
    'block_body': dict(
        torso=0.20, neck=0.14,
        ua_n=0.18, la_n=1.84,
        ua_f=0.32, la_f=1.76,
        th_n=-0.36, sh_n=-0.30, ft_n=0.24,
        th_f=0.40, sh_f=-0.48, ft_f=-0.04,
    ),
    'block_body_absorb': dict(
        torso=0.08, neck=0.22,
        ua_n=0.06, la_n=1.96,
        ua_f=0.22, la_f=1.90,
        th_n=-0.46, sh_n=-0.42, ft_n=0.20,
        th_f=0.44, sh_f=-0.36, ft_f=-0.14,
    ),
    # Evasive footwork
    'slip_low': dict(
        torso=0.38, neck=-0.22,
        ua_n=0.18, la_n=2.04,
        ua_f=0.42, la_f=1.82,
        th_n=-0.38, sh_n=-0.68, ft_n=0.28,
        th_f=0.64, sh_f=-0.94, ft_f=-0.04,
    ),
    'lean_back': dict(
        torso=-0.32, neck=0.18,
        ua_n=-0.18, la_n=1.94,
        ua_f=0.52, la_f=1.56,
        th_n=-0.42, sh_n=-0.48, ft_n=0.22,
        th_f=0.42, sh_f=-0.24, ft_f=-0.10,
    ),
    # Multi-phase biomechanical impact reactions (Phase 1: localized shock -> Phase 2: full-body follow-through)
    'hit_head_shock': dict(
        torso=-0.14, neck=-0.58,
        ua_n=0.26, la_n=1.84,
        ua_f=0.62, la_f=1.42,
        th_n=-0.36, sh_n=-0.30, ft_n=0.22,
        th_f=0.34, sh_f=-0.34, ft_f=-0.12,
    ),
    'hit_head': dict(
        torso=-0.34, neck=-0.48,
        ua_n=0.38, la_n=1.08,
        ua_f=0.72, la_f=0.88,
        th_n=-0.50, sh_n=-0.48, ft_n=0.18,
        th_f=0.36, sh_f=-0.18, ft_f=-0.28,
    ),
    'hit_body_crush': dict(
        torso=0.40, neck=-0.12,
        ua_n=0.22, la_n=1.58,
        ua_f=0.34, la_f=1.50,
        th_n=-0.38, sh_n=-0.64, ft_n=0.26,
        th_f=0.54, sh_f=-0.86, ft_f=-0.04,
    ),
    'hit_body': dict(
        torso=0.38, neck=0.32,
        ua_n=0.12, la_n=1.70,
        ua_f=0.24, la_f=1.62,
        th_n=-0.32, sh_n=-0.56, ft_n=0.24,
        th_f=0.48, sh_f=-0.72, ft_f=-0.04,
    ),
    'stagger_jolt': dict(
        torso=-0.30, neck=-0.58,
        ua_n=-0.05, la_n=1.12,
        ua_f=0.86, la_f=0.92,
        th_n=-0.44, sh_n=-0.42, ft_n=0.20,
        th_f=0.40, sh_f=-0.20, ft_f=-0.26,
    ),
    'stagger': dict(
        torso=-0.24, neck=0.18,
        ua_n=-0.38, la_n=0.84,
        ua_f=0.84, la_f=0.68,
        th_n=-0.60, sh_n=-0.66, ft_n=0.16,
        th_f=0.54, sh_f=-0.24, ft_f=-0.22,
    ),
}
POSES.update(COMBAT_POSES)

# Move specification: (windup_pose, strike_pose, striking_joint, pivot_joint)
MOVE_SPECS = {
    'jab':        ('jab_windup',      'jab',        'hand_f', 'elb_f'),
    'cross':      ('cross_windup',    'cross',      'hand_n', 'elb_n'),
    'body_cross': ('cross_windup',    'body_cross', 'hand_n', 'elb_n'),
    'hook':       ('hook_windup',     'hook',       'hand_n', 'elb_n'),
    'uppercut':   ('uppercut_windup', 'uppercut',   'hand_n', 'elb_n'),
    'kick_front': ('kick_chamber',    'kick_front', 'ank_n',  'knee_n'),
}

# Anatomically calibrated hip-to-hip striking range (px at scale 1.0) so fist/foot lands cleanly without clipping or whiffing
MOVE_REACH = {
    'jab':        228.0,
    'cross':      220.0,
    'body_cross': 252.0,
    'hook':       202.0,
    'uppercut':   188.0,
    'kick_front': 302.0,
}


# our characters have a short neck and a big head: aim head punches a little higher so the fist meets the jaw, not the collar
COMBAT_POSES['jab']['ua_f'] = 1.58; COMBAT_POSES['jab']['la_f'] = 0.12
COMBAT_POSES['cross']['ua_n'] = 1.52; COMBAT_POSES['cross']['la_n'] = 0.10
# recalibrate reach for engine7 body proportions: same fist-to-target margin as the original tuning
_REACH_MARGIN = dict(jab=18.1, cross=-5.5, body_cross=6.2, hook=-7.8, uppercut=52.9, kick_front=37.4)
for _mv, (_w, _p, _j, _pv) in MOVE_SPECS.items():
    _J = fk3(0, 990, 1, sanitize_pose(COMBAT_POSES[_p]), 1.0)
    MOVE_REACH[_mv] = (_J[_j][0] - _J['hip'][0]) + _REACH_MARGIN[_mv] + 30.0   # our heads are larger: stop the fist at the face, not inside it

# Multi-phase shock pose mapping for realistic kinetic wave propagation on received strikes
_SHOCK_PHASE = {
    'hit_head':   'hit_head_shock',
    'hit_body':   'hit_body_crush',
    'stagger':    'stagger_jolt',
    'block_high': 'block_high_absorb',
    'block_body': 'block_body_absorb',
}

_HIT_DEFENSES = frozenset(('hit_head', 'hit_body', 'stagger'))
_HEAD_HIT_DEFENSES = frozenset(('hit_head', 'stagger'))
_BLOCK_DEFENSES = frozenset(('block_high', 'block_body'))
_DODGE_DEFENSES = frozenset(('slip_low', 'lean_back'))

# ------------------------------------------------------------------ combat idle breathing & bob
def combat_idle(pose, t, seed=0.0, k=1.0):
    """Subtle athletic guard rhythm (knee bounce, breathing, active fists) so fighters stay alive between beats."""
    p = dict(pose)
    real = getattr(engine3, 'REALISM', 1.0)
    if k <= 1e-4:
        return p
    bob = math.sin(t * 4.4 + seed) * 0.5 + 0.5
    sway = math.sin(t * 1.9 + seed * 1.7)
    p['torso'] = p.get('torso', 0.0) + (0.016 * sway + 0.010 * (bob - 0.5)) * k * max(0.35, real)
    p['neck'] = p.get('neck', 0.0) - 0.012 * sway * k * max(0.35, real)
    p['th_f'] = p.get('th_f', 0.0) + 0.024 * bob * k
    p['sh_f'] = p.get('sh_f', 0.0) - 0.045 * bob * k
    p['th_n'] = p.get('th_n', 0.0) - 0.016 * bob * k
    p['sh_n'] = p.get('sh_n', 0.0) - 0.032 * bob * k
    for idx, side in enumerate(('n', 'f')):
        w = math.sin(t * 4.4 + seed + idx * 0.9)
        p['ua_' + side] = p.get('ua_' + side, 0.0) + 0.022 * w * k
        p['la_' + side] = p.get('la_' + side, 0.0) - 0.018 * w * k
    return sanitize_pose(p) if real > 0.05 else p

# ------------------------------------------------------------------ choreography data structures
@dataclass
class Beat:
    """Single synchronized fight exchange beat with anatomically calibrated striking reach."""
    t0: float          # wind-up start (s)
    t_hit: float       # exact peak strike / impact moment (s)
    t1: float          # recovery back to guard (s)
    attacker: str      # 'a' or 'b'
    move: str          # key in MOVE_SPECS
    defense: str       # key in COMBAT_POSES (block / dodge / hit reaction)
    step_in: float = 36.0     # attacker forward lunge momentum (px)
    knockback: float = 0.0    # defender backward knockback (px)
    hitstop: float = None     # micro-freeze duration at t_hit (auto by defense if None)
    target_gap: float = None  # exact hip-to-hip striking range at t_hit (auto from MOVE_REACH if None)
    min_gap: float = None     # hard non-clipping hip gap floor (auto from target_gap if None)

    def __post_init__(self):
        if self.target_gap is None:
            self.target_gap = MOVE_REACH.get(self.move, 215.0)
        if self.min_gap is None:
            self.min_gap = max(170.0, self.target_gap - 12.0)
        if self.hitstop is None:
            if self.defense in _HIT_DEFENSES:
                self.hitstop = 0.048
            elif self.defense in _BLOCK_DEFENSES:
                self.hitstop = 0.028
            else:
                self.hitstop = 0.0

    @property
    def impact_kind(self):
        if self.defense in _HIT_DEFENSES:
            return 'hit'
        if self.defense in _BLOCK_DEFENSES:
            return 'block'
        return None


class FightChoreographer:
    """Evaluates synchronized two-fighter poses, multi-phase hit reactions, reach-targeted proportional
    footwork, hit-stop, hat inertia jolt, cumulative scuffing, strike arcs, impact FX, and camera shake."""

    def __init__(self, beats, x_a0=780.0, x_b0=1040.0, dir_a=1, dir_b=-1,
                 min_gap=180.0, drift_fn=None):
        self.beats = sorted(beats, key=lambda b: b.t0)
        self.x_a0 = float(x_a0)
        self.x_b0 = float(x_b0)
        self.dir_a = 1 if dir_a >= 0 else -1
        self.dir_b = 1 if dir_b >= 0 else -1
        self.min_gap = float(min_gap)
        self.drift_fn = drift_fn

    def _hitstop_time(self, t):
        """Apply crisp micro-freeze right at clean impact moments so strikes carry physical weight."""
        for b in self.beats:
            if b.hitstop > 0.0 and b.t_hit <= t <= b.t_hit + b.hitstop:
                return b.t_hit + (t - b.t_hit) * 0.12
        return t

    def _raw_positions(self, t):
        """Reach-targeted footwork: fighters circle cleanly at guard distance, step into exact
        anatomical striking range at t_hit, and recoil organically on knockback without drifting out of range."""
        xa, xb = self.x_a0, self.x_b0
        if self.drift_fn is not None:
            da, db = self.drift_fn(t)
            xa += da
            xb += db
        active_gap = self.min_gap

        for b in self.beats:
            if t < b.t0:
                break
            atk_dir = self.dir_a if b.attacker == 'a' else self.dir_b
            def_dir = self.dir_b if b.attacker == 'a' else self.dir_a
            cur_gap = abs(xb - xa)
            need_close = cur_gap - b.target_gap
            u_in = clamp((t - b.t0) / max(1e-4, b.t_hit - b.t0))
            step_delta = need_close * ease_io(u_in)
            if b.attacker == 'a':
                xa += atk_dir * step_delta
            else:
                xb += atk_dir * step_delta

            if t >= b.t_hit:
                kb_dur = max(0.24, (b.t1 - b.t_hit) * 0.78)
                u_kb = clamp((t - b.t_hit) / kb_dur)
                if b.knockback != 0.0:
                    disp = -def_dir * b.knockback * ease_out(u_kb)
                    if b.attacker == 'a':
                        xb += disp
                    else:
                        xa += disp
                else:
                    recoil = -atk_dir * 18.0 * ease_io(u_kb)
                    if b.attacker == 'a':
                        xa += recoil
                    else:
                        xb += recoil

            if b.t0 <= t <= b.t1:
                active_gap = min(active_gap, b.min_gap)

        xa += math.sin(t * 2.1 + 0.3) * 3.5
        xb += math.sin(t * 2.1 + 2.4) * 3.5

        sep = separate_positions({'a': xa, 'b': xb}, min_gap=active_gap)
        return sep['a'], sep['b']

    def _fighter_pose_for_beat(self, b, role, te):
        """Return (pose, hands, expr, arc_strength, striking_joint, pivot_joint) for fighter in beat b at effective time te."""
        wind_name, strike_name, joint, pivot = MOVE_SPECS[b.move]
        t_wind = lerp(b.t0, b.t_hit, 0.44)
        t_hold = min(b.t1, b.t_hit + max(0.06, b.hitstop + 0.035))
        if role == 'attacker':
            if te < t_wind:
                u = clamp((te - b.t0) / max(1e-4, t_wind - b.t0))
                pose = kinetic_blend('guard', wind_name, u, style='natural')
                return pose, ('fist', 'fist'), 'grim', 0.0, joint, pivot
            elif te < b.t_hit:
                u = clamp((te - t_wind) / max(1e-4, b.t_hit - t_wind))
                pose = kinetic_blend(wind_name, strike_name, u, style='strike')
                arc_s = math.sin(math.pi * clamp((u - 0.15) / 0.85))
                return pose, ('fist', 'fist'), 'angry', arc_s, joint, pivot
            elif te < t_hold:
                pose = P(strike_name)
                return pose, ('fist', 'fist'), 'angry', 0.25, joint, pivot
            else:
                u = clamp((te - t_hold) / max(1e-4, b.t1 - t_hold))
                pose = kinetic_blend(strike_name, 'guard', u, style='natural')
                return pose, ('fist', 'fist'), 'grim', 0.0, joint, pivot
        else:
            is_hit = b.defense in _HIT_DEFENSES
            is_block = b.defense in _BLOCK_DEFENSES
            shock_pose = _SHOCK_PHASE.get(b.defense, b.defense)
            if is_hit:
                # 3-phase biomechanical impact wave:
                # Phase 1 (t_hit .. +0.075s): localized whiplash / gut crush BEFORE limbs catch up
                # Phase 2 (+0.075s .. +0.29s): full-body recoil / stumble follow-through
                # Phase 3 (+0.29s .. t1): heavy gritty recovery back to guard
                t_s0 = b.t_hit - 0.008
                t_s1 = b.t_hit + 0.075
                t_r1 = b.t_hit + 0.29
                if te < t_s0:
                    return P('guard'), ('fist', 'fist'), 'grim', 0.0, None, None
                elif te < t_s1:
                    u = clamp((te - t_s0) / max(1e-4, t_s1 - t_s0))
                    pose = kinetic_blend('guard', shock_pose, u, style='recoil')
                    hands = ('open', 'open') if b.defense == 'stagger' else ('fist', 'open')
                    return pose, hands, 'hit', 0.0, None, None
                elif te < t_r1:
                    u = clamp((te - t_s1) / max(1e-4, t_r1 - t_s1))
                    pose = kinetic_blend(shock_pose, b.defense, u, style='recoil')
                    hands = ('open', 'open') if b.defense in ('stagger', 'hit_head') else ('fist', 'fist')
                    expr = 'dazed' if b.defense in _HEAD_HIT_DEFENSES else 'wince'
                    return pose, hands, expr, 0.0, None, None
                else:
                    u = clamp((te - t_r1) / max(1e-4, b.t1 - t_r1))
                    pose = kinetic_blend(b.defense, 'guard', u, style='natural')
                    expr = 'wince' if u < 0.35 else 'worried'
                    return pose, ('fist', 'fist'), expr, 0.0, None, None
            elif is_block:
                # Guard raises BEFORE t_hit, compresses on impact absorption, then resets
                t_up0 = b.t_hit - 0.18
                t_abs1 = b.t_hit + 0.14
                if te < t_up0:
                    return P('guard'), ('fist', 'fist'), 'grim', 0.0, None, None
                elif te < b.t_hit:
                    u = clamp((te - t_up0) / max(1e-4, b.t_hit - t_up0))
                    pose = kinetic_blend('guard', b.defense, u, style='dodge')
                    return pose, ('fist', 'open'), 'grim', 0.0, None, None
                elif te < t_abs1:
                    u = clamp((te - b.t_hit) / max(1e-4, t_abs1 - b.t_hit))
                    pose = kinetic_blend(b.defense, shock_pose, math.sin(math.pi * clamp(u * 0.85)), style='recoil')
                    return pose, ('fist', 'open'), 'wince', 0.0, None, None
                else:
                    u = clamp((te - t_abs1) / max(1e-4, b.t1 - t_abs1))
                    pose = kinetic_blend(shock_pose, 'guard', u, style='natural')
                    return pose, ('fist', 'fist'), 'grim', 0.0, None, None
            else:
                # Clean evasive dodge (slip_low / lean_back)
                t_react0 = b.t_hit - 0.16
                t_peak = b.t_hit + 0.05
                t_rec0 = b.t_hit + 0.16
                if te < t_react0:
                    return P('guard'), ('fist', 'fist'), 'grim', 0.0, None, None
                elif te < t_peak:
                    u = clamp((te - t_react0) / max(1e-4, t_peak - t_react0))
                    pose = kinetic_blend('guard', b.defense, u, style='dodge')
                    return pose, ('fist', 'fist'), 'grim', 0.0, None, None
                elif te < t_rec0:
                    return P(b.defense), ('fist', 'fist'), 'grim', 0.0, None, None
                else:
                    u = clamp((te - t_rec0) / max(1e-4, b.t1 - t_rec0))
                    pose = kinetic_blend(b.defense, 'guard', u, style='natural')
                    return pose, ('fist', 'fist'), 'grim', 0.0, None, None

    def evaluate(self, t):
        """Evaluate full two-fighter combat state at timestamp t."""
        te = self._hitstop_time(t)
        xa, xb = self._raw_positions(te)

        # Spring sway from horizontal footwork acceleration
        dt_s = 1.0 / 30.0
        xap, xbp = self._raw_positions(te - dt_s)
        xan, xbn = self._raw_positions(te + dt_s)
        sway_a = clamp(-(xan - 2 * xa + xap) * 0.045 - (xa - xap) * 0.018, -1.1, 1.1)
        sway_b = clamp(-(xbn - 2 * xb + xbp) * 0.045 - (xb - xbp) * 0.018, -1.1, 1.1)

        state = {
            'a': dict(x=xa, d=self.dir_a, pose=combat_idle(P('guard'), te, 0.4, k=1.0),
                      hands=('fist', 'fist'), expr='grim', sway=sway_a, hat_jolt=0.0, bruise=0.0, arc=None),
            'b': dict(x=xb, d=self.dir_b, pose=combat_idle(P('guard'), te, 2.1, k=1.0),
                      hands=('fist', 'fist'), expr='grim', sway=sway_b, hat_jolt=0.0, bruise=0.0, arc=None),
            'impacts': [],
            'skids': [],
            'shake': (0.0, 0.0),
        }

        head_hits = {'a': 0, 'b': 0}

        for b in self.beats:
            atk = b.attacker
            dfn = 'b' if atk == 'a' else 'a'
            atk_dir = self.dir_a if atk == 'a' else self.dir_b

            # Cumulative cheek scuffing after absorbing clean head hits
            if b.defense in _HEAD_HIT_DEFENSES and t >= b.t_hit:
                head_hits[dfn] += 1

            if b.t0 <= te <= b.t1:
                pa, ha, ea, arc_s, joint, pivot = self._fighter_pose_for_beat(b, 'attacker', te)
                pd, hd, ed, _, _, _ = self._fighter_pose_for_beat(b, 'defender', te)
                edge_k = 0.22
                state[atk]['pose'] = combat_idle(pa, te, 0.4 if atk == 'a' else 2.1, k=edge_k)
                state[atk]['hands'] = ha
                state[atk]['expr'] = ea
                if arc_s > 0.12:
                    pa_prev, _, _, _, _, _ = self._fighter_pose_for_beat(b, 'attacker', max(b.t0, te - 1.0 / 24.0))
                    state[atk]['arc'] = dict(prev_pose=pa_prev, joint=joint, pivot=pivot, strength=arc_s)
                # Suppress idle bob during shock/recoil so hit snap stays crisp
                def_idle_k = 0.0 if (b.defense in _HIT_DEFENSES and te >= b.t_hit - 0.01) else edge_k
                state[dfn]['pose'] = combat_idle(pd, te, 0.4 if dfn == 'a' else 2.1, k=def_idle_k)
                state[dfn]['hands'] = hd
                state[dfn]['expr'] = ed

            # Secondary impact physics: hat inertia jolt, coat/scarf whip impulse, wet-pavement boot skid, impact FX & shake
            kind = b.impact_kind
            if kind is not None:
                age = t - b.t_hit
                if 0.0 <= age <= 0.45:
                    # Hat inertia jolt on head blows (and subtle shiver on heavy body blows)
                    if b.defense in _HEAD_HIT_DEFENSES:
                        jolt = math.sin(min(1.0, age / 0.075) * math.pi * 0.5) * math.exp(-max(0.0, age - 0.04) * 5.8)
                        state[dfn]['hat_jolt'] = max(state[dfn]['hat_jolt'], jolt * 1.15)
                    elif b.defense == 'hit_body':
                        jolt = math.sin(min(1.0, age / 0.08) * math.pi * 0.5) * math.exp(-max(0.0, age - 0.04) * 7.5)
                        state[dfn]['hat_jolt'] = max(state[dfn]['hat_jolt'], jolt * 0.35)
                    # Coat & scarf whip impulse on defender
                    whip = (1.15 if kind == 'hit' else 0.48) * math.exp(-age * 6.5)
                    state[dfn]['sway'] = clamp(state[dfn]['sway'] - whip, -1.45, 1.45)

                if 0.0 <= age <= 0.28 and b.knockback >= 30.0:
                    state['skids'].append(dict(defender=dfn, d=atk_dir, age=age, strength=clamp(b.knockback / 65.0, 0.4, 1.2)))

                if 0.0 <= age <= 0.24:
                    _, _, joint, _ = MOVE_SPECS[b.move]
                    state['impacts'].append(dict(
                        attacker=atk, joint=joint, d=atk_dir, age=age, kind=kind,
                    ))
                if 0.0 <= age <= 0.22:
                    amp = (11.5 if kind == 'hit' else 4.8) * math.exp(-age * 15.0)
                    sx = state['shake'][0] + math.sin(age * 118.0 + b.t_hit * 13.0) * amp
                    sy = state['shake'][1] + math.cos(age * 94.0 + b.t_hit * 7.0) * amp * 0.65
                    state['shake'] = (sx, sy)

        for k_ in ('a', 'b'):
            state[k_]['bruise'] = clamp(head_hits[k_] * 0.55, 0.0, 0.90)

        return state

# ------------------------------------------------------------------ combat visual FX
def strike_arc(c, p_prev, p_cur, pivot, s=1.0, strength=1.0):
    """Tasteful noir motion-smear arc tracing a fast punch or kick from p_prev to p_cur."""
    if strength <= 0.08:
        return
    dx, dy = p_cur[0] - p_prev[0], p_cur[1] - p_prev[1]
    dist = math.hypot(dx, dy)
    if dist < 8.0 * s:
        return
    mx, my = (p_prev[0] + p_cur[0]) * 0.5, (p_prev[1] + p_cur[1]) * 0.5
    ox, oy = mx - pivot[0], my - pivot[1]
    ol = math.hypot(ox, oy) or 1.0
    bow = min(dist * 0.18, 22.0 * s)
    cx, cy = mx + (ox / ol) * bow, my + (oy / ol) * bow

    c.save()
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    a = clamp(strength, 0.0, 1.0)
    c.move_to(*p_prev)
    c.curve_to(cx, cy, lerp(cx, p_cur[0], 0.5), lerp(cy, p_cur[1], 0.5), *p_cur)
    c.set_source_rgba(0.92, 0.94, 0.98, 0.26 * a)
    c.set_line_width(13.0 * s * a)
    c.stroke()
    c.move_to(lerp(p_prev[0], cx, 0.25), lerp(p_prev[1], cy, 0.25))
    c.curve_to(cx, cy, lerp(cx, p_cur[0], 0.55), lerp(cy, p_cur[1], 0.55), *p_cur)
    c.set_source_rgba(1.0, 0.96, 0.88, 0.48 * a)
    c.set_line_width(2.8 * s * a)
    c.stroke()
    c.restore()

def impact_fx(c, pt, d, s=1.0, age=0.0, kind='hit'):
    """Grounded noir impact burst: tight contact flash, directional wet-rain/sweat mist cone,
    ballistic droplets flying along strike momentum, and crisp shock ticks."""
    if age < 0.0 or age > 0.24:
        return
    u = clamp(age / 0.24)
    fade = (1.0 - u) ** 1.35
    x, y = pt
    is_hit = (kind == 'hit')
    base_ang = 0.0 if d > 0 else math.pi
    c.save()
    c.set_line_cap(cairo.LINE_CAP_ROUND)

    # Tight grounded contact compression flash (first ~0.08s)
    if age < 0.085:
        f_k = 1.0 - age / 0.085
        rad = (28.0 if is_hit else 20.0) * s * (0.65 + 0.50 * (1.0 - f_k))
        g = cairo.RadialGradient(x, y, 1.0, x, y, rad)
        if is_hit:
            g.add_color_stop_rgba(0.0, 1.0, 0.96, 0.86, 0.72 * f_k)
            g.add_color_stop_rgba(0.55, 0.96, 0.76, 0.46, 0.28 * f_k)
            g.add_color_stop_rgba(1.0, 0.96, 0.72, 0.35, 0.0)
        else:
            g.add_color_stop_rgba(0.0, 0.88, 0.94, 1.0, 0.52 * f_k)
            g.add_color_stop_rgba(1.0, 0.68, 0.78, 0.92, 0.0)
        c.arc(x, y, rad, 0, math.tau)
        c.set_source(g)
        c.fill()

    # Directional wet mist puff (rain/sweat aerosol knocked off coat or jaw)
    mist_x = x + d * (18.0 + 42.0 * ease_out(u)) * s
    mist_y = y - 6.0 * s * u
    mist_r = (18.0 + 34.0 * ease_out(u)) * s
    mg = cairo.RadialGradient(mist_x, mist_y, 2.0, mist_x, mist_y, mist_r)
    mg.add_color_stop_rgba(0.0, 0.86, 0.90, 0.96, (0.28 if is_hit else 0.20) * fade)
    mg.add_color_stop_rgba(1.0, 0.82, 0.88, 0.95, 0.0)
    c.arc(mist_x, mist_y, mist_r, 0, math.tau)
    c.set_source(mg)
    c.fill()

    # Directional shock arcs (only on strike exit hemisphere so it reads as real force transfer)
    n_rays = 5 if is_hit else 4
    for i in range(n_rays):
        ang = base_ang + (-0.68 + 1.36 * i / max(1, n_rays - 1))
        r0 = (10.0 + 18.0 * u) * s
        r1 = r0 + (22.0 if is_hit else 13.0) * s * (0.35 + 0.65 * fade)
        c.move_to(x + math.cos(ang) * r0, y + math.sin(ang) * r0)
        c.line_to(x + math.cos(ang) * r1, y + math.sin(ang) * r1)
        c.set_source_rgba(0.98, 0.94, 0.86, (0.65 if is_hit else 0.45) * fade)
        c.set_line_width(max(1.0, (2.2 if is_hit else 1.6) * s * fade))
        c.stroke()

    # Ballistic rain/sweat spray streaks flying forward along the strike vector with gravity
    n_drops = 11 if is_hit else 6
    for i in range(n_drops):
        spread = -0.62 + (1.24 * i / max(1, n_drops - 1))
        ang = base_ang + spread
        spd = ((115.0 if is_hit else 72.0) + (i % 4) * 36.0) * s
        px = x + math.cos(ang) * spd * u
        py = y + math.sin(ang) * spd * u + 78.0 * s * (u * u)
        vx = math.cos(ang) * spd * 0.025
        vy = (math.sin(ang) * spd + 156.0 * s * u) * 0.025
        c.move_to(px - vx, py - vy)
        c.line_to(px, py)
        c.set_source_rgba(0.88, 0.92, 0.98, (0.72 if is_hit else 0.48) * fade)
        c.set_line_width(max(1.0, (2.2 if is_hit else 1.5) * s * (0.4 + 0.6 * fade)))
        c.stroke()
    c.restore()

def skid_splash(c, ank_pt, d, s=1.0, age=0.0, strength=1.0):
    """Wet cobblestone boot-skid splash when a fighter is knocked back across the alley."""
    if age < 0.0 or age > 0.28:
        return
    u = clamp(age / 0.28)
    fade = (1.0 - u) ** 1.3 * clamp(strength, 0.3, 1.2)
    x, y = ank_pt[0], ank_pt[1] + 10.0 * s
    c.save()
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    # Low ground spray fan kicking up behind the sliding heel
    for i in range(6):
        ang = (-0.25 - 0.18 * i) if d > 0 else (math.pi + 0.25 + 0.18 * i)
        spd = (48.0 + (i % 3) * 24.0) * s * strength
        px = x + math.cos(ang) * spd * u
        py = y + math.sin(ang) * spd * u + 65.0 * s * (u * u)
        c.arc(px, py, max(1.0, (2.4 - 0.9 * u) * s), 0, math.tau)
        c.set_source_rgba(0.76, 0.84, 0.94, 0.55 * fade)
        c.fill()
    c.restore()

def draw_fight(c, choreo, who_a, who_b, ground, t, s=1.0, rim=None, reflection=True):
    """Render both fighters in clean depth order with strike arcs, boot-skid splashes, and impact FX. Returns state dict."""
    st = choreo.evaluate(t)
    joints = {}

    def _draw_one(key, who, gy):
        fs = st[key]
        if fs['arc'] is not None:
            arc = fs['arc']
            s_eff = s * CAST3[who].get('height', 1.0)
            jp = _fk(fs['x'], gy, fs['d'], arc['prev_pose'], s_eff, hip_sep=9.5 * s_eff)
            jc = _fk(fs['x'], gy, fs['d'], fs['pose'], s_eff, hip_sep=9.5 * s_eff)
            strike_arc(c, jp[arc['joint']], jc[arc['joint']], jc[arc['pivot']], s=s, strength=arc['strength'])
        refl = dict(ground=gy, k=0.18, sy=0.46) if reflection else None
        shad = dict(ground=gy, k=0.38, sx=0.45, sy=0.14)
        def _body(cc):
            joints[key] = toon_figure(
                cc, who, fs['x'], gy, fs['d'], s, fs['pose'], t=t,
                sway=fs['sway'], hands=fs['hands'], expr=fs['expr'],
                hat_jolt=fs['hat_jolt'], bruise=fs['bruise'],
                look=(fs['d'] * 0.85, 0.0),
            )
        actor(c, _body, rim=rim, shadow=shad)

    draw_depth_sorted([
        (ground - 4, lambda: _draw_one('b', who_b, ground - 4)),
        (ground + 2, lambda: _draw_one('a', who_a, ground + 2)),
    ])

    for sk in st['skids']:
        J_def = joints.get(sk['defender'])
        if J_def and 'ank_n' in J_def:
            skid_splash(c, J_def['ank_n'], sk['d'], s=s, age=sk['age'], strength=sk['strength'])

    for imp in st['impacts']:
        J_atk = joints.get(imp['attacker'])
        if J_atk and imp['joint'] in J_atk:
            impact_fx(c, J_atk[imp['joint']], imp['d'], s=s, age=imp['age'], kind=imp['kind'])

    st['joints'] = joints
    return st
