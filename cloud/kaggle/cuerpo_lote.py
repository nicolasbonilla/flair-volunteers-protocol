# What runs on each machine: the chain of cloud/vm_scans.sh, step by step and with the same commands (posthoc/SCANNER_PLAN.md, "Processing"). lote.py writes the settings above this text:
# MODO ("base": all but SAMSEG; "samseg": only SAMSEG, with the alignment kept by "base"), PROGRAMAS, ESCANEOS (scans), CAPAS (container layers, by digest), CODIGO (programs of code/ and posthoc/),
# HORAS, ESPEJO (FLAMeS with its default mirroring), REGIONES_LST (the whole of LST-AI, with its own regions), IRAN (maps of the 100 people of MS3SEG).
# The FreeSurfer licence of the author is read from a private file, never printed, and never stored with the results. The comments below are in Spanish.
import glob, hashlib, io, json, os, shutil, signal, subprocess, sys, tarfile, threading, time, traceback, urllib.request
from pathlib import Path
ESPEJO, REGIONES_LST, IRAN = globals().get("ESPEJO", False), globals().get("REGIONES_LST", False), globals().get("IRAN", False)
T0 = time.time(); OUT, W = Path("/kaggle/working"), Path("/tmp/w"); (OUT / "masks").mkdir(parents=True, exist_ok=True); W.mkdir(parents=True, exist_ok=True); PASOS = []
def log(*x): print(f"[{(time.time() - T0) / 60:6.1f} min]", *x, flush=True)
def sh(c, t=7200, corta=1500):
    p = subprocess.Popen(["bash", "-c", c], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, start_new_session=True)
    try: o, _ = p.communicate(timeout=t); return p.returncode, o[-corta:]
    except subprocess.TimeoutExpired: os.killpg(p.pid, signal.SIGKILL); p.communicate(); return 124, "fuera de tiempo"
def token(reg, name): return json.load(urllib.request.urlopen(f"https://auth.docker.io/token?service=registry.docker.io&scope=repository:{name}:pull" if "docker" in reg else f"https://ghcr.io/token?scope=repository:{name}:pull", timeout=60))["token"]
def borrados(raiz, lista):
    """Aplica los borrados que trae una pieza (.wh.nombre: borrar ese nombre de las piezas anteriores; .wh..wh..opq: vaciar la carpeta), como hace Docker. Lo que trae la propia pieza se queda."""
    raiz, mias, n = Path(raiz), {x[2:] if x.startswith("./") else x for x in lista}, 0; mias = {x.rstrip("/") for x in mias}
    for x in [y for y in mias if y.rsplit("/", 1)[-1].startswith(".wh.")]:
        carpeta, nombre = raiz / x.rpartition("/")[0], x.rsplit("/", 1)[-1]; (raiz / x).unlink(missing_ok=True)
        if nombre == ".wh..wh..opq":
            for d, _, fs_ in os.walk(carpeta, topdown=False):
                for f in fs_:
                    if str((Path(d) / f).relative_to(raiz)).replace(os.sep, "/") not in mias: (Path(d) / f).unlink(); n += 1
                if Path(d) != carpeta and not os.listdir(d) and str(Path(d).relative_to(raiz)).replace(os.sep, "/") not in mias: os.rmdir(d)
        elif f"{x.rpartition('/')[0]}/{nombre[4:]}".lstrip("/") not in mias:
            v = carpeta / nombre[4:]
            if v.is_dir() and not v.is_symlink(): shutil.rmtree(v); n += 1
            elif v.is_symlink() or v.exists(): v.unlink(); n += 1
    return n
