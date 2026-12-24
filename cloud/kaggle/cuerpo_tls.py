# What runs on each machine for TimeLesSeg (posthoc/GROUPS_PLAN.md, part D). tls.py writes the settings above this text: ESCANEOS (scans), CODIGO, ENTORNO (versions), ESPEJO (mirroring), HORAS, and
# CLASE: "estudio" (decision with the stored regions), "mslesseg" (check of the installation), or "iran" (maps only). It holds no licence and no key. The comments below are in Spanish.
import glob, hashlib, io, json, os, re, shutil, subprocess, sys, tarfile, threading, time, urllib.request, zipfile
from pathlib import Path
T0 = time.time(); W = Path("/tmp/w"); W.mkdir(exist_ok=True); OUT = Path("/kaggle/working"); (OUT / "maps").mkdir(exist_ok=True); PASOS = []
def log(*x): print(f"[{(time.time() - T0) / 60:6.1f} min]", *x, flush=True)
def sh(c, corta=2500):
    pico, fin = [0.0], [False]
    def mira():
        while not fin[0]:
            a = {l.split(":")[0]: int(l.split()[1]) for l in open("/proc/meminfo") if ":" in l}; pico[0] = max(pico[0], (a["MemTotal"] - a["MemAvailable"]) / 1e6); time.sleep(1)
    h = threading.Thread(target=mira); h.start(); t = time.time(); r = subprocess.run(["bash", "-c", c], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True); fin[0] = True; h.join(); return r.returncode, r.stdout[-corta:], round(time.time() - t), round(pico[0], 1)
def bien(r): assert r[0] == 0, r[1]; return r
log(sh("nproc; free -g | head -2; lscpu | grep 'Model name'; pip install -q uv; (which bsdtar || (apt-get update -qq; apt-get install -y -qq libarchive-tools)) > /dev/null 2>&1; which bsdtar")[1]); COD = W / "code"; COD.mkdir(exist_ok=True)
for n, t in CODIGO.items(): (COD / n).write_text(t)
(W / "lock.txt").write_text(TLS_LOCK); (W / "req.txt").write_text("\n".join(l for l in ENTORNO.splitlines() if l.lower().startswith(("numpy", "scipy", "nibabel", "packaging", "importlib", "typing"))) + "\n")
bien(sh(f"cd {W} && git clone -q https://github.com/NeuroADaS-Lab/TimeLesSeg.git tls && cd tls && git checkout -q ad4333cea93b && uv python install 3.11 && uv venv -p 3.11 /tmp/v && uv pip install -p /tmp/v/bin/python -r {W}/lock.txt --extra-index-url https://download.pytorch.org/whl/cpu --index-strategy unsafe-best-match && uv pip install -p /tmp/v/bin/python --no-deps -e . && uv venv -p 3.11 /tmp/d && uv pip install -p /tmp/d/bin/python -r {W}/req.txt"))
z = W / "tls/trained_models/resunet_128_128_96_20_09_25/w.zip"
for i in range(4):
    try:
        urllib.request.urlretrieve("https://zenodo.org/api/records/20310951/files/trained-models-arxiv.zip/content", z)
        if hashlib.sha256(z.read_bytes()).hexdigest() == "41a4e181e29b768a3c80b6119e87ccd0616ea98806ca108c35161b5e60f4bd17": break
    except Exception as e: log("reintento", e)
    time.sleep(20)
