"""Cinematica de la direccion Ackermann de palanca central + 2 bielas.

Cadena (simetrica por construccion):

    motor JGA25-370 (eje vertical)
        -> palanca central (bellcrank), 2 pernos a radio rb
        -> biela izquierda  -> brazo de mangueta izquierda -> rueda izquierda
        -> biela derecha    -> brazo de mangueta derecha   -> rueda derecha

Al girar la palanca un angulo phi, un perno retrocede y el otro avanza; por eso
las dos ruedas giran hacia el mismo lado pero con angulos distintos, que es
justo lo que exige la condicion de Ackermann.
"""
import numpy as np


def circ2(c1, r1, c2, r2, branch):
    """Interseccion de dos circunferencias (branch = +1/-1 elige la rama)."""
    d = np.asarray(c2, float) - np.asarray(c1, float)
    dist = float(np.linalg.norm(d))
    if dist < 1e-9 or dist > r1 + r2 or dist < abs(r1 - r2): return None
    x = (dist**2 + r1**2 - r2**2)/(2*dist)
    h = np.sqrt(max(r1**2 - x**2, 0.0))
    base = c1 + d/dist*x
    perp = np.array([-d[1], d[0]])/dist
    return base + branch*perp*h


def wrap(a):
    return (a + 180.0) % 360.0 - 180.0


class Steering:
    """Geometria de direccion. Todas las longitudes en mm, angulos en grados.

    front_x  : x del eje delantero
    rear_x   : x del eje trasero (para la condicion de Ackermann)
    kp_y     : semidistancia entre pernos maestros
    arm      : longitud del brazo de mangueta
    arm_ang  : orientacion del brazo medida desde el eje -X hacia adentro
    bell_x   : x del centro de la palanca
    bell_r   : radio de los pernos de la palanca
    """

    def __init__(self, front_x, rear_x, kp_y, track, wheelbase,
                 arm=32.0, arm_ang=21.0, bell_x=128.0, bell_r=20.0):
        self.front_x, self.rear_x = front_x, rear_x
        self.kp_y, self.track, self.wheelbase = kp_y, track, wheelbase
        self.arm, self.arm_ang = arm, arm_ang
        self.bell_x, self.bell_r = bell_x, bell_r
        self._update()

    # ------------------------------------------------------------------
    def _update(self):
        a = np.radians(180.0 + self.arm_ang)
        v = np.array([np.cos(a), np.sin(a)])
        self.KL = np.array([self.front_x,  self.kp_y])
        self.KR = np.array([self.front_x, -self.kp_y])
        self.B0L = self.KL + v*self.arm                 # rotula izq. en recto
        self.B0R = np.array([self.B0L[0], -self.B0L[1]])
        self.O = np.array([self.bell_x, 0.0])
        self.P0L = self.O + np.array([0.0,  self.bell_r])
        self.P0R = self.O + np.array([0.0, -self.bell_r])
        self.tie = float(np.linalg.norm(self.B0L - self.P0L))
        # rama de ensamble: la que reproduce la posicion de diseno
        self.branch = +1
        best = None
        for br in (+1, -1):
            B = circ2(self.P0L, self.tie, self.KL, self.arm, br)
            if B is None: continue
            e = np.linalg.norm(B - self.B0L)
            if best is None or e < best: best, self.branch = e, br

    def set(self, **kw):
        for k, v in kw.items(): setattr(self, k, v)
        self._update(); return self

    # ------------------------------------------------------------------
    def pins(self, phi_deg):
        """Posicion de los dos pernos de la palanca."""
        f = np.radians(phi_deg)
        R = np.array([[np.cos(f), -np.sin(f)], [np.sin(f), np.cos(f)]])
        return self.O + R @ (self.P0L - self.O), self.O + R @ (self.P0R - self.O)

    def solve(self, phi_deg):
        """Devuelve (BL, BR, dL, dR, PL, PR) o None si no ensambla."""
        PL, PR = self.pins(phi_deg)
        BL = circ2(PL, self.tie, self.KL, self.arm, self.branch)
        BR = circ2(PR, self.tie, self.KR, self.arm, -self.branch)
        if BL is None or BR is None: return None
        dL = self._delta(BL, self.KL, self.B0L)
        dR = self._delta(BR, self.KR, self.B0R)
        return BL, BR, dL, dR, PL, PR

    @staticmethod
    def _delta(B, K, B0):
        v, v0 = B - K, B0 - K
        return wrap(np.degrees(np.arctan2(v[1], v[0]) - np.arctan2(v0[1], v0[0])))

    # ------------------------------------------------------------------
    def ideal_inner(self, outer_deg):
        """Angulo Ackermann ideal de la rueda interior."""
        o = np.radians(abs(outer_deg))
        if o < 1e-9: return 0.0
        cot = 1.0/np.tan(o) - self.track/self.wheelbase
        if cot <= 0: return 90.0*np.sign(outer_deg)
        return np.degrees(np.arctan(1.0/cot))*np.sign(outer_deg)

    def ack_theoretical(self):
        return np.degrees(np.arctan2(self.kp_y, self.wheelbase))

    # ------------------------------------------------------------------
    def sweep(self, phi_max=90.0, step=1.0):
        """Tabla [phi, dL, dR, exterior, interior] para |phi| <= phi_max."""
        rows = []
        for phi in np.arange(-phi_max, phi_max+1e-9, step):
            r = self.solve(phi)
            if r is None: return None
            _, _, dL, dR, _, _ = r
            if not (np.isfinite(dL) and np.isfinite(dR)): return None
            inner, outer = (dL, dR) if abs(dL) > abs(dR) else (dR, dL)
            rows.append((phi, dL, dR, outer, inner))
        R = np.array(rows)
        if np.max(np.abs(np.diff(R[:, 1]))) > 8: return None   # sin saltos
        return R

    def metrics(self, phi_max=90.0, step=1.0, inner_limit=32.0):
        R = self.sweep(phi_max, step)
        if R is None: return None
        ok = np.abs(R[:, 4]) <= inner_limit
        if ok.sum() < 10: return None
        i0 = int(np.argmin(np.abs(R[:, 0])))
        lo = i0
        while lo > 0 and ok[lo-1]: lo -= 1
        hi = i0
        while hi < len(R)-1 and ok[hi+1]: hi += 1
        seg = R[lo:hi+1]
        oL = float(seg[seg[:, 3] > 0, 3].max()) if (seg[:, 3] > 0).any() else 0.0
        oR = float(-seg[seg[:, 3] < 0, 3].min()) if (seg[:, 3] < 0).any() else 0.0
        err = []
        for row in seg:
            if abs(row[3]) < 0.5: continue
            err.append(abs(row[4]) - abs(self.ideal_inner(row[3])))
        rms = float(np.sqrt(np.mean(np.array(err)**2))) if err else 99.0
        return dict(table=R, seg=seg, phi_range=(float(seg[0, 0]), float(seg[-1, 0])),
                    outer_L=oL, outer_R=oR, rms=rms,
                    R_L=self.wheelbase/np.tan(np.radians(oL)) if oL > .3 else np.inf,
                    R_R=self.wheelbase/np.tan(np.radians(oR)) if oR > .3 else np.inf,
                    inner_max=float(np.abs(seg[:, 4]).max()))


