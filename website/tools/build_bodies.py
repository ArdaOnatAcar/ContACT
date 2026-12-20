"""Build the website's bodies in football kit from MakeHuman CC0 assets (run after build_heads.py).
usage: python build_bodies.py <dir with core/ and pack/> <output dir>"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_heads import *
PACK_CLOTHES = 'clothes'
BONES = ['root', 'armL', 'foreL', 'armR', 'foreR', 'legL', 'shinL', 'legR', 'shinR']
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
unitv = lambda v: v / np.linalg.norm(v)
def rot(a, b):
    a, b = unitv(a), unitv(b); v = np.cross(a, b); c = a @ b; K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + K + K @ K / (1 + c)

def armdist(P, S, E, H):
    'distance to the shoulder-elbow-fingertip line'
    P = np.atleast_2d(P); tip = H + unitv(H - E) * 2; out = []
    for A, Bb in ((S, E), (E, tip)):
        d = Bb - A; t = np.clip(((P - A) @ d) / (d @ d), 0, 1); out.append(np.linalg.norm(P - A - t[:, None] * d, axis=1))
    return np.minimum(*out)

def weights(P, J):
    W = np.zeros((len(P), 9))
    for s, k in (('l', 1), ('r', 3)):
        S, E, H = J[s + '-shoulder'], J[s + '-elbow'], J[s + '-hand']; d = unitv(E - S); q = P - S; a = q @ d; perp = np.linalg.norm(q - a[:, None] * d, axis=1)
        sg = 1 if s == 'l' else -1
        up = sm(-.35, .55, a) * np.where(a > 1.1, armdist(P, S, E, H) < 1.15, sm(1.15, .75, perp)) * (P[:, 0] * sg > .9) * (P[:, 1] > .2 + 0 * P[:, 1])
        d2 = unitv(H - E); bis = unitv(d + d2); e = (P - E) @ bis; lo = sm(-.22, .22, e) * (up > .5)
        W[:, k] = up * (1 - lo); W[:, k + 1] = up * lo
    for s, k in (('l', 5), ('r', 7)):
        sg = 1 if s == 'l' else -1; T, K = J[s + '-upper-leg'], J[s + '-knee']
        side = sm(-.12, .12, P[:, 0] * sg); up = sm(T[1] + .55, T[1] - .75, P[:, 1]) * side * (1 - W[:, 1:5].sum(1)); lo = sm(K[1] + .3, K[1] - .3, P[:, 1])
        W[:, k] = up * (1 - lo); W[:, k + 1] = up * lo
    W[:, 0] = np.clip(1 - W.sum(1), 0, 1); return W / W.sum(1, keepdims=True)

def relax(V, faces, it, lam=.5):
    nb = {}
    for f in faces:
        for a, b in zip(f, f[1:] + f[:1]): nb.setdefault(a, set()).add(b); nb.setdefault(b, set()).add(a)
    V = V.copy(); ks = list(nb)
    for _ in range(it):
        m = np.array([V[list(nb[k])].mean(0) for k in ks]); V[ks] += lam * (m - V[ks])
    return V

def body(id, macro):
    B = V0 + macro; J = {s + '-' + n: joint(B, s + '-' + n) for s in 'lr' for n in ('shoulder', 'elbow', 'hand', 'upper-leg', 'knee', 'ankle')}
    J0 = {s + '-' + n: joint(V0, s + '-' + n) for s in 'lr' for n in ('shoulder', 'elbow', 'hand', 'upper-leg', 'knee', 'ankle')}
    shoe = Proxy('clothes', 'shoes06'); SV = shoe.fit(B)
    tights = [[v for v, _ in f] for f in GROUPS['helper-tights']]; skin = [[v for v, _ in f] for f in GROUPS['body']]
    R = V0
    def armt(p):  # 0 shoulder .. 1 elbow .. 2 wrist, -1 when not an arm
        s = 'l' if p[0] > 0 else 'r'; S, E, H = (J0[s + '-' + k] for k in ('shoulder', 'elbow', 'hand')); d = E - S; a = (p - S) @ d / (d @ d)
        per = np.linalg.norm(p - S - a * d)
        if abs(p[0]) < 1.75 or armdist(p, S, E, H)[0] > 1.05: return -1
        e = (p - E) @ unitv(unitv(d) + unitv(H - E))
        return a if e < 0 else 1 + max(0, (p - E) @ (H - E) / ((H - E) @ (H - E)))
    legt = lambda p: (J0['l-upper-leg'][1] - p[1]) / (J0['l-upper-leg'][1] - J0['l-knee'][1])   # 1 at the knee, ~1.95 at the ankle
    # distance (dm) to the hems: negative is cut away on the website, which gives smooth edges
    along = np.array([(p - J0[s + '-shoulder']) @ (J0[s + '-elbow'] - J0[s + '-shoulder']) for p in R for s in ['l' if p[0] > 0 else 'r']]) / np.linalg.norm(J0['l-elbow'] - J0['l-shoulder'])
    AT = np.array([armt(p) for p in R]); LT = np.array([legt(p) for p in R]); leg = J0['l-upper-leg'][1] - J0['l-knee'][1]
    EDGE = dict(shirt=np.minimum(np.where(AT >= 0, 99, (.1 - LT) * leg), np.where(AT >= 0, 1.62 - along, 99)), shorts=(.72 - LT) * leg, socks=(LT - 1.2) * leg)
    reg = dict(shirt=[], arms=[], shorts=[], legs=[], socks=[])
    for f in tights:
        p = R[f].mean(0); a = armt(p); l = legt(p)
        if a >= 0:
            if max(EDGE['shirt'][f]) > 0: reg['shirt'].append(f)
            if .42 < a: reg['arms'].append(f)
            continue
        if max(NECK[f]) <= 0: continue
        if max(EDGE['shirt'][f]) > 0: reg['shirt'].append(f)
        if -.3 < l and max(EDGE['shorts'][f]) > 0: reg['shorts'].append(f)
        if .5 < l < 1.28: reg['legs'].append(f)
        if max(EDGE['socks'][f]) > 0 and l < 1.9: reg['socks'].append(f)
    hands = [f for f in skin if armt(R[f].mean(0)) > 1.86]
    allT = np.array([t for f in tights for t in ((f[0], f[k], f[k + 1]) for k in range(1, len(f) - 1))]); N = vnormals(B, allT)
    at = np.array([armt(p) for p in R]); lt = np.array([legt(p) for p in R])
    def puffed(faces, amount, it):
        P = B + N * amount[:, None]; return relax(P, faces, it)
    flat = B + N * .1
    shirt = puffed(reg['shirt'], np.where(at >= 0, .10 + .12 * np.clip(at / .66, 0, 1), .10 + .11 * sm(-.9, .1, lt)), 4)
    k = sm(.2, .9, NECK)[:, None] * 1.0; shirt = np.where(AT[:, None] >= 0, shirt, shirt * k + flat * (1 - k))  # keep the collar on the neck
    shorts = puffed(reg['shorts'], .07 + .2 * sm(.1, .78, lt), 4)
    socks = puffed(reg['socks'], np.full(NV, .035), 0)
    parts = [('shirt', shirt, reg['shirt']), ('arms', B, reg['arms']), ('shorts', shorts, reg['shorts']), ('legs', B, reg['legs']), ('socks', socks, reg['socks']), ('hands', B, hands), ('boots', SV, [[v for v, _ in f] for f in shoe.faces if max(SV[v][1] for v, _ in f) < J['l-ankle'][1] + .35])]
    # arms down: rest pose the site animates from
    xfm = {}
    for s, k, sg in (('l', 1, 1), ('r', 3, -1)):
        S, E, H = J[s + '-shoulder'], J[s + '-elbow'], J[s + '-hand']; A = rot(E - S, np.array([sg * .13, -1, -.03])); E2 = S + A @ (E - S); F = rot(H - E, np.array([sg * .05, -1, .14])); H2 = E2 + F @ (H - E)
        xfm[k] = (A, S, S); xfm[k + 1] = (F, E, E2); J[s + '-elbow2'] = E2; J[s + '-hand2'] = H2
    c, hs = centre(B); y0 = SV[:, 1].min(); sB = 2.5 / (c[1] - y0); nk = joint(B, 'neck'); o = np.array([0, y0, nk[2]]); T = lambda p: (p - o) * sB
    g = GLB(); tot = 0
    for name, P, faces in parts:
        W = weights(P, J) if name != 'boots' else np.eye(9)[np.where(P[:, 0] > 0, 6, 8)]
        if name in ('arms', 'hands'):  # never tied to the body
            left = P[:, 0] > 0; W[:, 0] = 0; W[:, 5:] = 0; z = W.sum(1) < .5; W[z] = 0; W[z & left, 2] = 1; W[z & ~left, 4] = 1; W /= W.sum(1, keepdims=True)
            if name == 'hands': W[:] = 0; W[left, 2] = 1; W[~left, 4] = 1
        Q = np.zeros_like(P); rest = W.copy()
        for b in range(9):
            M = xfm.get(b); Q += W[:, b:b + 1] * ((P - M[1]) @ M[0].T + M[2] if M else P)
        ft = [[(v, 0) for v in f] for f in faces]
        def ex(Qn, Nn, key, order, W=W): return {}
        emit(g, name, Q, None, ft, (o, sB)); add_edge(g, ft, EDGE.get(name, np.full(len(P), 9.))); pr = g.meshes[-1]['primitives'][0]
        # same vertex order as emit()
        seen = {}; 
        for t in tris(ft):
            for vt in t: seen.setdefault(vt, len(seen))
        vi = np.array([v for v, _ in seen]); w4 = np.argsort(-W[vi], axis=1)[:, :4]; ww = np.take_along_axis(W[vi], w4, 1); ww /= ww.sum(1, keepdims=True)
        pr['attributes']['JOINTS_0'] = g.accessor(bufferView=g.view(w4.astype(np.uint8).tobytes(), 34962), componentType=5121, count=len(vi), type='VEC4')
        pr['attributes']['WEIGHTS_0'] = g.floats(ww); tot += len(vi)
    chest = shirt[[v for f in reg['shirt'] for v in f]]; front = lambda y: float(T(np.array([0, 0, chest[(abs(chest[:, 0]) < .5) & (abs(chest[:, 1] - y) < .35)][:, 2].max()]))[2])
    ys = J['l-shoulder'][1]
    g.nodes[0]['extras'] = {'bones': BONES, 'joints': {k: T(J[v]).tolist() for k, v in dict(armL='l-shoulder', foreL='l-elbow2', handL='l-hand2', armR='r-shoulder', foreR='r-elbow2', handR='r-hand2', legL='l-upper-leg', shinL='l-knee', legR='r-upper-leg', shinR='r-knee').items()},
        'neck': T(nk).tolist(), 'unit': sB, 'chest': [float(T(np.array([0, ys - .9, 0]))[1]), front(ys - .9)]}
    g.save(f'{OUT}/body-{id}.glb'); print(id, 'verts', tot, os.path.getsize(f'{OUT}/body-{id}.glb') // 1024, 'KB', {k: len(v) for k, v in reg.items()}, 'hands', len(hands), g.nodes[0]['extras'])

body('m', mix(caucasian_male=1.0)); body('f', mix(caucasian_female=1.0))