else: raise RuntimeError("los pesos no bajan con su huella")
bien(sh(f"cd {z.parent} && unzip -q -o w.zip && rm w.zip"))
# el programa, tal cual, con la prueba en espejo apagada como en FLAMeS (o encendida, que es lo que trae)
(W / "tls/run_p1.py").write_text("""import sys
# el programa arranca ayudantes que vuelven a cargar este archivo: sin la guarda de abajo se lanzaria otra vez dentro de cada ayudante y moriria (fallo del 24-dic, 9:26)
if __name__ == "__main__":
    import timelesseg.inference.predictor as p
    espejo = sys.argv.pop(1) == "1"; original = p.Predictor.from_checkpoint_path.__func__
    def desde(cls, *a, **k): r = original(cls, *a, **{**k, "use_mirroring": espejo}); print("espejo", r.use_mirroring, "ejes", r.allowed_mirror_axes, flush=True); return r
    p.Predictor.from_checkpoint_path = classmethod(desde)
    import entrypoint; entrypoint.main(sys.argv[1:])
""")
log("programa listo", sh("df -h /tmp | tail -1")[1].strip())
def corre(scan, flair, espejo=False):
    o = W / "o"; shutil.rmtree(o, ignore_errors=True); r = sh(f"cd {W}/tls && OMP_NUM_THREADS=4 /tmp/v/bin/python run_p1.py {int(espejo)} -i {flair} -o {o} --device cpu -npp 1 -npe 1")
    PASOS.append({"scan": scan, "espejo": espejo, "rc": r[0], "seg": r[2], "memoria_gb": r[3]}); json.dump(PASOS, open(OUT / "pasos.json", "w")); m = list(o.glob("*_timelesseg.nii.gz")); assert len(PASOS) != 3 or any(x["rc"] == 0 for x in PASOS), "las tres primeras han fallado: " + r[1][-1500:]; log(scan, "espejo" if espejo else "", "rc", r[0], r[2], "s", r[3], "GB", "" if r[0] == 0 and len(m) == 1 else r[1][-900:]); return m[0] if len(m) == 1 else None
REGIONES = {}
def regiones(scan):
    """Las regiones de esta resonancia: las que guardo el estudio, o las que dejo la etapa de alineacion de estas maquinas."""
    if not REGIONES:
        REGIONES["-"] = None
        for q in glob.glob("/kaggle/input/**/masks/*.tgz", recursive=True): REGIONES[Path(q).stem] = lambda q=q: open(q, "rb").read()
        for tar in sorted(glob.glob("/kaggle/input/**/mstool-archive-msr-0*.tar.bin", recursive=True)):
            with tarfile.open(tar) as t:
                for m in t:
                    n = m.name.lstrip("./")
                    if n.startswith("p1run/main-1/masks/") and Path(n).stem in {e[0] for e in ESCANEOS}: b = t.extractfile(m).read(); REGIONES[Path(n).stem] = lambda b=b: b
    with tarfile.open(fileobj=io.BytesIO(REGIONES[scan]())) as q: return next(q.extractfile(x).read() for x in q.getmembers() if Path(x.name).name == "labels_on_flair.nii.gz")
FILAS = open(OUT / "rows.jsonl", "a"); dura = 0
def fila(d): FILAS.write(json.dumps(d) + "\n"); FILAS.flush()
def bajar(url, dst, h):
    a, v = h.split(":")
    for i in range(5):
        try:
            urllib.request.urlretrieve(url, dst)
            if hashlib.new(a, open(dst, "rb").read()).hexdigest() == v: return True
        except Exception as e: log("reintento", url[-50:], e)
        time.sleep(10 * (i + 1))
    return False
for scan, fu, tu, fk, tk in (ESCANEOS if CLASE == "estudio" else []):
    if time.time() - T0 + 1.3 * dura > HORAS * 3600: log("sin tiempo para otra: queda para el siguiente envio"); break
    t1 = time.time(); S = W / "s"; shutil.rmtree(S, ignore_errors=True); S.mkdir()
    if not bajar(fu, S / "flair.nii.gz", fk): fila({"scan": scan, "tool": "TimeLesSeg", "status": "failed", "error": "download failed or checksum differs"}); continue
    (S / "labels.nii.gz").write_bytes(regiones(scan)); m = corre(scan, S / "flair.nii.gz", ESPEJO); mapa = OUT / "maps" / f"{scan}.nii.gz"
    if m: shutil.copy(m, mapa)
    r = subprocess.run(["/tmp/d/bin/python", str(COD / "newer_tool.py"), "decide", str(mapa), str(S / "flair.nii.gz"), str(S / "labels.nii.gz"), scan], capture_output=True, text=True); assert r.returncode == 0, r.stderr[-900:]
    fila(json.loads(r.stdout)); dura = max(dura, time.time() - t1); log("HECHA", scan, round((time.time() - t1) / 60, 1), "min")
