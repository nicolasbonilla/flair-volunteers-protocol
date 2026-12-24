"""One queue for every job, in order of importance, never more than MIOS at a time. It can be stopped and started again: what is running is kept in cola_estado.json.
It reads no result, except the Dice of the 53 people of MSLesSeg that lets TimeLesSeg go on (GROUPS_PLAN.md, part D). Usage: python cola.py [hours]"""
import json, re, subprocess, sys, time
from pathlib import Path
H = Path(__file__).parent; F = H / "cola_estado.json"; MIOS = 4; HORAS = float(sys.argv[1]) if len(sys.argv) > 1 else 100
E = json.loads(F.read_text(encoding="utf-8")) if F.exists() else {"vivos": {}, "preparados": [], "errores": {}, "terminados": {}}
ETAPAS = [
          ("lote.py", "primarias", "flames", "8"),
          ("etiquetas_ms.py", "etiquetas"),
          ("tls.py", "mslesseg", "53"),
          ("lote.py", "estocolmo", "flames", "9"),
          ("lote.py", "bonn", "flames", "10"),
          ("lote.py", "estocolmo", "otros", "15"),
          ("lote.py", "bonn", "otros", "15"),
          ("lote.py", "estocolmo", "samseg", "15"),
          ("lote.py", "bonn", "samseg", "20"),
          ("lote.py", "resto", "flames", "9"),
          ("tls.py", "estudio", "33"),
          ("tls.py", "primarias", "33"),
          ("tls.py", "grupos", "33"),
          ("lote.py", "primarias", "otros", "16"),
          ("lote.py", "primarias", "samseg", "20"),
          ("lote.py", "resto", "otros", "16"),
          ("lote.py", "resto", "samseg", "20"),
          ("lote.py", "mr750", "flames", "9"),
          ("tls.py", "resto", "33"),
          ("lote.py", "lst", "otros", "40"),
          ("lote.py", "iran", "flames", "15"),
          ("tls.py", "iran", "50"),
          ("lote.py", "espejo", "flames", "3"),
          ]          # orden del 24-dic a las 12:25: primero lo que completa las partes A y B
def di(*x): print(time.strftime("%d %H:%M"), *x, flush=True)
def guarda(): F.write_text(json.dumps(E, indent=1), encoding="utf-8")
def tls_vale():
    """La herramienta nueva solo sigue si su comprobacion con MSLesSeg da lo publicado (plan, parte D)."""
    d = [json.loads(l)["dice"] for r in (H / "salida").glob("p1-tls-c*/rows.jsonl") for l in open(r, encoding="utf-8") if '"dice"' in l]
    if len(d) < 53: return False
    m = sorted(d)[26]; di("comprobacion de TimeLesSeg: mediana", round(m, 3)) if "tls" not in E else None; E["tls"] = m; return abs(m - .61) <= .05
def prepara(etapa):
    if E["errores"].get(" ".join(etapa), 0) >= 2 or (etapa[0] == "tls.py" and etapa[1] != "mslesseg" and not tls_vale()) or (etapa[0] == "tls.py" and not (H / "tls_requirements.lock").exists()): return []
    r = subprocess.run([sys.executable, "-X", "utf8", *etapa, "preparar"], cwd=H, capture_output=True, text=True, encoding="utf-8"); u = [l for l in r.stdout.splitlines() if " envios [" in l]
    if r.returncode or not u: di("no se prepara", etapa, r.stderr[-300:]); return []
    return re.findall(r"'([^']+)'", u[-1])
def main():
    from kaggle.api.kaggle_api_extended import KaggleApi
    a = KaggleApi(); a.authenticate(); t0 = time.time(); vuelta = 0
    while time.time() - t0 < HORAS * 3600:
        for n in list(E["vivos"]):
            try: s = str(getattr(a.kernels_status("<account>/" + n), "status", "")).lower()
            except Exception: s = "?"
            if not any(x in s for x in ("complete", "error", "cancel")): continue
            d = H / "salida" / n; d.mkdir(parents=True, exist_ok=True)
            for i in range(6):
                try: a.kernels_output("<account>/" + n, str(d), force=True); break
                except UnicodeEncodeError: break
                except Exception: time.sleep(40)
            if (d / "tls_requirements.lock").exists() and not (H / "tls_requirements.lock").exists(): (H / "tls_requirements.lock").write_bytes((d / "tls_requirements.lock").read_bytes()); di("lista de versiones de TimeLesSeg guardada")
            etapa = E["vivos"].pop(n); E["terminados"][n] = [time.strftime("%Y-%m-%d %H:%M"), s]
            if "complete" not in s or not list(d.glob("*.jsonl")): E["errores"][etapa] = E["errores"].get(etapa, 0) + 1; (d / "rows.jsonl").touch()
            di("TERMINADO", n, s, len(list(d.iterdir())), "archivos"); guarda()
        while len(E["vivos"]) < MIOS:
            if not E["preparados"]:
                for etapa in ETAPAS:
                    if (p := prepara(etapa)): E["preparados"] = [[n, " ".join(etapa)] for n in p]; di("preparados", p); guarda(); break
                if not E["preparados"]: break
            n, etapa = E["preparados"][0]; r = a.kernels_push(str(H / "envio" / n)); e = getattr(r, "error", None)
            if not e: E["vivos"][n] = etapa; E["preparados"].pop(0); di("enviado", n); guarda()
            elif "aximum" in e: break
            else: di("problema", n, e); E["errores"][etapa] = E["errores"].get(etapa, 0) + 1; E["preparados"].pop(0); guarda()
        if not E["vivos"] and not E["preparados"]:
            vuelta += 1
            if vuelta > 3: di("no queda nada por mandar"); return
        else: vuelta = 0
        time.sleep(75)
if __name__ == "__main__": main()
