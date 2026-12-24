"""Divides the scans of posthoc/SCANNER_PLAN.md and posthoc/GROUPS_PLAN.md among jobs for free machines without a graphics card. Sends nothing without the word "enviar".
python lote.py <list> <stage> [preparar|enviar] [scans per job] [vez=N] [solo=tool,...] [rep=N centro=NIMH|Leipzig]
  list    comprobar: two scans of the study, whose stored decisions must come out again before any new image is downloaded; primarias: the 80 scans of the primary set; resto: the other
          scans of SCANNER_PLAN; mr750: the nine processed before (alignment and regions only); estocolmo, bonn: parts A and B; iran: the 100 people of part C;
          espejo: 30 study scans with the default mirroring of FLAMeS; lst: 147 study scans with the whole of LST-AI (part E)
  stage   flames: alignment, regions, and FLAMeS; otros: LST-AI, MindGlide, and WMH-SynthSeg; samseg: SAMSEG; base: all but SAMSEG. The comments below are in Spanish."""
import csv, json, sys
from pathlib import Path
import enviar
H = Path(__file__).parent; P = Path(__file__).resolve().parents[2]; LICENCIA = "<account>/p1-fs-lic"
TODOS = ["FLAMeS", "LST-AI", "MindGlide", "WMH-SynthSeg"]; ETAPAS = {"flames": ("base", ["FLAMeS"], "f", 14), "otros": ("base", TODOS[1:], "o", 14), "samseg": ("samseg", TODOS, "g", 20), "base": ("base", TODOS, "b", 14)}
que, etapa = sys.argv[1:3]; modo, solo, letra, por = ETAPAS[etapa]; por = int(next((a for a in sys.argv[3:] if a.isdigit()), por)); solo = next((a[5:].split(",") for a in sys.argv[3:] if a.startswith("solo=")), solo)
if que == "comprobar":
    filas = [l.rstrip("\r\n").split("\t")[:5] for l in open(P / "worklists/main.tsv", encoding="utf-8") if l.split("\t")[0] in ("NIMH_sub-ON00400_v1", "Leipzig_sub-010263_v1")]; assert len(filas) == 2
    if (n := next((int(a[4:]) for a in sys.argv[3:] if a.startswith("rep=")), 0)): filas = [f for f in filas if f[0].startswith(next(a[7:] for a in sys.argv[3:] if a.startswith("centro=")))] * n          # la misma resonancia n veces, con las mismas ordenes
elif que in ("estocolmo", "bonn", "espejo", "lst", "iran"):
    aprobado = json.load(open(P / "posthoc/groups_approval.json", encoding="utf-8")); assert aprobado["plan_sha256"] and aprobado["timestamp_utc"] and aprobado["approved_in_chat"] and aprobado["published_commit"]
    fichero = {"espejo": "mirroring", "lst": "newer_tool"}.get(que, "groups"); filas = [l.rstrip("\r\n").split("\t")[:5] for l in open(P / f"worklists/{fichero}.tsv", encoding="utf-8") if l.strip()] if que != "iran" else [[i] for i in range(100)]
    if que in ("estocolmo", "bonn"): filas = [f for f in filas if f[0].startswith({"estocolmo": "G_Stockholm_", "bonn": "G_BonnEpilepsy_"}[que])]; assert len(filas) == {"estocolmo": 45, "bonn": 58}[que]
    if que == "lst": usadas = {r["scan_id"] for r in csv.DictReader(open(P / "worklists/newer_tool.csv", encoding="utf-8")) if r["analyzed"] == "1"}; filas = [f for f in filas if f[0] in usadas]; assert len(filas) == 147
    letra = {"estocolmo": "s", "bonn": "e", "espejo": "m", "lst": "l", "iran": "i"}[que] + ("" if que in ("espejo", "lst", "iran") else letra); solo = {"espejo": ["FLAMeS"], "lst": ["LST-AI"], "iran": solo if any(a.startswith("solo=") for a in sys.argv[3:]) else ["FLAMeS", "MindGlide", "WMH-SynthSeg"]}.get(que, solo)
else:
    aprobado = json.load(open(P / "posthoc/scanners_approval.json", encoding="utf-8"))          # lo escribe la publicacion del plan: sin aprobacion y sello no se baja nada
    assert aprobado["plan_sha256"] and aprobado["timestamp_utc"] and aprobado["approved_in_chat"]
    lista = {r["scan_id"]: r for r in csv.DictReader(open(P / "worklists/scanners_people.csv", encoding="utf-8"))}
    filas = [l.rstrip("\r\n").split("\t")[:5] for l in open(P / "worklists/scanners.tsv", encoding="utf-8") if l.strip()]
    if que == "mr750": filas, solo, letra = [f for f in filas if lista[f[0]]["processed_before"] == "1"], [], "a"; assert len(filas) == 9          # solo la alineacion y las regiones: sus mapas ya estaban hechos
    else: assert que in ("primarias", "resto"); filas = [f for f in filas if (lista[f[0]]["primary_set"] == "1") == (que == "primarias") and lista[f[0]]["processed_before"] == "0"]
