"""Motor de geometria 3D en numpy puro.
Unidades: milimetros.  Sistema: X = largo del carro (adelante +),
Y = ancho (izquierda +), Z = altura (arriba +).
"""
import numpy as np

# ---------------------------------------------------------------- Mesh -----

class Mesh:
    def __init__(self, V, F, name="part", color=(0.7, 0.7, 0.72), smooth=False):
        self.V = np.asarray(V, dtype=np.float64)
        self.F = np.asarray(F, dtype=np.int64)
        self.name = name
        self.color = np.array(color, dtype=np.float64)
        self.smooth = smooth

    def copy(self):
        return Mesh(self.V.copy(), self.F.copy(), self.name, self.color.copy(), self.smooth)

    # -- transformaciones (in-place, devuelven self para encadenar) ---------
    def apply(self, M):
        Vh = np.hstack([self.V, np.ones((len(self.V), 1))])
        self.V = (Vh @ M.T)[:, :3]
        return self

    def translate(self, x=0, y=0, z=0):
        self.V = self.V + np.array([x, y, z], float)
        return self

    def rotx(self, deg): return self.apply(rotm(deg, 'x'))
    def roty(self, deg): return self.apply(rotm(deg, 'y'))
    def rotz(self, deg): return self.apply(rotm(deg, 'z'))

    def scale(self, sx=1, sy=None, sz=None):
        sy = sx if sy is None else sy
        sz = sx if sz is None else sz
        self.V = self.V * np.array([sx, sy, sz], float)
        return self

    def mirror_y(self):
        m = self.copy()
        m.V[:, 1] *= -1
        m.F = m.F[:, ::-1].copy()          # invertir winding
        return m

    def recolor(self, c):
        self.color = np.array(c, float); return self

    def rename(self, n):
        self.name = n; return self

    @property
    def bbox(self):
        return self.V.min(axis=0), self.V.max(axis=0)

    def size(self):
        lo, hi = self.bbox
        return hi - lo

    def center(self):
        lo, hi = self.bbox
        return (lo + hi) / 2


def rotm(deg, axis):
    a = np.radians(deg); c, s = np.cos(a), np.sin(a)
    M = np.eye(4)
    if axis == 'x': M[1:3, 1:3] = [[c, -s], [s, c]]
    elif axis == 'y': M[[0, 0, 2, 2], [0, 2, 0, 2]] = [c, s, -s, c]
    else: M[0:2, 0:2] = [[c, -s], [s, c]]
    return M


def merge(meshes, name=None, color=None):
    Vs, Fs, off = [], [], 0
    for m in meshes:
        Vs.append(m.V); Fs.append(m.F + off); off += len(m.V)
    out = Mesh(np.vstack(Vs), np.vstack(Fs),
               name or meshes[0].name,
               color if color is not None else meshes[0].color,
               meshes[0].smooth)
    return out


class Group:
    """Coleccion de piezas con nombre propio (para render por colores)."""
    def __init__(self, name=""):
        self.name = name
        self.parts = []

    def add(self, *ms):
        for m in ms:
            self.parts.extend(m.parts if isinstance(m, Group) else [m])
        return self

    def all(self):
        return list(self.parts)

    def transform(self, fn):
        for p in self.parts: fn(p)
        return self


# ------------------------------------------------------------ primitivas ---

def box(lx, ly, lz, center=True, name="box", color=(.7, .7, .72)):
    x0, y0, z0 = (-lx/2, -ly/2, -lz/2) if center else (0, 0, 0)
    x1, y1, z1 = x0+lx, y0+ly, z0+lz
    V = np.array([[x0,y0,z0],[x1,y0,z0],[x1,y1,z0],[x0,y1,z0],
                  [x0,y0,z1],[x1,y0,z1],[x1,y1,z1],[x0,y1,z1]], float)
    F = np.array([[0,2,1],[0,3,2],[4,5,6],[4,6,7],[0,1,5],[0,5,4],
                  [1,2,6],[1,6,5],[2,3,7],[2,7,6],[3,0,4],[3,4,7]])
    return Mesh(V, F, name, color)


