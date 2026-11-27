"""
Ecosistema Evolutivo IA - Archivo principal simplificado.
"""

import pygame
import os
import time
import sys
import random
import statistics as _stats
import argparse
import csv

import numpy as np

from config import SimulationConfig
from src.world.world import World
from src.agents.advanced_agent import AdvancedAgent, PASOS_DEL_PUZZLE, agentes_por_paso
from src.evolution.genetic_algorithm import GeneticAlgorithm
from src.ui.renderer import SpriteManager, ParticleSystem, dibujar_mundo
from src.ui.stats import StatsPanel
from src.ui.avisos import PilaDeAvisos
from src.ui.pantalla_final import mostrar_pantalla_final
from src.ui import fuentes
from src.analytics.learning_monitor import LearningMonitor
from src.analytics.registro import RegistroDeLaCorrida
from src.analytics.boletin import linea_de_hito

# Agregar src al path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

# Ubicación de los agentes (spec MODO_GUIADO_Y_AUTONOMO, decisión 23): los criterios que estaban
# repartidos entre el algoritmo genético y tres funciones de este archivo, juntos
RADIO_LIBRE = 35            # Distancia mínima a obstáculos, estanque, perímetro, manzanas, llave roja y hacha
SEPARACION_AGENTES = 32     # Dos agentes no arrancan a menos de esto, en x y en y
PASO_DIRECCION = 20         # Una dirección está libre si a esta distancia no hay obstáculo
INTENTOS_POR_AGENTE = 500
GRILLA_DE_RESPALDO = [(x, y) for x in range(100, 801, 100) for y in range(100, 601, 100)]
    
    
def _lugar_libre(world, x, y, ubicados):
    """True si un agente puede arrancar en (x, y): fuera de fortalezas, obstáculos, perímetro y
    estanque, lejos de los agentes ya ubicados, de las manzanas, de la llave roja y del hacha, y con
    una dirección libre."""
    if world._is_inside_fortress(x, y):
        return False
    if any(obstacle.collides_with(x, y, RADIO_LIBRE) for obstacle in world.obstacles):
        return False
    # Caja centrada en el agente: la del genético iba de (x, y) hacia abajo y a la derecha, y dejaba
    # agentes con medio cuerpo en el estanque por arriba o por la izquierda
    if any(objeto.collides_with(x - RADIO_LIBRE, y - RADIO_LIBRE, 2 * RADIO_LIBRE, 2 * RADIO_LIBRE)
           for objeto in world.perimeter_obstacles + world.pond_obstacles):
        return False
    if any(abs(otro.x - x) < SEPARACION_AGENTES and abs(otro.y - y) < SEPARACION_AGENTES
           for otro in ubicados):
        return False
    if any(not food['eaten'] and ((x - food['x'])**2 + (y - food['y'])**2)**0.5 < RADIO_LIBRE
           for food in world.food_items):
        return False
    # La llave roja y el hacha se agarran por contacto: arrancar encima las daría sin buscarlas
    # (desvío de la decisión 23, decidido con Fer en el bloque B)
    premios = ([(world.red_key.x, world.red_key.y)] if world.red_key else []) + \
              ([(world.axe['x'], world.axe['y'])] if world.axe else [])
    if any(((x - px)**2 + (y - py)**2)**0.5 < RADIO_LIBRE for px, py in premios):
        return False
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            if dx == 0 and dy == 0:
                continue
            test_x, test_y = x + dx * PASO_DIRECCION, y + dy * PASO_DIRECCION
            if (0 <= test_x < world.screen_width and 0 <= test_y < world.screen_height
                    and not any(obstacle.collides_with(test_x, test_y, PASO_DIRECCION)
                                for obstacle in world.obstacles)):
                return True
    return False


def _ubicar_agentes(world, agents):
    """Ubica a todos los agentes, con el mapa de la generación ya regenerado (DIAG-29).
    
    Para cada uno prueba posiciones al azar; si ninguna sirve, la grilla de respaldo; si tampoco,
    (100, 100). Las dos salidas de emergencia avisan por consola.
    """
    ubicados = []
    for agent in agents:
        lugar = None
        for _ in range(INTENTOS_POR_AGENTE):
            x, y = random.randint(50, 900), random.randint(50, 750)
            if _lugar_libre(world, x, y, ubicados):
                lugar = (x, y)
                break
        if lugar is None:
            lugar = next(((x, y) for x, y in GRILLA_DE_RESPALDO if _lugar_libre(world, x, y, ubicados)),
                         (100, 100))
            print(f"⚠️ No se encontró lugar al azar para el agente {agent.id}: va a {lugar}")
        agent.x, agent.y = float(lugar[0]), float(lugar[1])
        ubicados.append(agent)


