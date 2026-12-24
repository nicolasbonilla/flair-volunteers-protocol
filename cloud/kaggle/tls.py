"""Divides the scans among jobs that run TimeLesSeg (posthoc/GROUPS_PLAN.md, part D, and its maps of part C). Usage: python tls.py <list> [scans per job] [preparar|enviar]
  list    mslesseg: the 53 people in whom the installation is checked before anything is counted; estudio: 154 people of the primary population, with the stored regions;
          primarias, resto, grupos: with the regions left by the stage "flames" of lote.py; iran: the maps of the 100 people of MS3SEG"""
import csv, json, sys
from pathlib import Path
import enviar
H = Path(__file__).parent; P = Path(__file__).resolve().parents[2]; que = sys.argv[1]; por = int(next((a for a in sys.argv[2:] if a.isdigit()), 60)); LETRA = {"mslesseg": "c", "estudio": "d", "primarias": "p", "resto": "r", "grupos": "g", "iran": "i"}[que]
a = json.load(open(P / "posthoc/groups_approval.json", encoding="utf-8")); assert a["plan_sha256"] and a["timestamp_utc"] and a["approved_in_chat"] and a["published_commit"]
lee = lambda f: [l.rstrip("\r\n").split("\t")[:5] for l in open(P / f"worklists/{f}.tsv", encoding="utf-8") if l.strip()]; fuentes = {}
if que == "mslesseg": filas = sorted({json.loads(l)["case"].split("_")[1] for l in open(P / "posthoc/ms_pos.jsonl", encoding="utf-8") if '"expert"' in l}, key=lambda x: int(x[1:])); assert len(filas) == 53
elif que == "iran": filas = list(range(100))
elif que == "estudio": filas = lee("newer_tool"); assert len(filas) == 154
else:
    lista = {r["scan_id"]: r for r in csv.DictReader(open(P / "worklists/scanners_people.csv", encoding="utf-8"))}
    filas = lee("groups") if que == "grupos" else [f for f in lee("scanners") if (lista[f[0]]["primary_set"] == "1") == (que == "primarias")]
    donde = {t.stem: t.parent.parent.name for t in sorted((H / "salida").glob("p1-onh-*f*/masks/*.tgz"))} | {t.stem: t.parent.parent.name for t in sorted((H / "salida").glob("p1-onh-a*/masks/*.tgz"))}
    print("sin regiones todavia:", len([f for f in filas if f[0] not in donde])); filas = [f for f in filas if f[0] in donde]; fuentes = donde
clave = (lambda f: f[0]) if filas and isinstance(filas[0], list) else (lambda f: f)
# regla publicada: se repite solo lo que paro por una razon tecnica; una colocacion que no pasa el control es un fallo del programa y no se repite
completa = lambda x: x.get("status") == "ok" or (x.get("registration") or {}).get("passed") is False
intentos = [json.loads(l) for r in (H / "salida").glob(f"p1-tls-{LETRA}*/rows.jsonl") if r.parent.name != "p1-tls-c01" for l in open(r, encoding="utf-8") if l.strip()]          # c01: mi lanzador no arrancaba, no es un intento
hechas = {x["scan"] for x in intentos if completa(x) or sum(y["scan"] == x["scan"] for y in intentos) >= 2}
pedidas = {x for p in (H / "envio").glob(f"p1-tls-{LETRA}*") if not (H / "salida" / p.name / "rows.jsonl").exists() for x in json.load(open(p / "escaneos.json"))}
filas = [f for f in filas if clave(f) not in hechas | pedidas]; ya = len(list((H / "envio").glob(f"p1-tls-{LETRA}*"))); trabajos = []
codigo = {n: (P / d / n).read_text(encoding="utf-8") for d, n in (("code", "scan_decide.py"), ("code", "decide_person.py"), ("code", "regions.py"), ("posthoc", "newer_tool.py"))}
lock = (H / "tls_requirements.lock").read_text(encoding="utf-8") if (H / "tls_requirements.lock").exists() else ""; assert lock or not {"enviar", "preparar"} & set(sys.argv), "falta la lista de versiones"
for i in range(0, len(filas), por):
    lote = filas[i:i + por]; n = f"p1-tls-{LETRA}{ya + len(trabajos) + 1:02d}"
    cabeza = "".join(f"{k} = {json.dumps(v)}\n" for k, v in dict(CLASE=que if que in ("mslesseg", "iran") else "estudio", ESCANEOS=lote, CODIGO=codigo, ENTORNO=(H / "requirements.lock").read_text(encoding="utf-8"), TLS_LOCK=lock, HORAS=11).items()) + "ESPEJO = False\n"
    d = enviar.paquete(H if {"enviar", "preparar"} & set(sys.argv) else H / "ensayo", n, cabeza + (H / "cuerpo_tls.py").read_text(encoding="utf-8"), ["<account>/mstool-archive-msr-00", "<account>/mstool-archive-msr-01"] if que == "estudio" else [])
    m = json.load(open(d / "kernel-metadata.json")); m["kernel_sources"] = sorted({f"<account>/{fuentes[f[0]]}" for f in lote}) if fuentes else []; json.dump(m, open(d / "kernel-metadata.json", "w"), indent=1)
    json.dump([clave(f) for f in lote], open(d / "escaneos.json", "w")); trabajos.append(n)
print(len(filas), "por hacer en", len(trabajos), "envios", trabajos)
if "enviar" in sys.argv: enviar.correr(H, trabajos, horas=60)