def cylinder(r, h, n=48, axis='z', center=True, name="cyl",
             color=(.7,.7,.72), r2=None, cap=True):
    """Cilindro/cono. r = radio base, r2 = radio superior (None -> r)."""
    r2 = r if r2 is None else r2
    t = np.linspace(0, 2*np.pi, n, endpoint=False)
    z0, z1 = (-h/2, h/2) if center else (0, h)
    bot = np.stack([r*np.cos(t),  r*np.sin(t),  np.full(n, z0)], 1)
    top = np.stack([r2*np.cos(t), r2*np.sin(t), np.full(n, z1)], 1)
    V = [bot, top]; F = []
    for i in range(n):
        j = (i+1) % n
        F += [[i, j, n+j], [i, n+j, n+i]]
    base = 2*n
    if cap:
        V += [np.array([[0,0,z0]]), np.array([[0,0,z1]])]
        cb, ct = base, base+1
        for i in range(n):
            j = (i+1) % n
            F += [[cb, j, i], [ct, n+i, n+j]]
    V = np.vstack(V)
    m = Mesh(V, np.array(F), name, color, smooth=True)
    if axis == 'x': m.roty(90)
    elif axis == 'y': m.rotx(-90)
    return m


def tube(ro, ri, h, n=48, axis='z', center=True, name="tube", color=(.7,.7,.72)):
    t = np.linspace(0, 2*np.pi, n, endpoint=False)
    z0, z1 = (-h/2, h/2) if center else (0, h)
    def ring(r, z): return np.stack([r*np.cos(t), r*np.sin(t), np.full(n, z)], 1)
    V = np.vstack([ring(ro,z0), ring(ro,z1), ring(ri,z0), ring(ri,z1)])
    O0, O1, I0, I1 = 0, n, 2*n, 3*n
    F = []
    for i in range(n):
        j = (i+1) % n
        F += [[O0+i, O0+j, O1+j], [O0+i, O1+j, O1+i]]      # exterior
        F += [[I0+i, I1+j, I0+j], [I0+i, I1+i, I1+j]]      # interior
        F += [[O0+i, I0+j, O0+j], [O0+i, I0+i, I0+j]]      # cara inferior
        F += [[O1+i, O1+j, I1+j], [O1+i, I1+j, I1+i]]      # cara superior
    m = Mesh(V, np.array(F), name, color, smooth=False)
    if axis == 'x': m.roty(90)
    elif axis == 'y': m.rotx(-90)
    return m


def prism(poly2d, h, center=True, name="prism", color=(.7,.7,.72), axis='z'):
    """Extruye un poligono convexo o simple (CCW) a lo largo de Z."""
    P = np.asarray(poly2d, float)
    n = len(P)
    z0, z1 = (-h/2, h/2) if center else (0, h)
    V = np.vstack([np.hstack([P, np.full((n,1), z0)]),
                   np.hstack([P, np.full((n,1), z1)])])
    F = []
    for i in range(n):
        j = (i+1) % n
        F += [[i, j, n+j], [i, n+j, n+i]]
    tri = _earclip(P)
    for a,b,c in tri:
        F += [[a, c, b], [n+a, n+b, n+c]]
    m = Mesh(V, np.array(F), name, color)
    if axis == 'x': m.roty(90)
    elif axis == 'y': m.rotx(-90)
    return m


def _earclip(P):
    """Triangulacion por ear-clipping para poligono simple CCW."""
    n = len(P); idx = list(range(n))
    if _area(P) < 0: idx.reverse()
    tris, guard = [], 0
    while len(idx) > 3 and guard < 10000:
        guard += 1
        for k in range(len(idx)):
            i0, i1, i2 = idx[k-1], idx[k], idx[(k+1) % len(idx)]
            a, b, c = P[i0], P[i1], P[i2]
            if np.cross(b-a, c-b) <= 1e-12: continue
            ok = True
            for m in idx:
                if m in (i0,i1,i2): continue
                if _inside(P[m], a, b, c): ok = False; break
            if ok:
                tris.append((i0,i1,i2)); idx.pop(k); break
        else:
            break
    if len(idx) == 3: tris.append(tuple(idx))
    return tris