def _fijar_etapa_inicial(agents, generacion):
    """La etapa con la que nacen todos los agentes de la generación, élites incluidas (spec
    PUZZLE_APRENDIBLE, decisiones 8 y 9). Con el currículo, hasta CURRICULO_HASTA_GENERACION nacen
    con la llave roja (etapa 1), sin su premio: no la agarraron. Si no, en la 0. No usa el azar."""
    etapa = 1 if (SimulationConfig.CURRICULO
                  and generacion <= SimulationConfig.CURRICULO_HASTA_GENERACION) else 0
    for agent in agents:
        agent.etapa = agent.etapa_inicial = etapa


# Columnas del CSV de cada corrida, en este orden (spec MEDIR_ANTES_DE_TOCAR, decisión 6;
# modo, edad_prom y agentes_*: spec MODO_GUIADO_Y_AUTONOMO, decisión 28; acercarse y etapa_inicial:
# spec PUZZLE_APRENDIBLE, decisión 11)
COLUMNAS_CSV = [
    "semilla", "evolucion", "modo", "acercarse", "generacion", "etapa_inicial", "ticks",
    "fitness_prom", "fitness_max", "fitness_min", "fitness_desvio",
    "manzanas_prom", "manzanas_max", "vivos", "edad_prom", "distancia_prom", "diversidad",
    "arboles_cortados", "agentes_llave_roja", "agentes_puerta_madera", "agentes_llave_dorada",
    "agentes_puerta_hierro", "agentes_cofre",
]

# Los valores de MODO en config.py y de --modo (decisión 1)
MODOS = ("guiado", "autonomo")

PAUSADO = "PAUSADO - Presiona ESPACIO"


