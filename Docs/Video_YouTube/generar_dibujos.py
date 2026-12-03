#!/usr/bin/env python3
"""Genera los programas de dibujo para el video de YouTube de Atta-Bot STEM.

Cuatro programas en el formato que envía la app (bloques de 5 caracteres):
  1. "ATTABOTS" en letras de bloque (se divide en programas si no cabe)
  2. Copo de nieve de Koch (nivel 2)
  3. Curva de Hilbert cerrada / Moore (orden 3)  [antes: Sierpinski, poco preciso]
  4. Árbol fractal binario (profundidad 4)

Límites del firmware (Robot/CodigoESP32/CodigoESP32.ino, upstream):
  - mensaje BLE de 500 caracteres como máximo, es decir 100 bloques contando ATINI y ATFIN
  - ciclos (CI/CIFIN) de un solo nivel, sin anidar
  - distancias en cm enteros (3 dígitos) y giros en grados enteros (0..359)

Supone que el lápiz está en el centro de giro del robot y que el robot
empieza viendo hacia +x (la dirección en que se escribe), con el lápiz arriba.

Uso: python3 generar_dibujos.py   -> escribe los .txt, los .svg y PROGRAMAS.md
"""
import math
import os

MAX_BLOQUES = 100            # 500 caracteres / 5
OUT = os.path.dirname(os.path.abspath(__file__))


# ---------------------------------------------------------------- utilidades
def cmd(code, n=None):
    return code if n is None else f"{code}{int(n):03d}"


def optimizar(cmds):
    """Une giros y avances consecutivos y quita los que valen cero."""
    out = []
    for c in cmds:
        k, v = c[:2], c[2:]
        if out and v.isdigit() and out[-1][2:].isdigit():
            pk, pv = out[-1][:2], int(out[-1][2:])
            if k in ("GI", "GD") and pk in ("GI", "GD"):
                net = (pv if pk == "GI" else -pv) + (int(v) if k == "GI" else -int(v))
                net = (net + 180) % 360 - 180
                out.pop()
                if net:
                    out.append(cmd("GI" if net > 0 else "GD", abs(net)))
                continue
            if k == pk and k in ("AV", "RE"):
                out[-1] = cmd(k, pv + int(v))
                continue
        if v.isdigit() and int(v) == 0 and k in ("GI", "GD", "AV", "RE"):
            continue
        out.append(c)
    return out


class Tortuga:
    """Convierte trazos (polilíneas en cm) en comandos AV/RE/GI/GD/HE."""

    def __init__(self):
        self.x = self.y = 0.0
        self.h = 0               # grados, entero
        self.pen = False
        self.cmds = []

    def lapiz(self, abajo):
        if abajo != self.pen:
            self.cmds.append("HEINI" if abajo else "HEFIN")
            self.pen = abajo

    def ir(self, x, y):
        dx, dy = x - self.x, y - self.y
        d = round(math.hypot(dx, dy))
        if d == 0:
            return
        ang = math.degrees(math.atan2(dy, dx))
        delta = (ang - self.h + 180) % 360 - 180
        if abs(abs(delta) - 180) < 0.5:          # hacia atrás: retroceder sin girar
            self.cmds.append(cmd("RE", d))
            sgn = -1
        else:
            g = round(delta)
            if g > 0:
                self.cmds.append(cmd("GI", g))
            elif g < 0:
                self.cmds.append(cmd("GD", -g))
            self.h = (self.h + g) % 360
            self.cmds.append(cmd("AV", d))
            sgn = 1
        # posición real después de redondear (el error no se acumula)
        self.x += sgn * d * math.cos(math.radians(self.h))
        self.y += sgn * d * math.sin(math.radians(self.h))

    def costo_trazo(self, pts):
        t = Tortuga()
        t.x, t.y, t.h, t.pen = self.x, self.y, self.h, self.pen
        t.trazo(pts)
        return len(optimizar(t.cmds))

    def trasladar(self, x, y):
        """Con el lápiz arriba, ir en horizontal y vertical (sin diagonales).

        Las diagonales piden giros como 147° que se redondean y dejan la letra
        siguiente torcida; con ángulos rectos no hay redondeo.
        """
        if round(self.x) == x or round(self.y) == y:
            self.ir(x, y)
            return
        mejor = None
        for esquina in ((x, self.y), (self.x, y)):
            t = Tortuga()
            t.x, t.y, t.h, t.pen = self.x, self.y, self.h, self.pen
            t.ir(*esquina)
            t.ir(x, y)
            if mejor is None or len(optimizar(t.cmds)) < mejor[0]:
                mejor = (len(optimizar(t.cmds)), esquina)
        self.ir(*mejor[1])
        self.ir(x, y)

    def trazo(self, pts):
        self.lapiz(False)
        self.trasladar(*pts[0])
        self.lapiz(True)
        for p in pts[1:]:
            self.ir(*p)


