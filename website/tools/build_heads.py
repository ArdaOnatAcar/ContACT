"""Build the website's head models from MakeHuman CC0 assets.
usage: python build_heads.py <dir with core/ and pack/> <output dir>"""
import sys, json, struct, os
import numpy as np
from PIL import Image
from scipy.spatial import Delaunay
D, OUT = sys.argv[1:3]
DATA = D + '/core'; PACK = D + '/pack'

def load_obj(path):
    V, T, G, g = [], [], {}, 'default'
    for l in open(path, encoding='utf-8', errors='ignore'):
        p = l.split()
        if not p: continue
        if p[0] == 'v': V.append([float(x) for x in p[1:4]])
        elif p[0] == 'vt': T.append([float(x) for x in p[1:3]])
        elif p[0] in 'go' and len(p) > 1: g = p[1]
        elif p[0] == 'f': G.setdefault(g, []).append([(int(x.split('/')[0]) - 1, int(x.split('/')[1]) - 1 if '/' in x and x.split('/')[1] else 0) for x in p[1:]])
    return np.array(V), np.array(T or [[0, 0]]), G

V0, VT, GROUPS = load_obj(DATA + '/3dobjs/base.obj')
NV = len(V0)
def target(path):
    d = np.zeros((NV, 3))
    for l in open(DATA + '/targets/' + path + '.target', encoding='utf-8', errors='ignore'):
        if l[0] in '#\n': continue
        p = l.split(); d[int(p[0])] = [float(x) for x in p[1:4]]
    return d
def unit(*names):
    d = np.zeros((NV, 3))
    for n, w in names:
        if '*' in n: d += w * (unit((n.replace('*', 'left'), 1)) + unit((n.replace('*', 'right'), 1)))
        else: d += w * target('expression/units/caucasian/' + n)
    return d
MORPHS = {
    'blink': unit(('eye-*-closure', 1.0)),
    'wide': unit(('eye-*-opened-up', 1.5)),
    'squint': unit(('eye-*-slit', 1.0)),
    'browUp': unit(('eyebrows-*-up', 1.2), ('eyebrows-*-extern-up', .8)),
    'browDown': unit(('eyebrows-*-down', 1.2)),
    'browPain': unit(('eyebrows-*-inner-up', 1.7), ('eyebrows-*-down', .25)),
    'mouthOpen': unit(('mouth-open', 1.0)),
    'mouthWide': unit(('mouth-retraction', 1.0)),
    'pucker': unit(('mouth-pursing', 1.0)),
    'smile': unit(('mouth-corner-puller', 1.0)),
    'frown': unit(('mouth-depression', 1.0)),
    'sneer': unit(('nose-*-elevation', 1.0), ('mouth-upward-retraction', .5)),
}
# puffed cheeks (no MakeHuman target): push the cheek area outwards
puff = np.zeros((NV, 3))
for s in (1, -1):
    c = np.array([s * .48, 6.72, 1.12]); r = np.linalg.norm(V0 - c, axis=1); w = np.clip(1 - r / .42, 0, 1); w = w * w * (3 - 2 * w)
    puff += w[:, None] * np.array([s * .13, 0, .07])
puff[NV and 13380:] = 0
MORPHS['puff'] = puff

def mix(**k):
    return sum(w * target('macrodetails/%s-young' % n.replace('_', '-')) for n, w in k.items())

def vnormals(V, F):
    n = np.zeros_like(V)
    for f in F:   # triangles array
        pass
    tri = F; a, b, c = V[tri[:, 0]], V[tri[:, 1]], V[tri[:, 2]]
    fn = np.cross(b - a, c - a)
    for k in range(3): np.add.at(n, tri[:, k], fn)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)

def tris(faces):
    out = []
    for f in faces:
        for k in range(1, len(f) - 1): out.append((f[0], f[k], f[k + 1]))
    return out