def _leer_argumentos(argv):
    """Lee los flags de la línea de comando. Sin flags, mandan los valores de config.py."""
    parser = argparse.ArgumentParser(
        description="Ecosistema Evolutivo IA: corre la simulación y deja un CSV con una fila por generación.",
        add_help=False,
    )
    parser.add_argument("-h", "--help", action="help", help="Muestra esta ayuda y sale.")
    parser.add_argument("--sin-ventana", action="store_true",
                        help="Corre sin abrir ventana (más rápido). Pisa HEADLESS_MODE de config.py.")
    parser.add_argument("--generaciones", type=int, metavar="N",
                        help="Cantidad de generaciones. Pisa MAX_GENERATIONS de config.py.")
    parser.add_argument("--semilla", type=int, metavar="S",
                        help="Semilla del azar, para repetir una corrida. Sin ella se sortea una y se imprime.")
    parser.add_argument("--sin-evolucion", action="store_true",
                        help="Línea base: cada generación arranca con cerebros al azar y no hereda nada.")
    parser.add_argument("--modo", choices=MODOS,
                        help="guiado: la red más la conducción escrita a mano hacia la comida y el puzzle. "
                             "autonomo: solo la red. Pisa MODO de config.py.")
    parser.add_argument("--acercarse", action="store_true",
                        help="Prende la recompensa por acercarse al próximo paso del puzzle, en los dos "
                             "modos. Pisa RECOMPENSA_ACERCARSE de config.py.")
    parser.add_argument("--curriculo", action="store_true",
                        help="Prende el currículo, en los dos modos: las primeras "
                             "CURRICULO_HASTA_GENERACION generaciones nacen con la llave roja. Pisa "
                             "CURRICULO de config.py.")
    parser.add_argument("--deslizar", action="store_true",
                        help="Si el paso choca, el agente se mueve por el eje libre (primero solo en x, "
                             "después solo en y), en los dos modos. Pisa DESLIZAR de config.py.")
    parser.add_argument("--fortalezas-moviles", action="store_true",
                        help="Desde la generación 2, las dos fortalezas van a un lugar al azar en cada "
                             "generación, con sus puertas, la llave dorada y el cofre, en los dos modos. "
                             "Pisa FORTALEZAS_MOVILES de config.py.")
    parser.add_argument("--brujula-camino", action="store_true",
                        help="La brújula (sensores 9 y 11) sigue el camino libre más corto al próximo paso "
                             "del puzzle, no la recta, en los dos modos. Pisa BRUJULA_CAMINO de config.py.")
    parser.add_argument("--acercarse-camino", action="store_true",
                        help="La recompensa por acercarse mide la distancia por el camino libre, la de la "
                             "brújula por el camino, no la recta. Va con --acercarse. Pisa ACERCARSE_CAMINO "
                             "de config.py.")
    parser.add_argument("--fitness-sin-tope", action="store_true",
                        help="La selección ordena por la suma de los términos del fitness, sin el tope de 100, "
                             "en los dos modos. Pisa FITNESS_SIN_TOPE de config.py.")
    parser.add_argument("--comida-rebrota", action="store_true",
                        help="Cada manzana comida vuelve a los COMIDA_REBROTA_TICKS ticks, en otro lugar al "
                             "azar y lejos de los agentes vivos, en los dos modos. Pisa COMIDA_REBROTA de "
                             "config.py.")
    parser.add_argument("--sensor-arbol", action="store_true",
                        help="Dos entradas más de la red (13): la dirección y la distancia al árbol más cercano "
                             "que se puede cortar (SENSOR_ARBOL_AFUERA px afuera de su esquina), solo con el hacha, "
                             "en los dos modos. Pisa SENSOR_ARBOL de config.py.")
    parser.add_argument("--csv", metavar="RUTA",
                        help="Dónde escribir el CSV. Por defecto, results/corrida_s<semilla>_<modo>"
                             "[_acercarse[_camino]][_curriculo][_deslizar][_fortalezas_moviles][_brujula_camino]"
                             "[_sin_tope][_rebrota][_sensor_arbol]_<evolucion|sin_evolucion>.csv.")
    args = parser.parse_args(argv)
    if args.modo is None and SimulationConfig.MODO not in MODOS:
        parser.error(f"MODO en config.py tiene que ser guiado o autonomo, no {SimulationConfig.MODO!r}")
    if args.acercarse_camino and not (args.acercarse or SimulationConfig.RECOMPENSA_ACERCARSE):
        parser.error("--acercarse-camino va con --acercarse: sin la recompensa por acercarse no hace nada")
    if args.generaciones is not None and args.generaciones < 1:
        parser.error("--generaciones tiene que ser 1 o más")
    if args.semilla is not None and not 0 <= args.semilla < 2**32:
        parser.error("--semilla tiene que estar entre 0 y 4294967295")
    return args


def _fila_csv(semilla, evolucion, generacion, ticks, agents, world, learning_monitor):
    """Arma la fila del CSV de una generación. Espera el fitness ya calculado en cada agente.

    Hace las mismas cuentas que el reporte por consola del final de generación. Los decimales van
    redondeados a 4 para que dos corridas con la misma semilla den el mismo archivo byte a byte.
    Las columnas agentes_* cuentan los agentes de la generación que llegaron al menos a ese paso,
    también lo que se les dio al nacer; etapa_inicial dice con qué etapa nacieron (todos con la misma).
    El modo y el switch de la recompensa por acercarse se leen de SimulationConfig, donde main() los pisa.
    """
    fitness = [float(agent.fitness) for agent in agents]
    manzanas = [agent.food_eaten for agent in agents]
    arboles_cortados = len([tree for tree in world.trees if tree.is_cut]) if hasattr(world, 'trees') else 0
    fila = [
        semilla,
        int(evolucion),
        SimulationConfig.MODO,
        int(SimulationConfig.RECOMPENSA_ACERCARSE),
        generacion,
        agents[0].etapa_inicial,
        ticks,
        sum(fitness) / len(fitness),
        max(fitness),
        min(fitness),
        _stats.pstdev(fitness),
        sum(manzanas) / len(manzanas),
        max(manzanas),
        len([agent for agent in agents if agent.alive]),
        sum(agent.age for agent in agents) / len(agents),
        sum(agent.distance_traveled for agent in agents) / len(agents),
        learning_monitor.calculate_diversity(agents),
        arboles_cortados,
        *agentes_por_paso(agents),
    ]
    return [round(float(valor), 4) if isinstance(valor, float) else valor for valor in fila]