def simular(cmds):
    """Ejecuta los comandos (con ciclos de un nivel) y devuelve los segmentos dibujados."""
    x = y = 0.0
    h = 0.0
    pen = False
    segs = []
    pila = None
    i = 0
    while i < len(cmds):
        c = cmds[i]
        k, v = c[:2], c[2:]
        if c == "HEINI":
            pen = True
        elif c == "HEFIN":
            pen = False
        elif c == "CIFIN":
            pila[1] -= 1
            if pila[1] > 0:
                i = pila[0]
        elif k == "CI":
            pila = [i, int(v)]
        elif k in ("AV", "RE"):
            d = int(v) * (1 if k == "AV" else -1)
            nx, ny = x + d * math.cos(math.radians(h)), y + d * math.sin(math.radians(h))
            if pen:
                segs.append((x, y, nx, ny))
            x, y = nx, ny
        elif k == "GI":
            h += int(v)
        elif k == "GD":
            h -= int(v)
        i += 1
    return segs


def svg(segs, titulo, ruta):
    xs = [p for s in segs for p in (s[0], s[2])] + [0]
    ys = [p for s in segs for p in (s[1], s[3])] + [0]
    m = 5
    x0, x1, y0, y1 = min(xs) - m, max(xs) + m, min(ys) - m, max(ys) + m
    w, h = x1 - x0, y1 - y0
    esc = 600 / max(w, h)
    lineas = "\n".join(
        f'<line x1="{(a - x0) * esc:.1f}" y1="{(y1 - b) * esc:.1f}" '
        f'x2="{(c - x0) * esc:.1f}" y2="{(y1 - d) * esc:.1f}"/>'
        for a, b, c, d in segs)
    ox, oy = (0 - x0) * esc, (y1 - 0) * esc
    with open(ruta, "w") as f:
        f.write(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{w * esc:.0f}" height="{h * esc + 30:.0f}" '
            f'viewBox="0 0 {w * esc:.0f} {h * esc + 30:.0f}">'
            f'<rect width="100%" height="100%" fill="white"/>'
            f'<text x="8" y="{h * esc + 22:.0f}" font-family="sans-serif" font-size="16">'
            f'{titulo} · {w - 2 * m:.0f} × {h - 2 * m:.0f} cm</text>'
            f'<g stroke="#1a5c2e" stroke-width="3" stroke-linecap="round">{lineas}</g>'
            f'<circle cx="{ox:.1f}" cy="{oy:.1f}" r="6" fill="#d33"/></svg>')


# ---------------------------------------------------------------- 1. ATTABOTS
ALTO, ANCHO, SEP = 20, 10, 3      # cm

# Letras de bloque (origen abajo a la izquierda). Se permite repasar una línea.
LETRAS = {
    "A": [[(0, 0), (0, 20), (10, 20), (10, 10), (0, 10), (10, 10), (10, 0)]],
    "T": [[(0, 20), (10, 20), (5, 20), (5, 0)]],
    "B": [[(0, 0), (0, 20), (8, 20), (8, 10), (0, 10), (10, 10), (10, 0), (0, 0)]],
    "O": [[(0, 0), (0, 20), (10, 20), (10, 0), (0, 0)]],
    "S": [[(10, 20), (0, 20), (0, 10), (10, 10), (10, 0), (0, 0)]],
}


def texto(palabra, x_inicio=0):
    t = Tortuga()
    for n, letra in enumerate(palabra):
        ox = x_inicio + n * (ANCHO + SEP)
        for trazo in LETRAS[letra]:
            pts = [(ox + a, b) for a, b in trazo]
            # recorrer el trazo en el sentido que salga más barato
            if t.costo_trazo(pts[::-1]) < t.costo_trazo(pts):
                pts = pts[::-1]
            t.trazo(pts)
    t.lapiz(False)
    return t