class Proxy:
    """A MakeHuman .mhclo mesh that follows the base mesh."""
    def __init__(s, folder, name):
        s.dir = f'{PACK}/{folder}/{name}'
        s.V, s.T, G = load_obj(f'{s.dir}/{name}.obj')
        s.faces = [f for g in G.values() for f in g]
        s.scale = {}; rows = []; on = False
        for l in open(f'{s.dir}/{name}.mhclo', encoding='utf-8', errors='ignore'):
            p = l.split()
            if not p or l[0] == '#': continue
            if p[0] in ('x_scale', 'y_scale', 'z_scale'): s.scale['xyz'.index(p[0][0])] = (int(p[1]), int(p[2]), float(p[3]))
            elif p[0] == 'verts': on = True
            elif on and (p[0].lstrip('-').isdigit()):
                if len(rows) == len(s.V): break
                if len(p) == 1: rows.append([int(p[0])] * 3 + [1, 0, 0, 0, 0, 0])
                else: rows.append([int(x) for x in p[:3]] + [float(x) for x in p[3:9]] + [0] * (9 - len(p)))
            elif len(p) >= 9 and p[0].isdigit(): pass
            if not on and len(p) >= 9 and p[0].isdigit():
                rows.append([int(x) for x in p[:3]] + [float(x) for x in p[3:9]])
        assert len(rows) == len(s.V), (name, len(rows), len(s.V))
        r = np.array(rows, float); s.i = r[:, :3].astype(int); s.w = r[:, 3:6]; s.o = r[:, 6:9]
    def fit(s, B):
        sc = np.array([abs(B[s.scale[k][0]][k] - B[s.scale[k][1]][k]) / s.scale[k][2] if k in s.scale else 1 for k in range(3)])
        return (B[s.i] * s.w[..., None]).sum(1) + s.o * sc
    def delta(s, d): return (d[s.i] * s.w[..., None]).sum(1)

# ------------------------------------------------------------------ atlas
AW, AH = 1024, 1700
#           u0    v0    u1     v1      x    y   rot
ISLANDS = [((.625, 0.0, 1.0, .83), (0, 0, 768, 1700), False),
           ((.008, .540, .080, .640), (800, 20, 147, 205), False),
           ((.083, .540, .155, .640), (800, 240, 147, 205), False),
           ((.195, .800, .565, .990), (790, 470, 215, 530), True)]
def remap(uv):
    for (u0, v0, u1, v1), (x, y, w, h), rot in ISLANDS:
        if u0 <= uv[0] <= u1 and v0 <= uv[1] <= v1:
            a = (uv[0] - u0) / (u1 - u0); b = 1 - (uv[1] - v0) / (v1 - v0)   # image coords, y down
            if rot: a, b = 1 - b, a
            return ((x + a * w) / AW, (y + b * h) / AH)
    raise ValueError(uv)
def atlas(src, dst, grade=None):
    im = Image.open(src).convert('RGB'); W, H = im.size; out = Image.new('RGB', (AW, AH), im.getpixel((int(W * .82), int(H * .45))))
    for (u0, v0, u1, v1), (x, y, w, h), rot in ISLANDS:
        c = im.crop((int(u0 * W), int((1 - v1) * H), int(u1 * W), int((1 - v0) * H)))
        if rot: c = c.transpose(Image.ROTATE_270)
        out.paste(c.resize((w, h), Image.LANCZOS), (x, y))
    out.save(dst, 'WEBP', quality=84, method=6)
    c = np.asarray(out.crop((250, 560, 520, 640))).reshape(-1, 3).mean(0); return '#%02x%02x%02x' % tuple(int(q) for q in c)

