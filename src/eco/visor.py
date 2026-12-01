"""El visor ("El visor (fase 1)", en el spec ECOSISTEMA_SOLO): abre una foto de una corrida y la deja andar.

    python ecosistema.py --visor results/eco_s1_evolucion              # la carpeta: su foto_ultima.npz, y la sigue
    python ecosistema.py --visor results/eco_s1_evolucion/foto_0.npz   # una foto

Anda desde la foto con las reglas de su corrida (nacen, con mutación si la corrida tiene herencia, y mueren) y con
su propio azar: la foto no guarda el generador. No guarda nada y no toca la corrida: la foto se lee entera y se
cierra enseguida (corrida.leer_foto). Con una carpeta, cada 10 s mira si foto_ultima.npz cambió y, si cambió,
salta a la nueva. Cada tecla, cada clic y cada salto dejan su print (LEC-004).

El mapa va a la izquierda (960×800) y el panel a la derecha (240), como en v1, con los sprites de v1.
"""
import collections
import csv
import os
import random
import time

import numpy as np
import pygame

from src.analytics.boletin import escala, numero
from src.eco.corrida import leer_foto, ruta_por_defecto
from src.eco.mundo import C_HAMBRE, C_NACIMIENTOS, C_VEJEZ, Mundo
from src.eco.parametros import ParametrosEco
from src.eco.vision import T_AGENTE, T_ARBOL, T_HACHA, T_MANZANA, T_PARED, llenar_grilla, rayos_agente
from src.ui import fuentes
from src.ui.graficos import APAGADO, MAXIMO, PROMEDIO, SECUNDARIO, TEXTO, rotulo_del_eje
from src.ui.renderer import SpriteManager
from src.ui.stats import BORDE, EJE, FONDO

FOTO = "foto_ultima.npz"
NADA = -1                  # un rayo que no tocó nada en sus 150 px
RADIO_CLIC = 12            # px: el sprite del agente mide 16
LADO_AGENTE = 16           # el sprite del agente, como en v1
# El color de cada rayo, según lo que toca
COLOR_RAYO = {
    T_PARED: (0xf0, 0xef, 0xec),
    T_ARBOL: (0xcd, 0x85, 0x3f),
    T_MANZANA: (0xe0, 0x30, 0x30),
    T_HACHA: (0xff, 0xd4, 0x00),
    T_AGENTE: (0x2d, 0xc8, 0xff),
    NADA: (0x20, 0x30, 0x20),
}
NOMBRE_TIPO = {T_PARED: "pared", T_ARBOL: "árbol", T_MANZANA: "manzana", T_HACHA: "hacha", T_AGENTE: "agente",
               NADA: "nada"}
TECLAS = "ESPACIO pausa · + − velocidad · ESC salir"


def ruta_de_la_foto(ruta):
    """(la foto, la carpeta que se sigue o None): con una carpeta, su foto_ultima.npz."""
    if os.path.isdir(ruta):
        return os.path.join(ruta, FOTO), ruta
    return ruta, None


def _firma(ruta):
    """Lo que cambia cuando la corrida reemplaza la foto."""
    estado = os.stat(ruta)
    return estado.st_mtime_ns, estado.st_size


def rayos_de(mundo, a):
    """Lo que ve ahora el agente a: por rayo, (tipo, distancia), con NADA y 150 px si no toca nada. Llena la grilla
    del mundo con el estado de ahora; el próximo tick la vuelve a llenar."""
    m, p = mundo, mundo.p
    llenar_grilla(m.grilla, p, m.arbol_x, m.arbol_y, m.arbol_en_pie, m.hacha_x, m.hacha_y, m.man_x, m.man_y,
                  m.n_manzanas, m.x, m.y, m.vivo)
    salida = np.zeros(p.rayos * p.tipos)
    rayos_agente(m.grilla, p, m.co, m.so, m.x[a], m.y[a], m.rumbo[a], a, salida)
    rayos = []
    for r in range(p.rayos):
        valores = salida[r * p.tipos:(r + 1) * p.tipos]
        tipo = int(np.argmax(valores))
        rayos.append((tipo, (1.0 - valores[tipo]) * p.alcance) if valores[tipo] > 0.0 else (NADA, p.alcance))
    return rayos


