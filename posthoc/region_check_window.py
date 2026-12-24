"""The window in which the author says where each mark lies (REGION_CHECK_PLAN.md).

One mark at a time, in the order drawn, without the person, the site, or the regions given by the software: the FLAIR image and, on request, the T1-weighted image
aligned as in the study, in three planes, with the outline of the mark that is asked about. Every answer is added to a file with its time; nothing is changed or
removed there, and the window shows no count. Its texts are in Spanish, the author's language; the plan gives the question and the definitions in English.

Usage: pythonw region_check_window.py <folder of images, with list.json> <answers.jsonl>
"""
import ctypes
import datetime
import hashlib
import json
import os
import shutil
import sys
import threading
import time
import traceback
from collections import OrderedDict
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageTk

# across, up, through (the images are stored right-left, back-front, bottom-top, growing towards the right, the front, and the top)
PLANES = {"axial": (0, 1, 2), "coronal": (0, 2, 1), "sagital": (1, 2, 0)}
SIDES = {"axial": ("derecha", "izquierda"), "coronal": ("derecha", "izquierda"), "sagital": ("delante", "detrás")}
NEAR, WHOLE = 85.0, 235.0                                                       # millimeters across one plane
GROUND, PANEL, EDGE, INK, SOFT, BLUE, LINE = "#0f1317", "#1a2027", "#2c3540", "#e9eef3", "#9aa7b4", "#1f6fb2", "#27c4ff"

ANSWERS = {
    1: ("Toca un ventrículo lateral", "O está dentro. Cuentan todas sus partes, también los cuernos occipital y temporal, abiertos o cerrados. No cuentan el tercer ventrículo ni el cuarto."),
    2: ("Toca la corteza", "O está en ella. Cuentan la ínsula, la línea media y el giro parahipocampal. No cuentan el hipocampo, la amígdala ni los núcleos grises."),
    3: ("Toca las dos cosas", "Un ventrículo lateral y la corteza, aunque sea en cortes distintos."),
    4: ("Tronco o cerebelo", "Al menos la mitad de la marca está en el tronco, en el cerebelo o en sus pedúnculos. Entonces no importa qué más toque."),
    5: ("Ninguna", "No está en contacto con un ventrículo lateral ni con la corteza, haya lo que haya en medio."),
}
HELP = [
    ("Qué tiene que hacer", "Verá una marca cada vez. La línea azul es su borde. Mire dónde está y conteste con una tecla del 1 al 5; después, Intro para guardar y seguir."),
    ("Qué quiere decir «tocar»", "Que en al menos un corte, de cualquiera de los tres planos, la línea azul está en contacto con el ventrículo o con la corteza, sin nada en medio: ni sustancia blanca, ni un "
     "núcleo gris, ni líquido. Recorra todos los cortes de la marca con la rueda del ratón y busque siempre los dos contactos, aunque ya haya encontrado uno."),
    ("Qué cuenta como ventrículo lateral", "También el tabique que separa los dos, el plexo coroideo y un cuerno cerrado, mientras se pueda seguir su línea desde el ventrículo abierto."),
    ("Qué imagen manda", "La FLAIR, que es donde se dibujó la marca. La T1 solo ayuda a reconocer la anatomía: está puesta encima con un cálculo que también puede fallar. Si no coinciden, vale la FLAIR."),
    ("Si duda", "Un contacto que no se ve no es un contacto. Conteste lo que ve y marque «Dudo». No se pregunta si la marca es una lesión: solo dónde está."),
    ("Qué no le dirá la ventana", "Si coincide con el programa, de quién es la imagen o cuántas lleva de cada clase. Algunas marcas salen dos veces, para medir si contesta igual. Hasta que termine, no mire "
     "los resultados persona por persona ni comente ninguna marca con nadie, tampoco con Claude."),
    ("Cuándo parar", "Cuando quiera: cada respuesta queda guardada al momento y la próxima vez seguirá donde lo dejó. La parte 1 es la necesaria; las otras siete son voluntarias. Para acabar antes, abra esta "
     "ayuda y pulse «He terminado»."),
]
KEYS = [("1 a 5", "contestar"), ("D", "dudo"), ("Intro", "guardar y seguir"), ("Retroceso", "volver a la marca anterior"), ("Rueda", "pasar cortes en el plano que señala"), ("Ctrl + rueda", "acercar o alejar"),
        ("Clic", "llevar los otros dos planos a ese punto"), ("Arrastrar", "mover la imagen"), ("Espacio", "quitar o poner la línea azul"), ("T", "cambiar entre FLAIR y T1"),
        ("Z", "de cerca o el cerebro entero"), ("V", "ver los vóxeles sin suavizar"), ("R", "volver a la vista del principio"), ("F1", "esta ayuda")]