# ------------------------------------------------------------------ glb
class GLB:
    def __init__(s): s.bin = b''; s.views = []; s.acc = []; s.meshes = []; s.nodes = []
    def view(s, data, tgt=None, stride=None):
        while len(s.bin) % 4: s.bin += b'\0'
        v = {'buffer': 0, 'byteOffset': len(s.bin), 'byteLength': len(data)}
        if tgt: v['target'] = tgt
        if stride: v['byteStride'] = stride
        s.bin += data; s.views.append(v); return len(s.views) - 1
    def accessor(s, **a): s.acc.append(a); return len(s.acc) - 1
    def floats(s, a, mm=False):
        a = np.asarray(a, np.float32); d = dict(bufferView=s.view(a.tobytes(), 34962), componentType=5126, count=len(a), type={2: 'VEC2', 3: 'VEC3', 4: 'VEC4'}[a.shape[1]])
        if mm: d['min'] = a.min(0).tolist(); d['max'] = a.max(0).tolist()
        return s.accessor(**d)
    def sparse(s, a):
        a = np.asarray(a, np.float32); idx = np.where(np.abs(a).max(1) > 4e-4)[0]
        d = dict(componentType=5126, count=len(a), type='VEC3', min=a.min(0).tolist(), max=a.max(0).tolist())
        if len(idx): d['sparse'] = dict(count=len(idx), indices=dict(bufferView=s.view(idx.astype(np.uint16).tobytes()), componentType=5123), values=dict(bufferView=s.view(a[idx].tobytes())))
        return s.accessor(**d)
    def mesh(s, name, pos, nor, uv, idx, morphs=None, color=None, extras=None, translation=None):
        assert len(pos) < 65535
        at = {'POSITION': s.floats(pos, True), 'NORMAL': s.floats(nor)}
        if uv is not None: at['TEXCOORD_0'] = s.floats(uv)
        if color is not None: at['COLOR_0'] = s.floats(color)
        ii = np.asarray(idx, np.uint16).ravel()
        pr = {'attributes': at, 'indices': s.accessor(bufferView=s.view(ii.tobytes(), 34963), componentType=5123, count=len(ii), type='SCALAR')}
        m = {'name': name, 'primitives': [pr]}; ex = dict(extras or {})
        if morphs:
            pr['targets'] = [{'POSITION': s.sparse(dp), 'NORMAL': s.sparse(dn)} for dp, dn in morphs.values()]
            m['weights'] = [0] * len(morphs); ex['targetNames'] = list(morphs)
        if ex: m['extras'] = ex
        s.meshes.append(m); n = {'name': name, 'mesh': len(s.meshes) - 1}
        if translation is not None: n['translation'] = [float(x) for x in translation]
        s.nodes.append(n)
    def save(s, path):
        while len(s.bin) % 4: s.bin += b'\0'
        j = json.dumps({'asset': {'version': '2.0', 'generator': 'contact heads', 'copyright': 'MakeHuman assets, CC0 1.0'}, 'scene': 0, 'scenes': [{'nodes': list(range(len(s.nodes)))}], 'nodes': s.nodes, 'meshes': s.meshes, 'accessors': s.acc, 'bufferViews': s.views, 'buffers': [{'byteLength': len(s.bin)}]}, separators=(',', ':')).encode()
        j += b' ' * (-len(j) % 4)
        open(path, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(j) + len(s.bin)) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(s.bin), 0x004E4942) + s.bin)

def centre(B):
    'face centre and scale that put every head in the same place on the site'
    jl, jr = joint(B, 'l-eye'), joint(B, 'r-eye'); body = GROUPS['body']; ref = V0[:, 1]
    top = B[[v for f in body if min(ref[v] for v, _ in f) > 5.75 for v, _ in f]][:, 1].max()
    chin = B[np.argmin(np.where((np.arange(NV) < 13380) & (np.abs(V0[:, 0]) < .06) & (V0[:, 2] > 1.25) & (V0[:, 1] > 6.1), V0[:, 1], 99))]
    s = 2.06 / (top - chin[1]); mid = (jl + jr) / 2
    return np.array([0, mid[1] - .12 / s, mid[2] - .62 / s]), s
def joint(B, n): return B[np.unique([v for f in GROUPS['joint-' + n] for v, _ in f])].mean(0)

def emit(glb, name, P, T, faces, xf, deltas=None, uvmap=None, color=None, extras=None, pivot=None, flip=True):
    """P: positions per source vertex (MakeHuman space); deltas: {name: array}"""
    tr = tris(faces); key = {}; order = []
    idx = []
    for t in tr:
        for vt in t:
            if vt not in key: key[vt] = len(order); order.append(vt)
            idx.append(key[vt])
    vi = np.array([o[0] for o in order]); ti = [o[1] for o in order]
    used = np.array([[a[0] for a in t] for t in tr])
    c, s = xf; Q = (P - c) * s
    N = vnormals(Q, used)
    uv = None
    if T is not None: uv = np.array([uvmap(T[i]) if uvmap else (T[i][0], 1 - T[i][1]) for i in ti])
    m = None
    if deltas:
        m = {}
        for k, d in deltas.items():
            N2 = vnormals(Q + d * s, used); m[k] = ((d * s)[vi], (N2 - N)[vi])
    pos = Q[vi]
    if pivot is not None: pos = pos - pivot
    glb.mesh(name, pos, N[vi], uv, idx, m, color[vi] if color is not None else None, extras(Q, N, key, order) if extras else None, pivot)
    return Q, N