def _area(P):
    x, y = P[:,0], P[:,1]
    return 0.5*np.sum(x*np.roll(y,-1) - np.roll(x,-1)*y)


def _inside(p, a, b, c):
    d1 = np.cross(b-a, p-a); d2 = np.cross(c-b, p-b); d3 = np.cross(a-c, p-c)
    return (d1 >= 0) and (d2 >= 0) and (d3 >= 0)


def revolve(profile, n=48, name="rev", color=(.7,.7,.72), closed=False):
    """Revoluciona un perfil [(r,z),...] alrededor del eje Z."""
    P = np.asarray(profile, float); m = len(P)
    t = np.linspace(0, 2*np.pi, n, endpoint=False)
    V = np.zeros((n*m, 3))
    for k in range(m):
        r, z = P[k]
        V[k*n:(k+1)*n] = np.stack([r*np.cos(t), r*np.sin(t), np.full(n, z)], 1)
    F = []
    rng = range(m) if closed else range(m-1)
    for k in rng:
        k2 = (k+1) % m
        for i in range(n):
            j = (i+1) % n
            a, b = k*n+i, k*n+j
            c, d = k2*n+j, k2*n+i
            F += [[a, b, c], [a, c, d]]
    return Mesh(V, np.array(F), name, color, smooth=True)


# ---------------------------------------------------------- engranajes -----

def gear_profile(module, teeth):
    """Contorno 2D de un engranaje recto (perfil de diente aproximado)."""
    m_, z = module, teeth
    rp = m_*z/2
    ra = rp + m_
    rf = rp - 1.25*m_
    pitch = 2*np.pi/z
    tw_p = pitch*0.235          # semiespesor angular en el primitivo
    tw_a = pitch*0.135          # en la punta
    tw_f = pitch*0.320          # en la raiz (siempre < 0,5 x paso)
    pts = []
    for k in range(z):
        c = k*pitch
        pts += [
            (rf*np.cos(c-tw_f), rf*np.sin(c-tw_f)),
            (rp*np.cos(c-tw_p), rp*np.sin(c-tw_p)),
            (ra*np.cos(c-tw_a), ra*np.sin(c-tw_a)),
            (ra*np.cos(c+tw_a), ra*np.sin(c+tw_a)),
            (rp*np.cos(c+tw_p), rp*np.sin(c+tw_p)),
            (rf*np.cos(c+tw_f), rf*np.sin(c+tw_f)),
        ]
    return np.array(pts)


def dbore_poly(d, flat, n=40):
    """Agujero para eje con plano (eje D). d = diametro, flat = espesor
    que queda entre el plano y el lado opuesto."""
    r = d/2.0
    yf = flat - r                      # distancia del plano al centro
    a = np.linspace(0, 2*np.pi, n, endpoint=False)
    pts = [(r*np.cos(t), r*np.sin(t)) for t in a if r*np.sin(t) <= yf]
    pts = sorted(pts, key=lambda p: np.arctan2(p[1], p[0]))
    xf = np.sqrt(max(r*r - yf*yf, 1e-9))
    out = [(-xf, yf)] + [p for p in pts] + [(xf, yf)]
    ang = np.arctan2(np.array([p[1] for p in out]), np.array([p[0] for p in out]))
    order = np.argsort(ang)
    return np.array(out)[order]