def traer(reg, name, capas, raiz, excl=(), borrar=False):
    """Trae las piezas del programa por su huella exacta (las mismas que uso el estudio) y las desempaqueta."""
    raiz = Path(raiz); raiz.mkdir(parents=True, exist_ok=True)
    for dig, tam in capas:
        for intento in range(3):
            ex = " ".join(f"--exclude='{e}'" for e in excl); h = f"/tmp/h_{raiz.name}.txt"; Path(h).unlink(missing_ok=True)
            r = subprocess.run(["bash", "-c", f"set -o pipefail; curl -sfL --retry 4 -H 'Authorization: Bearer {token(reg, name)}' https://{reg}/v2/{name}/blobs/{dig} | tee >(sha256sum > {h}) | tar -xzv --quoting-style=literal --no-same-owner {ex} -C {raiz} > /tmp/n_{raiz.name}.txt; for i in $(seq 90); do [ -s {h} ] && break; sleep 1; done; cat {h}"], capture_output=True, text=True)
            if dig[7:] in r.stdout: break
            log("reintento de pieza", dig[7:19], r.stderr[-200:]); time.sleep(20)
        else: raise RuntimeError(f"huella distinta: {name} {dig}")
        if borrar:
            k = borrados(raiz, open(f"/tmp/n_{raiz.name}.txt", errors="surrogateescape").read().splitlines())
            if k: log("borrados de la pieza", dig[7:19], k)
    log("traido", name)
def dentro(raiz, cmd, env="", cwd="/"):
    return f"chroot {raiz} /bin/bash -c \"cd {cwd}; {env} {cmd}\"" if CHROOT else f"proot -S {raiz} -b /proc -b /dev -b /sys -w {cwd} /bin/bash -c \"{env} {cmd}\""
def prepara(raiz, camino="/usr/local/bin:/usr/bin:/bin"):
    for d in ("proc", "dev", "sys", "tmp", "work"): os.makedirs(f"{raiz}/{d}", exist_ok=True)
    if CHROOT and sh(f"mount --bind /proc {raiz}/proc && mount --bind /dev {raiz}/dev && mount --bind /sys {raiz}/sys")[0]:
        sh(f"cd {raiz}/dev; mknod -m 666 null c 1 3; mknod -m 666 zero c 1 5; mknod -m 666 random c 1 8; mknod -m 666 urandom c 1 9; mkdir -p shm; chmod 1777 shm; for f in cpuinfo meminfo stat version filesystems; do cat /proc/$f > {raiz}/proc/$f; done; mkdir -p {raiz}/sys/devices/system/cpu; for f in online possible present; do cat /sys/devices/system/cpu/$f > {raiz}/sys/devices/system/cpu/$f; done")
        # sin /proc real, TensorFlow se para al preguntar por la ruta de su propio ejecutable (env.cc: readlink de /proc/self/exe); solo la usa como texto
        exe = sh(f"chroot {raiz} /bin/sh -c 'PATH={camino}; export PATH; readlink -f $(command -v python3 || command -v python)'")[1].strip().splitlines()[-1]; assert exe.startswith("/"), exe
        os.makedirs(f"{raiz}/proc/self", exist_ok=True); Path(f"{raiz}/proc/self/exe").unlink(missing_ok=True); os.symlink(exe, f"{raiz}/proc/self/exe"); Path(f"{raiz}/proc/self/cmdline").write_bytes(b"python3\0run.py\0"); log("sin /proc: ejecutable", raiz, exe)
        o = sh(f"chroot {raiz} {exe} -c 'import tensorflow as tf; print(tf.__version__, float(tf.reduce_sum(tf.keras.layers.Conv3D(2, 3)(tf.ones((1, 8, 8, 8, 1))))) is not None)'", 600); log("prueba de TensorFlow", raiz, o[0], o[1][-160:].strip())
def paso(scan, nombre, c, limite=7200):
    """Un paso, como mucho 2 h (igual que en el estudio). Si falla, ese programa no tiene mapa: es un fallo, nunca un negativo."""
    t = time.time(); pico, fin = [0.0], [False]
    def mira():
        while not fin[0]:
            a = {l.split(":")[0]: int(l.split()[1]) for l in open("/proc/meminfo") if ":" in l}; pico[0] = max(pico[0], (a["MemTotal"] - a["MemAvailable"]) / 1e6); time.sleep(1)
    h = threading.Thread(target=mira); h.start(); rc, o = sh(c, limite); fin[0] = True; h.join()
    PASOS.append({"scan": scan, "paso": nombre, "rc": rc, "seg": round(time.time() - t), "memoria_gb": round(pico[0], 1)}); json.dump(PASOS, open(OUT / "pasos.json", "w"))
    log(scan, nombre, "rc", rc, round(time.time() - t), "s", round(pico[0], 1), "GB", "" if rc == 0 else o[-600:]); return rc