REGIONS = ['brows', 'eyes', 'mouth', 'cheeks', 'jaw', 'head']
def landmarks(eyeL, mouth, chinY):
    def f(Q, N, key, order):
        first = {}
        for k, o in enumerate(order): first.setdefault(o[0], k)
        cand = np.array([v for v in first if N[v][2] > .12 and Q[v][1] > chinY - .06 and Q[v][1] < .92 and Q[v][2] > mouth[2] - 1.05])
        # keep only the outer surface (drop mouth cavity / eye sockets)
        ok = []
        for v in cand:
            near = cand[(np.abs(Q[cand][:, 0] - Q[v][0]) < .05) & (np.abs(Q[cand][:, 1] - Q[v][1]) < .05)]
            if Q[v][2] > Q[near][:, 2].max() - .09: ok.append(v)
        cand = np.array(ok); C = Q[cand]; pick = []; reg = []
        def near(x, y, r):
            d = np.hypot(C[:, 0] - x, C[:, 1] - y); v = int(cand[np.argmin(d)])
            if v not in pick: pick.append(v); reg.append(r)
        ex, ey = eyeL[0], eyeL[1]
        for s in (1, -1):
            for a in np.linspace(0, 2 * np.pi, 12, endpoint=False): near(s * (ex + .02 + .185 * np.cos(a)), ey + .095 * np.sin(a), 1)
            for u in np.linspace(-.17, .2, 5): near(s * (ex + u), ey + .23 + .035 * (1 - (u / .2) ** 2), 0)
            for u in np.linspace(-.15, .17, 4): near(s * (ex + u), ey + .31, 0)
        for rr, (rx, ry) in enumerate(((.3, .135), (.2, .05))):
            for a in np.linspace(0, 2 * np.pi, 14 if rr == 0 else 10, endpoint=False): near(rx * np.cos(a), mouth[1] + ry * np.sin(a), 2)
        for y in np.linspace(mouth[1] + .24, ey + .05, 6): near(0, y, 5)
        for s in (1, -1): near(s * .16, mouth[1] + .28, 5); near(s * .09, mouth[1] + .22, 5)
        # fill the rest evenly
        P = Q[pick]; dmin = np.min(np.linalg.norm(C[:, None] - P[None], axis=2), axis=1)
        while len(pick) < 235:
            k = int(np.argmax(dmin))
            if dmin[k] < .1: break
            p = C[k]; pick.append(int(cand[k]))
            ax, y = abs(p[0]), p[1]
            reg.append(4 if y < mouth[1] - .2 else 3 if ax > .25 and mouth[1] - .2 <= y < ey - .12 else 5)
            dmin = np.minimum(dmin, np.linalg.norm(C - p, axis=1))
        P = Q[pick]; ang = np.arctan2(P[:, 0], P[:, 2] + .25); tri = Delaunay(np.c_[ang, P[:, 1] * .95]).simplices; E = set()
        for t in tri:
            for a, b in ((0, 1), (1, 2), (2, 0)):
                i, j = sorted((int(t[a]), int(t[b])))
                if np.linalg.norm(P[i] - P[j]) < .36: E.add((i, j))
        print('   landmarks', len(pick), 'edges', len(E))
        return {'landmarks': {'v': [first[v] for v in pick], 'r': reg, 'e': [x for e in sorted(E) for x in e], 'regions': REGIONS}}
    return f

def neckedge(P):
    'distance below a tilted crew-neck line (x1.5 dm, for a slim collar); the website cuts the cloth where this reaches 0'
    return (5.95 - (P[:, 2] + .3) * .33 - P[:, 1]) * 1.5 + .5 * (np.minimum(np.abs(P[:, 0]), 1.5) / .85) ** 3  # rounded, never opens beyond the neck