def _ruta_csv_por_defecto(semilla, evolucion):
    """results/corrida_s<semilla>_<modo>[_acercarse[_camino]][_curriculo][_deslizar][_fortalezas_moviles]
    [_brujula_camino][_sin_tope][_rebrota][_sensor_arbol]_<evolucion|sin_evolucion>.csv, con el modo y los
    switches de SimulationConfig (spec PUZZLE_APRENDIBLE, decisión 11). Acercarse por el camino, deslizar, las
    fortalezas móviles, la brújula por el camino, el fitness sin tope, la comida que rebrota y el sensor al árbol
    no son columnas del CSV: van solo en el nombre."""
    acercarse = "_acercarse" if SimulationConfig.RECOMPENSA_ACERCARSE else ""
    if acercarse and SimulationConfig.ACERCARSE_CAMINO:
        acercarse = "_acercarse_camino"
    curriculo = "_curriculo" if SimulationConfig.CURRICULO else ""
    deslizar = "_deslizar" if SimulationConfig.DESLIZAR else ""
    moviles = "_fortalezas_moviles" if SimulationConfig.FORTALEZAS_MOVILES else ""
    brujula = "_brujula_camino" if SimulationConfig.BRUJULA_CAMINO else ""
    sin_tope = "_sin_tope" if SimulationConfig.FITNESS_SIN_TOPE else ""
    rebrota = "_rebrota" if SimulationConfig.COMIDA_REBROTA else ""
    arbol = "_sensor_arbol" if SimulationConfig.SENSOR_ARBOL else ""
    return os.path.join("results", f"corrida_s{semilla}_{SimulationConfig.MODO}{acercarse}{curriculo}"
                                   f"{deslizar}{moviles}{brujula}{sin_tope}{rebrota}{arbol}"
                                   f"_{'evolucion' if evolucion else 'sin_evolucion'}.csv")


def _ticks_de_generacion(config, generacion):
    """Ticks que dura una generación: con tiempo adaptativo, se alarga cada TICKS_INCREMENT_FREQUENCY generaciones."""
    if not config.ADAPTIVE_TIME_ENABLED:
        return config.BASE_TICKS
    incrementos_aplicados = (generacion - 1) // config.TICKS_INCREMENT_FREQUENCY
    return config.BASE_TICKS + (config.TICKS_INCREMENT_AMOUNT * incrementos_aplicados)