def gear(module, teeth, width, bore=0, n_flank=4, name="gear",
         color=(.55,.57,.62), hub_r=None, hub_h=0):
    """Engranaje recto solido, centrado en z=0."""
    outer = gear_profile(module, teeth)
    holes = [circle_poly(0, 0, max(bore, 0.4)/2, 36)]
    g = plate(outer, holes, width, -width/2, name, color)
    if hub_r and hub_h:
        h = plate(circle_poly(0, 0, hub_r, 32),
                  [circle_poly(0, 0, max(bore, 0.4)/2, 24)], hub_h, width/2,
                  name, color)
        g = merge([g, h], name, color)
    return g


def _annulus_extrude(P, ri, width, n=64):
    """Extruye la corona entre el contorno P (exterior) y un circulo ri."""
    m = len(P)
    t = np.linspace(0, 2*np.pi, n, endpoint=False)
    I = np.stack([ri*np.cos(t), ri*np.sin(t)], 1)
    z0, z1 = -width/2, width/2
    V = np.vstack([np.hstack([P, np.full((m,1), z0)]),
                   np.hstack([P, np.full((m,1), z1)]),
                   np.hstack([I, np.full((n,1), z0)]),
                   np.hstack([I, np.full((n,1), z1)])])
    O0, O1, I0, I1 = 0, m, 2*m, 2*m+n
    F = []
    for i in range(m):
        j = (i+1) % m
        F += [[O0+i, O0+j, O1+j], [O0+i, O1+j, O1+i]]
    for i in range(n):
        j = (i+1) % n
        F += [[I0+i, I1+j, I0+j], [I0+i, I1+i, I1+j]]
    # tapas: unir cada vertice exterior con el interior mas cercano en angulo
    ang_o = np.arctan2(P[:,1], P[:,0]) % (2*np.pi)
    ang_i = t
    for i in range(m):
        j = (i+1) % m
        ii = int(np.round(ang_o[i]/(2*np.pi)*n)) % n
        jj = int(np.round(ang_o[j]/(2*np.pi)*n)) % n
        if ii == jj: jj = (ii+1) % n
        F += [[O0+i, I0+ii, O0+j], [O0+j, I0+ii, I0+jj]]
        F += [[O1+i, O1+j, I1+ii], [O1+j, I1+jj, I1+ii]]
    return Mesh(V, np.array(F), "gear", (.55,.57,.62))


def _ring_extrude(P, ri, width):
    return _annulus_extrude(P, ri, width)


# ------------------------------------------------------------ utilidades ---

def rounded_rect(lx, ly, r, n=8):
    """Poligono 2D de rectangulo con esquinas redondeadas (CCW)."""
    hx, hy = lx/2 - r, ly/2 - r
    pts = []
    for cx, cy, a0 in [(hx, hy, 0), (-hx, hy, 90), (-hx, -hy, 180), (hx, -hy, 270)]:
        for a in np.linspace(a0, a0+90, n):
            pts.append((cx + r*np.cos(np.radians(a)), cy + r*np.sin(np.radians(a))))
    return np.array(pts)


def link_profile(length, w_end, w_mid, r_end=None):
    """Perfil 2D de biela: dos ojos circulares unidos por un cuerpo.
    Centro del ojo A en (0,0), ojo B en (length,0)."""
    r_end = r_end or w_end/2
    pts = []
    for a in np.linspace(90, 270, 20):
        pts.append((r_end*np.cos(np.radians(a)), r_end*np.sin(np.radians(a))))
    pts.append((length*0.25, -w_mid/2)); pts.append((length*0.75, -w_mid/2))
    for a in np.linspace(-90, 90, 20):
        pts.append((length + r_end*np.cos(np.radians(a)), r_end*np.sin(np.radians(a))))
    pts.append((length*0.75, w_mid/2)); pts.append((length*0.25, w_mid/2))
    return np.array(pts)


def rect_poly(cx, cy, lx, ly, n=None):
    return np.array([(cx-lx/2, cy-ly/2), (cx+lx/2, cy-ly/2),
                     (cx+lx/2, cy+ly/2), (cx-lx/2, cy+ly/2)])


