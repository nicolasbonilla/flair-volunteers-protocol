"""Sends one job (processor only), waits until it ends, and downloads what it wrote."""
import json, sys, time
from pathlib import Path
from kaggle.api.kaggle_api_extended import KaggleApi
def paquete(raiz, nombre, texto, datos):
    d = Path(raiz) / "envio" / nombre; d.mkdir(parents=True, exist_ok=True); compile(texto, nombre, "exec"); (d / "kernel.py").write_text(texto, encoding="utf-8", newline="\n")
    json.dump({"id": f"<account>/{nombre}", "title": nombre, "code_file": "kernel.py", "language": "python", "kernel_type": "script", "is_private": True, "enable_gpu": False, "enable_tpu": False,
               "enable_internet": True, "dataset_sources": datos, "competition_sources": [], "kernel_sources": [], "model_sources": []}, open(d / "kernel-metadata.json", "w"), indent=1); return d
def correr(raiz, trabajos, horas=11):
    a = KaggleApi(); a.authenticate(); t0 = time.time(); falta, vivos = list(trabajos), set()
    while (falta or vivos) and time.time() - t0 < horas * 3600:
        while falta:
            r = a.kernels_push(str(Path(raiz) / "envio" / falta[0])); e = getattr(r, "error", None)
            if not e: print(time.strftime("%H:%M"), "enviado", falta[0], flush=True); vivos.add(falta.pop(0))
            elif "aximum" in e: break
            else: print(time.strftime("%H:%M"), "problema", falta.pop(0), e, flush=True)
        for n in list(vivos):
            try: s = str(getattr(a.kernels_status("<account>/" + n), "status", "")).lower()
            except Exception as e: s = "?"
            if any(x in s for x in ("complete", "error", "cancel")):
                d = Path(raiz) / "salida" / n; d.mkdir(parents=True, exist_ok=True)
                for i in range(6):
                    try: a.kernels_output("<account>/" + n, str(d), force=True); break
                    except UnicodeEncodeError: break
                    except Exception: time.sleep(40)
                print(time.strftime("%H:%M"), "TERMINADO", n, s, len(list(d.iterdir())), "archivos", flush=True); vivos.discard(n)
        time.sleep(75)
    print("fin", falta, vivos)