# ---------------------------------------------------------------- 2. Koch
def koch(nivel, lado):
    seg = lado // 3 ** nivel

    def lado_k(n):
        if n == 0:
            return [cmd("AV", seg)]
        r = []
        for giro in (None, ("GI", 60), ("GD", 120), ("GI", 60)):
            if giro:
                r.append(cmd(*giro))
            r += lado_k(n - 1)
        return r

    # el copo se dibuja hacia la derecha (giros de 120° a la derecha entre lados)
    cuerpo = optimizar(lado_k(nivel) + [cmd("GD", 120)])
    return ["HEINI", cmd("CI", 3)] + cuerpo + ["CIFIN", "HEFIN"]


# ---------------------------------------------------------------- 3. Sierpinski
def sierpinski(orden, lado):
    """Triángulo de Sierpinski: s(n) = 3 veces { s(n-1, L/2); avanza L; gira 120° }.

    El avance de L repasa el lado del triángulo grande, que ya es parte del dibujo,
    así que el lápiz nunca se levanta. El nivel exterior se hace con un ciclo CI003.
    """
    def s(n, L):
        if n == 0:
            return [cmd("AV", L), cmd("GI", 120)] * 3
        r = []
        for _ in range(3):
            r += s(n - 1, L // 2) + [cmd("AV", L), cmd("GI", 120)]
        return r

    cuerpo = optimizar(s(orden - 1, lado // 2) + [cmd("AV", lado), cmd("GI", 120)])
    return ["HEINI", cmd("CI", 3)] + cuerpo + ["CIFIN", "HEFIN"]


# ---------------------------------------------------------------- 3b. Moore (Hilbert cerrada)
def moore(orden, seg):
    """Curva de Moore: la versión cerrada de la curva de Hilbert.

    L-system: L -> -RF+LFL+FR-, R -> +LF-RFR-FL+, axioma LFL+F+LFL+F.
    Solo usa giros de 90°. Como el axioma es dos veces "LFL+F+", la mitad se
    repite con un ciclo CI002 y el programa cabe en un solo envío.
    """
    reglas = {"L": "-RF+LFL+FR-", "R": "+LF-RFR-FL+"}
    s = "LFL+F+"
    for _ in range(orden - 1):
        s = "".join(reglas.get(ch, ch) for ch in s)
    r = []
    for ch in s:
        if ch == "F":
            r.append(cmd("AV", seg))
        elif ch == "+":
            r.append(cmd("GI", 90))
        elif ch == "-":
            r.append(cmd("GD", 90))
    return ["HEINI", cmd("CI", 2)] + optimizar(r) + ["CIFIN", "HEFIN"]


# ---------------------------------------------------------------- 4. Árbol
def arbol(profundidad, tronco, angulo=25, razon=0.7):
    """Árbol binario. Dibuja solo al avanzar: al devolverse por la rama sube el lápiz."""
    def rama(largo, n):
        r = ["HEINI", cmd("AV", largo)]
        if n > 1:
            hijo = round(largo * razon)
            r += [cmd("GI", angulo)] + rama(hijo, n - 1)
            r += [cmd("GD", 2 * angulo)] + rama(hijo, n - 1)
            r += [cmd("GI", angulo)]
        r += ["HEFIN", cmd("RE", largo)]
        return r

    # quitar HEINI/HEFIN repetidos: el lápiz solo cambia cuando hace falta
    limpio, abajo = [], False
    for c in optimizar(rama(tronco, profundidad)):
        if c in ("HEINI", "HEFIN"):
            if (c == "HEINI") == abajo:
                continue
            abajo = c == "HEINI"
        limpio.append(c)
    # el árbol crece hacia arriba: primero se gira 90° a la izquierda
    return [cmd("GI", 90)] + limpio


# ---------------------------------------------------------------- salida
LEGIBLE = {"AV": "Avanzar {} cm", "RE": "Retroceder {} cm", "GI": "Girar a la izquierda {}°",
           "GD": "Girar a la derecha {}°", "CI": "Ciclo abierto · {} veces"}
FIJOS = {"HEINI": "Lápiz activado (baja)", "HEFIN": "Lápiz desactivado (sube)",
         "CIFIN": "Ciclo cerrado", "ATINI": "Inicio", "ATFIN": "Fin"}


def legible(c):
    return FIJOS.get(c) or LEGIBLE[c[:2]].format(int(c[2:]))


def empaquetar(cmds):
    return ["ATINI"] + cmds + ["ATFIN"]


def partir_texto(palabra):
    """Devuelve la lista de programas (uno o varios) para escribir la palabra."""
    prog = optimizar(texto(palabra).cmds)
    if len(prog) + 2 <= MAX_BLOQUES:
        return [(palabra, prog)]
    # dividir en dos mitades; la segunda empieza donde terminó la primera
    mitad = len(palabra) // 2
    a, b = palabra[:mitad], palabra[mitad:]
    ta = texto(a)
    tb = Tortuga()
    tb.x, tb.y, tb.h = ta.x, ta.y, ta.h
    for n, letra in enumerate(b):
        ox = (mitad + n) * (ANCHO + SEP)
        for trazo in LETRAS[letra]:
            pts = [(ox + p, q) for p, q in trazo]
            if tb.costo_trazo(pts[::-1]) < tb.costo_trazo(pts):
                pts = pts[::-1]
            tb.trazo(pts)
    tb.lapiz(False)
    return [(a, optimizar(ta.cmds)), (b, optimizar(tb.cmds))]


def main():
    programas = []
    partes = partir_texto("ATTABOTS")
    for i, (nombre, p) in enumerate(partes, 1):
        sufijo = f" (parte {i} de {len(partes)}: {nombre})" if len(partes) > 1 else ""
        programas.append((f"1_attabots{'_' + str(i) if len(partes) > 1 else ''}",
                          f"Atta 1 · ATTABOTS{sufijo}", p))
    programas += [
        ("2_koch", "Atta 2 · Copo de nieve de Koch (nivel 2, lado 54 cm)", koch(2, 54)),
        ("3_hilbert", "Atta 3 · Curva de Hilbert cerrada (Moore, orden 3, 56 cm)",
         moore(3, 8)),
        ("4_arbol", "Atta 4 · Árbol fractal binario (profundidad 4, tronco 25 cm)", arbol(4, 25)),
    ]

    # simulación conjunta del texto (las partes se encadenan)
    texto_total = [c for n, _, p in programas if n.startswith("1_") for c in p]

    md = ["# Programas de dibujo para el video\n",
          "Generado por `generar_dibujos.py`. Cada bloque es una cadena lista para enviar "
          "(máximo 100 bloques de 5 caracteres por programa).\n"]
    web = []
    for nombre, titulo, p in programas:
        full = empaquetar(p)
        assert len(full) <= MAX_BLOQUES, (nombre, len(full))
        cadena = "".join(full)
        with open(os.path.join(OUT, nombre + ".txt"), "w") as f:
            f.write(cadena + "\n")
        segs = simular(texto_total if nombre.startswith("1_") else p)
        svg(segs, titulo.split(" (parte")[0], os.path.join(
            OUT, ("1_attabots" if nombre.startswith("1_") else nombre) + ".svg"))
        md.append(f"## {titulo}\n\n{len(full)} bloques · {len(cadena)} caracteres\n\n"
                  f"```\n{cadena}\n```\n\nPaso a paso (para teclearlo en la app):\n\n"
                  + "\n".join(f"{i}. `{c}` → {legible(c)}" for i, c in enumerate(p, 1)) + "\n")
        web.append({"id": nombre, "titulo": titulo, "cadena": cadena, "bloques": len(full),
                     "svg": open(os.path.join(OUT, ("1_attabots" if nombre.startswith("1_")
                                                    else nombre) + ".svg")).read()})
        print(f"{nombre:16s} {len(full):3d} bloques")
    with open(os.path.join(OUT, "PROGRAMAS.md"), "w") as f:
        f.write("\n".join(md))
    # página para mandar los programas por Bluetooth desde Chrome/Edge
    import json
    plantilla = open(os.path.join(OUT, "plantilla_envio.html"), encoding="utf-8").read()
    with open(os.path.join(OUT, "enviar_programas.html"), "w", encoding="utf-8") as f:
        f.write(plantilla.replace("/*PROGRAMAS*/[]", json.dumps(web, ensure_ascii=False)))


if __name__ == "__main__":
    main()