def _imprimir_fin_de_generacion(generation, tick, agents, alive_agents, world, learning_monitor,
                                simulation_start_time):
    """Reporte por consola del fin de una generación. Solo lee: espera el fitness ya calculado.

    alive_agents son los vivos al empezar el último tick; la tasa de supervivencia los vuelve a contar.
    """
    # Calcular tiempo acumulado desde el inicio de la simulación
    elapsed_time = time.time() - simulation_start_time
    elapsed_minutes = int(elapsed_time // 60)
    elapsed_seconds = int(elapsed_time % 60)

    print(f"\n🧬 Generación {generation} terminada")
    print(f"   - Agentes vivos: {len(alive_agents)}")
    print(f"   - Segundos: {tick/60:.1f}")

    # Contar árboles cortados (los árboles se regeneran con el mapa en cada generación)
    trees_cut_this_generation = 0
    if hasattr(world, 'trees'):
        trees_cut_this_generation = len([tree for tree in world.trees if tree.is_cut])

    alive_agents_for_stats = [a for a in agents if a.alive]
    avg_fitness = sum(agent.fitness for agent in agents) / len(agents)
    max_fitness = max(agent.fitness for agent in agents)
    min_fitness = min(agent.fitness for agent in agents)
    avg_age = sum(agent.age for agent in agents) / len(agents)
    avg_food = sum(agent.food_eaten for agent in agents) / len(agents)
    max_food = max(agent.food_eaten for agent in agents)

    # Calcular diversidad genética
    diversity = learning_monitor.calculate_diversity(agents)

    # ESTANDARIZAR LOGS - Siempre el mismo formato y orden
    de_100 = "" if SimulationConfig.FITNESS_SIN_TOPE else "/100"  # sin tope, pasa de 100
    print(f"   📊 FITNESS:")
    print(f"      - Promedio: {avg_fitness:.1f}{de_100}")
    print(f"      - Máximo: {max_fitness:.1f}{de_100}")
    print(f"      - Mínimo: {min_fitness:.1f}{de_100}")
    print(f"   🍎 COMIDA:")
    print(f"      - Promedio: {avg_food:.1f}")
    print(f"      - Máximo: {max_food}")
    print(f"   ⏱️ SUPERVIVENCIA:")
    print(f"      - Tasa: {len(alive_agents_for_stats)/len(agents)*100:.1f}%")
    print(f"      - Tiempo promedio: {avg_age/60/60:.1f} min")
    print(f"   🧬 DIVERSIDAD GENÉTICA: {diversity:.4f}")
    print(f"   🧩 PUZZLE (agentes que llegaron a cada paso):")
    for nombre, cantidad in zip(PASOS_DEL_PUZZLE, agentes_por_paso(agents)):
        print(f"      - {nombre}: {cantidad}")
    print(f"      - Árboles cortados: {trees_cut_this_generation}")
    print(f"   - ⏱️ Tiempo real acumulado: {elapsed_minutes}m {elapsed_seconds}s")


def main(argv=None):
    """Punto de entrada: lee los flags, siembra el azar y corre la simulación escribiendo el CSV."""
    # Antes del primer print: con la salida redirigida a un archivo, Windows usa cp1252 y el
    # primer emoji tira UnicodeEncodeError (DIAG-25)
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

    args = _leer_argumentos(argv)
    # Se pisan en la clase, no en una instancia: la pantalla final lee SimulationConfig directo
    if args.sin_ventana:
        SimulationConfig.HEADLESS_MODE = True
    if args.generaciones is not None:
        SimulationConfig.MAX_GENERATIONS = args.generaciones
    if args.modo is not None:
        SimulationConfig.MODO = args.modo
    if args.acercarse:
        SimulationConfig.RECOMPENSA_ACERCARSE = True
    if args.curriculo:
        SimulationConfig.CURRICULO = True
    if args.deslizar:
        SimulationConfig.DESLIZAR = True
    if args.fortalezas_moviles:
        SimulationConfig.FORTALEZAS_MOVILES = True
    if args.brujula_camino:
        SimulationConfig.BRUJULA_CAMINO = True
    if args.acercarse_camino:
        SimulationConfig.ACERCARSE_CAMINO = True
    if args.fitness_sin_tope:
        SimulationConfig.FITNESS_SIN_TOPE = True
    if args.comida_rebrota:
        SimulationConfig.COMIDA_REBROTA = True
    if args.sensor_arbol:
        SimulationConfig.SENSOR_ARBOL = True
    modo = SimulationConfig.MODO

    # Sin --semilla se sortea una, se imprime y queda en el CSV: cualquier corrida se puede repetir
    semilla = args.semilla if args.semilla is not None else random.SystemRandom().randrange(1_000_000)
    random.seed(semilla)
    np.random.seed(semilla)
    evolucion = not args.sin_evolucion
    print(f"🎲 Semilla: {semilla} (modo {modo}, {'con' if evolucion else 'sin'} evolución)")

    ruta_csv = args.csv or _ruta_csv_por_defecto(semilla, evolucion)
    if os.path.exists(ruta_csv):
        print(f"⚠️ El CSV ya existe y se va a pisar: {ruta_csv}")
    os.makedirs(os.path.dirname(ruta_csv) or ".", exist_ok=True)

    with open(ruta_csv, "w", newline="", encoding="utf-8") as archivo_csv:
        escritor = csv.writer(archivo_csv)
        escritor.writerow(COLUMNAS_CSV)

        def escribir_fila(fila):
            # Se vacía en cada generación: una corrida cortada deja sus generaciones completas
            escritor.writerow(fila)
            archivo_csv.flush()

        try:
            _simular(semilla, evolucion, escribir_fila)
        finally:
            print(f"📄 CSV de la corrida: {ruta_csv}")


def _simular(semilla, evolucion, escribir_fila):
    """Corre la simulación. Con evolucion=False, cada generación arranca con cerebros al azar."""
    print("🎨 Ecosistema Evolutivo IA")
    AdvancedAgent.reiniciar_ids()  # los ids van de 1 en cada corrida (decisión 24)
    
    
    # Configuración centralizada
    config = SimulationConfig()
    config.print_config()  # Mostrar configuración actual
    
    # Obtener parámetros de la configuración
    screen_width = config.SCREEN_WIDTH
    screen_height = config.SCREEN_HEIGHT
    max_generations = config.MAX_GENERATIONS
    target_fps = 999999 if config.HEADLESS_MODE else config.TARGET_FPS
    
    # Inicializar Pygame
    pygame.init()
    if not config.HEADLESS_MODE:
        fuentes.verificar()  # Si falta una fuente, se corta acá, antes de abrir la ventana
        # Crear ventana de visualización (tamaño deseado)
        display_screen = pygame.display.set_mode((screen_width, screen_height))
        pygame.display.set_caption("Ecosistema Evolutivo IA")
        
        # Crear superficie de renderizado (tamaño base fijo)
        render_surface = pygame.Surface((1200, 800))
        
        # Calcular factor de escalado
        scale_x = screen_width / 1200.0
        scale_y = screen_height / 800.0
        scale_factor = min(scale_x, scale_y)  # Usar el menor para mantener proporciones
        
        print(f"🎨 Factor de escalado: {scale_factor:.2f}x")
    else:
        display_screen = None
        render_surface = None
        scale_factor = 1.0
        print("🚀 MODO HEADLESS ACTIVADO - Sin render")
    clock = pygame.time.Clock()
    
    # Crear sistemas de sprites y partículas
    sprite_manager = SpriteManager()
    particle_system = ParticleSystem()
    graves = []  # Tumbas persistentes hasta la próxima generación
    dead_ids = set()  # Para detectar muertes nuevas sin duplicar tumbas
    
    # Avisos arriba del mundo: fin de generación y primera vez de cada paso del puzzle (con ventana)
    avisos = PilaDeAvisos() if not config.HEADLESS_MODE else None
    
    # Crear monitor de aprendizaje
    learning_monitor = LearningMonitor()
    
    # Crear mundo (sistema original) con cantidad de comida configurable
    world = World(config.get_game_area_width(), screen_height, config.FOOD_COUNT)  # Usar área de juego dinámica

    # Registro de la corrida: historia, hitos, mejor agente y mapa de calor (spec PANTALLAS_VER_APRENDER)
    registro = RegistroDeLaCorrida(config.get_game_area_width(), screen_height)
    
    # Crear algoritmo genético con configuración
    ga = GeneticAlgorithm(**config.get_genetic_params())
    
    # Crear población inicial y ubicarla en el mundo
    agents = ga._create_random_population()
    _ubicar_agentes(world, agents)
    _fijar_etapa_inicial(agents, 1)
    
    # Panel de estadísticas: la columna entera, a la derecha del mundo
    stats_panel = StatsPanel(config.get_game_area_width(), 0, config.get_stats_panel_width(), screen_height)
    
    print(f"✅ {len(agents)} agentes avanzados creados")
    print(f"✅ {len(world.food_items)} piezas de comida generadas")
    print("🎮 CONTROLES:")
    print("   ESC - Salir")
    print("   ESPACIO - Pausar/Reanudar")
    print("   +/= - Zoom IN (agrandar ventana)")
    print("   - - Zoom OUT (achicar ventana)")
    
    # Tiempo de inicio de la simulación
    simulation_start_time = time.time()
    
    # Bucle principal
    running = True
    paused = False
    generation = 1
    # Calcular tiempo máximo adaptativo con incremento gradual
    max_ticks_per_generation = _ticks_de_generacion(config, generation)
    print(f"🎮 Generación {generation} iniciada ⏱️ {max_ticks_per_generation} ticks")
    tick = 0
    
    # Sistema de comandos
    
    
    # Optimizaciones de rendimiento
    print(f"⚡ Optimizaciones de rendimiento activadas:")
    print(f"   - FPS objetivo: {target_fps}")
    
    while running and generation <= max_generations:
        # Manejar eventos (solo si no está en modo headless)
        if not config.HEADLESS_MODE:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.key == pygame.K_SPACE:
                        paused = not paused
                    
                    elif event.key == pygame.K_PLUS or event.key == pygame.K_EQUALS:
                        # Zoom in
                        screen_width = min(screen_width + 100, 1600)
                        screen_height = min(screen_height + 67, 1067)
                        display_screen = pygame.display.set_mode((screen_width, screen_height))
                        
                        # Recalcular factor de escalado
                        scale_x = screen_width / 1200.0
                        scale_y = screen_height / 800.0
                        scale_factor = min(scale_x, scale_y)
                        
                        print(f"🔍 Zoom IN: {screen_width}x{screen_height} (factor: {scale_factor:.2f}x)")
                    elif event.key == pygame.K_MINUS:
                        # Zoom out
                        screen_width = max(screen_width - 100, 800)
                        screen_height = max(screen_height - 67, 533)
                        display_screen = pygame.display.set_mode((screen_width, screen_height))
                        
                        # Recalcular factor de escalado
                        scale_x = screen_width / 1200.0
                        scale_y = screen_height / 800.0
                        scale_factor = min(scale_x, scale_y)
                        
                        print(f"🔍 Zoom OUT: {screen_width}x{screen_height} (factor: {scale_factor:.2f}x)")
        else:
            # En modo headless, avanzar automáticamente
            paused = False
        
        if not paused:
            # Actualizar agentes (optimizado)
            alive_agents = [a for a in agents if a.alive]
            
            for agent in alive_agents:
                decisions = agent.decide(world, alive_agents, sprite_manager)
                agent.act(decisions, world, alive_agents, tick)
                
                # Sistema de corte de árboles. Agarrar el hacha es por contacto; cortar pide golpear
                # (lo mira el agente, decisión 8)
                if config.TREE_CUTTING_ENABLED:
                    # Intentar agarrar hacha
                    agent._try_pickup_axe(world)
                    
                    # Intentar cortar árbol
                    agent._try_cut_tree(world, tick)
                
                # Sistema de fortalezas/llaves/puertas/cofre: el puzzle de cada agente. Las llaves son
                # por contacto; las puertas y el cofre piden golpear
                if config.FORTRESSES_ENABLED:
                    # Intentar recoger llaves
                    agent._try_pickup_key(world)
                    
                    # Intentar golpear puertas
                    agent._try_hit_door(world, tick)
                    
                    # Intentar abrir cofre. No termina la corrida (decisión 11): lo cuenta el CSV
                    agent._try_open_chest(world)

            # Hitos: la primera vez en la corrida que un agente llega a cada paso del puzzle
            for hito in registro.mirar_hitos(agents, generation, tick):
                print("\n" + linea_de_hito(hito))
                if avisos is not None:
                    avisos.avisar_hito(hito)
        
        # Registrar tumbas para agentes que acaban de morir (sin colisión)
        if not paused:
            for agent in agents:
                if not agent.alive and agent.id not in dead_ids:
                    graves.append({'x': int(agent.x), 'y': int(agent.y)})
                    dead_ids.add(agent.id)

        # Actualizar sistema de corte de árboles (solo si no está pausado)
        if not paused and config.TREE_CUTTING_ENABLED:
            world.update_tree_cutting_status()
        
        # Actualizar mundo (solo si no está pausado)
        if not paused:
            world.update()
            # La comida que rebrota (COMIDA_REBROTA): lejos de los vivos al final del tick. Apagada, no
            # consume azar
            if config.COMIDA_REBROTA:
                world.rebrotar_comida([a for a in agents if a.alive], RADIO_LIBRE)
            tick += 1
            registro.contar_posiciones(agents)  # Mapa de calor: los vivos al final del tick
        
        # Verificar si todos murieron o se acabó el tiempo
        if len(alive_agents) == 0 or tick >= max_ticks_per_generation:
            # Fitness de todos los agentes, antes del reporte, la fila del CSV y la evolución
            for agent in agents:
                agent._calculate_fitness()
            _imprimir_fin_de_generacion(generation, tick, agents, alive_agents, world, learning_monitor,
                                        simulation_start_time)

            # Fila del CSV, antes de la pantalla final (que con ventana espera una tecla). La misma
            # fila, por columna, va al registro: las pantallas muestran los números del CSV
            fila = _fila_csv(semilla, evolucion, generation, tick, agents, world, learning_monitor)
            escribir_fila(fila)
            # Con las fortalezas de la generación: el mapa de calor las dibuja (las móviles cambian)
            registro.cerrar_generacion(dict(zip(COLUMNAS_CSV, fila)), max_ticks_per_generation, agents,
                                       (world.small_fortress_pos, world.large_fortress_pos))

            # Registrar datos en el monitor de aprendizaje
            gen_data = learning_monitor.record_generation(generation, agents, world)
            
            # Clustering (después de crear gen_data)
            if gen_data and gen_data.get('cluster_stats'):
                learning_monitor._print_cluster_summary(gen_data['cluster_stats'])
            
            # Mostrar análisis detallado cada 5 generaciones (sin gen 1 para evitar duplicados)
            if generation % 5 == 0 and generation != 1:
                learning_monitor.print_generation_summary(gen_data)
            
            # Detectar patrones de aprendizaje cada 10 generaciones
            if generation % 10 == 0:
                learning_monitor.detect_learning_patterns()
            
            if generation >= max_generations:
                print("🏁 Límite de generaciones alcanzado. Mostrando resumen final...")
                mostrar_pantalla_final(render_surface, generation, tick, agents, world, learning_monitor, screen_width, screen_height, display_screen, sprite_manager, particle_system, registro)
                return

            # Aviso de fin de generación: después de la última no hay, está la pantalla final
            if avisos is not None:
                avisos.avisar_generacion(registro.historia)

            # Evolucionar. La línea base (--sin-evolucion) arranca de cero: cerebros al azar, sin herencia
            if evolucion:
                agents = ga.evolve(agents, generation)
            else:
                agents = ga._create_random_population()
            
            # El mapa se regenera con el puzzle reiniciado, y recién ahí se ubican los agentes (DIAG-29)
            world.reset_food(generation + 1)
            _ubicar_agentes(world, agents)
            _fijar_etapa_inicial(agents, generation + 1)
            world.tick = 0
            tick = 0
            generation += 1

            # Limpiar tumbas al iniciar nueva generación
            graves.clear()
            dead_ids.clear()
            
            # Recalcular tiempo máximo para la nueva generación con incremento gradual
            max_ticks_per_generation = _ticks_de_generacion(config, generation)
            
            print(f"✅ Nueva generación {generation} creada ⏱️ {max_ticks_per_generation/60} seg")
        
        # Renderizar (solo si no está en modo headless)
        if not config.HEADLESS_MODE:
            dibujar_mundo(render_surface, world, sprite_manager, tick)
            
            # Actualizar sistema de partículas (cada 2 frames para mejor rendimiento)
            if tick % 2 == 0:
                particle_system.update()
            
            # Limpiar objetivos de agentes muertos para mejor rendimiento
            for agent in agents:
                if not agent.alive and hasattr(agent, 'target_food'):
                    agent.target_food = None
            
            # Dibujar tumbas antes de los agentes (decoración sin colisión)
            if graves:
                grave_sprite = sprite_manager.get_environment_sprite('grave')
                if grave_sprite:
                    for g in graves:
                        rect = grave_sprite.get_rect(center=(g['x'], g['y']))
                        render_surface.blit(grave_sprite, rect)

            # Dibujar agentes
            for agent in agents:
                agent.draw(render_surface, tick, sprite_manager, particle_system)
            
            # Dibujar partículas
            particle_system.draw(render_surface)
            
            # Panel derecho y avisos arriba del mundo
            stats_panel.draw(render_surface, generation, agents, world, tick, registro, sprite_manager)
            avisos.dibujar(render_surface, sprite_manager)
                        
            if paused:
                pause_text = fuentes.fuente("negrita", 16).render(PAUSADO, True, (255, 0, 0))
                render_surface.blit(pause_text, (10, 40))
            
            # Escalar y mostrar la superficie renderizada
            scaled_surface = pygame.transform.scale(render_surface, (screen_width, screen_height))
            display_screen.blit(scaled_surface, (0, 0))
            
            # Actualizar pantalla
            pygame.display.flip()
        
        clock.tick(target_fps)  # Usar FPS objetivo
    
    pygame.quit()
    
    # Crear reporte final de aprendizaje
    print(f"\nSimulación completada - {generation-1} generaciones evolucionadas")
    learning_monitor.create_learning_report()


if __name__ == "__main__":
    main()