def leer_curvas(ruta_csv):
    """Los exámenes de un corrida.csv: [(tick, examen_manzanas, examen_arboles)]. Sin el archivo, []. Las filas
    sin examen (--sin-examen) o a medio escribir (la corrida sigue andando) no cuentan."""
    if not os.path.isfile(ruta_csv):
        return []
    curvas = []
    with open(ruta_csv, newline="", encoding="utf-8") as archivo:
        for fila in csv.DictReader(archivo):
            try:
                curvas.append((int(fila["tick"]), float(fila["examen_manzanas"]), float(fila["examen_arboles"])))
            except (TypeError, ValueError):
                continue
    return curvas


class Visor:
    """El estado del visor, sin la ventana: lo que muestra, las teclas, los clics y el seguimiento. `reloj` y
    `eco` se cambian en los tests."""

    def __init__(self, ruta, p=ParametrosEco(), semilla=None, reloj=time.monotonic, eco=print):
        self.p = p
        self.reloj = reloj
        self.eco = eco
        self.ruta_foto, self.carpeta = ruta_de_la_foto(ruta)
        # Su propio azar: sin --semilla se sortea y se imprime, como en main.py
        self.semilla = random.SystemRandom().randrange(1_000_000) if semilla is None else semilla
        self.velocidad = 0          # el índice en visor_velocidades
        self.pausa = False
        self._sprites = None
        self.cargar()
        self.revisado = reloj()

    # --- La foto ---

    def cargar(self):
        """Abre la foto: el mundo, las curvas del panel y la cuenta de los últimos 1.000 ticks, de cero."""
        firma = _firma(self.ruta_foto)  # antes de leer: si la reemplazan en el medio, se lee otra vez
        foto = leer_foto(self.ruta_foto)
        self.mundo = Mundo.desde_foto(foto, self.semilla, self.p)
        self.firma = firma
        self.tick_foto = self.mundo.tick
        self.semilla_corrida = int(foto["semilla"])
        # Con una foto de PPO, todos con el cerebro compartido, sorteando como en la corrida (Mundo.desde_foto)
        self.quien = ("PPO" if self.mundo.compartido is not None
                      else ("con" if self.mundo.herencia else "sin") + " herencia")
        self.eventos = collections.deque(maxlen=self.p.visor_ventana)  # (nacimientos, hambre, vejez) por tick
        self.elegido = None
        self.edad_elegido = 0
        self.curvas = leer_curvas(os.path.join(os.path.dirname(self.ruta_foto), "corrida.csv"))
        # La línea base de la misma semilla, si existe y no es esta misma corrida
        base = os.path.join(ruta_por_defecto(self.semilla_corrida, "evolucion", False, self.p.techo, self.p.rebrote),
                            "corrida.csv")
        mismo = os.path.abspath(os.path.dirname(base)) == os.path.abspath(os.path.dirname(self.ruta_foto))
        self.curvas_base = [] if mismo else leer_curvas(base)
        self.eco(f"📸 Foto del tick {numero(self.tick_foto)} ({self.ruta_foto}): {self.mundo.n_vivos} vivos; "
                 f"la corrida, semilla {self.semilla_corrida}, {self.quien}; "
                 f"{len(self.curvas)} exámenes en su corrida.csv"
                 + (f" y {len(self.curvas_base)} en la línea base" if self.curvas_base else "")
                 + f". El visor anda con su propio azar (semilla {self.semilla})")

    def revisar(self):
        """Con una carpeta, cada 10 s: si la foto cambió, salta a la nueva. Devuelve si saltó."""
        if self.carpeta is None or self.reloj() - self.revisado < self.p.visor_seguir:
            return False
        self.revisado = self.reloj()
        try:
            if _firma(self.ruta_foto) == self.firma:
                return False
            self.eco("🔄 La foto de la carpeta cambió: salto a la nueva")
            self.cargar()
        except OSError as error:
            self.eco(f"⚠️ No se pudo leer la foto ({error}); pruebo otra vez en {self.p.visor_seguir:g} s")
            return False
        return True

    # --- El tiempo ---

    def avanzar(self, ticks):
        """Anda `ticks` ticks con las reglas del mundo; anota los nacimientos y las muertes de cada uno."""
        m = self.mundo
        for _ in range(ticks):
            m.paso()
            c = m.cuentas
            self.eventos.append((int(c[C_NACIMIENTOS]), int(c[C_HAMBRE]), int(c[C_VEJEZ])))
            c[:] = 0  # el visor no escribe corrida.csv: las cuentas son de este tick
            if self.elegido is not None:
                a = self.elegido
                # Muerto, o su lugar lo tomó un recién nacido en el mismo tick (nace con edad 0)
                if not m.vivo[a] or m.edad[a] < self.edad_elegido:
                    # En su último turno envejeció 1, y después murió
                    self.eco(f"💀 Murió el agente elegido ({a}), con {numero(self.edad_elegido + 1)} ticks de edad")
                    self.elegido = None
                else:
                    self.edad_elegido = int(m.edad[a])

    def cuadro(self):
        """Lo de cada cuadro, a 30 por segundo: anda 1, 4 o 16 ticks (si no está en pausa) y revisa la foto."""
        if not self.pausa:
            self.avanzar(self.p.visor_velocidades[self.velocidad])
        self.revisar()

    def ultimos(self):
        """Los nacimientos, las muertes de hambre y las de vejez de los últimos 1.000 ticks del visor."""
        return tuple(sum(columna) for columna in zip(*self.eventos)) if self.eventos else (0, 0, 0)

    # --- Las teclas y el clic ---

    def tecla(self, evento):
        """Una tecla. Devuelve False si hay que salir."""
        if evento.key == pygame.K_ESCAPE:
            self.eco("👋 Salir")
            return False
        if evento.key == pygame.K_SPACE:
            self.pausa = not self.pausa
            self.eco(f"⏸️ Pausa, en el tick {numero(self.mundo.tick)}" if self.pausa
                     else f"▶️ Sigue, desde el tick {numero(self.mundo.tick)}")
        elif evento.key in (pygame.K_PLUS, pygame.K_KP_PLUS, pygame.K_EQUALS) or evento.unicode == "+":
            self._cambiar_velocidad(1)
        elif evento.key in (pygame.K_MINUS, pygame.K_KP_MINUS) or evento.unicode == "-":
            self._cambiar_velocidad(-1)
        return True

    def _cambiar_velocidad(self, paso):
        velocidades = self.p.visor_velocidades
        self.velocidad = min(max(self.velocidad + paso, 0), len(velocidades) - 1)
        self.eco(f"⏩ Velocidad ×{velocidades[self.velocidad]} "
                 f"({self.p.visor_ticks_segundo * velocidades[self.velocidad]} ticks por segundo)")

    def clic(self, pos):
        """Elige el agente vivo más cercano al clic, a 12 px o menos; si no hay ninguno, no elige a nadie."""
        x, y = pos
        if x >= self.p.ancho:
            return
        m = self.mundo
        vivos = np.flatnonzero(m.vivo)
        d2 = (m.x[vivos] - x) ** 2 + (m.y[vivos] - y) ** 2
        k = int(np.argmin(d2)) if vivos.size else -1
        if k < 0 or d2[k] > RADIO_CLIC ** 2:
            if self.elegido is not None:
                self.eco("🔎 Ningún agente elegido")
            self.elegido = None
            return
        a = int(vivos[k])
        self.elegido = a
        self.edad_elegido = int(m.edad[a])
        rayos = ", ".join(f"{NOMBRE_TIPO[tipo]}" + ("" if tipo == NADA else f" a {d:.0f}")
                          for tipo, d in rayos_de(m, a))
        self.eco(f"🔎 Agente {a}: energía {numero(m.energia[a], 1)}, edad {numero(m.edad[a])}, "
                 f"{'con' if m.hacha[a] else 'sin'} hacha. Sus rayos, de izquierda a derecha: {rayos}")

    # --- El dibujo ---

    def _preparar(self):
        """Los sprites y el pasto, una sola vez: necesitan la pantalla ya abierta."""
        p = self.p
        self._sprites = SpriteManager()
        self._fondo = pygame.Surface((int(p.ancho), int(p.alto)))
        for x in range(0, int(p.ancho), 16):  # el pasto de v1, en damero de dos variantes
            for y in range(0, int(p.alto), 16):
                variante = 1 if (x // 16 + y // 16) % 2 == 0 else 2
                self._fondo.blit(self._sprites.get_environment_sprite('grass', variante), (x, y))
        lado = int(2 * p.radio_arbol) + 4  # el tronco y un poco de copa
        self._arbol = pygame.transform.scale(self._sprites.get_environment_sprite('tree'), (lado, lado))
        self._manzana = self._sprites.get_environment_sprite('apple')
        self._hacha = self._sprites.get_environment_sprite('axe')

    def dibujar(self, superficie):
        if self._sprites is None:
            self._preparar()
        m = self.mundo
        superficie.blit(self._fondo, (0, 0))
        for t in np.flatnonzero(m.arbol_en_pie):
            superficie.blit(self._arbol, self._arbol.get_rect(center=(int(m.arbol_x[t]), int(m.arbol_y[t]))))
        for h in range(m.hacha_x.shape[0]):
            superficie.blit(self._hacha, self._hacha.get_rect(center=(int(m.hacha_x[h]), int(m.hacha_y[h]))))
        for k in range(m.n_manzanas):
            superficie.blit(self._manzana, self._manzana.get_rect(center=(int(m.man_x[k]), int(m.man_y[k]))))
        for a in np.flatnonzero(m.vivo):
            sprite = self._sprites.get_scaled_agent_sprite(m.rumbo[a], m.tick, bool(m.dec_avanzar[a]),
                                                           (LADO_AGENTE, LADO_AGENTE))
            superficie.blit(sprite, sprite.get_rect(center=(int(m.x[a]), int(m.y[a]))))
        if self.elegido is not None:
            self._dibujar_rayos(superficie, self.elegido)
        self._dibujar_panel(superficie)

    def _dibujar_rayos(self, superficie, a):
        """Los 12 rayos del agente elegido, cada uno del color de lo que toca, y un aro alrededor."""
        m = self.mundo
        x, y = float(m.x[a]), float(m.y[a])
        cr, sr = np.cos(m.rumbo[a]), np.sin(m.rumbo[a])
        for r, (tipo, d) in enumerate(rayos_de(m, a)):
            c = cr * m.co[r] - sr * m.so[r]
            s = sr * m.co[r] + cr * m.so[r]
            fin = (round(x + c * d), round(y + s * d))
            pygame.draw.line(superficie, COLOR_RAYO[tipo], (round(x), round(y)), fin, 1 if tipo == NADA else 2)
            if tipo != NADA:
                pygame.draw.circle(superficie, COLOR_RAYO[tipo], fin, 3)
        pygame.draw.circle(superficie, TEXTO, (round(x), round(y)), LADO_AGENTE // 2 + 4, 2)

    def _dibujar_panel(self, s):
        p, m = self.p, self.mundo
        x0, ancho, alto = int(p.ancho), p.visor_panel, int(p.alto)
        pygame.draw.rect(s, FONDO, (x0, 0, ancho, alto))
        pygame.draw.line(s, BORDE, (x0, 0), (x0, alto))
        izq, der = x0 + 14, x0 + ancho - 14
        texto, seccion = fuentes.fuente("texto", 13), fuentes.fuente("seminegrita", 11)
        y = 12
        titulo = fuentes.fuente("titulo", 24).render("Ecosistema", True, TEXTO)
        s.blit(titulo, (izq, y))
        y += titulo.get_height()
        s.blit(fuentes.fuente("texto", 12).render("el núcleo nuevo · el visor", True, APAGADO), (izq, y))
        y += 26

        def renglon(rotulo, valor, color=TEXTO):
            nonlocal y
            s.blit(texto.render(rotulo, True, SECUNDARIO), (izq, y))
            v = texto.render(valor, True, color)
            s.blit(v, (der - v.get_width(), y))
            y += 19

        def titulo_seccion(rotulo):
            nonlocal y
            y += 8
            s.blit(seccion.render(rotulo, True, APAGADO), (izq, y))
            y += 18

        vivos = m.vivo
        n = int(vivos.sum())
        velocidad = p.visor_velocidades[self.velocidad]
        renglon("Foto", f"tick {numero(self.tick_foto)}")
        renglon("Ahora", f"tick {numero(m.tick)}")
        renglon("Velocidad", "pausa" if self.pausa else f"×{velocidad}")
        renglon("Corrida", f"semilla {self.semilla_corrida} · {self.quien}")
        renglon("Población", numero(n))
        renglon("Energía promedio", numero(float(m.energia[vivos].mean()) if n else 0.0, 1))
        nacimientos, hambre, vejez = self.ultimos()
        titulo_seccion(f"LOS ÚLTIMOS {numero(len(self.eventos))} TICKS")
        renglon("Nacimientos", numero(nacimientos))
        renglon("Muertes de hambre", numero(hambre))
        renglon("Muertes de vejez", numero(vejez))

        # Las curvas del examen: esta corrida y, si existe, la línea base de la misma semilla
        for rotulo, columna in (("MANZANAS EN EL EXAMEN", 1), ("ÁRBOLES EN EL EXAMEN", 2)):
            titulo_seccion(rotulo)
            series = [([(f[0], f[columna]) for f in self.curvas], PROMEDIO),
                      ([(f[0], f[columna]) for f in self.curvas_base], MAXIMO)]
            _dibujar_curvas(s, pygame.Rect(izq, y, der - izq, 78), series)
            y += 82
        y += 2
        leyenda = [("esta corrida", PROMEDIO)] + ([("sin herencia", MAXIMO)] if self.curvas_base else [])
        xl = izq
        for nombre, color in leyenda:
            pygame.draw.line(s, color, (xl, y + 8), (xl + 14, y + 8), 2)
            r = fuentes.fuente("texto", 12).render(nombre, True, SECUNDARIO)
            s.blit(r, (xl + 18, y))
            xl += 18 + r.get_width() + 14
        y += 16
        s.blit(fuentes.fuente("texto", 11).render("por 1.000 ticks, en cada examen", True, APAGADO), (izq, y))
        y += 16

        titulo_seccion("EL AGENTE ELEGIDO")
        a = self.elegido
        if a is None:
            s.blit(texto.render("Clic en un agente: sus rayos", True, APAGADO), (izq, y))
            y += 19
        else:
            renglon("Energía", numero(m.energia[a], 1))
            renglon("Edad", f"{numero(m.edad[a])} ticks")
            renglon("Hacha", "sí" if m.hacha[a] else "no")
            xl = izq  # de qué color es cada rayo
            for tipo in (T_PARED, T_ARBOL, T_MANZANA, T_HACHA, T_AGENTE):
                r = fuentes.fuente("texto", 11).render(NOMBRE_TIPO[tipo], True, COLOR_RAYO[tipo])
                if xl + r.get_width() > der:
                    xl, y = izq, y + 15
                s.blit(r, (xl, y))
                xl += r.get_width() + 8
            y += 15

        teclas = fuentes.fuente("texto", 11).render(TECLAS, True, APAGADO)
        s.blit(teclas, (izq, alto - 12 - teclas.get_height()))


def _dibujar_curvas(s, rect, series):
    """Una o más series de (tick, valor) en rect, con un eje común de 0 al tope y del tick 0 al último. El último
    valor de cada serie, rotulado a la derecha. Sin datos, lo dice."""
    con_datos = [(puntos, color) for puntos, color in series if puntos]
    fuente = fuentes.fuente("texto", 11)
    if not con_datos:
        s.blit(fuente.render("Sin exámenes en corrida.csv", True, APAGADO), (rect.x, rect.y + 4))
        return
    _, tope, _ = escala([v for puntos, _ in con_datos for _, v in puntos])
    t_max = max(puntos[-1][0] for puntos, _ in con_datos) or 1
    alto_texto = fuente.get_height()
    rotulo_tope = fuente.render(rotulo_del_eje(tope), True, APAGADO)
    izq = rect.x + rotulo_tope.get_width() + 5
    der = rect.right - 34
    arriba, abajo = rect.y + alto_texto // 2, rect.bottom - alto_texto - 2

    def punto(tick, valor):
        return round(izq + (der - izq) * tick / t_max), round(abajo - (abajo - arriba) * valor / tope)

    pygame.draw.line(s, BORDE, (izq, arriba), (der, arriba))
    pygame.draw.line(s, EJE, (izq, abajo), (der, abajo))
    s.blit(rotulo_tope, (izq - 5 - rotulo_tope.get_width(), arriba - alto_texto // 2))
    cero = fuente.render("0", True, APAGADO)
    s.blit(cero, (izq - 5 - cero.get_width(), abajo - alto_texto // 2))
    s.blit(cero, (izq, abajo + 2))
    ultimo = fuente.render(f"tick {numero(t_max)}", True, APAGADO)
    s.blit(ultimo, (der - ultimo.get_width(), abajo + 2))
    finales = []
    for puntos, color in con_datos:
        xy = [punto(t, v) for t, v in puntos]
        if len(xy) > 1:
            pygame.draw.lines(s, color, False, xy, 2)
        pygame.draw.circle(s, color, xy[-1], 3)
        finales.append((xy[-1], puntos[-1][1], color))
    # Los rótulos del último valor, sin pisarse
    finales.sort(key=lambda f: f[0][1])
    y_anterior = None
    for (x, y), valor, color in finales:
        y = y - alto_texto // 2
        if y_anterior is not None and y - y_anterior < alto_texto:
            y = y_anterior + alto_texto
        s.blit(fuente.render(numero(valor, 1), True, color), (x + 6, y))
        y_anterior = y


def abrir(ruta, p=ParametrosEco(), semilla=None):
    """La ventana del visor: 1.200×800, a 30 cuadros por segundo, hasta que se cierra o se aprieta ESC."""
    visor = Visor(ruta, p, semilla)
    pygame.init()
    pantalla = pygame.display.set_mode((int(p.ancho) + p.visor_panel, int(p.alto)))
    pygame.display.set_caption("Ecosistema: el visor")
    fuentes.verificar()
    reloj = pygame.time.Clock()
    seguir = True
    try:
        while seguir:
            for evento in pygame.event.get():
                if evento.type == pygame.QUIT:
                    visor.eco("👋 Ventana cerrada")
                    seguir = False
                elif evento.type == pygame.KEYDOWN:
                    seguir = visor.tecla(evento) and seguir
                elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                    visor.clic(evento.pos)
            visor.cuadro()
            visor.dibujar(pantalla)
            pygame.display.flip()
            reloj.tick(p.visor_ticks_segundo)
    finally:
        pygame.quit()
        fuentes.olvidar()