def bajar(url, dst, huella):
    a, v = huella.split(":")
    for i in range(5):
        try:
            urllib.request.urlretrieve(url, dst)
            if hashlib.new(a, open(dst, "rb").read()).hexdigest() == v: return True
        except Exception as e: log("reintento", url[-50:], e)
        time.sleep(10 * (i + 1))
    return False
def huella(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
log(sh("nproc; free -g | head -2; df -h /tmp /kaggle/working; lscpu | grep 'Model name'")[1])
sh("pip install -q uv"); COD = W / "code"; COD.mkdir(exist_ok=True); REF = W / "ref"; log("entradas", sh("find /kaggle/input -maxdepth 5 | head -40")[1][-1500:])
for tar in sorted(glob.glob("/kaggle/input/**/mstool-archive-msr-0*.tar.bin", recursive=True)):          # solo en la comprobacion: lista de versiones y mapas guardados del estudio
    with tarfile.open(tar) as t:
        for m in t:
            n = m.name.lstrip("./")
            if n.startswith("p1run/main-1/masks/") and Path(n).stem in {e[0] for e in ESCANEOS}:
                with tarfile.open(fileobj=io.BytesIO(t.extractfile(m).read())) as q: q.extractall(REF / Path(n).stem)
            elif n.endswith("requirements.lock") and not ENTORNO: ENTORNO = t.extractfile(m).read().decode(); (OUT / "requirements.lock").write_text(ENTORNO)
(W / "requirements.lock").write_text(ENTORNO); assert ENTORNO.strip(); PYV = "/tmp/v/bin/python"
SOLO = "" if MODO == "base" else "grep -i -E '^(numpy|scipy|nibabel|packaging|importlib|typing)' "  # SAMSEG solo necesita lo que usa la decision, en las mismas versiones
def entorno(): o = sh(f"uv python install 3.11 && uv venv -p 3.11 /tmp/v && {SOLO + str(W) + '/requirements.lock > /tmp/req.txt' if SOLO else 'cp ' + str(W) + '/requirements.lock /tmp/req.txt'} && uv pip install -p {PYV} -r /tmp/req.txt --extra-index-url https://download.pytorch.org/whl/cpu --index-strategy unsafe-best-match && {PYV} -c 'import numpy, scipy, nibabel; print(numpy.__version__, scipy.__version__, nibabel.__version__)'", 3600); assert o[0] == 0, o[1]; log("entorno", o[1][-120:])
for n, t in CODIGO.items(): (COD / n).write_text(t)
FS, H, LST, MG = "/tmp/fs", "/usr/local/freesurfer/8.2.0-1", "/tmp/lst", "/tmp/mg"
traer("registry-1.docker.io", "freesurfer/freesurfer", CAPAS["freesurfer"][:1], FS); CHROOT = sh(f"chroot {FS} /bin/true")[0] == 0; log("chroot", CHROOT)
if not CHROOT: sh("apt-get install -y -qq proot")
def url(u, dst, h): urllib.request.urlretrieve(u, dst); assert huella(dst) == h, u; log("traido", str(dst))
def modelo_flames():
    url("https://zenodo.org/api/records/17955359/files/Dataset004_WML.zip/content", W / "f.zip", "943f49d4997fc752322f0892b4aa6dcfce64f99a8a8c445d38785f54af09c277")
    o = sh(f"unzip -q -o {W}/f.zip -d {W}/nn/results && rm {W}/f.zip"); assert o[0] == 0, o[1]
tareas = [entorno, lambda: traer("registry-1.docker.io", "freesurfer/freesurfer", CAPAS["freesurfer"][1:], FS, ("*freesurfer/8.2.0-1/trctrain/*", "*freesurfer/8.2.0-1/fsfast/*", "*freesurfer/8.2.0-1/docs/*"))]
QUEDAN = ("SAMSEG",) if MODO == "samseg" else tuple(PROGRAMAS)
if MODO == "base":
    for k in ("raw", "preprocessed", "results"): os.environ["nnUNet_" + k] = str(W / "nn" / k); (W / "nn" / k).mkdir(parents=True, exist_ok=True)
    tareas += [q for n, q in zip(("FLAMeS", "WMH-SynthSeg", "LST-AI", "MindGlide"), [modelo_flames, lambda: url("https://ftp.nmr.mgh.harvard.edu/pub/dist/lcnpublic/dist/WMH-SynthSeg/WMH-SynthSeg_v10_231110.pth", W / "wmh.pth", "0ece39dd651357aa95222fc4d45fa32d00f11e763d2583cae3f869989ce35988"),
               lambda: traer("registry-1.docker.io", "jqmcginnis/lst-ai", CAPAS["lst-ai"], LST, borrar=True), lambda: traer("ghcr.io", "ms-pinpoint/mindglide", CAPAS["mindglide"], MG)]) if n in QUEDAN]
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(len(tareas)) as ex: [f.result() for f in [ex.submit(q) for q in tareas]]          # cada programa por su lado; dentro de cada uno, sus piezas en orden
prepara(FS, H + "/python/bin:/usr/bin:/bin"); assert os.path.exists(f"{FS}{H}/subjects/fsaverage/mri/orig.mgz")          # SAMSEG lee esa imagen de referencia (Affine.py)
lic = glob.glob("/kaggle/input/**/license.txt", recursive=True); assert len(lic) == 1, "falta la licencia"
os.makedirs(f"{FS}/lic", exist_ok=True); shutil.copy(lic[0], f"{FS}/lic/license.txt"); os.chmod(f"{FS}/lic/license.txt", 0o600)
ENV = f"export FREESURFER_HOME={H} FS_LICENSE=/lic/license.txt OMP_NUM_THREADS=4 HOME=/tmp; source {H}/SetUpFreeSurfer.sh >/dev/null 2>&1;"
fs = lambda scan, nombre, c: paso(scan, nombre, dentro(FS, c, ENV))
if "WMH-SynthSeg" in QUEDAN:
    shutil.move(W / "wmh.pth", f"{FS}{H}/models/WMH-SynthSeg_v10_231110.pth"); os.makedirs(f"{FS}/memoria", exist_ok=True); os.chmod(f"{FS}/memoria", 0o777)          # el estudio tenia 16-24 GB de intercambio en disco; aqui lo hace respaldo.c
    (W / "respaldo.c").write_text(CODIGO["respaldo.c"]); o = sh(f"gcc -O2 -fPIC -shared -o {FS}/respaldo.so {W}/respaldo.c -lpthread"); assert o[0] == 0, o[1]
    log("respaldo de memoria", sh(dentro(FS, "LD_PRELOAD=/respaldo.so LIMITE_GB=1 fspython -c 'import numpy as np; a = [np.ones(int(6e7)) * k for k in range(1, 7)]; print(sum(float(x.sum()) for x in a))'", ENV))[1][-200:].strip())
if "LST-AI" in QUEDAN: prepara(LST); log("lst", sh(dentro(LST, "lst --help 2>&1 | tail -3", "export HOME=/root PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin;"))[1])
if "MindGlide" in QUEDAN: prepara(MG, "/opt/conda/bin:/usr/local/bin:/usr/bin:/bin")
log("programas listos", sh("df -h /tmp | tail -1")[1])
COMPARA = """
import json, sys, numpy as np, nibabel as nib
from pathlib import Path
S, R, scan = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
for n, lab in (("labels_on_flair", None), ("flames", 1), ("lstai", 1), ("mindglide", 18), ("wmhsynthseg", 77), ("samseg_on_flair", 99)):
    a, b = S / f"{n}.nii.gz", R / f"{n}.nii.gz"
    if not (a.exists() and b.exists()): continue
    x, y = (np.squeeze(np.asanyarray(nib.load(str(f)).dataobj)) for f in (a, b)); r = {"scan": scan, "mapa": n, "formas_iguales": x.shape == y.shape}
    if x.shape == y.shape:
        u, v = (x > 0, y > 0) if lab is None else (x == lab, y == lab); r.update(puntos_distintos=int((x != y).sum()), n_ahora=int(u.sum()), n_estudio=int(v.sum()), dice=round(float(2 * (u & v).sum() / max(u.sum() + v.sum(), 1)), 6))
    print(json.dumps(r))
"""
FILAS, dura = open(OUT / "rows.jsonl", "a"), 0
def filas_fallo(scan, motivo): [FILAS.write(json.dumps({"scan": scan, "tool": t, "status": "failed", "error": motivo}) + "\n") for t in QUEDAN]; FILAS.flush()
def alineacion(scan, S):
    """La alineacion y las regiones que dejo un envio anterior de esta misma resonancia (no se calculan dos veces). En la comprobacion, las que guardo el estudio."""
    if (MODO == "samseg" or ESPEJO or REGIONES_LST) and (REF / scan).exists(): [shutil.copy(REF / scan / n, S / n) for n in ("flair_to_t1.lta", "labels_on_flair.nii.gz")]; return True
    for q in sorted(glob.glob("/kaggle/input/**/masks/*.tgz", recursive=True)):
        if Path(q).stem != scan: continue
        with tarfile.open(q) as t: m = {Path(x.name).name: t.extractfile(x).read() for x in t.getmembers() if x.isfile() and Path(x.name).name in ("flair_to_t1.lta", "labels_on_flair.nii.gz")}
        if len(m) == 2: [(S / n).write_bytes(b) for n, b in m.items()]; return True
    return False
if IRAN:
    o = sh("(which bsdtar || (apt-get update -qq; apt-get install -y -qq libarchive-tools)) > /dev/null 2>&1; which bsdtar"); assert o[0] == 0, "falta el programa que abre el archivo"
    assert bajar("https://ndownloader.figshare.com/files/61900141", W / "ms3.rar", "md5:d2ea7d0a74a4faa5a9d47b53a8f6d2e7"); (W / "ms3").mkdir(); o = sh(f"bsdtar -xf {W}/ms3.rar -C {W}/ms3"); assert o[0] == 0, o[1]; os.remove(W / "ms3.rar")
    GENTE = {q.name[:-len("_FLAIR.nii.gz")]: q for q in (W / "ms3").rglob("*_FLAIR.nii.gz")}; assert len(GENTE) == 100, len(GENTE); orden = sorted(GENTE, key=lambda x: (len(x), x)); ESCANEOS = [[orden[e[0]], e[0], "", "", ""] for e in ESCANEOS]
    (COD / "solo_mapas.py").write_text("""import json, sys, numpy as np, nibabel as nib
from pathlib import Path
S, O, who, at = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], int(sys.argv[4]); d = {}
for tool, n, lab in (("FLAMeS", "flames", 1), ("MindGlide", "mindglide", 18), ("WMH-SynthSeg", "wmhsynthseg", 77)):
    f = S / f"{n}.nii.gz"
    if not f.exists(): d[tool] = None; continue
    i = nib.load(str(f)); x = (np.squeeze(np.asanyarray(i.dataobj)) == lab).astype(np.uint8); (O / tool).mkdir(parents=True, exist_ok=True); nib.save(nib.Nifti1Image(x, i.affine), str(O / tool / f"{who}.nii.gz")); d[tool] = int(x.sum())
print(json.dumps({"scan": at, "who": who, "voxels": d}))
""")
for scan, fu, tu, fk, tk in ESCANEOS:
    if time.time() - T0 + 1.35 * dura > HORAS * 3600: log("sin tiempo para otra: queda para el siguiente envio"); break
    t1 = time.time(); S = Path(FS) / "work"; shutil.rmtree(S, ignore_errors=True); S.mkdir(); os.chmod(S, 0o777)
    for d in ("nnin", "nnout", "samseg"): (S / d).mkdir()
    if IRAN: shutil.copy(GENTE[scan], S / "flair.nii.gz")
    elif not (bajar(fu, S / "flair.nii.gz", fk) and bajar(tu, S / "t1.nii.gz", tk)): filas_fallo(scan, "download failed or checksum differs"); continue
    (S / "inputs.sha256").write_text("".join(f"{huella(S / n)}  /w/s/{n}\n" for n in ("flair.nii.gz", "t1.nii.gz") if (S / n).exists()))
    lista_ya = IRAN or alineacion(scan, S); log(scan, "alineacion ya hecha" if lista_ya else "alineacion por hacer")
    if MODO == "base":
        if not lista_ya: fs(scan, "synthseg", "mri_synthseg --i /work/t1.nii.gz --o /work/t1_synthseg.nii.gz --cpu --threads 4")
        if not lista_ya: fs(scan, "coreg", "mri_coreg --mov /work/flair.nii.gz --ref /work/t1.nii.gz --reg /work/flair_to_t1.lta --threads 4")
        if not lista_ya: fs(scan, "labels", "mri_vol2vol --mov /work/flair.nii.gz --targ /work/t1_synthseg.nii.gz --lta /work/flair_to_t1.lta --inv --nearest --o /work/labels_on_flair.nii.gz")
        if "FLAMeS" in QUEDAN: fs(scan, "synthstrip", "mri_synthstrip -i /work/flair.nii.gz -o /work/nnin/scan_0000.nii.gz --no-csf --threads 4")
        if "FLAMeS" in QUEDAN and paso(scan, "flames", f"PATH=/tmp/v/bin:$PATH nnUNetv2_predict -i {S}/nnin -o {S}/nnout -d 004 -c 3d_fullres -tr nnUNetTrainer_8000epochs -f 0 1 2 3 4 {'' if ESPEJO else '--disable_tta'} -device cpu -npp 1 -nps 1", 5 * 3600 if ESPEJO else 7200) == 0: shutil.copy(S / "nnout/scan.nii.gz", S / "flames.nii.gz")
        if "LST-AI" in QUEDAN: fs(scan, "strip t1", "mri_synthstrip -i /work/t1.nii.gz -o /work/t1_brain.nii.gz --no-csf --threads 4"); fs(scan, "strip flair", "mri_synthstrip -i /work/flair.nii.gz -o /work/flair_brain.nii.gz --no-csf --threads 4")
        for R, orden, env, sale, queda in ((LST, "lst --t1 /work/t1_brain.nii.gz --flair /work/flair_brain.nii.gz --output /work/lst --temp /work/tmp --segment_only --stripped --device cpu".replace(" --segment_only", "" if REGIONES_LST else " --segment_only"), "export OMP_NUM_THREADS=4 HOME=/root PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin;", "lst/*", "lstai.nii.gz"),
                                           (MG, "mindglide -i /work/flair.nii.gz -o /work/mindglide.nii.gz --device cpu", "export HOME=/tmp MODEL_PATH=/workspace/models/_20240404_conjurer_trained_dice_7733.pt PATH=/opt/conda/bin:/usr/local/bin:/usr/bin:/bin;", "mindglide.nii.gz", "mindglide.nii.gz")):
            if ("LST-AI" if R == LST else "MindGlide") not in QUEDAN: continue
            w = Path(R) / "work"; shutil.rmtree(w, ignore_errors=True); (w / "lst").mkdir(parents=True); (w / "tmp").mkdir()
            for n in ("flair.nii.gz", "flair_brain.nii.gz", "t1_brain.nii.gz"):
                if (S / n).exists(): shutil.copy(S / n, w / n)
            if paso(scan, queda[:-7], dentro(R, orden, env, CWD["lst-ai" if R == LST else "mindglide"])) == 0:
                x = [q for q in glob.glob(f"{w}/{sale}") if (q.lower().endswith("seg-lst.nii.gz") and "annotated" not in q.lower()) or R == MG]
                if R == LST and REGIONES_LST:
                    y = [q for q in glob.glob(f"{w}/{sale}") if "annotated" in q.lower() and q.endswith(".nii.gz")]; log(scan, "sale de LST-AI", sorted(Path(q).name for q in glob.glob(f"{w}/{sale}")))
                    if y: shutil.copy(y[0], S / "lstai_regions.nii.gz")
                if x: shutil.copy(x[0], S / queda)
        if "WMH-SynthSeg" in QUEDAN: fs(scan, "wmh-synthseg", "LD_PRELOAD=/respaldo.so mri_WMHsynthseg --i /work/flair.nii.gz --o /work/wmhsynthseg.nii.gz --device cpu --threads 4")
    else:
        if not lista_ya: filas_fallo(scan, "no registration from the base run"); continue
        fs(scan, "flair on t1", "mri_vol2vol --mov /work/flair.nii.gz --targ /work/t1.nii.gz --lta /work/flair_to_t1.lta --o /work/flair_on_t1.nii.gz")
        if fs(scan, "samseg", "run_samseg --input /work/t1.nii.gz /work/flair_on_t1.nii.gz --output /work/samseg --lesion --lesion-mask-pattern 0 1 --threads 4 --random-seed 12345") == 0:
            fs(scan, "samseg on flair", "mri_vol2vol --mov /work/flair.nii.gz --targ /work/samseg/seg.mgz --lta /work/flair_to_t1.lta --inv --nearest --o /work/samseg_on_flair.nii.gz")
    if IRAN:
        q = subprocess.run([PYV, str(COD / "solo_mapas.py"), str(S), str(OUT / "maps"), scan, str(fu)], capture_output=True, text=True); assert q.returncode == 0, q.stderr[-600:]
        FILAS.write(q.stdout); FILAS.flush(); dura = max(dura, time.time() - t1); log("HECHA", q.stdout.strip(), round((time.time() - t1) / 60, 1), "min"); continue
    r = subprocess.run([PYV, str(COD / "scan_decide.py"), str(S), scan], capture_output=True, text=True)
    hechos = QUEDAN; F = [l for l in r.stdout.splitlines() if l.strip() and json.loads(l)["tool"] in hechos]
    if len(F) == len(hechos): FILAS.write("\n".join(F) + "\n"); FILAS.flush()
    else: log("DECISION FALLIDA", r.stderr[-600:]); filas_fallo(scan, "decision step wrote no row")
    if REGIONES_LST:
        q = subprocess.run([PYV, str(COD / "own_settings.py"), "regions", str(S / "lstai_regions.nii.gz"), scan], capture_output=True, text=True); assert q.returncode == 0, q.stderr[-600:]
        with open(OUT / "rows_lst_regions.jsonl", "a") as g: g.write(q.stdout)
    if "FLAMeS" in QUEDAN and "contrast.py" in CODIGO and not ESPEJO:
        q = subprocess.run([PYV, str(COD / "contrast.py"), str(S), scan], capture_output=True, text=True); log("contraste", scan, q.stdout[:120], q.stderr[-300:])
        with open(OUT / "contrast.jsonl", "a") as g: g.write(q.stdout)
    if (REF / scan).exists():                                       # comparacion con lo que guardo el estudio, punto por punto
        (COD / "compara.py").write_text(COMPARA); q = subprocess.run([PYV, str(COD / "compara.py"), str(S), str(REF / scan), scan], capture_output=True, text=True); log("COMPARA", q.stdout[-3000:], q.stderr[-800:])
        with open(OUT / "comparacion.jsonl", "a") as g: g.write(q.stdout)
    sale = OUT / "masks" / f"{scan}.tgz"; k = 1
    while sale.exists(): k += 1; sale = OUT / "masks" / f"{scan}_r{k}.tgz"          # la misma resonancia repetida a proposito (comprobacion de si un programa da siempre lo mismo)
    with tarfile.open(sale, "w:gz") as t:
        for n in ("flames.nii.gz", "lstai.nii.gz", "mindglide.nii.gz", "wmhsynthseg.nii.gz", "samseg_on_flair.nii.gz", "lstai_regions.nii.gz", "labels_on_flair.nii.gz", "flair_to_t1.lta", "inputs.sha256"):
            if (S / n).exists() and (MODO == "base" or n in ("samseg_on_flair.nii.gz", "inputs.sha256")): t.add(S / n, n)
    dura = max(dura, time.time() - t1); log("HECHA", scan, round((time.time() - t1) / 60, 1), "min")
os.remove(f"{FS}/lic/license.txt"); assert not [q for q in glob.glob(str(OUT / "**"), recursive=True) if "license" in q.lower()]; log("FIN")