NECK = neckedge(V0)
def add_edge(g, faces, edge):
    'store hem distance, collar plane and |x| on the mesh written last; the website combines them per pixel'
    seen = {}
    for t in tris(faces):
        for vt in t: seen.setdefault(vt, len(seen))
    vi = [v for v, _ in seen]; plane = (5.95 - (V0[:NV, 2] + .3) * .33 - V0[:NV, 1]) * 1.5
    e = np.stack([edge[vi], plane[vi], np.abs(V0[:NV, 0])[vi]] if len(edge) == NV else [edge[vi], np.full(len(vi), 9.), np.full(len(vi), 9.)], 1).astype(np.float32); pr = g.meshes[-1]['primitives'][0]
    pr['attributes']['_EDGE'] = g.accessor(bufferView=g.view(e.tobytes(), 34962), componentType=5126, count=len(e), type='VEC3')
def collar(f): return max(V0[v][1] for v, _ in f) > 5.72 and np.mean([np.hypot(V0[v][0], V0[v][2] - .1) for v, _ in f]) < 1.25

def build(id, macro, skin, hair, brow, eyes, lash='eyelashes01', bust=True, shape=None):
    print(id)
    B = V0 + macro + (shape if shape is not None else 0)
    jl = B[np.unique([v for f in GROUPS['joint-l-eye'] for v, _ in f])].mean(0)
    jr = B[np.unique([v for f in GROUPS['joint-r-eye'] for v, _ in f])].mean(0)
    body = GROUPS['body']
    ref = V0[:, 1]   # cut in the unmodified mesh so every identity keeps the same topology
    headF = [f for f in body if min(ref[v] for v, _ in f) > 5.2 and min(NECK[v] for v, _ in f) < .3]
    top = B[[v for f in headF for v, _ in f]][:, 1].max()
    lo = B[np.unique([v for f in GROUPS['helper-lower-teeth'] for v, _ in f])]
    chin = B[np.argmin(np.where((np.arange(NV) < 13380) & (np.abs(V0[:, 0]) < .06) & (V0[:, 2] > 1.25) & (V0[:, 1] > 6.1), V0[:, 1], 99))]
    s = 2.06 / (top - chin[1]); mid = (jl + jr) / 2
    c = np.array([0, mid[1] - .12 / s, mid[2] - .62 / s]); xf = (c, s)
    g = GLB()
    eL, eR = (jl - c) * s, (jr - c) * s
    lipv = [v for v in range(13380) if abs(V0[v][0]) < .03 and 6.5 < V0[v][1] < 6.8 and V0[v][2] > 1.5]
    mouth = (B[lipv].mean(0) - c) * s; cy = (chin[1] - c[1]) * s
    print('   scale %.2f eye %s mouth %s chin %.2f top %.2f' % (s, eL.round(2), mouth.round(2), cy, (top - c[1]) * s))
    lm = landmarks(eL, mouth, cy); neck = ((joint(B, 'neck') - c) * s).tolist()
    emit(g, 'skin', B, VT, headF, xf, MORPHS, remap, extras=lambda *a: {**lm(*a), 'neck': neck, 'unit': s}); add_edge(g, headF, np.full(NV, 9.))
    for folder, name, out in (('teeth', 'teeth_base', 'teeth'), ('tongue', 'tongue01', 'tongue'), ('eyelashes', lash, 'lashes'), ('eyebrows', brow, 'brows')) + ((('hair', hair, 'hair'),) if hair else ()):
        p = Proxy(folder, name); dl = None
        if out != 'hair': dl = {k: p.delta(d) for k, d in MORPHS.items()}
        if out == 'tongue':  # the tongue lies in the lower jaw and moves with it
            jaw = np.unique([v for f in GROUPS['helper-lower-teeth'] for v, _ in f])
            def drop(d): m = d[jaw].mean(0); return m + max(0, -m[1]) * np.array([0, -.6, -1.1])  # and back, behind the teeth
            dl = {k: np.repeat(drop(d)[None], len(p.fit(B)), 0) for k, d in MORPHS.items()}
        emit(g, out, p.fit(B), p.T, p.faces, xf, dl)
    p = Proxy('eyes', 'high-poly') if os.path.exists(PACK + '/eyes/high-poly/high-poly.mhclo') else None
    E = p.fit(B)
    for nm, sg, pv in (('eyeL', 1, eL), ('eyeR', -1, eR)):
        fs = [f for f in p.faces if E[f[0][0]][0] * sg > 0]
        P = (E - c) * s; m = P[np.unique([v for f in fs for v, _ in f])]; pv = (m.min(0) + m.max(0)) / 2
        emit(g, nm, E, p.T, fs, xf, pivot=pv)
    if bust:
        fs = [f for f in GROUPS['helper-tights'] if min(ref[v] for v, _ in f) > 3.9 and max(abs(V0[v][0]) for v, _ in f) < 2.6 and max(NECK[v] for v, _ in f) > 0]
        tr = np.array([[a[0] for a in t] for t in tris(fs)]); n = vnormals(B, tr); P = B + n * .1
        Q = (P - c) * s; col = np.ones((NV, 4)); r = np.hypot(Q[:, 0] * .78, np.minimum(Q[:, 1] + 1.5, 0) * 1.25)
        col[:, 3] = np.clip((1.75 - r) / .75, 0, 1)
        emit(g, 'bust', P, None, fs, xf, color=col); add_edge(g, fs, np.full(NV, 9.))
    g.save(f'{OUT}/{id}.glb')
    tone = atlas(f'{PACK}/skins/{skin}', f'{OUT}/{id}-skin.webp')
    print('   skin tone', tone, 'glb %d KB, skin %d KB' % (os.path.getsize(f'{OUT}/{id}.glb') // 1024, os.path.getsize(f'{OUT}/{id}-skin.webp') // 1024))

def tex(src, dst, size, q=85, crop=None):
    im = Image.open(PACK + '/' + src); im = im.convert('RGBA' if im.mode in ('RGBA', 'LA', 'P') else 'RGB')
    im.thumbnail((size, size), Image.LANCZOS); im.save(f'{OUT}/{dst}.webp', 'WEBP', quality=q, method=6, alpha_quality=90); print(dst, im.size, im.mode, os.path.getsize(f'{OUT}/{dst}.webp') // 1024, 'KB')

def main():
    os.makedirs(OUT, exist_ok=True)
    build('deniz', mix(caucasian_male=.8, african_male=.1, asian_male=.1), 'young_caucasian_male2/young_lightskinned_male_diffuse2.png', 'short02', 'eyebrow001', 'brown')
    build('malik', mix(african_male=1.0), 'young_african_male/young_darkskinned_male_diffuse.png', 'afro01', 'eyebrow012', 'brown')
    build('kenji', mix(asian_male=.65, caucasian_male=.35), 'young_asian_male/young_lightskinned_male_diffuse3.png', 'short01', 'eyebrow001', 'brown')
    build('marco', mix(caucasian_male=1.0), 'middleage_caucasian_male/' + [f for f in os.listdir(PACK + '/skins/middleage_caucasian_male') if f.endswith('.png')][0], 'short04', 'eyebrow008', 'grey')
    build('ada', mix(caucasian_female=.8, asian_female=.2), 'young_caucasian_female/young_lightskinned_female_diffuse.png', 'ponytail01', 'eyebrow010', 'green')
    for h, f in (('short02', 'short02_diffuse'), ('short01', 'short01_diffuse'), ('short04', 'short04_diffuse'), ('afro01', 'afro_diffuse'), ('ponytail01', 'ponytail01_diffuse')): tex(f'hair/{h}/{f}.png', 'hair-' + h, 1024)
    for b in ('012', '001', '008', '010'): tex(f'eyebrows/eyebrow{b}/eyebrow{b}.png', 'brow-' + b, 512)
    tex('eyelashes/eyelashes01/eyelashes01.png', 'lashes', 512); tex('teeth/teeth_base/teeth.png', 'teeth', 512); tex('tongue/tongue01/tongue01_diffuse.png', 'tongue', 256)
    for e in ('brown', 'grey', 'green'): tex(f'eyes/materials/{e}_eye.png', 'eye-' + e, 512)

if __name__ == '__main__':
    main()