def circle_poly(cx, cy, r, n=20):
    a = np.linspace(0, 2*np.pi, n, endpoint=False)
    return np.stack([cx + r*np.cos(a), cy + r*np.sin(a)], 1)


def poly_with_holes(outer, holes):
    """Une agujeros al contorno exterior con puentes (metodo keyhole)."""
    outer = np.asarray(outer, float)
    if _area(outer) < 0: outer = outer[::-1]
    P = list(map(tuple, outer))
    for H in holes:
        H = np.asarray(H, float)
        if _area(H) > 0: H = H[::-1]            # agujeros en sentido horario
        Hl = list(map(tuple, H))
        hi = int(np.argmax(H[:, 0]))            # vertice del hueco mas a la derecha
        hp = np.array(Hl[hi])
        Pa = np.array(P)
        d = np.linalg.norm(Pa - hp, axis=1)
        oi = int(np.argmin(d))
        P = P[:oi+1] + Hl[hi:] + Hl[:hi+1] + [P[oi]] + P[oi+1:]
    return np.array(P)


def tri_with_holes(outer, holes=(), eps=1e-7):
    """Triangulacion exacta de un poligono con agujeros por descomposicion
    trapezoidal (barrido en Y, regla par-impar).  Devuelve lista de triangulos
    como arrays (3,2)."""
    loops = [np.asarray(outer, float)] + [np.asarray(h, float) for h in holes]
    E = []
    for L in loops:
        for i in range(len(L)):
            a, b = L[i], L[(i+1) % len(L)]
            if abs(a[1]-b[1]) > eps: E.append((a, b))
    if not E: return []
    ys = np.unique(np.concatenate([L[:, 1] for L in loops]))
    tris = []
    for i in range(len(ys)-1):
        y0, y1 = ys[i], ys[i+1]
        if y1 - y0 < eps: continue
        ym = 0.5*(y0+y1)
        cr = []
        for a, b in E:
            lo, hi = (a, b) if a[1] < b[1] else (b, a)
            if lo[1] <= ym <= hi[1]:
                tt = (ym - lo[1])/(hi[1]-lo[1])
                xm = lo[0] + tt*(hi[0]-lo[0])
                t0 = (y0 - lo[1])/(hi[1]-lo[1]); t1 = (y1 - lo[1])/(hi[1]-lo[1])
                cr.append((xm, lo[0] + t0*(hi[0]-lo[0]), lo[0] + t1*(hi[0]-lo[0])))
        cr.sort(key=lambda c: c[0])
        for k in range(0, len(cr)-1, 2):
            A, B = cr[k], cr[k+1]
            q = [np.array([A[1], y0]), np.array([B[1], y0]),
                 np.array([B[2], y1]), np.array([A[2], y1])]
            if abs(q[1][0]-q[0][0]) > eps or abs(q[2][0]-q[3][0]) > eps:
                tris.append((q[0], q[1], q[2]))
                tris.append((q[0], q[2], q[3]))
    return tris


def _weld2d(pts, tol=1e-4):
    key = np.round(np.asarray(pts, float)/tol).astype(np.int64)
    _, idx, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    return np.asarray(pts, float)[idx], inv