class Scan:
    """The images of one person and the voxels of the marks."""

    def __init__(self, path):
        with np.load(path) as z:
            self.image, self.sides, self.marks = {"FLAIR": z["flair"], "T1": z["t1"]}, z["sides"].astype(float), z["marks"].astype(int)
            f, t = z["flair_levels"].astype(float), z["t1_levels"].astype(float)                    # ventricle, cortex, white matter
        self.window = {"FLAIR": (0.35 * f[2], 1.95 * f[2]), "T1": (0.6 * t[0], t[2] + 0.45 * (t[2] - t[0]))}

    def mark(self, number):
        return self.marks[self.marks[:, 0] == number][:, 1:]


def start_at(voxels):
    """For each axis, the slice in which the mark is largest."""
    return [int(np.bincount(voxels[:, axis]).argmax()) for axis in range(3)]


def draw_plane(scan, voxels, plane, at, middle, mm, size, kind="FLAIR", line=True, smooth=True, light=0, contrast=0, font=None):
    """One plane as in radiology: the right of the person on the left; the front, or the top, upwards. mm: millimeters per pixel; middle: point (voxels) in the center."""
    u, v, w = PLANES[plane]
    width, height = size
    cut = np.take(scan.image[kind], min(max(at[w], 0), scan.image[kind].shape[w] - 1), axis=w)
    nu, nv = cut.shape
    a, b = mm / scan.sides[u], mm / scan.sides[v]
    c, f = nu - middle[u] - width / 2 * a, nv - middle[v] - height / 2 * b
    picture = Image.fromarray(np.ascontiguousarray(cut[::-1, ::-1].T)).transform((width, height), Image.Transform.AFFINE, (a, 0, c, 0, b, f),
                                                                               Image.Resampling.BICUBIC if smooth else Image.Resampling.NEAREST)
    low, high = scan.window[kind]
    center, half = (low + high) / 2 - light * 0.08 * (high - low), (high - low) / 2 * 0.85 ** contrast
    picture = picture.point([int(min(max((g - center + half) / (2 * half), 0), 1) * 255) for g in range(256)]).convert("RGB")
    pen = ImageDraw.Draw(picture)
    x, y = (lambda i: (nu - i - c) / a), (lambda j: (nv - j - f) / b)
    if line:
        inside = {tuple(p) for p in voxels[voxels[:, w] == at[w]][:, (u, v)].tolist()}
        for i, j in inside:
            for out, ends in (((i - 1, j), (i, j, i, j + 1)), ((i + 1, j), (i + 1, j, i + 1, j + 1)), ((i, j - 1), (i, j, i + 1, j)), ((i, j + 1), (i, j + 1, i + 1, j + 1))):
                if out not in inside:
                    pen.line((x(ends[0]), y(ends[1]), x(ends[2]), y(ends[3])), fill=LINE, width=2)
    # where the mark begins and ends among the slices, on the right edge; the two other planes, as small ticks on the edges
    slices, own = scan.image[kind].shape[w], sorted(set(voxels[:, w].tolist()))
    top, bottom = height * 0.12, height * 0.88
    where = lambda k: bottom - (k + 0.5) / slices * (bottom - top)
    pen.line((width - 9, top, width - 9, bottom), fill="#3a4652", width=3)
    pen.line((width - 9, where(own[-1] + 0.5), width - 9, where(own[0] - 0.5)), fill=LINE, width=5)
    pen.polygon([(width - 14, where(at[w])), (width - 24, where(at[w]) - 6), (width - 24, where(at[w]) + 6)], fill=INK, outline=GROUND)
    cx, cy = x(at[u] + 0.5), y(at[v] + 0.5)
    for p in ((cx, 0, cx, 9), (cx, height - 10, cx, height), (0, cy, 9, cy)):
        pen.line(p, fill="#d9a441", width=2)
    if font:
        def tag(x, y, text, color, anchor):                                        # on a dark ground, so that it can be read over a bright image
            a, b, c, d = pen.textbbox((x, y), text, font=font, anchor=anchor)
            pen.rectangle((a - 7, b - 5, c + 7, d + 5), fill=GROUND)
            pen.text((x, y), text, font=font, fill=color, anchor=anchor)

        left, right = SIDES[plane]
        k = own.index(at[w]) + 1 if at[w] in own else 0
        tag(13, 11, f"{plane.capitalize()} · {kind}", "#f0c36a" if kind == "T1" else INK, "la")
        tag(13, height - 13, f"corte {k} de los {len(own)} de la marca" if k else "corte sin marca", LINE if k else SOFT, "ls")
        tag(13, 47, f"← {left}", SOFT, "la")
        tag(width - 34, 11, f"{right} →", SOFT, "ra")
    return picture