# --------------------------------------------------------------- ajuste ---

def optimize(front_x, rear_x, kp_y, track, wheelbase, target_outer=25.0,
             inner_limit=32.0, verbose=False):
    """Busca brazo, angulo del brazo, radio y posicion de la palanca que
    minimizan el error Ackermann alcanzando el giro pedido."""
    best = None
    st = Steering(front_x, rear_x, kp_y, track, wheelbase)
    for arm in np.arange(24.0, 40.1, 2.0):
        for ang in np.arange(10.0, 40.1, 1.5):
            for br in np.arange(10.0, 32.1, 1.5):
                for bx in np.arange(front_x+14, front_x+41, 3.0):
                    st.set(arm=float(arm), arm_ang=float(ang),
                           bell_r=float(br), bell_x=float(bx))
                    if st.tie < 22 or st.tie > 110: continue
                    m = st.metrics(96.0, 3.0, inner_limit)
                    if m is None: continue
                    reach = min(m['outer_L'], m['outer_R'])
                    if reach < target_outer - 3.0: continue
                    phis = max(abs(m['phi_range'][0]), abs(m['phi_range'][1]))
                    cost = (m['rms']*3.0
                            + abs(m['outer_L']-m['outer_R'])*2.0
                            + max(0.0, target_outer - reach)*0.8
                            + max(0.0, 22.0 - phis)*0.02
                            + abs(arm - 32)*0.01)
                    if best is None or cost < best[0]:
                        best = (cost, float(arm), float(ang), float(br),
                                float(bx), m)
    if best is None: raise RuntimeError("sin solucion de direccion")
    _, arm, ang, br, bx, _ = best
    st.set(arm=arm, arm_ang=ang, bell_r=br, bell_x=bx)
    m = st.metrics(96.0, 0.5, inner_limit)
    return st, dict(arm_len=round(arm, 2), arm_ang=round(ang, 2),
                    bell_r=round(br, 2), bell_x=round(bx, 2),
                    tie_len=round(st.tie, 2), rms=round(m['rms'], 3),
                    outer_L=round(m['outer_L'], 2), outer_R=round(m['outer_R'], 2),
                    inner_max=round(m['inner_max'], 2),
                    phi=(round(m['phi_range'][0], 1), round(m['phi_range'][1], 1)),
                    R_turn=round(m['R_L'], 0))
