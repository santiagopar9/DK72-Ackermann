"""Validacion de mallas para impresion 3D: estanqueidad, normales y volumen."""
import numpy as np


def weld(V, F, tol=1e-6):
    """Une vertices coincidentes (necesario para evaluar la topologia)."""
    key = np.round(V/tol).astype(np.int64)
    _, idx, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    return V[idx], inv[F]


def check(meshes, name="", tol=1e-6):
    """Devuelve un informe de calidad de la malla combinada."""
    Vs, Fs, off = [], [], 0
    for m in meshes:
        Vs.append(m.V); Fs.append(m.F + off); off += len(m.V)
    V = np.vstack(Vs); F = np.vstack(Fs)
    Vw, Fw = weld(V, F, tol)

    # triangulos degenerados
    a, b, c = Vw[Fw[:, 0]], Vw[Fw[:, 1]], Vw[Fw[:, 2]]
    area = 0.5*np.linalg.norm(np.cross(b-a, c-a), axis=1)
    degen = int((area < 1e-9).sum())
    Fk = Fw[area >= 1e-9]

    # aristas: cada arista debe aparecer exactamente 2 veces (1 en cada sentido)
    E = np.vstack([Fk[:, [0, 1]], Fk[:, [1, 2]], Fk[:, [2, 0]]])
    Es = np.sort(E, axis=1)
    uniq, cnt = np.unique(Es, axis=0, return_counts=True)
    borde = int((cnt == 1).sum())
    nomanif = int((cnt > 2).sum())

    # coherencia de orientacion: cada arista interna una vez en cada sentido
    dir_key = E[:, 0].astype(np.int64)*(len(Vw)+1) + E[:, 1]
    rev_key = E[:, 1].astype(np.int64)*(len(Vw)+1) + E[:, 0]
    s = set(dir_key.tolist())
    invertidas = int(sum(1 for k in dir_key.tolist() if k in s and False))  # placeholder
    dup_dir = len(dir_key) - len(set(dir_key.tolist()))

    # volumen con signo (positivo => normales hacia afuera)
    a, b, c = Vw[Fk[:, 0]], Vw[Fk[:, 1]], Vw[Fk[:, 2]]
    vol = float(np.sum(np.einsum('ij,ij->i', a, np.cross(b, c)))/6.0)

    return dict(nombre=name, vertices=len(Vw), triangulos=len(Fk),
                degenerados=degen, aristas_de_borde=borde,
                aristas_no_manifold=nomanif, aristas_duplicadas=dup_dir,
                volumen_mm3=round(vol, 1),
                estanca=(borde == 0 and nomanif == 0 and dup_dir == 0),
                normales_ok=(vol > 0))


def fmt(r):
    ok = "OK " if (r['estanca'] and r['normales_ok'] and r['degenerados'] == 0) else "AVISO"
    return (f"{ok:5s} {r['nombre']:26s} tri={r['triangulos']:6d} "
            f"borde={r['aristas_de_borde']:5d} nomanif={r['aristas_no_manifold']:4d} "
            f"dup={r['aristas_duplicadas']:5d} degen={r['degenerados']:4d} "
            f"vol={r['volumen_mm3']:>12,.0f} mm3")
