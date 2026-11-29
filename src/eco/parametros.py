"""Cada número del núcleo nuevo, con su porqué (decisión 25 del spec ECOSISTEMA_SOLO).

Es una NamedTuple para que los kernels de numba la reciban entera y lean `p.velocidad`. Un test o una
medición que necesita otro valor hace `ParametrosEco()._replace(campo=valor)`: el código no tiene
números sueltos. Las distancias van en px, los tiempos en ticks y la energía en sus unidades.
"""
import math
from typing import NamedTuple


class ParametrosEco(NamedTuple):
    # --- El mapa -------------------------------------------------------------------------------
    # El área de juego de v1 (1.200 × 0,8 por 800): entran los sprites, y ahí se midió el seguidor.
    ancho: float = 960.0
    alto: float = 800.0

    # --- Los árboles ---------------------------------------------------------------------------
    arboles: int = 40              # unos 40 por mapa, como en v1
    radio_arbol: float = 14.0      # el tronco, un círculo que es obstáculo
    arbol_borde: float = 30.0      # el centro, a 30 px o más del borde
    # 50 px entre centros dejan 22 px de paso, y el agente mide 12
    arbol_separacion: float = 50.0

    # --- Un lugar para un agente ---------------------------------------------------------------
    radio_agente: float = 6.0      # el agente mide 12 px, como en v1
    lugar_arbol: float = 21.0      # 21 = 14 de tronco + 6 de radio + 1: fuera de los troncos
    lugar_borde: float = 6.0       # adentro del mapa

    # --- Las manzanas --------------------------------------------------------------------------
    radio_manzana: float = 5.0
    manzanas_inicio: int = 150
    # Con el tope de 300, un agente que solo camina llega a tener un hijo por vida: arranca la evolución
    manzanas_tope: int = 300
    # 1,5 por tick (una, más otra con probabilidad 0,5) sostiene unos 200 agentes con la eficacia del seguidor
    manzana_segunda: float = 0.5
    manzana_arbol: float = 21.0    # el centro, a 21 px o más del de todo árbol
    manzana_borde: float = 5.0     # y a 5 px o más del borde
    manzana_lejos: float = 35.0    # a más de 35 px de todo vivo: viene de la comida que rebrota de v1
    manzana_intentos: int = 20     # si en 20 intentos no hay, sin la condición de los agentes
    # El tamaño del arreglo. Las que suelta un árbol no miran el tope de 300; si se llenara (nadie come y
    # se tala mucho), la que no entra no aparece, como cuando no hay lugar. No es del spec: es del código.
    manzanas_capacidad: int = 2048

    # --- Las hachas ----------------------------------------------------------------------------
    hachas: int = 3                # con 200 agentes, una sola mediría la suerte de uno (Fer)
    radio_hacha: float = 8.0
    hacha_borde: float = 20.0
    hacha_arbol: float = 24.0
    radio_agarrar: float = 20.0    # por contacto, como en v1; queda en el mapa para los demás
    # Se mudan: en una corrida que no se reinicia, los linajes que nacen al lado la tendrían sin buscarla
    hacha_mudanza: int = 50_000

    # --- Talar ---------------------------------------------------------------------------------
    alcance_talar: float = 26.0    # 6 px o menos del tronco (14 + 6 + 6), desde cualquier lado
    golpes_talar: int = 3          # como en v1 (TREE_HITS_TO_CUT); los golpes de cualquiera suman
    manzanas_arbol: int = 6        # 6 manzanas son 60 de energía, por tres golpes de 0,5
    suelta_min: float = 20.0       # las suelta a 20-35 px de su centro
    suelta_max: float = 35.0
    suelta_intentos: int = 10      # por manzana; si no hay lugar, esa manzana no aparece
    # Con 300 ticks, los 40 árboles dan como mucho 0,8 manzanas por tick: un recurso rico, con techo
    rebrote: int = 300
    rebrote_lejos: float = 35.0    # vuelve a más de 35 px de todo vivo y de toda hacha
    rebrote_intentos: int = 100    # si no hay lugar, prueba en el tick siguiente

    # --- Las acciones --------------------------------------------------------------------------
    velocidad: float = 3.0         # px por tick, como v1 (AGENT_SPEED)
    giro: float = 0.1              # rad por tick: el seguidor se midió con 0,1
    golpe_espera: int = 10         # talar pide quedarse ~20 ticks al lado del árbol, no los 240 de v1
    radio_comer: float = 20.0      # el radio de comer de v1 y del seguidor

    # --- La energía ----------------------------------------------------------------------------
    energia_manzana: float = 10.0
    energia_max: float = 200.0     # lo que pasa se pierde
    # Un recién nacido que no hace nada vive 2.500 ticks, y uno que camina sin comer, 1.250: lo que
    # mata es no juntar (lo verifica la calibración, chequeos a y b)
    costo_vivir: float = 0.02
    costo_avanzar: float = 0.02    # en cada tick que decide avanzar, aunque choque
    costo_girar: float = 0.005     # en cada tick que decide girar
    # Golpeando siempre se pagan 50 por 1.000 ticks, tanto como vivir: golpear en todos lados no conviene
    costo_golpe: float = 0.5

    # --- La población --------------------------------------------------------------------------
    poblacion_inicio: int = 100
    energia_nacer: float = 50.0    # el hijo, el inmigrante y los del comienzo
    umbral_hijo: float = 150.0
    # El padre queda en 50: la mitad de lo que paga es el costo de criar
    costo_hijo: float = 100.0
    hijo_min: float = 15.0         # nace a 15-25 px del padre
    hijo_max: float = 25.0
    hijo_intentos: int = 10        # si no hay lugar, prueba en el tick siguiente
    # La vejez renueva: sin ella, con el techo lleno no nace nadie y la evolución se frena (Fer)
    edad_max: int = 3000
    poblacion_min: int = 20        # que el ecosistema no se apague mientras nadie sabe juntar
    techo: int = 400               # el tamaño de los arreglos; con 400 el mapa ya está lleno
    lejos_agentes: float = 35.0    # los del comienzo y los inmigrantes, a más de 35 px de los demás
    inmigrante_intentos: int = 100  # si no, sin la condición de los vivos

    # --- La visión -----------------------------------------------------------------------------
    rayos: int = 12                # el seguidor: 16,5 manzanas por 1.000 ticks (decisión 5)
    campo: float = math.pi         # 180°: con 120° se pierde la mitad; 360° no suma
    alcance: float = 150.0         # la visión de v1
    paso_rayo: float = 3.0         # con pasos de 3 px, un rayo no saltea una manzana (5 px de radio)
    inicio_rayo: float = 9.0       # 3 px más allá del propio radio: 48 muestras hasta los 150
    celda: float = 4.0             # la grilla, 240×200: lo que hizo rápido al prototipo
    tipos: int = 5                 # pared, árbol, manzana, hacha y otro agente

    # --- El cerebro ----------------------------------------------------------------------------
    # 63 entradas: 12 rayos × 5 tipos, la energía sobre 200, si tiene el hacha y si chocó
    entradas_propias: int = 3
    oculta: int = 32               # lo más simple que alcanza para la prueba chica (decisión 6)
    salidas: int = 7               # avanzar (2), girar (3) y golpear (2)
    # El ruido mueve ~15% el vector de pesos (0,02 × √2.279 ≈ 0,95, contra un largo de ~6,2)
    mutacion: float = 0.02

    # --- El examen ----------------------------------------------------------------------------
    examen_cada: int = 100_000     # 31 exámenes por corrida, con el del tick 0
    examen_cerebros: int = 64
    examen_semilla_mapa: int = 9001  # 4 mapas fijos, con las semillas 9001 a 9004
    examen_mapas: int = 4
    examen_ticks: int = 2000
    examen_manzanas: int = 70      # la densidad del seguidor: sus 16,5 manzanas son el techo
    # Se razonó que con 100 el azar no muere antes de terminar; medido en la calibración, muere la mitad (128 de 256
    # episodios en el tick 0): el resto del episodio cuenta como nada
    examen_energia: float = 100.0
    # "Una manzana a un costado": los 2 rayos del centro (±7,5°) no cuentan, la manzana ya está adelante
    rayos_centro: int = 2

    # --- La calibración (fase 0) ---------------------------------------------------------------
    calibracion_juegos_azar: int = 5   # el azar: 64 cerebros por juego, con Generator(PCG64(S)), S de 1 a 5
    # El talador golpea si un rayo ve un árbol a 12 px o menos: el borde del tronco a 12 px es el centro a
    # 26, así sabe que lo tiene a alcance si lo tiene adelante
    talador_alcance: float = 12.0
    # El prototipo dio 16,5 en un mundo parecido, y 12 dejaba margen. El recolector dio 11,33: el prototipo se destrababa
    # girando 0,6 rad de una vez. Fer lo dio por cumplido así (decisión 24), y la condición no cambió
    chequeo_b_manzanas: float = 12.0
    chequeo_c_arboles: float = 3.0
    # Si talar paga apenas más que recolectar, la selección no lo encuentra en 3.000.000 de ticks
    chequeo_c_veces: float = 1.5
    # El chequeo d, releído por Fer (decisión 24): la precisión de golpea siempre, debajo de criterio_precision (0,50).
    # Pedía 0,20 o menos, razonado sin medir, y dio 0,371
    chequeo_e_nacimientos: int = 100   # la evolución puede arrancar: en la corrida con herencia
    chequeo_e_ticks: int = 300_000

    # --- Los criterios (decisiones 15 y 16) ----------------------------------------------------
    criterio_examenes: int = 3     # se leen juntos los 3 últimos: 2.800.000, 2.900.000 y 3.000.000
    # "4 de 5" sale por azar el 19% de las veces, y los mínimos son la protección (LEC-018)
    criterio_semillas: int = 4
    criterio_manzanas_veces: float = 2.0   # al menos el doble que la línea base...
    # ... y al menos 6,0. Medido en la calibración: el azar del examen da de 0,16 a 0,29, y el recolector 11,33 (el 53%)
    criterio_manzanas_min: float = 6.0
    criterio_giro: float = 0.50            # el azar da de 0,13 a 0,16 (medido en la calibración)
    criterio_costado_min: int = 500        # ticks con una manzana a un costado, en cada corrida (LEC-024, LEC-032)
    criterio_arboles_min: float = 1.0      # árboles por 1.000 ticks
    criterio_precision: float = 0.50       # contra un número fijo: la línea base casi no tiene el hacha
    criterio_golpes_hacha_min: int = 30    # en la corrida que aprende

    # --- PPO (fase 3) -------------------------------------------------------------------------
    # Los de manual (decisión 25)
    ppo_tanda: int = 256           # ticks por tanda, con todos los cuerpos vivos
    ppo_gamma: float = 0.995       # un horizonte de ~200 ticks: alcanza para hacha → árbol → manzanas
    ppo_lambda: float = 0.95       # GAE
    ppo_recorte: float = 0.2
    ppo_tasa: float = 3e-4         # Adam
    ppo_adam_eps: float = 1e-5     # el que usan SB3 y CleanRL con PPO (del código, no del spec)
    ppo_epocas: int = 4            # por tanda
    ppo_minilote: int = 4096       # transiciones; las ventajas se normalizan en cada minilote
    ppo_entropia: float = 0.01
    ppo_valor: float = 0.5         # el costo del valor: 0,5 × el error cuadrático medio, como SB3
    ppo_recorte_gradiente: float = 0.5
    # La recompensa, por cuerpo y por tick: (lo comido − lo gastado) / 10, así una manzana vale +1
    ppo_escala: float = 10.0

    # --- La corrida y el banco -----------------------------------------------------------------
    ticks: int = 3_000_000         # decisión 22
    foto_cada: int = 500_000       # foto_<tick>.npz; foto_ultima.npz, en cada examen
    banco_agentes: int = 256       # el banco del chequeo f: 256 cerebros al azar, sin muertes ni nacimientos
    banco_ticks: int = 5000
    banco_objetivo: float = 300_000.0  # pasos de agente por segundo (decisión 8)

    # --- El visor (fase 1) ---------------------------------------------------------------------
    visor_panel: int = 240             # la ventana, de 1.200×800: el mapa (960) y el panel a la derecha, como v1
    visor_ticks_segundo: int = 30      # a velocidad de ojo
    visor_velocidades: tuple = (1, 4, 16)  # + y − las recorren
    visor_seguir: float = 10.0         # cada cuántos segundos mira si la foto de la carpeta cambió
    visor_ventana: int = 1000          # los nacimientos y las muertes del panel, de los últimos 1.000 ticks

    # --- Derivados -----------------------------------------------------------------------------
    @property
    def entradas(self) -> int:
        """63: lo que ve (rayos × tipos) y lo que sabe de sí."""
        return self.rayos * self.tipos + self.entradas_propias

    @property
    def n_parametros(self) -> int:
        """2.279: las dos capas con sus sesgos."""
        return self.entradas * self.oculta + self.oculta + self.oculta * self.salidas + self.salidas