class Record:
    """The file of answers: lines are only added."""

    def __init__(self, path):
        self.path, self.last, self.finished = Path(path), {}, False
        raw = self.path.read_bytes() if self.path.exists() else b""
        for line in raw.decode("utf-8", errors="replace").splitlines():
            try:
                e = json.loads(line)
            except ValueError:                                                     # a line cut short by a power failure stays in the file and does not count
                continue
            if e["event"] == "answer":
                self.last[e["block"], e["position"]] = e
            self.finished |= e["event"] == "finished"
        if raw and not raw.endswith(b"\n"):
            with open(self.path, "ab") as f:
                f.write(b"\n")

    def add(self, event, **data):
        line = {"event": event, "time": datetime.datetime.now().astimezone().isoformat(timespec="seconds"), **data}
        with open(self.path, "a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(line) + "\n")
            f.flush()
            os.fsync(f.fileno())
        if event == "answer":
            self.last[data["block"], data["position"]] = line
        self.finished |= event == "finished"


class Window:
    def __init__(self, folder, answers):
        import tkinter as tk
        self.tk, self.folder, self.items = tk, Path(folder), json.loads((Path(folder) / "list.json").read_text(encoding="utf-8"))
        self.record, self.scans, self.lock = Record(answers), OrderedDict(), threading.Lock()
        sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
        self.record.add("opened", window_sha256=sha(__file__), list_sha256=sha(self.folder / "list.json"))
        self.root = tk.Tk()
        self.root.title("Dónde está cada marca")
        self.root.configure(bg=GROUND)
        self.root.report_callback_exception = self.failed
        self.scale = self.root.winfo_fpixels("1i") / 96
        self.root.minsize(int(1000 * self.scale), int(620 * self.scale))
        self.font = ImageFont.truetype("segoeui.ttf", int(14 * self.scale))
        self.now, self.answer, self.doubt, self.page, self.drag, self.over = None, None, False, None, None, "axial"
        self.kind, self.line, self.smooth, self.light, self.contrast = "FLAIR", True, True, 0, 0
        self.drafts, self.t1_seen = {}, False                                      # answers chosen and not yet saved, kept while the window is open
        for key, action in {"<Return>": self.save, "<BackSpace>": self.back, "<space>": lambda: self.switch("line"), "<F1>": self.help}.items():
            self.root.bind(key, lambda e, act=action: act())
        self.root.bind("<Key>", self.key)
        self.resume()

    # ---------- texts and pieces
    def write(self, parent, text, size=11, color=INK, weight="normal", bg=None, **pack):
        wrap = pack.pop("wrap", 0)
        label = self.tk.Label(parent, text=text, font=("Segoe UI", size, weight), fg=color, bg=bg or parent["bg"], justify="left", anchor="w", wraplength=int(wrap * self.scale))
        label.pack(**{"anchor": "w", **pack})
        return label

    def button(self, parent, text, action, strong=False, **pack):
        b = self.tk.Button(parent, text=text, command=action, font=("Segoe UI", 11 if strong else 9, "bold" if strong else "normal"), bg=BLUE if strong else PANEL, fg="#ffffff" if strong else INK,
                           activebackground="#2b83cc" if strong else EDGE, activeforeground="#ffffff", relief="flat", bd=0, padx=int((18 if strong else 9) * self.scale), pady=int((8 if strong else 4) * self.scale),
                           cursor="hand2", takefocus=0, highlightthickness=0, disabledforeground="#6d7a87")
        b.pack(**{"side": "left", "padx": 3, **pack})
        return b

    def clear(self):
        for child in self.root.winfo_children():
            child.destroy()
        self.page = self.tk.Frame(self.root, bg=GROUND)
        self.page.pack(fill="both", expand=True)

    def message(self, title, paragraphs, buttons):
        self.clear()
        self.now = None
        box = self.tk.Frame(self.page, bg=GROUND)
        box.place(relx=0.5, rely=0.5, anchor="center")
        self.write(box, title, 20, weight="bold", pady=(0, 10))
        for p in paragraphs:
            self.write(box, p, 12, wrap=760, pady=(0, 10))
        row = self.tk.Frame(box, bg=GROUND)
        row.pack(anchor="w", pady=(12, 0))
        for text, action, strong in buttons:
            self.button(row, text, action, strong, padx=(0, 10))

    def help(self):
        back = self.now
        self.keep()
        self.clear()
        self.now = None
        box = self.tk.Frame(self.page, bg=GROUND)
        box.place(relx=0.5, rely=0.5, anchor="center")
        self.write(box, "Dónde está cada marca", 20, weight="bold", pady=(0, 8))
        cols = self.tk.Frame(box, bg=GROUND)
        cols.pack(anchor="w")
        left, right = self.tk.Frame(cols, bg=GROUND), self.tk.Frame(cols, bg=GROUND)
        left.pack(side="left", anchor="n", padx=(0, int(44 * self.scale)))
        right.pack(side="left", anchor="n")
        for title, text in HELP:
            self.write(left, title, 11, "#7cc4f5", "bold", pady=(8, 0))
            self.write(left, text, 10, wrap=560)
        self.write(right, "Las cinco respuestas", 11, "#7cc4f5", "bold", pady=(8, 2))
        for n, (name, text) in ANSWERS.items():
            self.write(right, f"{n}  {name}", 10, weight="bold", pady=(4, 0))
            self.write(right, text, 9, SOFT, wrap=470)
        self.write(right, "Teclas", 11, "#7cc4f5", "bold", pady=(12, 2))
        grid = self.tk.Frame(right, bg=GROUND)
        grid.pack(anchor="w")
        for i, (k, what) in enumerate(KEYS):
            r, c = i % 7, 2 * (i // 7)
            self.tk.Label(grid, text=k, font=("Segoe UI", 9, "bold"), fg=INK, bg=GROUND, anchor="w").grid(row=r, column=c, sticky="w", padx=(0, 8))
            self.tk.Label(grid, text=what, font=("Segoe UI", 9), fg=SOFT, bg=GROUND, anchor="w").grid(row=r, column=c + 1, sticky="w", padx=(0, 18))
        row = self.tk.Frame(box, bg=GROUND)
        row.pack(anchor="w", pady=(18, 0))
        self.button(row, "Seguir" if back is not None or self.record.last else "Empezar con el ensayo", lambda: self.show(back) if back is not None else self.next(), True, padx=(0, 10))
        if all((m["block"], m["position"]) in self.record.last for m in self.items if m["block"] == 1):
            self.button(row, "He terminado", self.sure, padx=(0, 10))
        if self.record.last:
            self.button(row, "Cerrar y seguir otro día", self.root.destroy)

    # ---------- which mark comes now
    def pending(self):
        return next((i for i, m in enumerate(self.items) if (m["block"], m["position"]) not in self.record.last), None)

    def resume(self):
        if self.record.finished:
            return self.message("Ya terminó", ["Sus respuestas están guardadas. Dígale a Claude: «ya terminé las marcas»."], [("Cerrar", self.root.destroy, True)])
        self.next() if self.record.last else self.help()

    def next(self):
        i = self.pending()
        blocks = max(m["block"] for m in self.items)
        done = blocks if i is None else self.items[i]["block"] - 1                 # the last complete part
        fresh = i is None or i > 0 and self.items[i]["block"] != self.items[i - 1]["block"]
        if fresh and done == 0:
            n = sum(m["block"] == 1 for m in self.items)
            return self.message("Terminó el ensayo", [f"Ahora empieza la parte 1: {n} marcas, mezcladas al azar. Estas ya cuentan.", "Puede cerrar cuando quiera y seguir otro día."], [("Empezar la parte 1", lambda: self.show(i), True), ("Ver la ayuda", self.help, False)])
        if fresh:
            shutil.copy(self.record.path, self.record.path.with_name(f"{self.record.path.stem}_parte{done}.jsonl"))
            if i is None:
                return self.message("Ha mirado todas las marcas", ["Eran las 789. Pulse el botón para dar las respuestas por definitivas."], [("He terminado", self.finish, True)])
            n = sum(m["block"] == done + 1 for m in self.items)
            return self.message(f"Terminó la parte {done} de {blocks}", [
                "Con esto ya se puede contar." if done == 1 else "Todo guardado.",
                f"Si sigue, la parte {done + 1} tiene {n} marcas. Si llega hasta la última, el resultado principal del artículo se podrá dar también con sus zonas, sin estimar nada. No hay prisa: puede cerrar y seguir otro día.",
                "Si prefiere dejarlo aquí, pulse «He terminado». Después ya no podrá añadir más, porque entonces se hará el recuento. También puede empezar otra parte y terminar en cualquier momento desde la ayuda (F1)."],
                [(f"Seguir con la parte {done + 1}", lambda: self.show(i), True), ("He terminado", self.sure, False), ("Cerrar y seguir otro día", self.root.destroy, False)])
        self.show(i)

    def sure(self):
        self.message("¿Lo da por terminado?", ["Se contarán las partes completas. Las respuestas de una parte a medias se publicarán, pero no se contarán.", "Después de esto la ventana no admite más respuestas."], [("Sí, he terminado", self.finish, True), ("No, volver", self.next, False)])

    def finish(self):
        self.record.add("finished")
        self.resume()

    # ---------- the images
    def scan(self, code):
        with self.lock:
            if code not in self.scans:
                self.scans[code] = Scan(self.folder / f"{code}.npz")
                while len(self.scans) > 4:
                    self.scans.popitem(last=False)
            self.scans.move_to_end(code)
            return self.scans[code]

    def show(self, i):
        self.clear()
        m = self.items[i]
        self.now, self.data = i, self.scan(m["code"])
        self.voxels = self.data.mark(m["mark"])
        old = self.record.last.get((m["block"], m["position"]))
        self.answer, self.doubt = self.drafts.get(i) or (old and old["answer"], bool(old and old["doubt"]))
        self.since, self.t1_seen = time.time(), False
        self.kind, self.line = "FLAIR", True
        self.lay_out(m)
        self.view()
        if i + 1 < len(self.items):
            threading.Thread(target=self.scan, args=(self.items[i + 1]["code"],), daemon=True).start()          # the next image is made ready

    def view(self):
        self.at, self.wide = start_at(self.voxels), NEAR
        self.middle = [a + 0.5 for a in self.at]
        self.paint()

    def lay_out(self, m):
        tk, s = self.tk, self.scale
        bar = tk.Frame(self.page, bg=GROUND)
        bar.pack(fill="x", padx=int(14 * s), pady=(int(8 * s), int(4 * s)))
        same = [x["position"] for x in self.items if x["block"] == m["block"]]
        k = same.index(m["position"]) + 1
        self.write(bar, f"Ensayo · {k} de {len(same)}" if m["block"] == 0 else f"Parte {m['block']} · marca {k} de {len(same)}", 12, weight="bold", side="left")
        track = tk.Canvas(bar, width=int(190 * s), height=int(6 * s), bg=EDGE, highlightthickness=0)
        track.create_rectangle(0, 0, 190 * s * (k - 1) / len(same), 6 * s, fill=LINE, width=0)
        track.pack(side="left", padx=int(14 * s))
        tools = tk.Frame(bar, bg=GROUND)
        tools.pack(side="right")
        self.tools = {"kind": self.button(tools, "", lambda: self.switch("kind")), "line": self.button(tools, "", lambda: self.switch("line")), "wide": self.button(tools, "", lambda: self.switch("wide")),
                      "smooth": self.button(tools, "", lambda: self.switch("smooth"))}
        for name, what in (("Brillo", "light"), ("Contraste", "contrast")):
            self.write(tools, name, 9, SOFT, side="left", padx=(10, 0))
            self.button(tools, "−", lambda w=what: self.shift(w, -1), padx=1)
            self.button(tools, "+", lambda w=what: self.shift(w, 1), padx=1)
        self.button(tools, "Como al principio (R)", self.restore, padx=(10, 3))
        self.button(tools, "Ayuda (F1)", self.help)

        ask = tk.Frame(self.page, bg=PANEL)
        ask.pack(side="bottom", fill="x")
        inner = tk.Frame(ask, bg=PANEL)
        inner.pack(fill="x", padx=int(14 * s), pady=int(10 * s))
        head = tk.Frame(inner, bg=PANEL)
        head.pack(fill="x", pady=(0, int(8 * s)))
        self.write(head, "¿Dónde está la marca?", 14, weight="bold", side="left")
        self.write(head, "Recorra todos sus cortes con la rueda del ratón. Tocar: en al menos un corte hay contacto, sin nada en medio. Vale la FLAIR.", 10, SOFT, side="left", padx=int(16 * s))
        self.go = self.button(head, "Guardar y seguir  (Intro)", self.save, True, side="right", padx=(10, 0))
        self.unsure = self.button(head, "", lambda: self.switch("doubt"), side="right")
        self.back_button = self.button(head, "Anterior (Retroceso)", self.back, side="right")
        row = tk.Frame(inner, bg=PANEL)
        row.pack(fill="x")
        self.cards = {}
        for n, (name, text) in ANSWERS.items():
            card = tk.Frame(row, bg=GROUND, highlightthickness=2, highlightbackground=EDGE, cursor="hand2")
            card.grid(row=0, column=n, sticky="nsew", padx=int(4 * s))
            row.columnconfigure(n, weight=1, uniform="card")
            top = tk.Label(card, text=f"{n}   {name}", font=("Segoe UI", 12, "bold"), fg=INK, bg=GROUND, anchor="w")
            top.pack(fill="x", padx=int(12 * s), pady=(int(9 * s), 0))
            low = tk.Label(card, text=text, font=("Segoe UI", 9), fg=SOFT, bg=GROUND, anchor="nw", justify="left")
            low.pack(fill="both", expand=True, padx=int(12 * s), pady=(int(2 * s), int(9 * s)))
            card.bind("<Configure>", lambda e, label=low: label.config(wraplength=e.width - int(28 * s)))
            for part in (card, top, low):
                part.bind("<Button-1>", lambda e, n=n: self.choose(n))
            self.cards[n] = (card, top, low)

        planes = tk.Frame(self.page, bg=GROUND)
        planes.pack(fill="both", expand=True, padx=int(10 * s), pady=int(4 * s))
        self.panes, self.photos = {}, {}
        for column, plane in enumerate(PLANES):
            pane = tk.Canvas(planes, bg="#000000", highlightthickness=0, cursor="crosshair")
            pane.grid(row=0, column=column, sticky="nsew", padx=int(4 * s))
            planes.columnconfigure(column, weight=1, uniform="plane")
            pane.bind("<Configure>", lambda e: self.paint())
            pane.bind("<Enter>", lambda e, p=plane: setattr(self, "over", p))
            pane.bind("<MouseWheel>", lambda e, p=plane: self.wheel(e, p))
            pane.bind("<ButtonPress-1>", lambda e, p=plane: setattr(self, "drag", [p, e.x, e.y, False]))
            pane.bind("<B1-Motion>", self.move)
            pane.bind("<ButtonRelease-1>", self.release)
            self.panes[plane] = pane
        planes.rowconfigure(0, weight=1)
        self.state()

    def state(self):
        """Buttons and cards say what is on."""
        self.tools["kind"].config(text="Ver T1 (T)" if self.kind == "FLAIR" else "Ver FLAIR (T)")
        self.tools["line"].config(text="Quitar la línea (espacio)" if self.line else "Poner la línea (espacio)")
        self.tools["wide"].config(text="Cerebro entero (Z)" if getattr(self, "wide", NEAR) < 160 else "De cerca (Z)")
        self.tools["smooth"].config(text="Ver vóxeles (V)" if self.smooth else "Suavizar (V)")
        self.unsure.config(text="Dudo (D)", bg="#8a5a12" if self.doubt else EDGE, fg="#ffffff" if self.doubt else INK)
        self.go.config(state="normal" if self.answer else "disabled", bg=BLUE if self.answer else EDGE)
        self.back_button.config(state="normal" if self.previous() is not None else "disabled")
        for n, (card, top, low) in self.cards.items():
            on = n == self.answer
            card.config(bg=BLUE if on else GROUND, highlightbackground=LINE if on else EDGE)
            top.config(bg=BLUE if on else GROUND)
            low.config(bg=BLUE if on else GROUND, fg="#e4f1fb" if on else SOFT)

    def paint(self):
        if self.now is None:
            return
        for plane, pane in self.panes.items():
            size = (pane.winfo_width(), pane.winfo_height())
            if min(size) < 50:
                continue
            picture = draw_plane(self.data, self.voxels, plane, self.at, self.middle, self.wide / min(size), size, self.kind, self.line, self.smooth, self.light, self.contrast, self.font)
            self.photos[plane] = ImageTk.PhotoImage(picture)
            pane.delete("all")
            pane.create_image(0, 0, anchor="nw", image=self.photos[plane])

    # ---------- what the author does
    def wheel(self, e, plane):
        step = 1 if e.delta > 0 else -1
        if e.state & 4:                                                            # Ctrl: nearer or farther
            self.wide = min(max(self.wide * 0.88 ** step, 25), 300)
            self.state()
        else:
            self.through(plane, step)
        self.paint()

    def through(self, plane, step):
        axis = PLANES[plane][2]
        self.at[axis] = min(max(self.at[axis] + step, 0), self.data.image["FLAIR"].shape[axis] - 1)

    def millimeters(self, plane):
        pane = self.panes[plane]
        return self.wide / min(pane.winfo_width(), pane.winfo_height())

    def move(self, e):
        if not self.drag:
            return
        plane, x, y, moved = self.drag
        if not moved and abs(e.x - x) + abs(e.y - y) < 5:
            return
        mm = self.millimeters(plane)
        for axis, d in zip(PLANES[plane][:2], (e.x - x, e.y - y)):
            self.middle[axis] += d * mm / self.data.sides[axis]
        self.drag = [plane, e.x, e.y, True]
        self.paint()

    def release(self, e):
        if not self.drag:
            return
        plane, x, y, moved = self.drag
        self.drag = None
        if not moved:                                                              # a click: the two other planes go to that point
            pane, mm = self.panes[plane], self.millimeters(plane)
            for axis, d in zip(PLANES[plane][:2], (e.x - pane.winfo_width() / 2, e.y - pane.winfo_height() / 2)):
                self.at[axis] = int(min(max(self.middle[axis] - d * mm / self.data.sides[axis], 0), self.data.image["FLAIR"].shape[axis] - 1))
            self.paint()

    def switch(self, what):
        if self.now is None:
            return
        if what == "kind":
            self.kind = "T1" if self.kind == "FLAIR" else "FLAIR"
            self.t1_seen = True
        elif what == "wide":
            self.wide = WHOLE if self.wide < 160 else NEAR
            shape = self.data.image["FLAIR"].shape
            self.middle = [n / 2 for n in shape] if self.wide == WHOLE else [a + 0.5 for a in self.at]
        else:
            setattr(self, what, not getattr(self, what))
        self.state()
        self.paint()

    def shift(self, what, step):
        setattr(self, what, min(max(getattr(self, what) + step, -6), 6))
        self.paint()

    def restore(self):
        if self.now is None:
            return
        self.kind, self.line, self.smooth, self.light, self.contrast = "FLAIR", True, True, 0, 0
        self.view()
        self.state()

    def key(self, e):
        if self.now is None:
            return
        c = (e.char or "").lower()
        if c in "12345" and c:
            self.choose(int(c))
        elif c in ("t", "z", "v", "d"):
            self.switch({"t": "kind", "z": "wide", "v": "smooth", "d": "doubt"}[c])
        elif c == "r":
            self.restore()
        elif c in ("+", "-"):
            self.wide = min(max(self.wide * (0.88 if c == "+" else 1 / 0.88), 25), 300)
            self.state()
            self.paint()
        elif e.keysym in ("Up", "Down"):
            self.through(self.over, 1 if e.keysym == "Up" else -1)
            self.paint()

    def choose(self, n):
        self.answer = n
        self.state()

    def previous(self):
        i = self.now
        return i - 1 if i and self.items[i - 1]["block"] == self.items[i]["block"] else None

    def keep(self):
        """An answer chosen and not saved is there again when the mark comes back."""
        if self.now is not None and self.answer:
            self.drafts[self.now] = (self.answer, self.doubt)

    def back(self):
        if self.now is not None and self.previous() is not None:
            self.keep()
            self.show(self.previous())

    def save(self):
        if self.now is None or not self.answer:
            return
        m, i = self.items[self.now], self.now
        self.record.add("answer", block=m["block"], position=m["position"], code=m["code"], mark=m["mark"], answer=self.answer, doubt=self.doubt, seconds=round(time.time() - self.since, 1),
                        image=self.kind, t1_seen=self.t1_seen)
        self.drafts.pop(i, None)
        after = self.items[i + 1] if i + 1 < len(self.items) else None
        if after and (after["block"], after["position"]) in self.record.last and after["block"] == m["block"]:
            return self.show(i + 1)                                                # coming back from an earlier mark
        self.next()

    def failed(self, *what):
        from tkinter import messagebox
        text = "".join(traceback.format_exception(*what))
        self.record.path.with_suffix(".errors.txt").open("a", encoding="utf-8").write(f"{datetime.datetime.now()}\n{text}\n")
        messagebox.showerror("Algo ha fallado", "Sus respuestas están guardadas. Cierre la ventana, vuelva a abrirla y dígaselo a Claude.\n\n" + text[-400:])


def only_one(answers):
    """The window cannot be open twice: two copies would write in the same file."""
    import msvcrt
    f = open(Path(answers).with_suffix(".lock"), "w")
    try:
        msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        return f
    except OSError:
        return None


if __name__ == "__main__":
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except (AttributeError, OSError):
        pass
    held = only_one(sys.argv[2])
    if held is None:
        import tkinter
        from tkinter import messagebox
        tkinter.Tk().withdraw()
        messagebox.showinfo("Ya está abierta", "La ventana de las marcas ya está abierta en su ordenador.")
    else:
        window = Window(sys.argv[1], sys.argv[2])
        window.root.state("zoomed")
        window.root.mainloop()