def _fix_tjunctions(V2, T, eps=1e-7, maxit=60):
    """Elimina uniones en T: si algun vertice cae sobre una arista de borde,
    se parte el triangulo en abanico.  Sin esto el solido no cierra."""
    T = [tuple(t) for t in T.tolist()]
    for _ in range(maxit):
        E = {}
        for ti, t in enumerate(T):
            for k in range(3):
                E[(t[k], t[(k+1) % 3])] = ti
        bnd = [(e, ti) for e, ti in E.items() if (e[1], e[0]) not in E]
        if not bnd: break
        cand = sorted({i for e, _ in bnd for i in e})
        Pc = V2[cand]
        nuevos, tocados = [], set()
        for (a, b), ti in bnd:
            if ti in tocados: continue
            pa, pb = V2[a], V2[b]
            d = pb - pa; L2 = float(d @ d)
            if L2 < eps: continue
            s = ((Pc - pa) @ d)/L2
            perp = np.linalg.norm(Pc - (pa + s[:, None]*d), axis=1)
            sel = np.nonzero((s > 1e-7) & (s < 1-1e-7) & (perp < 1e-6))[0]
            if len(sel) == 0: continue
            orden = sel[np.argsort(s[sel])]
            vs = [cand[i] for i in orden if cand[i] not in (a, b)]
            if not vs: continue
            t = T[ti]
            c = [x for x in t if x not in (a, b)][0]
            cadena = [a] + vs + [b]
            T[ti] = (cadena[0], cadena[1], c)
            for k in range(1, len(cadena)-1):
                nuevos.append((cadena[k], cadena[k+1], c))
            tocados.add(ti)
        if not nuevos: break
        T.extend(nuevos)
    return np.array(T, dtype=np.int64)


def plate(outer, holes=(), t=4.0, z0=0.0, name="placa", color=(.82,.84,.87)):
    """Solido plano de espesor t con agujeros pasantes.

    Las paredes se construyen a partir del borde real de la triangulacion,
    de modo que la malla resultante queda cerrada (estanca) y sin uniones en T.
    """
    tris = tri_with_holes(outer, holes)
    if not tris: raise ValueError("triangulacion vacia")
    flat = np.array([p for tri in tris for p in tri])
    V2, inv = _weld2d(flat)
    T = inv.reshape(-1, 3)
    # winding CCW y descarte de degenerados
    keep = []
    for tri in T:
        a, b, c = V2[tri[0]], V2[tri[1]], V2[tri[2]]
        s = np.cross(b-a, c-a)
        if abs(s) < 1e-12: continue
        keep.append(tri if s > 0 else tri[::-1])
    T = _fix_tjunctions(V2, np.array(keep))
    # aristas de borde (las que no tienen gemela en sentido contrario)
    E = np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    have = set(map(tuple, E.tolist()))
    bnd = [e for e in map(tuple, E.tolist()) if (e[1], e[0]) not in have]
    n = len(V2)
    V = np.vstack([np.hstack([V2, np.full((n, 1), t)]),      # cara superior
                   np.hstack([V2, np.zeros((n, 1))])])        # cara inferior
    F = [list(tri) for tri in T]                              # superior (+Z)
    F += [[n+tri[0], n+tri[2], n+tri[1]] for tri in T]        # inferior (-Z)
    for a, b in bnd:                                          # paredes
        F += [[a, n+a, n+b], [a, n+b, b]]
    m = Mesh(np.array(V), np.array(F, dtype=np.int64), name, color)
    return m.translate(z=z0)


def bar(p0, p1, w, h, name="bar", color=(.7,.7,.72)):
    """Barra recta de seccion w x h entre dos puntos 3D."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    d = p1 - p0; L = np.linalg.norm(d)
    m = box(L, w, h, center=False, name=name, color=color)
    m.translate(0, -w/2, -h/2)
    yaw = np.degrees(np.arctan2(d[1], d[0]))
    pitch = -np.degrees(np.arcsin(np.clip(d[2]/L, -1, 1)))
    m.roty(pitch).rotz(yaw).translate(*p0)
    return m


def screw(d, L, name="tornillo", color=(.35,.36,.40), head=True):
    parts = [cylinder(d/2, L, 20, center=False, color=color)]
    if head:
        parts.append(cylinder(d*0.95, d*0.65, 6, center=False, color=color).translate(z=L))
    return merge(parts, name, color)


def bearing(od, idm, w, name="rodamiento"):
    o = tube(od/2, od/2-1.2, w, 40, color=(.45,.46,.5))
    i = tube(idm/2+1.2, idm/2, w, 40, color=(.45,.46,.5))
    mid = tube(od/2-1.2, idm/2+1.2, w*0.55, 40, color=(.22,.22,.24))
    return merge([o, i, mid], name, (.45,.46,.5))