vez = next((a[4:] for a in sys.argv[3:] if a.startswith("vez=")), ""); pre = f"p1-onh-v" if que == "comprobar" else f"p1-onh-{letra}"
hechas = {json.loads(l)["scan"] for r in (H / "salida").glob(f"p1-onh-{letra}*/rows.jsonl") for l in open(r, encoding="utf-8") if l.strip()} if que != "comprobar" else set()
pedidas = {f[0] for p in (H / "envio").glob(f"p1-onh-{letra}*") if not (H / "salida" / p.name / "rows.jsonl").exists() for f in json.load(open(p / "escaneos.json"))} if que != "comprobar" else set()          # lo que ya va en un envio en marcha no se pide dos veces
if que == "mr750": hechas = {t.stem for t in (H / "salida").glob("p1-onh-a*/masks/*.tgz")}
filas = [f for f in filas if f[0] not in hechas | pedidas]
if etapa in ("otros", "samseg") and que not in ("comprobar", "lst"):          # solo cuando todas tienen ya su alineacion
    listas = {t.stem for t in (H / "salida").glob(f"p1-onh-{letra[:-1]}f*/masks/*.tgz")}
    if any(f[0] not in listas for f in filas): print("sin alineacion todavia:", sum(f[0] not in listas for f in filas)); filas = []
capas, cwd = {}, {}; saltar = {"lst-ai": {5, 9, 17, 19, 23, 26, 27, 31, 48, 58}, "mindglide": set(), "freesurfer": {4}}
for n in saltar:
    d = json.load(open(H / f"{n}.capas.json")); capas[n] = [(g, s) for i, (g, s, m, c) in enumerate(d["layers"]) if i not in saltar[n]]; cwd[n] = d["config"].get("WorkingDir") or "/"
codigo = {n: (P / "code" / n).read_text(encoding="utf-8") for n in ("scan_decide.py", "decide_person.py", "regions.py")}; codigo["contrast.py"] = (P / "posthoc/contrast.py").read_text(encoding="utf-8"); codigo["own_settings.py"] = (P / "posthoc/own_settings.py").read_text(encoding="utf-8"); codigo["respaldo.c"] = (H / "respaldo.c").read_text(encoding="utf-8")
entorno = (H / "requirements.lock").read_text(encoding="utf-8") if (H / "requirements.lock").exists() else ""; assert entorno or que == "comprobar"; cuerpo = (H / "cuerpo_lote.py").read_text(encoding="utf-8")
archivo = ["<account>/mstool-archive-msr-00", "<account>/mstool-archive-msr-01"] if que in ("comprobar", "espejo", "lst") else []; trabajos = []; ya = len(list((H / "envio").glob(f"p1-onh-{letra}*"))) if que != "comprobar" else 0
for i in range(0, len(filas), por):
    lote = filas[i:i + por]; n = f"p1-onh-v{vez}-{modo[0]}" if que == "comprobar" else f"p1-onh-{letra}{ya + len(trabajos) + 1:02d}"
    previos = sorted(p.name for p in (H / "salida").glob(f"p1-onh-{letra[:-1]}f*") if any((p / "masks" / f"{f[0]}.tgz").exists() for f in lote)) if etapa in ("otros", "samseg") and que not in ("comprobar", "lst") else []
    if etapa in ("otros", "samseg") and que not in ("comprobar", "lst"):
        falta = [f[0] for f in lote if not any((H / "salida" / p / "masks" / f"{f[0]}.tgz").exists() for p in previos)]; assert not falta, f"sin alineacion todavia: {falta}"
    cabeza = "".join(f"{k} = {json.dumps(v)}\n" for k, v in dict(MODO=modo, PROGRAMAS=solo, ESCANEOS=lote, CAPAS=capas, CWD=cwd, CODIGO=codigo, ENTORNO=entorno, HORAS=11).items()) + f"ESPEJO = {que == 'espejo'}\nREGIONES_LST = {que == 'lst'}\nIRAN = {que == 'iran'}\n"
    d = enviar.paquete(H if {"enviar", "preparar"} & set(sys.argv) else H / "ensayo", n, cabeza + cuerpo, [LICENCIA, *archivo]); m = json.load(open(d / "kernel-metadata.json")); m["kernel_sources"] = [f"<account>/{p}" for p in [*previos, *[a[7:] for a in sys.argv[3:] if a.startswith("fuente=")]]]
    json.dump(m, open(d / "kernel-metadata.json", "w"), indent=1); json.dump(lote, open(d / "escaneos.json", "w")); trabajos.append(n)
print(len(filas), "resonancias por hacer en", len(trabajos), "envios", trabajos)
if "enviar" in sys.argv: enviar.correr(H, trabajos, horas=60)