MIDE = """
import json, sys, numpy as np, nibabel as nib
a, b = (nib.load(f) for f in sys.argv[1:3]); x, y = (np.squeeze(np.asanyarray(i.dataobj)) > 0 for i in (a, b))
print(json.dumps({"scan": sys.argv[3], "misma_rejilla": bool(a.shape[:3] == b.shape[:3] and np.allclose(a.affine, b.affine, atol=1e-3)), "tool": int(x.sum()), "experts": int(y.sum()), "dice": float(2 * (x & y).sum() / max(x.sum() + y.sum(), 1)) if x.shape == y.shape else None}))
"""
(COD / "mide.py").write_text(MIDE)
def queda(t1):
    global dura; dura = max(dura, time.time() - t1); return round(dura / 60, 1)
if CLASE == "mslesseg":          # la instalacion contra lo publicado: las 53 personas del estudio, primera visita
    assert bajar("https://ndownloader.figshare.com/files/52771814", W / "ms.zip", "md5:cb30cfb13b0981443c300a5e51dd91cd"); z = zipfile.ZipFile(W / "ms.zip"); nombres = z.namelist()
    for who in ESCANEOS:
        if time.time() - T0 + 1.3 * dura > HORAS * 3600: log("sin tiempo para otra"); break
        t1 = time.time(); S = W / "s"; shutil.rmtree(S, ignore_errors=True); S.mkdir(); f = {}
        for k in ("FLAIR", "MASK"):
            h = [n for n in nombres if re.search(rf"(^|/){who}_T1_{k}\.nii(\.gz)?$", n)]; assert len(h) == 1, (who, k, h); f[k] = S / (k.lower() + (".nii.gz" if h[0].endswith("gz") else ".nii")); f[k].write_bytes(z.read(h[0]))
        m = corre(who, f["FLAIR"], ESPEJO)
        if not m: fila({"scan": who, "status": "failed"}); continue
        shutil.copy(m, OUT / "maps" / f"{who}.nii.gz"); r = subprocess.run(["/tmp/d/bin/python", str(COD / "mide.py"), str(m), str(f["MASK"]), who], capture_output=True, text=True); assert r.returncode == 0, r.stderr[-900:]
        fila({"status": "ok", **json.loads(r.stdout)}); log("HECHA", r.stdout.strip(), queda(t1), "min")
if CLASE == "iran":              # parte C: el mapa, en 0 y 1, sobre la FLAIR que comparte la rejilla de los dibujos
    assert bajar("https://ndownloader.figshare.com/files/61900141", W / "ms3.rar", "md5:d2ea7d0a74a4faa5a9d47b53a8f6d2e7"); (W / "ms3").mkdir(); bien(sh(f"bsdtar -xf {W}/ms3.rar -C {W}/ms3"))
    GENTE = {q.name[:-len("_FLAIR.nii.gz")]: q for q in (W / "ms3").rglob("*_FLAIR.nii.gz")}; assert len(GENTE) == 100, len(GENTE); orden = sorted(GENTE, key=lambda x: (len(x), x)); (OUT / "maps/TimeLesSeg").mkdir()
    (COD / "binario.py").write_text("import sys, numpy as np, nibabel as nib\ni = nib.load(sys.argv[1]); x = (np.squeeze(np.asanyarray(i.dataobj)) > 0).astype(np.uint8); nib.save(nib.Nifti1Image(x, i.affine), sys.argv[2]); print(int(x.sum()))\n")
    for at in ESCANEOS:
        if time.time() - T0 + 1.3 * dura > HORAS * 3600: log("sin tiempo para otra"); break
        t1 = time.time(); who = orden[at]; m = corre(who, GENTE[who], ESPEJO)
        if not m: fila({"scan": at, "who": who, "status": "failed"}); continue
        r = subprocess.run(["/tmp/d/bin/python", str(COD / "binario.py"), str(m), str(OUT / "maps/TimeLesSeg" / f"{who}.nii.gz")], capture_output=True, text=True); assert r.returncode == 0, r.stderr[-900:]
        fila({"scan": at, "who": who, "status": "ok", "voxels": int(r.stdout)}); log("HECHA", who, r.stdout.strip(), queda(t1), "min")
log("FIN")
