"""Rasterizador 3D con z-buffer, sombreado Phong y contornos tecnicos."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont


# ------------------------------------------------------------- camara ------

def look_at(eye, target, up=(0, 0, 1)):
    eye = np.asarray(eye, float); target = np.asarray(target, float)
    f = target - eye; f /= np.linalg.norm(f)
    up = np.asarray(up, float)
    s = np.cross(f, up)
    if np.linalg.norm(s) < 1e-9:
        up = np.array([0., 1., 0.]); s = np.cross(f, up)
    s /= np.linalg.norm(s)
    u = np.cross(s, f)
    M = np.eye(4)
    M[0, :3], M[1, :3], M[2, :3] = s, u, -f
    M[:3, 3] = -M[:3, :3] @ eye
    return M


def orbit_eye(target, dist, az, el):
    """az/el en grados. az=0 mira desde +X."""
    a, e = np.radians(az), np.radians(el)
    d = np.array([np.cos(e)*np.cos(a), np.cos(e)*np.sin(a), np.sin(e)])
    return np.asarray(target, float) + d*dist


class Camera:
    def __init__(self, eye, target, up=(0,0,1), fov=28.0, ortho=False, ortho_h=None):
        self.eye = np.asarray(eye, float)
        self.target = np.asarray(target, float)
        self.V = look_at(eye, target, up)
        self.fov = fov
        self.ortho = ortho
        self.ortho_h = ortho_h


# ---------------------------------------------------------- rasterizado ----

class Scene:
    def __init__(self, w=1400, h=1000, bg=(0.965, 0.968, 0.975), ss=2):
        self.W, self.H, self.ss = w, h, ss
        self.bg = np.array(bg, float)
        self.meshes = []
        self.light_dir = np.array([-0.45, 0.62, 0.75]); self._norm_light()
        self.light2 = np.array([0.7, -0.35, 0.25]); self.light2 /= np.linalg.norm(self.light2)
        self.ambient = 0.34
        self.shadow = True
        self.ground_z = None
        self.outline = True

    def _norm_light(self):
        self.light_dir = self.light_dir/np.linalg.norm(self.light_dir)

    def add(self, *ms):
        for m in ms:
            if hasattr(m, 'parts'): self.meshes.extend(m.parts)
            elif isinstance(m, (list, tuple)): self.meshes.extend(m)
            else: self.meshes.append(m)
        return self

    # ------------------------------------------------------------------
    def render(self, cam, alpha_map=None):
        W, H, ss = self.W*self.ss, self.H*self.ss, self.ss
        col = np.repeat(np.repeat(self.bg[None, None, :], H, 0), W, 1).copy()
        zbuf = np.full((H, W), np.inf)
        idbuf = np.zeros((H, W), np.int32)

        # --- sombra proyectada en el suelo ---------------------------------
        if self.shadow and self.ground_z is not None:
            self._draw_shadow(col, cam, W, H)

        for mi, m in enumerate(self.meshes, start=1):
            self._raster_mesh(m, mi, cam, col, zbuf, idbuf, W, H,
                              alpha=(alpha_map or {}).get(m.name, 1.0))

        if self.outline:
            e = _edges(idbuf)
            col[e] = col[e]*0.30 + np.array([0.10, 0.11, 0.13])*0.70

        img = (np.clip(col, 0, 1)*255).astype(np.uint8)
        im = Image.fromarray(img)
        if ss > 1:
            im = im.resize((self.W, self.H), Image.LANCZOS)
        return im

    # ------------------------------------------------------------------
    def project(self, P, cam, W, H):
        Ph = np.hstack([P, np.ones((len(P), 1))])
        Pc = (Ph @ cam.V.T)[:, :3]
        z = -Pc[:, 2]
        if cam.ortho:
            hh = cam.ortho_h/2.0
            sy = (H/2)/hh
            x = W/2 + Pc[:, 0]*sy
            y = H/2 - Pc[:, 1]*sy
        else:
            f = (H/2)/np.tan(np.radians(cam.fov)/2)
            zz = np.where(z <= 1e-6, 1e-6, z)
            x = W/2 + f*Pc[:, 0]/zz
            y = H/2 - f*Pc[:, 1]/zz
        return np.stack([x, y, z], 1)

    # ------------------------------------------------------------------
    def _raster_mesh(self, m, mid, cam, col, zbuf, idbuf, W, H, alpha=1.0):
        S = self.project(m.V, cam, W, H)
        F = m.F
        v0, v1, v2 = m.V[F[:, 0]], m.V[F[:, 1]], m.V[F[:, 2]]
        fn = np.cross(v1-v0, v2-v0)
        ln = np.linalg.norm(fn, axis=1, keepdims=True); ln[ln == 0] = 1
        fn = fn/ln
        # normales suaves por vertice
        if m.smooth:
            vn = np.zeros_like(m.V)
            for k in range(3):
                np.add.at(vn, F[:, k], fn)
            l = np.linalg.norm(vn, axis=1, keepdims=True); l[l == 0] = 1
            vn = vn/l
        else:
            vn = None

        s0, s1, s2 = S[F[:, 0]], S[F[:, 1]], S[F[:, 2]]
        area = (s1[:,0]-s0[:,0])*(s2[:,1]-s0[:,1]) - (s2[:,0]-s0[:,0])*(s1[:,1]-s0[:,1])
        keep = area < -1e-9                          # back-face culling (CCW)
        if alpha < 1.0: keep = np.abs(area) > 1e-9
        idxs = np.nonzero(keep)[0]
        if len(idxs) == 0: return

        view_dir = cam.eye - (v0+v1+v2)/3.0
        vl = np.linalg.norm(view_dir, axis=1, keepdims=True); vl[vl==0]=1
        view_dir = view_dir/vl

        base = m.color
        for t in idxs:
            a, b, c = s0[t], s1[t], s2[t]
            minx = max(int(np.floor(min(a[0], b[0], c[0]))), 0)
            maxx = min(int(np.ceil (max(a[0], b[0], c[0]))), W-1)
            miny = max(int(np.floor(min(a[1], b[1], c[1]))), 0)
            maxy = min(int(np.ceil (max(a[1], b[1], c[1]))), H-1)
            if minx > maxx or miny > maxy: continue
            xs = np.arange(minx, maxx+1); ys = np.arange(miny, maxy+1)
            PX, PY = np.meshgrid(xs+0.5, ys+0.5)
            d = area[t]
            w0 = ((b[0]-a[0])*(PY-a[1]) - (PX-a[0])*(b[1]-a[1]))/d
            w1 = ((c[0]-b[0])*(PY-b[1]) - (PX-b[0])*(c[1]-b[1]))/d
            w2 = 1.0 - w0 - w1
            inside = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
            if not inside.any(): continue
            # baricentricas: w1->A, w2->B, w0->C  (por construccion)
            zz = w1*a[2] + w2*b[2] + w0*c[2]
            sub = zbuf[miny:maxy+1, minx:maxx+1]
            better = inside & (zz < sub)
            if not better.any(): continue

            if vn is not None:
                nA, nB, nC = vn[F[t,0]], vn[F[t,1]], vn[F[t,2]]
                N = (w1[..., None]*nA + w2[..., None]*nB + w0[..., None]*nC)
                nl = np.linalg.norm(N, axis=2, keepdims=True); nl[nl == 0] = 1
                N = N/nl
            else:
                N = np.broadcast_to(fn[t], (better.shape[0], better.shape[1], 3))

            Vd = view_dir[t]
            ndl = np.clip((N*self.light_dir).sum(-1), 0, 1)
            ndl2 = np.clip((N*self.light2).sum(-1), 0, 1)
            hvec = self.light_dir + Vd; hvec = hvec/np.linalg.norm(hvec)
            spec = np.clip((N*hvec).sum(-1), 0, 1)**28
            rim = 1.0 - np.clip(np.abs((N*Vd).sum(-1)), 0, 1)
            shade = self.ambient + 0.72*ndl + 0.20*ndl2
            rgb = base[None, None, :]*shade[..., None]
            rgb = rgb + 0.30*spec[..., None] + 0.055*(rim**3)[..., None]

            tgt = col[miny:maxy+1, minx:maxx+1]
            if alpha >= 1.0:
                tgt[better] = np.clip(rgb, 0, 1)[better]
                sub[better] = zz[better]
                idbuf[miny:maxy+1, minx:maxx+1][better] = mid
            else:
                tgt[better] = tgt[better]*(1-alpha) + np.clip(rgb,0,1)[better]*alpha

    # ------------------------------------------------------------------
    def _draw_shadow(self, col, cam, W, H):
        """Sombra blanda: proyecta los vertices al suelo y los difumina."""
        gz, L = self.ground_z, self.light_dir
        acc = np.zeros((H, W))
        for m in self.meshes:
            V = m.V
            t = (V[:, 2] - gz)/max(L[2], 1e-3)
            Pg = V - t[:, None]*L[None, :]
            Pg[:, 2] = gz
            S = self.project(Pg, cam, W, H)
            x = np.round(S[:, 0]).astype(int); y = np.round(S[:, 1]).astype(int)
            ok = (x >= 0) & (x < W) & (y >= 0) & (y < H) & (S[:, 2] > 0)
            if ok.any(): np.add.at(acc, (y[ok], x[ok]), 1.0)
        k = max(int(14*self.ss), 7)
        acc = _blur(np.minimum(acc, 1.0), k)
        acc = np.clip(acc*14.0, 0, 1)
        acc = _blur(acc, int(k*1.8))
        acc = _blur(acc, int(k*1.8))
        col *= (1.0 - 0.22*np.clip(acc*1.6, 0, 1)[..., None])


def _edges(idb):
    a = idb
    e = np.zeros(a.shape, bool)
    e[1:, :] |= a[1:, :] != a[:-1, :]
    e[:, 1:] |= a[:, 1:] != a[:, :-1]
    e[:-1, :] |= a[:-1, :] != a[1:, :]
    e[:, :-1] |= a[:, :-1] != a[:, 1:]
    e &= (a != 0)
    return e


def _blur(a, k):
    ker = np.ones(k)/k
    out = a.copy()
    out = np.apply_along_axis(lambda r: np.convolve(r, ker, 'same'), 1, out)
    out = np.apply_along_axis(lambda r: np.convolve(r, ker, 'same'), 0, out)
    return out


# ------------------------------------------------------------- anotacion ---

def _font(size, bold=False):
    cands = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold
        else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold
        else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for c in cands:
        try: return ImageFont.truetype(c, size)
        except Exception: pass
    return ImageFont.load_default()


class Annotator:
    """Dibuja cotas y etiquetas sobre la imagen renderizada."""
    def __init__(self, img, scene, cam):
        self.im = img.convert("RGB")
        self.d = ImageDraw.Draw(self.im)
        self.scene, self.cam = scene, cam
        self.k = 1.0/scene.ss

    def p(self, P3):
        S = self.scene.project(np.array([P3], float), self.cam,
                               self.scene.W*self.scene.ss, self.scene.H*self.scene.ss)[0]
        return (S[0]*self.k, S[1]*self.k)

    def dim(self, a3, b3, text, off=(0, -26), color=(20, 24, 32), size=17,
            ext=True, side=None):
        a, b = self.p(a3), self.p(b3)
        ox, oy = off
        A = (a[0]+ox, a[1]+oy); B = (b[0]+ox, b[1]+oy)
        if ext:
            self.d.line([a, A], fill=(120,126,138), width=1)
            self.d.line([b, B], fill=(120,126,138), width=1)
        self.d.line([A, B], fill=color, width=2)
        self._arrow(A, B, color); self._arrow(B, A, color)
        mx, my = (A[0]+B[0])/2, (A[1]+B[1])/2
        self.label((mx, my), text, size=size, anchor="mm", color=color)

    def bbox_screen(self, parts):
        V = np.vstack([p.V for p in parts])
        S = self.scene.project(V, self.cam, self.scene.W*self.scene.ss,
                               self.scene.H*self.scene.ss)*self.k
        return S[:, 0].min(), S[:, 1].min(), S[:, 0].max(), S[:, 1].max()

    def dim_h(self, a3, b3, y, text, color=(20, 24, 32), size=17, tick=7):
        """Cota horizontal trazada a la altura de pantalla y."""
        a, b = self.p(a3), self.p(b3)
        A, B = (a[0], y), (b[0], y)
        self.d.line([a, (a[0], y + np.sign(a[1]-y)*tick)], fill=(140,146,158), width=1)
        self.d.line([b, (b[0], y + np.sign(b[1]-y)*tick)], fill=(140,146,158), width=1)
        self.d.line([A, B], fill=color, width=2)
        self._arrow(A, B, color); self._arrow(B, A, color)
        self.label(((A[0]+B[0])/2, y), text, size=size, anchor="mm", color=color)

    def dim_v(self, a3, b3, x, text, color=(20, 24, 32), size=17, tick=7):
        """Cota vertical trazada en la coordenada de pantalla x."""
        a, b = self.p(a3), self.p(b3)
        A, B = (x, a[1]), (x, b[1])
        self.d.line([a, (x + np.sign(a[0]-x)*tick, a[1])], fill=(140,146,158), width=1)
        self.d.line([b, (x + np.sign(b[0]-x)*tick, b[1])], fill=(140,146,158), width=1)
        self.d.line([A, B], fill=color, width=2)
        self._arrow(A, B, color); self._arrow(B, A, color)
        self.label((x, (A[1]+B[1])/2), text, size=size, anchor="mm", color=color)

    def _arrow(self, tip, tail, color, L=9):
        v = np.array([tail[0]-tip[0], tail[1]-tip[1]], float)
        n = np.linalg.norm(v)
        if n < 1e-6: return
        v /= n; p = np.array([-v[1], v[0]])
        q1 = (tip[0]+v[0]*L+p[0]*3.2, tip[1]+v[1]*L+p[1]*3.2)
        q2 = (tip[0]+v[0]*L-p[0]*3.2, tip[1]+v[1]*L-p[1]*3.2)
        self.d.polygon([tip, q1, q2], fill=color)

    def label(self, xy, text, size=17, anchor="mm", color=(20,24,32),
              box=True, bg=(255,255,255), pad=4, bold=False):
        f = _font(size, bold)
        if box:
            bb = self.d.textbbox(xy, text, font=f, anchor=anchor)
            self.d.rounded_rectangle([bb[0]-pad, bb[1]-pad, bb[2]+pad, bb[3]+pad],
                                     radius=4, fill=bg, outline=(205,209,217))
        self.d.text(xy, text, font=f, fill=color, anchor=anchor)

    def leader(self, p3, xy_text, text, size=16, color=(20,24,32), dot=True):
        a = self.p(p3)
        self.d.line([a, xy_text], fill=(90,96,110), width=1)
        if dot: self.d.ellipse([a[0]-3, a[1]-3, a[0]+3, a[1]+3], fill=(200,60,50))
        anch = "lm" if xy_text[0] >= a[0] else "rm"
        off = 7 if anch == "lm" else -7
        self.label((xy_text[0]+off, xy_text[1]), text, size=size, anchor=anch, color=color)

    def title(self, text, sub=None):
        self.d.text((28, 22), text, font=_font(30, True), fill=(16,20,28))
        if sub:
            self.d.text((28, 60), sub, font=_font(17), fill=(96,104,120))

    def note(self, lines, xy=None, size=15, w=None):
        f = _font(size)
        x, y = xy or (28, self.im.height - 24 - len(lines)*(size+7))
        for ln in lines:
            self.d.text((x, y), ln, font=f, fill=(60,66,80)); y += size+7

    def save(self, path):
        self.im.save(path, quality=95)
        return path
