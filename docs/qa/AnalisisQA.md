# QA y hallazgos — Ecosistema Evolutivo IA

Evidencia de QA y bugs encontrados, con IDs trazables. **No se borra ni se condensa el
histórico.** Formato e IDs: [`../AGENTES.md`](../AGENTES.md). Cada hallazgo abierto tiene su
línea en [`../product/BACKLOG.md`](../product/BACKLOG.md) (a través del spec que lo resuelve).

---

<a id="diagnostico-inicial"></a>
## Diagnóstico inicial — 2026-11-14

Revisión al retomar el proyecto, un año después (último commit de código: `6efef30`,
2025-11-10). El código se leyó entero en sus partes centrales (`main.py`, `advanced_agent.py`,
`genetic_algorithm.py`, `world.py`). Se corrió sin ventana con el `.venv` existente
(Python 3.11.9, pygame 2.6.1, numpy 2.3.4). **Corre sin errores**, a ~10 s por generación con
60 agentes.

**Columna "Va a":** el spec que lo resuelve. *Medir* = medir antes de tocar · *Limpieza* =
limpieza sin cambiar comportamiento · *Aprendizaje* = modo guiado y modo autónomo. Orden y
estado en el BACKLOG.

### Lo que el README promete y el código no hace

| ID | Hallazgo | Evidencia | Va a |
|----|----------|-----------|------|
| DIAG-01 | **No es "aprendizaje puro".** `decide()` conduce a mano: con fitness > 30 gira al agente hacia la manzana más cercana y fuerza `eat = 0.9`; con fitness > 65, en el 40% de los ticks, lo empuja hacia puertas y llaves. | `src/agents/advanced_agent.py:168-317` | Aprendizaje |
| DIAG-02 | **La red no ve el puzzle.** Ningún sensor da dirección ni distancia a llave, puerta, cofre o hacha. Los sensores 8 y 9 son estado global del mundo (si *alguien* agarró una llave o abrió una puerta). El sensor 4 da distancia al obstáculo más cercano, sin dirección. | `advanced_agent.py:91-160` | Aprendizaje |
| DIAG-03 | **No existe la acción "golpear".** `OUTPUT_SIZE = 4` (avanzar, girar izq., girar der., comer). Agarrar hacha y llaves, golpear puertas y cortar árboles pasa solo, por cercanía, en cada tick. El README habla de 5 salidas. | `main.py:338-355`, `config.py:38` | Aprendizaje |
| DIAG-04 | **El puzzle es colectivo y persiste entre generaciones.** Llaves recogidas, puertas abiertas y hacha pasan a la generación siguiente. Cualquier agente abre la puerta si *otro* agarró la llave. | `src/world/world.py:431-458`, `world.py:986-1014` | Aprendizaje |
| DIAG-05 | **No hay presión de supervivencia.** El consumo es 0.05/tick fijo en el código (`AGENT_ENERGY_CONSUMPTION = 0.10` se ignora) y comer da +30 fijo (`AGENT_ENERGY_GAIN_FOOD = 8` se ignora). En 960 ticks se pierden 48 de 100 de energía: supervivencia 100% en todas las generaciones medidas. | `advanced_agent.py:353`, `advanced_agent.py:533` | Aprendizaje |
| DIAG-06 | **No es reproducible.** No hay semilla en ningún lado (el README dice "semillas y configuración determinística"). | búsqueda de `seed` en el código | Medir |
| DIAG-07 | **Para correr sin ventana hay que editar `config.py`.** No hay parámetros por línea de comando. | `config.py:11-12` | Medir |
| DIAG-28 | **La conducción escrita a mano es más que la de DIAG-01.** En el 2% de los ticks, `decide()` sortea de nuevo el rumbo del agente, sea cual sea su fitness (un rumbo al azar cada ~50 ticks); el temporizador de exploración lo gira cada 100 ticks a casi todos (DIAG-13); en `act()`, un reflejo anula los giros cuando el agente giró mucho en los últimos 20 movimientos, y se suma ruido al girar. Es probable que la red maneje poco el rumbo: cuadra con que lo que más cambia con la evolución sea la distancia (×4,3). Encontrado el 2026-11-14 al escribir el spec *Aprendizaje*. | `advanced_agent.py:324-329`, `:307-316`, `:363-383`, `:392` | Aprendizaje |

> ✅ DIAG-06 (2026-11-14, spec *Medir*): `--semilla S` siembra `random` y `numpy` al arrancar, y
> las partículas del dibujo usan su propio generador. La misma semilla da el mismo CSV byte a
> byte, con ventana o sin ella (MEDIR-04 a MEDIR-07). Sin `--semilla` se sortea una, se imprime y
> queda en el CSV.
>
> ✅ DIAG-07 (2026-11-14, spec *Medir*): `main.py` acepta `--sin-ventana`, `--generaciones N`,
> `--semilla S`, `--sin-evolucion` y `--csv RUTA`, que pisan los valores de `config.py` (MEDIR-01
> a MEDIR-03).
>
> ✅ DIAG-05 (2026-11-14, spec *Aprendizaje*, bloque A): el consumo (`AGENT_ENERGY_CONSUMPTION`,
> 0,10 por tick) y lo que suma comer (`AGENT_ENERGY_GAIN_FOOD`, 8) se leen de `config.py`; la energía
> alcanza para 1.000 ticks sin comer. En el [experimento del bloque A](#experimento-modos-a), desde
> la generación 5 quedan vivos entre 0 y 16 de 60 al final de cada generación.
> `tests/test_reglas.py` lo prueba con otros valores, y fallaba con el código de antes.
>
> ✅ DIAG-02, DIAG-03 y DIAG-04 (2026-11-15, spec *Aprendizaje*, bloque B). `tests/test_puzzle.py`
> los prueba, y sus 12 tests fallaron con el código de antes:
> - DIAG-02: la red tiene 11 sensores. El 8 es la etapa del puzzle del propio agente (0 a 5); el 9 y
>   el 11 son la brújula, dirección y distancia a su próximo paso (la llave roja, la puerta de madera,
>   la llave dorada, la puerta de hierro o el cofre), calculadas como las de la comida. El hacha y los
>   árboles no tienen brújula.
> - DIAG-03: golpear es la quinta salida, y cuesta `HIT_ENERGY_COST` (0,05) por tick, golpee algo o
>   no. Las puertas, el cofre, los árboles y las casitas piden golpear; las llaves y el hacha siguen
>   por contacto.
> - DIAG-04: cada agente tiene su etapa y su hacha, y arranca en la etapa 0 y sin hacha. La puerta es
>   pared para cada uno hasta que él la abre, y la recompensa es del que dio el paso. En cada
>   generación se cierran puertas y cofre, y la llave roja y el hacha se sortean en un lugar nuevo.
>
> ✅ DIAG-01 y DIAG-28 (2026-11-15, spec *Aprendizaje*, bloque C). La conducción escrita a mano queda
> como es, pero solo en el modo guiado (`MODO = "guiado"`, el de por defecto), y el README la describe
> como guía, no como aprendizaje. En el modo autónomo (`--modo autonomo`), `decide()` es la salida de
> la red recortada a [0, 1], y `decide()` + `act()` no consumen azar: no corren las ramas de comida y
> árboles, el temporizador de exploración, las dos ramas del puzzle, el ruido de las salidas, el rumbo
> al azar del 2%, el reflejo que recorta los giros ni el ruido al girar. `tests/test_modos.py` lo
> prueba, y sus 4 tests fallaron con el código de antes. Cuánto pone la guía lo mide el
> [experimento de cierre](#experimento-modos-cierre).

### Bugs

| ID | Hallazgo | Evidencia | Va a |
|----|----------|-----------|------|
| DIAG-08 | La recompensa por cortar árbol o casita se suma a `self.fitness` y el siguiente `_calculate_fitness()` la pisa: **nunca cuenta**. Además el árbol suma 10 fijo, no `TREE_CUT_REWARD` (15). | `advanced_agent.py:554`, `advanced_agent.py:563` | Aprendizaje |
| DIAG-09 | `obstacles_avoided`, `obstacle_avoidance_count` y `total_obstacle_encounters` nunca se incrementan: el término de fitness por obstáculos y la "habilidad de obstáculos" valen siempre 0. | `advanced_agent.py:60-66`, `:749`, `:855` | Aprendizaje |
| DIAG-10 | El sensor de ángulo (`angle / 2π`) no se normaliza: el ángulo acumula giros y el valor sale de [0, 1] sin límite. | `advanced_agent.py:140` | Aprendizaje |
| DIAG-11 | La penalización por agua está topeada en 10 (`penalty_max`); el README dice "sin límite". | `advanced_agent.py:732`, `:768` | Aprendizaje |
| DIAG-12 | Más valores de `config.py` que se ignoran: `VISION_RANGE` (150 fijo), `AGENT_RADIUS` (8 fijo, config dice 6), `AGENT_ENERGY`, la pérdida de energía en el agua (0.05 fija). | `advanced_agent.py:30-50`, `src/world/obstacles.py:45` | Aprendizaje |
| DIAG-13 | El `else` de la "exploración para fitness bajo" cuelga del `if` de la guía de llaves: corre cada vez que esa guía no se activa, no cuando el fitness es bajo. | `advanced_agent.py:308` | Aprendizaje |
| DIAG-14 | El análisis detallado reporta "Supervivencia 120%": divide por `total_agents` con 50 por defecto cuando la clave falta. | `src/analytics/learning_monitor.py:175` | Limpieza |
| DIAG-15 | El resumen final sin ventana dice "Tiempo total: 0.0 minutos" (división entera de ticks). | `main.py:778` | Limpieza |
| DIAG-16 | La pantalla final dice "¡Los agentes evolutivos han completado su misión!" aunque no se haya abierto el cofre. | `main.py:1293` | Limpieza |
| DIAG-17 | La pantalla final recalcula K-Means y redibuja todo en cada vuelta del loop, sin `clock.tick`: CPU al 100% mientras está abierta. | `main.py:906-1308` | Limpieza |
| DIAG-25 | Con la salida redirigida a un archivo (`python main.py > corrida.log`), el primer `print` con emoji tira `UnicodeEncodeError`: en Windows la salida redirigida usa cp1252. Encontrado el 2026-11-14 al escribir el spec *Medir*. | `main.py:133`; prueba: `python -c "print('🎨')" > x.txt` falla con el Python del `.venv` | Medir |
| DIAG-27 | Con ventana, el zoom (`+` y `-`) cambia la simulación. El reposicionamiento de agentes sortea la `y` entre 20 y `screen_height - 20`, y `screen_height` es el alto de la ventana, que cambia con el zoom; el mundo mide 800 siempre. Por lectura de código: con zoom, la misma semilla puede dar otro CSV que sin ventana. Encontrado el 2026-11-14 al escribir el spec *Limpieza*. | `main.py:326` y `:653`; el zoom en `:416-439` | Limpieza |
| DIAG-29 | Al final de cada generación, los agentes se ubican contra el mapa viejo: `evolve` (con `_posicion_libre`), `fix_agent_positions` y `_reposicionar_agentes` corren antes de que `reset_food()` regenere obstáculos y estanque. El único chequeo que sirve es el segundo `fix_agent_positions`, contra el mapa nuevo. Explica por qué el reposicionamiento casi nunca mueve a nadie (DIAG-27). Encontrado el 2026-11-14 al escribir el spec *Aprendizaje*. | `main.py:641-668` | Aprendizaje |
| DIAG-30 | La colisión con el estanque y con el perímetro mira una caja que arranca en la posición del agente y va hacia abajo y a la derecha (`collides_with(x, y, radio, radio)`), no una centrada en él: un agente que entra por la derecha o por abajo se mete en el estanque hasta la mitad del cuerpo. La ubicación de agentes del algoritmo genético usaba la misma caja; con ella, la ubicación nueva del bloque A del spec *Aprendizaje* dejaba 10 de 1.260 agentes arrancando con medio cuerpo en el agua (3 semillas × 7 generaciones). El bloque A la centró en la ubicación (0 de 1.260), pero el movimiento sigue igual. Encontrado el 2026-11-14 al verificar MODOS-08. | `advanced_agent.py:420` y `:435`; `obstacles.py:396` y `:428` | Mejoras futuras |
| DIAG-32 | El popup de cada generación muestra dos datos que siempre valen 0: "Exploración: 0 m" lee la clave `avg_distance`, que `_datos_del_popup` no manda (manda `avg_exploration`), y "Tiempo gen: 0.0s" lee `generation_time`, fijo en 0. Además, queda abierto hasta hacer clic en "Cerrar", tapa casi todo el mundo mientras la generación siguiente ya corre (su título dice "Generación 2 completada" con el panel en la 3), y su gráfico tiene la escala fija de 0 a 100. Encontrado el 2026-11-15, en una captura. | `src/ui/popup.py:114` y `:180`; `main.py:247` y `:258` | Pantallas, bloque B |
| DIAG-33 | Si `_ubicar_agentes` no encuentra lugar al azar (500 intentos) ni en la grilla de respaldo, el agente va a (100, 100) sin mirar nada: con las fortalezas fijas es adentro de la chica, y el agente nace encerrado (la puerta es pared hasta que la abre, y la abre desde afuera). Pasa en corridas reales: 49 agentes en 30 de los 130 logs de `results/`, y en una de las 6 referencias de la sesión. En 20 semillas × 30 generaciones de mapas (sin simular: el mapa y la ubicación de los agentes), 11 agentes nacen adentro con las fijas y 0 con las móviles, que casi nunca cubren ese punto. Arreglarlo cambia el CSV de las corridas donde pasa. Encontrado el 2026-11-16 con las [fortalezas móviles](#fortalezas-moviles). | `main.py:92-95` | Mejoras futuras |
| DIAG-34 | `_generate_red_key` sortea la llave roja lejos de los obstáculos y fuera de las fortalezas, pero no mira el estanque (va en otra lista, `pond_obstacles`): la llave puede caer en el agua. En 20 semillas × 30 generaciones de mapas, en 3 de 600 no queda ningún lugar donde un agente pueda estar a menos de 27 px (el radio para agarrarla): esa generación nadie la puede agarrar, con las fortalezas fijas y con las móviles por igual. En otras 600 (sin ubicar agentes), cae sobre una baldosa del estanque en 13. Con el currículo pesa solo después del corte (antes nacen con ella). Arreglarlo cambia el CSV de las corridas donde pasa. Encontrado el 2026-11-16 con los tests de las [fortalezas móviles](#fortalezas-moviles). | `src/world/world.py:1008` (`_generate_red_key`) | Mejoras futuras |
| DIAG-35 | `_clear_area_around_doors` despeja, abajo de la puerta de madera, los obstáculos con el centro desde `door.y + TILE_SIZE` (32 px) hacia abajo, pero la puerta mide 20: un árbol o una casita con el centro entre 20 y 32 px debajo de la fila de la puerta queda pegado a ella y la tapa. Visto en 2 de 60 mapas de prueba de la brújula por el camino (semillas 1, 2 y 5, generaciones 2 a 21, con las fortalezas móviles): una casita deja para el centro del agente una franja de 1 px, y un árbol, ninguna. Ahí no se sale de la fortaleza chica sin talar, con ninguna brújula. Arreglarlo cambia el CSV de las corridas donde pasa. Encontrado el 2026-11-22 con la [brújula por el camino](#brujula-camino). | `src/world/world.py:722` (`_clear_area_around_doors`) | Mejoras futuras |

> ✅ DIAG-25 (2026-11-14, spec *Medir*): `main.py` y `experimento.py` reconfiguran `stdout` y
> `stderr` a UTF-8 antes del primer `print`. `python main.py --sin-ventana > corrida.log` termina
> sin error y el log tiene los emojis (MEDIR-12); el test de humo corre así.
>
> ✅ DIAG-27 (2026-11-14, spec *Limpieza*, bloque B): el reposicionamiento pasó a
> `_reposicionar_agentes` (`main.py`), que sortea la `y` con el alto del mundo
> (`world.screen_height`, 800), no con el de la ventana. Medido con el zoom inyectado (dos `+` en la
> generación 1; LIMPIEZA-13): antes y después del cambio, el CSV de 3 generaciones es igual a la
> línea base y ningún sorteo usó el alto agrandado. El control no dio distinto porque, en la
> práctica, ese sorteo no corre: `fix_agent_positions` ya saca antes a los agentes de fortalezas y
> obstáculos, y el reposicionamiento solo mueve a alguien si `find_safe_position` cayó a
> `(100, 100)`, cosa que no pasa en ninguna corrida de la línea base. Por eso la rama se ejercitó
> aparte, contra el bloque viejo: con alto 800, mismas posiciones, mismos sorteos y mismo estado del
> azar; con 867 (la ventana agrandada), el código viejo sorteaba distinto.
>
> ✅ DIAG-14 (2026-11-14, spec *Limpieza*, bloque C): `record_generation` guarda `total_agents` y la
> "Tasa:" divide por eso. `tests/test_reportes.py` lo prueba con 60 y con 45 vivos de 60 (100.0% y
> 75.0%); con el código de antes fallaba (120.0% y 90.0%). En los logs de la verificación, cada
> "Tasa:" vale `vivos` / 60 de la fila del CSV de esa generación (LIMPIEZA-14).
>
> ✅ DIAG-15 (2026-11-14, spec *Limpieza*, bloque C): el tiempo pasa a ser el simulado: `_simular`
> suma los ticks de cada generación (también la parcial del cofre), o sea, la columna `ticks` del
> CSV, y la consola y la pantalla dicen `Tiempo simulado`, con división real. Dos generaciones dan
> 0.5 minutos (antes 0.0); `test_humo.py` lo verifica, y fallaba con el código de antes. Con ventana,
> la pantalla final muestra el mismo número (LIMPIEZA-15).
>
> ✅ DIAG-16 (2026-11-14, spec *Limpieza*, bloque C): eran cuatro textos, no uno: "Resultado:
> Completado", "Cofre: SI" (fijo), "Primera vez con cofre abierto: Gen N" (salía con la generación
> actual) y el mensaje final. Ahora dependen de si se abrió el cofre; sin cofre dicen "Resultado: No
> logrado", "Cofre: NO", "El cofre no se abrió en ninguna generación" y "Los agentes no llegaron a
> abrir el cofre". Los textos se arman en `textos_del_cuadro` (`src/ui/pantalla_final.py`), sin
> dibujar, y `tests/test_reportes.py` la prueba con cofre y sin cofre. Control: la captura de la
> pantalla con ventana antes del cambio, con los cuatro textos (LIMPIEZA-16).
>
> ✅ DIAG-17 (2026-11-14, spec *Limpieza*, bloque C): con la pantalla final abierta, **56 s de CPU
> en 10 s** antes del cambio: no un núcleo sino más de cinco, porque el K-Means del clustering
> (multihilo) se recalculaba en cada cuadro. Ahora todo se calcula y se dibuja una vez, y el loop
> solo atiende eventos y muestra, con `clock.tick(30)`: **0,19 s en 10 s**. La pantalla queda quieta
> (dos capturas a un segundo de distancia, idénticas) y su fondo es el mundo con el dibujo del loop
> (LIMPIEZA-17, LIMPIEZA-18).
>
> ✅ DIAG-08, DIAG-09, DIAG-10, DIAG-12, DIAG-13 y DIAG-29 (2026-11-14, spec *Aprendizaje*,
> bloque A). Cada uno tiene su test en `tests/test_reglas.py`, y los 11 tests fallaron con el código
> de antes:
> - DIAG-08: las recompensas por árbol y por casita van a `cut_rewards`, que `_calculate_fitness()`
>   suma, como `puzzle_rewards`. El árbol vale `TREE_CUT_REWARD` (15).
> - DIAG-09: salen los tres contadores, el término de fitness por obstáculos, `get_obstacle_skill`,
>   `avg_obstacle_skill` del popup y el comportamiento `obstacle_avoiders`. Valían siempre 0: sumar
>   un 0 entero al fitness no cambia el resultado.
> - DIAG-10: el sensor 7 es `(ángulo mod 2π) / 2π`, en [0, 1).
> - DIAG-12: `VISION_RANGE`, `AGENT_RADIUS`, `AGENT_ENERGY` (energía inicial y máxima, también para
>   la poción) y `WATER_ENERGY_LOSS` se leen de `config.py`.
> - DIAG-13: la exploración extra cuelga del `if fitness > 30`: corre solo con fitness ≤ 30.
> - DIAG-29: una sola función, `_ubicar_agentes` (`main.py`), ubica a todos después de
>   `reset_food()`, con todos los criterios juntos; el algoritmo genético ya no ubica. En 3 semillas
>   × 7 generaciones (1.260 ubicaciones), ningún agente arrancó en una fortaleza, sobre un obstáculo
>   o en el estanque del mapa de su generación. Al verificarlo apareció DIAG-30.
>
> ✅ DIAG-11 (bloque A el código, 2026-11-14; bloque C el README, 2026-11-15): el tope de la
> penalización por agua es `WATER_PENALTY_MAX` (10), con su test, y el README dice que tiene tope.
>
> ✅ DIAG-32 (2026-11-15, spec *Pantallas para ver aprender*, bloque B): sale el popup entero
> (`src/ui/popup.py`, `SummaryPopup`, `_datos_del_popup`, el clic y los `get_*_skill` que solo
> usaba él), y con él los dos ceros. El fin de cada generación es un aviso arriba del mundo que
> dura 2,5 s, no toma clics ni frena nada y no aparece después de la última; el gráfico pasó al
> panel, con la escala automática. `tests/test_pantallas.py` lo prueba, con su control, y la
> corrida con ventana llega a la pantalla final sin ningún clic (PANTALLAS-11, PANTALLAS-13 y
> PANTALLAS-16).

### Limpieza y deuda

| ID | Hallazgo | Evidencia | Va a |
|----|----------|-----------|------|
| DIAG-18 | Código muerto: `src/agents/brain/` (PyTorch; ni siquiera importa porque falta `policy.py`), `src/analytics/metrics.py` (no se importa), la rama de zonas `"safe"` (nunca se generan). Las pociones **no** son código muerto: se generan 3-5 por mundo y curan al 100%, pero el README no las menciona. | `src/agents/brain/__init__.py:7`, `obstacles.py:46`, `world.py:206-220` | Limpieza |
| DIAG-19 | Dependencias sin uso en `requirements.txt`: `torch` (varios GB), `deap`, `argparse` (es de la librería estándar). `pytest` figuraba pero no estaba instalado en el `.venv` (se instaló el 2026-11-14 para el gate). | `requirements.txt` | Limpieza |
| DIAG-20 | 16 `.pyc` commiteados, varios de módulos que ya no existen (`actuators`, `sensors`, `policy`, `hud`…), aunque `.gitignore` los excluye. | `git ls-files \| grep pyc` | Limpieza |
| DIAG-21 | Duplicación: el reposicionamiento de agentes está copiado dos veces en `main.py`; la búsqueda de posición válida, cinco veces en `genetic_algorithm.py`; el dibujo del mundo, dos veces (loop y pantalla final). `main()` es un loop de ~600 líneas. | `main.py:196-247` y `:512-563`; `genetic_algorithm.py:136-337` | Limpieza |
| DIAG-22 | `LICENSE` y `.env.example` existen pero están vacíos. | — | Decisión de Fer |
| DIAG-23 | `world.py` importa `pygame` y no lo usa. | `src/world/world.py:6` | Limpieza |
| DIAG-24 | La extensión Pylint de VS Code marcaba "Unable to import 'pygame'" en `advanced_agent.py` y `world.py`: corría con el Python global de la Microsoft Store, que no tiene `pygame`. No era un error del código. | `.vscode/settings.json` | Resuelto |
| DIAG-26 | La extensión Pylint marcaba 29 errores en `main.py`, todos `E1101: Module 'pygame' has no '…' member` (`QUIT`, `SRCALPHA`, `KEYDOWN`, `init`…). pygame está compilado en C, y Pylint no carga módulos en C para ver sus miembros salvo que se le permita. No era un error del código: corre sin problemas. Además, el panel mostraba un análisis de `main.py` anterior al bloque A del spec *Medir* (las líneas no coincidían) hasta que Pylint volvió a analizar. Encontrado el 2026-11-14. | `.vscode/settings.json` | Resuelto |
| DIAG-31 | La extensión Pylint marcaba 4 errores `E0402: Attempted relative import beyond top-level package`, en `pantalla_final.py` (2), `popup.py` y `stats.py`: las importaciones `from ..agents…` y `from ..analytics…`. `src/` no tenía `__init__.py` (sus subcarpetas sí): al correr, Python lo toma como paquete implícito y la importación anda, pero Pylint toma como raíz la última carpeta con `__init__.py` (`ui`). No era un error del código. En el mismo archivo, un "fixme" falso: Pylint lee el "Todo se calcula…" de un comentario como `TODO` (como en DIAG-26). Encontrado el 2026-11-15. | `src/ui/pantalla_final.py:9-10`, `popup.py:7`, `stats.py:8` | Resuelto |

> ✅ DIAG-22 (2026-11-14): `LICENSE` pasa a MIT, por decisión de Fer. El `.env.example` vacío se
> borra en la limpieza.
>
> ✅ DIAG-24 (2026-11-14): `.vscode/settings.json` apunta `python.defaultInterpreterPath` y
> `pylint.interpreter` al Python del `.venv`. Los errores de import desaparecieron del panel.
>
> ✅ DIAG-26 (2026-11-14): `.vscode/settings.json` le pasa a Pylint
> `--extension-pkg-allow-list=pygame`. Pylint volvió a analizar `main.py` y quedaron 0 errores.
> Los warnings que siguen son de estilo o restos: imports y variables sin usar (unas 35 en
> `main.py`), f-strings sin variables y llamadas a métodos `_privados`. Los restos van a la
> limpieza. El "fixme" de la línea 720 es falso: Pylint lee el "Todo" de "Todo el área" como `TODO`.
>
> ✅ DIAG-31 (2026-11-15): `src/__init__.py`, con solo un docstring, y el comentario de
> `pantalla_final.py:38` pasa a decir "Se calcula…". Con el Pylint de la extensión corrido desde la
> terminal, 0 E0402 y 0 fixme en `src/`; los 53 tests, verdes, y la misma semilla da el mismo CSV.
> Lo que sigue en `pantalla_final.py` es de diseño (`_calculate_fitness` llamado desde afuera, dos
> `except Exception`) y de estilo (líneas de más de 100), y queda como está.
>
> Encontrado al escribir el spec *Limpieza* (2026-11-14) y sumado a su alcance: a DIAG-18,
> `LearningMonitor.save_data` y `BehaviorClusterer.print_cluster_report`, que nadie llama; a DIAG-19,
> `pandas`, `matplotlib`, `seaborn`, `PyYAML`, `rich`, `tqdm` y `pytest-cov`, que nada importa; a
> DIAG-26, los imports y variables sin usar del resto de `src/`. Con el comando de Pylint del spec,
> son 54 en total: 37 en `main.py`, 13 en `src/` y 4 en el código muerto.
> *Corrección (2026-11-14, al arrancar el bloque A):* con el mismo comando y el mismo código dan 53:
> 37 en `main.py`, 12 en `src/` y 4 en el código muerto.
>
> ✅ DIAG-18 (2026-11-14, spec *Limpieza*, bloque A): se borraron `src/agents/brain/`,
> `src/analytics/metrics.py`, la rama de zonas `"safe"` (`obstacles.py` y los dos `elif` que la
> atendían en `advanced_agent.py`), `LearningMonitor.save_data` (con su llamada comentada en
> `main.py`) y `BehaviorClusterer.print_cluster_report`. CSV y log iguales a la línea base
> (LIMPIEZA-09).
>
> ✅ DIAG-19 (2026-11-14, spec *Limpieza*, bloque A): `requirements.txt` queda con `pygame`,
> `numpy`, `scikit-learn` y `pytest`; salen los diez que nada importa. Una instalación limpia en un
> entorno nuevo (Python 3.11.9) da `pytest` verde (11 tests) y el chequeo rápido con CSV y log
> idénticos a la línea base, aunque instaló versiones más nuevas que el `.venv`: numpy 2.4.6 (2.3.4),
> scikit-learn 1.9.1 (1.7.2), scipy 1.17.1 (1.16.2); pygame 2.6.1 y pytest 9.2.0 iguales
> (LIMPIEZA-07). Fijar versiones no hace falta por ahora.
>
> ✅ DIAG-20 (2026-11-14, spec *Limpieza*, bloque A): `git rm --cached` de los `.pyc` trackeados
> (eran 15, no 16); los de `brain/` se fueron con la carpeta. `.gitignore` ya los excluía
> (LIMPIEZA-08).
>
> ✅ DIAG-22 (2026-11-14, spec *Limpieza*, bloque A): `.env.example` borrado.
>
> ✅ DIAG-23 (2026-11-14, spec *Limpieza*, bloque A): `world.py` ya no importa `pygame`. Con él se
> fueron los otros imports y variables sin usar de `src/` (W0611, W0612 y W0404): el comando de
> Pylint del spec da 0 en `src/`. Quedan los 37 de `main.py`, para los bloques B y C.
>
> DIAG-21, parcial (2026-11-14, spec *Limpieza*, bloque B): en `genetic_algorithm.py`, la búsqueda
> de posición válida es un solo método (`_posicion_libre`, con `_choca` y `_posicion_de_respaldo`) y
> `random.randint(50, 900)` aparece 3 veces (eran 6); el archivo pasó de 443 a 299 líneas. En
> `main.py`, el reposicionamiento y el cálculo de ticks están una vez cada uno, y el reporte de fin
> de generación y los datos del cuadro de resumen salieron de `_simular`. CSV y log iguales a la
> línea base (LIMPIEZA-03, LIMPIEZA-11), también con los métodos de selección que la config no usa
> (`elitism`, `tournament` y uno desconocido), comparados antes y después. Falta el dibujo del mundo
> (bloque C).
>
> DIAG-26, parcial (2026-11-14, spec *Limpieza*, bloque B): salieron los 6 imports y variables sin
> usar de `main.py` que no están en la pantalla final. Quedan 31, todos en `show_final_screen`
> (bloque C).
>
> ✅ DIAG-21 (2026-11-14, spec *Limpieza*, bloque C): el mundo se dibuja con una sola función,
> `dibujar_mundo` (`src/ui/renderer.py`), que usan el loop y la pantalla final; el halo del hacha y
> el de la llave roja son una función. Comparada píxel por píxel contra el bloque viejo, sacado de
> `HEAD:main.py`, en ocho ticks y con comida comida y llave recogida: idéntica (control: el pasto
> corrido un píxel se detecta). La pantalla final se mudó a `src/ui/pantalla_final.py`; `main.py`
> pasó de 1.391 líneas (al arrancar el bloque C) a 725.
>
> ✅ DIAG-26 (2026-11-14, spec *Limpieza*, bloque C): los 31 de `show_final_screen` se fueron con su
> reescritura. El comando de Pylint del spec da 0 hallazgos (LIMPIEZA-10).

### Experimento: con evolución contra sin evolución

**Pregunta:** ¿la evolución aprende algo, o lo que se ve sale de la guía escrita a mano y del
puzzle que se acumula?

**Cómo se corrió:** 20 generaciones, semilla 7 (`random` y `numpy`), sin ventana (nota¹). La
línea base reemplaza `GeneticAlgorithm.evolve` por
`_create_random_population()`: cada generación arranca con cerebros al azar, así que nada se
hereda. Todo lo demás (mundo, guía, puzzle persistente, tiempo adaptativo) es igual.

| | Fitness prom., gens 1-5 | Fitness prom., últimas 5 | Manzanas por agente, gens 1-5 | Manzanas por agente, últimas 5 | Puzzle en la gen 20 |
|---|---|---|---|---|---|
| Con evolución | 21.4 | 33.7 | 0.56 | 1.62 | llave roja, puerta de madera, llave dorada, puerta de hierro |
| Sin evolución | 21.2 | 24.5 | 0.52 | 0.92 | llave roja, puerta de madera, llave dorada |

**Lectura:**
- La evolución **sí aprende algo**: +12 de fitness contra +3. El +3 sin evolución sale de que las
  generaciones se alargan (+180 ticks cada 4 generaciones).
- El avance del puzzle **no prueba aprendizaje**: con cerebros al azar llegó casi igual de lejos,
  porque el puzzle se acumula entre generaciones y se activa por cercanía (DIAG-03, DIAG-04).
- El fitness máximo no muestra tendencia en ninguna de las dos (~55-74).
- Comen muy poco: menos de 2 manzanas por agente por generación, con 70 en el mapa.
- **Es una sola corrida con una semilla:** indicio, no conclusión. Medirlo bien (varias semillas)
  es parte del spec *Medir*.
- **Hipótesis a medir:** lo que evoluciona es sobre todo "caminar derecho y explorar" (el bonus
  anti-círculo y la exploración llevan rápido el fitness por encima de 30) y desde ahí la guía
  escrita a mano hace comer. Se prueba repitiendo el experimento con la guía apagada.

¹ La config usada es la del commit `6efef30` con `MAX_GENERATIONS` sobrescrito por el script de
la corrida. El script vivió en el scratchpad de la sesión y no quedó en el repo: el spec *Medir*
lo reemplaza con parámetros por línea de comando.

<a id="experimento-cinco-semillas"></a>
### Experimento en cinco semillas — 2026-11-14 (MEDIR-18)

**Pregunta:** la misma del experimento anterior, medida con varias semillas: ¿la evolución sube
más que la línea base, semilla por semilla?

**Cómo se corrió:** `python experimento.py` (spec *Medir*): semillas 1 a 5, 20 generaciones, cada
una con evolución y con `--sin-evolucion` (la misma línea base de antes: cerebros al azar en cada
generación). Las 10 corridas a la vez, en 12 núcleos: 523 s. Se repite con el mismo comando: la
misma semilla da el mismo CSV (MEDIR-04 y MEDIR-05). Las semillas 1 y 2 también corrieron en el
experimento chico de MEDIR-13, y sus 10 primeras generaciones son idénticas byte a byte a las de
este.

`python experimento.py --semillas 1 2 3 4 5 --generaciones 20`

**Por modo** (promedio ± desvío muestral entre semillas):

| Modo | Corridas | Fitness prom., gens 1-5 | Fitness prom., últimas 5 | Diferencia | Manzanas por agente, gens 1-5 | Manzanas por agente, últimas 5 | Diferencia | Etapa del puzzle (0-5) | Cofre abierto |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Con evolución | 5 | 22.88 ± 1.13 | 42.63 ± 3.27 | 19.74 ± 3.91 | 0.66 ± 0.04 | 3.60 ± 1.22 | 2.94 ± 1.22 | 3.0 ± 1.2 | 0 de 5 |
| Sin evolución | 5 | 21.02 ± 0.57 | 23.30 ± 0.95 | 2.27 ± 1.36 | 0.56 ± 0.04 | 0.82 ± 0.08 | 0.26 ± 0.07 | 1.8 ± 0.4 | 0 de 5 |

**Comparación pareada por semilla:** la evolución subió más que la línea base en 5 de 5 semillas en fitness, y en 5 de 5 en manzanas por agente.

**Por corrida:**

| Semilla | Modo | Generaciones | Fitness prom., gens 1-5 | Fitness prom., últimas 5 | Diferencia | Manzanas por agente, gens 1-5 | Manzanas por agente, últimas 5 | Diferencia | Etapa del puzzle | Cofre en la gen. |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Con evolución | 20 | 24.18 | 39.69 | 15.51 | 0.71 | 2.13 | 1.42 | 4 | — |
| 1 | Sin evolución | 20 | 21.39 | 22.20 | 0.80 | 0.58 | 0.75 | 0.17 | 1 | — |
| 2 | Con evolución | 20 | 23.37 | 41.45 | 18.09 | 0.64 | 3.46 | 2.82 | 3 | — |
| 2 | Sin evolución | 20 | 21.74 | 22.73 | 0.99 | 0.57 | 0.81 | 0.24 | 2 | — |
| 3 | Con evolución | 20 | 21.38 | 46.69 | 25.31 | 0.65 | 4.99 | 4.34 | 1 | — |
| 3 | Sin evolución | 20 | 21.02 | 24.55 | 3.52 | 0.61 | 0.96 | 0.35 | 2 | — |
| 4 | Con evolución | 20 | 23.42 | 45.50 | 22.08 | 0.68 | 4.65 | 3.97 | 4 | — |
| 4 | Sin evolución | 20 | 20.30 | 23.98 | 3.67 | 0.53 | 0.83 | 0.31 | 2 | — |
| 5 | Con evolución | 20 | 22.08 | 39.80 | 17.72 | 0.61 | 2.76 | 2.15 | 3 | — |
| 5 | Sin evolución | 20 | 20.66 | 23.04 | 2.37 | 0.51 | 0.76 | 0.25 | 2 | — |

**Lectura:**
- **La evolución aprende algo, y no es suerte de una semilla:** subió más que la línea base en las
  cinco, en fitness y en manzanas. La peor semilla con evolución (+15,5 de fitness) sube más de
  cuatro veces que la mejor sin evolución (+3,7). Las manzanas por agente pasan de 0,66 a 3,60 con
  evolución y de 0,56 a 0,82 sin ella.
- **Lo que sube sin evolución es el tiempo:** las generaciones se alargan (+180 ticks cada 4), y
  eso solo da +2,3 de fitness y +0,26 manzanas (LEC-001).
- **Lo que más cambia es cuánto caminan:** la distancia promedio por agente pasa de ~440 a ~1.890
  con evolución (×4,3) y de ~360 a ~590 sin ella (×1,6, por el tiempo).
- **La hipótesis del diagnóstico sigue abierta y este experimento no la puede separar.** La guía
  escrita a mano lleva a la comida a los agentes con fitness > 30 (DIAG-01). El fitness promedio de
  fin de generación termina en 42,6 con evolución, por encima de ese umbral, y en 23,3 sin ella, por
  debajo. Puede ser que la evolución aprenda a caminar y explorar, y que parte de las manzanas las
  ponga la guía. Lo separa el switch guiado/autónomo (ítem 3 del BACKLOG).
- **El puzzle no muestra aprendizaje:** etapa 3,0 ± 1,2 con evolución contra 1,8 ± 0,4 sin ella,
  con mucha dispersión. La semilla 3 con evolución quedó en la etapa 1, por debajo de su línea base.
  Ninguna corrida abrió el cofre. Con un puzzle colectivo que se activa por cercanía (DIAG-03,
  DIAG-04), caminar más alcanza para avanzar más.
- **El fitness máximo sube poco en los dos modos:** de ~58 a ~67 con evolución y de ~58 a ~62 sin
  ella (promedio de las gens 1-5 contra las últimas 5). Lo que sube es el promedio, no el techo.
- **La línea base no hereda nada, como debe (MEDIR-11):** su diversidad se queda en 0,23 las 20
  generaciones. Con evolución baja de 0,23 a ~0,10 en la generación 20 (0,087 a 0,111): la
  población converge rápido. Hay que tenerlo en cuenta para el modo autónomo.
- **Contra la corrida de una semilla del diagnóstico:** aquella dio +12 de fitness con evolución y
  +3 sin ella. Las de ahora van de +15,5 a +25,3 con evolución y de +0,8 a +3,7 sin ella. La
  conclusión es la misma, ahora sin excepciones en cinco semillas. El +12 queda por debajo del
  rango: con una semilla sola no había forma de saber cuánto varía. Aquella corrida no se puede
  repetir, porque la sembró un script que no quedó en el repo.

---

<a id="qa-medir-antes-de-tocar"></a>
## QA /qa-spec — Medir antes de tocar (2026-11-14)
**Veredicto:** APROBADO
**Verificación técnica:** sintaxis ✅ (`compileall` de `main.py`, `config.py`, `experimento.py`,
`src`, `tests`) · tests 11/11 en 17,7 s · build N/A (Python, sin build)
**Método:** tres checkers independientes (Explore/haiku, solo lectura) contra el DoD de
`docs/specs/active/MEDIR_ANTES_DE_TOCAR.md`. Los checkers no podían ejecutar `main.py`. Lo que
pedía una corrida se corrió el mismo día, sin ventana, en el scratchpad: C1, C3, C4, C5 y C10.
Lo que necesita ventana (02 y 06) y el Ctrl+C (07) se verificaron en vivo en la sesión 1 del spec
(bitácora). `main.py` y `renderer.py` no cambiaron desde entonces. Los IDs `MEDIR-NN` son los del
QA manual del spec.

| ID | Criterio | Resultado | Evidencia / Gap |
|----|----------|-----------|-----------------|
| MEDIR-QA-01 | `--sin-ventana --generaciones 2 --semilla 7` corre sin editar `config.py`, sin ventana, y termina tras 2 generaciones | ✅ | Corrida fresca: código 0, 2 filas. Los flags pisan la clase en `main.py:212-215`; `config.py` sin cambios (MEDIR-01) |
| MEDIR-QA-02 | `python main.py` sin flags abre la ventana con los valores de `config.py` | ✅ | En vivo en la sesión 1 (MEDIR-02). Sin flags no hay override (`main.py:212-215`); `config.py:11-12` |
| MEDIR-QA-03 | `--help` lista los cinco flags en español | ✅ | Salida fresca de `--help`; `main.py:146-160`. `usage:` y `options:` quedan en inglés (argparse) (MEDIR-03) |
| MEDIR-QA-04 | Imprime la semilla y la ruta del CSV; sin `--semilla` la sortea y queda en el CSV | ✅ | Corrida fresca sin `--semilla`: sorteó 155792, la imprimió y la escribió en el CSV; repetida con esa semilla, el mismo CSV (MEDIR-07). `main.py:218-242` |
| MEDIR-QA-05 | Misma semilla, CSV idénticos byte a byte, con y sin evolución | ✅ | Corridas frescas: `cmp` idénticos en los dos modos. `test_humo.py:89-90`. Las semillas 1 y 2 de MEDIR-13 y MEDIR-18 dan las mismas 10 primeras generaciones (MEDIR-04, MEDIR-05) |
| MEDIR-QA-06 | Misma semilla con ventana y sin ventana, mismo CSV | ✅ | En vivo en la sesión 1 (MEDIR-06). Las partículas usan su propio generador (`renderer.py:238`); ningún otro código del dibujo consume azar |
| MEDIR-QA-07 | Columnas de la decisión 6, una fila por generación; Ctrl+C deja las generaciones terminadas | ✅ | `main.py:136-141` y `:179-199`; `flush` por fila en `:234-237`. Ctrl+C simulado en la sesión 1 con `_thread.interrupt_main()` (desvío anotado en la bitácora) (MEDIR-08, MEDIR-09) |
| MEDIR-QA-08 | Si se abre el cofre, la fila de esa generación con `cofre = 1` | ✅ | Por lectura de código, como permite MEDIR-20: `main.py:469-480` calcula el fitness, escribe la fila y recién después hace `return`. Ninguna corrida abrió el cofre |
| MEDIR-QA-09 | `--sin-evolucion`: cerebros al azar en cada generación; gen 1 igual a la de con evolución | ✅ | `main.py:627-631`; `test_humo.py:93-100`. La diversidad de la línea base se queda en 0,23 durante 20 generaciones (MEDIR-10, MEDIR-11) |
| MEDIR-QA-10 | Salida redirigida a archivo sin error de encoding | ✅ | Corrida fresca `> r.log`: sin `UnicodeEncodeError` y con emojis. `main.py:207-208` (MEDIR-12) |
| MEDIR-QA-11 | `experimento.py --semillas 1 2 --generaciones 10 --paralelo 2`: 4 CSV, 4 logs y `resumen.md` con las decisiones 13 y 14 | ✅ | `results/experimento_20261114-155725/`. Números recalculados con `awk` (MEDIR-13, MEDIR-15). `--generaciones 5` da un error claro (MEDIR-14) |
| MEDIR-QA-12 | `pytest` pasa (`test_humo.py` y `test_resumen.py`) en menos de 90 s | ✅ | 11 passed en 17,7 s (MEDIR-16) |
| MEDIR-QA-13 | El gate no acepta el código 5 y compila `experimento.py` y `tests/` | ✅ | `.claude/hooks/pre-commit-gate.sh:32` y `:43` (MEDIR-17) |
| MEDIR-QA-14 | El diff no toca `src/agents/`, `src/world/` ni `src/evolution/` | ✅ | `git diff 810d738`: en `src/` solo cambia `src/ui/renderer.py`, que la decisión 3 permite (MEDIR-19) |
| MEDIR-QA-15 | Experimento completo corrido y registrado con su lectura, junto al de una semilla | ✅ | [§ Experimento en cinco semillas](#experimento-cinco-semillas); `results/experimento_20261114-160055/` (MEDIR-18) |
| MEDIR-QA-16 | Docs al día; DIAG-06, DIAG-07 y DIAG-25 ✅ | ✅ | README § Instalación y Uso y § Principios de Diseño; `CLAUDE.md` § Stack, Estructura, Convenciones y Notas; las notas ✅ debajo de las tablas del diagnóstico |

**Observaciones de los checkers que no cambian el veredicto:**
- `_fila_csv` divide por `len(agents)`. No puede valer 0: la lista `agents` es la población entera
  de cada generación (60) y los muertos solo se filtran para los reportes.
- El comando que registra `resumen.md` no lleva `--paralelo`, a propósito: no cambia los resultados.

---

<a id="qa-limpieza-sin-cambiar-comportamiento"></a>
## QA /qa-spec — Limpieza sin cambiar comportamiento (2026-11-14)
**Veredicto:** APROBADO
**Verificación técnica:** sintaxis ✅ (`compileall` de `main.py`, `config.py`, `src`) · tests 17/17 en
20,4 s · build N/A (Python, sin build) · Pylint del spec: 0 hallazgos
**Método:** tres checkers independientes (Explore/haiku, solo lectura) contra el DoD de
`docs/specs/active/LIMPIEZA_SIN_CAMBIAR_COMPORTAMIENTO.md`: código y duplicación, reportes y tests,
docs y alcance. Los checkers no ejecutaban nada. Las corridas de las tres sesiones siguen en
`results/` (fuera de git) y se volvieron a comparar el mismo día con el comparador del spec
(verificado contra el bloque del spec con `diff`). Para las líneas de log que la decisión 18 deja
cambiar, un script del scratchpad verificó cada "Tasa:" del análisis detallado contra `vivos` / 60
de su fila del CSV, y el tiempo simulado contra la suma de `ticks` / 3.600. Su control: con los logs
del código viejo da MAL. Además, un chequeo rápido nuevo sobre `HEAD` (`results/rapido_cierre/`):
4 CSV iguales, y en cada log solo cambia la "Tasa:" de la generación 5. Lo que pide ventana (06,
16, 17 y 18) se verificó en vivo en la sesión 3, con Fer. El código no cambió desde entonces: el
último archivo de código se tocó a las 19:42, `ventana_despues/` es de las 19:45 a las 19:49, y el
árbol está limpio contra `HEAD`. Los IDs `LIMPIEZA-NN` son los del QA manual del spec.

| ID | Criterio | Resultado | Evidencia / Gap |
|----|----------|-----------|-----------------|
| LIMPIEZA-QA-01 | Línea base desde el commit anterior al primer cambio, con su control | ✅ | Hash `1ad83b9` en la bitácora, y es el padre del primer commit del spec (`076ffa3`). Comparador: los 10 CSV y los 10 logs de `results/linea_base_limpieza/` son iguales a los de `experimento_20261114-160055/` (LIMPIEZA-01) |
| LIMPIEZA-QA-02 | Chequeo completo del bloque A | ✅ | `results/experimento_20261114-171106/`: 6 CSV y 6 logs iguales (LIMPIEZA-02) |
| LIMPIEZA-QA-03 | Chequeo completo del bloque B | ✅ | `results/experimento_20261114-191956/`: 6 CSV y 6 logs iguales (LIMPIEZA-03) |
| LIMPIEZA-QA-04 | Chequeo completo del bloque C | ✅ | `results/experimento_20261114-194553/`: 6 CSV iguales; en cada log, 2 líneas distintas, las "Tasa:" de las generaciones 5 y 10, cada una igual a `vivos` / 60 (LIMPIEZA-04) |
| LIMPIEZA-QA-05 | Chequeo de cierre, 5 × 20 | ✅ | `results/experimento_20261114-195055/`: 10 CSV iguales; `resumen.md` igual desde la línea 4; en cada log, 5 líneas: las 4 "Tasa:" (`vivos` / 60) y la del tiempo (suma de `ticks` / 3.600; 7,3 minutos en la semilla 1) (LIMPIEZA-05) |
| LIMPIEZA-QA-06 | Con ventana, `--generaciones 2 --semilla 1` | ✅ | `results/ventana_despues/`: CSV igual a las 2 primeras generaciones; el log solo difiere en las 3 líneas del modo con ventana (LIMPIEZA-06) |
| LIMPIEZA-QA-07 | `requirements.txt` e instalación limpia | ✅ | Solo `pygame`, `numpy`, `scikit-learn` y `pytest`, con `>=`; ningún import de terceros fuera de esos cuatro. La instalación limpia es de la sesión 1 (bitácora): `pytest` verde y chequeo rápido idéntico. `requirements.txt` no cambió desde entonces (LIMPIEZA-07) |
| LIMPIEZA-QA-08 | `.pyc` | ✅ | `git ls-files "*.pyc"` vacío; `.gitignore:6-7`. Después del chequeo rápido nuevo, `git status` limpio (LIMPIEZA-08) |
| LIMPIEZA-QA-09 | Código muerto | ✅ | No existen `src/agents/brain/`, `src/analytics/metrics.py`, `save_data` ni `print_cluster_report`; `grep -rn 'safe"' src` vacío (LIMPIEZA-09) |
| LIMPIEZA-QA-10 | Pylint | ✅ | El comando de Implementación da 0 hallazgos (antes 53) (LIMPIEZA-10) |
| LIMPIEZA-QA-11 | `genetic_algorithm.py` | ✅ | `random.randint(50, 900)` 3 veces (`:44`, `:111`, `:239`); un solo bucle de 100, en `_posicion_libre` (`:108-115`); respaldos: `(100, 100)` en `:149` y `:200`, la grilla en `:156`. Comparado camino por camino contra `1ad83b9` (élites, hijos, población al azar, inmigrantes): mismos sorteos, mismos argumentos, mismo orden (LIMPIEZA-11) |
| LIMPIEZA-QA-12 | Estructura de `main.py` | ✅ | `_reposicionar_agentes` (`main.py:125`) y `_ticks_de_generacion` (`:251`), una vez cada una. En `_simular`, el paso del agente (`:546-566`) y el fin de generación en orden (`:603-652`). Sin clases nuevas. `mostrar_pantalla_final` en `src/ui/pantalla_final.py:22`; `dibujar_mundo` (`src/ui/renderer.py:284`) la usan `main.py:672` y `pantalla_final.py:34` (LIMPIEZA-12) |
| LIMPIEZA-QA-13 | DIAG-27 | ✅ | `main.py:145` sortea la `y` con `world.screen_height`. El control con zoom no dio distinto porque ese sorteo no corre en las semillas de la verificación: vale la lectura, como dice el spec, y la sesión 2 ejercitó la rama aparte (bitácora) (LIMPIEZA-13) |
| LIMPIEZA-QA-14 | DIAG-14 | ✅ | `learning_monitor.py:47` guarda `total_agents` y `:172` divide por él. `tests/test_reportes.py:35-43` (60 y 45 vivos), que falló con el código de antes (sesión 3: 120.0% y 90.0%). Las "Tasa:" del cierre valen `vivos` / 60 (LIMPIEZA-14) |
| LIMPIEZA-QA-15 | DIAG-15 | ✅ | `minutos_simulados` (`pantalla_final.py:17-19`), con división real; `main.py:571` y `:610` suman los ticks, también los de la generación parcial del cofre; la consola y el cuadro usan la misma función. `test_humo.py:104-108`; antes decía 0.0 (LIMPIEZA-15) |
| LIMPIEZA-QA-16 | DIAG-16 | ✅ | `textos_del_cuadro` (`pantalla_final.py:94-201`) no dibuja; `test_reportes.py:67-79`, con cofre y sin cofre. Con ventana y sin cofre, mirado por Fer y en capturas en la sesión 3 (LIMPIEZA-16) |
| LIMPIEZA-QA-17 | DIAG-17 | ✅ | En vivo, sesión 3: 56 s de CPU en 10 s antes, 0,19 s después. Todo se calcula y se dibuja una vez antes del loop (`pantalla_final.py:30-45`); el loop solo atiende eventos, hace `flip` y espera con `clock.tick(30)` (`:50-57`) (LIMPIEZA-17) |
| LIMPIEZA-QA-18 | Pantalla final, a ojo | ✅ | En vivo, sesión 3: las capturas de los cuadros 1 y 30 son idénticas (quieta), el fondo es el último cuadro, y ESC (Fer) y ENTER (inyectada) la cierran. Sin `particle_system.update()` (`pantalla_final.py:34-38`); `K_ESCAPE` y `K_RETURN` en `:54` (LIMPIEZA-18) |
| LIMPIEZA-QA-19 | `python -m pytest -q` | ✅ | 17 passed en 20,4 s (LIMPIEZA-19) |
| LIMPIEZA-QA-20 | Lo que salió del spec por la decisión 8 | ✅ | Las tres entradas de la bitácora dicen que no salió nada (LIMPIEZA-20) |
| LIMPIEZA-QA-21 | Docs | ✅ | README: dependencias (`:47-50`), estructura sin `brain/` ni `metrics.py`, con `pantalla_final.py` (`:87`). `CLAUDE.md` § Stack, § Estructura (la pantalla final en `src/ui/`, `:70`) y § Variables de entorno. DIAG-14 a DIAG-21, DIAG-23, DIAG-26 y DIAG-27 ✅ en este archivo (LIMPIEZA-21) |
| LIMPIEZA-QA-22 | § "Qué NO es": no cambia la simulación, `experimento.py`, las columnas del CSV ni la lógica de "¿APRENDIERON?" | ✅ | `git diff 1ad83b9 HEAD -- src/agents src/world`: solo `brain/`, la rama `"safe"`, imports sin usar y `.pyc`. `experimento.py` sin diff; `COLUMNAS_CSV` igual. "¿APRENDIERON?": mismas ramas y umbrales (`pantalla_final.py:132-155` contra `1ad83b9:main.py:1307-1334`) |

**Observaciones de los checkers que no cambian el veredicto:**
- El checker de docs dio dos PARCIAL por criterios que se le escribieron más estrictos que el DoD:
  `pantalla_final.py` literal en `CLAUDE.md` § Estructura (el DoD pide la sección al día, y la línea
  de `src/ui/` nombra los módulos por lo que hacen), y una lista de lo permitido en `src/agents` sin
  los `.pyc` que saca la decisión 24.
- `find_safe_position` (`main.py:38`) sortea la `y` con el 800 literal: es el alto del mundo, no el
  de la ventana, y el spec la deja como está. `fix_agent_positions` corre dos veces, también a
  propósito (§ "Qué NO es").
- Con ventana, la consola no imprime el resumen final (igual que antes): el tiempo simulado se ve
  solo en el cuadro, calculado con la misma función.
- Fuera de alcance, al ítem 3 del BACKLOG (decisión 15): `src/ui/popup.py:93` conserva un
  `.get('total_agents', 50)` cuyo 50 nunca se usa (la clave siempre llega), y el README lista
  `logs/` y `checkpoints/` (`README.md:92-93` y `:493-497`), que no existen.

---

<a id="experimento-modos-a"></a>
## Modo guiado y modo autónomo — experimento del bloque A (2026-11-14, MODOS-10)

**Qué cambió** (bloque A del [spec](../specs/active/MODO_GUIADO_Y_AUTONOMO.md)): `config.py` manda
con sus números: el consumo es 0,10 por tick (corría 0,05), comer suma 8 (sumaba 30), el radio es 6
(era 8), el árbol suma 15 (sumaba 10 y no contaba, DIAG-08) y el agua resta `WATER_ENERGY_LOSS`. Los
pesos del fitness pasan a `config.py` con los mismos valores. DIAG-08 a DIAG-11 y DIAG-13 quedan
arreglados; los agentes se ubican una vez por generación, con el mapa nuevo (DIAG-29), y el id es un
contador. El modo es el de siempre, con la guía (el switch es del bloque C). La simulación cambia a
propósito: no se compara byte a byte contra la de antes (decisión 27).

**Cómo se corrió:** las 10 corridas a la vez, en 12 núcleos: 370 s. Carpeta
`results/experimento_20261114-224205`.

`python experimento.py --semillas 1 2 3 4 5 --generaciones 20`

**Por modo** (promedio ± desvío muestral entre semillas):

| Modo | Corridas | Fitness prom., gens 1-5 | Fitness prom., últimas 5 | Diferencia | Manzanas por agente, gens 1-5 | Manzanas por agente, últimas 5 | Diferencia | Edad prom. (ticks), últimas 5 | Etapa del puzzle (0-5) | Cofre abierto |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Con evolución | 5 | 23.61 ± 0.71 | 39.99 ± 3.23 | 16.39 ± 3.86 | 0.61 ± 0.07 | 2.50 ± 0.66 | 1.88 ± 0.71 | 1169 ± 43 | 2.2 ± 0.8 | 0 de 5 |
| Sin evolución | 5 | 21.18 ± 0.44 | 21.80 ± 0.72 | 0.62 ± 0.97 | 0.55 ± 0.10 | 0.66 ± 0.08 | 0.11 ± 0.11 | 1052 ± 5 | 2.6 ± 1.5 | 1 de 5 (gen. 6.0) |

**Comparación pareada por semilla:** la evolución subió más que la línea base en 4 de 4 semillas en fitness, y en 4 de 4 en manzanas por agente.

**Por corrida:**

| Semilla | Modo | Generaciones | Fitness prom., gens 1-5 | Fitness prom., últimas 5 | Diferencia | Manzanas por agente, gens 1-5 | Manzanas por agente, últimas 5 | Diferencia | Edad prom., últimas 5 | Etapa del puzzle | Cofre en la gen. |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Con evolución | 20 | 22.43 | 45.30 | 22.87 | 0.51 | 3.55 | 3.05 | 1238 | 1 | — |
| 1 | Sin evolución | 6 | — | — | — | — | — | — | — | 5 | 6 |
| 2 | Con evolución | 20 | 24.35 | 38.43 | 14.08 | 0.69 | 2.24 | 1.54 | 1151 | 2 | — |
| 2 | Sin evolución | 20 | 21.05 | 20.89 | -0.16 | 0.44 | 0.56 | 0.12 | 1045 | 2 | — |
| 3 | Con evolución | 20 | 23.92 | 39.35 | 15.43 | 0.64 | 2.20 | 1.55 | 1158 | 3 | — |
| 3 | Sin evolución | 20 | 21.66 | 21.63 | -0.02 | 0.69 | 0.65 | -0.04 | 1052 | 3 | — |
| 4 | Con evolución | 20 | 23.69 | 36.73 | 13.04 | 0.62 | 1.85 | 1.22 | 1121 | 2 | — |
| 4 | Sin evolución | 20 | 20.64 | 22.60 | 1.96 | 0.53 | 0.69 | 0.16 | 1057 | 2 | — |
| 5 | Con evolución | 20 | 23.64 | 40.17 | 16.53 | 0.61 | 2.65 | 2.04 | 1177 | 3 | — |
| 5 | Sin evolución | 20 | 21.36 | 22.09 | 0.72 | 0.53 | 0.75 | 0.21 | 1055 | 1 | — |

Las corridas de menos de 10 generaciones (abrieron el cofre antes) quedan fuera de los promedios de fitness y manzanas: semilla 1 sin evolución.

**Lectura, contra el [experimento de cinco semillas](#experimento-cinco-semillas):**
- **Ahora hay presión de supervivencia, como preveía la decisión 15.** En las generaciones 1 a 4
  (960 ticks) mueren a lo sumo dos agentes, por la energía extra que resta el agua. Desde la 5
  (1.140 ticks) la energía no alcanza sin comer: al final de cada generación quedan vivos entre 0 y
  16 de 60. En las últimas 5 quedan 4,1 vivos en promedio con evolución y 1,4 sin ella.
- **Con evolución viven más, y lo aprenden:** la edad promedio de las últimas 5 es 1.169 ± 43 ticks
  con evolución y 1.052 ± 5 sin ella. Sin evolución apenas pasa los 1.000 ticks que da la energía
  inicial (cada manzana suma ~80). Con evolución sube de ~1.035 en las generaciones 5 a 8 a entre
  1.121 y 1.238 en las últimas 5.
- **Sigue aprendiendo algo, en todas las semillas comparables:** subió más que la línea base en 4 de
  4, en fitness y en manzanas. La peor semilla con evolución (+13,0 de fitness) sube más que la mejor
  sin evolución (+2,0).
- **Los números absolutos bajan, y era esperable:** con evolución, el fitness de las últimas 5 pasa
  de 42,6 a 40,0 y las manzanas por agente de 3,60 a 2,50. Comer suma 8 de energía en lugar de 30 y
  el que no come muere: vive menos ticks para comer, explorar y sumar supervivencia. El fitness
  máximo, en cambio, sube más que antes: de ~58 a ~75 con evolución (antes, a ~67) y a ~64 sin ella.
- **La distancia sube menos que antes:** de ~470 a ~1.280 con evolución (×2,7; antes ×4,3) y de ~360
  a ~440 sin ella (×1,2).
- **Todavía no separa aprendizaje de guía.** El fitness promedio con evolución termina en 40,0, por
  encima del umbral de 30 desde el que la guía lleva a la comida (DIAG-01). Lo mide el bloque C.
- **El puzzle sigue sin mostrar aprendizaje, y una línea base lo resolvió:** la semilla 1 sin
  evolución abrió el cofre en la generación 6 y la corrida terminó ahí; por eso la comparación
  pareada es sobre 4 semillas. El puzzle todavía es colectivo y persistente (DIAG-03, DIAG-04): con
  cerebros al azar y el mapa de esa semilla, alcanzó. Etapa 2,2 ± 0,8 con evolución contra
  2,6 ± 1,5 sin ella. Lo cambia el bloque B.
- **La población converge igual que antes:** diversidad en la generación 20 entre 0,097 y 0,117 con
  evolución (antes, 0,087 a 0,111); la línea base se queda en 0,23.

**Parada de la decisión 22: no se dispara.** Con evolución, ninguna semilla corrió sin muertes: hay
muertes en 17 o 18 de las 20 generaciones de cada una. Las generaciones cortadas porque murieron
todos antes del final son 4 de 80 desde la generación 5 (semilla 2: la 18; semilla 3: la 17;
semilla 4: la 17 y la 19), y ninguna semilla tiene la mayoría cortada. Los valores de energía quedan
como están. Para tener en cuenta: la presión es fuerte, y las generaciones cortadas aparecen desde
la 17, cuando duran 1.680 ticks.

---

<a id="experimento-modos-b"></a>
## Modo guiado y modo autónomo — experimento del bloque B (2026-11-15, MODOS-19)

**Qué cambió** (bloque B del [spec](../specs/active/MODO_GUIADO_Y_AUTONOMO.md)): el puzzle es de
cada agente y se reinicia en cada generación (DIAG-04); la red tiene 11 sensores, con la etapa propia
y una brújula a su próximo paso (DIAG-02), y 5 salidas: golpear, que cuesta 0,05 de energía por tick
(DIAG-03). Las puertas, el cofre, los árboles y las casitas piden golpear; las llaves y el hacha
siguen por contacto y quedan en el mapa. La guía apunta al próximo paso del agente y golpea al
alinearse. Abrir el cofre ya no termina la corrida. El modo sigue siendo el guiado (el switch es del
bloque C). La ubicación evita la llave roja y el hacha a 35 px, como las manzanas (decidido con Fer
en la sesión: ver la nota del final).

**Cómo se corrió:** las 10 corridas a la vez, en 12 núcleos: 327 s. Carpeta
`results/experimento_20261115-102446`.

`python experimento.py --semillas 1 2 3 4 5 --generaciones 20`

**Por modo** (promedio ± desvío muestral entre semillas):

| Modo | Corridas | Fitness prom., gens 1-5 | Fitness prom., últimas 5 | Diferencia | Manzanas por agente, gens 1-5 | Manzanas por agente, últimas 5 | Diferencia | Edad prom. (ticks), últimas 5 | Agentes con llave roja, últimas 5 | Etapa máxima (0-5) | Cofre abierto |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Con evolución | 5 | 23.87 ± 0.80 | 34.81 ± 0.60 | 10.94 ± 0.92 | 0.67 ± 0.05 | 1.11 ± 0.04 | 0.44 ± 0.06 | 992 ± 23 | 4.24 ± 1.38 | 1.0 ± 0.0 | 0 de 5 |
| Sin evolución | 5 | 20.81 ± 1.02 | 21.39 ± 0.65 | 0.58 ± 1.41 | 0.54 ± 0.06 | 0.59 ± 0.05 | 0.05 ± 0.11 | 914 ± 8 | 1.44 ± 0.65 | 1.4 ± 0.5 | 0 de 5 |

**Comparación pareada por semilla:** la evolución subió más que la línea base en 5 de 5 semillas en fitness, y en 5 de 5 en manzanas por agente.

**Por corrida:**

| Semilla | Modo | Generaciones | Fitness prom., gens 1-5 | Fitness prom., últimas 5 | Diferencia | Manzanas por agente, gens 1-5 | Manzanas por agente, últimas 5 | Diferencia | Edad prom., últimas 5 | Agentes con llave roja, últimas 5 | Etapa máxima | Cofre en la gen. |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Con evolución | 20 | 24.71 | 35.11 | 10.40 | 0.73 | 1.15 | 0.42 | 1017 | 4.40 | 1 | — |
| 1 | Sin evolución | 20 | 21.57 | 21.12 | -0.45 | 0.58 | 0.59 | 0.01 | 925 | 2.40 | 1 | — |
| 2 | Con evolución | 20 | 23.34 | 34.13 | 10.79 | 0.65 | 1.06 | 0.41 | 979 | 4.00 | 1 | — |
| 2 | Sin evolución | 20 | 20.07 | 22.04 | 1.97 | 0.51 | 0.62 | 0.11 | 914 | 1.60 | 2 | — |
| 3 | Con evolución | 20 | 24.01 | 35.59 | 11.58 | 0.64 | 1.11 | 0.47 | 1016 | 6.40 | 1 | — |
| 3 | Sin evolución | 20 | 22.15 | 21.35 | -0.81 | 0.62 | 0.52 | -0.10 | 905 | 0.60 | 1 | — |
| 4 | Con evolución | 20 | 24.49 | 34.30 | 9.81 | 0.73 | 1.08 | 0.36 | 975 | 2.60 | 1 | — |
| 4 | Sin evolución | 20 | 20.49 | 20.47 | -0.01 | 0.52 | 0.55 | 0.03 | 919 | 1.20 | 1 | — |
| 5 | Con evolución | 20 | 22.78 | 34.91 | 12.13 | 0.62 | 1.13 | 0.51 | 971 | 3.80 | 1 | — |
| 5 | Sin evolución | 20 | 19.75 | 21.98 | 2.23 | 0.46 | 0.65 | 0.19 | 909 | 1.40 | 2 | — |

**Lectura, contra el [experimento del bloque A](#experimento-modos-a):**
- **Primera señal en el puzzle: con evolución, más agentes llegan a la llave roja.** Con evolución
  pasan de 1,9 agentes por generación en las generaciones 1 a 5 a 4,2 en las últimas 5; sin
  evolución se quedan igual (1,6 y 1,4). En las últimas 5, la evolución tiene más agentes con llave
  roja que la línea base en las 5 semillas (de 2,6 contra 1,2 a 6,4 contra 0,6). Todavía no se sabe
  cuánto es de la red y cuánto de la guía: la rama de llaves pide fitness > 65 y el fitness máximo de
  las últimas 5 está en ~62, así que la guía del puzzle corre poco, pero la de la comida puede pasar
  cerca de la llave. Lo separa el bloque C.
- **Nadie de la evolución pasa la puerta de madera; la línea base, tres veces.** Con evolución la
  etapa máxima es 1 en las 5 semillas. Sin evolución, un agente abrió la puerta de madera en la
  semilla 2 (generaciones 9 y 11) y en la 5 (generación 18): un cerebro al azar que golpea seguido y
  pasa por la puerta con la llave. Ninguno siguió a la llave dorada. El cofre no se abrió.
- **Sigue aprendiendo a comer más que la línea base, en todas las semillas:** subió más en 5 de 5,
  en fitness y en manzanas. La peor semilla con evolución (+9,8 de fitness) sube más que la mejor sin
  ella (+2,2).
- **Golpear rompe la premisa de la decisión 15.** La decisión 15 calculaba que nadie muere en las
  generaciones 1 a 4 (la energía alcanza para 1.000 ticks). Con el costo de golpear no es así: entre
  60 cerebros al azar, la mitad casi no golpea, pero 19 golpean en más de la mitad de los ticks
  (medido en 300 ticks, semilla 3), y golpeando siempre se gastan 0,15 por tick, que alcanzan para
  667. En las generaciones 1 a 4 quedan vivos entre 21 y 37 de 60 (en el A, 58 o más). Desde la 5 quedan entre 0 y 11, y en las
  últimas 5, 0,6 en promedio en los dos modos. La edad de las últimas 5 baja de 1.169 a 992 con
  evolución y de 1.052 a 914 sin ella.
- **Los números absolutos bajan otra vez:** con evolución, el fitness de las últimas 5 pasa de 40,0 a
  34,8 y las manzanas por agente de 2,50 a 1,11. Viven menos ticks, y la red ahora tiene que manejar
  una quinta salida que cuesta.
- **La distancia sube como en el A:** de ~465 a ~1.110 con evolución (×2,4; en el A, ×2,7) y de ~360 a
  ~400 sin ella. Se cortaron 1,2 árboles por corrida con evolución y ninguno sin ella.
- **La población converge igual:** diversidad en la generación 20 entre 0,083 y 0,133 con evolución;
  la línea base, en 0,23.

**La parada de la decisión 22 no se dispara,** aunque era para el bloque A: ninguna semilla corrió sin
muertes, y las generaciones cortadas desde la 5 son entre 2 y 7 de 16 por corrida (la que más, la
semilla 4 con evolución), ninguna con la mayoría. Sobre la premisa rota de la decisión 15, Fer
decidió el 2026-11-15 dejar `HIT_ENERGY_COST` en 0,05: es lo que pide la decisión 14 ("golpear
siempre acorta la vida"), y el bloque C compara los dos modos con los mismos valores.

**Primera corrida, antes de corregir la ubicación** (`results/experimento_20261115-101003`): con los
agentes arrancando a veces sobre la llave roja o el hacha (LEC-008). Mismas conclusiones: 5 de 5 en
fitness y en manzanas, etapa máxima 1 en todas. Los agentes con llave roja de las generaciones 1 a 5
eran 2,8 con evolución y 2,0 sin ella: la suerte de arrancar encima ponía entre medio agente y uno
por generación.

<a id="experimento-modos-cierre"></a>

## Modo guiado y modo autónomo — experimento de cierre (2026-11-15, MODOS-27)

**Qué cambió** (bloque C del [spec](../specs/active/MODO_GUIADO_Y_AUTONOMO.md)): el switch. Con
`--modo autonomo`, `decide()` es solo la salida de la red y no corre nada de la guía (DIAG-01,
DIAG-28); con `--modo guiado` (el de por defecto) todo sigue como en el bloque B. **El guiado no
cambió:** sus 20 primeras generaciones son, byte a byte, las del [experimento del bloque
B](#experimento-modos-b) en las 10 corridas (sin la columna `modo`).

**Cómo se corrió:** 20 corridas, 11 a la vez, en 12 núcleos: 16,5 min (a ratos con corridas de
verificación en paralelo). Carpeta `results/experimento_20261115-112804`.

`python experimento.py --semillas 1 2 3 4 5 --generaciones 30 --modos guiado autonomo`

**Por grupo** (promedio ± desvío muestral entre semillas):

| Modo | Evolución | Corridas | Fitness prom., gens 1-5 | Fitness prom., últimas 5 | Diferencia | Manzanas por agente, gens 1-5 | Manzanas por agente, últimas 5 | Diferencia | Edad prom. (ticks), últimas 5 | Agentes con llave roja, últimas 5 | Etapa máxima (0-5) | Cofre abierto |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| guiado | Con evolución | 5 | 23.87 ± 0.80 | 36.74 ± 0.89 | 12.87 ± 0.44 | 0.67 ± 0.05 | 1.19 ± 0.04 | 0.52 ± 0.04 | 998 ± 34 | 5.20 ± 1.21 | 1.2 ± 0.4 | 0 de 5 |
| guiado | Sin evolución | 5 | 20.81 ± 1.02 | 21.28 ± 0.97 | 0.48 ± 1.10 | 0.54 ± 0.06 | 0.60 ± 0.02 | 0.06 ± 0.05 | 906 ± 11 | 1.68 ± 0.66 | 1.4 ± 0.5 | 0 de 5 |
| autonomo | Con evolución | 5 | 17.49 ± 0.27 | 31.39 ± 2.32 | 13.90 ± 2.38 | 0.24 ± 0.03 | 0.83 ± 0.14 | 0.58 ± 0.12 | 990 ± 36 | 3.16 ± 1.37 | 1.2 ± 0.4 | 0 de 5 |
| autonomo | Sin evolución | 5 | 16.37 ± 0.36 | 16.58 ± 0.87 | 0.21 ± 0.73 | 0.21 ± 0.05 | 0.20 ± 0.07 | -0.00 ± 0.04 | 884 ± 9 | 0.72 ± 0.36 | 1.2 ± 0.4 | 0 de 5 |

**Comparaciones pareadas por semilla** (un empate no cuenta como más):

- **Autónomo, con evolución contra sin:** la evolución subió más en fitness en 5 de 5 semillas, en manzanas por agente en 5 de 5, y tuvo más agentes con llave roja en las últimas 5 en 5 de 5.
- **Guiado, con evolución contra sin:** la evolución subió más en fitness en 5 de 5 semillas, en manzanas por agente en 5 de 5, y tuvo más agentes con llave roja en las últimas 5 en 5 de 5.
- **Guiado contra autónomo, en las últimas 5:** con evolución, el guiado tuvo más manzanas por agente en 5 de 5 semillas y más agentes con llave roja en 4 de 5; sin evolución, más manzanas en 5 de 5 y más agentes con llave roja en 5 de 5.

**Por corrida:**

| Semilla | Modo | Evolución | Generaciones | Fitness prom., gens 1-5 | Fitness prom., últimas 5 | Diferencia | Manzanas por agente, gens 1-5 | Manzanas por agente, últimas 5 | Diferencia | Edad prom., últimas 5 | Agentes con llave roja, últimas 5 | Etapa máxima | Cofre en la gen. |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | guiado | Con evolución | 30 | 24.71 | 37.84 | 13.13 | 0.73 | 1.23 | 0.50 | 1028 | 5.60 | 1 | — |
| 1 | guiado | Sin evolución | 30 | 21.57 | 22.59 | 1.02 | 0.58 | 0.61 | 0.03 | 918 | 1.20 | 1 | — |
| 1 | autonomo | Con evolución | 30 | 17.48 | 33.62 | 16.13 | 0.26 | 0.94 | 0.68 | 1045 | 3.00 | 1 | — |
| 1 | autonomo | Sin evolución | 30 | 16.55 | 17.15 | 0.59 | 0.22 | 0.26 | 0.04 | 883 | 0.60 | 1 | — |
| 2 | guiado | Con evolución | 30 | 23.34 | 36.61 | 13.27 | 0.65 | 1.20 | 0.56 | 984 | 6.00 | 2 | — |
| 2 | guiado | Sin evolución | 30 | 20.07 | 20.52 | 0.44 | 0.51 | 0.61 | 0.10 | 907 | 1.20 | 2 | — |
| 2 | autonomo | Con evolución | 30 | 17.45 | 28.73 | 11.28 | 0.24 | 0.77 | 0.53 | 949 | 1.00 | 1 | — |
| 2 | autonomo | Sin evolución | 30 | 16.00 | 15.03 | -0.97 | 0.16 | 0.10 | -0.06 | 886 | 0.40 | 1 | — |
| 3 | guiado | Con evolución | 30 | 24.01 | 37.13 | 13.12 | 0.64 | 1.12 | 0.49 | 1025 | 6.40 | 1 | — |
| 3 | guiado | Sin evolución | 30 | 22.15 | 21.37 | -0.79 | 0.62 | 0.61 | -0.01 | 909 | 1.60 | 1 | — |
| 3 | autonomo | Con evolución | 30 | 17.10 | 33.16 | 16.06 | 0.27 | 0.93 | 0.66 | 998 | 4.00 | 1 | — |
| 3 | autonomo | Sin evolución | 30 | 16.74 | 16.88 | 0.13 | 0.19 | 0.18 | -0.02 | 891 | 1.20 | 1 | — |
| 4 | guiado | Con evolución | 30 | 24.49 | 36.70 | 12.21 | 0.73 | 1.21 | 0.49 | 1007 | 4.60 | 1 | — |
| 4 | guiado | Sin evolución | 30 | 20.49 | 20.19 | -0.30 | 0.52 | 0.59 | 0.07 | 907 | 1.60 | 1 | — |
| 4 | autonomo | Con evolución | 30 | 17.85 | 32.37 | 14.51 | 0.25 | 0.90 | 0.66 | 989 | 3.20 | 1 | — |
| 4 | autonomo | Sin evolución | 30 | 16.58 | 16.92 | 0.34 | 0.29 | 0.27 | -0.02 | 890 | 0.40 | 1 | — |
| 5 | guiado | Con evolución | 30 | 22.78 | 35.40 | 12.62 | 0.62 | 1.18 | 0.56 | 945 | 3.40 | 1 | — |
| 5 | guiado | Sin evolución | 30 | 19.75 | 21.75 | 2.00 | 0.46 | 0.57 | 0.11 | 888 | 2.80 | 2 | — |
| 5 | autonomo | Con evolución | 30 | 17.57 | 29.06 | 11.49 | 0.20 | 0.60 | 0.40 | 968 | 4.60 | 2 | — |
| 5 | autonomo | Sin evolución | 30 | 15.95 | 16.91 | 0.96 | 0.17 | 0.21 | 0.04 | 868 | 1.00 | 2 | — |

**Lectura: las tres preguntas del Objetivo.**

1. **¿El modo autónomo aprende? Sí: a comer y a caminar.** Contra su línea base subió más en
   fitness y en manzanas por agente en 5 de 5 semillas. Las manzanas por agente pasan de 0,24 en las
   generaciones 1 a 5 a 0,83 en las últimas 5 (×3,4); sin evolución, de 0,21 a 0,20. La peor semilla
   con evolución (+11,3 de fitness) sube más que la mejor sin ella (+1,0). La distancia recorrida
   pasa de ~205 a ~1.090 px por agente (×5,3); sin evolución, ~190 las dos. Sin ninguna conducción
   escrita a mano, la red aprende a avanzar y a comer.
2. **¿La guía es la que hace comer? En parte: pone un piso, y la evolución suma encima lo mismo en
   los dos modos.** Sin evolución, la guía sola triplica lo que comen los cerebros al azar (0,60
   contra 0,20 manzanas por agente en las últimas 5; el guiado tiene más en 5 de 5). Con evolución,
   el guiado sigue comiendo más (1,19 contra 0,83, 5 de 5), pero lo que suma la evolución es
   parecido: +0,52 en el guiado y +0,58 en el autónomo. La diferencia entre los modos es de ~0,4
   manzanas por agente al principio (0,67 contra 0,24) y al final (1,19 contra 0,83): eso es lo que
   pone la guía; el resto es aprendizaje, en los dos. Es lo que el experimento de cinco semillas no
   podía separar (DIAG-01).
3. **¿Alguno aprende el puzzle? Solo el primer paso, y por caminar más.** Con evolución hay más
   agentes con llave roja en las últimas 5 que en la línea base en 5 de 5 semillas, en los dos modos
   (guiado 5,2 contra 1,7; autónomo 3,2 contra 0,7). Pero por distancia recorrida no la encuentran
   más: en las últimas 5, el autónomo con evolución tiene 2,9 agentes con llave roja por cada 1.000
   px de recorrido promedio, contra 3,8 de su línea base; el guiado, 4,0 contra 4,3. No hay señal de
   que usen la brújula. Más allá de la llave roja, casi nada: la puerta de madera se abrió en 6 de
   las 600 generaciones, siempre un agente solo (guiado con evolución, semilla 2, generación 29;
   guiado sin evolución, semilla 2, generaciones 9 y 11, y semilla 5, generación 18; autónomo,
   semilla 5, generación 1, que es la misma con evolución y sin ella). Nadie llegó a la llave
   dorada; el cofre no se abrió.

**Además:**
- **En las generaciones largas no sobrevive nadie.** En las últimas 5 (2.040 a 2.220 ticks) no queda
  ningún agente vivo al final, en ningún grupo; la edad promedio está entre 870 y 1.050 ticks. Desde
  la generación 5, las generaciones que terminan porque murieron todos son de 11 a 16 de 26 en el
  guiado con evolución y de 18 a 22 en el autónomo sin evolución (la mayoría). La parada de la
  decisión 22 era del bloque A; acá queda como dato para cuando se juegue con la energía.
- **Contra el B, el guiado sigue subiendo con más generaciones:** el fitness de las últimas 5 pasa de
  34,8 (generaciones 16 a 20) a 36,7 (26 a 30), y las manzanas por agente de 1,11 a 1,19.
- **La población converge igual en los dos modos:** diversidad en la generación 30 entre 0,057 y
  0,103 con evolución; la línea base, 0,23.
- **Árboles cortados:** 16 en el guiado con evolución (entre las 5 corridas), 1 en el autónomo con
  evolución, ninguno sin evolución.

**En corto:** sin guía, la evolución aprende a comer (5 de 5 semillas contra la línea base); la guía
suma ~0,4 manzanas por agente encima del aprendizaje, no lo reemplaza; el puzzle no se aprende más
allá de la llave roja, que sube porque caminan más.

---

<a id="qa-modo-guiado-y-autonomo"></a>
## QA /qa-spec — Modo guiado y modo autónomo (2026-11-15)
**Veredicto:** APROBADO (la primera pasada dio BLOQUEADO por MODOS-29; se arregló en la sesión y se
re-verificó)
**Verificación técnica:** sintaxis ✅ (`compileall` de `main.py`, `config.py`, `src`, `experimento.py`
y `tests`) · tests 53/53 en 22,8 s · build N/A (Python, sin build)
**Método:** cuatro checkers independientes (Explore/haiku, solo lectura) contra el DoD y el QA manual
de `docs/specs/active/MODO_GUIADO_Y_AUTONOMO.md`: bloque A (MODOS-01 a 09), bloque B (11 a 17),
bloque C (20, 21 y 23 a 26) y docs (06, 26 y 29). Los checkers no ejecutaban nada: lo que pide
corridas se volvió a correr en la sesión desde `05078e5`, con el árbol limpio, y los experimentos
registrados se leyeron de este archivo y de `results/`. Cada `archivo:línea` de la tabla se imprimió
antes de copiarlo (LEC-006). **Primera pasada: BLOQUEADO** por MODOS-29: el README decía que el
árbol pide 2 golpes, que es el `TREE_HITS_TO_CUT` de `config.py`; pero nadie lo lee y el código pide
3. Además, `CLAUDE.md:51` remitía a § Notas por los parámetros que se ignoran, y § Notas ya no los
nombraba. Se arregló en la sesión, en el README y en `CLAUDE.md`, sin tocar código. Dos checkers
nuevos re-verificaron MODOS-29: el primero encontró que la fortaleza chica del README era 4x5 (es
5x5) y que dos de los parámetros "que no se leen" se imprimen al arrancar; se corrigió, y el segundo
dio todo PASS. Los IDs `MODOS-NN` son los del QA manual del spec.

| ID | Criterio | Resultado | Evidencia / Gap |
|----|----------|-----------|-----------------|
| MODOS-QA-01 | Config manda | ✅ | `advanced_agent.py:46` (`AGENT_RADIUS`), `:50-51` (`AGENT_ENERGY`), `:66` (`VISION_RANGE`), `:408` (consumo), `:586` (ganancia, con tope en el máximo). `test_reglas.py:54`, `:62` y `:86` pisan los valores con otros distintos de los fijos de antes (0,37; 70 y 13; 11 y 222). Verde (MODOS-01) |
| MODOS-QA-02 | Números fijos | ✅ | `grep` en `src/` sin `self.energy -= 0.05`, `self.energy + 30`, `self.radius = 8`, `self.vision_range = 150`, `self.fitness += 10`, `penalty_max` ni `*_multiplier`; `obstacles.py:44` lee `WATER_ENERGY_LOSS`. Los `FITNESS_*` se leen en `advanced_agent.py:719-736` (MODOS-02) |
| MODOS-QA-03 | DIAG-08 | ✅ | Acumulador `cut_rewards` (`advanced_agent.py:98`): suma `TREE_CUT_REWARD` y `HUT_CUT_REWARD` (`:610`, `:618`), y `_calculate_fitness` lo suma (`:745`). `test_reglas.py:106`; falló contra el código de antes (bitácora, sesión 1) (MODOS-03) |
| MODOS-QA-04 | DIAG-09 | ✅ | No quedan `obstacles_avoided`, `obstacle_avoidance_count`, `total_obstacle_encounters`, `get_obstacle_skill` ni `obstacle_avoiders` en el código; `test_reglas.py:128-131` lo prueba. Valían 0: el fitness no cambió por sacarlos (bitácora, sesión 1) (MODOS-04) |
| MODOS-QA-05 | DIAG-10 | ✅ | `advanced_agent.py:160`: `(ángulo mod 2π) / 2π`; `test_reglas.py:134`, con muchas vueltas en los dos sentidos (MODOS-05) |
| MODOS-QA-06 | DIAG-11 | ✅ | `advanced_agent.py:748` topea en `WATER_PENALTY_MAX`; `test_reglas.py:145`. El README no dice "sin límite" y da el tope en `README.md:248` (MODOS-06) |
| MODOS-QA-07 | DIAG-13 | ✅ | La exploración extra está en el `else` del `if self.fitness > 30` (`advanced_agent.py:218`, `:300-310`), después del `return` del autónomo (`:212-214`). `test_reglas.py:155` (fitness 50 y 20) (MODOS-07) |
| MODOS-QA-08 | Ubicación (DIAG-29) | ✅ | `_ubicar_agentes` (`main.py:75`), con su criterio `_lugar_libre` (`:38`, que solo llama ella), después de crear el mundo (`:371`) y de `reset_food()` (`:548-549`); las funciones viejas no existen. En vivo, en esta sesión: un script envolvió `_ubicar_agentes` en una corrida de 5 generaciones (semilla 3), con 0 de 60 agentes en fortaleza, obstáculo, perímetro o estanque en las 5 ubicaciones, en el orden ubicar y después `reset_food` → ubicar. Su control: el centro de un obstáculo, del estanque y de cada fortaleza da adentro (MODOS-08) |
| MODOS-QA-09 | Id | ✅ | Contador de clase (`advanced_agent.py:29-39`), reiniciado al empezar `_simular` (`main.py:311`), sin azar; la pantalla final muestra `top_agent.id` (`pantalla_final.py:177`). `test_reglas.py:168`: dos corridas con la misma semilla dan ids 1 a 60 en la generación 1 (MODOS-09) |
| MODOS-QA-10 | Experimento A | ✅ | [Registrado](#experimento-modos-a), con su lectura contra el de cinco semillas; la parada de la decisión 22, evaluada en la bitácora (sesión 1: no se dispara) (MODOS-10) |
| MODOS-QA-11 | Puzzle por agente | ✅ | La puerta es pared según la etapa de cada agente (`advanced_agent.py:545`, `:549`); el golpe que la completa sube la etapa de quien golpea (`world.py:930-936`), con golpes y cooldown por agente (`obstacles.py:256-259`), y la recompensa va a su acumulador. `test_puzzle.py:68` (MODOS-11) |
| MODOS-QA-12 | Golpear | ✅ | Golpear (`hit` > 0,5) cuesta `HIT_ENERGY_COST` (`advanced_agent.py:412-414`); puerta, cofre y corte piden golpear (`:601-602`, `:638-639`, `:658-659`). `test_puzzle.py:90` y `:155` (MODOS-12) |
| MODOS-QA-13 | Reinicio por generación | ✅ | Agente nuevo en etapa 0 y sin hacha (`advanced_agent.py:75-76`), también las élites; `reset_food` cierra puertas y cofre y sortea hacha y llave roja después de regenerar el mapa (`world.py:430-443`). `test_puzzle.py:182` y `:219` (MODOS-13) |
| MODOS-QA-14 | Cofre | ✅ | Abrirlo se cuenta y la corrida sigue (`main.py:478-484`); el CSV se escribe solo al cerrar cada generación (`:511`). `test_puzzle.py:231` (MODOS-14) |
| MODOS-QA-15 | Brújula | ✅ | `_proximo_paso` por etapa (`advanced_agent.py:192-204`); con etapa 5, 0 y 1 (`:178-180`). `test_puzzle.py:165` (MODOS-15) |
| MODOS-QA-16 | Guía adaptada | ✅ | Umbrales 65 y probabilidad 0,4 (`advanced_agent.py:315-320`), apuntando a `_proximo_paso` (`:323`): puertas con etapa 1 o 3 (`:326-327`; al alinearse, 0,6 y golpear 0,9, `:338-340`), llaves y cofre con etapa 0, 2 o 4 (`:350-351`; 0,7 y golpear 0,9, `:362-364`). El checker comparó los valores contra `cc9126b`: iguales. `test_puzzle.py:263` (MODOS-16) |
| MODOS-QA-17 | Pantallas del puzzle | ✅ | Consola (`main.py:226-228`), popup (`popup.py:126-133`), panel (`stats.py:77-84`) y pantalla final (`pantalla_final.py:138-143`) cuentan agentes por paso (MODOS-17) |
| MODOS-QA-18 | Con ventana, bloque B | ✅ | Lo visual (puertas abiertas, llave y hacha en el mapa) se miró con ventana en la sesión 2; `renderer.py` y `world.py` no cambiaron desde `e8cb600`. Mismo CSV que sin ventana: vuelto a correr en esta sesión, en los dos modos (MODOS-QA-22) (MODOS-18) |
| MODOS-QA-19 | Experimento B | ✅ | [Registrado](#experimento-modos-b), con su lectura contra el A (MODOS-19) |
| MODOS-QA-20 | `--modo` | ✅ | `MODO = "guiado"` (`config.py:15`); `--modo` con la ayuda en español (`main.py:126-128`). `test_modos.py:106` (MODOS-20) |
| MODOS-QA-21 | Sin guía | ✅ | En autónomo, `decide()` devuelve la red recortada antes de toda la guía (`advanced_agent.py:212-214`); en `act()`, el reflejo y el ruido corren solo en el guiado (`:428-429`). `test_modos.py:66`, `:78` (el estado de `random` y de `np.random`, igual después de 50 ticks) y `:90` (MODOS-21) |
| MODOS-QA-22 | Reproducible por modo | ✅ | En esta sesión, semilla 7 y 2 generaciones, en los dos modos: dos corridas sin ventana, el mismo CSV; con ventana (ESC inyectado en la pantalla final, que el log muestra: LEC-004), el mismo; la generación 1, igual con y sin evolución, con su control (la 2 difiere) (MODOS-22) |
| MODOS-QA-23 | CSV final | ✅ | `COLUMNAS_CSV` en el orden de la decisión 28 (`main.py:99-105`); la ruta con el modo (`:287-288`) (MODOS-23) |
| MODOS-QA-24 | `experimento.py` por modo | ✅ | Semillas × modos × {con, sin} (`experimento.py:311-312`); `resumir_corrida` (`:54`), `resumir_grupo` (`:90`), `comparar_evolucion` (`:125`) y `comparar_modos` (`:137-144`). En esta sesión, `--semillas 1 2 --generaciones 10` (`results/experimento_20261115-120912`): 8 CSV, 8 logs y `resumen.md`; tres corridas y las cinco comparaciones K de N, recalculadas con un script que no usa `experimento.py`, coinciden (MODOS-24) |
| MODOS-QA-25 | Pantalla final | ✅ | "LA CORRIDA" con la línea de LEC-001 y `->` (`pantalla_final.py:154-159`); el cofre por agentes y la primera generación (`:161-166`). `test_reportes.py:106` (MODOS-25) |
| MODOS-QA-26 | Sueltos | ✅ | `popup.py:95` sin el 50; el README sin `logs/` ni `checkpoints/` (MODOS-26) |
| MODOS-QA-27 | Experimento de cierre | ✅ | [Registrado](#experimento-modos-cierre), con la respuesta a las tres preguntas; su tabla y sus comparaciones son, línea por línea, las de `results/experimento_20261115-112804/resumen.md`. Corrió antes del commit `05078e5`: las 8 corridas de MODOS-QA-24, hechas desde ese commit, son byte a byte sus 10 primeras generaciones en las semillas 1 y 2 (MODOS-27) |
| MODOS-QA-28 | `python -m pytest -q` | ✅ | 53 passed en 22,8 s (MODOS-28) |
| MODOS-QA-29 | Docs | ✅ | Después del arreglo de esta sesión. README: modos, flags, 11 sensores, 5 salidas, puzzle, golpear, fitness, agua y energía, cada número contra lo que usa el código (40 revisados); sin "aprendizaje puro", `logs/` ni `checkpoints/`. `CLAUDE.md`: § Notas (sin las tres diferencias; qué manda `config.py` y qué no), § Lógica de negocio crítica y el árbol. DIAG-01 a DIAG-05, DIAG-08 a DIAG-13, DIAG-28 y DIAG-29 ✅ en este archivo (MODOS-29) |

**Observaciones que no cambian el veredicto:**
- **La primera pasada de MODOS-29.** `README.md:331` decía "Golpes requeridos: 2" para el árbol:
  coincidía con el `TREE_HITS_TO_CUT` de `config.py`, pero nadie lo lee y `world.py:29` pide 3. El
  DoD pedía que cada número coincidiera "con `config.py` o con el código", y la sesión 3 lo dio por
  bueno contra `config.py` (LEC-010). `CLAUDE.md:51` decía "varios se ignoran, ver Notas", y § Notas
  ya no los nombraba. Sigue siendo cierto para tres parámetros (`TREE_HITS_TO_CUT`,
  `STATS_UPDATE_FREQUENCY` y `PARTICLE_UPDATE_FREQUENCY`); `PERIMETER_MARGIN` y `BASE_SPRITE_SIZE`
  solo se imprimen. Ninguno estaba en las decisiones 15 y 16: van a
  [mejoras futuras](../product/mejoras_futuras.md). La fortaleza chica: el README decía 4x5 (`:123` y
  `:280`), como los comentarios de `config.py:111` y de `world.py`, y los muros son de 5x5.
- **Comparación 3:** el spec la titula "autónomo contra guiado" sin decir qué lado se cuenta;
  `comparar_modos` cuenta en cuántas semillas el guiado tuvo más (`experimento.py:138`), que es
  "cuánto pone la guía", lo que la decisión 29 dice que mide. El checker la dio PARCIAL por analogía
  con las comparaciones 1 y 2.
- **Decisión 11 en el popup:** muestra cuántos agentes de la generación abrieron el cofre, no la
  primera generación de la corrida; el resumen final de la consola, la pantalla final y el resumen de
  `experimento.py` sí la dicen. No es parte del DoD ni del QA manual.
- **Cooldown compartido:** `_try_hit_door` (`advanced_agent.py:642`) mira el mismo
  `last_tree_hit_tick` (120 ticks) que el corte, que se pone al cortar y al abrir una puerta. Ya
  estaba antes del bloque B (`cc9126b`); entre golpes a una misma puerta manda `DOOR_HIT_COOLDOWN`.
- `advanced_agent.py:418-423` (si se piden los dos giros, gana el más fuerte) corre en los dos modos:
  es del cuerpo común (decisión 4), no de la guía.
- **Borde numérico del sensor 7:** con un ángulo negativo del orden de −1e-20, `%` da 2π en punto
  flotante y el sensor sale 1,0. Es improbable y el test no lo cubre.
- **Fuera de las secciones del DoD:** el README dice "Mutación: Gaussiana (30% tasa)"
  (`README.md:252`), y `genetic_algorithm.py:113-114` la sube a 50% cuando la diversidad del fitness
  baja de 0,15. Los pesos del anti-círculo se leen con `getattr` y un valor por defecto distinto del
  de `config.py` (`advanced_agent.py:732-734`): hoy no pesa, porque `config.py` los define.

---

<a id="qa-pantallas-ver-aprender"></a>
## QA /qa-spec — Pantallas para ver aprender (2026-11-15)
**Veredicto:** APROBADO
**Verificación técnica:** sintaxis ✅ (`compileall` de `main.py`, `config.py` y `src`) · tests 123/123 en
26,4 s · build N/A (Python, sin build)
**Método:** cuatro checkers independientes (Explore/haiku, solo lectura) contra las decisiones, el DoD
y el QA manual de `docs/specs/active/PANTALLAS_VER_APRENDER.md`, sin leer su bitácora: datos
(PANTALLAS-02 a 05), boletín (06 a 10), pantallas (11 a 15) y docs (18). Los checkers no ejecutaban
nada: lo que pide corridas o capturas se volvió a correr en la sesión desde `f62a7f0`, con el árbol
limpio: las 4 corridas de referencia, tres con ventana y eventos inyectados (LEC-004), una medición
del costo del mapa de calor y del récord dentro de 4 corridas reales, y el control del azar. Cada
`archivo:línea` de la tabla se imprimió antes de copiarlo (LEC-006). Los checkers dieron PARCIAL en
03, 04, 05, 06, 08 y 15: en cada caso faltaba una corrida o una captura, que se hizo en la sesión, o
era un texto que el spec no fijaba o un desvío anotado (ver las observaciones). Los IDs
`PANTALLAS-NN` son los del QA manual del spec.

| ID | Criterio | Resultado | Evidencia / Gap |
|----|----------|-----------|-----------------|
| PANTALLAS-QA-01 | La simulación no cambia | ✅ | Las 4 corridas de referencia (semilla 7, 3 generaciones, guiado y autónomo, con evolución y sin ella) dan los 4 SHA-256 de la bitácora del spec. Con ventana, semilla 7 y 2 generaciones en los dos modos, y semilla 1 y 5 generaciones en el guiado: el mismo CSV que sin ventana (`cmp`) (PANTALLAS-01) |
| PANTALLAS-QA-02 | Sin azar nuevo | ✅ | `test_registro.py:171` compara el estado de `random` y de `np.random` antes y después de contar, mirar hitos, cerrar generaciones y armar el boletín: verde. Su control, vuelto a correr en esta sesión (un plugin de pytest del scratchpad agrega un `random.random()` al conteo): falla. Ningún módulo nuevo llama a `random` ni a `np.random` (PANTALLAS-02) |
| PANTALLAS-QA-03 | Mapa de calor | ✅ | Celda `int(x) // 16` e `int(y) // 16`, recortada a la grilla, solo los vivos (`registro.py:43-49`); después de `world.update()` y `tick += 1`, dentro del `if not paused` (`main.py:465-468`); valor por los ticks de su generación (`registro.py:94-97`); grillas de la generación 1 y de la última (`registro.py:88-92`); `HEATMAP_CELL_SIZE = 16` (`config.py:60`). Tests: `test_registro.py:55` (bordes), `:74` (solo vivos), `:81` (normalización) y `:95` (gen 1, última y arranque en cero). Costo, medido en esta sesión dentro de 4 corridas reales (semillas 7 y 1, los dos modos): de 28 a 36 µs por tick contra ticks de 4,9 a 7,1 ms, de 0,41 a 0,62 % (PANTALLAS-03) |
| PANTALLAS-QA-04 | Hitos | ✅ | Se miran en cada tick, después de que actúan los agentes (`main.py:447-451`); solo la primera vez, con generación, tick e id, en el orden del puzzle (`registro.py:51-64`); la línea de consola (`boletin.py:93`), con ventana y sin ella. Tests: `test_registro.py:116` y `:127`, y `test_humo.py:142` (el log contra el CSV, sin ventana). En esta sesión, en 7 logs (4 sin ventana y 3 con ventana), cada línea de hito coincide con la primera generación del CSV con esa columna `agentes_*` > 0 (PANTALLAS-04) |
| PANTALLAS-QA-05 | Mejor agente | ✅ | El récord cambia solo si se lo supera (`registro.py:76-77`, con `>`); `test_registro.py:138` (el empate no lo cambia). En esta sesión, en 4 corridas (semillas 7 y 1, los dos modos), su fitness redondeado a 4 decimales es el máximo de `fitness_max` del CSV; en las dos del autónomo el récord es de una generación anterior a la última (53,3098 contra 53,0123; 58,6046 contra 51,7472), así que el control "el mejor de la última" daría distinto. Sale en el log sin ventana ("Mejor agente de la corrida: #168 · generación 3") (PANTALLAS-05) |
| PANTALLAS-QA-06 | Los cuatro números | ✅ | K = mín(5, G − 1), sin la generación 1 (`boletin.py:104-108`); % para fitness y edad, × para manzanas y recorrido, "—" si la generación 1 vale 0, "una sola generación" con G = 1; la nota "se alargan" solo si es verdad (desvío confirmado por Fer en la sesión 1). Tests: `test_boletin.py:101` (K = 5) y los de K = 2, K = 1 y G = 1. Con G = 2, la nota dice "gen 1 → gen 2" (`boletin.py:110`): ver observaciones (PANTALLAS-06) |
| PANTALLAS-QA-07 | Embudo y cofre | ✅ | Embudo de la última generación con la primera vez de cada paso; una sola frase del cofre (`boletin.py:166`); "murieron todos" solo con `vivos` = 0 (`boletin.py:176-177`). Tests desde `test_boletin.py:196`. En los 7 logs de esta sesión la frase del cofre sale una vez y "murieron todos" no sale (ninguna última generación terminó con `vivos` = 0); en la captura de la pantalla final, la frase sale una vez (PANTALLAS-07) |
| PANTALLAS-QA-08 | Consola sin ventana | ✅ | `imprimir_resumen_final(registro)` va antes del `return` sin ventana (`pantalla_final.py:68-70`). En los logs sin ventana de esta sesión: encabezado con "0,8 min simulados" (3 × 960 ticks), los cuatro números con sus notas, el embudo, el mejor agente, la cobertura de la generación 1 y de la última, y la frase del cofre una vez; "últimas 3" no está en el código. `test_humo.py:126` (DIAG-15) (PANTALLAS-08) |
| PANTALLAS-QA-09 | Escala automática | ✅ | `escala` (`boletin.py:70`), con la tolerancia de la trampa de coma flotante del spec; los seis ejemplos de la decisión 10 en `test_boletin.py:76`, más todo 0, series que comparten eje y negativos; el formato de la decisión 8, con sus tests. Ningún gráfico usa la escala fija de 0 a 100. El control (la escala del popup), en la bitácora de la sesión 1 (PANTALLAS-09) |
| PANTALLAS-QA-10 | Fuentes | ✅ | `assets/fonts/`: Pixelify Sans Bold e Inter Regular, SemiBold y Bold, un `OFL.txt` por familia y `LEEME.md`. `fuentes.verificar()` (`fuentes.py:26`) corta con el nombre del archivo, antes de abrir la ventana (`main.py:302`). `test_fuentes.py:121` (archivos), `:139` (el control: la fuente de pygame no tiene la `→`) y los que recorren cada carácter de los textos de pantalla en su fuente. La `→` se ve en la captura de la pantalla final (PANTALLAS-10) |
| PANTALLAS-QA-11 | Sin popup | ✅ | `grep` no encuentra `popup`, `SummaryPopup`, `_datos_del_popup`, `MOUSEBUTTONDOWN` ni los `get_*_skill` en `main.py`, `src/`, `tests/` ni `experimento.py`; `src/ui/popup.py` no existe. Las 3 corridas con ventana de esta sesión llegaron al final con 0 clics. DIAG-32 ✅ (PANTALLAS-11) |
| PANTALLAS-QA-12 | Panel | ✅ | La columna entera (`main.py:349`: x 960, 240×800); datos con "N de M" (`stats.py:51-52`), gráficos de fitness y manzanas con la escala automática, puzzle, "Se dibuja al terminar la generación 1" (`stats.py:29`) y teclas (`stats.py:32`). Captura (semilla 1, generación 5): "5 de 5", ejes de 0 a 80 y de 0 a 0,8, el último valor de cada serie rotulado ("58,3" y "24,7"), G1 y G4, "Gen 4: 2 agentes con llave roja" (PANTALLAS-12) |
| PANTALLAS-QA-13 | Aviso de fin de generación | ✅ | 2,5 s y 440 px (`avisos.py:16` y `:19`); después de la última generación no hay: el `return` de `main.py:502` va antes del aviso. `test_pantallas.py:129` (a los 2,4 s está, a los 2,6 s no) y `:203` (una corrida con ventana en el driver dummy). Captura: "Generación 2 terminada · Fitness promedio 24,5 +2,6 · Manzanas por agente 0,75 +0,12", con las diferencias en verde y la barra por la mitad (PANTALLAS-13) |
| PANTALLAS-QA-14 | Aviso de hito | ✅ | 4 s y no más de 3 (`avisos.py:17-18`), con el reloj como parámetro; los cinco títulos (`boletin.py:18-19`) y subtítulos (`test_pantallas.py:165`). `test_pantallas.py:141` (4 s, apilados en orden, tope de 3). Captura: "¡Primera llave roja!" en dorado, con el sprite de la llave, y "Un agente la agarró en la generación 2" (PANTALLAS-14) |
| PANTALLAS-QA-15 | Pantalla final | ✅ | `dibujar_boletin` en `pantalla_final.py`: encabezado, cuatro números, gráficos con las marcas, mapas con la raíz cuadrada (`:124`) y el contorno de las fortalezas (`:128`), embudo, mejor agente y pie; se cierra con ESC o ENTER (`:91`). `textos_del_cuadro`, `_dibujar_cuadro`, `_grafico_de_fitness` y `_renglones_de_clustering` no existen. Captura (semilla 1, 5 generaciones): todo lo de la decisión 14, la marca "1ª llave roja · gen 2", el cofre una vez, el mejor agente #285 con fitness 69,7 (el máximo de `fitness_max`), sin MOVIMIENTO ni CLUSTERING (PANTALLAS-15) |
| PANTALLAS-QA-16 | Ventana con eventos inyectados | ✅ | `ventana.py` del scratchpad (envuelve `mostrar_pantalla_final`, `pygame.event.get` y `pygame.display.flip`; `TARGET_FPS` = 100.000): 3 corridas, código 0, un solo ESC inyectado, recién después de capturar la pantalla final, y 0 clics; el log de cada una tiene la línea del hito y el boletín. 34, 33 y 88 s (PANTALLAS-16) |
| PANTALLAS-QA-17 | Tests | ✅ | 123 passed en 26,4 s. Cada test nuevo, con su control en la bitácora del spec: 9 del bloque A y 7 del B; el del azar, vuelto a correr en esta sesión (PANTALLAS-17) |
| PANTALLAS-QA-18 | Docs | ✅ | README: el árbol de `src/ui/` es la carpeta, sin el popup (`README.md:89-94`); el panel (`:177`), la pantalla final (`:181`) y la licencia de las fuentes (`:663-665`). `CLAUDE.md:71`, sin el popup. DIAG-32 ✅ (`AnalisisQA.md:153`) (PANTALLAS-18) |

**Observaciones que no cambian el veredicto:**
- **Con 2 generaciones, la nota de los cuatro números dice "gen 1 → gen 2"** (`boletin.py:110`), y no
  "gen 1 → promedio de las últimas 1", como da el texto literal de la decisión 14 b. Dice lo mismo. La
  sesión 1 lo anotó entre los textos que el spec no fijaba, pero la decisión sí lo fija: es un desvío
  del texto. Fer lo confirmó el 2026-11-15 y queda así (LEC-014).
- **El fondo del aviso de fin de generación tiene alfa 230 de 255** (`avisos.py:27`, ~90 % opaco): es
  semitransparente, como pide la decisión 11, pero el mundo apenas se ve detrás.
- **Con ventana, después del boletín sale el "REPORTE COMPLETO DE APRENDIZAJE"** de
  `create_learning_report` (`pantalla_final.py:72`); sin ventana no sale. Era igual antes del spec
  (`4212fad`), y el spec no lo toca.
- **El costo del mapa de calor da más que en la sesión 1** (0,41 a 0,62 % contra 0,27 %): la sesión 1
  lo midió con `timeit` fuera de la corrida, y esta lo mide adentro, con el envoltorio incluido. Las
  dos quedan por debajo del 1 %.
- **`test_humo.py` corre sin ventana:** la coincidencia de las líneas de hito con el CSV con ventana
  no tiene test; se verificó en las corridas de esta sesión.
- En `src/ui/__pycache__/` queda un `popup.cpython-311.pyc` viejo, fuera de git: Python no lo importa
  sin su `.py`.

---

<a id="experimento-puzzle-a"></a>

## Que el puzzle se pueda aprender — experimento A, la recompensa por acercarse (2026-11-15, PUZZLE-12)

**Qué cambió** (bloque A del [spec](../specs/done/PUZZLE_APRENDIBLE.md)): con `--acercarse`, el
fitness suma `FITNESS_ACERCARSE` (10) × (pasos que dio + avance en el paso actual). El avance va de 0 a
1: lo más cerca que llegó al objetivo de la brújula desde que empezó el paso, y en las puertas, mitad
eso y mitad los golpes que contaron. Vale para los dos modos; el experimento es del autónomo.

**Antes de correr, los controles** (detalle en la bitácora del spec): apagado, las 8 corridas del
autónomo y del guiado, semillas 1 y 2, con evolución y sin ella, 10 generaciones, son byte a byte las
del [experimento de cierre](#experimento-modos-cierre) sin la columna `acercarse` (PUZZLE-07);
prendido, la misma semilla da el mismo CSV, con ventana y sin ella (PUZZLE-09).

**Cómo se corrió:** 10 corridas, 11 a la vez, en 12 núcleos: 451 s. Carpeta
`results/experimento_20261115-200451`.

`python experimento.py --semillas 1 2 3 4 5 --generaciones 30 --modos autonomo --acercarse`

**Ayudas prendidas:** recompensa por acercarse.

**Por grupo** (promedio ± desvío muestral entre semillas):

| Modo | Evolución | Corridas | Fitness prom., gens 1-5 | Fitness prom., últimas 5 | Diferencia | Manzanas por agente, gens 1-5 | Manzanas por agente, últimas 5 | Diferencia | Edad prom. (ticks), últimas 5 | Agentes con llave roja, últimas 5 | Etapa máxima (0-5) | Cofre abierto |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| autonomo | Con evolución | 5 | 19.05 ± 0.73 | 34.50 ± 1.98 | 15.45 ± 1.36 | 0.30 ± 0.07 | 0.88 ± 0.15 | 0.58 ± 0.15 | 919 ± 103 | 3.52 ± 1.00 | 1.4 ± 0.5 | 0 de 5 |
| autonomo | Sin evolución | 5 | 17.05 ± 0.44 | 17.29 ± 0.90 | 0.24 ± 0.77 | 0.21 ± 0.05 | 0.20 ± 0.07 | -0.00 ± 0.04 | 884 ± 9 | 0.72 ± 0.36 | 1.2 ± 0.4 | 0 de 5 |

**Comparaciones pareadas por semilla** (un empate no cuenta como más):

- **Autónomo, con evolución contra sin:** la evolución subió más en fitness en 5 de 5 semillas, en manzanas por agente en 5 de 5, y tuvo más agentes con llave roja en las últimas 5 en 5 de 5, más con la puerta de madera abierta en 1 de 5 y más llave roja por 1.000 px en 2 de 5.
- **Criterio del ítem 5 (puerta de madera):** con evolución, al menos 1 agente por generación con la puerta de madera abierta en las últimas 5 y más que la línea base, en 0 de 5 semillas; secundario, más llave roja por 1.000 px que la línea base, en 2 de 5. Cada uno pide 4 de 5. **El autónomo aprende a pasar la puerta de madera: no.** Secundario: no.

**Por corrida:**

| Semilla | Modo | Evolución | Generaciones | Fitness prom., gens 1-5 | Fitness prom., últimas 5 | Diferencia | Manzanas por agente, gens 1-5 | Manzanas por agente, últimas 5 | Diferencia | Edad prom., últimas 5 | Agentes con llave roja, últimas 5 | Puerta de madera, últimas 5 | Llave roja por 1.000 px | Etapa máxima | Cofre en la gen. |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | autonomo | Con evolución | 30 | 18.80 | 34.72 | 15.93 | 0.26 | 0.97 | 0.71 | 778 | 3.20 | 0.20 | 3.18 | 2 | — |
| 1 | autonomo | Sin evolución | 30 | 17.23 | 17.86 | 0.62 | 0.22 | 0.26 | 0.04 | 883 | 0.60 | 0.00 | 2.82 | 1 | — |
| 2 | autonomo | Con evolución | 30 | 18.44 | 32.74 | 14.31 | 0.27 | 0.79 | 0.52 | 963 | 2.00 | 0.00 | 2.14 | 1 | — |
| 2 | autonomo | Sin evolución | 30 | 16.64 | 15.68 | -0.96 | 0.16 | 0.10 | -0.06 | 886 | 0.40 | 0.00 | 2.73 | 1 | — |
| 3 | autonomo | Con evolución | 30 | 18.35 | 32.58 | 14.23 | 0.25 | 0.68 | 0.43 | 842 | 3.60 | 0.00 | 3.09 | 1 | — |
| 3 | autonomo | Sin evolución | 30 | 17.43 | 17.66 | 0.23 | 0.19 | 0.18 | -0.02 | 891 | 1.20 | 0.00 | 5.82 | 1 | — |
| 4 | autonomo | Con evolución | 30 | 19.74 | 35.01 | 15.27 | 0.41 | 0.89 | 0.48 | 1010 | 4.40 | 0.00 | 3.19 | 1 | — |
| 4 | autonomo | Sin evolución | 30 | 17.42 | 17.60 | 0.18 | 0.29 | 0.27 | -0.02 | 890 | 0.40 | 0.00 | 1.97 | 1 | — |
| 5 | autonomo | Con evolución | 30 | 19.91 | 37.43 | 17.52 | 0.29 | 1.07 | 0.78 | 1000 | 4.40 | 0.00 | 2.89 | 2 | — |
| 5 | autonomo | Sin evolución | 30 | 16.50 | 17.64 | 1.14 | 0.17 | 0.21 | 0.04 | 868 | 1.00 | 0.00 | 5.63 | 2 | — |

**Lectura, contra el experimento de cierre** (mismas semillas y generaciones, sin la ayuda). El
fitness no se compara entre los dos: este tiene un término más.

1. **Criterio de la decisión 13: no.** Con evolución, la puerta de madera de las últimas 5 vale 0 en
   cuatro semillas y 0,2 en la semilla 1 (un agente, en la generación 26): 0 de 5 semillas llegan a 1
   por generación. En el cierre, también 0 de 5. Sin contar la generación 1, que es la misma con
   evolución y sin ella y en la semilla 5 tiene un agente con la puerta abierta en los dos
   experimentos, es la única vez que se abrió en las 145 generaciones evolucionadas; en el cierre,
   ninguna.
2. **Secundario, usar la brújula: no.** Llave roja por 1.000 px con evolución: 2,90 contra 2,87 en el
   cierre, y más que la línea base en 2 de 5 semillas (en el cierre, 1 de 5). Hay algunos agentes más
   con llave roja en las últimas 5 (3,52 contra 3,16), pero también caminan más (1.201 contra 1.087 px
   por agente): por distancia recorrida la encuentran igual que antes.
3. **Parada de la decisión 14: no salta.** Las manzanas por agente con evolución en las últimas 5 van
   de 0,68 a 1,07 (promedio 0,88; en el cierre, 0,83): ninguna semilla por debajo de 0,42. La
   recompensa no le gana a la comida.

**Además:**
- **La línea base es la del cierre:** en las 5 semillas y las 30 generaciones, el CSV sin evolución es
  igual al del cierre salvo `fitness_*` y `acercarse` (PUZZLE-08, a escala). En cerebros al azar, el
  término suma entre 0,60 y 0,71 al fitness promedio de cada generación, cuyo desvío entre agentes es
  de ~11: avanzan poco hacia su paso. La generación 1 con evolución también es la del cierre, salvo el
  fitness, en 5 de 5.
- **En dos semillas viven bastante menos:** edad promedio de las últimas 5, 778 contra 1.045 ticks en
  la semilla 1 y 842 contra 998 en la 3; en las otras tres, parecida. En el grupo, 919 contra 990.
- **La población converge igual:** diversidad en la generación 30 entre 0,059 y 0,087 (cierre: 0,060 a
  0,103).

**En corto:** la recompensa por acercarse sola no hace que el autónomo pase la puerta de madera (0 de
5, igual que sin ella), ni que encuentre la llave roja por la brújula en lugar de por caminar. Tampoco
le quita comida. Siguen el experimento B (el currículo: nacer con la llave roja) y el C (las dos
juntas).

---

<a id="experimento-puzzle-b"></a>

## Que el puzzle se pueda aprender — experimento B, el currículo (2026-11-15, PUZZLE-16)

**Qué cambió** (bloque B del [spec](../specs/done/PUZZLE_APRENDIBLE.md)): con `--curriculo`, las
generaciones 1 a 15 (`CURRICULO_HASTA_GENERACION`) nacen con la llave roja, élites incluidas y sin su
premio; desde la 16, sin ella. El mapa no cambia: la brújula apunta a la puerta de madera, que es pared
para cada agente hasta que la abre. Sin la recompensa por acercarse. En las generaciones 1 a 15,
`agentes_llave_roja` vale 60: es la llave dada, y `etapa_inicial` vale 1.

**Antes de correr, los controles** (detalle en la bitácora del spec): apagados los dos switches, las 8
corridas del autónomo y del guiado, semillas 1 y 2, con evolución y sin ella, 10 generaciones, son
byte a byte las del [experimento de cierre](#experimento-modos-cierre) sin `acercarse` ni
`etapa_inicial` (PUZZLE-07), y con `--acercarse` sola, semillas 1 y 2, las 10 primeras generaciones
del [experimento A](#experimento-puzzle-a) sin `etapa_inicial`. Con `--curriculo`, la misma semilla da
el mismo CSV, con ventana y sin ella (PUZZLE-09).

**Cómo se corrió:** 10 corridas, 11 a la vez, en 12 núcleos: 429 s la más lenta. Carpeta
`results/experimento_20261115-205826`.

`python experimento.py --semillas 1 2 3 4 5 --generaciones 30 --modos autonomo --curriculo`

**Ayudas prendidas:** currículo.

**Por grupo** (promedio ± desvío muestral entre semillas):

| Modo | Evolución | Corridas | Fitness prom., gens 1-5 | Fitness prom., últimas 5 | Diferencia | Manzanas por agente, gens 1-5 | Manzanas por agente, últimas 5 | Diferencia | Edad prom. (ticks), últimas 5 | Agentes con llave roja, últimas 5 | Etapa máxima (0-5) | Cofre abierto |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| autonomo | Con evolución | 5 | 17.86 ± 0.90 | 31.00 ± 1.90 | 13.15 ± 1.76 | 0.30 ± 0.05 | 0.77 ± 0.17 | 0.47 ± 0.19 | 954 ± 60 | 2.88 ± 1.28 | 2.2 ± 0.4 | 0 de 5 |
| autonomo | Sin evolución | 5 | 16.46 ± 0.98 | 16.58 ± 0.87 | 0.11 ± 0.98 | 0.23 ± 0.06 | 0.20 ± 0.07 | -0.02 ± 0.05 | 884 ± 9 | 0.72 ± 0.36 | 2.0 ± 0.7 | 0 de 5 |

**Comparaciones pareadas por semilla** (un empate no cuenta como más):

- **Autónomo, con evolución contra sin:** la evolución subió más en fitness en 5 de 5 semillas, en manzanas por agente en 5 de 5, y tuvo más agentes con llave roja en las últimas 5 en 5 de 5, más con la puerta de madera abierta en 0 de 5 y más llave roja por 1.000 px en 1 de 5.
- **Criterio del ítem 5 (puerta de madera):** con evolución, al menos 1 agente por generación con la puerta de madera abierta en las últimas 5 y más que la línea base, en 0 de 5 semillas; secundario, más llave roja por 1.000 px que la línea base, en 1 de 5. Cada uno pide 4 de 5. **El autónomo aprende a pasar la puerta de madera: no.** Secundario: no.

**Por corrida:**

| Semilla | Modo | Evolución | Generaciones | Fitness prom., gens 1-5 | Fitness prom., últimas 5 | Diferencia | Manzanas por agente, gens 1-5 | Manzanas por agente, últimas 5 | Diferencia | Edad prom., últimas 5 | Agentes con llave roja, últimas 5 | Puerta de madera, últimas 5 | Llave roja por 1.000 px | Etapa máxima | Cofre en la gen. |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | autonomo | Con evolución | 30 | 17.59 | 28.99 | 11.40 | 0.33 | 0.59 | 0.27 | 942 | 1.80 | 0.00 | 2.46 | 2 | — |
| 1 | autonomo | Sin evolución | 30 | 17.35 | 17.15 | -0.21 | 0.24 | 0.26 | 0.02 | 883 | 0.60 | 0.00 | 2.82 | 3 | — |
| 2 | autonomo | Con evolución | 30 | 16.65 | 30.83 | 14.18 | 0.22 | 0.79 | 0.57 | 988 | 1.40 | 0.00 | 1.47 | 2 | — |
| 2 | autonomo | Sin evolución | 30 | 15.76 | 15.03 | -0.73 | 0.18 | 0.10 | -0.08 | 886 | 0.40 | 0.00 | 2.73 | 2 | — |
| 3 | autonomo | Con evolución | 30 | 17.68 | 29.90 | 12.23 | 0.32 | 0.60 | 0.28 | 854 | 4.40 | 0.00 | 3.76 | 2 | — |
| 3 | autonomo | Sin evolución | 30 | 17.35 | 16.88 | -0.47 | 0.24 | 0.18 | -0.07 | 891 | 1.20 | 0.00 | 5.82 | 2 | — |
| 4 | autonomo | Con evolución | 30 | 19.07 | 31.29 | 12.22 | 0.36 | 0.90 | 0.54 | 996 | 3.00 | 0.00 | 2.14 | 2 | — |
| 4 | autonomo | Sin evolución | 30 | 16.70 | 16.92 | 0.22 | 0.31 | 0.27 | -0.04 | 890 | 0.40 | 0.00 | 1.97 | 1 | — |
| 5 | autonomo | Con evolución | 30 | 18.30 | 34.01 | 15.70 | 0.28 | 0.98 | 0.70 | 988 | 3.80 | 0.00 | 2.46 | 3 | — |
| 5 | autonomo | Sin evolución | 30 | 15.15 | 16.91 | 1.76 | 0.17 | 0.21 | 0.04 | 868 | 1.00 | 0.00 | 5.63 | 2 | — |


**Lectura, contra el experimento de cierre y el A** (mismas semillas y generaciones). El fitness no se
compara entre experimentos; las manzanas y las columnas `agentes_*` de las últimas 5, sí.

1. **Criterio de la decisión 13: no.** La puerta de madera vale 0 en las últimas 5 de las 5 semillas,
   con evolución y sin ella: 0 de 5, como en el cierre y en el A. Después del corte (generaciones 16 a
   30) se abrió una sola vez en las 75 generaciones evolucionadas (semilla 5, generación 22).
2. **Con la llave dada, la evolución tampoco aprende a abrir la puerta.** En las 15 generaciones del
   currículo, con los 60 agentes de cada generación con la llave, la puerta se abrió 8 veces en las 5
   semillas con evolución y 9 sin ella; en las generaciones 11 a 15, 0,16 agentes por generación en
   promedio en las dos. Con la llave en la mano, llegar a la puerta y golpearla dos veces no sale más
   seguido que con cerebros al azar.
3. **Secundario, usar la brújula: no.** Llave roja por 1.000 px con evolución en las últimas 5: 2,46
   (cierre 2,87, A 2,90); más que la línea base en 1 de 5 semillas.
4. **La línea base de las generaciones 16 a 30 es la del cierre:** byte a byte, salvo `etapa_inicial`,
   en las 5 semillas. El currículo cambia solo las generaciones en que se da la llave, y las últimas 5
   se comparan contra lo mismo que en el cierre y en el A.

**Además:** manzanas por agente con evolución en las últimas 5, 0,77 (cierre 0,83), de 0,59 a 0,98 por
semilla; edad promedio 954 ticks (cierre 990); diversidad en la generación 30 entre 0,070 y 0,084. La
etapa máxima (2 o 3) sale de las generaciones del currículo, que cuentan la llave dada: con ella, alguno
abrió la puerta, y en dos corridas uno agarró la llave dorada.

---

<a id="experimento-puzzle-c"></a>

## Que el puzzle se pueda aprender — experimento C, las dos ayudas (2026-11-15, PUZZLE-16)

**Qué cambió:** `--acercarse --curriculo`. Las generaciones 1 a 15 nacen con la llave roja, y la
recompensa por acercarse mide desde el primer tick el camino a la puerta de madera y los golpes que
contaron; la llave dada no cuenta como paso (decisión 10), así que el término arranca en 0.

**Cómo se corrió:** 10 corridas, 11 a la vez, en 12 núcleos: 396 s la más lenta. Carpeta
`results/experimento_20261115-210549`.

`python experimento.py --semillas 1 2 3 4 5 --generaciones 30 --modos autonomo --acercarse --curriculo`

**Ayudas prendidas:** recompensa por acercarse y currículo.

**Por grupo** (promedio ± desvío muestral entre semillas):

| Modo | Evolución | Corridas | Fitness prom., gens 1-5 | Fitness prom., últimas 5 | Diferencia | Manzanas por agente, gens 1-5 | Manzanas por agente, últimas 5 | Diferencia | Edad prom. (ticks), últimas 5 | Agentes con llave roja, últimas 5 | Etapa máxima (0-5) | Cofre abierto |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| autonomo | Con evolución | 5 | 18.87 ± 0.50 | 32.88 ± 3.41 | 14.01 ± 3.14 | 0.30 ± 0.05 | 0.72 ± 0.21 | 0.42 ± 0.19 | 951 ± 89 | 3.52 ± 1.99 | 1.8 ± 0.4 | 0 de 5 |
| autonomo | Sin evolución | 5 | 16.69 ± 0.97 | 17.29 ± 0.90 | 0.60 ± 1.01 | 0.23 ± 0.06 | 0.20 ± 0.07 | -0.02 ± 0.05 | 884 ± 9 | 0.72 ± 0.36 | 2.0 ± 0.7 | 0 de 5 |

**Comparaciones pareadas por semilla** (un empate no cuenta como más):

- **Autónomo, con evolución contra sin:** la evolución subió más en fitness en 5 de 5 semillas, en manzanas por agente en 5 de 5, y tuvo más agentes con llave roja en las últimas 5 en 5 de 5, más con la puerta de madera abierta en 0 de 5 y más llave roja por 1.000 px en 1 de 5.
- **Criterio del ítem 5 (puerta de madera):** con evolución, al menos 1 agente por generación con la puerta de madera abierta en las últimas 5 y más que la línea base, en 0 de 5 semillas; secundario, más llave roja por 1.000 px que la línea base, en 1 de 5. Cada uno pide 4 de 5. **El autónomo aprende a pasar la puerta de madera: no.** Secundario: no.

**Por corrida:**

| Semilla | Modo | Evolución | Generaciones | Fitness prom., gens 1-5 | Fitness prom., últimas 5 | Diferencia | Manzanas por agente, gens 1-5 | Manzanas por agente, últimas 5 | Diferencia | Edad prom., últimas 5 | Agentes con llave roja, últimas 5 | Puerta de madera, últimas 5 | Llave roja por 1.000 px | Etapa máxima | Cofre en la gen. |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | autonomo | Con evolución | 30 | 18.74 | 28.12 | 9.38 | 0.27 | 0.37 | 0.10 | 954 | 0.80 | 0.00 | 1.70 | 2 | — |
| 1 | autonomo | Sin evolución | 30 | 17.57 | 17.86 | 0.29 | 0.24 | 0.26 | 0.02 | 883 | 0.60 | 0.00 | 2.82 | 3 | — |
| 2 | autonomo | Con evolución | 30 | 19.24 | 33.31 | 14.07 | 0.37 | 0.79 | 0.42 | 1018 | 3.20 | 0.00 | 2.36 | 1 | — |
| 2 | autonomo | Sin evolución | 30 | 16.04 | 15.68 | -0.36 | 0.18 | 0.10 | -0.08 | 886 | 0.40 | 0.00 | 2.73 | 2 | — |
| 3 | autonomo | Con evolución | 30 | 19.26 | 37.00 | 17.74 | 0.28 | 0.89 | 0.61 | 1029 | 6.40 | 0.00 | 4.51 | 2 | — |
| 3 | autonomo | Sin evolución | 30 | 17.60 | 17.66 | 0.07 | 0.24 | 0.18 | -0.07 | 891 | 1.20 | 0.00 | 5.82 | 2 | — |
| 4 | autonomo | Con evolución | 30 | 19.04 | 34.82 | 15.78 | 0.34 | 0.84 | 0.49 | 949 | 3.60 | 0.00 | 3.16 | 2 | — |
| 4 | autonomo | Sin evolución | 30 | 16.88 | 17.60 | 0.72 | 0.31 | 0.27 | -0.04 | 890 | 0.40 | 0.00 | 1.97 | 1 | — |
| 5 | autonomo | Con evolución | 30 | 18.07 | 31.17 | 13.10 | 0.24 | 0.72 | 0.48 | 806 | 3.60 | 0.00 | 3.03 | 2 | — |
| 5 | autonomo | Sin evolución | 30 | 15.38 | 17.64 | 2.26 | 0.17 | 0.21 | 0.04 | 868 | 1.00 | 0.00 | 5.63 | 2 | — |


**Lectura, contra el cierre, el A y el B:**

1. **Criterio de la decisión 13: no.** La puerta de madera vale 0 en las últimas 5 de las 5 semillas: 0
   de 5. Después del corte no se abrió ninguna vez en las 75 generaciones evolucionadas.
2. **Con la llave dada y la recompensa hacia la puerta, tampoco aprenden a abrirla.** En las 15
   generaciones del currículo, la puerta se abrió 6 veces en las 5 semillas con evolución y 9 sin ella.
3. **Secundario: no.** Llave roja por 1.000 px con evolución: 2,95 (cierre 2,87); más que la línea base
   en 1 de 5.
4. **La semilla 1 come y camina menos:** 0,37 manzanas por agente en las últimas 5, debajo del 0,42 de
   la parada de la decisión 14 (que se evaluaba después del A; acá sería 1 semilla de 5, no 3), con 472
   px de recorrido (cierre 1.257) y 0,8 agentes con llave roja. En el grupo, 0,72 manzanas (cierre 0,83).
5. **La línea base es la del B:** en las 5 semillas y las 30 generaciones, el CSV sin evolución es igual
   al del B salvo `fitness_*` y `acercarse` (PUZZLE-08, con el currículo).

<a id="puzzle-respuesta-item-5"></a>

### La respuesta al ítem 5, con los tres experimentos

Autónomo, semillas 1 a 5, 30 generaciones; con evolución, promedio entre semillas de las últimas 5
generaciones, salvo la última columna.

| | Puerta de madera | Criterio (4 de 5) | Llave roja | Llave roja por 1.000 px | Manzanas por agente | Puertas abiertas en las gens 1-15, con / sin evolución |
|---|---|---|---|---|---|---|
| Cierre, sin ayuda | 0 | 0 de 5 | 3,16 | 2,87 | 0,83 | 1 / 1 (sin llave; la generación 1 de la semilla 5, la misma en los dos) |
| A, acercarse | 0,04 | 0 de 5 | 3,52 | 2,90 | 0,88 | 1 / 1 (sin llave; la misma generación 1 de la semilla 5) |
| B, currículo | 0 | 0 de 5 | 2,88 | 2,46 | 0,77 | 8 / 9 |
| C, las dos | 0 | 0 de 5 | 3,52 | 2,95 | 0,72 | 6 / 9 |

- **Ninguna de las dos ayudas, ni las dos juntas, hace que el autónomo aprenda a pasar la puerta de
  madera:** 0 de 5 en A, B y C, como sin ayuda. Tampoco encuentra la llave roja por la brújula en lugar
  de por caminar: la llave roja por 1.000 px queda entre 2,46 y 2,95 con evolución, contra 2,87 sin
  ayuda, y supera a la línea base en 1 o 2 semillas de 5.
- **El cuello no es solo encontrar la llave.** Con la llave dada a los 60 agentes durante 15
  generaciones, la evolución abre la puerta lo mismo que cerebros al azar: 14 veces entre B y C, contra
  18 de sus líneas base. Por qué no se midió. Dos candidatos, de la medición del § Problema del spec: la
  puerta pide llegar a menos de 25 px de su centro y golpear dos veces con espera entre golpes, y la
  evolución deja de golpear porque golpear cuesta energía.
- **La evolución sigue aprendiendo a comer y a caminar:** en los tres, sube más que su línea base en
  fitness y en manzanas por agente en 5 de 5 semillas.

**En corto:** el ítem 5 se cierra con un resultado negativo. Ni la recompensa por acercarse ni el
currículo de nacer con la llave hacen que el autónomo aprenda la puerta de madera; con la llave dada,
la evolución la abre tanto como el azar. Lo que sigue es una decisión de Fer (en
[mejoras futuras](../product/mejoras_futuras.md), la medición que diría dónde se traba).

**Nota (2026-11-20), sin reabrir el spec:** con más generaciones, sí. La condición de las
[fortalezas móviles](#fortalezas-moviles) (deslizar, las móviles, acercarse 40 sin lo que paga caminar,
cruce 0,2), corrida 150 generaciones con el currículo hasta el final, pasa este criterio en 5 de 5
semillas: 10,3 agentes por generación con la puerta de madera abierta en las gens 146-150, contra 0,04
de su línea base, y en una semilla llegan al cofre ([corridas largas](#corridas-largas)). Es la primera
condición que lo pasa. Con la llave roja dada al nacer en las 150 generaciones: si la encuentran solos
no se midió.

---

<a id="qa-puzzle-aprendible"></a>
## QA /qa-spec — Que el puzzle se pueda aprender (2026-11-15)
**Veredicto:** APROBADO (la primera pasada dio PARCIAL en PUZZLE-16 por dos celdas de la tabla de la
respuesta al ítem 5; se corrigieron en la sesión y se re-verificaron)
**Verificación técnica:** sintaxis ✅ (`compileall` de `main.py`, `config.py`, `src`, `experimento.py`
y `tests`) · tests 155/155 en 35,2 s · build N/A (Python, sin build)
**Método:** cuatro checkers independientes (Explore/haiku, solo lectura) contra las decisiones, el DoD
y el QA manual de `docs/specs/active/PUZZLE_APRENDIBLE.md`, sin leer su bitácora (salvo el de los
experimentos, solo la frase de la parada de la decisión 14): la recompensa (PUZZLE-01 a 06 y 10), el
currículo (01, 10, 13 a 15), el resumen y los experimentos (11, 12 y 16) y los docs (18). Los checkers
no ejecutaban nada: lo que pide corridas se volvió a correr en la sesión desde `a5759fd` (el árbol
tenía solo el cambio local de Fer en `config.py`, dos comentarios): las 12 corridas de PUZZLE-07 y 08,
las 9 de PUZZLE-09 (3 con ventana, con ESC inyectado y capturas, LEC-004) y el control de los tests
nuevos en dos worktrees. Cada `archivo:línea` de la tabla se imprimió antes de copiarlo (LEC-006). Los
checkers dieron PARCIAL en tres criterios: el de la recompensa, por el tope de los golpes de la
decisión 6 (se cumple por construcción, ver PUZZLE-QA-04); el del currículo, porque no leyó la brújula
ni la pared (evidencia de código en PUZZLE-QA-13); y el de los experimentos, por la tabla de la
respuesta al ítem 5 (PUZZLE-QA-16, corregida). Los IDs `PUZZLE-NN` son los del QA manual del spec.

| ID | Criterio | Resultado | Evidencia / Gap |
|----|----------|-----------|-----------------|
| PUZZLE-QA-01 | Switches en `config.py` | ✅ | `config.py:112-113` (`RECOMPENSA_ACERCARSE = False`, `FITNESS_ACERCARSE = 10.0`) y `:116-117` (`CURRICULO = False`, `CURRICULO_HASTA_GENERACION = 15`). `--acercarse` y `--curriculo` en `main.py:145-151` y en `experimento.py:337-342`, con la ayuda en español; `experimento.py:369-372` los pasa a cada corrida. `test_acercarse.py:176` y `:187`, `test_curriculo.py:72` (PUZZLE-01) |
| PUZZLE-QA-02 | Avance en una llave | ✅ | `_medir_acercamiento` (`advanced_agent.py:214-225`): d0 en el primer tick de la etapa y dmín con `min`, en línea recta (`math.hypot`) al objetivo de `_proximo_paso` (`:200-212`), sin el tope de `VISION_RANGE`. `_avance_en_el_paso` (`:227-239`): `(d0 − dmin) / d0`, 1 si d0 es 0. `test_acercarse.py:100`: de 200 a 50 px, 0,75 × `FITNESS_ACERCARSE` (PUZZLE-02) |
| PUZZLE-QA-03 | Avance en una puerta | ✅ | `advanced_agent.py:235-238`: `(camino + golpes / necesarios) / 2`, con `DOOR_HITS_TO_OPEN` o `DOOR_IRON_HITS_TO_OPEN`. Los golpes son los de `golpes_puerta`, que `obstacles.py:262-266` suma solo fuera del cooldown del agente y `world.py:930-934` solo con la llave y a menos de 25 px. `test_acercarse.py:129` (PUZZLE-03) |
| PUZZLE-QA-04 | Sin trampa | ✅ | dmín solo baja (`advanced_agent.py:225`): quedarse cerca no suma y alejarse no resta. El tope de los golpes en los necesarios menos uno (decisión 6) sale por construcción: el golpe que los completa devuelve `True` (`obstacles.py:272-274`) y `world.py:934-935` pasa al agente a la etapa 2 en la misma llamada. Dar el paso: `pasos_que_dio` sube 1 y el avance del paso nuevo arranca en 0 (`advanced_agent.py:231-232`). `test_acercarse.py:107` y `:145` (PUZZLE-04) |
| PUZZLE-QA-05 | Sin azar | ✅ | La medición usa `math.hypot`, sin `random` (`advanced_agent.py:214-225`), y corre una vez por tick, después de moverse (`:547-549`). `test_acercarse.py:239`: el estado de `random` y de `np.random`, igual después de `decide()` + `act()` en el autónomo con el switch (PUZZLE-05) |
| PUZZLE-QA-06 | Común a los modos | ✅ | Ni el término (`advanced_agent.py:786-790`) ni la medición (`:547-549`) miran `MODO`. `test_acercarse.py:260`: la misma trayectoria da el mismo término en guiado y autónomo (PUZZLE-06) |
| PUZZLE-QA-07 | Apagado = hoy | ✅ | En esta sesión, autónomo y guiado, semillas 1 y 2, con evolución y sin ella, 10 generaciones: las 8, sin `acercarse` ni `etapa_inicial` (que valen 0), son las 10 primeras filas del cierre (`results/experimento_20261115-112804`). Además, autónomo con `--acercarse`, semillas 1 y 2, con evolución y sin ella: las 10 primeras del experimento A, sin `etapa_inicial` (PUZZLE-07) |
| PUZZLE-QA-08 | Línea base intacta | ✅ | En esta sesión, autónomo sin evolución con `--acercarse`, semillas 1 y 2: igual al cierre salvo `fitness_*`, `acercarse` y `etapa_inicial`; `fitness_*` cambia y `fitness_prom` es más alto en las 10 generaciones, así que la comparación ve diferencias. Con el currículo, desde los CSV: la línea base del C es la del B salvo `fitness_*` y `acercarse`, en las 5 semillas y las 30 generaciones. `test_humo.py:135` (PUZZLE-08) |
| PUZZLE-QA-09 | Reproducible | ✅ | En esta sesión, semilla 7, 2 generaciones, autónomo, con cada switch: dos corridas sin ventana y una con ventana (un solo ESC, inyectado después de capturar la pantalla final) dan el mismo CSV. Con `--curriculo`, `54ab394b…`, y con los dos, `b2b65538…`: los SHA-256 de la bitácora. Con `--acercarse`, `5a6d88a1…` (el de la sesión 1 era de antes de la columna `etapa_inicial`). `test_humo.py:106` (PUZZLE-09) |
| PUZZLE-QA-10 | CSV y ruta | ✅ | `COLUMNAS_CSV` con `acercarse` después de `modo` y `etapa_inicial` después de `generacion` (`main.py:114`), y `_fila_csv` las llena en ese orden (`:180-183`); `_ruta_csv_por_defecto` con `_acercarse` y `_curriculo` (`:201-207`). `test_acercarse.py:199`, `test_curriculo.py:260` y `:277` (PUZZLE-10) |
| PUZZLE-QA-11 | Resumen | ✅ | `experimento.py:98-103` (puerta de madera y llave roja por 1.000 px de las últimas 5), `:241-245` (K de N y la línea del criterio, `_linea_del_criterio` en `:216-228`), `:259-263` (las ayudas) y `:306-312` (la marca del currículo). El checker recalculó desde los CSV la puerta, la llave roja y la llave roja por 1.000 px de las 30 corridas de A, B y C y de las 10 del autónomo del cierre: coinciden con cada `resumen.md` a dos decimales (semilla 1 del A: 0,20 y 0,00; 3,18 y 2,82). `test_resumen.py:85`, `:273`, `:303`, `:310` y `:330` (PUZZLE-11) |
| PUZZLE-QA-12 | Experimento A | ✅ | [Registrado](#experimento-puzzle-a), con su lectura contra el cierre y el criterio aplicado: 0 de 5, secundario 2 de 5, como su `resumen.md`. La parada de la decisión 14, evaluada en la bitácora (sesión 1); el checker recalculó las manzanas por agente con evolución de las últimas 5 desde los CSV: de 0,68 a 1,07, ninguna debajo de 0,42 (PUZZLE-12) |
| PUZZLE-QA-13 | Nacen con la llave | ✅ | `_fijar_etapa_inicial` (`main.py:100-107`): etapa 1 hasta `CURRICULO_HASTA_GENERACION` para toda la población, sin azar ni premio; después de `_ubicar_agentes`, al arrancar (`:379-380`) y al final de cada generación (`:550-551`), con evolución y sin ella (`:543-546`). `RED_KEY_REWARD` se suma solo al agarrar la llave (`advanced_agent.py:667-668`), y en la etapa 1 no se puede (`world.py:910`). La brújula de la etapa 1 apunta a la puerta (`advanced_agent.py:209`), y la puerta es pared mientras la etapa sea menor que 2 (`:584`). `test_curriculo.py:86`, `:101`, `:111`, `:118` y `:124`; `test_humo.py:154` (PUZZLE-13) |
| PUZZLE-QA-14 | Lo dado no es logro | ✅ | `mirar_hitos` cuenta solo a quien dio el paso (`registro.py:62-63`: `etapa_inicial < paso <= etapa`); la primera vez del boletín, solo generaciones con `etapa_inicial < paso` (`boletin.py:117-118`); el "llegó a" del mejor agente, sin lo dado (`:204-208`); el término cuenta `etapa − etapa_inicial` (`advanced_agent.py:789`). En esta sesión, con `--curriculo` el log con ventana no tiene ninguna línea de hito; con `--acercarse`, en la misma semilla, sale "¡Primera llave roja! Agente 4, generación 1". `test_curriculo.py:159`, `:175`, `:193`, `:216` y `:260` (PUZZLE-14) |
| PUZZLE-QA-15 | Pantallas | ✅ | El panel tiene el renglón "Ayudas" solo si hay alguna (`stats.py:53-57`); el boletín, "Modo autónomo + …" (`boletin.py:58-70` y `:163-164`). Capturas de esta sesión (semilla 7): en la generación 1 con los dos switches, "Ayudas: acercarse + currículo", "Llave roja: 60" y ningún aviso sobre el mundo; el boletín del currículo, "Modo autónomo + currículo", "60 de 60 · dada al nacer" y "llegó a: ningún paso (nació con la llave roja)" (PUZZLE-15) |
| PUZZLE-QA-16 | Experimentos B y C | ✅ | Registrados ([B](#experimento-puzzle-b), [C](#experimento-puzzle-c)) con la [respuesta al ítem 5](#puzzle-respuesta-item-5): 0 de 5 en los dos y secundario 1 de 5, como sus `resumen.md`; la respuesta aplica el 4 de 5 de la decisión 13. **Primera pasada PARCIAL:** la tabla de la respuesta decía 0 / 0 puertas abiertas en las generaciones 1 a 15 del cierre y del A, y son 1 / 1 (semilla 5, generación 1, la misma con evolución y sin ella; el texto del A ya lo contaba). Corregida en la sesión, con la cuenta del checker y la de la sesión, que coinciden; la respuesta no cambia (PUZZLE-16) |
| PUZZLE-QA-17 | `python -m pytest -q` | ✅ | 155 passed en 35,2 s. Control vuelto a correr en esta sesión: `test_acercarse.py` en un worktree de `c9b8983` (antes del bloque A), 10 de 10 fallan; `test_curriculo.py` en uno de `7390ed3` (antes del B), 12 de 12 fallan. Los de `test_humo.py` y `test_resumen.py`, en la bitácora del spec (PUZZLE-17) |
| PUZZLE-QA-18 | Docs | ✅ | README: el término con su peso (`README.md:262`), las ayudas (`:320-326`), los flags y la ruta (`:496-498`), el CSV (`:500-502`) y `experimento.py` (`:521-523`). `CLAUDE.md:98-105` (los dos switches, comunes a los dos modos, con 10 y 15) y `:157-160` (los flags de `main.py` y de `experimento.py`). Cada número, contra `config.py` y el código que lo lee (PUZZLE-18) |

**Observaciones que no cambian el veredicto:**
- **Las listas de términos del fitness del README** (`README.md:113` y `:223`) no nombran el de
  acercarse. Con el switch apagado, que es el valor por defecto, son ciertas; el término está en `:262`
  y en § Ayudas. El DoD no las pide.
- **El tope de los golpes de la decisión 6 no tiene un `min` ni un test:** sale de que el golpe que
  completa los necesarios cambia la etapa en la misma llamada. Tampoco hay test de la etapa 5 (sin paso
  actual: `_proximo_paso` da `None` y el avance, 0); la decisión 16 no lo pide.
- **El encabezado del boletín deduce el currículo** de la `etapa_inicial` de la generación 1
  (`boletin.py:164`), no del switch. Con el flujo de `main.py` es lo mismo, salvo con
  `CURRICULO_HASTA_GENERACION` = 0, donde nadie nace con la llave y el boletín no lo nombra.
- **Con el currículo, "Hasta dónde llegaron: nadie agarró la llave roja"** aunque los 60 la tengan: es
  cierto (nadie la agarró) y es la decisión 10; el embudo dice "dada al nacer".
- **Los CSV del experimento A no tienen `etapa_inicial`:** corrieron antes del bloque B.

---

<a id="medicion-puerta-madera"></a>

## Dónde se traba la puerta de madera — medición (2026-11-16)

**La pregunta** (ítem de [mejoras futuras](../product/mejoras_futuras.md), decidido por Fer el
2026-11-15, antes del ítem 6 del BACKLOG): con la llave roja dada a los 60 agentes durante 15
generaciones, la evolución abre la puerta de madera lo mismo que cerebros al azar (8 contra 9 en el
[experimento B](#experimento-puzzle-b)). ¿El cuello es el camino (no llegan a menos de 25 px del
centro), golpear (llegan y no golpean), los golpes que no cuentan (cooldown, distancia) o la selección
(los que la abren no pasan sus genes)?

**Método.** Sin cambios en `src/`, `main.py` ni `config.py`. El script
[`mediciones/medir_puerta.py`](../../mediciones/medir_puerta.py) corre `main.main()` con los flags del
experimento y envuelve, sin consumir azar (el embudo lo arma
[`mediciones/analizar_puerta.py`](../../mediciones/analizar_puerta.py)):
- `AdvancedAgent.act`: con la posición después de moverse (la que mira el golpe) y la llave (etapa 1),
  la distancia al centro de la puerta, (100, 140), la del primer tick (dónde nació), los ticks a menos
  de 25 px y los ticks con golpear > 0,5, en total y a menos de 25 px. Además, la distancia a un **punto
  de control**: la llave roja, que está en el mapa, a la que la brújula no apunta y que con la etapa 1
  no se agarra.
- `AdvancedAgent._try_hit_door`: cada golpe a menos de 25 px, si contó o qué lo frenó: el cooldown de
  120 ticks del agente (que al empezar la generación corre desde el tick 0) o el de 90 de la puerta.
- `main._fila_csv`: fitness, lugar en el ranking (el mismo orden estable que `evolve`) y si entra en
  los 36 del meeting pool; la geometría de la puerta en el mapa de la generación.
- `GeneticAlgorithm.evolve`, `SimpleNeuralNetwork.crossover` y `copy_from`: el aporte de cada agente a
  la generación siguiente (élite y copia, 1; cada padre de un cruce, 0,5).
- Un **seguidor de brújula perfecto**, sobre el mapa de cada generación: desde una grilla de arranques
  cada 25 px en la zona donde nacen los agentes, avanza 3 px por tick derecho al centro de la puerta,
  con las colisiones de `act()`. Dos variantes: como hoy (si el paso choca, no se mueve) y deslizando
  (si choca, prueba moverse solo en x y, si no, solo en y).

Autónomo con `--curriculo`, semillas 1 a 5, 15 generaciones: con evolución y sin ella (la configuración
del B) y con evolución y `--acercarse` (la del C, cuya línea base es la del B salvo el fitness). 4.500
agentes × generación en cada una, todos con la llave.

**Control.** Los 15 CSV son byte a byte las 15 primeras filas de sus corridas en
`results/experimento_20261115-205826` (B) y `results/experimento_20261115-210549` (C), fuera de git: el
envoltorio no cambió la corrida. Cada golpe a menos de 25 px se predijo (cuenta o no, y por qué) antes
de llamar al original: 0 diferencias. El ranking coincide con el orden de `evolve`, y el aporte suma 60
por generación (57 en la 6 y la 12, por los 3 inmigrantes).

**Geometría.** La puerta (20 × 20) y los muros de la pared sur frenan el centro de un agente (radio 6)
a 16 px del centro de la puerta, de frente y por abajo. Lo libre a menos de 25 px es una franja de unos
9 px de alto debajo de la puerta: 235 px² (mediana de 225 mapas; 29 px² en uno, con un obstáculo
enfrente). En línea recta se entra a la franja solo desde un cono de ~50° por debajo; desde el costado,
la pared frena a más de 25 px.

**El embudo** (agentes × generación con la llave):

| | Agentes × gen. | < 100 px | < 50 px | < 25 px | Golpearon a < 25 px | ≥ 1 golpe que contó | Abrieron |
|---|---|---|---|---|---|---|---|
| B con evolución, gens 1-15 | 4.500 | 237 (5,3%) | 60 (1,3%) | 25 (0,6%) | 12 | 10 | 8 |
| B sin evolución, gens 1-15 | 4.500 | 187 (4,2%) | 54 (1,2%) | 19 (0,4%) | 11 | 11 | 9 |
| C con evolución, gens 1-15 | 4.500 | 248 (5,5%) | 67 (1,5%) | 27 (0,6%) | 14 | 12 | 6 |
| B con evolución, gens 1-5 | 1.500 | 69 (4,6%) | 14 (0,9%) | 4 (0,3%) | 4 | 4 | 2 |
| B con evolución, gens 11-15 | 1.500 | 83 (5,5%) | 23 (1,5%) | 10 (0,7%) | 4 | 4 | 4 |
| B sin evolución, gens 1-5 | 1.500 | 58 (3,9%) | 12 (0,8%) | 2 (0,1%) | 1 | 1 | 1 |
| B sin evolución, gens 11-15 | 1.500 | 72 (4,8%) | 22 (1,5%) | 10 (0,7%) | 6 | 6 | 4 |
| C con evolución, gens 1-5 | 1.500 | 68 (4,5%) | 13 (0,9%) | 5 (0,3%) | 1 | 1 | 1 |
| C con evolución, gens 11-15 | 1.500 | 96 (6,4%) | 27 (1,8%) | 13 (0,9%) | 7 | 6 | 4 |

Las 8 y 9 aperturas son las del experimento B; las 6, las del C.

| | B con evolución | B sin evolución | C con evolución |
|---|---|---|---|
| Distancia mínima a la puerta, mediana (al nacer, ~540 px) | 496 px | 517 px | 498 px |
| Llegan a < 25 px: de los que nacen a menos de 100 px / a más de 400 px | 12 de 131 / 2 de 3.103 | 13 de 123 / 0 de 3.140 | 17 de 131 / 1 de 3.103 |
| Camino hecho, gens 11-15, (al nacer − mínima) / al nacer: hacia la puerta / hacia el punto de control | 0,103 / 0,127 | 0,057 / 0,071 | 0,107 / 0,121 |
| Ticks golpeando con la llave: gen 1 → gens 11-15 | 29,6% → 21,6% | 29,6% → 27,0% | 29,6% → 29,9% |
| Los que abrieron: en el pool / aporte a la gen. siguiente, promedio (el de todos, 0,99) | 8 de 8 / 2,38 | 9 de 9 / — | 6 de 6 / 1,70 (5; el sexto abrió en la 15) |

**Seguidor de brújula perfecto** (225 mapas: 15 corridas × 15 generaciones; la generación 1 se repite
entre las corridas de una semilla):

| | Llega a < 25 px | Lo más cerca (mediana de cada mapa; la del medio entre mapas) |
|---|---|---|
| Como hoy: si el paso choca, no se mueve | 11,8% de los arranques (de 0% a 32% según el mapa) | 354 px |
| Deslizando contra lo que choca | 50,1% (de 16% a 75%) | 19 px |

**Lectura.**

1. **El cuello es el camino, por dos órdenes de magnitud.** El 99,4% de los agentes con la llave nunca
   llega a menos de 25 px; lo más cerca que llegan tiene una mediana de ~500 px, con evolución y sin
   ella. Después del camino, los factores son chicos: de los que llegan, golpea ahí la mitad; de los que
   golpean ahí, casi todos cuentan un golpe; de los que cuentan uno, 7 de cada 10 dan el segundo.
2. **Los que llegan, nacieron cerca.** De los que nacen a menos de 100 px de la puerta, llega 1 de cada
   10; de los que nacen a más de 400 px (dos de cada tres), 3 en 9.346 entre las tres condiciones.
   Ninguno de los 23 que abrieron nació a más de 400 px.
3. **No usan la brújula.** Con evolución, el camino hecho hacia la puerta casi se duplica (0,057 →
   0,103 en las generaciones 11 a 15, más que la línea base en 5 de 5 semillas), pero hacia el punto de
   control sube lo mismo (0,071 → 0,127; ×1,8 en los dos): caminan más, no van hacia la puerta. Con
   evolución, en las 5 semillas del B, el camino hacia el control es mayor que hacia la puerta. Con la
   recompensa por acercarse (C), igual: 0,107 hacia la puerta y 0,121 hacia el control, los dos 0,050
   arriba de la línea base.
4. **Aunque la usaran, el mapa no la deja pagar.** Un seguidor de brújula perfecto llega en el 12% de
   los arranques: la línea recta choca con un muro, un árbol, una casita o el estanque, y como chocar no
   desliza, queda trabado ahí (mediana: 354 px de la puerta). Deslizando, llega en el 50%, y entra a la
   franja de la puerta por la pared sur. Con la mecánica de hoy, seguir la brújula casi nunca paga, así
   que la selección no tiene con qué empujar a aprenderla.
5. **Golpear pierde la mitad, y la evolución golpea menos.** De los que llegan a < 25 px, golpean ahí
   entre el 48% y el 58%. Con evolución, en el B, golpear baja de 30% a 22% de los ticks (cuesta
   energía; dentro de cada generación, golpear más y el fitness tienen una correlación de −0,14, la
   mediana); en el C no baja (~29%): los golpes que cuentan suman al término de acercarse.
6. **Los golpes que no cuentan casi no pierden a nadie.** Los frenan el cooldown de 120 ticks del
   agente al empezar la generación (los que nacen cerca llegan antes del tick 120 y esperan empujando
   la puerta: varios la abrieron con golpes en los ticks 120 y 210) y los 90 de la puerta entre golpes.
   El corte de árboles no frenó ninguno. Lo que se pierde es el segundo golpe: de 33 que contaron uno,
   10 se fueron antes del segundo (6 en el C), y solo 2 volvieron a estar a < 25 px cuando ya podían
   darlo, sin golpear.
7. **La selección sí elige a los que abren, pero no hay qué heredar.** Los 23 quedaron en el pool
   (lugar mediano entre 5 y 7) y, con evolución, dejaron 2,4 (B) y 1,7 (C) hijos-equivalentes, contra
   0,99 del promedio. Abrieron porque nacieron cerca, y la generación siguiente nace en otro lugar.

**Qué sugiere** (para decidir el paso siguiente; esta medición no tocó código):
- **El cambio que más abre el camino es que chocar deslice:** si el paso choca, moverse por el eje
  libre. Lleva al seguidor perfecto del 12% al 50% y lo mete en la franja de la puerta. Cambia la
  simulación en los dos modos (también comer y caminar); con un switch, se mide como las ayudas: el B
  con y sin deslizar, la puerta y el camino hacia la puerta contra el punto de control.
- **Si con deslizamiento siguen sin usar la brújula,** el problema pasa a ser aprenderla: la presión
  de selección (ya en mejoras futuras) o un sensor de contra qué chocan.
- **Golpear (pierde ~la mitad de los que llegan) y el segundo golpe (~un tercio) son factores chicos:**
  bajar `DOOR_HITS_TO_OPEN` a 1 o achicar el cooldown ayudaría a los que llegan, pero hoy llegan 25 de
  4.500.

---

<a id="deslizar-al-chocar"></a>

## Deslizar contra lo que choca — switch, medición y experimento B (2026-11-16)

**Qué cambió** (sugerido por la [medición de la puerta](#medicion-puerta-madera); pedido por Fer, con
vía libre para cambiar el proyecto): un switch `DESLIZAR` en `config.py`, apagado por defecto, con
`--deslizar` en `main.py`, `experimento.py` y `mediciones/medir_puerta.py`. Prendido, si el paso
choca, el agente prueba moverse solo en x y, si no, solo en y (`act()` en
`src/agents/advanced_agent.py`). Las tres pruebas usan la misma función, `_choca`, que es la
verificación de siempre sacada de `act()`: obstáculos, las puertas que el agente no abrió, el perímetro
y el estanque. Vale para los dos modos. No es una columna del CSV (cambiaría el CSV apagado): va en el
nombre del archivo (`_deslizar`), en el renglón de ayudas del panel, en el encabezado del boletín y en
"Ayudas prendidas" del resumen del experimento.

**DIAG-30.** El estanque y el perímetro siguen con la caja que va de (x, y) hacia abajo y a la derecha:
deslizar usa la misma, a propósito (centrarla cambiaría la corrida apagada, y mezclaría dos cambios en
una medición). Por la derecha o por abajo, el agente desliza a lo largo del estanque con el centro en
el borde, 5 px del cuerpo encima del agua, lo mismo que deja hoy un paso derecho; nunca más adentro
(test: desde una grilla de 792 arranques alrededor de una pared y del estanque, en 8 rumbos, ninguno
termina donde el paso entero chocaría). El estanque no es zona de agua (esas no tienen colisión): lo de
DIAG-30 es solo visual.

**Controles.**
- **Apagado, el CSV es el de antes, byte a byte.** Seis corridas de 10 generaciones (guiado semilla 1
  con evolución y 2 sin; autónomo semilla 1 con y 2 sin; autónomo semilla 3 con `--acercarse
  --curriculo`; guiado semilla 3 con `--curriculo`), en `f5f2375` antes de tocar el código y después:
  6 de 6 iguales. Con los mismos tiempos (±3 s): sacar `_choca` no hizo más lenta la corrida.
- **La medición sin deslizar, con el código nuevo,** da byte a byte las 15 primeras filas de las 10
  corridas del [experimento B](#experimento-puzzle-b) (`results/experimento_20261115-205826`), y
  deslizando, las del experimento B con `--deslizar` (`results/experimento_20261116-101649`): el
  envoltorio no cambió ninguna corrida. Las 20 terminaron con `MEDICION inconsistencias=0`.
- **Tests** (`tests/test_deslizar.py`, 12): corridos contra el código de antes del switch, 10 fallan
  y 2 pasan (en una esquina no se mueve; sin choque, el paso es el mismo: valen también sin el
  switch). Con el código nuevo, 12 de 12.

**La medición** (`mediciones/medir_puerta.py` con y sin `deslizar`, el B: autónomo con `--curriculo`,
semillas 1 a 5, 15 generaciones, con evolución y sin ella; el embudo, de
`mediciones/analizar_puerta.py`, sobre los agentes × generación con la llave):

| | Agentes × gen. | < 100 px | < 50 px | < 25 px | Golpearon a < 25 px | ≥ 1 golpe que contó | Abrieron |
|---|---|---|---|---|---|---|---|
| B con evolución, gens 1-15 | 4.500 | 237 (5,3%) | 60 (1,3%) | 25 (0,6%) | 12 | 10 | 8 |
| B sin evolución, gens 1-15 | 4.500 | 187 (4,2%) | 54 (1,2%) | 19 (0,4%) | 11 | 11 | 9 |
| B deslizando, con evolución, gens 1-15 | 4.500 | 408 (9,1%) | 137 (3,0%) | 76 (1,7%) | 32 | 29 | 17 |
| B deslizando, sin evolución, gens 1-15 | 4.500 | 253 (5,6%) | 79 (1,8%) | 45 (1,0%) | 22 | 19 | 10 |
| B con evolución, gens 11-15 | 1.500 | 83 (5,5%) | 23 (1,5%) | 10 (0,7%) | 4 | 4 | 4 |
| B sin evolución, gens 11-15 | 1.500 | 72 (4,8%) | 22 (1,5%) | 10 (0,7%) | 6 | 6 | 4 |
| B deslizando, con evolución, gens 11-15 | 1.500 | 170 (11,3%) | 55 (3,7%) | 28 (1,9%) | 10 | 10 | 7 |
| B deslizando, sin evolución, gens 11-15 | 1.500 | 96 (6,4%) | 32 (2,1%) | 18 (1,2%) | 11 | 10 | 5 |

Las dos primeras filas de cada bloque son las de la [medición de la puerta](#medicion-puerta-madera),
vueltas a contar con el mismo script (dan lo mismo).

| | B con evolución | B sin evolución | B deslizando, con evolución | B deslizando, sin evolución |
|---|---|---|---|---|
| Abrieron, gens 1-15, por semilla | 1/3/2/1/1 | 3/3/1/0/2 | 3/1/4/4/5 | 2/3/3/1/1 |
| Con evolución abrieron más que su línea base | 2 de 5 semillas | | 4 de 5 | |
| Ídem, solo gens 11-15 (abrieron) | 3 de 5 (4 contra 4) | | 1 de 5 (7 contra 5) | |
| Llegan a < 25 px de los que nacen a más de 400 px | 2 de 3.103 | 0 de 3.140 | 27 de 3.105 (abrieron 6) | 5 de 3.140 (1) |
| Camino hecho, gen 1 (los mismos cerebros), hacia la puerta / el control | 0,031 / 0,059 | 0,031 / 0,059 | 0,058 / 0,099 | 0,058 / 0,099 |
| Camino hecho, gens 11-15, hacia la puerta / el control | 0,103 / 0,127 | 0,057 / 0,071 | 0,186 / 0,197 | 0,085 / 0,097 |
| Los que abrieron (gens 1-14): lugar mediano / aporte a la gen. siguiente | 5 / 2,38 | — | 1 / 2,50 | — |
| Ticks golpeando con la llave: gen 1 → gen 15 | 29,6% → 22,4% | 29,6% → 24,5% | 31,1% → 23,4% | 31,1% → 25,4% |

El seguidor de brújula perfecto, sobre los 300 mapas de las 20 corridas, llega a < 25 px en el 11,5%
de los arranques sin deslizar y en el 49,7% deslizando (como en la medición de la puerta).

**El experimento B completo con `--deslizar`** (10 corridas, 10 a la vez, en 12 núcleos: 621 s la más
lenta; el B sin deslizar, 429 s: deslizando, los agentes caminan más ticks y la corrida tarda ~1,5
veces). Carpeta `results/experimento_20261116-101649`.

`python experimento.py --semillas 1 2 3 4 5 --generaciones 30 --modos autonomo --curriculo --deslizar`

**Ayudas prendidas:** currículo y deslizar al chocar.

| Modo | Evolución | Corridas | Fitness prom., gens 1-5 | Fitness prom., últimas 5 | Diferencia | Manzanas por agente, gens 1-5 | Manzanas por agente, últimas 5 | Diferencia | Edad prom. (ticks), últimas 5 | Agentes con llave roja, últimas 5 | Etapa máxima (0-5) | Cofre abierto |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| autonomo | Con evolución | 5 | 21.89 ± 0.68 | 39.67 ± 1.47 | 17.78 ± 1.97 | 0.44 ± 0.04 | 1.06 ± 0.07 | 0.62 ± 0.05 | 982 ± 45 | 5.04 ± 3.18 | 2.8 ± 0.4 | 0 de 5 |
| autonomo | Sin evolución | 5 | 19.44 ± 0.87 | 19.47 ± 0.78 | 0.02 ± 0.92 | 0.34 ± 0.03 | 0.33 ± 0.06 | -0.02 ± 0.04 | 893 ± 8 | 1.24 ± 0.73 | 2.6 ± 0.5 | 0 de 5 |

- **Autónomo, con evolución contra sin:** la evolución subió más en fitness en 5 de 5 semillas, en manzanas por agente en 5 de 5, y tuvo más agentes con llave roja en las últimas 5 en 5 de 5, más con la puerta de madera abierta en 1 de 5 y más llave roja por 1.000 px en 3 de 5.
- **Criterio del ítem 5 (puerta de madera):** con evolución, al menos 1 agente por generación con la puerta de madera abierta en las últimas 5 y más que la línea base, en 0 de 5 semillas; secundario, más llave roja por 1.000 px que la línea base, en 3 de 5. Cada uno pide 4 de 5. **El autónomo aprende a pasar la puerta de madera: no.** Secundario: no.

Por corrida, en el `resumen.md` de la carpeta. **Contra el B sin deslizar**, la misma cuenta sobre los
CSV de las dos carpetas (suma de las 5 semillas, y por semilla):

| | Puerta abierta, gens 1-15 (llave dada) | Puerta abierta, gens 16-30 | Llave roja agarrada, gens 16-30 | Manzanas por agente, últimas 5 | Fitness, diferencia | Etapa máxima |
|---|---|---|---|---|---|---|
| B con evolución | 8 (1/3/2/1/1) | 1 (0/0/0/0/1) | 167 (20/32/46/30/39) | 0,77 | 13,15 | 2,2 |
| B sin evolución | 9 (3/3/1/0/2) | 0 | 53 (6/8/10/12/17) | 0,20 | 0,11 | 2,0 |
| B deslizando, con evolución | 17 (3/1/4/4/5) | 2 (0/0/1/0/1) | 270 (47/53/48/44/78) | 1,06 | 17,78 | 2,8 |
| B deslizando, sin evolución | 10 (2/3/3/1/1) | 0 | 82 (11/10/22/14/25) | 0,33 | 0,02 | 2,6 |

Deslizando contra sin deslizar, por semilla: más llave roja en las gens 16-30 en 5 de 5, con evolución
y sin ella; más manzanas por agente en las últimas 5 en 5 de 5, con y sin; más aperturas de la puerta
con la llave dada en 4 de 5 con evolución y en 2 de 5 sin.

**Lectura.**

1. **Deslizar abre el camino, para todos.** Con la llave dada, llegan a < 25 px de la puerta 3 veces
   más con evolución (76 contra 25) y 2,4 veces más sin ella (45 contra 19); desde más de 400 px, 27
   contra 2. Con los mismos cerebros (gen 1), el camino hecho hacia la puerta casi se duplica: es la
   mecánica, sin aprender nada. También come más (0,33 contra 0,20 manzanas por agente sin evolución)
   y agarra más la llave roja (5 de 5 semillas, con evolución y sin ella).
2. **Con deslizamiento, la evolución abre la puerta más que el azar, pero no aprende a abrirla.** En las
   15 generaciones del currículo, 17 contra 10 (más en 4 de 5 semillas), cuando sin deslizar era 8
   contra 9. Pero no crece con las generaciones: en las 11 a 15, 7 contra 5 (más en 1 de 5); y en las
   16 a 30, con el puzzle entero, 2 contra 0. El criterio del ítem 5 da 0 de 5, como sin deslizar.
3. **Siguen sin usar la brújula.** Con deslizamiento, la evolución sube el camino hacia la puerta y
   hacia el punto de control lo mismo (+0,101 y +0,100 sobre su línea base en las gens 11 a 15; en 2 de
   5 semillas el de la puerta supera al del control, por 0,003 o menos). Lo que aprende es a caminar
   más, y deslizar hace que caminar pague (llega más lejos sin trabarse). Un seguidor perfecto llega en
   el 50% de los arranques; los agentes, en el 1,7%.
4. **Golpear y el segundo golpe, igual que antes:** de los que llegan, golpean ahí entre el 36% y el
   61%; de los 29 que contaron un golpe con evolución, 12 no dieron el segundo. La evolución sigue
   golpeando menos (31% → 23% de los ticks).
5. **La selección elige todavía más a los que abren:** el lugar mediano de los que abrieron es el 1
   (antes, el 5), y dejan 2,5 hijos-equivalentes contra 0,99 del promedio. Igual que antes, la
   generación siguiente nace en otro lugar de otro mapa.

**Qué sugiere** (para decidir; deslizar queda apagado por defecto):
- **Deslizar es una mejora de la mecánica, no del aprendizaje del puzzle.** Mejora comer, la llave y
  llegar a la puerta en las dos condiciones, y la evolución sigue sumando encima (5 de 5 en fitness,
  manzanas y llave). Si Fer quiere, puede quedar prendido por defecto; cambiaría todas las corridas de
  referencia (en [mejoras futuras](../product/mejoras_futuras.md)).
- **El cuello pasa a ser aprender la brújula,** como anticipaba la medición de la puerta: la presión de
  selección o un sensor de contra qué chocan (los dos ya en mejoras futuras).

---

<a id="brujula-c-deslizando"></a>

## La brújula, deslizando y con la recompensa por acercarse — experimento C y medición (2026-11-16)

**La pregunta** (ítem "Que la brújula se aprenda" de [mejoras futuras](../product/mejoras_futuras.md)):
ahora que chocar desliza, ¿la recompensa por acercarse hace que el autónomo aprenda a seguir la brújula
y a pasar la puerta de madera? Si no, medir por qué antes de cambiar nada. Sin cambios en `src/`,
`main.py` ni `config.py`.

**Criterio, fijado antes de medir:**
- **Aprende la puerta:** el criterio del ítem 5 (al menos 1 agente por generación con la puerta de
  madera abierta en las últimas 5 y más que la línea base, en 4 de 5 semillas). Lo calcula
  `experimento.py`.
- **Usa la brújula:** en las generaciones 11 a 15, (camino hacia la puerta − camino hacia el punto de
  control) con evolución, mayor que en su línea base, en 4 de 5 semillas. El camino es el de la
  [medición de la puerta](#medicion-puerta-madera): (al nacer − mínima) / al nacer; el control, la
  llave roja, a la que la brújula no apunta con la etapa 1.

**Cómo se corrió.**
1. **El experimento C deslizando:** `python experimento.py --semillas 1 2 3 4 5 --generaciones 30
   --modos autonomo --acercarse --curriculo --deslizar`, 10 corridas, 10 a la vez: 665 s la más lenta.
   Carpeta `results/experimento_20261116-105457`.
2. **La medición del C deslizando:** `mediciones/medir_puerta.py` con `acercarse deslizar`, semillas 1
   a 5, con evolución y sin ella, 15 generaciones, 10 a la vez; el embudo con
   `mediciones/analizar_puerta.py` (con las condiciones (1, 1, 1) y (1, 1, 0) sumadas a `CONDS`) y lo
   nuevo con [`mediciones/analizar_brujula.py`](../../mediciones/analizar_brujula.py).
3. **Lo mismo con el B deslizando** (`deslizar` solo, sin la recompensa), para tener el control del
   criterio de la brújula y los términos del fitness, que se sumaron a la medición después del paso 2.

Los `agentes_*.csv` de las dos mediciones quedaron en el scratchpad de la sesión, que no sobrevive: se
regeneran con `medir_puerta.py` desde el commit de esta sesión (las corridas son las mismas: lo
comprueba el control byte a byte contra las carpetas de `results/`). Las del C deslizando no traen los
términos del fitness ni el giro, que se sumaron después.

**Qué se sumó a la medición** (`medir_puerta.py`, sin consumir azar):
- **La sensibilidad de la red a la brújula:** con la percepción que vio el agente en cada tick con la
  llave, cuánto cambia el giro que haría `act()` si el sensor 9 marca el objetivo 90° a un lado o al
  otro (+0,5 contra −0,5), en rad/tick. Positivo: gira hacia donde marca. Lo mismo con el sensor 3 (la
  comida) como control positivo. Una red armada a mano que sigue la brújula da +0,143 (el máximo es
  ~0,144), la que huye −0,143, y las dos dan 0 a la comida.
- **El giro:** % de ticks girando, giro medio |rad/tick| y % de ticks avanzando.
- **Los términos del fitness** por agente al final de la generación (supervivencia, comida, exploración,
  anti-círculo, puzzle, acercarse y agua), con los pesos de `config.py`.

**Controles.**
- **La tabla de abajo, rehecha** (el script de la sesión anterior ya no existía): da las 4 filas
  publicadas en [deslizar](#deslizar-al-chocar) (B y B deslizando) y, en el C, las aperturas y la
  diferencia de fitness de su `resumen.md`.
- **La línea base del C deslizando es la del B deslizando** salvo `fitness_*` y `acercarse`, en las 5
  semillas y las 30 generaciones (`fitness_prom` más alto con la recompensa en las 150).
- **La medición no cambió ninguna corrida:** los 20 `corrida_*.csv` (10 del C deslizando y 10 del B
  deslizando) son byte a byte el encabezado y las 15 primeras filas de sus corridas en
  `results/experimento_20261116-105457` y `results/experimento_20261116-101649`. Las 20 terminaron con
  `MEDICION inconsistencias=0`, que cuenta, además de los golpes y el ranking: que el forward en lote
  de la sensibilidad dé las salidas de `decide()`, que el giro calculado sea el que hizo `act()` y que
  los términos sumen el fitness de cada agente.
- **El embudo del B deslizando da el publicado** (76 y 17 aperturas en las gens 1-15 con evolución; 45
  y 10 sin ella; 28 y 7, 18 y 5 en las 11-15) y el camino puerta / control también (0,186 / 0,197 y
  0,085 / 0,097).

### El experimento C deslizando

**Ayudas prendidas:** recompensa por acercarse y currículo y deslizar al chocar.

| Modo | Evolución | Corridas | Fitness prom., gens 1-5 | Fitness prom., últimas 5 | Diferencia | Manzanas por agente, gens 1-5 | Manzanas por agente, últimas 5 | Diferencia | Edad prom. (ticks), últimas 5 | Agentes con llave roja, últimas 5 | Etapa máxima (0-5) | Cofre abierto |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| autonomo | Con evolución | 5 | 22.18 ± 0.88 | 41.76 ± 1.83 | 19.58 ± 1.93 | 0.41 ± 0.06 | 0.93 ± 0.12 | 0.51 ± 0.09 | 953 ± 50 | 4.44 ± 2.33 | 2.2 ± 0.4 | 0 de 5 |
| autonomo | Sin evolución | 5 | 19.81 ± 0.90 | 20.47 ± 0.82 | 0.66 ± 0.92 | 0.34 ± 0.03 | 0.33 ± 0.06 | -0.02 ± 0.04 | 893 ± 8 | 1.24 ± 0.73 | 2.6 ± 0.5 | 0 de 5 |

- **Autónomo, con evolución contra sin:** la evolución subió más en fitness en 5 de 5 semillas, en manzanas por agente en 5 de 5, y tuvo más agentes con llave roja en las últimas 5 en 5 de 5, más con la puerta de madera abierta en 2 de 5 y más llave roja por 1.000 px en 3 de 5.
- **Criterio del ítem 5 (puerta de madera):** con evolución, al menos 1 agente por generación con la puerta de madera abierta en las últimas 5 y más que la línea base, en 0 de 5 semillas; secundario, más llave roja por 1.000 px que la línea base, en 3 de 5. Cada uno pide 4 de 5. **El autónomo aprende a pasar la puerta de madera: no.** Secundario: no.

Por corrida, en el `resumen.md` de la carpeta. **Contra el B deslizando y el C sin deslizar**, la misma
cuenta sobre los CSV de las cuatro carpetas (suma de las 5 semillas, y por semilla):

| | Puerta abierta, gens 1-15 (llave dada) | Puerta abierta, gens 16-30 | Llave roja agarrada, gens 16-30 | Manzanas por agente, últimas 5 | Fitness, diferencia | Etapa máxima |
|---|---|---|---|---|---|---|
| B con evolución | 8 (1/3/2/1/1) | 1 (0/0/0/0/1) | 167 (20/32/46/30/39) | 0,77 | 13,15 | 2,2 |
| B sin evolución | 9 (3/3/1/0/2) | 0 | 53 (6/8/10/12/17) | 0,20 | 0,11 | 2,0 |
| B deslizando, con evolución | 17 (3/1/4/4/5) | 2 (0/0/1/0/1) | 270 (47/53/48/44/78) | 1,06 | 17,78 | 2,8 |
| B deslizando, sin evolución | 10 (2/3/3/1/1) | 0 | 82 (11/10/22/14/25) | 0,33 | 0,02 | 2,6 |
| C con evolución | 6 (1/0/2/1/2) | 0 | 188 (12/31/71/37/37) | 0,72 | 14,01 | 1,8 |
| C sin evolución | 9 (3/3/1/0/2) | 0 | 53 (6/8/10/12/17) | 0,20 | 0,60 | 2,0 |
| C deslizando, con evolución | 11 (4/3/2/1/1) | 3 (0/0/2/1/0) | 282 (33/83/47/47/72) | 0,93 | 19,58 | 2,2 |
| C deslizando, sin evolución | 10 (2/3/3/1/1) | 0 | 82 (11/10/22/14/25) | 0,33 | 0,66 | 2,6 |

| Criterio del ítem 5 / puerta abierta | B | B deslizando | C | C deslizando |
|---|---|---|---|---|
| Criterio del ítem 5 | 0 de 5 | 0 de 5 | 0 de 5 | 0 de 5 |
| Con evolución abrió más que su línea base, gens 1-15 / 16-30 | 2 / 1 de 5 | 4 / 2 de 5 | 2 / 0 de 5 | 1 / 2 de 5 |
| Puerta abierta en las gens 11-15, con / sin evolución | 4 / 4 | 7 / 5 | 4 / 4 | 3 / 5 |

### La medición: la puerta y la brújula

**El embudo** (agentes × generación con la llave; las filas del B deslizando son las de
[deslizar](#deslizar-al-chocar), repetidas por esta medición):

| | Agentes × gen. | < 100 px | < 50 px | < 25 px | Golpearon a < 25 px | ≥ 1 golpe que contó | Abrieron |
|---|---|---|---|---|---|---|---|
| B deslizando, con evolución, gens 1-15 | 4.500 | 408 (9,1%) | 137 (3,0%) | 76 (1,7%) | 32 | 29 | 17 |
| C deslizando, con evolución, gens 1-15 | 4.500 | 392 (8,7%) | 130 (2,9%) | 53 (1,2%) | 26 | 26 | 11 |
| C deslizando, sin evolución, gens 1-15 | 4.500 | 253 (5,6%) | 79 (1,8%) | 45 (1,0%) | 22 | 19 | 10 |
| B deslizando, con evolución, gens 11-15 | 1.500 | 170 (11,3%) | 55 (3,7%) | 28 (1,9%) | 10 | 10 | 7 |
| C deslizando, con evolución, gens 11-15 | 1.500 | 159 (10,6%) | 53 (3,5%) | 21 (1,4%) | 10 | 10 | 3 |
| C deslizando, sin evolución, gens 11-15 | 1.500 | 96 (6,4%) | 32 (2,1%) | 18 (1,2%) | 11 | 10 | 5 |

Los 11 que abrieron con evolución quedaron en el pool (lugar mediano 1) y dejaron 2,27
hijos-equivalentes, contra 0,99 del promedio. Desde más de 400 px llegan a < 25 px 15 de 3.102 con
evolución (abrieron 2) y 5 de 3.140 sin ella (1).

**El criterio de la brújula** (generaciones 11 a 15, camino hacia la puerta − hacia el control, con
evolución / sin ella; "sí" si con evolución es mayor):

| Semilla | C deslizando | | B deslizando (control, sin recompensa) | |
|---|---|---|---|---|
| 1 | −0,038 / −0,012 | no | −0,025 / −0,012 | no |
| 2 | +0,013 / +0,004 | sí | +0,002 / +0,004 | no |
| 3 | −0,014 / −0,034 | sí | −0,019 / −0,034 | sí |
| 4 | +0,012 / −0,004 | sí | +0,004 / −0,004 | sí |
| 5 | −0,014 / −0,017 | sí | −0,015 / −0,017 | sí |
| **Criterio** | **4 de 5** | | **3 de 5** | |
| Grupo: puerta / control, con evolución | 0,172 / 0,180 | | 0,186 / 0,197 | |
| Grupo: puerta / control, sin evolución | 0,085 / 0,097 | | 0,085 / 0,097 | |

**La sensibilidad del giro** (rad/tick; un seguidor de brújula, 0,143), promedio por agente:

| | Brújula, gens 1-5 | Brújula, gens 11-15 | Comida, gens 1-5 | Comida, gens 11-15 | Agentes con > 0,02 a la brújula, gens 11-15 |
|---|---|---|---|---|---|
| C deslizando, con evolución | +0,0018 | +0,0045 | +0,0013 | +0,0028 | 23% |
| B deslizando, con evolución | +0,0004 | +0,0013 | +0,0015 | +0,0026 | 18% |
| Sin evolución (la misma en los dos) | +0,0000 | +0,0014 | +0,0008 | +0,0010 | 20% |

Con evolución, más que su línea base en las gens 11-15: a la brújula, 3 de 5 semillas en los dos; a la
comida, 2 de 5 (C) y 4 de 5 (B). Por agente, la sensibilidad a la brújula va de −0,055 a +0,057 (p5 a
p95; |promedio| 0,021), igual con evolución y sin ella, en las gens 1-5 y en las 11-15.

**La selección** (dentro de cada generación, correlación de rangos con el fitness: mediana entre las
75 generaciones, y % con r > 0):

| | C deslizando, con evolución | C deslizando, sin evolución | B deslizando, con evolución |
|---|---|---|---|
| Sensibilidad a la brújula | +0,032 (63%) | −0,027 (43%) | −0,009 (49%) |
| Sensibilidad a la comida | +0,041 (64%) | −0,009 (45%) | +0,032 (61%) |
| Camino hacia la puerta | +0,566 (100%) | +0,621 (100%) | +0,517 (100%) |
| Camino hacia el control | +0,567 (100%) | +0,586 (100%) | — |
| Sensibilidad a la brújula → camino hacia la puerta / el control | +0,152 / +0,047 | +0,056 / +0,005 | — |

Por quintil de sensibilidad a la brújula dentro de la generación (con evolución, gens 1 a 14), el
aporte a la generación siguiente va de 0,90 a 1,11 en el C deslizando y de 0,89 a 1,07 en el B
deslizando, sin orden (el quintil más alto, 0,97 y 0,91), y el % en el pool de 52% a 67%.

**Qué mueve el fitness** (B deslizando, con evolución; por término: promedio, desvío dentro de la
generación y correlación de rangos con el fitness, medianas):

| Término | Gens 1-5 | Gens 11-15 | Sin evolución, gens 11-15 |
|---|---|---|---|
| Supervivencia | 8,7 · 1,2 · +0,39 | 9,1 · 1,2 · +0,29 | 8,9 · 1,4 · +0,36 |
| Comida | 2,7 · 6,0 · +0,64 | 4,6 · 7,0 · +0,73 | 2,0 · 5,2 · +0,59 |
| Exploración | 5,1 · 5,5 · +0,85 | 8,7 · 5,3 · +0,64 | 4,1 · 5,1 · +0,86 |
| Anti-círculo | 5,9 · 6,6 · +0,83 | 9,2 · 6,4 · +0,57 | 5,0 · 6,6 · +0,84 |
| Agua | −0,7 · 2,2 · −0,12 | −1,4 · 3,4 · +0,03 | −0,5 · 2,2 · −0,15 |

El puzzle (abrir la puerta, 12) vale 0 en casi todos. En el C deslizando, el término de acercarse
suma 0,69 en promedio con evolución (desvío dentro de la generación, 1,16; sin evolución, 0,40 y 0,94),
en un fitness con un desvío de ~15. Los que llegan a < 50 px sin abrir tienen +13,4 de fitness sobre el
resto de su generación en el C deslizando y +10,9 en el B (mediana entre generaciones; lugar mediano 14
y 16 de 60).

**El giro** (B deslizando): giran en el 48% de los ticks, 0,024 rad/tick en promedio, con evolución y
sin ella (0,023), en las gens 1-5 y en las 11-15. Lo que la evolución cambia es avanzar: de 30% a 58% de
los ticks (sin evolución, 24%). En las gens 11-15 con evolución, el que más gira tiene menos
anti-círculo (−0,33) y apenas más fitness (+0,09).

**Si el término de acercarse pesara más** (sobre los datos del C deslizando, con el mismo
comportamiento: solo cambia el fitness; el término se reconstruye con su fórmula, con el camino y los
golpes de la medición):

| Peso de acercarse | 10 (hoy) | 20 | 40 | 60 | 100 |
|---|---|---|---|---|---|
| Sensibilidad a la brújula ↔ fitness | +0,032 | +0,040 | +0,047 | +0,060 | +0,075 |
| Uso (puerta − control) ↔ fitness | −0,023 | −0,014 | +0,010 | +0,030 | +0,050 |

**Lectura.**

1. **La puerta: no.** Criterio del ítem 5, 0 de 5. Con la llave dada, la evolución la abre como el
   azar (11 contra 10; en las gens 11-15, 3 contra 5). Sumarle la recompensa al B deslizando no ayudó:
   abre 11 en lugar de 17, llegan menos a < 25 px (53 contra 76) y comen menos (0,93 contra 1,06
   manzanas por agente). Con 5 semillas, que reste no está probado; que no suma, sí.
2. **La brújula, por el criterio fijado: sí, en el mínimo, 4 de 5; pero no la aprenden.** Los márgenes
   van de 0,003 a 0,020, y en el grupo es +0,004, cuando el camino hecho subió +0,087. Sin la
   recompensa (B deslizando), la misma cuenta da 3 de 5: la recompensa cambió una semilla. Si la
   evolución no usara la brújula para nada, 4 o más de 5 sale por azar 6 veces de 32 (19%). La medida
   directa no lo acompaña: con evolución, la sensibilidad a la brújula es +0,0045 rad/tick en las gens
   11-15, el 3% de un seguidor, más que la línea base en 3 de 5 semillas; y los agentes que giran hacia
   ella con más de 0,02 siguen siendo 1 de cada 5, como en cerebros al azar.
3. **No aprenden a girar hacia nada, tampoco hacia la comida.** La sensibilidad a la comida queda en
   +0,003 con evolución, como la de la brújula. Lo que la evolución aprende es a avanzar más (de 30% a
   58% de los ticks) y a caminar más y más derecho: comen más porque recorren más, no porque giren hacia
   las manzanas. "Aprende a comer", en los experimentos, quiere decir que come más.
4. **Hay variación para seleccionar, y sirve un poco, pero la selección no la ve.** En cada generación
   hay agentes que giran hacia la brújula y agentes que giran al revés (±0,055), y los que giran hacia
   ella se acercan más a la puerta (+0,15 con evolución; hacia el control, +0,05). Pero acercarse a la
   puerta no paga más que acercarse a cualquier lado: el camino hacia la puerta y hacia el control se
   correlacionan igual con el fitness (+0,57). La sensibilidad a la brújula y el fitness, +0,03 (C) y
   −0,01 (B); por quintil, el mismo aporte y el mismo pool.
5. **Por qué no paga: el fitness premia caminar y comer, y la brújula pesa 0,7.** El desvío del
   fitness dentro de la generación (~15) lo hacen la comida (7), el anti-círculo (6) y la exploración
   (5), y los dos últimos pagan caminar hacia cualquier lado. El término de acercarse da como mucho 5
   por recorrer todo el camino a la puerta y en promedio 0,7. Aun con peso 100 en lugar de 10, con el
   comportamiento de hoy, la sensibilidad a la brújula se correlacionaría +0,075 con el fitness: la
   brújula mueve poco dónde termina cada agente, que depende sobre todo de dónde nace y cuánto camina.
6. **Girar ya tiene un costo:** giran casi la mitad de los ticks, con un sesgo propio (0,024 rad/tick)
   del tamaño de lo que la brújula cambia el giro (±0,02). Girar más baja el anti-círculo, que premia
   la rectitud: el término juega en contra de doblar hacia cualquier objetivo.

**Qué sugiere** (para decidir; esta sesión no tocó código de la simulación):
- **Más presión selectiva, sola, no:** el gradiente de la brújula sobre el fitness es ~0; más presión
  empujaría más fuerte lo que hoy se selecciona, caminar y comer.
- **Un sensor de obstáculos, tampoco por ahora:** el cuello no es esquivar (deslizando, un seguidor
  llega en el 50%), es que nadie gira hacia la brújula.
- **Dos causas posibles, que estos datos no separan:** que el fitness no lo pida (lo de arriba) o que el
  aprendiz no lo encuentre (en un cerebro al azar la brújula es 1 de 11 entradas con la misma escala
  de pesos; su efecto en el giro es del tamaño del sesgo; la mutación mueve 0,1 por peso; son 15 a 30
  generaciones). El paso siguiente que propongo es un **laboratorio de la brújula** que las separe: el C
  deslizando con solo acercarse pagando (comida, exploración, anti-círculo y supervivencia en 0), desde
  un script de `mediciones/` que fija esos pesos antes de llamar a `main.main()`, sin tocar `src/`. Si
  ahí la sensibilidad sube clara sobre la línea base, el aprendiz puede y lo que falta es rebalancear el
  fitness (medido); si ni así sube, lo que falta está en el aprendiz (la mutación, la población, las
  generaciones o cómo entra la brújula a la red). Con un criterio con tamaño mínimo, no solo K de N
  ([LEC-018](../operations/LECCIONES_APRENDIDAS.md)).

---

<a id="laboratorio-brujula"></a>

## Laboratorio de la brújula: si solo paga acercarse, ¿aprenden a girar hacia ella? (2026-11-16)

**La pregunta** (sugerida por la [medición de la brújula](#brujula-c-deslizando)): si seguir la brújula
es lo único que paga, ¿la evolución aprende a girar hacia ella? Separa dos causas posibles: que el
fitness no lo pida (hoy pagan la comida, el anti-círculo y la exploración, y acercarse pesa 0,7) o
que el aprendiz (la red y el genético) no lo encuentre. Sin cambios en `src/`, `main.py` ni
`config.py`.

**Diseño.** [`mediciones/medir_puerta.py`](../../mediciones/medir_puerta.py) con el argumento
`laboratorio`: antes de `main.main()` pone en 0 `FITNESS_FOOD`, `FITNESS_EXPLORATION`,
`FITNESS_ANTI_CIRCLE`, `FITNESS_SURVIVAL`, `TREE_CUT_REWARD`, `HUT_CUT_REWARD` y `WATER_PENALTY_MAX`, y
sube `CURRICULO_HASTA_GENERACION` a 30, así la brújula apunta a la puerta las 30 generaciones. Pagan
solo acercarse y el puzzle. Comer sigue dando energía: deja de pagar, no de servir.

**Criterio, fijado antes de medir** ([LEC-018](../operations/LECCIONES_APRENDIDAS.md): tamaño mínimo y
K de N):
- **Aprende a girar hacia la brújula:** en las últimas 5 generaciones, la sensibilidad promedio a la
  brújula con evolución es ≥ 0,02 rad/tick (1/7 de un seguidor) y mayor que su línea base, en 4 de 5
  semillas.
- **Secundario:** (camino a la puerta − camino al control) con evolución supera al de la línea base por
  al menos 0,05, en 4 de 5 semillas.
- **Lectura acordada:** si se cumple, el aprendiz puede y falta rebalancear el fitness; si no, lo que
  falta está en el aprendiz, y se mide antes de proponer (¿la sensibilidad sube algo?, ¿la selección
  elige a los que más giran hacia la brújula?, ¿los hijos la heredan?).

**Salvedad, declarada antes de medir:** la puerta no se mueve en toda la corrida (`world.reset_food`
regenera los obstáculos y guarda las fortalezas), la llave roja (el control) se sortea en cada
generación, y la red ve x, y y el rumbo absoluto (sensores 5 a 7). Una ruta aprendida de memoria
subiría el secundario sin usar la brújula. El principal no tiene ese problema: mide solo el sensor 9.

**Cómo se corrió.**
1. **El laboratorio:** `medir_puerta.py` con `acercarse deslizar laboratorio`, semillas 1 a 5, con
   evolución y sin ella, 30 generaciones, 10 a la vez: 15 min.
2. **El control C30, agregado después de ver el laboratorio** (desvío del diseño, abajo): lo mismo con
   `acercarse deslizar curriculo30`, el C deslizando con su fitness de siempre y el currículo hasta la
   30. 15 min.
3. El análisis, con [`mediciones/analizar_brujula.py`](../../mediciones/analizar_brujula.py) sobre cada
   carpeta: ahora toma las generaciones de la carpeta y mide en las 1-5, las 11-15 y las últimas 5;
   imprime el criterio del laboratorio, cuántos agentes cobran algo y la herencia.

**Qué se sumó a la medición** (sin consumir azar): el origen de cada agente (élite, copia, cruce o
inmigrante) y el id de sus padres, para medir si los hijos heredan la sensibilidad; el argumento
`curriculo30`; y la columna `curriculo_hasta`.

**Desvío del diseño: el control C30.** En las generaciones 1-15 el laboratorio difiere del C deslizando
solo en el fitness, y ahí la sensibilidad no subió (0,0033 contra 0,0045). Subió en las 16-30, donde
difiere en dos cosas: el fitness y el currículo extendido. Para separarlas, el C30 cambia solo el
currículo. Su criterio, fijado antes de correrlo: la subida es por el fitness si en las gens 26-30 la
sensibilidad con evolución del laboratorio supera a la del C30 en 4 de 5 semillas y el promedio del C30
queda por debajo de la mitad del laboratorio; si llega a la mitad o más, las generaciones de más explican
una parte o todo.

**Controles.**
- **Las 20 corridas terminaron con `MEDICION inconsistencias=0`** (las 20 líneas contadas, LEC-017).
  En el laboratorio eso incluye que los términos `f_*` sumen el fitness con los pesos del laboratorio y
  que supervivencia, comida, exploración, anti-círculo, agua y cortes den 0 en cada agente.
- **El laboratorio sin evolución, gens 1-15, es el C deslizando sin evolución**
  (`results/experimento_20261116-105457`) salvo `fitness_*`: 0 celdas distintas en las 5 semillas. La
  gen 1 con evolución, también (los mismos cerebros al azar en el mismo mapa).
- **El C30, gens 1-15, es byte a byte el C deslizando,** con evolución y sin ella (10 de 10): hasta la 15
  no cambia nada. Sin evolución, en las 30 generaciones, es el laboratorio salvo `fitness_*` (0 celdas) y
  con la misma sensibilidad agente por agente: el fitness no cambia lo que hacen los cerebros al azar, y
  la línea base sirve para los dos.
- **La medición reproduce la publicada:** la sensibilidad del C30 en las gens 1-5 y 11-15 (+0,0018 y
  +0,0045) y la de sin evolución (+0,0000 y +0,0014) son las de la [medición de la
  brújula](#brujula-c-deslizando).

Los `agentes_*.csv` quedaron en el scratchpad de la sesión, que no sobrevive: se regeneran con
`medir_puerta.py` desde el commit de esta sesión. Los SHA-256 de los `corrida_*.csv`, para comprobar que
la regeneración da las mismas corridas (LEC-011):

<details><summary>SHA-256 de las 20 corridas</summary>

| Semilla | Laboratorio, con evolución | Laboratorio, sin evolución | C30, con evolución | C30, sin evolución |
|---|---|---|---|---|
| 1 | `1d55ba5a82e1dd84737b822113d800a2c6836cc58df662e7be9e0e125ecac900` | `145912a0f0d78c67e9ec84a88497781440644571a450e092b1eade22adfc1c2f` | `32778f807eb7476309385053c34e891c2b93e48a4299e173c19498f167224874` | `80d0e840e2be8ca9e8956080f069d6dd339fadc2c3b22ca5dce7fdbdd09c5074` |
| 2 | `3e7e8127d9090187550d4597d7ce2bf475879936de2cd2612cd478e6ff63fc4b` | `a7913b8e66542343cdb12281573ec3aa75fad95f9d4348617080db5458b1b1c2` | `f57eb9cb92efdf9567885dd59340b778ac65508540aecb8ca8b110529fb11615` | `92a0294bf736b6bc3d40d102dfedaded37d24857d661ea49ec30c9803589a501` |
| 3 | `bd53a4078b2baf3db22960624321f3e365608a6fabbb3d270545d00a4802096a` | `850417627045a5717b0967e8e9289cbd4772b7d600c1f573cf0b154be2e7913e` | `a5582519e5c4616037d35bda7182312c1eb31fe450b8d87b53b9041a10a6bc69` | `089f47c36078ddde9ad534983992eff7ae287b0789f6389ab0c787b06e20ba31` |
| 4 | `fa312fde94f350fd8aa262517c5137ccb4953b95bb05df46e2ecbe49569b6ad3` | `2450d60c8aaa2afdf983bffa1654cdebd5e7e7b7da4b14dc19188a76259c5608` | `279af2cf22cf07766c7e48a4e96cc6aaa18c49cb46197277e10162063a037055` | `5550064f5dcb6df4ead6063d7f742213c55c9cf543b4278a7f6637a64eda0098` |
| 5 | `29cd62a9eda1b8faecf2dbca26fe80114319037576061d2baaa003fc98f0a4a0` | `3b1d94feea5626eaed6be8752803d668a0e2543967fe666ca0d66779f4aa26d4` | `2f6d72004ee54927481d1b8c3cbd75ef7320e6842faf145cc58fff163d8fe112` | `6d4ea3695b84fa67a205039610de7880bd369c7e38a2ce50e077c29acba37541` |

</details>

### El criterio

Gens 26-30, por semilla (rad/tick; "sí" si cumple):

| Semilla | Sensibilidad con / sin evolución | Principal | Uso con − sin | Secundario | C30: sensibilidad con evolución | C30: uso con − sin |
|---|---|---|---|---|---|---|
| 1 | +0,0099 / +0,0022 | no | −0,017 | no | −0,0063 | −0,108 |
| 2 | +0,0058 / +0,0001 | no | +0,008 | no | +0,0044 | +0,088 |
| 3 | +0,0297 / +0,0017 | sí | +0,122 | sí | +0,0033 | +0,035 |
| 4 | +0,0277 / +0,0012 | sí | +0,090 | sí | −0,0013 | +0,032 |
| 5 | +0,0197 / −0,0025 | no (0,0197) | +0,057 | sí | +0,0121 | +0,044 |
| **Criterio** | | **2 de 5** | | **3 de 5** | | |

**Aprende a girar hacia la brújula: no, por el criterio fijado** (pide 4 de 5 en los dos). Con evolución,
la sensibilidad supera a su línea base en las 5 semillas, pero en 3 no llega al tamaño mínimo.

**El control C30, por su criterio: la subida es por el fitness.** El laboratorio supera al C30 en 5 de 5
semillas, y el C30 queda en +0,0024 de promedio, por debajo de la mitad del laboratorio (+0,0093 de
+0,0186), y cerca de la línea base (+0,0005).

### Cuánto sube, y cuándo

Sensibilidad a la brújula, promedio por agente | a la comida (el control) | % de agentes con más de 0,02
a la brújula:

| | Gens 1-5 | Gens 11-15 | Gens 16-20 | Gens 21-25 | Gens 26-30 |
|---|---|---|---|---|---|
| Laboratorio, con evolución | +0,0040 · +0,0019 · 21% | +0,0033 · +0,0015 · 22% | +0,0066 · −0,0050 · 24% | +0,0092 · −0,0004 · 27% | **+0,0186** · +0,0042 · **39%** |
| C30, con evolución | +0,0018 · +0,0013 · 21% | +0,0045 · +0,0028 · 23% | +0,0076 · +0,0027 · 26% | +0,0065 · +0,0028 · 23% | +0,0024 · +0,0023 · 18% |
| Sin evolución (la misma en los dos) | +0,0000 · +0,0008 · 18% | +0,0014 · +0,0010 · 20% | +0,0011 · −0,0007 · 19% | +0,0033 · −0,0000 · 22% | +0,0005 · +0,0004 · 19% |

Por generación, el laboratorio sube desde la 16 y sigue subiendo al final: +0,0140 en la 24, +0,0164 en
la 28, +0,0228 en la 29 y **+0,0277 en la 30** (1/5 de un seguidor). En las gens 11-15, para comparar con
el C deslizando: +0,0033 contra +0,0045, más que la línea base en 4 de 5 semillas; el criterio "usa la
brújula" de la medición anterior da 2 de 5 (el C deslizando, 4 de 5).

### Por qué sube en uno y no en el otro

| | Laboratorio | C30 |
|---|---|---|
| Selección: sensibilidad a la brújula ↔ fitness dentro de la generación (Spearman, mediana; % con r > 0), gens 1-15 | +0,122 (80%) | +0,032 (63%) |
| Ídem, gens 16-30 | **+0,245 (92%)** | +0,019 (52%) |
| Aporte a la generación siguiente por quintil de sensibilidad, Q1 → Q5, gens 16-29 | 0,80 · 0,91 · 1,01 · 1,08 · 1,17 | 1,02 · 1,06 · 0,93 · 0,97 · 0,99 |
| Herencia en el cruce: pendiente hijo ↔ promedio de los padres, gens 1-15 / 16-30 | 0,20 / 0,45 | 0,22 / 0,43 |
| Herencia en la copia (un padre, con mutación o no), gens 1-15 / 16-30 | 0,67 / 0,79 | 0,65 / 0,69 |
| Élite (el mismo cerebro, en otro mapa): el techo de lo que se puede heredar, gens 1-15 / 16-30 | 0,54 / 0,72 | 0,57 / 0,62 |

Sin evolución, la correlación sensibilidad ↔ fitness es +0,056 y +0,067 en el laboratorio: los cerebros
al azar que giran hacia la brújula se acercan más, y con solo acercarse pagando eso se ve en el fitness.
En el cruce entran el 95% de los hijos (`CROSSOVER_RATE`), y la copia el 5%.

### Qué más cambia

| | Laboratorio, con evolución | C30, con evolución | Sin evolución |
|---|---|---|---|
| Agentes que cobran algo (fitness > 0), gens 1-5 / 11-15 / 26-30 | 43% / 59% / 82% | 100% (cobran todos) | 33% / 36% / 35% (laboratorio) |
| Giran (% de ticks) · giro medio · avanzan, gens 26-30 | 68% · 0,035 · 74% | 42% · 0,021 · 88% | 47% · 0,023 · 24% |
| Llegan a < 25 px de la puerta / la abren, gens 16-30 | 161 / 22 | 185 / 28 | 44 / 9 |
| Ídem, gens 26-30 | 85 / 13 | 56 / 8 | 21 / 2 |
| Criterio del ítem 5 (la puerta) en las 26-30 | 1 de 5 | 1 de 5 | — |

En el C30, en las gens 26-30, el que más gira tiene menos anti-círculo (−0,64), y giran menos que al
principio; en el laboratorio, sin ese término, giran más.

### Lectura

1. **El criterio fijado no se cumple:** principal 2 de 5 y secundario 3 de 5. Por la lectura acordada,
   lo que falta está en el aprendiz; lo de abajo dice que falta también en el fitness.
2. **El fitness es el primer bloqueo.** Con el fitness de hoy y las mismas 30 generaciones (C30), la
   selección no ve la brújula (+0,02 a +0,03) y la sensibilidad no sube (+0,0024, como la línea base).
   Con solo acercarse pagando, la selección la ve (+0,12 y +0,25; el quintil que más gira deja 1,17
   hijos contra 0,80 del que menos) y la sensibilidad sube en las 5 semillas, a +0,0186 en las 26-30 y
   +0,0277 en la 30, el doble de agentes que la línea base con más de 0,02 (39% contra 19%).
3. **El aprendiz puede, pero lento.** En 30 generaciones llega al 13% de un seguidor en promedio
   (19% en la 30) y sigue subiendo; arranca recién después de la 15, aunque la selección ya la veía
   (+0,12). Lo que lo frena se ve en la herencia, que es la misma con los dos fitness: el cruce uniforme
   peso a peso, en el 95% de los hijos, pasa al hijo 0,2 de la sensibilidad de los padres al principio y
   0,45 al final, cuando la población ya se parece; una copia pasa ~0,65 a 0,8, cerca del techo (la élite,
   el mismo cerebro en otro mapa, 0,54 a 0,72). Y la señal llega por pocos: en las gens 1-5 cobra algo el
   43% de los agentes; el resto empata en 0 y entra al pool por el orden de la lista.
4. **La comida, el control, casi no se mueve** (+0,0042 en el laboratorio, +0,0023 en el C30): lo que
   sube en el laboratorio es la brújula, cuatro veces más.
5. **La puerta, no:** el criterio del ítem 5 da 1 de 5 en los dos. En las 26-30 el laboratorio llega
   (85) y abre (13) más que el C30 (56 y 8) y que la línea base (21 y 2); en las 16-30, el C30 llega más
   (185 contra 161) sin girar hacia la brújula: camina más (avanza el 88% de los ticks).
6. **El secundario no mide la brújula solo, como advertía la salvedad.** En el laboratorio el uso sube
   en las semillas donde sube la sensibilidad (3, 4 y 5); pero en el C30 sube en 4 de 5 (+0,03 a +0,09)
   con la sensibilidad en ~0. La puerta fija y la llave roja que se mueve dejan subir el uso por otro
   camino (una ruta de memoria con x, y y el rumbo, o caminar más hacia el lado de la fortaleza). Se lee
   junto con la sensibilidad.

**Qué sugiere** (para decidir; esta sesión no tocó la simulación):
- **Rebalancear el fitness solo no alcanza:** aun con acercarse como única paga, 30 generaciones no
  llegan al criterio. Tiene sentido junto con un aprendiz más rápido.
- **Primero, medir el freno del aprendiz** con el laboratorio, desde `mediciones/` y sin tocar `src/`:
  (a) **menos cruce** (`CROSSOVER_RATE` 0,5 o 0,2: más hijos por copia y mutación, que heredan ~0,7 en
  lugar de ~0,2 a 0,45); si sube más rápido que el laboratorio, el freno es el cruce. (b) **Más
  generaciones** (60): si sigue subiendo y pasa el criterio, el aprendiz llega, lento. (a) es otra tanda
  de 15 min; (b), de ~1 h.
- **Después, el rebalance, medido como este laboratorio:** el C deslizando con el currículo hasta la 30,
  contra el C30, con el cambio del aprendiz que haya salido de (a) o (b). Dos niveles: el chico,
  acercarse más pesado (40 en lugar de 10) y el anti-círculo más liviano (9 en lugar de 18); y el grande,
  exploración y anti-círculo en 0 con la comida como está (sale lo que paga caminar hacia cualquier
  lado). El chico probablemente no alcance: la [reconstrucción de la medición
  anterior](#brujula-c-deslizando) da, con acercarse a 100, una correlación sensibilidad ↔ fitness de
  +0,075, menos que la del laboratorio en sus gens 1-15 (+0,12). Criterio a fijar antes, por ejemplo:
  sensibilidad en las 26-30 por encima de la mitad del laboratorio y del C30 en 4 de 5 semillas, sin
  perder manzanas por agente contra el C30.
- **La puerta fija** se anota aparte ([mejoras futuras](../product/mejoras_futuras.md)): una medida de
  "usa la brújula" que compara caminos sirve con un control que también quede fijo, o con fortalezas que
  se muevan.

---

<a id="laboratorio-menos-cruce"></a>

## El laboratorio de la brújula con menos cruce (2026-11-16)

**La pregunta** (sugerida por el [laboratorio](#laboratorio-brujula)): con solo acercarse pagando, la
sensibilidad a la brújula sube, pero lento, y la herencia apunta al cruce uniforme peso a peso (95% de
los hijos), que le pasa al hijo 0,2 a 0,45 de la sensibilidad de los padres, contra ~0,7 de una copia.
¿Es el cruce lo que frena? Sin cambios en `src/`, `main.py` ni `config.py`.

**Diseño.** El laboratorio igual, cambiando una sola cosa ([LEC-019](../operations/LECCIONES_APRENDIDAS.md)):
`CROSSOVER_RATE`, fijado desde [`medir_puerta.py`](../../mediciones/medir_puerta.py) con `cruce=X` antes
de `main.main()` (los demás hijos salen por copia de un padre; la mutación, igual). Dos niveles, 0,2 y
0,5, con evolución, semillas 1 a 5: 10 corridas, 10 a la vez, 19,5 min. La línea base sin evolución es la
del laboratorio: sin evolución nunca se cruza. El análisis, `analizar_brujula.py` con las dos carpetas
(ahora lee varias; el cruce es parte de la condición, y la línea base lo ignora).

**Criterio, fijado antes de medir** (LEC-018):
- **El cruce frena:** con cruce 0,2, la sensibilidad a la brújula con evolución en las gens 26-30 supera
  a la del laboratorio (0,95) en 4 de 5 semillas, y su promedio es al menos 1,5 veces el del laboratorio
  (≥ 0,028).
- El 0,5 se informa como punto intermedio, sin criterio propio. Aparte, el criterio del laboratorio
  (≥ 0,02 y más que la línea base, 4 de 5) para cada nivel.
- **Control de la manipulación:** los hijos por cruce tienen que dar ~20% y ~50%, y la herencia promedio
  tiene que subir; si no, el resultado no dice nada del cruce.

**Controles.**
- Las 10 corridas terminaron con `MEDICION inconsistencias=0` (las 10 líneas contadas), y los términos
  que no pagan dieron 0 en cada agente.
- El log de cada corrida dice "Cruce: 20.0%" o "Cruce: 50.0%": el cambio llegó al genético.
- La gen 1 de las 10 es byte a byte la del laboratorio, con su fitness (los mismos cerebros al azar en el
  mismo mapa y con los mismos pesos); la 2 ya difiere, porque el cruce actúa recién en `evolve`.
- El análisis sobre las carpetas del laboratorio y del C30 da lo publicado, más la herencia de todos los
  hijos juntos.
- **La manipulación se cumplió:** hijos por cruce, 19% y 20% con 0,2 y 50% y 49% con 0,5 (gens 1-15 y
  16-30; el laboratorio, 93%); la herencia de todos los hijos juntos sube con menos cruce (tabla de
  abajo).

<details><summary>SHA-256 de las 10 corridas (se regeneran con medir_puerta.py desde el commit de esta sesión)</summary>

| Semilla | Cruce 0,2 | Cruce 0,5 |
|---|---|---|
| 1 | `a4acd120fd230a3174241f41c382900807b3ceb2567a7984b215950878406a61` | `ed5d78672615ef995c63ba143e5c22a99a145bf6e465d4d789efc9c02d29af4b` |
| 2 | `f1a659b70e70bb882e4368c1192d57c55544b3ad8629997a15e48b6939739328` | `7282cf063458d0ce15993995d9886aaee7090a88aeb6bf7d97f8a108c4e31336` |
| 3 | `2e592d2a0decbe223d6344abac1b994d57e2c37719b2c15b53f0c05226ff18dc` | `480aba988720427b881d427f0ba7ace83e112250a8b50a088d1137965189edd2` |
| 4 | `6909f46556b6b4ae5798dabdf16a5551411648a69059cfe62c871c25c9381f44` | `95b44f28aa482e235a319e40cf36cbe3dff14b641326b43a6b421aeb798224c7` |
| 5 | `ff11c1f4243b19dc43e9bee4542bda12d5dbb2437b3c387b6cb937f020917cc5` | `8c674bda325daae79eab0ed4d3efa5db4eae26bd838884393f0ce12df600aef9` |

</details>

### El criterio

Sensibilidad a la brújula con evolución, gens 26-30, por semilla (rad/tick):

| Semilla | Laboratorio (cruce 0,95) | Cruce 0,5 | Cruce 0,2 | Sin evolución |
|---|---|---|---|---|
| 1 | +0,0099 | +0,0720 | +0,1109 | +0,0022 |
| 2 | +0,0058 | +0,0192 | +0,0715 | +0,0001 |
| 3 | +0,0297 | +0,0159 | +0,0535 | +0,0017 |
| 4 | +0,0277 | +0,0051 | +0,0496 | +0,0012 |
| 5 | +0,0197 | +0,0480 | +0,0235 | −0,0025 |
| **Promedio** | +0,0186 | +0,0321 (1,7 veces) | **+0,0618 (3,3 veces)** | +0,0005 |
| Mayor que el laboratorio | — | 3 de 5 | **5 de 5** | |
| Criterio del laboratorio (≥ 0,02 y más que la línea base) | 2 de 5 | 2 de 5 | **5 de 5** | |
| Secundario (uso con − sin ≥ 0,05) | 3 de 5 | 5 de 5 | 5 de 5 | |

**El cruce frena: sí, por el criterio fijado** (5 de 5 y 3,3 veces). Con 0,2, además, se cumple el
criterio del laboratorio, en las 5 semillas. El 0,5 queda en el medio.

### Cuánto sube, y cuándo

Sensibilidad a la brújula, promedio por agente | a la comida | % de agentes con más de 0,02 a la brújula:

| | Gens 1-5 | Gens 11-15 | Gens 16-20 | Gens 21-25 | Gens 26-30 | Gen 30 |
|---|---|---|---|---|---|---|
| Laboratorio (0,95) | +0,0040 · +0,0019 · 21% | +0,0033 · +0,0015 · 22% | +0,0066 · −0,0050 · 24% | +0,0092 · −0,0004 · 27% | +0,0186 · +0,0042 · 39% | +0,0277 |
| Cruce 0,5 | +0,0055 · +0,0035 · 23% | +0,0119 · +0,0032 · 32% | +0,0121 · +0,0072 · 31% | +0,0177 · +0,0143 · 36% | +0,0321 · +0,0187 · 47% | +0,0421 |
| Cruce 0,2 | +0,0071 · +0,0031 · 23% | **+0,0261** · +0,0035 · 43% | +0,0401 · +0,0056 · 58% | +0,0497 · +0,0096 · 70% | **+0,0618** · +0,0159 · **80%** | +0,0657 |
| Sin evolución | +0,0000 · +0,0008 · 18% | +0,0014 · +0,0010 · 20% | +0,0011 · −0,0007 · 19% | +0,0033 · −0,0000 · 22% | +0,0005 · +0,0004 · 19% | −0,0048 |

Con 0,2 arranca temprano: en las gens 11-15 ya es +0,026, más que la línea base en 5 de 5 semillas.

### Por qué

| | Laboratorio (0,95) | Cruce 0,5 | Cruce 0,2 |
|---|---|---|---|
| Hijos por cruce, gens 1-15 / 16-30 | 93% / 93% | 50% / 49% | 19% / 20% |
| Herencia de la sensibilidad, todos los hijos (pendiente hijo ↔ padres), gens 1-15 / 16-30 | 0,26 / 0,48 | 0,54 / 0,68 | **0,70 / 0,76** |
| Ídem, solo los hijos por cruce | 0,20 / 0,45 | 0,24 / 0,57 | 0,64 / 0,82 |
| Selección: sensibilidad ↔ fitness (Spearman, mediana), gens 1-15 / 16-30 | +0,122 / +0,245 | +0,165 / +0,353 | +0,250 / +0,269 |
| Agentes que cobran algo, gens 1-5 / 11-15 / 26-30 | 43% / 59% / 82% | 44% / 70% / 94% | 53% / 86% / 94% |

### La puerta

Gens 16-30, con evolución (sin evolución, la línea base del laboratorio):

| | Llegan a < 25 px | Golpean ahí | ≥ 1 golpe que contó | La abren | Ticks a < 25 px (mediana) | % de ticks golpeando (todos) | Criterio del ítem 5, gens 26-30 |
|---|---|---|---|---|---|---|---|
| Laboratorio (0,95) | 161 | 84 | 75 | 22 | 29 | 32% | 1 de 5 |
| Cruce 0,5 | 334 | 152 | 143 | 77 | 42 | 20% | **3 de 5** |
| Cruce 0,2 | **910** | 104 | 102 | 48 | 116 | 15% | 1 de 5 |
| Sin evolución | 44 | 24 | 22 | 9 | 53 | 35% | — |

### Lectura

1. **El cruce era el freno del aprendiz.** Con cruce 0,2, la sensibilidad a la brújula es 3,3 veces la del
   laboratorio en las gens 26-30, mayor en las 5 semillas, y pasa el criterio del laboratorio en las 5:
   gira hacia la brújula el 43% de lo que gira un seguidor, y el 80% de los agentes lo hace con más de 0,02
   (sin evolución, el 19%). Con 0,5 queda en el medio: hay dosis-respuesta.
2. **El mecanismo es la herencia.** Con menos cruce, los hijos heredan 0,70 de la sensibilidad en las gens
   1-15, contra 0,26; hasta los hijos por cruce heredan más (0,64), porque la población sale casi toda de
   copias y los padres se parecen. Con la herencia alta, la misma selección (+0,12 a +0,25) mueve la
   población desde temprano.
3. **La comida, el control, sube también, menos:** +0,0159 con 0,2 (un cuarto de la brújula) y +0,0187
   con 0,5. La comida no paga en el laboratorio, pero comer da energía para seguir acercándose, o la red
   generaliza (los sensores 3 y 9 tienen el mismo formato). Lo que más sube es la brújula.
4. **El cuello de la puerta pasa a ser golpear.** Con 0,2 llegan a la puerta 20 veces más que sin
   evolución y se quedan más (116 ticks de mediana), pero golpean ahí 104 de 910 y la abren 48. La
   evolución bajó el golpe en todo el recorrido (15% de los ticks, contra 35% sin evolución): golpear
   cuesta energía (`HIT_ENERGY_COST`) y paga solo al lado de la puerta, y la red no aprendió todavía a
   golpear solo ahí. Con 0,5 llegan menos y golpean más: la abren más (77) y el criterio del ítem 5 da 3 de
   5, el mejor hasta ahora, sin ser 4.
5. **Todo esto es el laboratorio:** solo acercarse y el puzzle pagan. Con el fitness del juego (el C30),
   la selección no ve la brújula (+0,02); menos cruce sube la herencia, pero sin selección no hay qué
   heredar. Falta medirlo.

**Qué sugiere** (para decidir; esta sesión no tocó la simulación):
- **El laboratorio de 60 generaciones ya no hace falta:** con menos cruce, el aprendiz llega en 30.
- **Lo siguiente, menos cruce en el juego, medido en dos pasos** (una cosa por vez, LEC-019): (a) el C30
  con cruce 0,2 y el fitness de siempre, contra el C30: si la sensibilidad no sube, el fitness sigue siendo
  el bloqueo; (b) el rebalance de [mejoras futuras](../product/mejoras_futuras.md) con cruce 0,2. Cada uno,
  una tanda de 15 min, solo con evolución (la línea base es la del laboratorio).
- **`CROSSOVER_RATE` por defecto:** bajarlo en `config.py` cambia todas las corridas y deja atrás las de
  referencia, como deslizar. Lo decide Fer, con una medición en el juego (comer, caminar, la llave) como la
  de deslizar.
- **Golpear en la puerta, el cuello nuevo:** medir antes de cambiar nada por qué baja el golpe (su costo
  de energía contra lo que paga) y si la red lo condiciona a la distancia al paso (sensor 11), con una
  sensibilidad como la de la brújula.

---

<a id="menos-cruce-juego"></a>

## Menos cruce en el juego, con su fitness (2026-11-16)

**La pregunta** (sugerida por el [laboratorio con menos cruce](#laboratorio-menos-cruce)): en el
laboratorio, bajar el cruce hizo que la red aprendiera la brújula. ¿Alcanza con eso en el juego, con el
fitness de siempre, o el fitness sigue siendo el bloqueo? Sin cambios en `src/`, `main.py` ni
`config.py`.

**Diseño.** El C30 (C deslizando con el currículo hasta la 30, el control del
[laboratorio](#laboratorio-brujula)) cambiando una sola cosa (LEC-019): `cruce=0.2`. 5 corridas con
evolución, semillas 1 a 5, 5 a la vez: 12 min. La línea base sin evolución es la del C30 (nunca se cruza).
El análisis, `analizar_brujula.py` con las carpetas del C30 y de esta tanda.

**Criterio, fijado antes de medir** (gens 26-30):
- **Aprende en el juego con menos cruce:** sensibilidad a la brújula con evolución ≥ 0,02 y mayor que la
  línea base, en 4 de 5 semillas.
- **Sube algo:** mayor que el C30 (cruce 0,95) en 4 de 5 semillas y promedio ≥ 0,0093 (la mitad del
  laboratorio, el umbral del control C30).
- Si ninguno, el fitness sigue siendo el bloqueo y menos cruce solo no alcanza.
- Control de la manipulación: ~20% de hijos por cruce y más herencia que el C30.

**Controles.** Las 5 corridas terminaron con `MEDICION inconsistencias=0` (las 5 líneas contadas) y su log
dice "Cruce: 20.0%". La gen 1 de las 5 es byte a byte la del C30; la 2 ya difiere. Hijos por cruce: 19% y
20% (gens 1-15 y 16-30). SHA-256 de las corridas, de la semilla 1 a la 5 (se regeneran con
`medir_puerta.py ... curriculo30 cruce=0.2` desde el commit de esta sesión):
`54ab8cc3df1227884247a29b3ba079108b122959b710c0387ab3ce59fc3d9c15`,
`431d73fbdf7b05c973c94f5550fba79ad520329ad66df25ab4110f6d05605a9e`,
`0339ec31df26de4975371f54da01f238e3148f10613036a248435c6f6a3134e5`,
`b3e981907c57b665cdb47cd1d28366d089f48b4de68cb13116920c5b6f39b003`,
`3161db730a8245c94a8f3a07d4cfba8d0882fa8198522c45d3c71de1c72dc832`.

**El criterio** (sensibilidad a la brújula con evolución, gens 26-30, rad/tick):

| Semilla | C30 (cruce 0,95) | C30, cruce 0,2 | Sin evolución |
|---|---|---|---|
| 1 | −0,0063 | +0,0179 | +0,0022 |
| 2 | +0,0044 | −0,0117 | +0,0001 |
| 3 | +0,0033 | +0,0200 (apenas por debajo de 0,02) | +0,0017 |
| 4 | −0,0013 | −0,0115 | +0,0012 |
| 5 | +0,0121 | +0,0304 | −0,0025 |
| **Promedio** | +0,0024 | +0,0090 | +0,0005 |
| Aprende (≥ 0,02 y más que la línea base) | 0 de 5 | **1 de 5** | |
| Sube algo (más que el C30, 4 de 5, y promedio ≥ 0,0093) | | **3 de 5, 0,0090** | |

**Aprende en el juego con menos cruce: no. Sube algo: no** (3 de 5 y 0,0090, por poco).

**Por qué** (con evolución):

| | C30 (cruce 0,95) | C30, cruce 0,2 | Laboratorio, cruce 0,2 |
|---|---|---|---|
| Selección: sensibilidad ↔ fitness (Spearman, mediana), gens 1-15 / 16-30 | +0,032 / +0,019 | −0,027 / +0,025 | +0,250 / +0,269 |
| Herencia de la sensibilidad, todos los hijos, gens 1-15 / 16-30 | 0,27 / 0,46 | 0,62 / 0,64 | 0,70 / 0,76 |

**El juego** (gens 26-30, promedio de las 5 semillas; entre paréntesis, en cuántas el cruce 0,2 supera al
C30):

| | C30 (cruce 0,95) | C30, cruce 0,2 | Sin evolución |
|---|---|---|---|
| Fitness promedio | 40,0 | 41,5 (4 de 5) | 19,6 |
| Manzanas por agente | 1,04 | 1,04 (2 de 5) | 0,30 |
| Distancia recorrida (px) | 1.221 | 1.077 | 328 |
| Edad (ticks) | 974 | 987 | 891 |
| Criterio del ítem 5 (la puerta) | 1 de 5 | 1 de 5 | — |

**Lectura.**
1. **Con el fitness del juego, menos cruce no alcanza:** la herencia sube como en el laboratorio (de 0,27
   a 0,62), pero la selección no ve la brújula (−0,03 y +0,03, como el C30), así que no hay nada que
   heredar hacia ese lado. Sin selección, la sensibilidad se mueve para los dos lados: dos semillas
   terminan en −0,012, girando al revés de la brújula, y tres por arriba; el promedio queda en +0,009.
2. **El fitness es el bloqueo,** como decía el [laboratorio](#laboratorio-brujula); el cruce era el freno
   cuando el fitness sí la pedía. Hacen falta las dos cosas.
3. **En el juego, menos cruce no empeora nada visible:** el mismo fitness (+1,5) y las mismas manzanas,
   camina un 12% menos y vive un poco más. No mide la llave roja (con el currículo hasta la 30 nacen con
   ella), y es una sola variante: para la decisión de `CROSSOVER_RATE` por defecto, falta la medición del
   juego completo.

**Qué sugiere** (para decidir; esta sesión no tocó la simulación):
- **Lo siguiente es el rebalance con cruce 0,2,** contra este C30 con cruce 0,2 (una sola cosa cambiada):
  los dos niveles de [mejoras futuras](../product/mejoras_futuras.md), el chico (acercarse 40,
  anti-círculo 9) y el grande (exploración y anti-círculo en 0, la comida como está). `medir_puerta.py`
  todavía no tiene cómo fijar esos pesos sueltos: un argumento más, como `cruce=X`.

---

<a id="rebalance-fitness"></a>

## El rebalance del fitness para la brújula, con menos cruce (2026-11-16)

**La pregunta** (sugerida por [menos cruce en el juego](#menos-cruce-juego)): con cruce 0,2 los hijos heredan la
sensibilidad a la brújula, pero con el fitness del juego la selección no la ve. ¿Alcanza con cambiar los pesos del
fitness para que la vea, sin dejar de comer? Sin cambios en `src/`, `main.py` ni `config.py`.

**Diseño.** El C30 con cruce 0,2 (el C deslizando con el currículo hasta la 30 y `CROSSOVER_RATE` 0,2, la tanda de
[menos cruce en el juego](#menos-cruce-juego)) cambiando una sola cosa (LEC-019): los pesos del fitness, con el
argumento nuevo de [`medir_puerta.py`](../../mediciones/medir_puerta.py), `pesos=NOMBRE:VALOR,...`, que los fija en
`SimulationConfig` antes de `main.main()` (un nombre que `config.py` no tiene corta la corrida). Los dos niveles de
[mejoras futuras](../product/mejoras_futuras.md#aparecido-en-el-laboratorio-de-la-brújula--2026-11-16):
- **Chico,** `pesos=FITNESS_ACERCARSE:40,FITNESS_ANTI_CIRCLE:9`: acercarse de 10 a 40 y anti-círculo de 18 a 9.
- **Grande,** `pesos=FITNESS_EXPLORATION:0,FITNESS_ANTI_CIRCLE:0`: sale lo que paga caminar hacia cualquier lado;
  comida, supervivencia, acercarse y el puzzle quedan como están.

Cada nivel con evolución, semillas 1 a 5. El control (el C30 con cruce 0,2) y la línea base sin evolución (la del
C30: sin evolución nunca se cruza, y el fitness no cambia lo que hacen los cerebros) se regeneran, y sus SHA-256 se
comparan con los publicados (LEC-011): 20 corridas de 30 generaciones, en dos tandas de 10. El análisis,
`analizar_brujula.py`, ahora con los pesos en la condición; las manzanas, del CSV de `main.py`.

**Criterio, fijado antes de medir** (gens 26-30, con evolución; como referencia, el control dio +0,0090 de
sensibilidad promedio, y el laboratorio con cruce 0,2, donde solo paga acercarse, +0,0618):
1. **Aprende la brújula por el rebalance:** en 4 de 5 semillas, la sensibilidad a la brújula es ≥ 0,02 rad/tick
   (el tamaño mínimo del laboratorio), mayor que la línea base y mayor que el control de la misma semilla.
2. **Sin dejar de comer:** manzanas por agente (`manzanas_prom`), promedio de las 5 semillas, al menos el 90% de las
   del control.
3. Un nivel pasa si cumple 1 y 2. Si cumple 1 y no 2, aprende la brújula a costa de comer: se informa así, y no se
   propone para el juego tal cual.
- **Se lee con la selección** (la medida independiente, LEC-018): la correlación sensibilidad ↔ fitness con
  evolución tiene que subir desde la del control (−0,03 y +0,03 en las gens 1-15 y 16-30) hacia la del laboratorio
  (+0,25 y +0,27). Si 1 se cumple sin que suba, no se atribuye al rebalance. La sensibilidad a la comida, al lado.
- **Control de la manipulación:** el log de cada corrida imprime los pesos; en la gen 1 (los mismos cerebros en el
  mismo mapa que el control), el comportamiento es el del control celda a celda, y cada término del fitness es el
  del control por el peso nuevo sobre el viejo, agente por agente; la gen 2 ya difiere.
- La puerta (el criterio del ítem 5) se informa, sin criterio propio: su cuello es golpear.
- **Lo esperado,** por la [reconstrucción](#brujula-c-deslizando): el chico probablemente no alcance.

**Cómo se corrió.** Primero el control y la línea base (10 corridas, 17 min), para comprobar que el script con el
argumento nuevo da lo publicado; después los dos niveles (10 corridas, 17 min). El criterio 1, el 2 y el juego, con un
script de la sesión sobre los CSV, y cruzados con `analizar_brujula.py` (dan lo mismo).

**Controles.**
- **Las 20 corridas terminaron con `MEDICION inconsistencias=0`** (las 20 líneas contadas). Los logs de los niveles
  dicen `PESOS {...}` (5 y 5) y "Cruce: 20.0%" (10); los del control, "Cruce: 20.0%" (5).
- **El control y la línea base son byte a byte los publicados:** 10 de 10 SHA-256 (los de [menos cruce en el
  juego](#menos-cruce-juego) y los del [laboratorio](#laboratorio-brujula)). La medición da lo mismo: el control,
  +0,0090 con las mismas 5 semillas, 41,5 de fitness y 1,04 manzanas; la línea base, la fila sin evolución del
  laboratorio.
- **La manipulación llegó, y solo al fitness:** en la gen 1 de las 10 corridas, el CSV de `main.py` es el del control
  salvo las 4 columnas de fitness, el comportamiento de los 60 agentes es el del control celda a celda, y cada término
  del fitness es el del control por el peso nuevo sobre el viejo, agente por agente (acercarse × 4 y anti-círculo × 0,5
  en el chico; exploración y anti-círculo en 0 en el grande). La gen 2 ya difiere en las 10.
- Un nombre que `config.py` no tiene (`FITNES_ANTI_CIRCLE`) corta la corrida antes de empezar.

<details><summary>SHA-256 de las 10 corridas nuevas (se regeneran con medir_puerta.py desde el commit de esta sesión)</summary>

| Semilla | Chico | Grande |
|---|---|---|
| 1 | `9b287f7de1cf36a8d42658e392214cc70234faa020156934e6410c90e190e341` | `9354fbd0727227fbf6a9504b3a769ec2f9ca737d5881704011eacffadd7d6f60` |
| 2 | `097edc5929995a1b8b227973ff15f76fe62b0982528a3b57e4a8757003737011` | `a155c37676f6aafbcad3511c649c36dc1717ee5f73b1723425a50cc577b14938` |
| 3 | `f65a6350ec07e504d1955808b0e6484ddc68fb17ecccc76899ccc367edb3716a` | `68fd92479019ec5962dc4585ed3f3faf38349b49dc022bd98074326487e2575e` |
| 4 | `fa08a7a14c4aa0d9c0ff42fe5a9b720d0c34407a3876a70cff3dce6708a3a04d` | `0787f0f7b3a7324e770758a9396454bbae1c64bd9a34e93996f04c816e47ccd5` |
| 5 | `cdcd79101754f459b46c971cf25d3d6425fe9a97d7922b192a5c7a250a3d4090` | `498eb3dd37bc3026482986a138698c935d38fda6310af22f941d81bc4dc44c23` |

</details>

### El criterio

Sensibilidad a la brújula con evolución, gens 26-30, por semilla (rad/tick):

| Semilla | Control (C30, cruce 0,2) | Chico | Grande | Sin evolución |
|---|---|---|---|---|
| 1 | +0,0179 | −0,0222 | +0,0166 | +0,0022 |
| 2 | −0,0117 | +0,0027 | **+0,0270** | +0,0001 |
| 3 | +0,0200 | +0,0149 | +0,0127 | +0,0017 |
| 4 | −0,0115 | **+0,0561** | −0,0042 | +0,0012 |
| 5 | +0,0304 | +0,0192 | −0,0483 | −0,0025 |
| **Promedio** | +0,0090 | +0,0141 (1,6 veces el control) | +0,0008 | +0,0005 |
| 1. ≥ 0,02, más que la línea base y más que el control | | **1 de 5** | **1 de 5** | |
| Sin pedir más que el control (el criterio del laboratorio) | 1 de 5 | 1 de 5 | 1 de 5 | |
| Más que el control | | 2 de 5 | 2 de 5 | |
| 2. Manzanas por agente (% del control) | 1,04 | 0,92 (**88%**) | 1,04 (100%) | 0,30 |

**Ninguno de los dos niveles pasa.** El chico no cumple el 1 (1 de 5) ni el 2 (88%, pedía 90%: menos manzanas que el
control en las 5 semillas); el grande cumple el 2, pero no el 1 (1 de 5).

### Cuánto sube, y cuándo

Sensibilidad a la brújula, promedio por agente | a la comida | % de agentes con más de 0,02 a la brújula:

| | Gens 1-5 | Gens 11-15 | Gens 16-20 | Gens 21-25 | Gens 26-30 |
|---|---|---|---|---|---|
| Control | −0,0027 · +0,0037 · 17% | +0,0014 · +0,0084 · 17% | −0,0002 · +0,0153 · 17% | +0,0049 · +0,0167 · 24% | +0,0090 · +0,0229 · 33% |
| Chico | +0,0015 · −0,0002 · 18% | −0,0018 · +0,0032 · 14% | +0,0058 · +0,0083 · 23% | **+0,0137** · +0,0161 · 33% | **+0,0141** · +0,0158 · 36% |
| Grande | +0,0013 · +0,0037 · 18% | +0,0011 · +0,0090 · 18% | −0,0014 · +0,0180 · 23% | −0,0026 · +0,0194 · 20% | +0,0008 · +0,0201 · 22% |
| Sin evolución | +0,0000 · +0,0008 · 18% | +0,0014 · +0,0010 · 20% | +0,0011 · −0,0007 · 19% | +0,0033 · −0,0000 · 22% | +0,0005 · +0,0004 · 19% |

El chico sube desde la 16 y se estanca desde la 22, entre +0,012 y +0,017 por generación (el laboratorio con cruce 0,2,
+0,0618 en las 26-30, seguía subiendo). La comida sube en los tres: en el chico, tanto como la brújula; en el control y
el grande, más.

### Por qué

| | Control | Chico | Grande | Laboratorio, cruce 0,2 |
|---|---|---|---|---|
| Selección: sensibilidad a la brújula ↔ fitness (Spearman, mediana), gens 1-15 / 16-30 | −0,027 / +0,025 | +0,050 / **+0,143** | +0,054 / +0,004 | +0,250 / +0,269 |
| Ídem, a la comida | +0,103 / +0,107 | +0,069 / +0,098 | +0,146 / +0,123 | |
| Aporte a la generación siguiente por quintil de sensibilidad a la brújula, Q1 → Q5, gens 16-29 | 0,92 · 0,99 · 1,01 · 0,96 · 1,09 | 0,81 · 1,07 · 0,92 · 1,05 · 1,11 | 1,02 · 1,05 · 0,95 · 0,97 · 0,98 | |
| Herencia de la sensibilidad, todos los hijos (pendiente), gens 1-15 / 16-30 | 0,62 / 0,64 | 0,66 / 0,84 | 0,59 / 0,78 | 0,70 / 0,76 |
| Acercarse en el fitness, gens 26-30: promedio · desvío dentro de la generación (mediana) · Spearman con el fitness | 1,9 · 1,5 · +0,32 | 9,4 · **6,9** · +0,65 | 1,6 · 1,6 · +0,31 | |
| La comida, ídem | 7,3 · 7,0 · +0,80 | 6,5 · 6,9 · +0,70 | 7,3 · 7,1 · **+0,85** | |
| Giran (% de ticks con la llave) · giro medio (rad/tick), gens 26-30 | 46% · 0,020 | 47% · 0,019 | **73% · 0,042** | |

Sin evolución, el giro es 47% · 0,023.

### La puerta y el juego

Gens 16-30, con evolución (sin evolución, la línea base):

| | Llegan a < 25 px | Golpean ahí | ≥ 1 golpe que contó | La abren (por semilla) | Ticks a < 25 px (mediana) | % de ticks golpeando (promedio por agente) |
|---|---|---|---|---|---|---|
| Control | 162 | 42 | 40 | 12 (0, 2, 0, 1, 9) | 28,5 | 17% |
| Chico | **333** | 105 | 97 | 28 (2, 3, 0, 20, 3) | 32 | 23% |
| Grande | 162 | **89** | 85 | **32** (5, 20, 1, 6, 0) | 29 | 17% |
| Sin evolución | 44 | 24 | 22 | 9 (4, 1, 3, 0, 1) | 52,5 | 35% |

Gens 26-30, promedio de las 5 semillas (entre paréntesis, en cuántas el nivel supera al control):

| | Control | Chico | Grande | Sin evolución |
|---|---|---|---|---|
| Fitness promedio | 41,5 | 41,4 (2 de 5) | 17,0 (0 de 5; sin dos términos, otra escala) | 19,6 |
| Manzanas por agente | 1,04 | 0,92 (0 de 5) | 1,04 (2 de 5) | 0,30 |
| Distancia recorrida (px) | 1.077 | 1.079 (2 de 5) | 1.315 (3 de 5) | 328 |
| Edad (ticks) | 987 | 969 (2 de 5) | 989 (2 de 5) | 891 |
| Agentes con la puerta abierta, por generación | 0,36 | 0,52 (3 de 5) | 1,16 (4 de 5) | 0,08 |
| Criterio del ítem 5 (la puerta) | 1 de 5 | 1 de 5 | 2 de 5 | — |

### Lectura

1. **Ninguno de los dos niveles hace que la brújula se aprenda en el juego,** por el criterio fijado: 1 de 5 cada uno,
   como el control. Lo esperado era que el chico no alcanzara; no alcanza, pero queda más cerca que el grande.
2. **El chico va en la dirección, sin llegar, y paga con comida.** La selección empieza a ver la brújula (+0,14 en las
   gens 16-30, la mitad del laboratorio; el control, +0,03) y el quintil que más gira hacia ella deja 1,11 hijos contra
   0,81 del que menos. La sensibilidad sube desde la 16 y se estanca en ~+0,014 desde la 22: 1,6 veces el control, un
   cuarto del laboratorio. Una semilla aprende como el laboratorio (la 4: +0,056, y abre la puerta 20 veces en las gens
   16-30) y dos quedan cerca del umbral (la 3, +0,015; la 5, +0,019). Acercarse pesa ahora en el fitness como la comida
   (desvío 6,9 cada uno; en el control, 1,5 contra 7,0), y las dos tiran para lados distintos: 12% menos manzanas,
   menos en las 5 semillas. Llegan a la puerta el doble que el control.
3. **El grande no hace que la selección vea la brújula** (+0,05 y +0,00). Sacar lo que paga caminar deja el fitness en
   manos de la comida (Spearman +0,85), y acercarse sigue chico (desvío 1,6). Sin el anti-círculo giran más (73% de los
   ticks, el doble de giro medio), pero no hacia la brújula. No pierde manzanas, y camina más aunque caminar ya no
   pague.
4. **El grande abre la puerta más que el control sin girar hacia la brújula** (32 contra 12 en las gens 16-30; 4 de 5
   semillas en las 26-30; criterio del ítem 5, 2 de 5): llegan los mismos (162), pero golpean ahí más de la mitad (89,
   contra 42). Una semilla pone 20 de las 32. Sin medir por qué; una posibilidad es que, sin el anti-círculo, quedarse
   dando vueltas al lado de la puerta ya no cueste.
5. **Lo que separa al chico del laboratorio es cuánto pesa acercarse contra lo demás.** La selección ve la brújula en
   proporción: el laboratorio (paga solo acercarse) +0,27; el chico (acercarse como la comida) +0,14; el control y el
   grande (acercarse con un desvío de 1,5) ~0. Sacar términos no alcanza si lo que queda no es acercarse.
6. **El camino a la puerta sube más que la sensibilidad, como advertía la salvedad del
   [laboratorio](#laboratorio-brujula).** En el chico, el uso (camino a la puerta − al control) con evolución supera al
   de la línea base en 5 de 5 semillas en las 26-30, también donde la sensibilidad no llega (la 3: +0,20 de uso con
   +0,015). Con la puerta fija, acercarse también se puede cobrar con una ruta (la red ve x, y y el rumbo). Cuanto más
   paga acercarse, más pesa.

**Qué sugiere** (para decidir; esta sesión no tocó la simulación):
- **Ninguno de los dos niveles va a `config.py`:** no pasan.
- **Si se sigue por el fitness, el paso que falta es juntar los dos:** acercarse 40 sin lo que paga caminar,
  `pesos=FITNESS_ACERCARSE:40,FITNESS_EXPLORATION:0,FITNESS_ANTI_CIRCLE:0`, contra el grande (cambia solo acercarse,
  LEC-019). Quedarían la comida y acercarse, con el mismo peso en el fitness; por lo de arriba, la selección vería la
  brújula más que en el chico. Una tanda de 17 min, solo con evolución, con este mismo criterio.
- **El costo en comida es parte de la pregunta, no un ruido:** en el chico, subir acercarse subió la brújula y bajó las
  manzanas. Si el próximo nivel aprende la brújula comiendo menos, el criterio 2 choca con el 1, y cuánta comida vale
  la puerta lo decide Fer.
- **Las fortalezas fijas pesan más con acercarse más pesado** (lectura 6): si el próximo nivel sube el camino a la puerta
  sin la sensibilidad, sortearlas en cada generación va antes que seguir con los pesos
  ([mejoras futuras](../product/mejoras_futuras.md#aparecido-en-el-laboratorio-de-la-brújula--2026-11-16)).
- **El golpe del grande:** si sin el anti-círculo golpean más al lado de la puerta, se ve en la medición del golpe que
  ya está anotada.

---

<a id="acercarse-sin-caminar"></a>

## Acercarse 40 sin lo que paga caminar (2026-11-16)

**La pregunta** (sugerida por el [rebalance](#rebalance-fitness)): la selección ve la brújula en proporción a cuánto
pesa acercarse contra lo demás. Si quedan solo la comida y acercarse, con el mismo peso, ¿se aprende la brújula? Sin
cambios en `src/`, `main.py` ni `config.py`.

**Diseño.** El grande del [rebalance](#rebalance-fitness) (el C30 con cruce 0,2, exploración y anti-círculo en 0)
cambiando una sola cosa (LEC-019): acercarse de 10 a 40,
`pesos=FITNESS_ACERCARSE:40,FITNESS_EXPLORATION:0,FITNESS_ANTI_CIRCLE:0`. 5 corridas con evolución, semillas 1 a 5, 5 a
la vez. El grande, el C30 con cruce 0,2 y la línea base sin evolución son las corridas del rebalance, de la misma
sesión (sus SHA-256, ahí).

**Criterio, fijado antes de medir** (el del rebalance, con el grande como control; gens 26-30, con evolución):
1. **Aprende la brújula:** en 4 de 5 semillas, la sensibilidad a la brújula es ≥ 0,02 rad/tick, mayor que la línea
   base y mayor que el grande de la misma semilla.
2. **Sin dejar de comer:** manzanas por agente, promedio de las 5 semillas, al menos el 90% de las del grande (1,04,
   las mismas que el C30 con cruce 0,2).
3. Pasa si cumple 1 y 2. Si cumple 1 y no 2, aprende la brújula a costa de comer: cuánta comida vale la puerta lo
   decide Fer.
- **Se lee con la selección:** la correlación sensibilidad ↔ fitness con evolución tiene que subir desde la del grande
  (+0,05 y +0,00 en las gens 1-15 y 16-30). **Lo esperado,** por la lectura 5 del rebalance: más que el chico (+0,05 y
  +0,14). Si 1 se cumple sin que suba, no se atribuye al cambio.
- **La ruta:** si el camino a la puerta contra el control sube y la sensibilidad no (como en la semilla 3 del chico),
  lo que paga acercarse se cobra por otro lado, y las fortalezas fijas van antes que seguir con los pesos.
- **Control de la manipulación:** los logs imprimen los pesos; en la gen 1, el comportamiento es el del C30 con cruce
  0,2 celda a celda, con acercarse × 4 y exploración y anti-círculo en 0, agente por agente.

**Controles.** Las 5 corridas terminaron con `MEDICION inconsistencias=0` (las 5 líneas contadas, 12 min), y sus logs
dicen `PESOS {'FITNESS_ACERCARSE': 40.0, 'FITNESS_EXPLORATION': 0.0, 'FITNESS_ANTI_CIRCLE': 0.0}` y "Cruce: 20.0%". En
la gen 1 de las 5, el comportamiento es el del C30 con cruce 0,2 celda a celda, el CSV de `main.py` también salvo el
fitness, y los términos son los esperados agente por agente; la gen 2 ya difiere. SHA-256, de la semilla 1 a la 5 (se
regeneran con `medir_puerta.py ... curriculo30 cruce=0.2 pesos=FITNESS_ACERCARSE:40,FITNESS_EXPLORATION:0,FITNESS_ANTI_CIRCLE:0`
desde el commit de esta sesión): `bce521baee9badff2b590221ab3e15b4abcb72a36263c3e4a7949907733ead49`,
`5d5b9ec7e084f4c929b6bd2478a65fb4f35229b51cc52fa1f9f0bd4fb03c6610`,
`8dabd31423e286dd5943ea971764c9f8305711e8f274a8c59cce3e268de35215`,
`c5289ed9f9d01184a5a37170c788829aa4b2ba22a54fa6259d8248ebc2c04130`,
`1405b53488e5d6c9daa786bb99606c0f7d9bceab4ec05ed7c616806ba72a95d4`.

**El criterio** (sensibilidad a la brújula con evolución, gens 26-30, rad/tick):

| Semilla | Grande (el control) | Acercarse 40 sin caminar | Chico (referencia) | Sin evolución |
|---|---|---|---|---|
| 1 | +0,0166 | +0,0108 | −0,0222 | +0,0022 |
| 2 | +0,0270 | **+0,0390** | +0,0027 | +0,0001 |
| 3 | +0,0127 | **+0,0202** | +0,0149 | +0,0017 |
| 4 | −0,0042 | +0,0012 | +0,0561 | +0,0012 |
| 5 | −0,0483 | +0,0152 | +0,0192 | −0,0025 |
| **Promedio** | +0,0008 | **+0,0173** | +0,0141 | +0,0005 |
| 1. ≥ 0,02, más que la línea base y más que el grande | | **2 de 5** | | |
| Más que el grande | | 4 de 5 | | |
| 2. Manzanas por agente (% del grande) | 1,04 | 1,07 (**102%**; 4 de 5 por encima) | 0,92 | 0,30 |

**No pasa:** cumple el 2, pero el 1 da 2 de 5 (pedía 4). Es lo más cerca que llegó el juego: supera al grande en 4 de 5
semillas, el promedio es el más alto medido fuera del laboratorio (1,9 veces el C30 con cruce 0,2) y no pierde
comida. Queda en el 28% del laboratorio con cruce 0,2 (+0,0618).

**Cuánto sube, y cuándo** (sensibilidad a la brújula | a la comida | % de agentes con más de 0,02):

| | Gens 1-5 | Gens 11-15 | Gens 16-20 | Gens 21-25 | Gens 26-30 |
|---|---|---|---|---|---|
| Acercarse 40 sin caminar | +0,0023 · −0,0006 · 19% | **+0,0094** · +0,0059 · 23% | +0,0070 · +0,0065 · 23% | +0,0132 · +0,0091 · 29% | **+0,0173** · +0,0100 · 34% |
| Grande | +0,0013 · +0,0037 · 18% | +0,0011 · +0,0090 · 18% | −0,0014 · +0,0180 · 23% | −0,0026 · +0,0194 · 20% | +0,0008 · +0,0201 · 22% |
| Chico | +0,0015 · −0,0002 · 18% | −0,0018 · +0,0032 · 14% | +0,0058 · +0,0083 · 23% | +0,0137 · +0,0161 · 33% | +0,0141 · +0,0158 · 36% |

Sube antes que el chico (en las 11-15 ya es +0,009) y sigue subiendo despacio al final (+0,0205 en la 28, +0,0178 en la
30). Es el primero en que la brújula sube más que la comida (+0,017 contra +0,010; en el chico, parejas; en el grande y
el C30, la comida el doble).

**Por qué** (con evolución):

| | Grande | Acercarse 40 sin caminar | Chico | Laboratorio, cruce 0,2 |
|---|---|---|---|---|
| Selección: sensibilidad a la brújula ↔ fitness (Spearman, mediana), gens 1-15 / 16-30 | +0,054 / +0,004 | +0,048 / **+0,110** | +0,050 / +0,143 | +0,250 / +0,269 |
| Ídem, a la comida | +0,146 / +0,123 | +0,101 / +0,167 | +0,069 / +0,098 | |
| Aporte por quintil de sensibilidad a la brújula, Q1 → Q5, gens 16-29 | 1,02 · 1,05 · 0,95 · 0,97 · 0,98 | 0,82 · 1,06 · 0,97 · 1,07 · 1,05 | 0,81 · 1,07 · 0,92 · 1,05 · 1,11 | |
| Herencia de la sensibilidad, todos los hijos (pendiente), gens 1-15 / 16-30 | 0,59 / 0,78 | 0,59 / 0,65 | 0,66 / 0,84 | 0,70 / 0,76 |
| Acercarse en el fitness, gens 26-30: promedio · desvío · Spearman con el fitness | 1,6 · 1,6 · +0,31 | 8,1 · 6,7 · +0,66 | 9,4 · 6,9 · +0,65 | |
| La comida, ídem | 7,3 · 7,1 · +0,85 | 7,6 · 6,9 · +0,73 | 6,5 · 6,9 · +0,70 | |
| Giran (% de ticks con la llave) · giro medio, gens 26-30 | 73% · 0,042 | 67% · 0,035 | 47% · 0,019 | |

**La puerta y el juego** (gens 16-30 para la puerta; 26-30 para el resto):

| | Grande | Acercarse 40 sin caminar | Chico |
|---|---|---|---|
| Llegan a < 25 px · golpean ahí · la abren (por semilla) | 162 · 89 · 32 (5, 20, 1, 6, 0) | 167 · 44 · 20 (0, 20, 0, 0, 0) | 333 · 105 · 28 (2, 3, 0, 20, 3) |
| % de ticks golpeando (promedio por agente) | 17% | 23% | 23% |
| Criterio del ítem 5 | 2 de 5 | 1 de 5 | 1 de 5 |
| Fitness · manzanas · distancia (px) · edad | 17,0 · 1,04 · 1.315 · 989 | 23,0 · 1,07 · 1.327 · 964 | 41,4 · 0,92 · 1.079 · 969 |
| Uso (camino a la puerta − al control), con evolución menos sin, ≥ 0,05 | 1 de 5 | 4 de 5 | 3 de 5 |

**Lectura.**
1. **No pasa** (2 de 5), pero es el mejor resultado fuera del laboratorio: más brújula que el grande en 4 de 5, el
   promedio más alto (+0,017), sube antes, más que la comida, y sin perder manzanas. Sacar lo que paga caminar le
   devolvió a la comida lo que el chico le quitaba (102% contra 88%).
2. **Lo esperado no se cumplió:** la selección no ve la brújula más que en el chico (+0,11 contra +0,14 en las gens
   16-30). Con la comida y acercarse pesando lo mismo, la selección se reparte entre las dos (la comida, +0,17), como en
   el chico. La lectura 5 del rebalance se ajusta: lo que importa es cuánto pesa acercarse contra la comida, no contra
   todo lo demás; con los dos parejos, la selección ve la brújula a la mitad que en el laboratorio, en los dos casos.
3. **La ruta aparece de nuevo:** el uso (camino a la puerta contra el control) sube en las 5 semillas y pasa 0,05 en 4,
   también donde la sensibilidad no se mueve (la semilla 4: +0,12 de uso con +0,001). Con la puerta fija, una semilla
   puede cobrar acercarse sin la brújula; pasó en el chico (la 3) y pasa acá.
4. **Donde se aprende la brújula, se abre la puerta.** En las cuatro condiciones con cruce 0,2 (el C30, el chico, el
   grande y esta), la semilla con más sensibilidad en las gens 26-30 es la que más abre la puerta en las 16-30 (la 5, la
   4, la 2 y la 2, con 9, 20, 20 y 20 aperturas). Por azar, 1 en 625 si fueran independientes; no lo son del todo
   (comparten semillas y mapas), así que es una observación, no una prueba. Acá, las 20 aperturas son de la semilla 2.

**Qué sugiere** (para decidir; esta sesión no tocó la simulación):
- **No va a `config.py` todavía:** no pasa el criterio. Si hubiera que elegir unos pesos para el juego con cruce 0,2,
  estos son los mejores medidos (más brújula, la misma comida).
- **Lo siguiente, las fortalezas que se mueven** ([mejoras futuras](../product/mejoras_futuras.md#aparecido-en-el-laboratorio-de-la-brújula--2026-11-16)):
  con la puerta fija, acercarse se cobra también con una ruta (lectura 3), y la selección no distingue la ruta de la
  brújula. Sortearlas en cada generación deja la brújula como la única forma de cobrar acercarse, y es lo que pide el
  ítem 7 del BACKLOG ("aprender reglas, no un mapa"). Cambia la simulación: un switch apagado por defecto, con el CSV de
  antes byte a byte apagado, y medido con estos mismos pesos, contra estos mismos pesos con la puerta fija.
- **La alternativa, más barata y sin código:** acercarse más pesado que la comida (80, sin lo que paga caminar), contra
  esta tanda. Por la lectura 2 debería subir la selección de la brújula; el chico dice que el costo puede ser comida.

---

<a id="fortalezas-moviles"></a>

## Fortalezas móviles: el switch y la medición con acercarse 40 sin caminar (2026-11-16)

**La pregunta** (sugerida por [acercarse 40 sin caminar](#acercarse-sin-caminar), lectura 3): con la puerta fija,
acercarse se cobra también con una ruta (la red ve x, y y el rumbo absoluto), y la selección no distingue la ruta de la
brújula. Si las fortalezas cambian de lugar en cada generación, la brújula queda como la única forma de cobrar acercarse
a la puerta. ¿Se aprende?

**Las fortalezas eran más fijas de lo que decían los docs.** `_generate_fortresses` las pone en las mismas esquinas en
todas las semillas: la chica en (50, 50) y la grande en (718, 558), abajo a la derecha (su lugar se calcula con
`TILE_SIZE`, 32, aunque sus muros son de 20 px). `reset_food` las guarda al regenerar el mapa. La puerta de madera
estuvo en (90, 130) en todas las corridas medidas hasta hoy.

**El switch.** `FORTALEZAS_MOVILES` en `config.py` (`:128`), apagado por defecto, y `--fortalezas-moviles` en `main.py`
y `experimento.py`; en `medir_puerta.py`, la palabra `fortalezas-moviles`. Prendido, `reset_food` sortea un lugar para
las dos fortalezas antes de regenerar el estanque y el resto del mapa, que las esquivan (`world.py:393` y
`_sortear_fortalezas`, `:569`). Las dos puertas, la llave dorada y el cofre van con ellas (`:427`). La generación 1
queda como siempre: con el switch prendido, la gen 1 es la del control celda a celda.
- **Dónde pueden ir.** La zona de cada fortaleza son sus muros y el frente de su puerta que despeja
  `_clear_area_around_doors`: abajo de la chica y arriba de la grande, 3 tiles de 32 desde la fila de la puerta, de 2
  tiles a la izquierda a 3 a la derecha. Muros y frente quedan a 50 px del borde (`MARGEN_FORTALEZAS`, lo que tienen en
  la gen 1): el perímetro no tapa la puerta. Las dos zonas quedan a 40 px una de otra (`SEPARACION_FORTALEZAS`): el
  despeje de una puerta borra todo lo que encuentra, muros incluidos, y no puede tocar los de la otra.
- **Apagado no consume azar,** y no es columna del CSV: va en el nombre del archivo (`_fortalezas_moviles`), en el
  panel, en el subtítulo del boletín y en el resumen del experimento. En el panel va en un renglón propio
  ("Fortalezas: móviles"): en el de las ayudas, con las tres prendidas, no entra. El mapa de calor de la pantalla final
  dibuja las fortalezas de su generación (el registro las guarda con cada grilla), y su nota lo dice.
- **Qué más usa esas posiciones, y las lee de la generación en curso:** `_is_inside_fortress` (comida, árboles, llave
  roja, ubicación de los agentes), `_clear_area_around_doors`, `_is_pond_position_valid`, la brújula y la guía
  (`_proximo_paso` lee los objetos en cada tick), el renderer (dibuja los objetos), y la geometría y el seguidor de
  `medir_puerta.py` (leen `world.door` al cerrar cada generación; `geometria_*.csv` ahora dice dónde está la puerta,
  `puerta_x` y `puerta_y`). Nada guarda la posición vieja.

**Cómo se verificó el switch.**
- **Apagado, el CSV es el de antes byte a byte.** Antes de tocar el código, 6 corridas de 3 generaciones con semilla 1
  desde 349a43f: guiado y autónomo con y sin evolución, y el autónomo con las tres ayudas, con y sin evolución. Después
  del cambio, los 6 SHA-256 iguales. En el test, 4 SHA-256 de una corrida corta en proceso (semilla 7, 3 generaciones de
  60 ticks, los dos modos con y sin evolución), calculados con el código de 349a43f. El control más fuerte, los 5 SHA-256
  publicados de acercarse 40 sin caminar, va en la medición.
- **Prendido,** `tests/test_fortalezas_moviles.py` (22 tests): la gen 1 es la de siempre y después cambian, con las
  puertas, la llave dorada y el cofre en su lugar relativo; muros enteros, dentro de los márgenes y con las zonas
  separadas; nada adentro (estanque, obstáculos, comida, llave roja, hacha, agentes); la puerta de madera alcanzable
  desde donde nace cada agente, y el puzzle completable desde ahí con la llave roja, con los métodos del mundo, en 3
  semillas. Lo alcanzable se mira con las componentes conexas de una grilla de 3 px con las colisiones de `act()` de
  cada etapa: un camino en la grilla es un camino de verdad. Su control: con tres muros pegados al frente de la puerta,
  ningún agente llega. Contra el código de 349a43f fallan los 8 tests que dependen del switch y pasan los 14 de
  propiedades, que con las fortalezas fijas también se cumplen.
- **El mundo, sin correr la simulación** (un script de la sesión: el mapa y la ubicación de los agentes, 10 semillas × 30
  generaciones por condición): prendido, cambian de lugar en las 290 generaciones desde la 2, con los muros enteros y
  nada encima; el 100% de los agentes puede llegar a menos de 25 px de la puerta de madera en los 300 mundos, igual que
  con las fijas.
- **Dos bugs de antes aparecieron al probarlo,** DIAG-33 y DIAG-34 (en la [tabla de bugs](#diagnostico-inicial)). No se
  arreglan acá: cambiarían el CSV con el switch apagado.

**La medición. Diseño** (cambia una sola cosa, LEC-019): acercarse 40 sin caminar, con evolución (`medir_puerta.py ...
acercarse deslizar curriculo30 cruce=0.2 pesos=FITNESS_ACERCARSE:40,FITNESS_EXPLORATION:0,FITNESS_ANTI_CIRCLE:0`), con
las fortalezas móviles (`fortalezas-moviles`) contra las fijas. La línea base sin evolución va con las móviles
(`sin_evolucion ... acercarse deslizar curriculo30 fortalezas-moviles`): el switch cambia lo que hacen los agentes, así
que la de la puerta fija no sirve. Sin evolución, el cruce y los pesos no cambian lo que hacen, como en las anteriores.
15 corridas de 30 generaciones, semillas 1 a 5: las 5 fijas (regeneran el control: el scratchpad de la sesión anterior
ya no está), 5 móviles y 5 de línea base con las móviles, en dos tandas (10 y 5). `analizar_brujula.py` ahora tiene las
fortalezas móviles en la condición, también en la línea base, y compara una condición con móviles contra la misma con
fijas.

**Criterio, fijado antes de medir** (el del rebalance; gens 26-30, con evolución):
1. **Aprende la brújula:** en 4 de 5 semillas, la sensibilidad a la brújula es ≥ 0,02 rad/tick, mayor que la línea base
   (móviles, sin evolución) y mayor que las fijas de la misma semilla.
2. **Sin dejar de comer:** manzanas por agente, promedio de las 5 semillas, al menos el 90% de las de las fijas (1,07 en
   la tanda publicada).
3. Pasa si cumple 1 y 2.
- **Se lee con la selección** (LEC-018): la correlación sensibilidad ↔ fitness con evolución, gens 16-30, tiene que
  subir desde la de las fijas (+0,110 en la tanda publicada). Si 1 se cumple sin que suba, no se atribuye al switch.
- **Lo esperado:** sin la ruta, lo que paga acercarse a la puerta pasa por la brújula, y la selección debería verla más.
  Pero la puerta en cualquier lado puede quedar más cerca o más lejos que en la esquina: no se sabe hacia dónde va lo que
  se cobra acercándose.
- **La ruta:** con las fijas, el uso (camino a la puerta − al control, con evolución menos sin) pasó 0,05 en una semilla
  con sensibilidad < 0,02 (la 4: +0,12 con +0,001). Con las móviles no debería pasar en ninguna; si pasa, acercarse se
  cobra por otro lado que todavía no se ve. Y el uso y la sensibilidad deberían ir juntos: dentro de cada generación, la
  correlación (Spearman) entre el uso y la sensibilidad de cada agente, más alta con las móviles que con las fijas.
- **Controles:**
  - Las 5 fijas son byte a byte las publicadas (los 5 SHA-256 de [acercarse 40 sin caminar](#acercarse-sin-caminar)).
  - La manipulación llegó: en la gen 1, el CSV de `main.py` y lo que mide `medir_puerta.py` de cada agente son los de
    las fijas, celda a celda; desde la 2 difieren, y la puerta (`puerta_x`, `puerta_y` de `geometria_*.csv`) cambia de
    lugar en cada generación con las móviles y queda en (100, 140) con las fijas.
  - El seguidor de brújula perfecto sigue llegando: deslizando (la condición desliza), llega a menos de 25 px de la
    puerta en todas las generaciones con las móviles, y en promedio desde al menos la mitad de los arranques que con las
    fijas.
  - Las 15 corridas terminan con `MEDICION inconsistencias=0` (contadas, LEC-017).
- La puerta (el criterio del ítem 5) se informa, sin criterio propio.

**Cómo se corrió.** Primero las 5 fijas y las 5 móviles, a la vez; después las 5 de línea base. La salida, en
`results/medicion_fortalezas_moviles_20261116/` (fuera del repo). El criterio, los controles y las tablas, con un
script de la sesión sobre los CSV, cruzados con `analizar_brujula.py`: dan lo mismo (principal 3 de 5; contra las fijas,
mayor en 4 de 5 y 1,55 veces el promedio).

**Controles.**
- **Las 15 corridas terminaron con `MEDICION inconsistencias=0`** (las 15 líneas contadas). Los logs con evolución dicen
  `PESOS {'FITNESS_ACERCARSE': 40.0, 'FITNESS_EXPLORATION': 0.0, 'FITNESS_ANTI_CIRCLE': 0.0}` y `CROSSOVER_RATE=0.2`
  (10 de 10).
- **Las 5 fijas son byte a byte las publicadas** (5 de 5 SHA-256), y su sensibilidad es la de la tabla publicada.
- **La manipulación llegó.** En la gen 1, el CSV de `main.py` y las 60 filas de agentes de las móviles son los de las
  fijas, en las 5 semillas; en la gen 2 difieren las 5. La puerta tiene 30 lugares distintos por semilla con las móviles
  (en la gen 1, (100, 140)) y uno solo con las fijas.
- **El seguidor de brújula perfecto sigue llegando:** deslizando, a menos de 25 px en 150 de 150 generaciones con las
  móviles, desde el 32,5% de los arranques en promedio (mínimo 3,5%); con las fijas, desde el 51,3%. Pedía al menos la
  mitad (25,7%): cumple. Sin medir por qué llega desde menos arranques.
- **La línea base no aprende:** +0,0007 de sensibilidad en las gens 26-30 (la de la puerta fija daba +0,0005).

<details><summary>SHA-256 de las 10 corridas nuevas (se regeneran con medir_puerta.py desde el commit de esta sesión)</summary>

| Semilla | Móviles, con evolución | Sin evolución (móviles) |
|---|---|---|
| 1 | `890c5d6d5536b0f376ce73cf6e1bcf88fc945e9f2b21de417f91e0587da707c2` | `7f01aa73b02f4fb5b9b1e6cf24ce504d543e17f92f4e1a610684eed5b0ce73d7` |
| 2 | `2efaf6aa7256366d531ca996c10e8893839157555444c1d7dbd52fd01464d88e` | `54526ead9f67586e8222220e9c9d410d9b6c5c7cbe34a8cb8f6f1da9a2e51466` |
| 3 | `5fd564a476731c6ede926dcfc6f65be2838d7bef87c155c001a08d3a9101fb1c` | `49843bc3ec74d8b5afc6af0aed91128bd3f7542a86dd68a1c0d3a0a0cdb918f4` |
| 4 | `702cfc867ebdcb20741ef65095615a7f317e1fc974c5214c1df809e69ff723a2` | `29d675daa87ff162dc370e5d6d447fca789c2de999e69fd2bfc2248b89ca8d00` |
| 5 | `971ed3e97ef86ce0a1183a8bd8a71b421b67aeb46f89111f4ce02ad5034cec66` | `00690daed1a49075971f8a6d7f3282e9b5722aca13a7adb45ed5c99376aff02c` |

</details>

**El criterio** (sensibilidad a la brújula con evolución, gens 26-30, rad/tick):

| Semilla | Fijas | Móviles | Sin evolución (móviles) |
|---|---|---|---|
| 1 | +0,0108 | +0,0123 | +0,0010 |
| 2 | +0,0390 | **+0,0620** | −0,0023 |
| 3 | +0,0202 | **+0,0265** | +0,0034 |
| 4 | +0,0012 | −0,0064 | +0,0015 |
| 5 | +0,0152 | **+0,0398** | −0,0004 |
| **Promedio** | +0,0173 | **+0,0268** (1,55 veces las fijas) | +0,0007 |
| 1. ≥ 0,02, más que la línea base y más que las fijas | | **3 de 5** | |
| Más que las fijas | | 4 de 5 | |
| 2. Manzanas por agente (% de las fijas) | 1,07 | 1,09 (**102%**; 2 de 5 por encima) | 0,31 |

**No pasa:** cumple el 2, pero el 1 da 3 de 5 (pedía 4). Es lo más alto medido en el juego: promedio +0,027 (el 43% del
laboratorio con cruce 0,2, +0,0618), la mitad de los agentes por encima de 0,02 en las 26-30 (51%; con las fijas, 34%),
y sin perder comida. La semilla 1 queda abajo del umbral (+0,012, 12 veces su línea base) y la 4 no aprende (−0,006).

**Cuánto sube, y cuándo** (sensibilidad a la brújula | a la comida | % de agentes con más de 0,02 a la brújula):

| | Gens 1-5 | Gens 11-15 | Gens 16-20 | Gens 21-25 | Gens 26-30 |
|---|---|---|---|---|---|
| Móviles | +0,0005 · −0,0006 · 19% | +0,0058 · +0,0118 · 24% | +0,0154 · +0,0169 · 36% | +0,0218 · +0,0216 · 45% | **+0,0268** · +0,0263 · 51% |
| Fijas | +0,0023 · −0,0006 · 19% | +0,0094 · +0,0059 · 23% | +0,0070 · +0,0065 · 23% | +0,0132 · +0,0091 · 29% | +0,0173 · +0,0100 · 34% |
| Sin evolución (móviles) | +0,0005 · +0,0014 · 19% | −0,0000 · +0,0006 · 18% | +0,0012 · −0,0003 · 17% | +0,0017 · −0,0004 · 20% | +0,0007 · +0,0009 · 19% |

Con las móviles arranca más tarde (en las 11-15, +0,006 contra +0,009) y después sube más rápido, sin estancarse:
+0,0246 en la 26 y +0,0299 en la 30. La sensibilidad a la comida sube a la par (+0,026; con las fijas, +0,010). Sin
medir por qué; una posibilidad es que la red aprenda a girar hacia donde marca un sensor de dirección, cualquiera.

**Por qué** (con evolución; sin evolución, la selección no ve la brújula: −0,02 en los dos tramos):

| | Fijas | Móviles |
|---|---|---|
| Selección: sensibilidad a la brújula ↔ fitness (Spearman, mediana), gens 1-15 / 16-30 | +0,048 / +0,110 | +0,073 / **+0,132** |
| Ídem, a la comida | +0,101 / +0,167 | +0,139 / +0,164 |
| Ídem, el uso (camino a la puerta − al control) | +0,152 / +0,376 | +0,191 / +0,336 |
| Acercarse en el fitness, gens 26-30: promedio · desvío dentro de la generación (mediana) · Spearman con el fitness | 8,1 · 6,7 · +0,66 | 9,0 · 6,3 · +0,61 |
| La comida, ídem | 7,6 · 6,9 · +0,73 | 7,4 · 7,4 · +0,76 |
| Distancia a la puerta al nacer (mediana), gens 26-30 | 544 px | 419 px |

La selección ve la brújula un poco más con las móviles (+0,13 contra +0,11 en las 16-30; el laboratorio, +0,27), y el uso
pesa un poco menos en el fitness (+0,34 contra +0,38): con las fijas, parte de lo que se cobraba acercándose era la ruta.

**La ruta.**
- Uso con evolución menos sin y sensibilidad, gens 26-30, por semilla: la 1, +0,068 y +0,012; la 2, +0,168 y +0,062; la
  3, +0,079 y +0,027; la 4, −0,026 y −0,006; la 5, +0,078 y +0,040. **La semilla 4, la que con las fijas se acercaba sin
  la brújula** (+0,12 de uso con +0,001), con las móviles no se acerca ni gira hacia la brújula: su ruta no sobrevive a
  la puerta que se mueve. Entre las 5 semillas, el uso y la sensibilidad van en el mismo orden (Spearman 0,9; con las
  fijas, 0,5, con el uso sin restar la línea base, porque la de la puerta fija no se corrió en esta sesión).
- **El control fijado marca la semilla 1:** uso +0,068 (≥ 0,05) con sensibilidad +0,012 (< 0,02). No puede ser una ruta
  de memoria (la puerta cambia de lugar), y su sensibilidad es 12 veces la de su línea base: lo más probable es la
  brújula por debajo del umbral, pero no está probado.
- **Por agente, lo esperado no se cumplió:** dentro de cada generación, la correlación entre el uso y la sensibilidad de
  cada agente no sube con las móviles (mediana +0,11 contra +0,13 en las 16-30; la línea base, +0,06). El uso de un
  agente depende también de dónde nace y de qué tiene en el camino.

**La puerta y el juego** (gens 16-30 para la puerta; 26-30 para el resto):

| | Fijas | Móviles | Sin evolución (móviles) |
|---|---|---|---|
| Llegan a < 25 px · golpean ahí · la abren (por semilla) | 167 · 44 · 20 (0, 20, 0, 0, 0) | **277 · 94 · 46** (10, 35, 0, 0, 1) | 48 · 29 · 11 (4, 0, 2, 4, 1) |
| Agentes con la puerta abierta, por generación | 0,40 | **1,20** | 0,28 |
| Criterio del ítem 5 | 1 de 5 | 2 de 5 | — |
| Fitness · manzanas · distancia (px) · edad | 23,0 · 1,07 · 1.327 · 964 | 22,8 · 1,09 · 1.288 · 942 | 20,1 · 0,31 · 327 · 894 |

Con las móviles llegan más a la puerta y la abren más del doble, otra vez sobre todo donde más se aprende la brújula (la
semilla 2: +0,062 y 35 de las 46 aperturas; es la quinta condición con cruce 0,2 en que la semilla con más sensibilidad
es la que más abre). La puerta queda más cerca al nacer (419 px contra 544), pero la cercanía sola suma poco: sin
evolución, a 375 px de mediana, llegan 48 (con la puerta fija, 44).

**Lectura.**
1. **No pasa** (3 de 5), pero es el mejor resultado del juego: la sensibilidad más alta fuera del laboratorio (+0,027,
   1,55 veces las fijas, mayor en 4 de 5 semillas), la mitad de los agentes por encima del umbral, sigue subiendo en la
   30, y sin perder comida (102%).
2. **La ruta no sobrevive:** la semilla 4 se acercaba a la puerta fija sin la brújula y con la puerta que se mueve no se
   acerca. Entre semillas, el uso y la sensibilidad ahora van juntos. Por agente, no se ve.
3. **La selección ve la brújula un poco más** (+0,13 contra +0,11): sacar la ruta no la duplica. Acercarse y la comida
   siguen pesando parejo en el fitness; lo que separa al juego del laboratorio (+0,27) sigue siendo cuánto pesa acercarse
   contra la comida (lectura 2 de [acercarse 40 sin caminar](#acercarse-sin-caminar)).
4. **La puerta se abre más del doble** (46 contra 20; criterio del ítem 5, 2 de 5), con la semilla que más aprende la
   brújula poniendo la mayoría.

**Qué sugiere** (para decidir):
- **El switch queda apagado por defecto hasta que lo decida Fer.** Prenderlo cambia todas las corridas y deja atrás las
  de referencia, como deslizar. A favor: es lo que pide el ítem 7 del BACKLOG ("aprender reglas, no un mapa"), saca la
  ruta, y con los pesos de acercarse 40 sin caminar da lo mejor medido en el juego. **Decidido por Fer el 2026-11-16:
  queda apagado**, y se prende con `--fortalezas-moviles` en las mediciones que siguen.
- **Lo siguiente para la brújula, con las móviles:** acercarse más pesado que la comida (80, sin lo que paga caminar; ya
  en [mejoras futuras](../product/mejoras_futuras.md#aparecido-en-el-laboratorio-de-la-brújula--2026-11-16)), contra
  esta tanda: sin la ruta, lo que suba acercarse solo se cobra con la brújula. 5 corridas, unos 15 min.
- **O más generaciones:** con las móviles la sensibilidad sigue subiendo en la 30; 60 generaciones dirían si llega al
  umbral en 4 de 5. Más de 1 h.
- **DIAG-33 y DIAG-34**, a mejoras futuras: arreglarlos cambia las corridas donde pasan, así que van con su propio control.

---

<a id="ruido-fitness"></a>

## Cuánto del fitness es el cerebro y cuánto es suerte: cerebros congelados (2026-11-16)

**La pregunta** (de una charla con Fer, después de las [fortalezas móviles](#fortalezas-moviles); en
[mejoras futuras](../product/mejoras_futuras.md#de-una-charla-con-fer--2026-11-16)): con lo mejor medido en el juego, la
brújula se aprende en 3 de 5 semillas y la selección la ve poco (+0,13; en el laboratorio, +0,27). Cada agente juega un
solo episodio, en un mapa al azar, naciendo en un lugar al azar y compitiendo por la comida con los otros 59. Si el
ranking de una generación es mayormente suerte, el AG elige casi al azar y ningún ajuste de pesos alcanza. Medición de
una sesión, sin cambios en `src/`, `main.py` ni `config.py`.

**Diseño.** Cerebros congelados: los mismos cerebros juegan 5 episodios. `medir_puerta.py` tiene un argumento nuevo,
`congelar=G`: desde la generación G + 1, `evolve()` devuelve agentes nuevos (estado en cero) con los cerebros de la G,
sin selección, cruce, mutación ni inmigrantes; esas generaciones duran lo que la G (envuelve `main._ticks_de_generacion`)
y nacen con la etapa de la G (envuelve `main._fijar_etapa_inicial`: sin eso, con el currículo hasta la 30, desde la 31
nacerían sin la llave). Cada generación congelada es un episodio, con mapa, fortalezas, lugar de nacimiento y rumbo
nuevos. La condición es la de las [fortalezas móviles](#fortalezas-moviles) (`acercarse deslizar fortalezas-moviles
curriculo30 cruce=0.2 pesos=FITNESS_ACERCARSE:40,FITNESS_EXPLORATION:0,FITNESS_ANTI_CIRCLE:0`), semillas 1 a 5:
- **a) Al azar:** `congelar=1`, 6 generaciones: los cerebros de la gen 1 juegan las gens 2 a 6, de 960 ticks.
- **b) Evolucionados:** `congelar=30`, 35 generaciones: 30 con evolución, y los cerebros de la 30 juegan las 31 a 35, de
  2.220 ticks (los de la 30).

10 corridas en una tanda. Los 5 episodios son las generaciones congeladas. La G (la 1 o la 30) queda afuera de las
cuentas porque no es como las otras (en a, con las fortalezas fijas de la gen 1; en b, con la élite primera en la
lista); se usa solo para un control de robustez, con 6 episodios.

**Dos ajustes, al leer el código.**
- **El orden de la lista se baraja.** En cada tick los agentes actúan en el orden de la lista (el primero come primero),
  y `evolve` pone la élite adelante. Si el orden quedara fijo entre episodios, esa ventaja se repetiría y se contaría como
  del cerebro. En cada episodio se baraja con un azar propio (`random.Random(semilla × 1000 + generación)`), que no toca
  el de la corrida. Se mide si el orden pesa (Spearman orden ↔ fitness dentro del episodio).
- **Hay clones.** Con cruce 0,2, el 80% de los hijos salen por copia (`copy_from`), y la mutación toca a una parte (al 30%
  de los hijos; al 50% con poca diversidad): los demás quedan iguales a su padre peso a peso. Un hash de los pesos no
  identifica a cada cerebro: se lo sigue por el objeto (`cerebro`, el id de su agente en la G), y el hash (`pesos_hash`)
  es el control de que no cambió. Los clones dan además una **medida independiente** (LEC-018): dos clones en el mismo
  episodio difieren solo por suerte.

**Qué se mide** (por semilla y en conjunto, para a y para b; `mediciones/analizar_ruido.py`):
- **El ranking que usa la selección:** Spearman del fitness entre pares de episodios, promedio de los 10 pares.
- **Qué parte de la varianza es del cerebro:** ICC(1) con los 5 episodios (ANOVA de una vía, con el cerebro como grupo).
- **El pool** (top 60%, 36 de 60, con el desempate de `evolve`: la columna `en_pool`): de los que quedan en el pool en
  un episodio, qué fracción queda en otro (azar: 60%). **La élite** (`ELITISM` = 1): si el mejor de un episodio es el
  mejor en otro (azar: 1 de 60) y si queda en el pool (azar: 60%).
- **Por término** (`f_comida`, `f_acercarse`, `f_supervivencia`): Spearman e ICC, y cuánto ruido mete cada uno en puntos
  de fitness (el desvío dentro del cerebro, √MSW).
- **El control positivo:** la sensibilidad a la brújula (`sens_brujula / sens_ticks`), que es del cerebro.
- **Informativo, sin corte:** la correlación sensibilidad ↔ fitness en un episodio (mediana de los 5) contra la del
  promedio de los 5 episodios (cuánto más vería la brújula la selección con 5 evaluaciones); la proyección de
  Spearman-Brown para 2, 3 y 5 evaluaciones; y la medida de los clones.

**Criterio de lectura, fijado antes de medir** (un diagnóstico, no un pasa o no pasa). La variable es el **Spearman del
fitness entre episodios de los evolucionados (b), promedio de las 5 semillas**:
- **< 0,3: el fitness es mayormente suerte.** Lo siguiente es evaluar varias veces a cada agente (un switch, medido) antes
  de tocar los pesos.
- **≥ 0,6: el ruido no es el cuello.** Lo siguiente es el aprendiz (solo mutación) o acercarse 80.
- **Entre 0,3 y 0,6: las dos cosas,** con el orden propuesto a partir de los números.
- **La dispersión:** se informan el rango y el desvío de las 5 semillas. Si 2 o más semillas caen en otra banda que el
  promedio, se dice, y la lectura se corre hacia el medio.
- **Se cruza con el pool y la élite.** Equivalencias para un fitness normal con 60 agentes (simuladas): Spearman 0,3 ↔
  el pool se repite en el 68% y el mejor sigue en el pool el 85%; 0,6 ↔ 77% y 98%. El fitness no es normal (tiene un piso
  en 0): si el pool cae en otra banda que el Spearman, se informa, y manda el pool, que es lo que usa el AG.
- **El control positivo tiene que funcionar:** en b, la sensibilidad a la brújula se repite más que el fitness (Spearman
  entre episodios mayor) en al menos 4 de 5 semillas. Si no, la medición no separa cerebro de suerte y b no se lee.
- **a es contexto:** cerebros al azar difieren mucho (algunos no caminan), así que lo esperado es que se repitan más que
  los evolucionados. No decide.
- **Ajuste a la propuesta, al leer el código: "mayormente suerte" no es "elige al azar".** Con un Spearman r entre
  episodios, el ranking de un episodio se correlaciona ~√r con el valor del cerebro (con 0,3, ~0,55), y la respuesta a la
  selección por generación es proporcional a eso. Con K evaluaciones sube a √(Kr / (1 + (K − 1)r)) (Spearman-Brown),
  pero cada generación cuesta K veces más; por tick, la teoría simple dice que una evaluación gana siempre. Por eso, si
  sale "varias evaluaciones", su medición lleva el control de igual costo: el mismo tiempo en más generaciones con una
  evaluación (LEC-019: varias evaluaciones cambian la precisión y el costo a la vez).

**Controles.**
- En b, las primeras 30 filas del `corrida_*.csv` son byte a byte el CSV publicado de las móviles (SHA-256 en
  [fortalezas móviles](#fortalezas-moviles)), y las filas de las gens 1-30 de `agentes_*.csv` son las publicadas en las
  columnas comunes. La gen 1 de a es la gen 1 de ese mismo CSV.
- En los episodios, cada cerebro está una vez, con el hash de la G (lo cuenta `medir_puerta.py` en `inconsistencias`),
  y no corre ningún cruce, copia ni mutación (`llamadas_ag=0`). Duran lo que la G y nacen con la etapa 1.
- Sin el argumento, `medir_puerta.py` da lo mismo que antes: dos corridas cortas (semilla 1 con la condición, 3
  generaciones; semilla 2 sin evolución y sin flags, 2), con los 6 CSV iguales en SHA-256 antes y después del cambio.
- Las 10 corridas terminan con `MEDICION inconsistencias=0` (contadas, LEC-017).

**Cómo se corrió.** Las 10 corridas en una tanda, en 15 min. La salida, en `results/medicion_ruido_fitness_20261116/`
(fuera del repo). Las tablas, con `mediciones/analizar_ruido.py`; los controles, con un script de la sesión.

**Controles.**
- **Sin el argumento, lo mismo que antes:** los 6 CSV de las dos corridas cortas, con el mismo SHA-256 antes y después.
  Una prueba con `congelar=4` y 6 generaciones mostró los dos envoltorios andando: la 5 y la 6 duraron 960 ticks (sin el
  envoltorio, 1.140) y nacieron con la llave.
- **Las 10 corridas terminaron con `MEDICION inconsistencias=0`** (las 10 líneas contadas), y sus logs dicen los pesos y
  `CROSSOVER_RATE=0.2`. La línea `CONGELADO` de cada una: 5 episodios, 60 cerebros, `llamadas_ag=0`.
- **b es la corrida publicada hasta la 30:** en las 5 semillas, la cabecera y las 30 primeras filas del `corrida_*.csv` son
  byte a byte el CSV publicado de las móviles, y las 1.800 filas de las gens 1-30 de `agentes_*.csv` son las publicadas en
  las 56 columnas. **La gen 1 de a** es la publicada, en el `corrida_*.csv` y en `agentes_*.csv` salvo `aporte`, que en
  la publicada llena el `evolve` real y acá queda vacía (el congelado no hereda).
- **Los episodios:** cada cerebro está una vez en cada uno de los 5, con un solo hash de pesos en todos (60 de 60, las 10
  corridas). Los límites, en el log: 2.220 ticks en las gens 31-35 de b y 960 en las 2-6 de a; todos nacen con la etapa 1.
  En b se mueren todos antes del límite: los episodios duraron de 1.061 a 1.630 ticks (la gen 30 publicada, igual).
- **Los clones:** en la gen 30 hay 40 a 45 cerebros distintos de 60, y en cada episodio ~24 agentes tienen al menos un
  clon. En a, 60 de 60.

<details><summary>SHA-256 de las 10 corridas (se regeneran con medir_puerta.py ... congelar=1 o congelar=30 desde el commit de esta sesión)</summary>

| Semilla | a, `corrida_*.csv` | a, `agentes_*.csv` |
|---|---|---|
| 1 | `2071891064b754e73175812cafd16802cf0398ab120be34e32634aeb33045c71` | `8a3dde444fd592040900b2bc07ef8871376227b8bff19dd31ecb971b6b2663c3` |
| 2 | `bdd5300f7cb5d70bb38bd1a187a440861fa1dd76b318af84844f9b5f5cf26df3` | `cae7bab169fa33928626fcc101d608c68a3262d1606abc28e8eea4c991b45978` |
| 3 | `199b2709d132ced1e992491392b500a70a6f9249793e472eb972814c48cb0faf` | `3e7a369c06495c141b9581a52123114bbfc7f6f3773f446fb69ac7cfa43d3e4c` |
| 4 | `1c3ca362385dadce77608def254ac92476f9f1fdc9710a90e1b41b5d1b8e09cf` | `92b743ff745a2a619460191456288a64bff508ec23d0c3bded905f00ae288464` |
| 5 | `25cb47b6a772acef4b3d7d093638245d0ca4fb30d738140e4dbfc01835880be2` | `7cabafcd97b6fdb1bf8a54b4f956248722ada592a2e2b022a2444fc562cf4d6f` |

| Semilla | b, `corrida_*.csv` | b, `agentes_*.csv` |
|---|---|---|
| 1 | `66712feee9fa86b60a218363d4d4874fc43e44bf8354f0df8e272d60a68a8909` | `8f237dbc8f0053cd18baf7e62cc1cb6e5794dcc14b8b4f610026c4b76c54ff4a` |
| 2 | `ec5ac6fb5b56301aa2b7c81afdd50bcb297831abfa84448832c5d4e17f4306cf` | `3ebb6ea9ff0869765ce531bf33eec704601cc77666ed00522a58fc6bd0f2065d` |
| 3 | `014e790ddca387ca981d88ea27604efb1a4a72414872eb1c592de44c236aa6c0` | `1e716780543d3053932ed33b24843c91111955ff77b7840b25a98e1aeeceb32a` |
| 4 | `ce428dee274f4b1206411938a33bbaf259d1cd25a5448c055ed67abd79e6a41b` | `ff25d9bdb665fa6d26703ebe40ac2d31b60871c8455be04e7add0acc8c4e8676` |
| 5 | `4b40ae4714072c39b20ace192dfb149d7fc25a88175f499ed7b87e378d4b2537` | `6deb10ba53feb4c49db426c5dfa26656c78460ee7fe2fdc6b33fe132715c7096` |

</details>

**El criterio** (Spearman del fitness entre episodios, promedio de los 10 pares):

| Semilla | a) Al azar (gen 1) | b) Evolucionados (gen 30) |
|---|---|---|
| 1 | 0,563 | 0,023 |
| 2 | 0,479 | 0,027 |
| 3 | 0,440 | −0,005 |
| 4 | 0,517 | 0,156 |
| 5 | 0,523 | 0,055 |
| **Promedio (desvío)** | 0,505 (0,047) | **0,051** (0,062) |
| Banda | entre 0,3 y 0,6 | **< 0,3, las 5 semillas** |

**En los evolucionados, el fitness es casi todo suerte:** el ranking de un episodio no predice el del siguiente (0,05;
la semilla más alta, 0,16). Las 5 semillas caen en la misma banda, lejos del corte. El control positivo funciona: la
sensibilidad a la brújula se repite mucho más que el fitness, en 5 de 5 (0,44 contra 0,05). Al azar, el ranking se repite
a medias (0,51).

**Lo que usa el AG** (promedio de las 5 semillas):

| | a) Al azar | b) Evolucionados | Azar puro |
|---|---|---|---|
| ICC(1) del fitness (parte de la varianza que es del cerebro) | 0,42 | **0,05** | 0 |
| ICC(C,1), sin lo que cambia de un episodio a otro para todos | 0,42 | 0,05 | 0 |
| Pool: de los que entran en un episodio, entran en otro | 77% | **61%** | 60% |
| Élite: el mejor de un episodio es el mejor en otro | 6% | 2% | 1,7% |
| Élite: el mejor de un episodio queda en el pool de otro | 90% | **60%** | 60% |
| Élite: su lugar mediano en otro episodio (de 60) | 11 | **32** | 30,5 |
| Robustez: Spearman con la G como sexto episodio | 0,51 | 0,05 | 0 |
| Orden en la lista ↔ fitness (Spearman, dentro del episodio) | −0,00 | +0,05 | 0 |

El pool de b se repite como el azar (61% contra 60%; la equivalencia de Spearman 0,3 era 68%), y la élite también: el
mejor de un episodio queda en el pool de otro el 60% de las veces, y su lugar mediano es 32 de 60. Con la G como un
episodio más da lo mismo, y el orden en la lista casi no pesa. **La medida independiente coincide:** entre clones, en un
mismo episodio, la varianza del fitness es el 82% de la del episodio (de 63% a 118% según la semilla; arriba de 100% es
error de estimación): casi toda es suerte, como dice el ICC con episodios distintos (95%).

**Por qué cae tanto de a a b** (cuentas sobre el ICC y el ruido dentro del cerebro): el ruido crece y la diferencia entre
cerebros se achica. El desvío dentro del cerebro pasa de 5,6 a 13,2 puntos de fitness (2,4 veces), y el desvío entre
cerebros, de ~4,7 a ~3,0. La selección convergió (clones) y, a la vez, los evolucionados caminan, se acercan a la puerta y
a veces la abren, que es donde está el ruido.

**Por término** (b, promedio de las 5 semillas; a entre paréntesis):

| | Spearman entre episodios | ICC(1) | Ruido dentro del cerebro, en puntos de fitness |
|---|---|---|---|
| Fitness | 0,05 (0,51) | 0,05 (0,42) | 13,2 (5,6) |
| `f_acercarse` | 0,09 (0,47) | 0,09 (0,32) | **9,8** (2,9); en la semilla 2, 20,6 |
| `f_comida` | 0,09 (0,45) | 0,09 (0,46) | **6,7** (3,9) |
| `f_puzzle` (abrir la puerta; en a nadie la abre, y en b, sin las semillas que no la abren) | 0,05 (—) | 0,02 (—) | 2,9 (0); en la semilla 2, 9,3 |
| `f_supervivencia` | 0,37 (0,67) | 0,38 (0,66) | 0,7 (0,7) |
| Sensibilidad a la brújula (el control) | 0,44 (0,69) | 0,43 (0,60) | |
| Sensibilidad a la comida | 0,46 (0,65) | 0,45 (0,61) | |

**Acercarse mete más ruido, y la comida lo sigue.** Los dos se repiten igual de poco (0,09), así que cambiar cuánto pesa
uno contra el otro casi no sube lo que se repite el fitness: con acercarse a 80, el término más ruidoso pesaría el doble.
Abrir la puerta también es suerte para estos cerebros: la semilla 2, que la abre 6,6 veces por episodio, es la que más
ruido tiene (abrirla paga el premio del puzzle y deja seguir sumando acercarse hacia la llave dorada). Lo único que se repite es la supervivencia, que pesa poco (0,7 puntos de
ruido). La sensibilidad, a la brújula y a la comida, sí es del cerebro (0,44 y 0,46): los cerebros difieren en lo que
importa, y el fitness casi no lo ve.

**Informativo: varias evaluaciones** (b; proyección de Spearman-Brown con el 0,051 medido):

| Evaluaciones por agente | 1 | 3 | 5 | 10 | 20 |
|---|---|---|---|---|---|
| Spearman del ranking entre dos evaluaciones | 0,05 | 0,14 | 0,21 | 0,35 | 0,52 |
| Correlación del ranking con el valor del cerebro (~√) | 0,23 | 0,37 | 0,46 | 0,59 | 0,72 |
| Costo de cada generación | 1× | 3× | 5× | 10× | 20× |

**Lo que mide directo, sin proyectar:** la selección ve la brújula +0,15 en un episodio (mediana; la medición de las
móviles dio +0,13 en las gens 16-30, con otro método) y +0,27 con el promedio de los 5 episodios, lo mismo que en el
laboratorio con cruce 0,2 (+0,25 y +0,27), donde la brújula se aprendió en 5 de 5. Por semilla, de +0,12, +0,39, +0,16,
+0,07 y +0,02 a +0,07, +0,51, +0,36, +0,14 y +0,28: sube en 4 de 5.

> **Corrección (2026-11-16, [varias evaluaciones](#varias-evaluaciones)):** el +0,27 promedia también la sensibilidad, que
> varias evaluaciones no tocan. Con la sensibilidad de un episodio contra el fitness promedio, la misma cuenta que el
> +0,15, da +0,14 (mediana; promedio de las semillas, +0,18). Medido con K = 5: +0,145 (LEC-021).

**Lectura.**
1. **El fitness de los evolucionados es mayormente suerte** (Spearman 0,05, las 5 semillas < 0,3, el control positivo en 5
   de 5). El AG elige el pool casi al azar (61% contra 60%) y la élite es el ganador de una lotería. Con un solo episodio,
   el ranking se correlaciona ~0,23 con el valor del cerebro: la selección no es nula, pero sí muy débil. Encaja con
   que la brújula suba despacio y no en todas las semillas.
2. **Al azar, el ranking se repite a medias** (0,51): en las primeras generaciones la selección funciona, porque hay
   cerebros que no caminan. No se midió en qué generación cae.
3. **Ningún ajuste de pesos entre comida y acercarse alcanza:** los dos se repiten 0,09. Acercarse 80 duplicaría el término
   que más ruido mete.
4. **Con 5 evaluaciones, la selección vería la brújula como en el laboratorio** (+0,27). Pero el ranking seguiría lejos de
   repetirse (0,21), y cada generación costaría 5 veces más.

**Qué sugiere** (lo decide Fer):
- **Primero, varias evaluaciones por agente** (lo que dice el criterio): un switch, apagado por defecto, con cada agente
  jugando K episodios y la selección sobre el promedio. Con K = 5, la proyección dice +0,27 de selección de la brújula, el
  nivel con que se aprendió en el laboratorio. Medido contra la tanda de las móviles, **con el control de igual costo**
  fijado antes (LEC-019): el mismo tiempo en más generaciones con una evaluación. Ese control es parte del diseño (los
  ticks por generación crecen con las generaciones: el costo se cuenta en ticks, no en generaciones). Unas 5 veces una
  tanda de 30 generaciones, ~1 h.
- **Después, el aprendiz** (solo mutación): cambiarlo no sirve mientras la selección elija casi al azar.
- **Acercarse 80, no:** sube el término más ruidoso sin subir lo que se repite.
- **Barato, si hace falta saber cuándo cae:** la misma medición con `congelar=10` o `congelar=15` (~10 min). Si a la mitad
  de la corrida el ranking todavía se repite, varias evaluaciones hacen falta solo al final.

---

<a id="varias-evaluaciones"></a>

## Varias evaluaciones por agente: el promedio de 5 episodios contra más generaciones (2026-11-16)

**La pregunta** (sugerida por el [ruido del fitness](#ruido-fitness), decidida por Fer; en
[mejoras futuras](../product/mejoras_futuras.md#de-una-charla-con-fer--2026-11-16)): en los cerebros de la gen 30, el
ranking del fitness se repite 0,05 entre episodios y el pool queda como el azar. Si cada cerebro juega 5 episodios por
generación y la selección usa el promedio de su fitness, ¿se aprende la brújula? ¿Y mejor que gastando los mismos ticks en
más generaciones? Medición de una sesión, sin cambios en `src/`, `main.py` ni `config.py`: Fer eligió medir primero, y si
pasa, el switch va en otra sesión.

**Diseño.** Dos argumentos nuevos en `medir_puerta.py`:
- **`evaluaciones=K`** (con evolución): GENERACIONES son las del AG, y `main.py` corre K × GENERACIONES, una fila del CSV
  por episodio. Después de los episodios 1 a K − 1 de cada generación, `evolve()` devuelve agentes nuevos con los mismos
  cerebros (lo de `congelar`), en un orden barajado con un azar propio (`random.Random(semilla × 1000 + episodio)`); el
  primer episodio de cada generación queda en el orden de `evolve`, la élite primera, como con una evaluación. Después del
  K-ésimo corre el `evolve` real, con la generación del AG (los inmigrantes van cada 6) y con el promedio: `evolve`
  recalcula el fitness (`genetic_algorithm.py:55`), así que `_calculate_fitness` se envuelve solo durante esa llamada.
  Cada episodio dura y nace como su generación del AG (envuelve `_ticks_de_generacion` y `_fijar_etapa_inicial`), con
  mapa, fortalezas, lugar de nacimiento y rumbo nuevos (`reset_food` regenera el mapa en cada llamada).
- **`reloj=R`, el control de igual costo** (una evaluación): la generación n dura y nace como la ⌈n/R⌉, el mismo reloj que
  el episodio n con `evaluaciones=R`; desde la 151, como la 30 (2.220 ticks de límite y la llave roja). Lo único que cambia
  contra K = 5 es seleccionar después de cada episodio, con su fitness, en vez de después de cada 5, con el promedio.
  Cruce, mutación e inmigrantes van por generación del AG, como siempre: 5 veces más en los mismos ticks, que es la
  alternativa que se compara. Decidido con Fer: con el reloj de siempre el límite de ticks llega a ~7.600 en la 150 y el
  currículo se corta en la 30.

**Las corridas** (semillas 1 a 5, la condición de las [móviles](#fortalezas-moviles): `acercarse deslizar
fortalezas-moviles curriculo30 cruce=0.2 pesos=FITNESS_ACERCARSE:40,FITNESS_EXPLORATION:0,FITNESS_ANTI_CIRCLE:0`):
- **K = 5:** `evolucion 30 ... evaluaciones=5`: 30 generaciones del AG, 150 episodios.
- **Control de igual costo:** `evolucion 180 ... reloj=5`, leído hasta igualar los ticks (abajo).
- **Comparación:** la tanda publicada de las móviles (una evaluación, 30 generaciones), en
  `results/medicion_fortalezas_moviles_20261116/`. Sus 5 SHA-256 son los publicados.
- **Línea base:** la publicada sin evolución, con las móviles (5 SHA-256 iguales a los publicados). Sin evolución no hay
  selección: `medir_puerta.py` no acepta `evaluaciones` sin evolución.

**Igual costo, en ticks simulados** (la suma de la columna `ticks`, por semilla). T(e) son los ticks de K = 5 hasta su
episodio e, y T_C(n) los del control hasta su generación n.
- El control se lee hasta la primera generación con T_C(n) ≥ T(150). Si ninguna de las 180 llega, se dice y se lee en la
  180.
- Las ventanas del control son las mismas en ticks. La de las gens 26-30 de K = 5 (episodios 126-150): las generaciones
  del control que terminan después de T(125), hasta el corte. La de las gens 16-30 (episodios 76-150): las que terminan
  después de T(75). La comparación, en sus gens 26-30 y 16-30.

**Qué se mide** (la misma cuenta en cada fila, LEC-016; `mediciones/analizar_evaluaciones.py`):
- **Sensibilidad a la brújula:** la de `analizar_brujula.py`: `sens_brujula / sens_ticks` por fila de agente, promedio de
  las filas de la ventana (con K = 5, cada cerebro cuenta una vez por episodio).
- **Manzanas por agente:** `manzanas_prom` del CSV de `main.py`, promedio de las filas de la ventana.
- **Lo que ve la selección:** en cada selección (una generación del AG), el Spearman entre la sensibilidad de **un
  episodio** de cada agente y el fitness con que lo eligió la selección (con K = 5, `fitness_prom`; con una evaluación, el
  de su episodio), con 10 agentes o más. Una cuenta por episodio, mediana de todas las de la ventana: con una evaluación es
  la de `analizar_brujula.py` (+0,132 en las móviles, gens 16-30).
- **Por qué la sensibilidad de un episodio** (visto al releer los datos del ruido, antes de correr): la sensibilidad también
  es ruidosa (se repite 0,44 entre episodios), y promediarla sube el Spearman por sí sola. En los cerebros congelados de la
  gen 30 (`results/medicion_ruido_fitness_20261116/`), contra el fitness promedio de los 5 episodios, la sensibilidad de un
  episodio da +0,143 (mediana de semilla y episodio; promedio de las semillas, +0,179) y la promediada, +0,271. Con un
  episodio en los dos lados, +0,144. El "+0,27" del ruido promediaba las dos: **con la misma cuenta, lo proyectado para K
  = 5 es +0,14 a +0,18, no +0,27.** La promediada contra `fitness_prom` se informa aparte, solo para K = 5.

**Criterio, fijado antes de correr** (el de las móviles, con el control nuevo y un tamaño mínimo, LEC-018):
1. **Aprende la brújula:** en 4 de 5 semillas, la sensibilidad en las gens 26-30 es ≥ 0,02 rad/tick y mayor que la de la
   misma semilla en la línea base, en las móviles y en el control. **Tamaño mínimo:** el promedio de las 5 semillas es al
   menos 1,5 veces el de las móviles (+0,0268: al menos +0,040) y al menos 1,5 veces el del control (si el del control da
   menos de +0,0268, alcanza con +0,040).
2. **Sin dejar de comer:** manzanas por agente en las gens 26-30, promedio de las 5 semillas, al menos el 90% de las de las
   móviles (1,09: al menos 0,98).
3. **Pasa si cumple 1 y 2.**
- **Se lee con la selección:** lo que ve la selección en las gens 16-30 sube al menos +0,03 sobre las móviles (+0,132) y
  sobre el control, en la mediana, y sobre las móviles en 4 de 5 semillas. Si 1 se cumple sin eso, no se atribuye a que la
  selección vea la brújula. Como lo proyectado es poco, puede que la selección sea mejor en general (elija mejor por comida
  y por acercarse) y la brújula suba con eso: se mira en los términos del fitness.
- **Contra el control:** si el control llega a lo mismo o más, la respuesta es "más generaciones, no más evaluaciones". La
  teoría simple dice que por tick gana una evaluación ([ruido](#ruido-fitness), el ajuste a la propuesta).
- La puerta (el criterio del ítem 5) se informa, sin criterio propio.

**Controles.**
- **Sin el argumento, `medir_puerta.py` da lo mismo que antes, y con `evaluaciones=1` también.** Tres corridas cortas
  (semilla 1 con la condición, 3 generaciones; semilla 2 sin evolución y sin flags, 2; la 1 con `congelar=2`, 4): los 9 CSV
  con el mismo SHA-256 desde f7aba32 y con el código nuevo, y los 3 de la primera con `evaluaciones=1`. **Hecho: iguales.**
- **Una prueba corta antes de la tanda** (K = 5 con 3 generaciones; `reloj=5` con 7). **Hecha:** el episodio 1 es byte a
  byte la gen 1 publicada (el CSV de `main.py`, y las 60 filas de agentes en las 55 columnas comunes, salvo `aporte`); cada
  cerebro juega 5 episodios con un solo hash; `lugar_prom` es el del promedio recalculado desde el CSV; la élite siguiente
  es la primera del promedio, y los 68 y 69 padres de las copias y los cruces están en el pool del promedio (en el del quinto
  episodio, 60 y 61). En el control, las gens 1-4 son byte a byte las publicadas y la 5 dura 960 ticks (la publicada, 1.135).
- **En la tanda:** lo mismo en las 5 semillas. Además, el `evolve` real corre después de los episodios 5, 10, …, 145 (29
  veces), sin ningún cruce, copia ni mutación afuera de él y con alguno adentro; cada episodio dura a lo sumo el límite de su
  generación del AG, y todos nacen con la llave roja. En el control, el límite de la ⌈n/5⌉, hasta la 30.
- **La mutación adaptativa:** cuántas selecciones tienen desvío / media del fitness < 0,15, donde la mutación sube 2,5 veces.
  Con el promedio el desvío baja: se informa por condición.
- Las 10 corridas terminan con `MEDICION inconsistencias=0` (contadas, LEC-017).

**Tiempo:** las 10 corridas a la vez, con `python -u`; unas 1 a 1,5 h.

**Cómo se corrió.** Las 10 corridas en una tanda, en 1 h 45 min (de 20:56 a 22:41). La salida, en
`results/medicion_varias_evaluaciones_20261116/` (fuera del repo). Las tablas, con `mediciones/analizar_evaluaciones.py`,
probado antes de leer nada nuevo contra la tanda publicada, vestida de `evaluaciones=1` y `reloj=1`: reproduce sus
números (+0,0268 de sensibilidad, 1,089 manzanas, +0,132 de selección, 46 puertas) y, con K = 1, las tres columnas dan
igual. Lo demás (la trayectoria, la puerta, el ítem 5), con un script de la sesión.

**Controles.**
- **Las 10 corridas terminaron con `MEDICION inconsistencias=0`** (las 10 líneas contadas), y sus logs dicen los pesos y
  `CROSSOVER_RATE=0.2` (10 de 10). Las 5 de K = 5: `episodios=150 evolve=29` (después de los episodios 5, 10, …, 145),
  `llamadas_ag_afuera=0` y de 2.193 a 2.226 adentro.
- **Lo de antes, byte a byte:** el episodio 1 de K = 5 es la gen 1 publicada (el CSV de `main.py` y las filas de agentes)
  y las gens 1-4 del control son las publicadas (también las de agentes, con `aporte`), 5 de 5; desde ahí difieren.
- **Cada cerebro jugó 5 episodios con un solo hash** en las 150 generaciones del AG (30 por semilla). `lugar_prom` es el
  del promedio recalculado desde el CSV (0 diferencias), la élite siguiente es la primera del promedio (145 de 145), y los
  10.149 padres de las copias y los cruces están en el pool del promedio; en el del quinto episodio, 7.561 (el 74%): **la
  selección usó el promedio.**
- **Los límites:** ningún episodio de K = 5 pasa el de su generación del AG, y ninguna generación del control el de la
  ⌈n/5⌉ (hasta la 30); llegan al límite 296 de 750 episodios y 262 de 900 generaciones. Todos nacen con la llave roja.
- **La mutación adaptativa no se disparó nunca:** 0 de 145 selecciones con K = 5, 0 de 765 en el control y 0 de 145 en
  las móviles tienen desvío / media < 0,15. No hay mutación de más que explique una diferencia.
- **El costo:** K = 5 gastó de 181.106 a 192.005 ticks; el control los iguala en las 5 semillas, entre la generación 149 y
  la 161 (corrió hasta la 180). Las móviles, de 36.356 a 39.855. La línea base y la comparación son las publicadas (sus 10
  SHA-256, iguales).

<details><summary>SHA-256 de las 10 corridas (se regeneran con medir_puerta.py ... evaluaciones=5 o reloj=5 desde el commit de esta sesión)</summary>

| Semilla | K = 5, `corrida_*.csv` | K = 5, `agentes_*.csv` |
|---|---|---|
| 1 | `c7168e6ec8492a2ff6d7efc19f849902190c3bb7c7e0c85cdb8d2010e3c25edc` | `dfdc4fc96f9785babc7c286bf3dc55a01f4450bb6add76dddf7ffd71e7e67c3f` |
| 2 | `f50011a9762f4a95cd395e89a6147ff157db0789efed84c1e114c38a48d1cdd1` | `cbf86468eac9ff224bf381bbdd652571e97fd0c951dc50c9393abac25766ac8c` |
| 3 | `6b4e562f05b310b096776a30ec08fb24d965d544f5cc53c21262b6ef1981ff20` | `7b4b49d9f67b9e3624d57ba24062ac639059d6ac378b4147f9fadb1697829226` |
| 4 | `720c49da5ea97348a2bb13a4dfc66fb44318e6af7877da28b46f5b8a4c42c932` | `a1b24c9ec4a589b7403334412fe3f1eaf0f75f1125c05847349a8237d51fc404` |
| 5 | `b90b7ba7095e40842f13166e71c741ab8d1749c9e9b4513edb4d5a7907565cdc` | `bc47bdcee4b2b771d0ba58405dfbec099cf7b289083480d44b255414645c3d9f` |

| Semilla | Control, `corrida_*.csv` | Control, `agentes_*.csv` |
|---|---|---|
| 1 | `03104bbbd7f0b9b7bb76321c46746e3e5514c934e631710be91a3ff34b8ab270` | `42bf67751e14267b8699cfaef061bb891bc3ae466c55a75ad92be90882530d02` |
| 2 | `f48e8eb3562b6866942a6426c986b2fdaaddbee1dda443527a9d0f859776aed0` | `f6eff96722f5d367ed13ed1e838bf800c3c7bae097ca897c661afbacee5abe85` |
| 3 | `3749e38f7c7c9837ccc7e5fd5d878538c0031ac07ca90ded31f8e610ca0c0a19` | `71ba4a0ea32b33182528c9ed2dc673ec84964630771b090e4b658f1e9311bbce` |
| 4 | `19a03f5029164c62e9c09422d50751654acce078d16d35e2bc3c37eda21e6036` | `ec19367946c2a772d79969765c2e812437cf70cd12a2af840589077e18681697` |
| 5 | `f5aa8af8d51e34dbdf963579181c94a4eee0c7b6e7cb96ee70a9e02c8485bd70` | `72ddcffdc2fdd3c732f12e79a31c5e770f5b78d6dac8f55021a45ba5c7be2e3d` |

</details>

**El criterio** (sensibilidad a la brújula, gens 26-30 de K = 5 y de las móviles; en el control, su ventana en ticks, que
según la semilla empieza entre la generación 123 y la 135 y termina entre la 149 y la 161; rad/tick):

| Semilla | K = 5 | Control de igual costo | Móviles (una evaluación) | Sin evolución (móviles) |
|---|---|---|---|---|
| 1 | +0,0586 | **+0,0888** | +0,0123 | +0,0010 |
| 2 | +0,0378 | **+0,1091** | +0,0620 | −0,0023 |
| 3 | +0,0315 | **+0,0492** | +0,0265 | +0,0034 |
| 4 | +0,0174 | **+0,1009** | −0,0064 | +0,0015 |
| 5 | +0,0024 | +0,0062 | +0,0398 | −0,0004 |
| **Promedio** | +0,0296 | **+0,0708** | +0,0268 | +0,0007 |
| 1. ≥ 0,02 y mayor que la línea base, las móviles y el control | **0 de 5** | | | |
| Tamaño mínimo: pide +0,106 (1,5 veces el control) | 1,10 veces las móviles, 0,42 veces el control | | | |
| 2. Manzanas por agente (% de las móviles) | 1,145 (**105%**) | 1,056 (97%) | 1,089 | 0,311 |

**No pasa.** K = 5 pierde contra el control en las 5 semillas, y por mucho: el control aprende la brújula 2,4 veces más
con los mismos ticks. Sin el control en la cuenta, K = 5 pasa 0,02 y les gana a la línea base y a las móviles en 2 de 5
(la 1 y la 3), con un promedio 1,10 veces el de las móviles: casi lo mismo por generación, a 5 veces el costo. Come un
poco más (105%).

**Lo que ve la selección** (gens 16-30 de K = 5 y de las móviles; en el control, su ventana en ticks):

| | K = 5 | Control | Móviles | Sin evolución |
|---|---|---|---|---|
| Sensibilidad de un episodio ↔ fitness de la selección (mediana) | +0,145 | **+0,230** | +0,132 | −0,017 |
| Por semilla | +0,25 · +0,10 · +0,20 · +0,14 · +0,09 | +0,39 · +0,21 · +0,18 · +0,30 · +0,12 | +0,14 · +0,26 · +0,15 · +0,03 · +0,12 | |
| Informativo, K = 5: la sensibilidad promedio de los 5 episodios ↔ `fitness_prom` | +0,211 | | | |
| Informativo, K = 5: sensibilidad ↔ fitness del mismo episodio (lo que vería una evaluación) | +0,127 | | | |

**No sube:** +0,013 sobre las móviles (pedía +0,03) y sobre ellas en 3 de 5 semillas. Promediar el fitness lleva lo que
ve la selección de +0,127 (un episodio) a +0,145: lo que decía la proyección corregida antes de correr (+0,14 a +0,18).
Con la sensibilidad también promediada, +0,211, debajo del +0,27 del ruido. La selección del control ve la brújula mucho
más (+0,23), con un solo episodio. Lo más probable, sin medirlo: no es que su fitness tenga menos ruido, sino que su
población aprendió más, y en ella acercarse y abrir la puerta pagan (abajo).

**Cuánto sube, y cuándo** (por sexto de los ticks de K = 5, promedio de las semillas: sensibilidad · % de agentes con
más de 0,02 · agentes con la puerta abierta, por episodio o generación):

| | 1/6 | 2/6 | 3/6 | 4/6 | 5/6 | 6/6 |
|---|---|---|---|---|---|---|
| K = 5 | +0,003 · 22% · 0,11 | +0,009 · 28% · 0,10 | +0,014 · 36% · 0,16 | +0,018 · 43% · 0,19 | +0,021 · 47% · 0,14 | +0,030 · 59% · 0,18 |
| Control | +0,009 · 30% · 0,30 | +0,028 · 47% · 2,81 | +0,047 · 61% · 4,38 | +0,057 · 70% · 3,85 | +0,067 · 76% · 6,14 | **+0,072 · 78% · 6,63** |

El control va adelante desde el primer sexto y la diferencia crece. En la mitad del costo ya está más arriba que K = 5
al final.

**Por qué gana el control:** lo que dijo la teoría simple, fijado antes de correr ([ruido](#ruido-fitness), el ajuste a
la propuesta). Con un ranking que se repite r entre episodios, una evaluación elige con precisión ~√r y cinco con
√(5r / (1 + 4r)). En los ticks de un episodio por cerebro, una evaluación hace 5 selecciones y K = 5 hace una: empuja
√(5 (1 + 4r)) veces más, de 2,4 (r = 0,04, el de las gens 26-30) a 3,5 (r = 0,35, el de las 1-5). Medido: 2,4 veces. La
selección de un episodio es floja, pero cinco flojas empujan más que una precisa, y cada generación trae además su
mutación.

**La puerta y el juego** (abrir la puerta, gens 16-30 de K = 5 y de las móviles, y la ventana en ticks del control; los
términos, en las últimas 5 o su ventana):

| | K = 5 | Control | Móviles | Sin evolución |
|---|---|---|---|---|
| Abren la puerta de madera (por semilla) | 66 (7, 1, 2, 42, 14) | **2.188** (1.057, 362, 1, 767, 1) | 46 (10, 35, 0, 0, 1) | 11 |
| Por episodio o generación | 0,18 | **5,48** | 0,61 | 0,15 |
| Criterio del ítem 5 (≥ 1 por generación en la ventana final y más que la línea base) | 0 de 5 | **3 de 5** | 2 de 5 | — |
| Comida · acercarse · supervivencia · puzzle · fitness · edad | 8,0 · 10,2 · 9,5 · 0,1 · 24,5 · 983 | 7,4 · **18,4** · 9,0 · **2,9** · 32,1 · 928 | 7,4 · 9,0 · 9,1 · 0,4 · 22,8 · 942 | 2,1 · 0,5 · 8,8 · 0,1 · 20,1 · 894 |

En las 180 generaciones que corrió, el control de las semillas 1, 2 y 4 pasa la puerta de madera de forma sostenida:
desde la generación 90, alguien la abre en 91 de 91 generaciones en la 1 y en la 4, y en 63 de 91 en la 2. La llave
dorada se la llevan 993, 569 y 804 agentes (en 134, 108 y 108 generaciones), y 4 abren la puerta de hierro (3 en la
semilla 2, 1 en la 4). Nadie abre el cofre. Las semillas 3 y 5 abren la puerta de madera 3 veces cada una. Con K = 5,
la llave dorada la agarran de 0 a 6 agentes por semilla en los 150 episodios.

**El control, más largo** (por número de generación, promedio de las 5 semillas: sensibilidad · manzanas · puerta abierta
por generación):

| Gens 26-30 | 56-60 | 86-90 | 116-120 | 145-149 |
|---|---|---|---|---|
| +0,015 · 1,05 · 0,9 | +0,040 · 1,07 · 3,7 | +0,052 · 1,04 · 5,5 | +0,070 · 1,04 · 7,9 | +0,076 · 1,03 · 5,3 |

- **En sus gens 26-30 está más abajo que las móviles** (+0,015 contra +0,027), y en los ~38.000 ticks de las móviles (su
  generación 36 a 39), en +0,020. El control cambia dos cosas contra las móviles, el largo y el reloj (con el lento, sus
  primeras 20 generaciones duran 960 ticks), y a igual costo que ellas no va adelante: **lo que pesa es el largo.** Para
  atribuirlo del todo falta la corrida larga con el reloj de siempre (LEC-019).
- **Cuándo pasa 0,02 para quedarse** (media de 5 generaciones, arriba en las 5 siguientes): la semilla 1 en la 14, la 2
  en la 22, la 4 en la 51 y la 3 en la 95; la 5, nunca (+0,011 en las 145-149).

**El ruido, por generación** (con K = 5, el ranking del fitness entre los 5 episodios de una generación: Spearman,
mediana de las generaciones del tramo; responde el ítem "en qué generación se vuelve suerte" de mejoras futuras, con la
población de K = 5):

| Gens 1-5 | 6-10 | 11-15 | 16-20 | 21-25 | 26-30 |
|---|---|---|---|---|---|
| 0,35 | 0,23 | 0,15 | 0,08 | 0,07 | 0,04 |

Cae a medida que la población converge: debajo de 0,3 desde la 6 y debajo de 0,1 desde la 16. Con el promedio de los 5,
por Spearman-Brown, de 0,73 a 0,17.

**Lectura.**
1. **Varias evaluaciones no sirven: por tick, pierden.** K = 5 da 0 de 5 contra el control y pierde en las 5 semillas
   (+0,030 contra +0,071). Contra las móviles, a igual número de generaciones, gana apenas (1,10 veces, 2 de 5) por 5
   veces el costo.
2. **Promediar el fitness casi no hace visible la brújula** (+0,145 contra +0,127 con un episodio y +0,132 en las
   móviles), como decía la proyección corregida antes de correr. El "+0,27" del ruido salía de promediar también la
   sensibilidad (LEC-021).
3. **Más generaciones gana, por mucho, como decía la teoría fijada antes:** 2,4 veces la sensibilidad, en 5 de 5
   semillas (la cuenta simple da de 2,4 a 3,5). La selección de un episodio es débil pero se acumula.
4. **Corrido 5 veces más largo, el juego aprende la brújula y pasa la puerta.** El control es lo mejor medido:
   - +0,071, por encima del laboratorio con cruce 0,2 (+0,062);
   - 4 de 5 semillas ≥ 0,02 y por encima de la línea base y de las móviles;
   - el 78% de los agentes arriba de 0,02;
   - el 97% de la comida de las móviles;
   - la puerta se abre 5 veces por generación (ítem 5: 3 de 5, el mejor), y tres semillas llegan a la llave dorada.

   No era la hipótesis: es el control, con el reloj lento y el currículo hasta el final. A los ticks de las móviles no va
   adelante, así que lo que pesa es el largo. La semilla 5 no aprende ni en 150 generaciones, y la 3 tarda hasta la 95.
5. **El ruido crece a medida que la población converge:** el ranking se repite 0,35 en las gens 1-5 y 0,04 en las 26-30.
   Con 30 generaciones se cortaba la corrida justo cuando la selección ya era casi a ciegas y la brújula recién subía.

**Qué sugiere** (lo decide Fer):
- **El switch de varias evaluaciones no va:** por tick, pierde contra más generaciones. El ítem se cierra en mejoras
  futuras.
- **Lo siguiente: las corridas largas como condición propia, con su criterio fijado.** La condición de las móviles a 150
  generaciones con el reloj de siempre, contra este control (el mismo largo con el reloj lento) y una línea base larga.
  Diría si el reloj importa y dejaría la referencia nueva para lo que sigue. ~2 h de corridas, sin código (`medir_puerta.py`
  ya corre cualquier largo).
- **Con la puerta abriéndose, el cuello se corre:** en el control, tres semillas llegan a la llave dorada y cuatro agentes
  abren la puerta de hierro; nadie, el cofre. El embudo de la puerta de hierro y del cofre se mide sobre estos CSV, sin
  correr nada.
- **Las semillas 3 y 5:** por qué una tarda 95 generaciones y la otra no aprende en 150 (¿se quedan en comer?), sobre
  estos CSV.

---

<a id="corridas-largas"></a>

## Las corridas largas como condición propia: 150 generaciones con el reloj de siempre (2026-11-20)

**La pregunta** (sugerida por [varias evaluaciones](#varias-evaluaciones), lectura 4; el ítem de
[mejoras futuras](../product/mejoras_futuras.md#aparecido-con-varias-evaluaciones--2026-11-16)): el control de igual
costo de varias evaluaciones, la condición de las móviles corrida ~150 generaciones con `reloj=5`, es lo mejor medido en
el juego (brújula +0,071 en 4 de 5 semillas; la puerta de madera sostenida en 3 de 5). Pero cambia dos cosas contra las
[móviles](#fortalezas-moviles) publicadas (30 generaciones): el largo y el reloj. Con `reloj=5`, la generación n dura y
nace como la ⌈n/5⌉: el límite de ticks crece cada 20 generaciones en vez de cada 4, y el currículo sigue hasta el final.
¿Aprende igual con el reloj de siempre? Si sí, lo que pesa es el largo (LEC-019), y la corrida larga queda como la
referencia nueva. Medición de una sesión, sin cambios en `src/`, `main.py` ni `config.py`.

**Diseño.** Cambia una sola cosa contra cada comparación:
- **Contra las móviles publicadas, el largo:** las 30 primeras generaciones de la corrida larga son las publicadas, byte a
  byte (en los controles); desde la 31 sigue con el reloj de siempre (`main._ticks_de_generacion`: 960 + 180 ×
  ⌊(n − 1)/4⌋ ticks de límite, 7.620 en la 150).
- **Contra el control de varias evaluaciones, el reloj:** el mismo largo, con el reloj lento. El control ya está corrido
  (`results/medicion_varias_evaluaciones_20261116/`, `*_reloj5_evolucion.csv`, 180 generaciones; sus SHA-256, en
  [varias evaluaciones](#varias-evaluaciones)) y no se vuelve a correr.
- **El currículo, hasta el final.** `curriculo30` lo corta en la 30: desde la 31 nacerían sin la llave roja, la brújula
  apuntaría a la llave y la sensibilidad, que se mide con la etapa 1, dejaría de medirse. Argumento nuevo en
  `medir_puerta.py`, el único código de la sesión: **`curriculo=N`** fija `CURRICULO_HASTA_GENERACION` en N (va sin
  `curriculo30`; con N = 30 es `curriculo30`). En el control tampoco se corta (`TOPE_RELOJ`).
- **La comida no reaparece dentro de una generación** (`world.py:380`): la generación termina cuando se mueren todos de
  hambre o en el límite. En el control, entre las gens 21 y 150, la más larga duró 2.132 ticks; con el reloj de siempre
  el límite casi no va a cortar. Costo estimado: ~200.000 ticks por semilla. El control gastó de 177.221 a 192.754 hasta
  su generación 150, y de 216.644 a 235.050 hasta la 180.

**Las corridas** (semillas 1 a 5, la condición de las móviles con el currículo hasta el final):
- **Larga:** `medir_puerta.py . SALIDA S evolucion 150 acercarse deslizar fortalezas-moviles curriculo=150 cruce=0.2
  pesos=FITNESS_ACERCARSE:40,FITNESS_EXPLORATION:0,FITNESS_ANTI_CIRCLE:0`.
- **Línea base larga:** `sin_evolucion 150 acercarse deslizar fortalezas-moviles curriculo=150`. Sin evolución, el cruce
  y los pesos no cambian lo que hacen los agentes.
- **Comparaciones:** el control (`reloj=5`) y las móviles publicadas (`results/medicion_fortalezas_moviles_20261116/`).

**Qué se mide** (la misma cuenta en cada fila que en [varias evaluaciones](#varias-evaluaciones), LEC-016 y LEC-021):
- **Sensibilidad a la brújula:** `sens_brujula / sens_ticks` por fila de agente, promedio de las filas de la ventana.
- **Manzanas por agente:** `manzanas_prom` del CSV de `main.py`, promedio de las filas de la ventana.
- **Lo que ve la selección:** dentro de cada generación con 10 agentes o más, el Spearman entre la sensibilidad y el
  fitness; mediana de las generaciones del tramo.
- **La puerta:** `agentes_puerta_madera` del CSV de `main.py` (con el currículo, los que la abrieron; se cruza con
  `abrio` de `agentes_*.csv`).
- **El costo:** la suma de la columna `ticks`, por semilla.

**Criterio, fijado antes de correr** (ventana: gens 146-150; LEC-018). Como referencia, ya medido: el control, en sus
gens 146-150, da +0,075 de sensibilidad (de +0,010 a +0,118) y 1,05 manzanas.
1. **Aprende la brújula:** en 4 de 5 semillas, la sensibilidad es ≥ 0,02 rad/tick y mayor que la de la línea base larga
   de la misma semilla. **Tamaño mínimo:** el promedio de las 5, al menos 1,5 veces el de las móviles (+0,0268: al menos
   +0,040).
2. **Sin dejar de comer:** manzanas por agente, promedio de las 5 semillas, al menos el 90% de las de las móviles (1,089:
   al menos 0,98).
3. **Pasa la puerta** (el criterio del ítem 5, ahora como criterio): en 4 de 5 semillas, al menos 1 agente por generación
   con la puerta de madera abierta, en promedio, y más que la línea base larga (un empate no cuenta).
- **Queda como la referencia nueva si cumple 1 y 2.** El 3 es un veredicto aparte: si se cumple, es la primera condición
  que pasa el criterio del ítem 5.
4. **El reloj** (la pregunta de LEC-019), con la sensibilidad, en dos lecturas:
   - **a igual generación:** las gens 146-150 de la larga y del control;
   - **a igual costo en ticks:** por semilla, el presupuesto P es el menor entre T_L(150) y T_C(180), los ticks
     acumulados de la larga y del control. La corrida que gastó P se lee en sus últimas 5 generaciones; la otra, hasta su
     primera generación con T(n) ≥ P, en las que terminan después del comienzo de esas 5 (las ventanas en ticks de
     varias evaluaciones).

   En cada lectura, con q = promedio de la larga / promedio del control:
   - **el reloj importa:** q < 0,67 o q > 1,5, y la larga del mismo lado del control (arriba si q > 1,5; abajo si
     q < 0,67) en 4 de 5 semillas;
   - **no se distingue:** q entre 0,67 y 1,5;
   - **sin decidir:** q afuera, pero del mismo lado en menos de 4 de 5.

   Con 5 semillas, que 4 de 5 queden del mismo lado sale por azar el 37,5% de las veces (de cualquiera de los dos): por
   eso va con el tamaño. Lo esperado, por el control a los ticks de las móviles (no iba adelante): no se distingue.
- **Se lee con:**
  - **la selección**, por tramo de 30 generaciones, en la larga, el control y la línea base; en las 16-30 la larga tiene
    que dar el +0,132 de las móviles;
  - **la trayectoria:** cuándo pasa 0,02 cada semilla para quedarse (la media de las gens n − 4 a n ≥ 0,02, y también la
    de cada una de las 5 ventanas siguientes: la cuenta que da lo publicado del control, la 1 en la 14, la 2 en la 22, la
    4 en la 51, la 3 en la 95 y la 5 nunca), y la sensibilidad en las gens 26-30, 56-60, 86-90, 116-120 y 146-150.
- **Se informan, sin criterio:** la puerta sostenida (desde la 90, en cuántas generaciones alguien la abre), la llave
  dorada, la puerta de hierro y el cofre; los términos del fitness; la puerta y la comida contra el control; el costo y
  cuántas generaciones llegan al límite.

**Controles.**
- **Sin el argumento, `medir_puerta.py` da lo mismo que antes. Hecho:** las tres corridas cortas de las sesiones
  anteriores (semilla 1 con la condición y `curriculo30`, 3 generaciones; semilla 2 sin evolución y sin flags, 2; la 1 con
  `congelar=2`, 4): los 9 CSV con el mismo SHA-256 desde c8009f1 y con el código nuevo. Con `curriculo=30` en lugar de
  `curriculo30`, la primera da los mismos 3 archivos (mismo nombre, mismos bytes). Con `curriculo=2` (sin evolución, 3
  generaciones), `etapa_inicial` es 1, 1 y 0: la manipulación llega. `curriculo30 curriculo=5` corta con un error.
- **En la tanda:**
  - las primeras 30 generaciones son las publicadas: el `corrida_*.csv` de la larga, cortado en la cabecera y 30 filas, da
    el SHA-256 publicado de las móviles, y el de la línea base larga, el de la publicada sin evolución (5 de 5 cada uno);
    en `agentes_*.csv` y `geometria_*.csv`, las gens 1-30 son las publicadas, salvo `curriculo_hasta` (150 contra 30) y el
    `aporte` de la gen 30 (en la publicada no hubo selección después);
  - todos nacen con la llave roja (`etapa_inicial` = 1 en las 150 generaciones de las 10);
  - ninguna generación pasa su límite;
  - los logs dicen `CURRICULO_HASTA_GENERACION=150` (10 de 10), y los pesos y `CROSSOVER_RATE=0.2` (las 5 con evolución);
  - las 10 corridas terminan con `MEDICION inconsistencias=0` (contadas, LEC-017).
- **El script de análisis,** probado antes de leer nada nuevo: contra la tanda publicada de las móviles (+0,0268 de
  sensibilidad, 1,089 manzanas, +0,132 de selección) y contra el control (lo publicado de "El control, más largo" y la
  trayectoria).

**Tiempo:** las 10 corridas a la vez, con `python -u`; ~2 h.

**Cómo se corrió.** Las 10 corridas en una tanda, en 1 h 23 min (de 18:07 a 19:30). La salida, en
`results/medicion_corridas_largas_20261120/` (fuera del repo). Las tablas, con `mediciones/analizar_largas.py`
(`python mediciones/analizar_largas.py LARGA CONTROL MOVILES`, las tres carpetas), probado antes de leer nada nuevo:
- con la tanda publicada de las móviles en el lugar de la larga, da sus números: +0,0268 de sensibilidad, 1,089
  manzanas, +0,132 de selección (gens 16-30) y el criterio del ítem 5 en 2 de 5;
- contra el control, la tabla de "El control, más largo" y la trayectoria publicadas (14, 22, 95, 51 y nunca).

Dos números publicados en [varias evaluaciones](#varias-evaluaciones) salen con otra cuenta, sin cambiar lo que se leyó
ahí: el +0,076 del control en sus gens 145-149 es +0,0755 (un redondeo), y el +0,020 a los ~38.000 ticks de las móviles
es la media de las 5 generaciones hasta el corte (+0,0204); con la ventana en ticks del criterio, +0,0186. Los dos,
debajo de las móviles (+0,027).

**Controles, hechos.**
- **Las 10 corridas terminaron con `MEDICION inconsistencias=0`** (las 10 líneas contadas), con 9.000 filas de agentes
  cada una (150 × 60). Los logs dicen `CURRICULO_HASTA_GENERACION=150` (10 de 10), y los pesos y `CROSSOVER_RATE=0.2`
  (las 5 con evolución).
- **Las primeras 30 generaciones son las publicadas:** el `corrida_*.csv` cortado en la cabecera y 30 filas da el
  SHA-256 publicado, 5 de 5 en la larga (el de las móviles) y 5 de 5 en la línea base larga (el de la publicada sin
  evolución). En `agentes_*.csv` y `geometria_*.csv`, las gens 1-30 son las publicadas salvo `curriculo_hasta` y el
  `aporte` de la gen 30 (10 de 10).
- **Todos nacen con la llave roja** (`etapa_inicial` = 1 en las 1.500 generaciones), ninguna generación pasa su límite,
  y `agentes_puerta_madera` es, en cada generación, la suma de `abrio` (0 diferencias).
- **La mutación adaptativa no se disparó:** 0 de 149 selecciones con desvío / media del fitness < 0,15, en cada una de
  las 5 largas.
- **El costo:** la larga gastó de 190.522 a 206.013 ticks (lo estimado: ~200.000); de 8 a 13 de sus 150 generaciones
  llegan al límite, y la más larga desde la 21 duró de 1.946 a 2.204 ticks. El control, hasta su generación 150, de
  177.221 a 192.754 (llegan al límite de 42 a 61); la línea base larga, de 208.901 a 217.402.

<details><summary>SHA-256 de las 10 corridas (se regeneran con medir_puerta.py ... curriculo=150 desde el commit de esta sesión)</summary>

| Semilla | Larga, `corrida_*.csv` | Larga, `agentes_*.csv` |
|---|---|---|
| 1 | `466685df6d88e605291defdc8488b58b259d5fd18047d361637bc60dc411afe2` | `e7a685bea695530b510fd2b4f4b22d3ac00ee027f85804f77f80b7f7740428e4` |
| 2 | `39fadb1d7bc68643c40fe10f1379d724589ce68dc39db556e9439e61b0157a62` | `3b95cd9945f5a1e6aeb9ad98d1e0d4f32d09373b61d7fa42b99a94395cfdcfae` |
| 3 | `e506b2ae98769b214b600f76b96914d334dabc944e2c30e0cc0ff4373ff4aa9e` | `a1e8d4a29b5b17a9c0d4f0ab3e4c28f2d1b99d59cf40648eb46279d163fac2aa` |
| 4 | `4c090493607ebbd4dc0fd4bad3ea5be8928a532fc805c0361d7dca2311afbc9d` | `929e1804ecd931cec0e3fc61db7be585740ee8939caca11d6a68a33dc9697e55` |
| 5 | `21998dbdc1801908b94b0103607ab3c13e970cf8e722971432c5f5f9d7187a79` | `48e624f57a48d5f6d23154f1e430845c0ba7250a5f67289229b0aa370644a43d` |

| Semilla | Línea base larga, `corrida_*.csv` | Línea base larga, `agentes_*.csv` |
|---|---|---|
| 1 | `4cbe6f3c1ee4fa7a860f245ed405c85713d3045ff04ec16d7468ad360e1c43b2` | `5823eae76b9a0ed8ab3d10e3b40212d3b1b54befb5becccc44c135643f36684c` |
| 2 | `b06de46e0f341ba6c0623e4ffdfb8c01539067fb478a77fb7a08153d282c403f` | `0928dae6955728625a3a9f1a80c146c8ed2f598d474bb6411c083763faa47f13` |
| 3 | `cb2c343305f21df035d072e12e7abd5bad7f3827d8fd609fc4fc9beaf29a140d` | `7d2eff00f0b492c44cd3e92be3fced03861a24b71fef7f914cd0bb4a9be98112` |
| 4 | `5d3c087ff8b228d079a84c893a5c92b354b935302216e2ec04ae3652edfe2fe3` | `16139001dc16d19704994be90baf208b011b31ad1c30b6c4f42c74b8e647f0e3` |
| 5 | `fef18951e0113c24419767703f7a19039ee0eba158e501d72a4193ac4fa29170` | `8c4bd1da8daba33e9556d4fe5dabf6156d1b4274fa76eba396a0f101cfa72fa1` |

</details>

**El criterio** (gens 146-150; las móviles y su línea base, en sus gens 26-30; sensibilidad a la brújula en rad/tick ·
manzanas por agente · agentes por generación con la puerta de madera abierta):

| Semilla | Larga | Línea base larga | Control (reloj lento) | Móviles (30 gens) | Sin evolución (móviles) |
|---|---|---|---|---|---|
| 1 | **+0,0830** · 1,213 · 12,0 | −0,0008 · 0,400 · 0,2 | +0,0965 · 0,983 · 15,2 | +0,0123 · 1,010 · 1,2 | +0,0010 · 0,270 · 0,4 |
| 2 | **+0,0980** · 1,073 · 8,0 | +0,0020 · 0,383 · 0 | +0,1183 · 0,897 · 0,2 | +0,0620 · 0,937 · 4,8 | −0,0023 · 0,303 · 0 |
| 3 | **+0,1116** · 0,987 · 13,4 | −0,0003 · 0,370 · 0 | +0,0485 · 1,203 · 0 | +0,0265 · 1,210 · 0 | +0,0034 · 0,277 · 0,4 |
| 4 | **+0,0902** · 1,063 · 15,0 | +0,0012 · 0,357 · 0 | +0,1041 · 1,067 · 15,2 | −0,0064 · 1,150 · 0 | +0,0015 · 0,380 · 0,6 |
| 5 | **+0,0510** · 1,160 · 3,0 | −0,0008 · 0,383 · 0 | +0,0100 · 1,117 · 0 | +0,0398 · 1,137 · 0 | −0,0004 · 0,323 · 0 |
| **Promedio** | **+0,0868 · 1,099 · 10,3** | +0,0003 · 0,379 · 0,04 | +0,0755 · 1,053 · 6,1 | +0,0268 · 1,089 · 1,2 | +0,0007 · 0,311 · 0,28 |

1. **Aprende la brújula: 5 de 5** (≥ 0,02 y mayor que la línea base larga; pide 4). Promedio +0,0868: 3,2 veces el de
   las móviles (pide 1,5, +0,040). **Cumple.**
2. **Sin dejar de comer:** 1,099 manzanas, el 101% de las móviles (pide el 90%, 0,98). **Cumple.**
3. **Pasa la puerta: 5 de 5** (al menos 1 por generación y más que la línea base larga; pide 4), de 3,0 a 15,0 por
   generación. **Cumple.**

**Pasa los tres, en las 5 semillas: es la referencia nueva, y la primera condición que pasa el criterio del ítem 5.**
Las móviles daban 2 de 5, y el control, 3 de 5 en su ventana en ticks y 2 de 5 en sus gens 146-150 (la semilla 2 la abre
0,2 veces por generación).

**4. El reloj** (sensibilidad; q = promedio de la larga / promedio del control):

| Lectura | Larga | Control | q | La larga, arriba / abajo del control | Veredicto |
|---|---|---|---|---|---|
| A igual generación (146-150) | +0,0868 | +0,0755 | 1,15 | 2 / 3 | **No se distingue** |
| A igual costo en ticks | +0,0868 | +0,0715 | 1,21 | 3 / 2 | **No se distingue** |

A igual costo, el presupuesto lo pone la larga en las 5 semillas (P = T_L(150)): se lee en sus gens 146-150, y el
control, según la semilla, entre la 152-156 y la 164-170 (+0,0924, +0,1115, +0,0520, +0,0856 y +0,0161). Ahí la comida
es la misma (1,099 contra 1,093) y la puerta, parecida (10,3 contra 8,5 por generación).

**El reloj no importa, como se esperaba: lo que pesaba en el control era el largo** (LEC-019, ahora con la comparación
que cambia una sola cosa). A igual generación, la larga queda debajo del control por poco en las semillas 1, 2 y 4 (de
0,014 a 0,020) y muy arriba en la 3 y la 5 (+0,063 y +0,041), las dos que el control no aprendió.

**Lo que ve la selección** (Spearman entre la sensibilidad y el fitness dentro de cada generación; mediana del tramo):

| Gens | 1-30 | 16-30 | 31-60 | 61-90 | 91-120 | 121-150 |
|---|---|---|---|---|---|---|
| Larga | +0,112 | +0,132 | +0,214 | +0,295 | +0,307 | **+0,358** |
| Control (reloj lento) | +0,094 | +0,119 | +0,195 | +0,219 | +0,247 | +0,220 |
| Línea base larga | −0,022 | −0,017 | −0,008 | +0,005 | −0,031 | −0,006 |

En las 16-30, la larga da el +0,132 de las móviles: son las mismas generaciones. Sube en cada tramo y desde la 61 queda
arriba del control; en las 121-150, en 4 de 5 semillas, y empata en la 1 (+0,36 · +0,25 · +0,32 · +0,36 · +0,42, contra
+0,36 · +0,24 · +0,18 · +0,27 · +0,14). La línea base, en cero.

**La trayectoria** (cuándo pasa 0,02 para quedarse; entre paréntesis, los ticks acumulados hasta esa generación):

| Semilla | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Larga | 48 (61.331) | 18 (21.419) | 24 (29.174) | 37 (49.609) | 19 (23.824) |
| Control (reloj lento) | 14 (13.440) | 22 (21.474) | 95 (113.465) | 51 (55.554) | nunca |
| Línea base larga | nunca | nunca | nunca | nunca | nunca |

Por ventana (promedio de las 5 semillas: sensibilidad · manzanas · puerta por generación):

| Gens | 26-30 | 56-60 | 86-90 | 116-120 | 146-150 |
|---|---|---|---|---|---|
| Larga | +0,027 · 1,09 · 1,2 | +0,062 · 1,14 · 4,6 | +0,081 · 1,06 · 6,6 | +0,089 · 1,06 · 12,2 | +0,087 · 1,10 · 10,3 |
| Control (reloj lento) | +0,015 · 1,05 · 0,9 | +0,040 · 1,07 · 3,7 | +0,052 · 1,04 · 5,5 | +0,070 · 1,04 · 7,9 | +0,075 · 1,05 · 6,1 |
| Línea base larga | +0,001 · 0,31 · 0,3 | 0,000 · 0,30 · 0,0 | 0,000 · 0,31 · 0,1 | 0,000 · 0,34 · 0,0 | 0,000 · 0,38 · 0,0 |

- **Las 5 largas pasan 0,02 para quedarse,** de la generación 18 a la 48. En ticks, antes que el control en 3 semillas
  (la 3, la 4 y la 5), igual en la 2 y después en la 1: tampoco acá se distingue el reloj.
- **Por semilla, la larga y el control no se parecen.** Son corridas distintas desde la generación 5 (comparten las 4
  primeras): las semillas 3 y 5, que en el control tardan 95 generaciones o no aprenden, en la larga pasan en la 24 y en
  la 19; la 1, la más rápida del control, es la más lenta de la larga. Lo que tarda es la corrida, no la semilla.
- **Por número de generación, la larga va adelante** desde el principio, pero sus generaciones duran más (hasta la 30,
  de 36.356 a 39.855 ticks, contra ~30.600 del control). Sube hasta la 90 y ahí se aplana en ~+0,09, aunque la selección
  la ve cada vez más. Por qué se aplana no se midió.

**La puerta y el puzzle** (gens 1-150, sin criterio; agentes que llegan a cada paso, sumados):

| | Abren la puerta de madera (generaciones con alguno) | Desde la 90, generaciones con alguien que la abre | Agarran la llave dorada | Abren la puerta de hierro | Abren el cofre |
|---|---|---|---|---|---|
| Larga, semilla 1 | 318 (91) | 44 de 61 | 137 | 0 | 0 |
| Larga, semilla 2 | 1.294 (127) | 59 de 61 | 656 | 0 | 0 |
| Larga, semilla 3 | 601 (86) | 57 de 61 | 229 | 0 | 0 |
| Larga, semilla 4 | 1.474 (118) | 61 de 61 | 855 | 8 | **6** |
| Larga, semilla 5 | 286 (57) | 42 de 61 | 151 | 0 | 0 |
| Control, semillas 1 a 5 | 1.272 · 699 · 3 · 827 · 3 | 61 · 41 · 1 · 61 · 0 | 664 · 400 · 2 · 511 · 0 | 0 · 1 · 0 · 0 · 0 | 0 |
| Línea base larga, semillas 1 a 5 | 17 · 13 · 9 · 10 · 12 | 6 · 3 · 4 · 3 · 8 | 7 · 3 · 2 · 1 · 4 | 0 | 0 |

- **La semilla 4 abre el cofre:** un agente en la generación 67 y cinco en la 114 (la etapa 5 de `agentes_*.csv` da lo
  mismo). Es la primera vez que se abre en el modo autónomo, en lo registrado en este archivo.
- **Con la puerta de madera abierta en las 5 semillas, el cuello se corre a la puerta de hierro:** en las 5, 2.028
  agentes agarran la llave dorada y 8 abren la puerta de hierro.
- **Todo esto, con la llave roja dada al nacer** (el currículo hasta el final). Si la encuentran solos no se midió.

**Términos del fitness** (gens 146-150, promedio de las filas de agentes y de las semillas):

| | Comida | Acercarse | Supervivencia | Puzzle | Fitness | Edad (ticks) |
|---|---|---|---|---|---|---|
| Larga | 7,59 | 23,21 | 8,91 | 4,52 | 37,11 | 907 |
| Control (reloj lento) | 7,44 | 19,04 | 9,03 | 2,94 | 32,43 | 928 |
| Línea base larga | 2,26 | 0,46 | 8,87 | 0,02 | 20,19 | 904 |

**Lectura.**
1. **Con el reloj de siempre, 150 generaciones pasan los tres criterios en las 5 semillas:** aprenden la brújula
   (+0,087, 3,2 veces las móviles), comen como las móviles (101%) y pasan la puerta de madera (10,3 agentes por
   generación). Es la referencia nueva, y la primera condición que pasa el criterio del ítem 5, con la llave roja dada
   al nacer.
2. **El reloj no se distingue** (q = 1,15 a igual generación y 1,21 a igual costo), como se esperaba: lo que pesaba en
   el control era el largo. Ahora está atribuido (LEC-019).
3. **Lo que tarda es la corrida, no la semilla:** las semillas 3 y 5, que el control no aprendió, aprenden en la larga,
   y la 1 hace al revés. Con 5 corridas por condición, que una o dos se queden es esperable; la diferencia entre la larga
   y el control está casi toda en esas dos.
4. **La selección ve la brújula cada vez más** (+0,13 en las gens 16-30, +0,36 en las 121-150), pero la sensibilidad se
   aplana desde la 90 en ~+0,09.
5. **Con la llave dada, la puerta de madera deja de ser el cuello.** Las 5 semillas llegan a la llave dorada, y la 4, al
   cofre (la primera vez en el autónomo). El cuello pasa a la puerta de hierro.

**Qué sugiere** (lo decide Fer):
- **Medir lo que sigue con 150 generaciones y el reloj de siempre:** ~200.000 ticks por semilla, las 10 corridas en
  ~1 h 25 min. El reloj lento no hace falta. Prender algo por defecto (el largo, deslizar, las móviles) lo decide Fer.
- **El embudo después de la puerta**, sobre estos CSV, sin correr nada (ya tiene su ítem): ahora con 5 semillas que
  pasan la puerta y una que llega al cofre.
- **Las semillas 3 y 5:** su ítem queda casi respondido (lectura 3). Lo que queda, si interesa, es por qué una corrida
  se queda, con las del control.
- **Sin la llave dada:** con 150 generaciones, ¿encuentran la llave roja solos si el currículo se corta (en la 15 o en la
  30)? La brújula apunta a la llave hasta que la agarran. Es lo que falta para que el autónomo pase la puerta sin ayuda
  (en [mejoras futuras](../product/mejoras_futuras.md#aparecido-con-las-corridas-largas--2026-11-20)).

---

<a id="sin-la-llave-dada"></a>
## Sin la llave dada: la corrida larga con el currículo cortado en la 30 (2026-11-20)

**La pregunta** (sugerida por [corridas largas](#corridas-largas), "Qué sugiere"; el ítem de
[mejoras futuras](../product/mejoras_futuras.md#aparecido-con-las-corridas-largas--2026-11-20)): la condición de las
móviles a 150 generaciones pasa la brújula, la comida y la puerta de madera en 5 de 5 semillas, pero con la llave roja
dada al nacer en las 150. Con el currículo cortado, nacen sin la llave y la brújula apunta a ella hasta que la agarran:
¿la encuentran solos y pasan la puerta? Medición de una sesión; el único código, un argumento de `medir_puerta.py`.

**Diseño.** Cambia una sola cosa contra la larga (LEC-019): el currículo, hasta la 30 en lugar de hasta la 150. Con 30
(y no 15), las primeras 30 generaciones son las de la larga y las de las móviles publicadas, que también cortaban en la
30: lo único que cambia es desde la 31, donde nacen en la etapa 0. Con 15 cambiaría también el tramo 16-30.

**Cómo se mide la brújula sin la llave dada.** `medir_puerta.py` mide la sensibilidad (cuánto cambia el giro si el
sensor 9 marca el objetivo a +90° contra −90°: `sens_brujula / sens_ticks`) solo en la etapa 1. Con la llave dada son
los 60, desde que nacen hasta que abren la puerta. Sin la llave dada serían solo los que la encontraron: en una corrida
corta (semilla 3, la condición con `curriculo=2`), 2 y 3 de 60 en las gens 3 y 4, una muestra chica y elegida por haber
llegado. Además, la red ve la etapa (el sensor 8 es etapa / 5): la brújula hacia la llave (sensor 8 en 0) es otra zona de
entrada que hacia la puerta (0,2), y lo aprendido hacia la puerta no tiene por qué servir hacia la llave.
- **Argumento nuevo, `sens-etapa0`:** mide la misma sensibilidad también en la etapa 0, cuando la brújula apunta a la
  llave roja, en tres columnas propias de `agentes_*.csv` (`sens_ticks0`, `sens_brujula0`, `sens_comida0`). Las de la
  etapa 1 no cambian y, sin el argumento, los CSV son los de antes.
- **La medida del criterio, la sensibilidad antes de abrir la puerta:** por fila de agente,
  (`sens_brujula` + `sens_brujula0`) / (`sens_ticks` + `sens_ticks0`); promedio de las filas de la ventana. Mide a los
  60 de cada generación, como en la larga, y con la llave dada (la etapa 0 no existe) es la medida de siempre: contra la
  larga es la misma cuenta (LEC-016).
- **Se informan, sin criterio:** la de la etapa 0 sola (hacia la llave) y la de la etapa 1 sola (hacia la puerta, solo
  los que encontraron la llave).

**Las corridas** (semillas 1 a 5):
- **Sin la llave dada:** `medir_puerta.py . SALIDA S evolucion 150 acercarse deslizar fortalezas-moviles curriculo=30
  sens-etapa0 cruce=0.2 pesos=FITNESS_ACERCARSE:40,FITNESS_EXPLORATION:0,FITNESS_ANTI_CIRCLE:0`.
- **Su línea base:** `sin_evolucion 150 acercarse deslizar fortalezas-moviles curriculo=30 sens-etapa0`.
- **Comparación:** la larga (`results/medicion_corridas_largas_20261120/`; sus SHA-256, en
  [corridas largas](#corridas-largas)), que no se vuelve a correr.

**Qué se mide** (la misma cuenta en cada fila):
- **La llave roja:** `agentes_llave_roja` del CSV de `main.py`, promedio por generación. Desde la 31 cuenta solo a los
  que la agarraron (nadie nace con ella). Por 1.000 px: dividida por `distancia_prom` × 1.000, la cuenta de
  `experimento.py`, que separa encontrarla de caminar más.
- **La sensibilidad a la brújula:** la de antes de abrir la puerta (arriba).
- **Manzanas por agente** (`manzanas_prom`), **la puerta de madera** (`agentes_puerta_madera`, se cruza con `abrio`) y
  **lo que ve la selección** (dentro de cada generación con 10 agentes o más, el Spearman entre la sensibilidad y el
  fitness; mediana del tramo), como en [corridas largas](#corridas-largas).

**Criterio, fijado antes de correr** (ventana: gens 146-150; LEC-018):
1. **Encuentran la llave roja:** en 4 de 5 semillas, más agentes por generación con la llave roja que la línea base de la
   misma semilla. **Tamaño mínimo:** el promedio de las 5, al menos el doble que el de la línea base. Solo no dice si es
   por la brújula o por caminar más: con 30 generaciones, deslizando y sin aprender la brújula, la evolución ya la
   agarraba 3,4 veces más que el azar (282 contra 82 en las gens 16-30, [experimento C deslizando](#brujula-c-deslizando)).
   Eso lo dicen el 4 y la llave por 1.000 px.
2. **Pasan la puerta** (el criterio del ítem 5): en 4 de 5 semillas, al menos 1 agente por generación con la puerta de
   madera abierta, en promedio, y más que la línea base (un empate no cuenta).
3. **Sin dejar de comer:** manzanas por agente, promedio de las 5 semillas, al menos el 90% de las de la larga (1,099: al
   menos 0,989).
4. **Siguen la brújula:** en 4 de 5 semillas, la sensibilidad antes de abrir la puerta es ≥ 0,02 rad/tick y mayor que la
   de la línea base de la misma semilla. **Tamaño mínimo:** el promedio de las 5, al menos +0,040 (el que se le pidió a
   la larga: 1,5 veces el de las móviles).
- **Pasa sin la llave dada si cumple los cuatro.** El 2, solo, es el veredicto del ítem 5 sin la llave dada.
- **Lo esperado:** la llave y la brújula, probablemente: acercarse a la llave paga lo mismo que acercarse a la puerta
  (`FITNESS_ACERCARSE` por el avance en el paso). La puerta, sin decidir: la abren solo los que encontraron la llave, con
  el tiempo que les queda.
- **Se lee con:**
  - **la selección**, por tramo (1-30, 16-30, 31-60, 61-90, 91-120, 121-150), en la corrida sin la llave, la larga y la
    línea base; en las 1-30 tiene que dar lo de la larga, que son las mismas generaciones (+0,132 en las 16-30);
  - **la trayectoria:** cuándo pasa 0,02 para quedarse (la cuenta de [corridas largas](#corridas-largas)), en las 150
    generaciones y desde la 31 (la primera n desde la 35 con las seis ventanas dentro de las 31-150); y por ventana, en las
    26-30, 31-35 (la primera después del corte: cuánto de lo aprendido hacia la puerta sirve hacia la llave), 56-60,
    86-90, 116-120 y 146-150;
  - **contra la larga**, sin criterio: la sensibilidad, la comida y la puerta, con q = sin la llave / larga.
- **Se informan, sin criterio:** la sensibilidad en la etapa 0 y en la etapa 1 por separado; la llave roja por 1.000 px;
  la llave dorada, la puerta de hierro y el cofre; los términos del fitness; el costo.

**Controles.**
- **Sin el argumento, `medir_puerta.py` da lo mismo que antes. Hecho:** las tres corridas cortas de las sesiones
  anteriores (semilla 1 con la condición y `curriculo30`, 3 generaciones; semilla 2 sin evolución y sin flags, 2; la 1
  con `congelar=2`, 4) y una con la etapa 0 (semilla 3, la condición con `curriculo=2`, 4): los 12 CSV con el mismo
  SHA-256 desde 5b4ddae y con el código nuevo. Con `sens-etapa0`, esa y una sin evolución (semilla 2, `deslizar
  fortalezas-moviles curriculo=1`, 3 generaciones) dan los mismos `corrida_*.csv` y `geometria_*.csv`, y
  `agentes_*.csv` sin las tres columnas nuevas es el de sin el argumento, byte a byte. Las columnas de la etapa 0 dan 0
  mientras nacen con la llave; después del corte miden a los 60 (con la medida de antes, a 1, 2 o 3 de 60). El forward
  en lote y el giro, controlados también en la etapa 0: `inconsistencias=0` en las 7 corridas.
- **En la tanda:**
  - las primeras 30 generaciones son las publicadas: el `corrida_*.csv` cortado en la cabecera y 30 filas da el SHA-256
    publicado de las móviles, y el de la línea base, el de la publicada sin evolución (5 de 5 cada uno); en
    `agentes_*.csv` y `geometria_*.csv`, las gens 1-30 son las publicadas, salvo el `aporte` de la gen 30 y las columnas
    nuevas (que ahí dan 0);
  - `etapa_inicial` es 1 en las gens 1-30 y 0 en las 31-150, en las 10;
  - `agentes_llave_roja` es, en cada generación, los agentes con etapa ≥ 1 de `agentes_*.csv`, y
    `agentes_puerta_madera`, la suma de `abrio`;
  - desde la 31, cada fila de agente tiene ticks en la etapa 0;
  - ninguna generación pasa su límite;
  - los logs dicen `CURRICULO_HASTA_GENERACION=30` (10 de 10), y los pesos y `CROSSOVER_RATE=0.2` (las 5 con evolución);
  - las 10 corridas terminan con `MEDICION inconsistencias=0` (contadas, LEC-017).
- **El script de análisis** (`mediciones/analizar_sin_llave.py`, con las funciones de `analizar_largas.py`), probado
  antes de leer nada nuevo: con la larga en el lugar de la corrida nueva tiene que dar sus números (+0,0868 · 1,099 ·
  10,3; la selección, +0,358 en las 121-150; la trayectoria, 48, 18, 24, 37 y 19).

**Tiempo:** las 10 corridas a la vez, con `python -u`; ~1 h 30 min.

**Cómo se corrió.** Las 10 corridas en una tanda, en 1 h 25 min (de 20:53 a 22:18). La salida, en
`results/medicion_sin_llave_20261120/` (fuera del repo). Las tablas, con `mediciones/analizar_sin_llave.py`
(`python mediciones/analizar_sin_llave.py NUEVA LARGA PUBLICADA`, las tres carpetas), probado antes de leer nada nuevo:
con la larga en el lugar de la corrida nueva da sus números (+0,0868 · 1,099 · 10,3; la selección, +0,358 en las
121-150; la trayectoria, 48, 18, 24, 37 y 19) y 0 errores en sus controles. "En la puerta" se agregó al script después
de leer el criterio, para que esas cuentas se puedan regenerar.

**Controles, hechos.**
- **Las 10 corridas terminaron con `MEDICION inconsistencias=0`** (las 10 líneas contadas), con 9.000 filas de agentes
  cada una. Los logs dicen `CURRICULO_HASTA_GENERACION=30` (10 de 10), y los pesos y `CROSSOVER_RATE=0.2` (las 5 con
  evolución).
- **Las primeras 30 generaciones son las publicadas:** el `corrida_*.csv` cortado en la cabecera y 30 filas da el
  SHA-256 publicado, 5 de 5 con evolución (el de las móviles) y 5 de 5 en la línea base (el de la publicada sin
  evolución). En `agentes_*.csv` y `geometria_*.csv`, las gens 1-30 son las publicadas salvo el `aporte` de la gen 30 y
  las columnas nuevas (10 de 10); y en las 5 con evolución, `agentes_*.csv` de las gens 1-30 es el de la larga en las
  columnas comunes, con el `aporte` de la 30.
- **`etapa_inicial`** es 1 en las gens 1-30 y 0 en las 31-150; desde la 31, todas las filas de agentes tienen ticks en la
  etapa 0, y hasta la 30, ninguna. Ninguna generación pasa su límite. `agentes_llave_roja` es, en cada generación, los
  agentes con etapa ≥ 1 de `agentes_*.csv`, y `agentes_puerta_madera`, la suma de `abrio`. 0 diferencias en las 10.
- **El costo:** sin la llave, de 185.704 a 206.994 ticks por semilla (de 8 a 13 generaciones en el límite), como la
  larga (de 190.522 a 206.013); su línea base, de 205.798 a 222.242.

<details><summary>SHA-256 de las 10 corridas (se regeneran con medir_puerta.py ... curriculo=30 sens-etapa0 desde el commit de esta sesión)</summary>

| Semilla | Sin la llave, `corrida_*.csv` | Sin la llave, `agentes_*.csv` |
|---|---|---|
| 1 | `c3e4e8112192e47e6a0c39e4960f0d4737aac061f2440846654fe1f542ddd134` | `7be8cf6dcdcd3b88c3c32af77e06219e42333b750c4126865fea86de2f6d6ed5` |
| 2 | `09239ab7a2e5c5364366bf08a672294f45a8bf6dab67dc54f8379d53ae19a8fc` | `220af56763c035b8282c8673fd564c10493f1c5c8493513be5f775097b530010` |
| 3 | `34f9dff5b97689411cf1e0b1b92b9797cfbbac92788f5b790cb42171531d09e2` | `461ab7927aaef128a75db9f8ae977f96156878f89bd448173f7021752f3a80f7` |
| 4 | `367db4808c04afe382809444bd880857439301d71d12a3c3c4b8fc83a18cbf91` | `03993c6ca2392f26a0d5b0e616e25d56b37092af9b8355fba13b235bc64221b9` |
| 5 | `d24812bab5f43fb8a40ff8a1ce7e46ed362efd362dce7fba2b80a4b4b8587eb1` | `f05f7861175052e41fc4bbca5b558500712f9b4bd475a8f937057a77c251d0a7` |

| Semilla | Línea base sin la llave, `corrida_*.csv` | Línea base sin la llave, `agentes_*.csv` |
|---|---|---|
| 1 | `405989b5e0c752cec11dec1ce2ab445896f1516f63a445a8fd9a819b18a449e3` | `81db83593d989e8e11e3493e4a8c1fd111e4dac884b563d1066996076126016e` |
| 2 | `a14bd0ec3838cc2fb25e4383be63f53bae79cfcbe60cd490c118502db2ff041a` | `adbb9538c24897480f6b8d879d76b82c2f72dfd6f7aa3db6178326735fcc869f` |
| 3 | `30d6596638def9e1d2f4bf030762f914b33e57dfaae3322b6a30ff77e8d0ce47` | `4d66ae19a2b28265fc9f7c1b26f30c127bb78fcdaa47a8c8d28e44730ca6692b` |
| 4 | `15dda42ce09b5f6fd2ce6f000648ce0ca410797ba3bd0599de8a741c13f55c2c` | `6bd939380a941faf0a7c34b7ef47f8ebe2ecdb5bdf33e87a97fd842c8df72add` |
| 5 | `394c34ab70814931064668dca87179fb8dd9cdfc0f6dd76c22ba5c5458d5993f` | `9e0840e60ac10d9d1f71038efdf8e347849fa596c427eb61bd0407a7a111af39` |

</details>

**El criterio** (gens 146-150; sensibilidad antes de abrir la puerta en rad/tick · manzanas por agente · puerta de madera
por generación · llave roja por generación, y entre paréntesis por 1.000 px):

| Semilla | Sin la llave | Línea base sin la llave | Larga (la llave, dada) |
|---|---|---|---|
| 1 | **+0,1254** · 0,857 · 0 · 46,6 (43,5) | −0,0016 · 0,383 · 0 · 0,8 (2,4) | +0,0830 · 1,213 · 12,0 |
| 2 | **+0,1183** · 0,967 · 0,4 · 43,8 (35,5) | +0,0003 · 0,467 · 0 · 1,0 (3,1) | +0,0980 · 1,073 · 8,0 |
| 3 | **+0,0909** · 1,000 · 0,4 · 38,4 (29,0) | −0,0013 · 0,313 · 0 · 1,0 (3,3) | +0,1116 · 0,987 · 13,4 |
| 4 | **+0,1059** · 1,123 · 1,8 · 50,6 (29,2) | +0,0001 · 0,373 · 0 · 1,4 (4,4) | +0,0902 · 1,063 · 15,0 |
| 5 | **+0,1122** · 0,987 · 9,8 · 43,0 (37,3) | −0,0005 · 0,373 · 0 · 1,6 (4,7) | +0,0510 · 1,160 · 3,0 |
| **Promedio** | **+0,1105 · 0,987 · 2,5 · 44,5 (34,9)** | −0,0006 · 0,382 · 0 · 1,16 (3,6) | +0,0868 · 1,099 · 10,3 |

1. **Encuentran la llave roja: 5 de 5** (más que la línea base; pide 4). Promedio 44,5 por generación, 38 veces el de la
   línea base (1,16; pide el doble). Por 1.000 px, 9,8 veces (34,9 contra 3,6): no es caminar más. **Cumple.**
2. **Pasan la puerta: 2 de 5** (al menos 1 por generación y más que la línea base; pide 4): la semilla 5 con 9,8 y la 4
   con 1,8; la 2 y la 3, 0,4; la 1, 0. **No cumple.**
3. **Sin dejar de comer:** 0,9867 manzanas, el 89,8% de la larga (pide el 90%: 0,9894). **No cumple, por 0,003.**
4. **Siguen la brújula: 5 de 5** (≥ 0,02 y mayor que la línea base; pide 4). Promedio +0,1105 (pide +0,040), más que la
   larga (+0,0868). **Cumple.**

**No pasa sin la llave dada: cumple el 1 y el 4, no el 2 ni el 3.** El ítem 5 sin la llave dada (el 2), tampoco. El 3
queda 2 décimas de punto debajo del criterio fijado antes: no cumple, aunque la diferencia con la larga es chica (0,99
contra 1,10; arriba en 2 semillas y abajo en 3).

**Contra la larga, sin criterio** (gens 146-150; q = sin la llave / larga):

| | Sin la llave | Larga | q | Sin la llave, arriba / abajo |
|---|---|---|---|---|
| Sensibilidad | +0,1105 | +0,0868 | 1,27 | 4 / 1 |
| Manzanas | 0,987 | 1,099 | 0,90 | 2 / 3 |
| Puerta por generación | 2,5 | 10,3 | 0,24 | 1 / 4 |

**La brújula, por etapa** (gens 146-150; filas de agentes con ticks en cada etapa; la de la etapa 1 mide solo a los que
tienen la llave):

| | Hacia la llave (etapa 0) | Hacia la puerta (etapa 1) |
|---|---|---|
| Sin la llave | +0,110 (1.500 filas) | +0,120 (1.112 filas) |
| Línea base sin la llave | −0,001 (1.500) | +0,018 (29) |
| Larga | — | +0,087 (1.500) |

- **Siguen la brújula hacia los dos objetivos casi lo mismo,** en las 5 semillas (de +0,090 a +0,128 hacia la llave, de
  +0,111 a +0,129 hacia la puerta).
- **Lo aprendido hacia la puerta sirvió hacia la llave desde el corte:** en las gens 31-35, la primera ventana sin la
  llave, la sensibilidad hacia la llave es +0,033, la que tenían hacia la puerta en las 26-30 (+0,027), y encuentran la
  llave 10,8 por generación, 9 veces la línea base (1,2). El sensor 8 en otro valor no la rompió.
- **La de la etapa 1 sola tiene el sesgo que la medida del criterio evita:** en la línea base, los 29 que encontraron la
  llave dan +0,018, elegidos por haber llegado.

**Lo que ve la selección** (Spearman entre la sensibilidad y el fitness dentro de cada generación; mediana del tramo):

| Gens | 1-30 | 16-30 | 31-60 | 61-90 | 91-120 | 121-150 |
|---|---|---|---|---|---|---|
| Sin la llave | +0,112 | +0,132 | **+0,337** | +0,311 | +0,299 | +0,233 |
| Larga | +0,112 | +0,132 | +0,214 | +0,295 | +0,307 | +0,358 |
| Línea base sin la llave | −0,022 | −0,017 | −0,010 | +0,025 | −0,004 | −0,012 |

En las 1-30 da lo de la larga: son las mismas generaciones. Apenas se corta el currículo, la selección ve la brújula más
que en la larga (+0,337 contra +0,214 en las 31-60, en 4 de 5 semillas): encontrar la llave paga y la brújula lleva a
ella. Al final la ve menos (+0,233 contra +0,358), cuando 44 de 60 ya la encuentran. La línea base, en cero.

**La trayectoria** (cuándo pasa 0,02 para quedarse):

| Semilla | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Sin la llave | 34 | 18 | 24 | 45 | 19 |
| Larga | 48 | 18 | 24 | 37 | 19 |
| Línea base sin la llave | nunca | nunca | nunca | nunca | nunca |

Desde la 31 (la primera n posible es la 35): sin la llave, 35, 35, 35, 45 y 35; la larga, 48, 35, 35, 37 y 35. Las
semillas 2, 3 y 5 ya habían pasado antes del corte y siguen arriba sin la llave; la 1 se queda antes que en la larga y
la 4, después.

Por ventana (promedio de las 5 semillas: sensibilidad antes de abrir la puerta · manzanas · llave roja por generación ·
puerta por generación; "dada", los 60 nacen con la llave):

| Gens | 26-30 | 31-35 | 56-60 | 86-90 | 116-120 | 146-150 |
|---|---|---|---|---|---|---|
| Sin la llave | +0,027 · 1,09 · dada · 1,2 | +0,032 · 1,10 · 10,8 · 0,2 | +0,066 · 1,08 · 20,3 · 0,6 | +0,085 · 1,03 · 33,4 · 0,9 | +0,108 · 0,99 · 41,7 · 1,9 | +0,111 · 0,99 · 44,5 · 2,5 |
| Larga | +0,027 · 1,09 · dada · 1,2 | +0,034 · 1,08 · dada · 2,3 | +0,062 · 1,14 · dada · 4,6 | +0,081 · 1,06 · dada · 6,6 | +0,089 · 1,06 · dada · 12,2 | +0,087 · 1,10 · dada · 10,3 |
| Línea base sin la llave | +0,001 · 0,31 · dada · 0,3 | +0,001 · 0,37 · 1,2 · 0 | 0,000 · 0,33 · 0,6 · 0 | −0,001 · 0,33 · 0,8 · 0 | 0,000 · 0,32 · 1,0 · 0 | −0,001 · 0,38 · 1,2 · 0 |

- **La llave sube de a poco:** 10,8 por generación en la primera ventana, 44,5 en la última (el 74% de los agentes).
- **La sensibilidad no se aplana en la 90 como en la larga** (~+0,09): sigue hasta +0,108 y +0,111.
- **La comida baja a medida que aprenden la llave:** 1,10 en las 31-35, 0,99 desde la 116.
- **La puerta sube,** de 0,2 a 2,5 por generación, muy debajo de la larga.

**En la puerta** (sin criterio; gens 146-150, todas las semillas; los que tienen la llave):

| | Con la llave, por generación | Ticks en la etapa 1, de los de su generación | Llegan a 25 px de la puerta | De los que llegan: ticks de la generación después de llegar | A 25 px | Golpean ahí (ticks golpeando) | La abren |
|---|---|---|---|---|---|---|---|
| Sin la llave | 44,5 | 634 de 1.351 (47%) | 41% | 814 | 338 | 23% (3,4%) | 13% |
| Larga | 60 | 839 de 1.240 (68%) | 35% | 846 | 127 | 82% (37,5%) | 49% |

Por ventana, de los que llegan, la parte que golpea ahí (entre paréntesis, cuántos llegan por generación):

| Gens | 26-30 | 31-35 | 56-60 | 86-90 | 116-120 | 146-150 |
|---|---|---|---|---|---|---|
| Sin la llave | 41% (4,3) | 30% (1,1) | 30% (4,0) | 18% (8,1) | 20% (16,6) | 23% (18,4) |
| Larga | 41% (4,3) | 47% (7,9) | 59% (12,7) | 51% (20,7) | 73% (25,6) | 82% (20,8) |

En las 146-150, por semilla, golpean: sin la llave, 1%, 15%, 9%, 35% y 64%; la larga, 88%, 80%, 68%, 96% y 67%.
- **No les falta llegar ni tiempo:** los que tienen la llave llegan a la puerta más que en la larga (41% contra 35%),
  con casi el mismo tiempo por delante (814 ticks contra 846), y se quedan más al lado (338 ticks contra 127). **Lo que
  no hacen es golpear:** 23% contra 82%.
- **En la larga, golpear se aprende con la puerta:** de los que llegan, golpea el 41% en las 26-30 y el 82% en las
  146-150, con 8 a 26 que llegan por generación. Sin la llave, durante 60 generaciones llegan de 1 a 8, y la parte que
  golpea baja al 18-23%; en las 146-150 llegan casi tantos como en la larga (18,4 contra 20,8), y golpear no se recuperó.
  La semilla 5 es la excepción: golpea el 64% y abre 9,8 por generación, como el promedio de la larga (10,3).
- **Por qué baja, no se midió.** Una posibilidad, sin medir: golpear cuesta energía en todo el recorrido y paga solo al
  lado de la puerta (lo visto en el [laboratorio con menos cruce](#laboratorio-menos-cruce)), y sin la llave dada pasan
  más de la mitad de la vida en la etapa 0, donde no hay puerta que golpear (los que agarran la llave, el 53% de sus
  ticks; los otros, todos).

**El puzzle** (gens 31-150, sin criterio; agentes que llegan a cada paso, sumados; semillas 1 a 5):

| | Agarran la llave roja | Abren la puerta de madera | Desde la 90, generaciones con alguien que la abre | Agarran la llave dorada | Abren la puerta de hierro | Abren el cofre |
|---|---|---|---|---|---|---|
| Sin la llave | 3.808 · 3.291 · 3.340 · 3.807 · 4.143 | 69 · 169 · 57 · 12 · 429 | 14 · 23 · 8 · 3 · 53 de 61 | 23 · 84 · 39 · 4 · 201 | 0 | 0 |
| Larga | dada | 302 · 1.255 · 600 · 1.474 · 284 | 44 · 59 · 57 · 61 · 42 de 61 | 135 · 642 · 229 · 855 · 151 | 0 · 0 · 0 · 8 · 0 | 0 · 0 · 0 · 6 · 0 |
| Línea base sin la llave | 105 · 114 · 136 · 127 · 133 | 0 · 1 · 1 · 1 · 1 | 0 · 0 · 1 · 0 · 1 de 61 | 0 · 0 · 0 · 1 · 0 | 0 | 0 |

Sin la llave dada, las 5 semillas llegan a la llave dorada (351 agentes, contra 2.012 en la larga en las mismas
generaciones); nadie, a la puerta de hierro.

**Términos del fitness** (gens 146-150, promedio de las filas de agentes y de las semillas):

| | Comida | Acercarse | Supervivencia | Puzzle | Fitness | Edad (ticks) |
|---|---|---|---|---|---|---|
| Sin la llave | 7,06 | 48,09 | 9,72 | 8,30 | 67,32 | 1.008 |
| Larga | 7,59 | 23,21 | 8,91 | 4,52 | 37,11 | 907 |
| Línea base sin la llave | 2,30 | 0,97 | 8,88 | 0,19 | 20,87 | 905 |

Sin la llave dada, agarrar la llave es un paso dado: cuenta en la recompensa por acercarse y en el puzzle, y acercarse
pesa el doble que en la larga; la comida, un poco menos (7,06 contra 7,59).

**Lectura.**
1. **Sin la llave dada, encuentran la llave roja solos:** 44,5 de 60 por generación al final (el 74%), 38 veces la línea
   base y 9,8 veces por 1.000 px caminados. La brújula los lleva: la siguen hacia la llave (+0,110) casi tanto como
   hacia la puerta (+0,120), más que en la larga (+0,087), y lo aprendido hacia la puerta sirvió hacia la llave desde la
   primera ventana después del corte.
2. **No pasan la puerta: 2 de 5** (2,5 por generación, un cuarto de la larga). No es el camino ni el tiempo: los que
   tienen la llave llegan a la puerta más que en la larga, con el mismo tiempo por delante. **Es golpear:** de los que
   llegan golpea el 23%, contra el 82% de la larga. En la larga, golpear se aprendió en 120 generaciones con muchos
   llegando a la puerta; sin la llave llegaron pocos durante 60 generaciones y golpear bajó. La semilla 5, que golpea,
   abre como el promedio de la larga.
3. **La comida queda en el 89,8% de la larga,** 2 décimas debajo del criterio: no cumple. Baja a medida que aprenden la
   llave (1,10 en las 31-35, 0,99 desde la 116), con la recompensa por acercarse pesando el doble.
4. **La sensibilidad no se aplana en ~+0,09:** sin la llave dada sigue hasta +0,11. El techo de la larga no es del
   aprendiz.
5. **La selección ve la brújula más apenas se corta el currículo** (+0,337 contra +0,214 en las 31-60), y menos al
   final, cuando casi todos ya encuentran la llave.

**Qué sugiere** (lo decide Fer):
- **El cuello del autónomo sin ayuda es golpear en la puerta,** no la llave ni la brújula. Va a su ítem de
  [mejoras futuras](../product/mejoras_futuras.md) ("Golpear en la puerta, el cuello nuevo"), con este contraste: las
  mismas 30 primeras generaciones, y desde ahí la larga aprende a golpear (82%) y la corrida sin la llave no (23%). Medir
  si la red condiciona el golpe a la distancia al paso (sensor 11), en las dos, diría si es eso, antes de cambiar
  golpear.
- **Más generaciones sin la llave dada:** al final llegan a la puerta casi tantos como en la larga (18,4 contra 20,8 por
  generación) y la puerta sube (0,9, 1,9 y 2,5 por generación en las últimas tres ventanas). Si golpear sigue a la
  llegada como en la larga, con 300 generaciones podría pasar; si no, golpear quedó trabado. Unas 3 h las 10 corridas,
  sin código.
- **La comida:** sin la llave dada, acercarse pesa el doble y la comida baja. Si importa, es de los pesos
  (`FITNESS_ACERCARSE` = 40, fijado con la llave dada).

---

<a id="sens-golpe"></a>
## Golpear en la puerta: ¿la red condiciona el golpe a la distancia al paso? (2026-11-21)

**La pregunta** (sugerida por [sin la llave dada](#sin-la-llave-dada), "Qué sugiere"; el ítem "Golpear en la puerta, el
cuello nuevo" de [mejoras futuras](../product/mejoras_futuras.md)): sin la llave dada, de los que tienen la llave llega a
la puerta el 41% (35% en la larga), con el mismo tiempo por delante, pero golpea ahí el 23% de los que llegan, contra el
82% de la larga. Las 30 primeras generaciones son las mismas en las dos corridas; desde ahí la larga aprende a golpear
(del 41% al 82%) y la corrida sin la llave baja (18-23%). Dos explicaciones:
- **(a) el golpe condicionado:** la red de la larga aprende "golpear cuando estoy cerca del paso" (el sensor 11) y la de
  sin la llave no: a la selección no le llega la señal.
- **(b) el golpe en general:** las dos condicionan el golpe a la distancia igual, y la de sin la llave golpea menos en
  todos lados: golpear cuesta energía siempre (`HIT_ENERGY_COST`), y sin la llave pasan más de la mitad de la vida en la
  etapa 0, donde no hay puerta.

Medición de una sesión; el único código, un argumento de `medir_puerta.py`.

**Diseño.** Las dos corridas publicadas, otra vez, con el argumento nuevo. La medición no consume azar: son las mismas
corridas, byte a byte (el control). No cambia nada contra ellas; lo que se agrega es qué hace la red con el sensor 11.

**Cómo se mide: `sens-golpe`.** En los mismos ticks que la sensibilidad a la brújula (la etapa 1, con la puerta en el
mapa; con `sens-etapa0`, también la etapa 0) y con la percepción que vio el agente, la salida `hit` de la red con el
sensor 11 (la distancia al próximo paso, mín(distancia / 150, 1), según `perceive()`) en **pegado** (25 px, el
`RADIO_GOLPE` del golpe: 0,167) y en **lejos** (1,0: a la visión o más). Cuatro columnas aparte en `agentes_*.csv`
(`zgolpe_pegado`, `zgolpe_lejos`, `golpea_pegado`, `golpea_lejos`; con `sens-etapa0`, cuatro más con un 0 al final).
- **En z, la salida antes del tanh,** no en la salida ni en la decisión. Golpea si tanh(z) > 0,5, o sea si z > atanh(0,5)
  = 0,549: z es la distancia al umbral. Si la de sin la llave golpeara menos en general (z más bajo parejo), en z pegado y
  lejos bajan igual y su diferencia queda. Con el tanh, que se aplana abajo, o con la decisión, que lejos del umbral queda
  en 0, la diferencia se achicaría también, y la explicación (b) se leería como (a). En z se separan: **z pegado = la
  sensibilidad + z lejos**, por fila y en el promedio.
- **La decisión, también** (`golpea_*`, los ticks en que golpearía): es lo que hace el agente, y es la premisa (abajo).
- **También en la etapa 0,** en la corrida sin la llave: dice si la red golpea distinto hacia la llave (el sensor 8 en 0)
  que hacia la puerta (en 0,2). Si golpea igual de poco en las dos, lo que la selección baja en la etapa 0, donde golpear
  no paga, baja también en la etapa 1: el mecanismo de (b). Ahí el sensor 11 es la distancia a la llave. Sin criterio.
- **Un forward aparte** del de la brújula: las demás columnas no cambian.

**Las medidas** (por fila de agente con ticks en la etapa 1, divididas por `sens_ticks`; promedio de las filas de la
ventana, la cuenta de la sensibilidad a la brújula):
- **S, el golpe condicionado:** (`zgolpe_pegado` − `zgolpe_lejos`) / `sens_ticks`. Positivo: cerca del paso, más ganas
  de golpear.
- **G, el golpe en general:** `zgolpe_lejos` / `sens_ticks`, el z lejos del paso.
- **Z pegado = S + G:** las ganas de golpear pegado a la puerta.
- **P pegado y P lejos:** `golpea_pegado` / `sens_ticks` y `golpea_lejos` / `sens_ticks`, la parte de los ticks en que
  golpearía.

**Las corridas** (semillas 1 a 5, las 10 a la vez):
- **La larga:** `medir_puerta.py . SALIDA S evolucion 150 acercarse deslizar fortalezas-moviles curriculo=150 sens-golpe
  cruce=0.2 pesos=FITNESS_ACERCARSE:40,FITNESS_EXPLORATION:0,FITNESS_ANTI_CIRCLE:0`.
- **Sin la llave:** la misma con `curriculo=30 sens-etapa0 sens-golpe`.
- **Sin línea base nueva.** La pregunta es el contraste entre las dos corridas con evolución, no contra el azar, y su
  control está adentro: en las gens 1-30 son las mismas redes con las mismas percepciones, así que en las 26-30 las dos
  dan lo mismo (la diferencia, 0). Las redes al azar salen de la gen 1 de cada corrida, que es la población inicial (la
  misma de su línea base: la evolución actúa desde la 2): S y G de referencia sin otra tanda. Con pesos al azar
  simétricos, S esperado es 0.

**Criterio, fijado antes de correr** (ventana: gens 146-150; L, la larga, y N, sin la llave; por semilla, ΔS = S_L − S_N,
ΔG = G_L − G_N y ΔZ = ΔS + ΔG; LEC-018):

0. **La premisa, que la red reproduzca la diferencia en la puerta:** P pegado de la larga mayor que el de sin la llave
   en 4 de 5 semillas, y el promedio de las 5, al menos el doble. Si no se cumple, la diferencia en la puerta no está en
   cómo responde la red al sensor 11 con lo que ve: ninguna de las dos explicaciones, y se lee con "En la puerta".
1. **El golpe condicionado pesa:** ΔS > 0 en 4 de 5 semillas, y el promedio de ΔS es al menos un tercio del de ΔZ.
2. **El golpe en general pesa:** ΔG > 0 en 4 de 5 semillas, y el promedio de ΔG es al menos un tercio del de ΔZ.

- **El veredicto,** con la premisa y el promedio de ΔZ > 0: solo el 1, **es el golpe condicionado** (a); solo el 2,
  **es el golpe en general** (b); los dos, **son las dos**; ninguno, **sin decidir**. Como ΔS + ΔG = ΔZ, al menos uno
  lleva la mitad: el tercio es el tamaño mínimo, y el 4 de 5, la consistencia entre semillas.
- **Lo esperado,** sin decidir: en el [laboratorio con menos cruce](#laboratorio-menos-cruce), la evolución bajó el golpe
  en todo el recorrido (15% de los ticks, contra 35% sin evolución), y eso es (b); (a) es "a la selección no le llega la
  señal".
- **Se lee con:**
  - **las ventanas:** S, G, P pegado y P lejos en las gens 26-30, 31-35, 56-60, 86-90, 116-120 y 146-150, en las dos:
    si la larga aprende a condicionar (S sube desde las 26-30) o la de sin la llave lo pierde, y si G baja en una y no en
    la otra;
  - **"En la puerta"** de [sin la llave dada](#sin-la-llave-dada), la medida independiente: lo que hacen los que llegan,
    en los ticks a menos de 25 px, sin contrafáctico;
  - **la gen 1,** redes al azar: S y G de referencia;
  - **por semilla,** con la semilla 5 sin la llave, que golpea (el 64% de los que llegan) y abre como la larga.
- **Se informan, sin criterio:** la etapa 0 de la corrida sin la llave (S, G y P lejos hacia la llave) contra su etapa
  1, y P pegado − P lejos (el golpe condicionado en decisiones).
- **Un sesgo conocido:** sin la llave, la etapa 1 la tienen solo los que encontraron la llave (1.112 de las 1.500 filas en
  las gens 146-150); en la larga, los 60. En las 26-30, los 60 en las dos.

**Controles.**
- **Sin el argumento, `medir_puerta.py` da lo mismo que antes. Hecho:** tres corridas cortas (semilla 1 con la condición
  de la larga, 3 generaciones; semilla 2 sin evolución con `acercarse deslizar fortalezas-moviles curriculo=1`, 3; semilla
  3 con la condición, `curriculo=2 sens-etapa0`, 4): los 9 CSV con el mismo SHA-256 desde 3306553 y con el código nuevo.
  Con `sens-golpe`, las tres dan los mismos `corrida_*.csv` y `geometria_*.csv`, y `agentes_*.csv` sin las columnas
  nuevas es el de sin el argumento, byte a byte. Las de la etapa 0 están solo con `sens-etapa0`, y dan 0 mientras nacen
  con la llave.
- **Dos controles nuevos adentro de la medición,** que suman en `MEDICION inconsistencias`: en cada tick medido, el sensor
  11 es la distancia al próximo paso calculada aparte (/ 150, con tope 1); y lejos de verdad (el sensor 11 en 1,0), la
  fila "lejos" es la percepción sin tocar, así que su decisión tiene que ser el golpe que tomó el agente. Probados con el
  código roto a propósito: con la salida `eat` en lugar de `hit`, 24.630 inconsistencias en una generación; con el sensor
  10 en lugar del 11, 50.719. Con el código bien, 0 en las 6 corridas cortas.
- **En la tanda:**
  - cada `corrida_*.csv` da el SHA-256 publicado (la larga, en [corridas largas](#corridas-largas); sin la llave, en
    [sin la llave dada](#sin-la-llave-dada)), y `agentes_*.csv` sin las columnas nuevas, también (10 de 10);
  - en las gens 1-30, las columnas nuevas de la etapa 1 son iguales en las dos corridas de cada semilla, y las de la
    etapa 0, 0;
  - las 10 corridas terminan con `MEDICION inconsistencias=0` (contadas, LEC-017).
- **El script de análisis** (`mediciones/analizar_golpe.py`), probado antes de leer nada nuevo: con las carpetas
  publicadas tiene que dar "En la puerta" (llegan el 41% y el 35%; golpean el 23% y el 82%; la tabla por ventana).

**Tiempo:** las 10 corridas a la vez, con `python -u`; ~1 h 30 min (un forward más por tick medido).

**Cómo se corrió.** Las 10 corridas en una tanda, en 1 h 43 min (de 17:11 a 18:54). La salida, en
`results/medicion_golpe_20261121/` (fuera del repo). Las tablas, con `mediciones/analizar_golpe.py` (`python
mediciones/analizar_golpe.py NUEVA NUEVA LARGA SIN_LLAVE`: las dos corridas, en la carpeta nueva, y las dos publicadas,
para los controles), probado antes de leer nada nuevo: con las carpetas publicadas da "En la puerta" igual (llegan el 41%
y el 35%; golpean el 23% y el 82%; las tablas por ventana y por semilla) y 0 errores en los controles. La parte del golpe,
probada con las corridas cortas: da lo calculado a mano desde las columnas.

**Controles, hechos.**
- **Las 10 corridas terminaron con `MEDICION inconsistencias=0`** (las 10 líneas contadas), con 9.000 filas de agentes
  cada una; ahí suman los dos controles nuevos (el sensor 11 y la decisión lejos), en cada tick medido. Los logs dicen
  `CURRICULO_HASTA_GENERACION=150` (5) y `=30` (5), y los pesos y `CROSSOVER_RATE=0.2` (10 de 10).
- **Son las corridas publicadas:** cada `corrida_*.csv` da el SHA-256 publicado, y `agentes_*.csv` sin las columnas
  nuevas, también (10 de 10).
- **En las gens 1-30,** las columnas nuevas de la etapa 1 son iguales en las dos corridas de cada semilla (5 de 5), las de
  la etapa 0 dan 0, y ninguna fila sin ticks medidos tiene valor.

<details><summary>SHA-256 de los agentes_*.csv con las columnas nuevas (los corrida_*.csv son los publicados; se regeneran con medir_puerta.py ... sens-golpe desde el commit de esta sesión)</summary>

| Semilla | La larga (`curriculo=150 sens-golpe`) | Sin la llave (`curriculo=30 sens-etapa0 sens-golpe`) |
|---|---|---|
| 1 | `9e68f458dd335d46a98887c809a572035db7b9058b33aec12d17a61a36b1c53a` | `dbd97117383c3c9824aabd9ea2e87def6ae10a1b16f1fe63f85e1f48715ee36d` |
| 2 | `826403925db3370a0bdd6f93f580632a0a8aa4659779bd9c569b22cdd76b3c7a` | `6c02842686ae5bd307713e6dfd53be7584c2c0128429b5cb104883ca18664211` |
| 3 | `95252db2358cbb002364fbf1bc0b8e59625f71b4d2cb58f4b00df09a517ed95e` | `283161530bb29ebf8d53bcc4e33dbb7b36d18eba81b227511548ed5f20f464e3` |
| 4 | `153efd9d35d03fa769d8d383b0c42b53cb092856e9970e01bd4ab1de9621afb6` | `2229083c6b0a8f93e4cf0956a10d075224682f94ed767d90e201afffb656f6ad` |
| 5 | `d2f91c1480c6aec31f53f4420b0afcfeaa6f3d9003e42fcc8b23be148a030f59` | `e606b46352e9ddc842b15d7db6cde66f6d086be0464e6ec56aab5278d84d0219` |

</details>

**El criterio** (gens 146-150, etapa 1; S y G en z, donde el umbral es 0,549; P pegado y P lejos, la parte de los ticks;
filas medidas: 300 por semilla en la larga, 1.112 en total sin la llave):

| Semilla | Larga: S · G · P pegado · P lejos | Sin la llave: S · G · P pegado · P lejos | ΔS · ΔG · ΔZ |
|---|---|---|---|
| 1 | +0,473 · +0,088 · 0,517 · 0,299 | −0,365 · −0,914 · 0,006 · 0,050 | +0,838 · +1,002 · +1,840 |
| 2 | +0,615 · +0,327 · 0,599 · 0,413 | +0,526 · −1,455 · 0,072 · 0,011 | +0,090 · +1,782 · +1,872 |
| 3 | −0,322 · +0,722 · 0,435 · 0,576 | −0,426 · −0,568 · 0,031 · 0,036 | +0,104 · +1,290 · +1,393 |
| 4 | +2,306 · −0,416 · 0,828 · 0,208 | +0,259 · −2,943 · 0,028 · 0,001 | +2,046 · +2,528 · +4,574 |
| 5 | +1,652 · −1,111 · 0,496 · 0,059 | +0,452 · −0,224 · 0,450 · 0,176 | +1,200 · −0,887 · +0,312 |
| **Promedio** | **+0,945 · −0,078 · 0,575 · 0,311** | **+0,089 · −1,221 · 0,117 · 0,055** | **+0,855 · +1,143 · +1,998** |

0. **La premisa: 5 de 5** (P pegado de la larga mayor que el de sin la llave; pide 4), 4,9 veces (0,575 contra 0,117;
   pide el doble). **Cumple:** con el sensor 11 en pegado, la red reproduce la diferencia en la puerta.
1. **El golpe condicionado pesa: ΔS > 0 en 5 de 5** (pide 4), y lleva el 43% de ΔZ (pide un tercio). **Cumple.**
2. **El golpe en general pesa: ΔG > 0 en 4 de 5** (pide 4; la semilla 5, al revés), y lleva el 57%. **Cumple.**

**Veredicto: son las dos.** Pegada a la puerta, la red de la larga está 2,0 más arriba en z que la de sin la llave
(+0,867 contra −1,132): 0,86 porque condiciona más el golpe a la distancia al paso, y 1,14 porque golpea más en general.

**Por semilla no es parejo.** En la 2 y la 3 es casi todo el golpe en general: ΔS es 0,09 y 0,10, porque las dos
corridas condicionan lo mismo (la 2, con S ~+0,5 desde antes del corte; la 3, al revés, con S negativo en las dos). En la
1 y la 4 son las dos cosas. En la 5 es el condicionado: sin la llave, la semilla 5 golpea más en general que su larga.
ΔS es positivo en las 5, pero chico en dos; ΔG, donde está, es grande (de +1,0 a +2,5).

**Por ventana** (promedio de las 5 semillas: S · G · P pegado · P lejos; y, de "En la puerta", de los que llegan, la parte
que golpea ahí):

| Gens | 26-30 | 31-35 | 56-60 | 86-90 | 116-120 | 146-150 |
|---|---|---|---|---|---|---|
| Larga | −0,045 · −0,075 · 0,301 · 0,305 | +0,093 · −0,096 · 0,346 · 0,310 | +0,202 · −0,118 · 0,347 · 0,227 | +0,168 · −0,464 · 0,269 · 0,183 | +0,352 · −0,294 · 0,337 · 0,251 | +0,945 · −0,078 · 0,575 · 0,311 |
| Sin la llave | −0,045 · −0,075 · 0,301 · 0,305 | +0,073 · −0,183 · 0,351 · 0,323 | +0,123 · −0,690 · 0,281 · 0,223 | +0,082 · −0,894 · 0,159 · 0,141 | +0,224 · −1,285 · 0,131 · 0,063 | +0,089 · −1,221 · 0,117 · 0,055 |
| Golpean, larga | 41% | 47% | 59% | 51% | 73% | 82% |
| Golpean, sin la llave | 41% | 30% | 30% | 18% | 20% | 23% |

- **El control:** en las 26-30, las dos dan lo mismo (las mismas redes con las mismas percepciones).
- **La larga aprende a condicionar el golpe, y tarde:** S sube de −0,05 a +0,95, casi todo en la última ventana (+0,35 en
  las 116-120), con las semillas 4, 5 y 1. G queda donde estaba (−0,08 al principio y al final; baja hasta −0,46 en las
  86-90 y vuelve).
- **Sin la llave, el golpe en general cae desde el corte:** G pasa de −0,08 a −0,69 en las 56-60, mientras llegaban a la
  puerta de 1 a 4 por generación, y a −1,22 al final; P lejos, del 31% al 6%. S apenas sube (+0,09).
- **La gen 1, redes al azar** (la población inicial, la misma en las dos): S +0,058 · G −0,031 · P pegado 0,370 · P lejos
  0,366; S, de −0,12 a +0,13 por semilla. Sin la llave, S al final es del tamaño del azar; en la larga, muy por encima.

**La etapa 0, sin la llave** (sin criterio; S · G · P pegado · P lejos; hacia la llave, los 60 de cada generación; hacia
la puerta, los que tienen la llave):

| Gens | 31-35 | 56-60 | 86-90 | 116-120 | 146-150 |
|---|---|---|---|---|---|
| Etapa 0, hacia la llave | +0,059 · −0,114 · 0,322 · 0,278 | +0,119 · −0,385 · 0,328 · 0,289 | +0,129 · −0,522 · 0,265 · 0,228 | +0,284 · −0,977 · 0,225 · 0,121 | +0,188 · −0,864 · 0,159 · 0,088 |
| Etapa 1, hacia la puerta | +0,073 · −0,183 · 0,351 · 0,323 | +0,123 · −0,690 · 0,281 · 0,223 | +0,082 · −0,894 · 0,159 · 0,141 | +0,224 · −1,285 · 0,131 · 0,063 | +0,089 · −1,221 · 0,117 · 0,055 |

- **La red no golpea más hacia la puerta que hacia la llave:** el golpe en general baja en las dos etapas a la vez, y en
  la etapa 1, más. Por semilla, en las 146-150, G es casi el mismo en las dos etapas en la 2, la 3 y la 5 (−1,39 y −1,46;
  −0,56 y −0,57; −0,19 y −0,22) y más bajo en la etapa 1 en la 1 y la 4 (−0,53 y −0,91; −1,65 y −2,94).
- Eso es lo que pide el mecanismo de (b): lo que se baja donde golpear no paga (la etapa 0) baja también donde paga.
  Que la causa sea el costo en la etapa 0 no está medido (habría que cambiar el costo), y que la etapa 1 quede más abajo
  que la 0, el mecanismo solo no lo explica (además, la etapa 1 es la de los que encontraron la llave).
- **S hacia la llave es chico (+0,19), como hacia la puerta:** tampoco ahí el golpe depende mucho de la distancia.

**El golpe condicionado en decisiones** (P pegado − P lejos, gens 146-150): la larga, +0,264 (de −0,141 a +0,619 por
semilla; la 3, al revés); sin la llave, +0,063 (de −0,044 a +0,274; la 5, la más alta). La larga golpearía en el 58% de
los ticks si estuviera pegada a la puerta, y en el 31% lejos: condiciona, pero golpea mucho también lejos.

**Con "En la puerta"** (la medida independiente, ya publicada): P pegado ordena las semillas parecido a lo que hacen los
que llegan (Spearman 0,8 en la larga, 0,7 sin la llave). En la larga, la 4 tiene el P pegado más alto (0,83) y es la que
más golpea (96%); la 3 y la 5, los más bajos (0,44 y 0,50) y las que menos (68% y 67%). Sin la llave, la 5 es la única
con P pegado alto (0,45, como la larga), la que golpea (64%) y la que abre (9,8 por generación); también es la de golpe
en general más alto (G −0,22). La 4 golpea el 35% con P pegado 0,03: ahí no coincide.

**Lectura.**
1. **Son las dos explicaciones, y la del golpe en general pesa algo más.** Pegada a la puerta, la red de la larga está
   2,0 más arriba en z que la de sin la llave, en las 5 semillas (y golpearía en 4,9 veces más ticks): 1,14 (el 57%)
   porque golpea más en todos lados y 0,86 (el 43%) porque condiciona el golpe a la distancia al paso. Por semilla, la 2
   y la 3 son casi todo golpe en general; la 1 y la 4, las dos cosas; la 5, el condicionado.
2. **Sin la llave, el golpe en general cae desde el corte** (G de −0,08 a −1,22; golpearía lejos en el 6% de los ticks,
   contra el 31% de la larga), en las generaciones en que pocos llegaban a la puerta. En la larga no cae. Es lo que se
   esperaba del costo: golpear cuesta siempre y paga solo en la puerta, y sin la llave la puerta llega tarde y a pocos.
3. **La larga aprende a golpear cerca del paso, y tarde:** S sube de −0,05 a +0,95, sobre todo en las últimas 30
   generaciones, cuando llegan de 20 a 26 por generación. Sin la llave no lo aprende (+0,09, del tamaño del azar). La
   señal aparece donde muchos llegan a la puerta; la selección del golpe no se midió.
4. **La red no separa las etapas para golpear:** sin la llave, el golpe en general baja junto en la etapa 0 y en la 1 (en
   la 1, más). Lo que se baja donde golpear no paga, baja también donde paga.
5. **La semilla 5 sin la llave lo muestra al revés:** es la única que conservó el golpe en general (G −0,22, más arriba
   que su larga), y la única que golpea en la puerta y la abre como la larga.

**Qué sugiere** (lo decide Fer):
- **El costo de golpear, con una sola cosa cambiada** (LEC-019): sin la llave con `HIT_ENERGY_COST` en 0
  (`pesos=FITNESS_ACERCARSE:40,FITNESS_EXPLORATION:0,FITNESS_ANTI_CIRCLE:0,HIT_ENERGY_COST:0`, el argumento que ya existe:
  sin código), contra sin la llave, que ya está corrida. Si el golpe en general no cae y la puerta sube, la parte (b) es
  el costo. Es un diagnóstico, no un arreglo: sin costo, golpear en todos lados es gratis. 5 corridas, ~1 h 30 min. Va a
  [mejoras futuras](../product/mejoras_futuras.md#aparecido-al-medir-el-golpe--2026-11-21): cambiar golpear quedó fuera
  de esta medición.
- **La parte (a):** la larga aprende a condicionar el golpe en ~120 generaciones, con muchos llegando a la puerta. Sin la
  llave, al final llegan casi tantos (18,4 contra 20,8 por generación) y G dejó de caer (−1,29 y −1,22 en las dos últimas
  ventanas): las 300 generaciones (su ítem ya está) dirían si S sube como en la larga. Con `sens-golpe`, se leen S y G por
  ventana.

---

<a id="costo-golpe"></a>
## El costo de golpear, sin la llave dada: la corrida con `HIT_ENERGY_COST` en 0 (2026-11-21)

**La pregunta** (sugerida por [golpear en la puerta](#sens-golpe), "Qué sugiere"; el ítem "El costo de golpear, sin la
llave dada" de [mejoras futuras](../product/mejoras_futuras.md#aparecido-al-medir-el-golpe--2026-11-21)): sin la llave
dada, el golpe en general (G, el z de la salida `hit` lejos del paso) cae desde el corte, de −0,08 en las gens 26-30 a
−1,22 en las 146-150, y lleva el 57% de la diferencia con la larga pegada a la puerta; el 43% es el golpe condicionado a
la distancia (S). ¿Esa caída es el costo? Golpear cuesta `HIT_ENERGY_COST` (0,05 de energía por tick, golpee algo o no)
y paga solo donde hay algo que golpear (la puerta, el cofre y, con el hacha, los árboles); sin la llave pasan más de la
mitad de la vida en la etapa 0, sin puerta. Si sin costo G no cae y la puerta sube, esa parte es el costo. **Es un
diagnóstico, no un arreglo:** sin costo, golpear en todos lados es gratis. Medición de una sesión; sin cambios en la
simulación.

**Diseño.** Cambia una sola cosa contra sin la llave (LEC-019): `HIT_ENERGY_COST` en 0, con el argumento `pesos=` que ya
existe.
- **La corrida es otra desde la gen 1:** la energía es una entrada de la red (el sensor 1) y golpear la gastaba desde el
  principio. A diferencia de [golpear en la puerta](#sens-golpe), las gens 1-30 no son las publicadas. Por eso G y S se
  miden **desde el corte**: el cambio de la ventana 26-30 (la última con la llave dada) a la 146-150, en cada corrida
  contra su propio corte.
- **Sin la larga con costo 0, por tres razones.** (1) La pregunta es si la caída de G sin la llave, desde el corte, es el
  costo: se responde contra sin la llave, cambiando una cosa. (2) Las gens 1-30 de la corrida nueva son las de una larga
  con costo 0 (el currículo cortado actúa desde la 31; [sin la llave dada](#sin-la-llave-dada) lo controló byte a byte):
  la ventana 26-30 dice qué hace el costo 0 con la llave dada, sin otra tanda. (3) La larga con costo 0 desde la 31
  respondería otra pregunta, si el costo frena también a la larga (con costo, su G no cayó: −0,08 al principio y al
  final), útil para diseñar un cambio de golpear, que queda fuera de esta medición. Que sin costo G suba solo, porque nada
  lo empuja para abajo, tampoco la pide: que no caiga es lo que predice la explicación del costo, y por eso G no decide.
- **Sin línea base nueva:** la pregunta no es aprendizaje contra azar, sino costo contra sin costo, entre dos corridas con
  evolución.
- **Sin la llave es la publicada,** en `results/medicion_golpe_20261121/` (con las columnas de `sens-golpe`), y no se corre
  otra vez: antes de usarla, sus 10 CSV dan el SHA-256 publicado (los `corrida_*.csv`, los de
  [sin la llave dada](#sin-la-llave-dada); los `agentes_*.csv`, los de [golpear en la puerta](#sens-golpe)).

**La corrida** (semillas 1 a 5, las 5 a la vez, con `python -u`): `medir_puerta.py . SALIDA S evolucion 150 acercarse
deslizar fortalezas-moviles curriculo=30 sens-etapa0 sens-golpe cruce=0.2
pesos=FITNESS_ACERCARSE:40,FITNESS_EXPLORATION:0,FITNESS_ANTI_CIRCLE:0,HIT_ENERGY_COST:0`. Es la de sin la llave con
`HIT_ENERGY_COST:0` al final de los pesos.

**Que el costo sea 0 de verdad** (LEC-010):
- **El código lo lee:** `HIT_ENERGY_COST` se lee en un solo lugar (`advanced_agent.py:449`), en cada tick y desde la
  clase; `main.py` no lo pisa, y `pesos=` lo fija antes de `main.main()`.
- **El log** dice `PESOS {..., 'HIT_ENERGY_COST': 0.0}`.
- **En la corrida, `ENERGIA_GOLPE`** (nuevo en `medir_puerta.py`; no cambia ningún CSV): en cada tick en que nada más
  mueve la energía (no comió, no tomó una poción, no está en el agua), lo que el tick le restó al agente además del
  consumo. Golpeando tiene que ser `HIT_ENERGY_COST` y sin golpear, 0; si no, suma en `MEDICION inconsistencias`. Mide lo
  que se cobró, no lo que dice `config.py`. **Probado:** sin `HIT_ENERGY_COST:0`, las tres corridas cortas de siempre
  (semilla 1 con la condición de la larga, 3 generaciones; semilla 2 sin evolución con `acercarse deslizar
  fortalezas-moviles curriculo=1`, 3; semilla 3 con la condición, `curriculo=2 sens-etapa0 sens-golpe`, 4) dan los 9 CSV
  con el mismo SHA-256 que con el `medir_puerta.py` de fe35f8e, y `ENERGIA_GOLPE` da 0,050000 por tick golpeando y 0 sin
  golpear, con 0 inconsistencias. Con `HIT_ENERGY_COST:0` (la semilla 3), 0,000000 en 51.469 ticks golpeando y 0
  inconsistencias. Con el código roto a propósito (cobra 0,05 diga lo que diga `config.py`), 33.376 inconsistencias: una
  por tick golpeando.

**Las medidas** (las de [golpear en la puerta](#sens-golpe), con la misma cuenta; N es sin la llave y N0, sin la llave sin
costo):
- **La puerta:** `agentes_puerta_madera` del CSV de `main.py`, promedio por generación (se cruza con `abrio`).
- **G y S desde el corte:** por semilla, ΔG = G(146-150) − G(26-30) y ΔS = S(146-150) − S(26-30), en la etapa 1. En N, ΔG
  es −1,146 en promedio (cae en 4 semillas; en la 5 sube) y ΔS, +0,134. En la larga, ΔG −0,003 y ΔS +0,990 (la larga y N
  comparten la ventana 26-30).

**Criterio, fijado antes de correr** (ventana: gens 146-150; por semilla, N0 contra N de la misma semilla; LEC-018):
1. **La puerta sube (lo que decide):** en 4 de 5 semillas, N0 con al menos 1 agente por generación con la puerta de
   madera abierta, en promedio (el umbral del ítem 5), y más que N (un empate no cuenta). **Tamaño mínimo:** el promedio
   de las 5, al menos el doble que el de N (2,5: al menos 5,0).
2. **El golpe en general no cae desde el corte:** en 4 de 5 semillas, ΔG de N0 mayor que el de N. **Tamaño mínimo:** el
   promedio de ΔG de N0, a lo sumo un tercio de la caída de N (−1,146: al menos −0,382). Sin costo G puede subir solo:
   que no caiga es necesario para que la caída sea el costo, pero no dice que el costo frene la puerta. Por eso no decide.
3. **El golpe condicionado sube:** en 4 de 5 semillas, ΔS de N0 mayor que el de N. **Tamaño mínimo:** el promedio de ΔS
   de N0, más arriba que el de N en al menos un tercio de la distancia a la larga (+0,134 + (0,990 − 0,134) / 3: al
   menos +0,419).

- **El veredicto:**
  - el 1 y el 2: **el costo frena la puerta sin la llave, por el golpe en general.** Con el 3, además aprenden a
    condicionar el golpe; sin el 3, golpean más en todos lados porque es gratis;
  - el 2 sin el 1: **la caída del golpe en general es el costo, pero no es lo que frena la puerta;**
  - el 1 sin el 2: **la puerta sube, pero no por el golpe en general** (se lee con el 3 y con "En la puerta");
  - ni el 1 ni el 2: **la caída no es el costo.**
- **Lo esperado,** sin decidir: el 2, probablemente (sin costo, nada empuja a G para abajo); el 3, probablemente no (si
  golpear es gratis, condicionarlo no paga más); la puerta, sin decidir.
- **Se lee con:**
  - **"En la puerta"**, la medida independiente (lo que hacen los que tienen la llave, sin contrafáctico): de los que
    llegan a 25 px, la parte que golpea ahí (N, 23%; la larga, 82%), y cuántos llegan (N, el 41%: 18,4 por generación).
    Si la puerta sube porque golpean, sube la parte que golpea; si sube porque llegan más (sin costo viven un poco más),
    es otra cosa;
  - **el corte (26-30):** las dos nacen con la llave; G, S, la puerta y "En la puerta" ahí dicen qué hace el costo 0 con
    la llave dada;
  - **las ventanas** 26-30, 31-35, 56-60, 86-90, 116-120 y 146-150: si G cae después del corte en N0 como en N;
  - **P pegado y P lejos** (la red, con el sensor 11 en pegado y en lejos);
  - **por semilla,** con la semilla 5, que en N ya golpea en la puerta y la abre (9,8 por generación).
- **Se informan, sin criterio:** contra la larga (la puerta con q = N0 / larga; G y S); la etapa 0 de N0 (G y S hacia la
  llave); la llave roja, las manzanas, la sensibilidad a la brújula antes de abrir la puerta y la edad; el puzzle después
  de la puerta; el costo en ticks.

**Controles en la tanda.**
- las 5 corridas terminan con `MEDICION inconsistencias=0` (contadas, LEC-017), con 9.000 filas de agentes cada una;
- los logs dicen `CURRICULO_HASTA_GENERACION=30`, `CROSSOVER_RATE=0.2` y los pesos con `'HIT_ENERGY_COST': 0.0`, y
  `ENERGIA_GOLPE`, 0 por tick golpeando y sin golpear, en los ticks contados;
- la gen 1 del `corrida_*.csv` ya es distinta de la de N (el costo cambió la corrida desde el principio);
- `etapa_inicial` es 1 en las gens 1-30 y 0 en las 31-150; en las gens 1-30 las columnas de la etapa 0 dan 0.

**El script de análisis.** `mediciones/analizar_golpe.py` no sirve tal cual: busca la larga por `curriculo150` y sin la
llave por `curriculo30`, y N0 y N son las dos `curriculo30`. Va uno nuevo, `mediciones/analizar_costo_golpe.py`, con las
funciones de `analizar_golpe.py` (que no cambia), probado antes de leer nada nuevo: con N en el lugar de N0 tiene que dar
los números de N (S +0,089 · G −1,221 · P pegado 0,117 · P lejos 0,055; la puerta 2,5; "En la puerta": llegan el 41% y
golpean el 23%), las diferencias en 0 y los controles de N con 0 errores.

**Tiempo:** las 5 corridas a la vez, ~1 h 30 min.

**Cómo se corrió.** Las 5 corridas en una tanda, en 1 h 21 min (de 20:30 a 21:51). La salida, en
`results/medicion_costo_golpe_20261121/` (fuera del repo). Las tablas, con `python mediciones/analizar_costo_golpe.py
results/medicion_costo_golpe_20261121 results/medicion_golpe_20261121`, probado antes de leer nada nuevo: con N en el
lugar de N0 dio los números de N (S +0,089 · G −1,221 · P pegado 0,117 · P lejos 0,055; la puerta 2,48; "En la puerta":
llegan el 41% y golpean el 23%), las diferencias en 0 y 0 errores en los controles.

**Controles, hechos.**
- **Las 5 corridas terminaron con `MEDICION inconsistencias=0`** (las 5 líneas contadas), con 9.000 filas de agentes cada
  una. Los logs dicen `CURRICULO_HASTA_GENERACION=30`, `CROSSOVER_RATE=0.2` y `PESOS {..., 'HIT_ENERGY_COST': 0.0}` (5 de
  5), y la columna `pesos` de `agentes_*.csv` termina en `HIT_ENERGY_COST:0` en todas las filas.
- **El costo fue 0:** `ENERGIA_GOLPE` da 0,000000 por tick golpeando y sin golpear en las 5 corridas, con 0
  inconsistencias, en 2,1 a 7,9 millones de ticks golpeando por corrida.
- **La gen 1** del `corrida_*.csv` ya es distinta de la de N (5 de 5). `etapa_inicial` es 1 en las gens 1-30 y 0 en las
  31-150, las columnas de la etapa 0 dan 0 en las 1-30, y ninguna fila sin ticks medidos tiene valor (0 diferencias).
- **N es la publicada:** sus 10 CSV dan el SHA-256 publicado.

<details><summary>SHA-256 de las 5 corridas (se regeneran con medir_puerta.py ... HIT_ENERGY_COST:0 desde el commit de esta sesión)</summary>

| Semilla | Sin costo, `corrida_*.csv` | Sin costo, `agentes_*.csv` |
|---|---|---|
| 1 | `f53e597da821c3af1600861855a2585892e386d36e0408175c4f4f08c07330c3` | `8a14ad4938e69d24bef7afade89d6804b52f1f105e585c3f191cb695ece52ee6` |
| 2 | `64e215c753c2481c43b9d8df01edccaa2be04d9498dd28b3781aec4f63b1ad37` | `d67387c606258de6ca866a7aebd26705df43bf7b9753ed010afa1ccf5dc14b25` |
| 3 | `f7931fe924663170ec491cf5f2544bcad7d1459595625f76ea34e38abfe27857` | `f27ecf80b62ff74677ea286f02c2b56fe5724683639a58871aeb23e8958efd5a` |
| 4 | `68bfb68148b1b7f3c1c4ceac9b21387a4332ec08d927d8f5b6cd44b6af4b763a` | `79ad70a1d798b56ab1a408eb9d35d6355c8837078160d4707fe852e3ae6269ce` |
| 5 | `d29480e929ab1bd5cb8348674a866b02a2188a58bf0af4375bff04db973e4744` | `cf952d1aeb1cfbbe3259efba9a52bc0bcc43a26de75919d521bf0eb7fc46eccb` |

</details>

**El criterio** (gens 146-150; la puerta por generación · G en el corte → al final (ΔG) · S en el corte → al final
(ΔS); en negrita, donde N0 cumple contra N):

| Semilla | Sin costo (N0) | Sin la llave (N) |
|---|---|---|
| 1 | **9,8** · −0,03 → +1,72 (**+1,75**) · +0,37 → +1,12 (**+0,75**) | 0 · +0,26 → −0,91 (−1,18) · +0,17 → −0,37 (−0,54) |
| 2 | **10,2** · −0,03 → +0,37 (**+0,39**) · −0,25 → +0,64 (**+0,89**) | 0,4 · +0,75 → −1,46 (−2,20) · +0,43 → +0,53 (+0,10) |
| 3 | **3,2** · +0,57 → −0,07 (**−0,64**) · −0,62 → +0,58 (**+1,20**) | 0,4 · +0,36 → −0,57 (−0,93) · −0,64 → −0,43 (+0,22) |
| 4 | **6,0** · +0,75 → +0,86 (**+0,11**) · −0,40 → −0,29 (+0,11) | 1,8 · −0,28 → −2,94 (−2,67) · −0,25 → +0,26 (+0,51) |
| 5 | 8,8 · +1,89 → +2,50 (+0,61) · +0,29 → +0,57 (+0,28) | 9,8 · −1,47 → −0,22 (+1,25) · +0,07 → +0,45 (+0,39) |
| **Promedio** | **7,60 · +0,630 → +1,075 (+0,445) · −0,122 → +0,522 (+0,644)** | 2,48 · −0,075 → −1,221 (−1,146) · −0,045 → +0,089 (+0,134) |

1. **La puerta sube: 4 de 5** (al menos 1 por generación y más que N; pide 4; la semilla 5, 8,8 contra 9,8), 3,1 veces la
   de N (7,60 contra 2,48; pide el doble). **Cumple.**
2. **El golpe en general no cae desde el corte: 4 de 5** (ΔG mayor que el de N; pide 4; en la semilla 5, N ya subía), y
   en promedio sube +0,445 (pide al menos −0,382). **Cumple.** La semilla 3 cae (−0,64), menos que en N (−0,93).
3. **El golpe condicionado sube: 3 de 5** (pide 4; la 4 y la 5, no). El tamaño pasa (+0,644; pide +0,419). **No cumple.**

**Veredicto: el costo frena la puerta sin la llave, por el golpe en general. Sin el 3: golpean más en todos lados,
porque es gratis.**

**El golpe en todos lados** (gens 146-150): sin costo, P lejos es 0,614 (sin la llave 0,055; la larga 0,311) y P pegado,
0,693: golpearían en el 61% de los ticks lejos de la puerta y en el 69% pegados. P pegado − P lejos, el golpe condicionado
en decisiones, es +0,079 (sin la llave +0,063; la larga +0,264). En toda la corrida, `ENERGIA_GOLPE` cuenta golpeando del
22% (semilla 3) al 86% (semilla 5) de los ticks medidos.

**Por ventana** (promedio de las 5 semillas: S · G · P lejos · la puerta por generación):

| Gens | 26-30 | 31-35 | 56-60 | 86-90 | 116-120 | 146-150 |
|---|---|---|---|---|---|---|
| Sin costo | −0,12 · +0,63 · 0,50 · 3,6 | −0,22 · +0,72 · 0,50 · 2,8 | −0,11 · +0,88 · 0,54 · 2,6 | +0,03 · +1,19 · 0,70 · 8,6 | +0,16 · +1,34 · 0,68 · 13,5 | +0,52 · +1,08 · 0,61 · 7,6 |
| Sin la llave | −0,05 · −0,08 · 0,31 · 1,2 | +0,07 · −0,18 · 0,32 · 0,2 | +0,12 · −0,69 · 0,22 · 0,6 | +0,08 · −0,89 · 0,14 · 0,9 | +0,22 · −1,29 · 0,06 · 1,9 | +0,09 · −1,22 · 0,06 · 2,5 |
| Larga | −0,05 · −0,08 · 0,31 · 1,2 | +0,09 · −0,10 · 0,31 · 2,3 | +0,20 · −0,12 · 0,23 · 4,6 | +0,17 · −0,46 · 0,18 · 6,6 | +0,35 · −0,29 · 0,25 · 12,2 | +0,95 · −0,08 · 0,31 · 10,3 |

- **Sin costo, G nunca cae como sin la llave:** sube desde el corte hasta las 116-120 (+1,34) y baja un poco al final.
- **La puerta sube desde las 86-90, y no es estable:** 8,6, 13,5 y 7,6 por generación. De las 116-120 a las 146-150, la
  semilla 1 baja de 27,8 a 9,8 y la 5, de 22,0 a 8,8.
- **S sube tarde,** como en la larga: casi todo en la última ventana (de +0,16 a +0,52).
- **El corte (26-30), con la llave dada:** sin costo, G ya está más arriba en promedio (+0,63 contra −0,08), pero no en
  todas: en la 3, la 4 y la 5 sí (+0,57, +0,75 y +1,89 contra +0,36, −0,28 y −1,47), en la 1 y la 2 no. La puerta de las
  26-30 (3,6 contra 1,2) es casi toda la semilla 5 (17,0 contra 0). Con la llave dada, el costo parece frenar también,
  pero con 3 de 5 en 30 generaciones no alcanza para decirlo (lo diría la larga con costo 0, que no se corrió).

**En la puerta** (sin criterio; gens 146-150, todas las semillas; los que tienen la llave):

| | Con la llave, por generación | Llegan a 25 px | De los que llegan: ticks a 25 px | Golpean ahí (ticks golpeando) | La abren |
|---|---|---|---|---|---|
| Sin costo | 42,5 | 29% (12,5 por generación) | 97 | 83% (53,6%) | 61% |
| Sin la llave | 44,5 | 41% (18,4) | 338 | 23% (3,4%) | 13% |
| Larga | 60 | 35% (20,8) | 127 | 82% (37,5%) | 49% |

- **La medida independiente acompaña:** sin costo, de los que llegan golpea el 83% (como la larga) y la abre el 61%. La
  puerta sube porque golpean, no porque lleguen más: llegan menos (29% contra 41%) y pasan menos tiempo al lado (97
  ticks contra 338), porque la abren.
- Por ventana, de los que llegan golpea el 69%, 91%, 76%, 93%, 92% y 83% (sin la llave, del 41% al 23%). Por semilla, en
  las 146-150: 100%, 77%, 73%, 71% y 100%.

**La etapa 0** (sin criterio; hacia la llave, gens 146-150): sin costo, G es +1,06 (sin la llave, −0,86) y P lejos 0,61
(0,09): golpean igual de mucho donde no hay puerta. S, +0,28 (+0,19).

**El puzzle** (gens 31-150, sin criterio; agentes que llegan a cada paso, sumados; semillas 1 a 5):

| | Llave dorada | Puerta de hierro | Cofre |
|---|---|---|---|
| Sin costo | 575 · 317 · 11 · 290 · 863 (2.056) | 4 · 0 · 1 · 6 · 10 (21) | 3 · 0 · 0 · 4 · 0 (7) |
| Sin la llave | 23 · 84 · 39 · 4 · 201 (351) | 0 | 0 |
| Larga (la llave, dada) | 135 · 642 · 229 · 855 · 151 (2.012) | 0 · 0 · 0 · 8 · 0 (8) | 0 · 0 · 0 · 6 · 0 (6) |

Sin costo y sin la llave dada, llegan a la llave dorada tanto como la larga, a la puerta de hierro en 4 semillas y al
cofre en 2 (la 1 y la 4): es la primera vez que alguien abre el cofre sin nada dado al nacer.

**Se informan, sin criterio** (gens 146-150):
- **El ítem 5:** la puerta, al menos 1 por generación y más que la línea base sin la llave, en 5 de 5 (9,8 · 10,2 · 3,2 ·
  6,0 · 8,8 contra 0). La línea base es la publicada, con costo; sin costo no se corrió, pero no podría abrir más puertas
  que agentes con la llave tiene (de 0,8 a 1,6 por generación), y N0 está arriba de eso en las 5.
- **Contra la larga:** la puerta, 7,60 contra 10,28 (q 0,74; arriba en 2 de 5).
- **Lo demás no cambia:** la llave roja, 42,5 por generación (sin la llave, 44,5); las manzanas, 0,993 (0,987); la
  sensibilidad a la brújula, +0,108 (+0,111). Viven un poco más (1.046 ticks contra 1.008), y el costo en ticks va de
  194.214 a 222.202 por semilla (sin la llave, de 185.704 a 206.994).
- **La gen 1,** la misma población inicial: S +0,062 · G −0,005 · P pegado 0,382 · P lejos 0,384, contra +0,058 · −0,031 ·
  0,370 · 0,366. Casi lo mismo (la energía, el sensor 1, ya cambia un poco lo que ven).

**Lectura.**
1. **La caída del golpe en general, sin la llave, es el costo, y frena la puerta.** Sin `HIT_ENERGY_COST`, G no cae desde
   el corte (sube +0,45; con costo cae −1,15) y la puerta se triplica (7,6 contra 2,5 por generación, 4 de 5). La medida
   independiente acompaña: de los que llegan golpea el 83%, como en la larga, y la abre el 61%.
2. **No es un arreglo: golpean en todos lados, porque es gratis.** Golpearían en el 61% de los ticks lejos de la puerta
   (la larga, 31%; sin la llave, 6%), también hacia la llave, y en decisiones casi no lo condicionan (+0,08; la larga,
   +0,26). S sube en promedio, pero en 3 de 5 semillas: el golpe condicionado no es consistente.
3. **Sin costo, la cadena avanza después de la puerta:** la llave dorada como en la larga, la puerta de hierro en 4
   semillas y el cofre en 2, sin nada dado al nacer. Sin la llave, lo que trababa la cadena era golpear.
4. **La puerta no es estable** en las últimas ventanas (13,5 y 7,6 por generación).
5. **Con la llave dada, el costo parece frenar también** (G más arriba en el corte en 3 de 5), sin alcanzar para decirlo.
6. **No cuesta comida ni brújula:** las manzanas, la llave roja y la sensibilidad, como con costo.

**Qué sugiere** (lo decide Fer):
- **El costo de golpear es lo que frena la puerta sin la llave.** Sacarlo destraba la puerta y la cadena, con golpe en
  todos lados. Para el spec [Que aprendan el puzzle solos](../specs/done/PUZZLE_SOLOS.md), dos caminos sin código, cada
  uno medido contra esta corrida y contra sin la llave:
  - **El costo en 0 como referencia nueva:** la puerta pasa el ítem 5 en 5 de 5 y la cadena llega al cofre. Lo aprendido
    sería golpear siempre, no golpear en la puerta.
  - **Un costo más chico** (por ejemplo 0,01, con `pesos=`): si hay un costo que no hunde el golpe en general y con el que
    condicionarlo paga (S en 4 de 5).
  "Que golpear cueste solo si golpea algo" (código) dejaría gratis golpear al aire: para G, sería como esta corrida.
- **Cambiar el costo por defecto cambia una decisión de diseño:** la 14 de
  [Modo guiado y modo autónomo](../specs/done/MODO_GUIADO_Y_AUTONOMO.md) lo puso para que golpear siempre acorte la vida.
  Lo decide Fer.
- **La larga con costo 0** diría si el costo frena también con la llave dada (el corte lo sugiere, en 3 de 5). Para el
  spec no hace falta: su referencia es sin la llave.

---

<a id="comer"></a>
## Comer, en la referencia: ¿giran hacia la comida o comen porque caminan? (2026-11-22)

**La pregunta** (el paso 1 del spec [Que aprendan el puzzle solos](../specs/done/PUZZLE_SOLOS.md), SOLOS-01, con su
decisión 6): en la referencia, ¿comer está aprendido? El 16/11, en otra condición (30 generaciones, con la llave dada),
comían más porque caminaban más, y la red no giraba hacia la comida (+0,003 rad/tick;
[brújula, deslizando](#brujula-c-deslizando)). La decisión 6 pide dos cosas: más manzanas por 1.000 px caminados que la
línea base, y la sensibilidad de la red a la comida por arriba de la de la línea base. Sin corridas: sobre los CSV
publicados de la referencia.

**Los datos.** La referencia de la decisión 3 y su línea base, en `results/medicion_sin_llave_20261120/` (las corridas de
[sin la llave dada](#sin-la-llave-dada), con sus comandos). Antes de usarlos, los 20 `corrida_*.csv` y `agentes_*.csv`
dan el SHA-256 publicado (20 de 20) y los 10 logs terminan con `MEDICION inconsistencias=0`. La larga
(`results/medicion_corridas_largas_20261120/`), sin criterio y con la misma cuenta, después de controlar su SHA-256
publicado en [corridas largas](#corridas-largas).

**Las medidas** (las dos de la decisión 6, con la cuenta de la llave y la de la brújula; LEC-016):
- **Manzanas por 1.000 px:** por semilla, el promedio de `manzanas_prom` en la ventana dividido por el de
  `distancia_prom`, × 1.000 (la cuenta de la llave por 1.000 px, la de `experimento.py`). Separa comer de caminar.
- **La sensibilidad a la comida antes de abrir la puerta:** por fila de agente, (`sens_comida` + `sens_comida0`) /
  (`sens_ticks` + `sens_ticks0`), promedio de las filas de la ventana. Es la cuenta de la brújula con el sensor 3 (la
  dirección a la manzana más cercana) en lugar del 9: cuánto cambia el giro si marca la manzana a +90° contra −90°, con el
  resto de la percepción como la vio el agente. Un seguidor perfecto da +0,143. Se mide solo en las etapas 0 y 1: desde la
  31, los 60 desde que nacen hasta que abren la puerta (en las 146-150 la abre el 4%); después, no.

**Criterio, fijado antes de calcular** (ventana: gens 146-150; por semilla, contra la línea base de la misma semilla;
decisiones 5 y 6):
1. **Más manzanas por 1.000 px:** en 4 de 5 semillas, más que la línea base. **Tamaño mínimo:** el promedio de las 5, al
   menos el doble que el de la línea base (el de la llave roja en la misma referencia).
2. **Giran hacia la comida:** en 4 de 5 semillas, la sensibilidad a la comida es ≥ 0,02 rad/tick y mayor que la de la
   línea base. **Tamaño mínimo:** el 0,02 por semilla, el umbral de la brújula (el 14% de un seguidor perfecto).
- **Comer está aprendido si cumple los dos** (decisión 6).

**Lo que ya se sabe antes de calcular, y por qué la 1 puede no medir lo que busca.** Hay 70 manzanas por generación y no
se reponen: solo un árbol cortado suma 20 y una casita 30, y los dos piden el hacha. De lo publicado: con evolución comen
0,987 por agente, 59 de las 70 (84%); la línea base, 0,382, 23 (33%). Y de la llave por 1.000 px se deduce la distancia:
~1.275 px por agente contra ~322 en la línea base, 4 veces, cuando las manzanas son 2,6 veces. **La 1 probablemente no
cumpla, y si no cumple no distingue "no giran hacia la comida" de "no queda comida":** la manzana que come uno no está
para el que pasa después, y el que camina más pasa por donde ya comieron. En esta condición, la 1 está sesgada en contra
de la evolución. Lo que no depende de cuánta comida queda es la 2 (una cuenta sobre la red, con la percepción de cada
tick) y lo que pasa dentro de cada generación (los 60 en el mismo mapa). El criterio queda como lo pide la decisión 6; si
la 1 no cumple por esto, cambiar la medida lo decide Fer.

**La salida de comer.** Comer pide además la salida `eat` > 0,5 a menos de 20 px de la manzana: una red al azar que no la
prende no come aunque pase encima. Las manzanas por 1.000 px pueden subir solo por prenderla, sin girar; por eso la
decisión 6 pide también la 2. `eat` no está en los CSV.

**Se lee con:**
- **el control positivo de la 2:** la sensibilidad a la brújula en las mismas filas (+0,1105; la línea base, −0,0006): la
  misma cuenta ve un giro aprendido en estos datos;
- **la comida que queda:** las manzanas comidas de las disponibles, por generación: `manzanas_prom` × 60 / (70 + 20 ×
  `arboles_cortados`) (las casitas no están en el CSV);
- **dentro de cada generación,** con el mismo mapa y la misma comida para los 60: el Spearman entre la sensibilidad a la
  comida y las manzanas de cada agente (de `f_comida` = 10 × √manzanas), y entre la sensibilidad y el fitness (lo que ve
  la selección); mediana por tramo (1-30, 31-60, 61-90, 91-120, 121-150), con evolución y en la línea base;
- **las ventanas** 26-30, 31-35, 56-60, 86-90, 116-120 y 146-150: las dos medidas y la comida que queda;
- **la larga**, sin criterio: las dos medidas y la comida que queda (con la llave dada no hay etapa 0, y la sensibilidad
  es la de la etapa 1: la misma cuenta).
- **Se informan, sin criterio:** las manzanas por agente, la distancia, la edad y el término de la comida.

**El script** (`mediciones/analizar_comida.py`, con las funciones de `analizar_largas.py` y `analizar_sin_llave.py`),
probado contra números publicados antes de leer nada nuevo: las manzanas, 0,987 y 0,382; la brújula, +0,1105 y −0,0006;
la llave por 1.000 px, 34,9 y 3,6; y la larga, 1,099 manzanas y +0,0868 de brújula. Control: las manzanas de cada agente
(de `f_comida`) suman `manzanas_prom` × 60 en cada generación.

**Cómo se calculó.** `python mediciones/analizar_comida.py results/medicion_sin_llave_20261120
results/medicion_corridas_largas_20261120 results/medicion_costo_golpe_20261121`, sin corridas. Probado antes de leer nada
nuevo, con `prueba` al final (imprime solo lo publicado y los controles): da las manzanas, 0,987 y 0,382; la brújula,
+0,1105 y −0,0006; la llave por 1.000 px, 34,9 y 3,6; y la larga, 1,099 y +0,0868, también por semilla. **Después de leer
el criterio** se sumaron, sin criterio, dos condiciones: la línea base larga, para leer la larga contra la suya, y la
referencia sin costo de golpear (la candidata a referencia nueva, [el costo](#costo-golpe)). Con ellas, la prueba da
también lo publicado (0,379 y +0,0003; 0,993 y +0,108), y sus CSV, el SHA-256 publicado (los 20 de la larga y su línea
base, y los 10 de sin costo).

**Controles, hechos** (0 errores): los 20 CSV de la referencia y los 10 de sin costo, con su SHA-256 publicado, archivo
por archivo; 60 filas de agentes en cada una de las 150 generaciones, en las cinco condiciones; las manzanas de cada
agente, de `f_comida`, son enteras y suman `manzanas_prom` × 60 en cada generación; `etapa_inicial` es 1 en las gens 1-30
y 0 en las 31-150 (en la larga y su línea base, 1 en todas); desde la 31, todas las filas tienen ticks en la etapa 0; y
ninguna fila de la ventana queda sin medir.

**El criterio** (gens 146-150; manzanas por 1.000 px, con las manzanas por agente / la distancia en px · sensibilidad a la
comida en rad/tick; en negrita, donde cumple):

| Semilla | Referencia | Línea base |
|---|---|---|
| 1 | 0,800 (0,857 / 1.071) · **+0,0215** | 1,150 (0,383 / 333) · +0,0020 |
| 2 | 0,785 (0,967 / 1.232) · **+0,0281** | 1,430 (0,467 / 326) · +0,0005 |
| 3 | 0,754 (1,000 / 1.326) · +0,0182 | 1,026 (0,313 / 305) · +0,0008 |
| 4 | 0,649 (1,123 / 1.731) · **+0,0313** | 1,169 (0,373 / 319) · +0,0006 |
| 5 | 0,855 (0,987 / 1.154) · −0,0299 | 1,097 (0,373 / 340) · −0,0024 |
| **Promedio** | **0,768 (0,987 / 1.303) · +0,0138** | 1,175 (0,382 / 325) · +0,0003 |

1. **Más manzanas por 1.000 px: 0 de 5** (pide 4), 0,65 veces la línea base (pide el doble). **No cumple.**
2. **Giran hacia la comida: 3 de 5** (≥ 0,02 y mayor que la línea base; pide 4): la 3 queda en +0,018 y la 5 gira al
   revés (−0,030). Promedio +0,0138. **No cumple.**

**Comer no está aprendido en la referencia: no cumple ninguna de las dos.**

**La 1 no ve el giro hacia la comida con la comida que queda** (la larga contra su línea base, sin criterio y con la
misma cuenta; manzanas por 1.000 px · sensibilidad a la comida):

| Semilla | Larga (la llave, dada) | Línea base larga |
|---|---|---|
| 1 | 0,799 · +0,0604 | 1,125 · +0,0037 |
| 2 | 1,169 · +0,0610 | 1,169 · +0,0013 |
| 3 | 1,186 · +0,0306 | 1,195 · −0,0002 |
| 4 | 0,880 · +0,0264 | 1,112 · +0,0008 |
| 5 | 0,771 · +0,0519 | 1,074 · −0,0010 |
| **Promedio** | **0,961 · +0,0461** | 1,135 · +0,0009 |

La larga gira hacia la comida en las 5 semillas (por la medida 2, cumpliría contra su línea base: 5 de 5), un tercio de lo
que gira un seguidor perfecto, y aun así come menos por 1.000 px que su línea base en las 5 (la 2, 1,1686 contra 1,1691). Con
evolución se comen casi todas las manzanas de la generación (abajo): caminar más es pasar por donde ya no queda nada. Es
lo anticipado antes de calcular: en este mundo, la 1 no separa "no giran" de "no queda comida".

**La comida que queda** (gens 146-150; manzanas comidas de las disponibles, por generación): la referencia, el 84% (del
73% al 96% por semilla); su línea base, el 33%; la larga, el 90%; su línea base, el 32%; sin costo, el 80%. Con evolución
se cortaron de 0 a 3 árboles por semilla en la ventana; sin evolución, ninguno.

**Dentro de cada generación** (el mismo mapa y la misma comida para los 60; Spearman con la sensibilidad a la comida,
mediana de las generaciones del tramo de las 5 semillas y, entre paréntesis, la parte con r > 0):

| Gens | 1-30 | 31-60 | 61-90 | 91-120 | 121-150 |
|---|---|---|---|---|---|
| Referencia, con las manzanas | +0,117 (78%) | +0,127 (79%) | +0,074 (74%) | +0,109 (73%) | +0,102 (71%) |
| Referencia, con el fitness | +0,141 (80%) | **+0,180** (78%) | +0,024 (56%) | +0,047 (57%) | +0,040 (60%) |
| Larga, con las manzanas | +0,117 (78%) | +0,056 (64%) | +0,115 (83%) | +0,134 (81%) | +0,087 (71%) |
| Larga, con el fitness | +0,141 (80%) | +0,102 (71%) | +0,131 (74%) | +0,066 (67%) | +0,104 (65%) |
| Línea base, con las manzanas | +0,037 (65%) | +0,029 (55%) | +0,008 (51%) | +0,042 (63%) | +0,041 (68%) |
| Línea base, con el fitness | +0,014 (53%) | +0,010 (53%) | −0,014 (47%) | +0,002 (51%) | +0,012 (53%) |

En las 1-30, la referencia y la larga dan lo mismo: son las mismas generaciones.
- **Girar hacia la comida hace comer más, sin el agotamiento en el medio:** en la referencia, los que giran más hacia la
  comida comen más que los de su generación en todos los tramos (+0,07 a +0,13; la línea base, +0,01 a +0,04).
- **Pero desde la 60 la selección casi no lo ve:** con el fitness, +0,18 en las 31-60 y de +0,02 a +0,05 después. En la
  larga lo sigue viendo (+0,07 a +0,13).

**Por ventana** (promedio de las 5 semillas: sensibilidad a la comida · manzanas por 1.000 px · comida comida de la
disponible):

| Gens | 26-30 | 31-35 | 56-60 | 86-90 | 116-120 | 146-150 |
|---|---|---|---|---|---|---|
| Referencia | +0,026 · 0,86 · 91% | +0,030 · 0,85 · 95% | **+0,047** · 0,80 · 91% | +0,038 · 0,70 · 88% | +0,022 · 0,75 · 84% | +0,014 · 0,77 · 84% |
| Larga | +0,026 · 0,86 · 91% | +0,026 · 0,83 · 92% | +0,037 · 0,84 · 93% | +0,036 · 0,86 · 91% | +0,032 · 0,91 · 88% | +0,046 · 0,96 · 90% |
| Línea base | +0,001 · 0,96 · 27% | +0,001 · 1,09 · 31% | +0,002 · 1,08 · 29% | −0,001 · 1,01 · 29% | +0,001 · 1,04 · 27% | 0,000 · 1,18 · 33% |

- **En la referencia, el giro hacia la comida sube hasta la 60 y después se pierde:** de +0,047 en las 56-60 a +0,014 en
  las 146-150, mientras la llave roja sube de 20,3 a 44,5 por generación ([sin la llave dada](#sin-la-llave-dada)). La
  larga, en las mismas generaciones, sube hasta +0,046.
- **Por semilla:** en las 56-60 pasan 0,02 cuatro (todas menos la 2); la 4 llega a +0,110 en las 86-90 y termina en
  +0,031; la 5 va de +0,050 a −0,030, y la 3, de +0,051 a +0,018.
- **Por etapa** (gens 146-150): +0,016 hacia la llave (etapa 0) y +0,012 con la llave (etapa 1), casi lo mismo.

**Sin costo de golpear** (la candidata a referencia nueva, sin criterio, contra la línea base de la referencia, que es con
costo): la sensibilidad a la comida da +0,035, con 3 de 5 semillas ≥ 0,02 y por arriba de la línea base (la 3, la 4 y la
5; la 1 y la 2, +0,002 y +0,003); 0,72 manzanas por 1.000 px (0 de 5); se come el 80% de la comida. Con esa referencia,
comer tampoco pasaría.

**Se informan, sin criterio** (gens 146-150): el término de la comida, 7,06 (la línea base 2,30; la larga 7,59); la
edad, 1.008 ticks (905; la larga 907).

**Lectura.**
1. **Comer no está aprendido en la referencia:** no cumple la 1 (0 de 5) ni la 2 (3 de 5).
2. **La 1, las manzanas por 1.000 px, no sirve en este mundo:** hay 70 manzanas por generación, sin reponer, y con
   evolución se come del 80% al 90%. La larga, que gira hacia la comida en las 5 semillas (+0,046), come menos por 1.000
   px que su línea base en las 5. Lo anticipado antes de calcular.
3. **La referencia aprendió a girar hacia la comida y lo está perdiendo:** +0,047 en las 56-60 (4 semillas arriba de
   0,02), +0,014 al final (3). La larga, en cambio, sigue subiendo (+0,046, 5 de 5 contra su línea base). Lo del 16/11
   ("no giran hacia la comida") era de 15 generaciones: en 150 y con la llave dada, giran.
4. **Girar hacia la comida sigue pagando en manzanas, pero no en el fitness:** dentro de cada generación, los que giran
   más comen más (+0,10 en las 121-150, como antes de la 60), pero desde la 60 la selección casi no lo ve (+0,02 a +0,05,
   contra +0,18 en las 31-60; la larga, +0,07 a +0,13). Una explicación posible, sin medir: sin la llave dada, acercarse
   pesa el doble en el fitness (48 de 67, contra 23 de 37 en la larga; [sin la llave dada](#sin-la-llave-dada)) y la
   comida queda chica al lado: encontrar la llave paga más que comer.
5. **Sin costo de golpear, lo mismo:** +0,035, 3 de 5.

**Qué sugiere** (lo decide Fer):
- **Cambiar la medida 1 de la decisión 6.** Las manzanas por 1.000 px no ven el giro con la comida agotada. Lo que no
  depende de cuánta queda: la 2 (la sensibilidad a la comida) como criterio, y como medida independiente (LEC-018) lo de
  adentro de cada generación, que los que giran más hacia la comida coman más que los de su generación (el Spearman con
  las manzanas, por arriba del de la línea base). Las manzanas por 1.000 px quedarían informadas, sin criterio. Es un
  cambio al spec.
- **Para que comer se aprenda, la comida en el fitness.** Sin la llave dada, desde la 60 la selección deja de ver el giro
  hacia la comida. Dos cambios sin código, de a uno y contra la referencia (la línea base es la misma: sin evolución, los
  pesos del fitness no cambian lo que hacen): `FITNESS_FOOD` en 20 (el doble) o `FITNESS_ACERCARSE` en 20 (lo que pesa
  en la larga), con `pesos=`. Recomiendo el primero: deja igual lo que paga la llave, que ya está aprendida (bajar
  acercarse le saca la mitad). Los dos pueden costar la llave y la puerta, y se miden con las dos. ~1 h 30 min las 5
  corridas.
- **El orden con el paso 3:** la referencia está por cambiar (el costo de golpear, pendiente de Fer), y sin costo comer
  tampoco pasa. Si Fer decide el costo primero, el cambio para comer se mide contra la referencia nueva.
- **La comida que no se repone** ya está en el ítem 7 del [BACKLOG](../product/BACKLOG.md) ("Mapa más natural": manzanas
  que vuelven a crecer). Con comida que rebrota, las manzanas por 1.000 px volverían a medir algo.

**Decidido por Fer (2026-11-22):** la decisión 6 cambia como se sugiere (la sensibilidad a la comida y la medida de
adentro de cada generación; las manzanas por 1.000 px, sin criterio; LEC-022). Con la decisión nueva, la referencia
tampoco pasa: la sensibilidad, 3 de 5; el Spearman con las manzanas en las 121-150, +0,102 contra +0,041 de la línea
base, sí. Lo que se prueba para comer es `FITNESS_FOOD` en 20, en la misma tanda que el costo de golpear en 0,01, cada uno
contra la referencia ([el spec](../specs/done/PUZZLE_SOLOS.md)).

---

<a id="costo-chico-comida20"></a>
## El costo de golpear en 0,01 y la comida al doble en el fitness: una tanda, dos cambios (2026-11-22)

**La pregunta** (sesión 3 del spec [Que aprendan el puzzle solos](../specs/done/PUZZLE_SOLOS.md); los dos cambios, decididos
por Fer el 2026-11-22 con [el costo](#costo-golpe) y [comer](#comer)): dos experimentos en la misma tanda de 10 corridas,
cada uno con un solo cambio contra la referencia vigente, la de la decisión 3, con `HIT_ENERGY_COST` en 0,05 (decisiones 3
y 4):
- **(a) Paso 3, el costo de golpear en 0,01 (N1).** Con costo 0,05 la puerta pasa en 2 de 5 semillas; sin costo, en 4 de 5,
  pero golpeando en todos lados (P lejos 0,61). ¿Hay un costo chico con el que pasa la puerta y golpean en la puerta y no
  en todos lados? Con eso, Fer decide la referencia.
- **(b) Paso 1, `FITNESS_FOOD` en 20 (NF), el doble.** En la referencia, desde la 60 la selección casi no ve el giro hacia la
  comida, aunque los que giran comen más que los de su generación. ¿Con la comida al doble en el fitness, comer queda
  aprendido (decisión 6) sin que caigan la llave roja y la puerta?

Medición de una sesión; sin cambios en la simulación ni en `medir_puerta.py`: los dos cambios van con `pesos=` (decisión 7).

**Las corridas** (semillas 1 a 5 de cada una, las 10 a la vez, con `python -u`):
- **(a):** `medir_puerta.py . SALIDA S evolucion 150 acercarse deslizar fortalezas-moviles curriculo=30 sens-etapa0
  sens-golpe cruce=0.2 pesos=FITNESS_ACERCARSE:40,FITNESS_EXPLORATION:0,FITNESS_ANTI_CIRCLE:0,HIT_ENERGY_COST:0.01`, en
  `results/medicion_costo_chico_20261122/`.
- **(b):** la misma con `pesos=FITNESS_ACERCARSE:40,FITNESS_EXPLORATION:0,FITNESS_ANTI_CIRCLE:0,FITNESS_FOOD:20`, en
  `results/medicion_comida20_20261122/`.

Las dos son la corrida de [el costo](#costo-golpe) con otro último peso; (b) lleva `sens-golpe` para informar el golpe. Van
en dos carpetas: los pesos van en el nombre de los archivos, y en una sola los patrones de los scripts agarrarían los dos.

**Las comparaciones,** publicadas, que no se corren otra vez. Antes de escribir esto, sus CSV dieron el SHA-256 publicado:
`analizar_comida.py ... prueba` (la referencia, su línea base, la larga, la suya y sin costo) y la prueba de
`analizar_costo_golpe.py` (los de `sens-golpe`), "errores: 0" las dos y con los números publicados.
- **N, la referencia:** con `sens-golpe` en `results/medicion_golpe_20261121/`, y sin él, con su **línea base sin evolución
  (NB)**, en `results/medicion_sin_llave_20261120/` (los `corrida_*.csv` son los mismos).
- **N0, sin costo** (`results/medicion_costo_golpe_20261121/`), para (a); **la larga** (`results/medicion_golpe_20261121/`),
  sin criterio.

**Criterio (a), fijado antes de correr** (gens 146-150; por semilla; LEC-018):
1. **Pasa la puerta (lo que decide; la decisión 5, el criterio del ítem 5):** en 4 de 5 semillas, N1 con al menos 1 agente
   por generación con la puerta de madera abierta (`agentes_puerta_madera`, promedio) y más que la línea base de la misma
   semilla. **Tamaño mínimo:** el de la decisión 5, 1 por generación. La línea base es la publicada, con costo 0,05 (la
   puerta, 0 en las 5): con 0,01 no se corre, porque no podría abrir más puertas que agentes con la llave tiene (de 0,8 a
   1,6 por generación); una semilla de N1 entre 1 y 1,6 se anota. N la pasa en 2 de 5 (2,48 por generación); N0, en 5 de 5
   (7,60).
2. **Golpean en la puerta (el golpe condicionado sube desde el corte):** en 4 de 5 semillas, ΔS = S(146-150) − S(26-30) de
   N1 mayor que el de N. **Tamaño mínimo:** el promedio de ΔS de N1, al menos +0,419 (un tercio de la distancia de N a la
   larga, el de [el costo](#costo-golpe)). Con 0,01 la corrida cambia desde la gen 1 (la energía es el sensor 1): por eso,
   desde el corte. N0 no lo cumplió (3 de 5).
3. **No golpean en todos lados:** P lejos (la parte de los ticks de la etapa 1 en que la red golpearía lejos del paso), el
   promedio de las 5, a lo sumo 0,311 (el de la larga, que aprende la puerta con la llave dada), y menor que el de N0 de la
   misma semilla en 4 de 5. N0, 0,614; N, 0,055.

- **El veredicto:**
  - el 1, el 2 y el 3: **con costo 0,01 pasa la puerta, golpeando en la puerta:** la candidata a referencia;
  - el 1 y el 3, sin el 2: **pasa la puerta sin golpear en todos lados, pero sin condicionar el golpe;**
  - el 1 sin el 3: **pasa la puerta, pero golpean en todos lados, como sin costo;**
  - sin el 1: **con 0,01 la puerta no pasa** (se lee con ΔG: si el golpe en general cae desde el corte, como con 0,05).
- **Lo esperado,** sin decidir: 0,01 es un quinto del costo; golpear siempre gasta un 10% más que el consumo (0,1 por tick),
  contra un 50% con 0,05.
- **Se lee con:**
  - **"En la puerta",** la medida independiente: de los que tienen la llave y llegan a 25 px, la parte que golpea ahí (N,
    23%; N0, 83%; la larga, 82%), cuántos llegan y cuántos la abren;
  - **ΔG desde el corte,** el criterio 2 de [el costo](#costo-golpe): ΔG de N1 mayor que el de N en 4 de 5, y el promedio
    al menos −0,382 (un tercio de la caída de N);
  - **las ventanas** 26-30, 31-35, 56-60, 86-90, 116-120 y 146-150 (S, G, P lejos y la puerta), P pegado − P lejos (el golpe
    condicionado en decisiones), por semilla y la etapa 0.
- **Se informan, sin criterio:** contra N0 y contra la larga; la cadena después de la puerta (llave dorada, puerta de
  hierro, cofre); la llave roja, las manzanas, la sensibilidad a la brújula y a la comida, la edad; la parte de los ticks
  golpeando (`ENERGIA_GOLPE`).

**Criterio (b), fijado antes de correr** (gens 146-150; la decisión 6; NF contra NB de la misma semilla: sin evolución, los
pesos del fitness no cambian lo que hacen):
1. **Giran hacia la comida:** en 4 de 5 semillas, la sensibilidad a la comida antes de abrir la puerta ((`sens_comida` +
   `sens_comida0`) / (`sens_ticks` + `sens_ticks0`), promedio de las filas de la ventana) ≥ 0,02 rad/tick y mayor que la de
   NB. **Tamaño mínimo:** el 0,02 por semilla, el umbral de la brújula. N: 3 de 5, +0,0138.
2. **Los que giran comen más que los de su generación (la medida independiente):** el Spearman entre la sensibilidad a la
   comida y las manzanas de cada agente, dentro de cada generación, mediana de las gens 121-150 de las 5 semillas, mayor que
   el de NB (+0,041). N: +0,102.

- **Comer está aprendido con `FITNESS_FOOD` en 20 si cumple los dos** (decisión 6).
- **Las guardas, contra N (que la llave roja y la puerta no caigan):**
  - **la llave roja:** sigue pasando la decisión 5 (en 4 de 5 semillas, al menos 1 por generación y más que NB) y el
    promedio de las 5 es al menos el 90% del de N (44,48: al menos 40,0);
  - **la puerta:** al menos tantas semillas como N con al menos 1 por generación y más que NB (N: 2), y el promedio, al
    menos la mitad del de N (2,48: al menos 1,24).
- **El veredicto:** los dos y las dos guardas, **comer aprendido, sin costar la llave ni la puerta**; los dos sin una guarda,
  **comer aprendido, pero cuesta la llave o la puerta**; uno solo o ninguno, **comer no aprendido con `FITNESS_FOOD` en 20**.
- **Lo esperado,** sin decidir: con 20, el término de la comida pasa de ~7 a ~14 al lado de ~48 de acercarse
  ([sin la llave dada](#sin-la-llave-dada)); puede no alcanzar.
- **Se lee con:**
  - **contra N, por semilla** (+0,0215 · +0,0281 · +0,0182 · +0,0313 · −0,0299): si NF cumple el 1 pero su promedio no
    queda por arriba del de N (+0,0138), el cambio no se atribuye;
  - **lo que ve la selección:** el Spearman entre la sensibilidad a la comida y el fitness, dentro de cada generación, por
    tramo (N: +0,18 en las 31-60 y de +0,02 a +0,05 después). Si el cambio actúa por donde se espera, desde la 60 no cae
    como en N;
  - **las ventanas** (la sensibilidad sube hasta la 60 y se pierde, en N) y por etapa.
- **Se informan, sin criterio:** las manzanas por 1.000 px y la comida comida de la disponible (LEC-022); el término de la
  comida; la sensibilidad a la brújula (N, +0,1105); el golpe y la cadena después de la puerta.

**Controles en la tanda.**
- Las 10 corridas terminan con `MEDICION inconsistencias=0 filas=9000` (las 10 líneas contadas, LEC-017).
- Los logs dicen `CURRICULO_HASTA_GENERACION=30`, `CROSSOVER_RATE=0.2` y los pesos (`'HIT_ENERGY_COST': 0.01` en (a),
  `'FITNESS_FOOD': 20.0` en (b)), y la columna `pesos` de `agentes_*.csv` termina en `HIT_ENERGY_COST:0.01` o en
  `FITNESS_FOOD:20` en todas las filas.
- **(a) El costo fue 0,01** (LEC-010): `ENERGIA_GOLPE` da 0,010000 por tick golpeando y 0 sin golpear. La gen 1 del
  `corrida_*.csv` ya es distinta de la de N.
- **(b) La comida pesa 20** (LEC-010): las manzanas de cada agente, `f_comida` / 20 al cuadrado, son enteras y suman
  `manzanas_prom` × 60 en cada generación. En la gen 1, las mismas redes con lo mismo que ven: las columnas de la
  sensibilidad y del golpe de `agentes_*.csv` son las de N (el fitness actúa desde la selección).
- `etapa_inicial` es 1 en las gens 1-30 y 0 en las 31-150, y ninguna fila sin ticks medidos tiene valor.

**Los scripts.** Dos nuevos, con las funciones de los de [el costo](#costo-golpe) y [comer](#comer), que no cambian:
`mediciones/analizar_costo_chico.py` para (a) y `mediciones/analizar_comida20.py` para (b). Se prueban antes de leer nada
nuevo: con N en el lugar de N1 o de NF tienen que dar los números de N (en (a), S +0,089 · G −1,221 · P pegado 0,117 · P
lejos 0,055, la puerta 2,48, "En la puerta" 41% y 23%; en (b), la sensibilidad a la comida +0,0138 con 3 de 5 y el Spearman
+0,102 contra +0,041) y los controles de lo publicado, con 0 errores.

**Tiempo:** las 10 a la vez, de 1 h 30 min a 1 h 45 min.

**Cómo se corrió.** Las 10 a la vez con `python -u`, el 2026-11-22 de 12:03 a 13:51 (1 h 48 min). Después,
`python mediciones/analizar_costo_chico.py results/medicion_costo_chico_20261122 results/medicion_golpe_20261121
results/medicion_costo_golpe_20261121 results/medicion_sin_llave_20261120` y `python mediciones/analizar_comida20.py
results/medicion_comida20_20261122 results/medicion_golpe_20261121 results/medicion_sin_llave_20261120`. Antes de lanzar,
los dos scripts se probaron con N en el lugar de N1 y de NF: dieron los números de N y 0 errores.

**Controles, hechos** (0 errores en los dos scripts):
- Las 10 líneas `MEDICION inconsistencias=0 filas=9000`, contadas.
- Los CSV de comparación (N, N0 y la línea base), con su SHA-256 publicado, archivo por archivo.
- Los logs dicen los pesos, `CURRICULO_HASTA_GENERACION=30` y `CROSSOVER_RATE=0.2`, y la columna `pesos` termina en
  `HIT_ENERGY_COST:0.01` o en `FITNESS_FOOD:20` en todas las filas.
- **(a)** `ENERGIA_GOLPE` da 0,010000 por tick golpeando y 0 sin golpear, en las 5 (golpeando el 10%, 13%, 36%, 44% y 44%
  de los ticks medidos). La gen 1 ya es distinta de la de N.
- **(b)** Las manzanas, `f_comida` / 20 al cuadrado, son enteras y suman `manzanas_prom` × 60 en las 150 generaciones. La
  gen 1 es la de N en las 55 columnas de comportamiento y en las manzanas, en las 5 semillas, y la gen 2 ya es distinta.
  `ENERGIA_GOLPE` da el costo de siempre, 0,05.
- `etapa_inicial` es 1 en las gens 1-30 y 0 en las 31-150, ninguna fila sin ticks tiene valor y ninguna de la ventana queda
  sin medir.
- **Un control falló primero, y el error era del script** (LEC-023): el de la gen 1 de (b) dio 26 errores. Eran 13 agentes
  con 2 manzanas: `f_comida` se escribe con 4 decimales (14,1421 con 10, 28,2843 con 20), y al cuadrado da 1,99999 y
  2,000004. El script las comparaba con tolerancia 1e-9 y las contaba dos veces, porque las manzanas estaban también entre
  las columnas. Las 55 columnas no tenían ninguna diferencia. Ahora se comparan redondeadas, como en el control de enteras,
  y la prueba sigue dando lo publicado con 0 errores.

<details><summary>SHA-256 de las 10 corridas (se regeneran con medir_puerta.py ... HIT_ENERGY_COST:0.01 y ... FITNESS_FOOD:20)</summary>

| Semilla | Costo 0,01, `corrida_*.csv` | Costo 0,01, `agentes_*.csv` |
|---|---|---|
| 1 | `0cb5c8a927cf38ef87e0033a3caaa79d36675837a9b95935bd7dfeada254f470` | `31e67d3fd8e10673f520844b6ab64ad01a00f733f86cade32bdaa627686a7f26` |
| 2 | `d4abd08ea0f067f56647382d79c58a28635465b11a5ed28b336ab5688484b7b1` | `370f1beb031f0ac3a1634c200f3a582fc325e98d365cb5ab5e4963161ba252e6` |
| 3 | `473e3f98cfac064afe61f2eda6587669bacf5f564c3ea9d15c37e6c6bb05e484` | `709278c1342b06c39195f96c9303f7801e3a7210277777acff6347b81bf0ab98` |
| 4 | `55a7a995d871a9200ce4e460340ec8ba6b1f515f832f9aabcb96409d5aac38c9` | `ad0a81e4b2db88dffb0569a38df16be288b2a6e552bfa1b2cd26ef82e7c0da50` |
| 5 | `76e8a3eb83cdc165fa53f5bb3f4220b05099f1347a0a5521777ece526b4b7190` | `507246e0af94b98a1469b78694713ad06546a8ab9acfec0a6e30bdbda2494f7e` |

| Semilla | Comida 20, `corrida_*.csv` | Comida 20, `agentes_*.csv` |
|---|---|---|
| 1 | `c634e925e860df0d0ecd60feeaadfe235f4a240a0f61dca0ae85c06742a943a2` | `7186828c316dbfd3f2f96cdece7de4e853553b9dc70eaa88ddd2364c53fddbeb` |
| 2 | `75dfc91b97a084e0f1e0f65b4354f789239647869e000975fb6fa764075da4b2` | `15004036d4930ddc7f95804cea0d56f91a8edcdd5ac8acae125812055fe3390c` |
| 3 | `8c3957994270f8352e87087c448463c0609d56ab7ec7c07335baf6a2d6dcc6d2` | `26876fa8698ed1670283fa07ff850a1e583c40f0814e46e90f46c0bb67200f99` |
| 4 | `4ce70767e9474cb3ecba4faffb660958e2b1018e12b10bfef1d076bb0b6adfe0` | `9ee548b8928f711b3f9e0dcf7f93bc442c5c61727657e3b3b7ffd670beb2638e` |
| 5 | `5b05a69ef315e42b208ab67dabb5ef67fc02d71919e7b2bdd2c511c342b1aa4e` | `77001b58bbee48604183d7921bd78b0b83e495d95569480bed25fa0328d57660` |

</details>

### (a) El costo de golpear en 0,01

**El criterio** (gens 146-150; la puerta por generación · ΔG desde el corte · ΔS desde el corte · P lejos; en negrita,
donde N1 cumple por semilla):

| Semilla | Costo 0,01 (N1) | Costo 0,05 (N) | Sin costo (N0) |
|---|---|---|---|
| 1 | **1,2** · +2,12 · −1,36 · **0,18** | 0 · −1,18 · −0,54 · 0,05 | 9,8 · +1,75 · +0,75 · 0,80 |
| 2 | **2,4** · +0,47 · **+0,59** · **0,03** | 0,4 · −2,20 · +0,10 · 0,01 | 10,2 · +0,39 · +0,89 · 0,44 |
| 3 | **9,4** · +0,08 · **+0,64** · 0,51 | 0,4 · −0,93 · +0,22 · 0,04 | 3,2 · −0,64 · +1,20 · 0,26 |
| 4 | **4,6** · +0,83 · +0,50 · **0,54** | 1,8 · −2,67 · +0,51 · 0,00 | 6,0 · +0,11 · +0,11 · 0,69 |
| 5 | 0,2 · +1,08 · −1,40 · **0,70** | 9,8 · +1,25 · +0,39 · 0,18 | 8,8 · +0,61 · +0,28 · 0,89 |
| **Promedio** | **3,56** · +0,917 · −0,207 · 0,393 | 2,48 · −1,146 · +0,134 · 0,055 | 7,60 · +0,445 · +0,644 · 0,614 |

1. **Pasa la puerta: 4 de 5** (al menos 1 por generación y más que la línea base; pide 4; la 5, 0,2), 3,56 por generación
   (N 2,48, N0 7,60). Ninguna semilla entre 1 y lo que su línea base tiene con la llave (la 1, 1,2 contra 0,8). **Cumple.**
2. **Golpean en la puerta: 2 de 5** (ΔS mayor que el de N, la 2 y la 3; la 4 empata, +0,501 contra +0,505; pide 4), y el
   promedio da −0,207 (pide al menos +0,419). **No cumple.**
3. **No golpean en todos lados:** P lejos da 0,393 en promedio (pide a lo sumo 0,311, el de la larga). Es menor que el de
   N0 en 4 de 5 (la 3, no). **No cumple.**

**Veredicto (a): con costo 0,01 pasa la puerta, pero golpean en todos lados, como sin costo** (el 1 sin el 3).

**Se lee con ΔG:** mayor que el de N en 4 de 5, y +0,917 en promedio (pide al menos −0,382): el golpe en general no cae,
como sin costo. P pegado − P lejos, el golpe condicionado en decisiones, da +0,033 (N +0,063, N0 +0,079, la larga +0,264).

**Las semillas se parten en dos** (gens 146-150: P lejos · golpeando, de los ticks medidos en toda la corrida · la puerta):
- **La 1 y la 2 casi no golpean lejos** (0,18 y 0,03 · 10% y 13%) y abren poco (1,2 y 2,4).
- **La 3, la 4 y la 5 golpean en todos lados** (0,51, 0,54 y 0,70 · 36%, 44% y 44%). La 3 y la 4 abren 9,4 y 4,6. La 5 no
  abre (0,2): llegan pocos a la puerta, porque la llave roja nunca subió (14,8 por generación al final, y en ninguna
  ventana pasa de 15,2; N, 43,0).

**Por ventana** (promedio de las 5 semillas: S · G · P lejos · la puerta por generación):

| Gens | 26-30 | 31-35 | 56-60 | 86-90 | 116-120 | 146-150 |
|---|---|---|---|---|---|---|
| Costo 0,01 | +0,40 · −0,83 · 0,24 · 0,2 | +0,56 · −0,74 · 0,31 · 0 | +0,21 · −0,32 · 0,37 · 0,2 | +0,18 · +0,02 · 0,32 · 1,2 | −0,15 · −0,04 · 0,32 · 3,6 | +0,20 · +0,09 · 0,39 · 3,6 |
| Costo 0,05 | −0,04 · −0,08 · 0,31 · 1,2 | +0,07 · −0,18 · 0,32 · 0,2 | +0,12 · −0,69 · 0,22 · 0,6 | +0,08 · −0,89 · 0,14 · 0,9 | +0,22 · −1,29 · 0,06 · 1,9 | +0,09 · −1,22 · 0,05 · 2,5 |
| Sin costo | −0,12 · +0,63 · 0,50 · 3,6 | −0,22 · +0,72 · 0,50 · 2,8 | −0,11 · +0,88 · 0,54 · 2,6 | +0,03 · +1,19 · 0,70 · 8,6 | +0,16 · +1,34 · 0,68 · 13,5 | +0,52 · +1,08 · 0,61 · 7,6 |

- **La puerta sube tarde:** de 0 a 0,2 hasta las 56-60, 1,2 en las 86-90 y 3,6 desde las 116-120. Sin costo, ya da 8,6 en
  las 86-90.
- **S no sube:** de +0,40 en el corte a +0,20 al final, pasando por −0,15 en las 116-120.
- **G y P lejos quedan entre los dos:** G sube desde el corte hasta cerca de 0 y no cae como con 0,05. P lejos, 0,39.
- **El corte, distinto de N** (G −0,83 contra −0,08): con 0,01 la corrida cambia desde la gen 1. Son la 1 y la 2 (−2,63 y
  −2,02), y con 5 semillas no alcanza para atribuirlo al costo.

**En la puerta** (sin criterio; gens 146-150, todas las semillas; los que tienen la llave):

| | Con la llave, por generación | Llegan a 25 px | De los que llegan: ticks a 25 px | Golpean ahí (ticks golpeando) | La abren |
|---|---|---|---|---|---|
| Costo 0,01 | 39,3 | 31% (12,2 por generación) | 180 | 46% (14,5%) | 29% |
| Costo 0,05 | 44,5 | 41% (18,4) | 338 | 23% (3,4%) | 13% |
| Sin costo | 42,5 | 29% (12,5) | 97 | 83% (53,6%) | 61% |
| Larga | 60 | 35% (20,8) | 127 | 82% (37,5%) | 49% |

Por semilla, de los que llegan golpea ahí el 9%, 33%, 74%, 96% y 57%.

**La etapa 0** (sin criterio; hacia la llave, gens 146-150): con 0,01, G es −0,17 (con 0,05, −0,86; sin costo, +1,06) y P
lejos 0,31 (0,09 y 0,61). S, +0,21 (+0,19 y +0,28).

**El puzzle** (gens 31-150, sin criterio; agentes que llegan a cada paso, sumados; semillas 1 a 5):

| | Llave dorada | Puerta de hierro | Cofre |
|---|---|---|---|
| Costo 0,01 | 18 · 62 · 272 · 189 · 2 (543) | 0 · 0 · 1 · 1 · 0 (2) | 0 |
| Costo 0,05 | 23 · 84 · 39 · 4 · 201 (351) | 0 | 0 |
| Sin costo | 575 · 317 · 11 · 290 · 863 (2.056) | 4 · 0 · 1 · 6 · 10 (21) | 3 · 0 · 0 · 4 · 0 (7) |

**Se informan, sin criterio** (gens 146-150; entre paréntesis, costo 0,05 y sin costo):
- la llave roja, 39,3 por generación (44,5 y 42,5), con la semilla 5 en 14,8;
- las manzanas, 1,094 (0,987 y 0,993);
- la sensibilidad a la brújula, +0,095 (+0,111 y +0,108), y a la comida, +0,023 (+0,014 y +0,035);
- la edad, 1.017 ticks (1.008 y 1.046);
- la gen 1: S +0,060 · G −0,008 · P pegado 0,379 · P lejos 0,376 (con 0,05: +0,058 · −0,031 · 0,370 · 0,366).

### (b) La comida al doble en el fitness

**El criterio** (gens 146-150; sensibilidad a la comida · la llave roja por generación · la puerta por generación; en
negrita, donde NF cumple el 1):

| Semilla | Comida 20 (NF) | Referencia (N) | Línea base (NB) |
|---|---|---|---|
| 1 | **+0,0640** · 39,2 · 0 | +0,0215 · 46,6 · 0 | +0,0020 · 0,8 · 0 |
| 2 | **+0,0492** · 22,2 · 0 | +0,0281 · 43,8 · 0,4 | +0,0005 · 1,0 · 0 |
| 3 | **+0,0751** · 23,8 · 0 | +0,0182 · 38,4 · 0,4 | +0,0008 · 1,0 · 0 |
| 4 | +0,0058 · 37,8 · 0,4 | +0,0313 · 50,6 · 1,8 | +0,0006 · 1,4 · 0 |
| 5 | **+0,0313** · 21,4 · 0 | −0,0299 · 43,0 · 9,8 | −0,0024 · 1,6 · 0 |
| **Promedio** | **+0,0451** · 28,9 · 0,08 | +0,0138 · 44,5 · 2,48 | +0,0003 · 1,2 · 0 |

1. **Giran hacia la comida: 4 de 5** (≥ 0,02 y mayor que la línea base; pide 4; la 4, +0,006). En promedio da +0,0451,
   3,3 veces el de N. **Cumple.**
2. **Los que giran comen más que los de su generación:** el Spearman con las manzanas, mediana de las 121-150, da +0,099
   contra +0,041 de la línea base. **Cumple.** N da +0,102: esta medida ya la pasaba la referencia.
- **Guarda, la llave roja:** pasa la decisión 5 en 5 de 5, pero el promedio da 28,9 (pide al menos 40,0; N 44,5), y queda
  abajo del de N en las 5 semillas. **Cae.**
- **Guarda, la puerta:** pasa en 0 semillas (N, 2), y el promedio da 0,08 por generación (pide al menos 1,24). **Cae.**

**Veredicto (b): con `FITNESS_FOOD` en 20 comer queda aprendido, pero cuesta la llave y la puerta.**

**Se lee con:**
- **Contra N, por semilla:** +0,0425 · +0,0211 · +0,0569 · −0,0255 · +0,0612, arriba en 4 de 5. El promedio de NF queda
  por arriba del de N, así que el cambio se atribuye.
- **Lo que ve la selección** (Spearman con la sensibilidad a la comida dentro de cada generación; mediana del tramo de las
  5 semillas, y % de generaciones con r > 0):

| Gens | 1-30 | 31-60 | 61-90 | 91-120 | 121-150 |
|---|---|---|---|---|---|
| Comida 20, con las manzanas | +0,109 (78%) | +0,118 (87%) | +0,126 (81%) | +0,111 (79%) | +0,099 (74%) |
| Comida 20, con el fitness | +0,106 (78%) | +0,174 (86%) | **+0,128** (83%) | **+0,154** (78%) | **+0,142** (74%) |
| Referencia, con las manzanas | +0,117 (78%) | +0,127 (79%) | +0,074 (74%) | +0,109 (73%) | +0,102 (71%) |
| Referencia, con el fitness | +0,141 (80%) | +0,180 (78%) | +0,024 (56%) | +0,047 (57%) | +0,040 (60%) |
| Línea base, con las manzanas | +0,037 (65%) | +0,029 (55%) | +0,008 (51%) | +0,042 (63%) | +0,041 (68%) |
| Línea base, con el fitness | +0,014 (53%) | +0,010 (53%) | −0,014 (47%) | +0,002 (51%) | +0,012 (53%) |

  El cambio actúa por donde se esperaba: desde la 60, la selección sigue viendo el giro hacia la comida (de +0,13 a +0,15;
  en N, de +0,02 a +0,05).
- **Por ventana** (promedio de las 5 semillas: sensibilidad a la comida · la llave roja · la puerta · la comida comida de
  la disponible):

| Gens | 26-30 | 31-35 | 56-60 | 86-90 | 116-120 | 146-150 |
|---|---|---|---|---|---|---|
| Comida 20 | +0,026 · 60 · 0 · 94% | +0,034 · 4,0 · 0 · 95% | +0,052 · 9,5 · 0 · 98% | +0,060 · 17,1 · 0 · 99% | +0,060 · 26,9 · 0,3 · 94% | +0,045 · 28,9 · 0,1 · 95% |
| Referencia | +0,026 · 60 · 1,2 · 91% | +0,030 · 10,8 · 0,2 · 95% | +0,047 · 20,3 · 0,6 · 91% | +0,038 · 33,4 · 0,9 · 88% | +0,022 · 41,7 · 1,9 · 84% | +0,014 · 44,5 · 2,5 · 84% |
| Línea base | +0,001 · 60 · 0,3 · 27% | +0,001 · 1,2 · 0 · 31% | +0,002 · 0,6 · 0 · 29% | −0,001 · 0,8 · 0 · 29% | +0,001 · 1,0 · 0 · 27% | 0,000 · 1,2 · 0 · 33% |

  - **La sensibilidad no se pierde después de la 60** (+0,060 en las 86-90 y en las 116-120; N baja a +0,022). Al final
    baja algo (+0,045).
  - **La llave roja se aprende más lento desde el corte:** 4,0 · 9,5 · 17,1 · 26,9 · 28,9 (N: 10,8 · 20,3 · 33,4 · 41,7 ·
    44,5). Al final, la 1 y la 4 siguen subiendo (39,2 y 37,8), y la 2, la 3 y la 5 se quedan en ~22.
  - **Se comen casi todas:** desde el corte, del 94% al 99% de la disponible (N, del 84% al 95%).
- **Por etapa:** +0,046 en la etapa 0 y +0,043 en la 1 (N, +0,016 y +0,012).

**Se informan, sin criterio** (gens 146-150; entre paréntesis, la referencia y la línea base):
- las manzanas por 1.000 px, 0,715 (0,768 y 1,175), y por agente, 1,156 (0,987 y 0,382);
- el término de la comida, 15,79 (7,06 y 2,30);
- la sensibilidad a la brújula, +0,078 (+0,111 y −0,001), y la edad, 1.019 ticks (1.008 y 905);
- la cadena: 6 agentes con la llave dorada en las gens 31-150 (N, 351), y ninguno con la puerta de hierro ni el cofre;
- el golpe, en la etapa 1: S −0,680 · G −1,731 · P pegado 0,016 · P lejos 0,077 (N: +0,089 · −1,221 · 0,117 · 0,055).

**Lectura.**
1. **(a) Con 0,01, la puerta pasa el criterio del ítem 5 (4 de 5), pero el golpe no se condiciona** (ΔS en 2 de 5,
   −0,21), y en 3 de 5 semillas golpean en todos lados. Todo queda entre 0,05 y sin costo: la puerta, 3,6 (2,5 y 7,6); P
   lejos, 0,39 (0,05 y 0,61); de los que llegan golpea el 46% (23% y 83%); la llave dorada, 543 (351 y 2.056). El cofre, en
   ninguna semilla (sin costo, en 2).
2. **El costo es una perilla entre no golpear y golpear siempre, y ninguno de los tres valores condiciona el golpe.** De
   0,05 a 0, la puerta va de 2,5 a 3,6 y a 7,6, y el golpe en general y el de todos lados suben juntos. Con ninguno, S
   sube en 4 de 5. Lo condiciona la larga (ΔS +0,99, P pegado − P lejos +0,26), que tiene la llave desde que nace y pasa
   el 68% de los ticks en la etapa 1 (sin la llave, del 40% al 47%).
3. **Con 0,01, las semillas se parten:** dos casi no golpean y abren poco, y tres golpean en todos lados. De esas tres, dos
   abren la puerta y la otra, la 5, nunca aprendió bien la llave roja. El costo chico no fija un comportamiento.
4. **(b) Con la comida al doble, comer queda aprendido por la decisión 6** (4 de 5, +0,045, 3,3 veces la referencia), y por
   donde se esperaba: desde la 60, la selección sigue viendo el giro hacia la comida. Pero la llave roja se aprende más
   lento (28,9 contra 44,5, abajo en las 5) y la puerta no pasa (0 de 5). También giran menos hacia la brújula (+0,078
   contra +0,111).
5. **Comer y la llave compiten en el fitness:** el término de la comida pasó de 7 a 16, al lado de ~48 de acercarse, y lo
   que gana la comida lo pierde la llave. Y comer da poco más: ya se comían el 84% de la disponible, y con 20, el 95%
   (LEC-022).
6. **En (a), un valor intermedio dio un resultado intermedio,** no lo mejor de los dos extremos.

**Qué sugiere** (lo decide Fer):
- **La referencia (paso 3).** Con el criterio fijado, 0,01 no es candidata. Las tres opciones, con sus números (gens
  146-150; la cadena, en las 31-150):

  | Costo de golpear | La puerta (ítem 5) | P lejos (golpe en todos lados) | ΔS contra 0,05 | Llave dorada · puerta de hierro · cofre |
  |---|---|---|---|---|
  | 0,05 (la vigente) | 2,5 por generación, 2 de 5 | 0,05 | — (+0,13) | 351 · 0 · 0 |
  | 0,01 | 3,6, 4 de 5 | 0,39 (3 semillas, arriba de 0,5) | 2 de 5 (−0,21) | 543 · 2 · 0 |
  | 0 | 7,6, 5 de 5 | 0,61 | 3 de 5 (+0,64) | 2.056 · 21 · 7 |

  **Recomiendo sin costo (0) como referencia nueva.** Con ninguno de los tres se condiciona el golpe, así que 0,01 no da
  nada a cambio de la puerta y la cadena que pierde. Sin costo, la puerta pasa la decisión 5 en 5 de 5 (el paso 3 quedaría
  ✅, con la medida independiente: de los que llegan golpea el 83% y la abre el 61%), y la cadena llega al cofre. Lo
  aprendido para la puerta sería golpear siempre, y así se escribe. Va con `pesos=`: el valor por defecto de `config.py`
  no cambia (eso sería la decisión 14 de [Modo guiado y modo autónomo](../specs/done/MODO_GUIADO_Y_AUTONOMO.md), y lo decide
  Fer aparte). Con esa referencia, los pasos 4 a 6 se miden sobre los 10 CSV publicados de sin costo, sin corridas.
- **Si Fer quiere que golpeen en la puerta y no en todos lados, el costo no lo da.** Lo que podría darlo, sin medir: que
  golpear al aire cueste y golpear algo golpeable (una puerta, el cofre, un árbol) no. Así, golpear en todos lados se paga y
  golpear en la puerta no. Es código, con un switch apagado por defecto y sus tests (decisión 7). Una trampa: hoy el costo
  se cobra en el agente antes de que `main.py` pruebe qué golpea (los `_try_*`). Queda en
  [mejoras futuras](../product/mejoras_futuras.md).
- **Comer:** 20 no va a la referencia, porque las guardas caen. Comer se aprende cuando la selección lo ve, pero le saca
  a la llave. Dos caminos:
  - un valor intermedio (`FITNESS_FOOD` en 15), que por lo visto en (a) probablemente dé algo intermedio;
  - seguir la cadena primero y volver a comer con la referencia nueva. Comer es el único paso que compite con los otros en
    el fitness: se ajusta mirando todos juntos.

  Recomiendo el segundo.

**Decidido por Fer (2026-11-22):** la referencia nueva es **sin costo de golpear**, la corrida de [el costo](#costo-golpe)
(`results/medicion_costo_golpe_20261121/`, con sus SHA-256 publicados), con `HIT_ENERGY_COST:0` en `pesos=`. El valor por
defecto de `config.py` no cambia. Comer se retoma después de la cadena, con la referencia nueva. Esa referencia no tiene
línea base sin evolución propia: la publicada es con costo, y sin costo los agentes al azar viven más y pueden llegar a más.
La corre la próxima sesión ([el spec](../specs/done/PUZZLE_SOLOS.md)).

---

<a id="cadena-sin-costo"></a>
## Los pasos 3 a 6 en la referencia sin costo, contra su línea base sin costo (2026-11-22)

**La pregunta** (sesión 4 del spec [Que aprendan el puzzle solos](../specs/done/PUZZLE_SOLOS.md)): con la referencia
vigente, sin costo de golpear (decidida por Fer el 2026-11-22, en [la sección anterior](#costo-chico-comida20)), ¿qué pasos
de la cadena cumplen el criterio común (la decisión 5 del spec) contra su propia línea base sin evolución? La puerta de
madera pasó contra la línea base publicada, que es con costo: sin costo, los agentes al azar golpean gratis y viven más, y
pueden abrir más. La llave dorada, la puerta de hierro y el cofre nunca se midieron con el criterio. Medición de una
sesión; sin cambios en la simulación ni en `medir_puerta.py`.

**Diseño.** Una sola corrida nueva, la línea base sin evolución de la referencia (NB0). Es la línea base publicada (NB,
`results/medicion_sin_llave_20261120/`) con `HIT_ENERGY_COST:0`, lo único que cambió la referencia. Además lleva los pesos
de la referencia, que sin evolución cambian solo la columna del fitness (no hay selección), y `sens-golpe`, que solo suma
columnas. Sin selección no hay cruce: va sin `cruce=`.
- **La referencia (N0)** es la corrida de [el costo](#costo-golpe), en `results/medicion_costo_golpe_20261121/`, y no se
  corre otra vez. Antes de escribir esto, sus 10 CSV dieron el SHA-256 publicado (`analizar_comida.py ... prueba`,
  "errores: 0").
- **NB, la línea base con costo,** se informa sin criterio: cuánto cambia la línea base con el costo en 0.

**La corrida** (semillas 1 a 5, las 5 a la vez con `python -u`, lanzadas a las 14:50, antes de escribir este criterio y
sin leer nada de ellas): `medir_puerta.py . results/medicion_base_sin_costo_20261122 S sin_evolucion 150 acercarse
deslizar fortalezas-moviles curriculo=30 sens-etapa0 sens-golpe
pesos=FITNESS_ACERCARSE:40,FITNESS_EXPLORATION:0,FITNESS_ANTI_CIRCLE:0,HIT_ENERGY_COST:0`.

**Qué se mide** (gens 146-150, del `corrida_*.csv` de `main.py`, promedio por generación, la misma cuenta en N0 y en NB0):
el paso 3, `agentes_puerta_madera`; el 4, `agentes_llave_dorada`; el 5, `agentes_puerta_hierro`; el 6, `agentes_cofre`.
Cuentan los agentes que llegaron al menos a ese paso; desde la 31 nadie nace con nada, así que en la ventana todo es
logrado.

**Criterio, fijado antes de leer la línea base** (la decisión 5; por semilla, N0 contra NB0 de la misma semilla; LEC-018).
Cada paso, por separado:
- **Pasa** si en 4 de 5 semillas N0 tiene al menos 1 agente por generación que da el paso (promedio de las 146-150, el
  tamaño mínimo de la decisión 5) y más que NB0 (un empate no cuenta). Con menos de 1 por generación no pasa, sea cual
  sea la línea base.
- **Lo esperado,** sin decidir: el paso 3, probablemente (N0, 9,8 · 10,2 · 3,2 · 6,0 · 8,8 por generación; con costo, NB
  tenía la llave de 0,8 a 1,6 por generación y no puede abrir más puertas que eso). El 4, sin decidir: 2.056 agentes en
  las 31-150, pero 11 en la semilla 3. El 5 y el 6, muy probablemente no, por el tamaño mínimo: 21 y 7 agentes en las
  31-150, en las 5 semillas juntas.
- **Se lee con la medida independiente** (decisión 5):
  - **El paso 3, "En la puerta"** (la cuenta de [golpear en la puerta](#sens-golpe)): de los que tienen la llave y llegan
    a 25 px de la puerta, la parte que golpea ahí y la que la abre, N0 contra NB0, todas las semillas juntas. N0: llegan
    el 29%, golpean el 83% y la abren el 61%. Acompaña si la parte que la abre es más alta en N0. Sin costo, la red al
    azar ya golpea en ~38% de los ticks (P lejos de la gen 1, 0,384): si NB0 golpea en la puerta casi como N0, lo que N0
    aprendió para la puerta es llegar con la llave, no golpear ahí. Se informan P pegado y P lejos de NB0.
  - **Los pasos 4 a 6, por 1.000 px:** los agentes por generación divididos por `distancia_prom` × 1.000, la cuenta de la
    llave roja en [sin la llave dada](#sin-la-llave-dada), N0 contra NB0 por semilla. Separa dar el paso de caminar más.
    Acompaña si N0 queda arriba en las semillas que pasan. Si NB0 da 0, no agrega nada a la cuenta, y se anota.
  - Si un paso pasa el criterio y su medida no acompaña, se anota así y lo decide Fer.
- **Por ventana** (26-30, 31-35, 56-60, 86-90, 116-120 y 146-150), cada paso en N0 y en NB0: la puerta sin costo no es
  estable al final (13,5 y 7,6 por generación en las dos últimas ventanas). El veredicto es el de las 146-150, como en los
  otros pasos; si en las 116-120 da otro, se anota.
- **Se informan, sin criterio:**
  - **el embudo,** para la decisión 7 de los pasos que no pasen: de los que dan cada paso, la parte que da el siguiente,
    en las 31-150 y en las 146-150, en N0 y en NB0;
  - **la llave roja,** con la misma cuenta: el paso 2 quedó ✅ con la referencia anterior, y su estado no cambia acá (se
    vuelve a mirar en la corrida final);
  - **NB0 contra NB:** la llave roja, la puerta, la edad y los ticks golpeando.

**Controles en la tanda.**
- Las 5 corridas terminan con `MEDICION inconsistencias=0 filas=9000` (las 5 líneas contadas, LEC-017).
- Los logs dicen `CURRICULO_HASTA_GENERACION=30` y `PESOS {..., 'HIT_ENERGY_COST': 0.0}`, y la columna `pesos` de
  `agentes_*.csv` termina en `HIT_ENERGY_COST:0` en todas las filas.
- **El costo fue 0** (LEC-010): `ENERGIA_GOLPE` da 0 por tick golpeando y sin golpear.
- **La gen 1 es la de la referencia:** la misma población inicial, el mismo mundo y los mismos pesos, así que la fila de la
  gen 1 del `corrida_*.csv` de NB0 es la de N0 salvo la columna `evolucion`. Con las publicadas (NB contra la referencia
  con costo), la gen 1 coincide salvo `evolucion` y el fitness, porque NB no lleva los pesos.
- `etapa_inicial` es 1 en las gens 1-30 y 0 en las 31-150.
- En cada generación, en N0 y en NB0, `agentes_puerta_madera` es la suma de `abrio`, y `agentes_llave_dorada`,
  `agentes_puerta_hierro` y `agentes_cofre`, los agentes con `etapa` ≥ 3, 4 y 5 de `agentes_*.csv`.

**El script.** Uno nuevo, `mediciones/analizar_cadena.py`, con las funciones de los anteriores (que no cambian). Se prueba
antes de leer NB0, con NB en su lugar: tiene que dar lo publicado (la puerta de N0, 9,8 · 10,2 · 3,2 · 6,0 · 8,8 por
generación; en las 31-150, la llave dorada de N0, 575 · 317 · 11 · 290 · 863, la puerta de hierro 21 y el cofre 7, y los
de NB, 0 · 0 · 0 · 1 · 0, 0 y 0; la llave roja de NB, 1,16 por generación y 3,6 por 1.000 px; "En la puerta" de N0,
29% · 83% · 61%) y los controles de lo publicado, con 0 errores.

**Tiempo:** las 5 a la vez, ~1 h 30 min.

**Cómo se corrió.** Las 5 a la vez con `python -u`, el 2026-11-22 de 14:50 a 15:34 (44 min). La salida, en
`results/medicion_base_sin_costo_20261122/` (fuera del repo). Las tablas, con `python mediciones/analizar_cadena.py
results/medicion_costo_golpe_20261121 results/medicion_base_sin_costo_20261122 results/medicion_sin_llave_20261120`. Antes
de que terminara la tanda, el script se probó con NB en el lugar de NB0 (`... results/medicion_sin_llave_20261120
results/medicion_sin_llave_20261120`): dio lo publicado, que controla solo, y 0 errores.

**Controles, hechos** (0 errores en el script):
- **Las 5 líneas `MEDICION inconsistencias=0 filas=9000`,** contadas.
- Los logs dicen `CURRICULO_HASTA_GENERACION=30` y `PESOS {..., 'HIT_ENERGY_COST': 0.0}`, y la columna `pesos` termina en
  `HIT_ENERGY_COST:0` en todas las filas.
- **El costo fue 0:** `ENERGIA_GOLPE` da 0,000000 por tick golpeando y sin golpear, en 3,2 a 3,3 millones de ticks
  golpeando por corrida (el 35% y el 36% de los ticks contados).
- **La gen 1 es la de la referencia:** la fila de la gen 1 de NB0 es la de N0 salvo `evolucion`, 5 de 5. En la prueba, la
  de NB es la de la referencia con costo salvo `evolucion` y el fitness, 5 de 5.
- `etapa_inicial` es 1 en las gens 1-30 y 0 en las 31-150, y los `agentes_*` son la suma de `abrio` y los agentes con su
  `etapa`: 0 diferencias en N0 y en NB0.
- N0 y NB dan su SHA-256 publicado, archivo por archivo.

<details><summary>SHA-256 de las 5 corridas (se regeneran con medir_puerta.py ... sin_evolucion ... HIT_ENERGY_COST:0 desde el commit de esta sesión)</summary>

| Semilla | Línea base sin costo, `corrida_*.csv` | Línea base sin costo, `agentes_*.csv` |
|---|---|---|
| 1 | `485981540f2731725c5c7537f07499107a15dabddfcfb09c33bb468899afc061` | `186aa93a610f34e8eca20192a7328d939ad11e68eae59a3688b76fd65c20c0e1` |
| 2 | `b1befc2871d4476d0528380f1739cf8a8e21d572fdccc8a44ed4a959d005fde1` | `7d24d743d58f5524b915de08786b3d4c4c43daaa6b7dd3e6d11650eb8f660038` |
| 3 | `11c03da69cf847957a99d4a8b4fa23f073794fea86a3bb3a149a0d1205cbfc04` | `6045fd6d8fb715d9d1b8e7b5295ce9b1172a4631d9c3710f3f34c94a9df269bb` |
| 4 | `8e791c066f67cdf6e5e205a33a48602042212d9ed91a7969e9734ed7042ac34d` | `6453635300cafed93990d7e8b491473368e51b9addd9657b6801a46dcf34856e` |
| 5 | `e0e7c44a2a73187a7f08e0effae7705fad3b5d28e879bed004d9d8d2ec230eed` | `3493396351de6b522300dc3d6ccc5c8e72962c22edfce6a802e56590d035709d` |

</details>

**El criterio** (gens 146-150; agentes por generación que dan el paso, N0 · NB0; en negrita, donde N0 cumple):

| Semilla | Puerta de madera | Llave dorada | Puerta de hierro | Cofre |
|---|---|---|---|---|
| 1 | **9,8** · 0,2 | **6,0** · 0 | 0 · 0 | 0 · 0 |
| 2 | **10,2** · 0 | **5,0** · 0 | 0 · 0 | 0 · 0 |
| 3 | **3,2** · 0 | **1,4** · 0 | 0,2 · 0 | 0 · 0 |
| 4 | **6,0** · 0 | **3,0** · 0 | 0,4 · 0 | 0,4 · 0 |
| 5 | **8,8** · 0 | **4,6** · 0 | 0,2 · 0 | 0 · 0 |
| **Promedio** | 7,60 · 0,04 | 4,00 · 0 | 0,16 · 0 | 0,08 · 0 |
| **El criterio** (pide 4 de 5) | **5 de 5: pasa** | **5 de 5: pasa** | 0 de 5: no pasa | 0 de 5: no pasa |

- **El paso 3, la puerta de madera, pasa: 5 de 5.** Sin costo, la línea base abre 0,04 por generación (1 agente en la
  ventana, en la semilla 1); con costo, 0. Por 1.000 px, N0 da 7,30 · 6,80 · 2,20 · 4,28 · 7,25 y NB0, 0,57 en la semilla
  1 y 0 en las otras.
- **El paso 4, la llave dorada, pasa: 5 de 5.** La medida por 1.000 px acompaña (N0, 4,47 · 3,34 · 0,96 · 2,14 · 3,79),
  pero no agrega nada: NB0 da 0 en las 5.
- **Los pasos 5 y 6 no pasan:** ninguna semilla llega a 1 agente por generación. La puerta de hierro llega a 0,4 como
  máximo, y el cofre, a 0,4 en la semilla 4.

**En la puerta,** la medida independiente del paso 3 (gens 146-150, todas las semillas; los que tienen la llave):

| | Con la llave, por generación | Llegan a 25 px | De los que llegan, golpean ahí | De los que llegan, la abren |
|---|---|---|---|---|
| N0 | 42,5 | 29% (313) | 83% (261) | 61% (190) |
| NB0 | 1,2 | 3% (1) | 100% (1) | 100% (1) |
| NB (con costo) | 1,2 | 0% (0) | — | — |

- **Como se fijó, no acompaña:** la parte que la abre es más alta en NB0, 100% contra 61%. Pero el 100% es un solo agente:
  de los 31 con la llave en la ventana, llega 1, que golpea y la abre. No dice nada, y la regla que lo evita va a LEC-024.
- **Lo que sí se puede comparar:**
  - **llegar:** de los que tienen la llave, llega a la puerta el 29% en N0 contra el 3% en NB0 (1 de 31);
  - **la red:** en N0 golpearía en el 69% de los ticks pegada a la puerta y en el 61% lejos (P pegado 0,693 · P lejos 0,614).
    En NB0, en el 37% y el 35% (0,370 · 0,352, en 31 filas con la llave), lo mismo que en la etapa 0 (0,345 · 0,347, en
    1.500 filas) y que en la gen 1 (0,382 · 0,384). N0 golpea casi el doble que el azar, cerca y lejos.

**Por ventana** (agentes por generación, promedio de las 5 semillas):

| Gens | 26-30 | 31-35 | 56-60 | 86-90 | 116-120 | 146-150 |
|---|---|---|---|---|---|---|
| Puerta de madera, N0 | 3,56 | 2,76 | 2,64 | 8,60 | 13,48 | 7,60 |
| Puerta de madera, NB0 | 0,16 | 0,04 | 0 | 0 | 0,04 | 0,04 |
| Llave dorada, N0 | 2,16 | 2,16 | 1,40 | 4,76 | 8,36 | 4,00 |
| Llave dorada, NB0 | 0,04 | 0 | 0 | 0 | 0 | 0 |
| Puerta de hierro, N0 | 0,12 | 0 | 0,20 | 0,16 | 0,16 | 0,16 |
| Cofre, N0 | 0 | 0 | 0 | 0,08 | 0,04 | 0,08 |

NB0 da 0 en la puerta de hierro y el cofre en todas las ventanas. En las 116-120, la puerta y la llave dorada pasan en 4 de 5
(la semilla 3, con 0,4 y 0): el veredicto no cambia. La llave dorada sube y baja con la puerta.

**El embudo** (sin criterio; agentes que dan cada paso, sumados en las 5 semillas; entre paréntesis, la parte de los del
paso anterior):

| | Llave roja | Puerta de madera | Llave dorada | Puerta de hierro | Cofre |
|---|---|---|---|---|---|
| N0, gens 31-150 | 17.918 | 3.881 (22%) | 2.056 (53%) | 21 (1%) | 7 (33%) |
| N0, gens 146-150 | 1.063 | 190 (18%) | 100 (53%) | 4 (4%) | 2 (50%) |
| NB0, gens 31-150 | 652 | 9 (1%) | 3 (33%) | 0 | 0 |
| NB, gens 31-150 | 615 | 4 (1%) | 1 (25%) | 0 | 0 |

**La cadena se corta en la puerta de hierro:** de los que tienen la llave dorada, la abre el 1% (en la ventana, 4 de 100).
Hasta ahí, de los que abren la puerta de madera, el 53% agarra la llave dorada, igual en toda la corrida y en la ventana. La
puerta de hierro pide 3 golpes con `DOOR_HIT_COOLDOWN` (90 ticks) entre golpe y golpe, a menos de 25 px de su centro (la de
madera, 2). Por semilla, en las 31-150, la abren 4 · 0 · 1 · 6 · 10 agentes, y el cofre, 3 · 0 · 0 · 4 · 0.

**Se informan, sin criterio** (gens 146-150):
- **La llave roja sigue pasando con la referencia nueva:** 5 de 5, 42,5 contra 1,24 por generación (34 veces), y 9,1 veces
  por 1.000 px (31,1 contra 3,4).
- **NB0 contra NB, lo que cambia la línea base sin costo:** vive más (1.032 ticks contra 905), agarra la llave roja casi
  igual (1,24 contra 1,16 por generación; 652 contra 615 en las 31-150) y abre 9 puertas en las 31-150 (con costo, 4). Las
  manzanas, 0,391 contra 0,382. Golpea en el 35-36% de los ticks contados (NB se corrió antes de `ENERGIA_GOLPE`).

**Lectura.**
1. **La puerta de madera y la llave dorada pasan contra la línea base sin costo,** en 5 de 5 semillas: 7,6 y 4,0 por
   generación contra 0,04 y 0. Sin costo, la línea base vive más, pero sin aprender no llega a la puerta: de los 31 con la
   llave en la ventana, llega 1.
2. **Lo aprendido para la puerta es llegar con la llave y golpear siempre.** Llegan nueve veces más que al azar (29% contra
   3%), y la red golpea casi el doble que al azar, pegada y lejos por igual. La medida fijada antes, la parte que la abre de
   los que llegan, no acompaña por la letra (61% contra 100%), pero ese 100% es un solo agente.
3. **La llave dorada viene con la puerta:** la agarra la mitad de los que abren la puerta, en toda la corrida.
4. **La cadena se corta en la puerta de hierro:** la abre el 1% de los que tienen la llave dorada. El cofre está detrás.
5. **La llave roja sigue pasando con la referencia nueva** (5 de 5, 34 veces su línea base).

**Qué sugiere** (lo decide Fer):
- **El paso 3, ✅,** escribiendo lo aprendido como es: llegar con la llave y golpear siempre. La medida independiente fijada
  no acompaña por un solo agente; las dos que se pueden comparar (cuántos llegan, cuánto golpea la red) sí.
- **El paso 4 queda ✅ por el criterio fijado,** sin decisión de Fer: pasa, y su medida acompaña, aunque sin agregar (NB0 en
  0). Lo que agrega, sin criterio, es el embudo: la mitad de los que abren la puerta agarra la llave dorada.
- **El paso 5, la puerta de hierro, sigue la decisión 7: medir dónde se traba antes de cambiar nada.** `medir_puerta.py`
  mide la puerta de madera en la etapa 1, y la de hierro es la etapa 3. Haría falta un argumento nuevo que mida en la etapa 3
  lo mismo que en la 1: la distancia a la puerta al empezar la etapa y la mínima, los ticks a 25 px, los ticks golpeando
  ahí, cada golpe y qué lo frenó, y cuánto le queda de la generación al agarrar la llave dorada. Con él se corre otra vez la
  referencia (5 corridas, ~1 h 30 min). Su `corrida_*.csv` tiene que dar el SHA-256 publicado, porque medir no cambia la
  corrida. Diría si no llegan, si llegan sin tiempo o si llegan y no completan los 3 golpes.

**Decidido por Fer (2026-11-22):** el paso 3 queda ✅, con lo aprendido escrito como es: llegar con la llave y golpear
siempre, no golpear en la puerta. La medida independiente fijada queda anotada como no acompaña, por un solo agente de la
línea base.

<a id="medicion-puerta-hierro"></a>
## Dónde se traba la puerta de hierro, en la referencia sin costo (2026-11-22)

**La pregunta** (sesión 5 del spec [Que aprendan el puzzle solos](../specs/done/PUZZLE_SOLOS.md), decisión 7): la
cadena se corta en la puerta de hierro. De los que tienen la llave dorada, la abre el 1% (21 de 2.056 en las 31-150,
[la cadena sin costo](#cadena-sin-costo)). ¿Dónde se traba? Hay cuatro respuestas posibles: no llegan, llegan sin
tiempo, llegan y no golpean, o golpean y no completan los 3 golpes. **Es un diagnóstico dentro de N0, sin contraste con
la línea base:** la línea base sin costo tiene 3 llaves doradas en las 31-150 (LEC-024). Medición de una sesión, sin
cambios en la simulación.

**Diseño.** Se corre la referencia (N0) otra vez, con un argumento nuevo de `medir_puerta.py`, `hierro`. Mide en la
etapa 3 lo que hoy se mide en la 1 para la puerta de madera, en columnas propias de `agentes_*.csv` que empiezan con
`h_` (el detalle, en el docstring):
- el tick del primer act con la llave dorada;
- la distancia al centro de la puerta de hierro ahí y la mínima;
- los ticks en la etapa 3, a menos de 25 px y golpeando (en todos lados y ahí);
- cada golpe a menos de 25 px: si contó, con su tick, o qué lo frenó (el cooldown del agente o los 90 ticks de la
  puerta);
- entre golpe y golpe: los ticks a menos de 25 px con el cooldown cumplido (y de esos, golpeando) y los ticks a 25 px o
  más.

`geometria_*.csv` suma la puerta de hierro:
- lo libre a menos de 25 px, con la cuenta de la de madera;
- un **seguidor de brújula perfecto** que arranca en la llave dorada, con la puerta de madera abierta y la de hierro
  cerrada. Avanza 1.000 pasos de 3 px derecho al centro de la puerta, como hoy y deslizando, y da la distancia mínima y
  el primer paso a menos de 25 px.

Medir no cambia la corrida: cada predicción de un golpe va contra `MEDICION inconsistencias`, y también los golpes
contados contra los del agente.

**Probado antes de lanzar,** con las cuatro corridas cortas: las tres de siempre (semilla 1 con la condición de la larga,
3 generaciones; semilla 2 sin evolución con `acercarse deslizar fortalezas-moviles curriculo=1`, 3; semilla 3 con la
condición, `curriculo=2 sens-etapa0 sens-golpe`, 4) y la semilla 5 con el comando de la referencia, 6 generaciones.
- **Sin el argumento,** los 12 CSV dan el mismo SHA-256 que con el `medir_puerta.py` de ca43455.
- **Con el argumento,** los `corrida_*.csv` son los mismos, y los `agentes_*.csv` y `geometria_*.csv` sin las columnas
  nuevas (17 y 8), también.
- El `corrida_*.csv` de la semilla 5 da el prefijo publicado de N0 (6 filas).
- Las 8 corridas terminan con 0 inconsistencias.
- En la semilla 5, el agente de la gen 5 con la llave dorada la agarra en el tick 959. Le quedan 180 ticks, golpea en
  los 180 y queda a 276 px de la puerta (empezó a 293).

**Visto en la prueba, antes de escribir el criterio:** en los 6 mapas de la semilla 5, el seguidor no llega a la puerta
de hierro, ni como hoy ni deslizando: queda a 268-784 px. La llave dorada está adentro de la fortaleza chica, y su única
salida es la puerta de madera, en la pared sur. Lo libre a menos de 25 px de la puerta de hierro es igual que en la de
madera (16,25 px y 235 px², en los 6). El criterio de abajo no depende de esto. Lo que agrega el seguidor se lee
después, como lectura de "no llegan".

**La corrida** (semillas 1 a 5, las 5 a la vez, con `python -u`): `medir_puerta.py . results/medicion_hierro_20261122 S
evolucion 150 acercarse deslizar fortalezas-moviles curriculo=30 sens-etapa0 sens-golpe cruce=0.2
pesos=FITNESS_ACERCARSE:40,FITNESS_EXPLORATION:0,FITNESS_ANTI_CIRCLE:0,HIT_ENERGY_COST:0 hierro`.

**Qué se mira, fijado antes de lanzar** (gens 31-150, las 5 semillas juntas; en las 146-150, ~100 agentes con la llave
dorada, se informa). Cada agente × generación con la llave dorada y ticks en la etapa 3 va a un solo grupo, en este
orden:
1. **la abren** (etapa ≥ 4);
2. **no llegan:** nunca a menos de 25 px del centro;
3. **llegan sin tiempo:** al llegar les quedan (edad − tick de llegada) menos de los 181 ticks que piden 3 golpes con
   90 entre golpe y golpe;
4. **llegan y no golpean ahí;**
5. **golpean ahí y no cuenta ninguno** (los frena un cooldown);
6. **no completan:** cuentan 1 o 2 golpes.

**Dónde se traba** es el grupo con más agentes de los que no la abren; si otro tiene al menos la mitad que ese, se traba
en los dos. Si en las 146-150 da otro, se anota. La puerta de madera va con la misma cuenta en la misma corrida (los que
tienen la llave roja; 2 golpes, 91 ticks), para comparar.

**Qué diría cada resultado** (lo que se sugiere después lo decide Fer):
- **No llegan:** se lee con la distancia mínima, con el camino hecho y con el seguidor. Si el seguidor tampoco llega y
  los agentes quedan donde queda él, siguen la brújula y la fortaleza chica los frena: la brújula apunta a través de la
  pared. Si el seguidor llega y ellos no, no siguen la brújula en la etapa 3.
- **Sin tiempo:** agarran la llave dorada tarde. Se lee con lo que les queda al agarrarla, contra lo que tarda el
  seguidor más 181.
- **No golpean ahí:** se lee con la parte de los ticks en que golpean, en la etapa 3 contra la 1.
- **No cuenta ninguno:** se lee con qué los frena (el cooldown del agente o el de la puerta).
- **No completan:** se lee con lo que pasa entre golpe y golpe: se les acabó el tiempo (el cooldown del último golpe
  pasa después de su último tick), se fueron (con otra oportunidad, nunca estuvieron a 25 px con el cooldown cumplido) o
  estuvieron listos y no golpearon. Con 3 golpes hay dos esperas de 90 ticks; con la de madera, una.

**Controles en la tanda:**
- las 5 líneas `MEDICION inconsistencias=0 filas=9000`, contadas (LEC-017);
- los `corrida_*.csv` dan el SHA-256 publicado de N0, y los `agentes_*.csv` sin las columnas `h_`, el suyo;
- los `geometria_*.csv` sin las columnas `h_` dan los de N0, que no estaban publicados y van en la tabla de abajo;
- los logs dicen `CURRICULO_HASTA_GENERACION=30` y `PESOS {..., 'HIT_ENERGY_COST': 0.0}`, y `ENERGIA_GOLPE` da 0;
- por agente: con ticks en la etapa 3, etapa ≥ 3 y tick de la llave; etapa ≥ 4 si y solo si 3 golpes; sin ticks, nada
  medido. Los que agarran la llave en el último tick no tienen ticks en la etapa 3, y se cuentan;
- en cada generación, `agentes_puerta_hierro` es la cantidad con etapa ≥ 4.

<details><summary>SHA-256 de los geometria_*.csv de N0 (results/medicion_costo_golpe_20261121), para el control</summary>

| Semilla | `geometria_*.csv` |
|---|---|
| 1 | `5d72c5c2c65f830a1dc4ed99fed537d82c70d6d9d4c9896f205bbb8d10227d00` |
| 2 | `8aa0200da076fd9982e1e9c6a9dc8beb2067e1a5138d24b9b4b094fba5a0b4d6` |
| 3 | `8fa615c87ec5a51e62a543b8f5afc0a21b7881ce90b8948308c8903329f8dcab` |
| 4 | `ca45eab59ab9cd47882d71cfc17a8c96e15c25c23a1c6756a181b02a72afd933` |
| 5 | `e7a1fd772fe48efdd910e466515a2a71322739211e2a5ee84d367efa63182170` |

</details>

**El script.** Uno nuevo, `mediciones/analizar_hierro.py`. Se prueba antes de leer la tanda, con la carpeta de N0 en
su lugar (sin las columnas `h_`): tiene que dar lo publicado (en las 146-150, "En la puerta" de N0, 29% · 83% · 61%; en
las 31-150, la llave dorada 575 · 317 · 11 · 290 · 863, la puerta de hierro 4 · 0 · 1 · 6 · 10 y el cofre 3 · 0 · 0 ·
4 · 0) con 0 errores.

**Tiempo:** las 5 a la vez, ~1 h 30 min.

**Cómo se corrió.** Las 5 a la vez con `python -u`, el 2026-11-22 de 17:29 a 18:51 (1 h 22 min). La salida, en
`results/medicion_hierro_20261122/` (fuera del repo). Las tablas, con `python mediciones/analizar_hierro.py
results/medicion_hierro_20261122 results/medicion_costo_golpe_20261121`. Antes de leer la tanda, el script se probó con N0
en los dos lugares: dio lo publicado, que controla solo, y 0 errores. Después de leerla se le sumaron dos cuentas sin
criterio, el avance de los que no llegan y la recta a la puerta (abajo); la prueba con N0 sigue dando 0 errores.

**Controles, hechos** (0 errores en el script):
- **Las 5 líneas `MEDICION inconsistencias=0 filas=9000`,** contadas.
- **Medir no cambió la corrida:** los 5 `corrida_*.csv` dan el SHA-256 publicado de N0; los `agentes_*.csv` sin las 17
  columnas `h_`, el suyo; y los `geometria_*.csv` sin las 8, los de la tabla de arriba.
- Los logs dicen el currículo y los pesos, y `ENERGIA_GOLPE` da 0,000000 por tick golpeando y sin golpear (de 2,1 a 7,9
  millones de ticks golpeando por corrida).
- **Por agente, 0 diferencias:** con ticks en la etapa 3, etapa ≥ 3 y tick de la llave; etapa ≥ 4 si y solo si 3 golpes;
  sin ticks, nada medido. 3 agentes agarran la llave dorada en el último tick y no tienen ticks en la etapa 3: por eso son
  2.053 y no los 2.056 publicados.
- En cada generación, `agentes_puerta_hierro` es la cantidad con etapa ≥ 4.
- Lo publicado de N0 sale igual: "En la puerta" (29% · 83% · 61%) y la cadena de las 31-150.

<details><summary>SHA-256 de la tanda (se regenera con medir_puerta.py ... HIT_ENERGY_COST:0 hierro desde el commit de esta sesión; los corrida_*.csv son los de N0)</summary>

| Semilla | `agentes_*.csv` | `geometria_*.csv` |
|---|---|---|
| 1 | `6be85ffc6fecb3d6ec10d86c388794016daed4030a9d102335572373bdb2d656` | `36a5acd133bf4f9d70532865fec1d1706cfc8eb74b36bdcea2b6389dd36ac540` |
| 2 | `4006a4a4d195be597f191561c017ac66a5849ae7e62a0a47be717e55d426e07b` | `87e5a2da42ebf01435ac5f8d5b2938494792f611b6b36d797ba81340d9c38497` |
| 3 | `0b3c822201a17f093a1b468c5e2e83cad6d51601317db030938b73ef0f408709` | `a8948e4d2673bf753db7f4096d7856a2a1c6004a0aaccaff1cace9f9d1fa1cd6` |
| 4 | `58f22783bfb7c5028b193ff0794800c48dd4493e04ca2e3f72891687bddabe29` | `f6d65e06176ae88292b4b7d61b3990054477510e4ed53b46cdaf14da4b633f83` |
| 5 | `2f1b74c7683814c1006cef2f04005e5f089219dca867a1dd0bb6bba29bc44c4e` | `e95fe67702e205b0b4224f3fef73e716721fb46dc11c4d35bd11a5fde17ff1ea` |

</details>

**Dónde se traba** (gens 31-150, las 5 semillas juntas; cada agente × generación con la llave y ticks en la etapa, en un
solo grupo; entre paréntesis, la parte de los que tienen la llave):

| | Puerta de madera (2 golpes, 91 ticks) | Puerta de hierro (3 golpes, 181 ticks) |
|---|---|---|
| Con la llave | 17.913 | 2.053 |
| La abren | 3.881 (22%) | 21 (1%) |
| **No llegan a 25 px** | **11.736 (66%)** | **2.024 (99%)** |
| Llegan sin tiempo | 404 (2%) | 7 (0,3%) |
| Llegan y no golpean ahí | 753 (4%) | 0 |
| Golpean ahí y no cuenta ninguno | 6 (0%) | 0 |
| No completan | 1.133 (6%) | 1 (0%) |
| **Se traba en** | no llegan: el 84% de los que no la abren | no llegan: el 99,6% de los que no la abren |

- **En la de hierro, las 5 semillas se traban en lo mismo:** no llegan 568 · 317 · 10 · 284 · 845, y la abren 4 · 0 · 1 ·
  6 · 10. Ningún otro grupo llega a la mitad.
- **En las 146-150 da lo mismo:** de 100 con la llave dorada, la abren 4 y no llegan 96. En la de madera, de 1.063, la
  abren 190 (18%) y no llegan 750 (71%; el 86% de los que no la abren).

**Los que llegan a la puerta de hierro, la abren** (gens 31-150): llegan 29 y la abren 21. De los otros 8, 7 llegan sin
tiempo y 1 se va después del primer golpe (613 ticks lejos). Ahí golpean en el 98% de los ticks (en la de madera, el 55%).
Los 73 golpes que contaron esperaron 4.068 ticks al cooldown de la puerta, que es la espera entre golpe y golpe y no son
golpes perdidos; el cooldown del agente no frenó ninguno. Tardan 230 ticks desde la llave (mediana) y les quedan 381.

**Por qué no llegan** (gens 31-150; la lectura de "no llegan" fijada antes):
- **Casi no se mueven hacia la puerta:** empiezan a 419 px (mediana) y quedan a 392 como mínimo. Avanzan 24 px (camino
  0,05); el 95%, menos de 50 px. Adentro de la fortaleza chica no se puede avanzar más de ~50 px hacia ningún lado, así que
  es compatible con no salir de ella. En la de madera, los que no llegan quedan a 98 px (camino 0,67): van, y no llegan.
- **El seguidor de brújula perfecto tampoco llega:** desde la llave dorada, en 1 de 600 mapas como hoy y en 12 deslizando.
  Donde no llega, queda a 367 px (mediana). En los 588 mapas donde no llega deslizando, no llega el 99% de los agentes
  (1.993 de 2.021), y el 75% queda a menos de 10 px de donde queda el seguidor.
- **La recta a la puerta cruza paredes** (solo las de las fortalezas, infladas por el radio del agente; sin árboles, rocas
  ni agua): desde la llave dorada, en los 600 mapas. La llave está adentro de la fortaleza chica, y su salida es la puerta
  de madera, en la pared sur. Desde afuera de esa puerta, la recta queda libre en 103 de 600. Esa salida queda al norte de
  la pared norte de la fortaleza grande, donde está la puerta de hierro, en 274; en los otros 326 hay que rodear la grande.
- En los 12 mapas donde el seguidor deslizando llega hay 32 agentes con la llave, y llega 1: son pocos para decir si ahí
  siguen la brújula.
- Lo libre a menos de 25 px de la puerta de hierro es lo mismo que en la de madera (16,2 px y 235 px², mediana; 0 mapas
  sin lugar).

**El tiempo** (gens 31-150): al agarrar la llave dorada les quedan 421 ticks (mediana); al 19%, menos de los 181 que piden
3 golpes. En los mapas donde el seguidor deslizando llega, siguiéndolo le alcanzaría al 59% de 32.

**La red golpea** en el 78% de los ticks con la llave dorada, en todos lados (con la roja, el 70%).

**Lectura.**
1. **La puerta de hierro se traba en "no llegan":** el 99% de los que tienen la llave dorada nunca está a menos de 25 px,
   en las 5 semillas y en la ventana. Lo que pasa en la puerta no es el cuello: de 29 que llegan, 21 la abren.
2. **Siguen la brújula, y la brújula los lleva contra la pared de la fortaleza chica.** Es la lectura fijada: el seguidor
   tampoco llega, y ellos quedan donde queda él. La brújula apunta en línea recta al centro de la puerta, y la recompensa
   por acercarse mide la distancia en línea recta (`_medir_acercamiento` de `advanced_agent.py`). Desde la llave dorada esa
   recta cruza las paredes en los 600 mapas: ninguna de las dos marca la salida.
3. **Salir no alcanza:** afuera de la fortaleza chica, en más de la mitad de los mapas (326 de 600) la fortaleza grande
   queda entre la salida y su puerta.
4. **No es golpear ni los 3 golpes:** los que llegan golpean y la abren. El tiempo, hoy, tampoco es el cuello (al 19% no
   le alcanzaría), pero un camino que rodea es más largo.
5. **Es un diagnóstico dentro de N0, sin línea base** (LEC-024): dice dónde se traba, no qué aprendieron. La regla que deja
   va a LEC-025.

**Qué sugiere** (lo decide Fer, decisión 9):
- **Una brújula que siga el camino libre** (la que sugiero). Los sensores 9 y 11 apuntarían a la próxima celda del camino
  más corto al objetivo, no al objetivo en línea recta. El camino sale de un mapa de distancias: un BFS en una grilla con
  las paredes y los obstáculos al empezar la generación, y las puertas de cada etapa (en la 3, la de madera abierta). Va uno
  por objetivo y por generación, porque las fortalezas se mueven entre generaciones. Resuelve los dos obstáculos, salir de
  la chica y rodear la grande. Va con un switch apagado por defecto y sus tests (decisión 7). Cambia el sensor en todos los
  pasos, así que se mide contra la referencia en los pasos 2 a 5: los que pasan no tienen que perder. Para ser el control,
  el seguidor de `medir_puerta.py` tiene que seguir la misma brújula.
- **La recompensa por acercarse con la misma distancia:** hoy mide la recta, y salir por la puerta de madera no suma nada
  hasta que el agente vuelve a quedar más cerca que antes. Es un segundo cambio: por la decisión 4 va después, con su
  control, si la brújula sola no alcanza.
- **Más barata y parcial: en la etapa 3, la brújula a la puerta de madera hasta salir de la chica.** Resuelve el primer
  obstáculo; en 326 de 600 mapas queda el segundo. No la sugiero.

**Decidido por Fer (2026-11-22):** se prueba la brújula que sigue el camino libre, con un switch apagado por defecto. La
recompensa por acercarse no cambia.

<a id="brujula-camino"></a>
## La brújula por el camino: los pasos 2 a 6 con la brújula nueva, contra su línea base (2026-11-22)

**La pregunta** (sesión 6 del spec [Que aprendan el puzzle solos](../specs/done/PUZZLE_SOLOS.md)): con la brújula que
sigue el camino libre más corto (`BRUJULA_CAMINO`, decidida por Fer en [dónde se traba](#medicion-puerta-hierro)), ¿pasa la
puerta de hierro, el paso 5? ¿Y el cofre, el 6? La brújula nueva cambia los sensores 9 y 11 en todos los pasos, así que los
pasos 2 a 4, que pasan con la referencia, no tienen que perder.

**El cambio.** La sección [La brújula por el camino](../specs/done/PUZZLE_SOLOS.md#la-brújula-por-el-camino) del spec,
en `src/world/camino.py`. Por etapa, una grilla de celdas de 5 px con lo que `_choca` deja libre, y la distancia por el
camino al objetivo de la etapa: la ecuación eikonal, euclídea alrededor de las paredes. El sensor 9 apunta contra el
gradiente de esa distancia, interpolado en las cuatro celdas que rodean al agente; el 11 es la distancia por el camino. En
el objetivo y sin camino, la recta de hoy. La recompensa por acercarse no cambia: sigue midiendo la recta.

**Cómo se probó el switch, antes de la tanda.**
- **Apagado no cambia nada.** Las 4 corridas cortas de la Sesión 5 (las de `hierro`, con `sens-etapa0` y `sens-golpe`),
  corridas con el código de 90471f9 antes de tocarlo y otra vez con el switch, dan los mismos SHA-256 en sus 12 CSV, con
  `inconsistencias=0`. `python -m pytest -q` pasa, con el test de antes del switch que compara el CSV de `main._simular`
  byte a byte.
- **Los tests nuevos** (`tests/test_brujula_camino.py`): la grilla ve lo mismo que `_choca` en más de 3.000 centros por
  etapa, con un árbol talado, el estanque y las dos puertas; no consume azar; en campo abierto da la recta (primer orden: a
  menos de 6° y 11% desde el objetivo, y de 3,5° y 5,5% desde 100 px); rodea una pared; adentro de la fortaleza chica, con
  la llave dorada, apunta a la puerta de madera; y un seguidor perfecto que desliza llega de la llave dorada a la puerta de
  hierro en el mapa de la gen 1, donde con la recta no llega. Control del test de la grilla: si se olvida del estanque o
  abre la puerta en la etapa 0, ve 88 y 3 diferencias.
- **El control de LEC-025.** Con `brujula-camino`, los dos seguidores de `medir_puerta.py` siguen `camino.rumbo`, la misma
  función que el sensor 9. En la corrida corta de la semilla 5 (6 generaciones), el seguidor que desliza llega de la llave
  dorada a la puerta de hierro en los 6 mapas (con la recta, en 0); el que no desliza, en 3. A la puerta de madera llega
  deslizando desde el 99% al 100% de los arranques (con la recta, del 9% al 52%).
- **Un mapa no tiene salida:** en 2 de 60 mapas de prueba, un árbol o una casita queda pegado debajo de la puerta de
  madera y la tapa (DIAG-35). Ahí ninguna brújula sale de la fortaleza chica sin talar.

**Diseño.** Un solo cambio contra la referencia vigente, N0 (decisión 4): la brújula. Dos corridas por semilla, las 10 a la
vez:
- **NC,** la referencia sin costo con la brújula por el camino: `medir_puerta.py . results/medicion_brujula_camino_20261122
  S evolucion 150 acercarse deslizar fortalezas-moviles curriculo=30 sens-etapa0 sens-golpe cruce=0.2
  pesos=FITNESS_ACERCARSE:40,FITNESS_EXPLORATION:0,FITNESS_ANTI_CIRCLE:0,HIT_ENERGY_COST:0 hierro brujula-camino`.
- **NCB0,** su línea base sin evolución, con la brújula por el camino (LEC-001): el mismo comando con `sin_evolucion` y sin
  `cruce=`, como NB0. Sin selección no hay cruce.
- **N0 y NB0** no se corren: son la [referencia con hierro](#medicion-puerta-hierro) (`results/medicion_hierro_20261122/`,
  la misma corrida que N0, con las columnas `h_`) y [su línea base](#cadena-sin-costo)
  (`results/medicion_base_sin_costo_20261122/`).

`hierro`, `sens-etapa0` y `sens-golpe` solo miden: no cambian la corrida.

**Criterio, fijado antes de lanzar** (la decisión 5 del spec; gens 146-150; por semilla, NC contra NCB0 de la misma
semilla; agentes por generación que dan el paso, del `corrida_*.csv`). Cada paso, del 2 al 6, por separado:
- **Pasa** si en 4 de 5 semillas NC tiene al menos 1 agente por generación que da el paso y más que NCB0 (un empate no
  cuenta). Con menos de 1 por generación no pasa, sea cual sea la línea base.
- **Los pasos 2 a 4 no pierden** si siguen pasando. Si alguno deja de pasar, la brújula nueva cuesta lo que ya estaba
  aprendido, y se anota así.
- **Se lee con la medida independiente** (LEC-018), por paso:
  - **el 5, la puerta de hierro:** de los que tienen la llave dorada y ticks en la etapa 3, la parte que llega a 25 px de
    su centro (`h_dmin` < 25), NC contra N0, en las 31-150, las semillas juntas. N0: 29 de 2.053 (1%). Contra N0 y no
    contra NCB0, porque sin evolución casi nadie tiene la llave dorada (NB0: 3 en las 31-150; LEC-024). Acompaña si en NC
    es más alta;
  - **el 3, la puerta de madera:** de los que tienen la llave roja, la parte que llega a 25 px, NC contra NCB0, en las
    31-150 (en las 146-150, la línea base tiene ~30 con la llave: LEC-024). Acompaña si en NC es más alta;
  - **los pasos 2, 4 y 6, por 1.000 px,** NC contra NCB0, como en [la cadena sin costo](#cadena-sin-costo). Acompaña si NC
    queda arriba en las semillas que pasan; si NCB0 da 0, no agrega, y se anota.
  - Si un paso pasa y su medida no acompaña, se anota así y lo decide Fer.
- **Qué diría cada resultado:**
  - **el paso 5 pasa:** la brújula destraba la puerta de hierro. Si queda en la referencia lo decide Fer (decisión 9);
  - **no pasa, y la parte que llega sube:** llegar dejó de ser el freno. El próximo cuello sale de `analizar_hierro.py`:
    llegan sin tiempo (un camino que rodea es más largo), no golpean o no completan los 3 golpes;
  - **no pasa, y la parte que llega no sube:** los agentes no siguen la brújula nueva donde rodea. Lo siguiente sería la
    recompensa por acercarse con la misma distancia, el segundo cambio de [dónde se traba](#medicion-puerta-hierro);
  - **un paso de 2 a 4 deja de pasar:** el costo de la brújula nueva, para que lo decida Fer.
- **Se informan, sin criterio:** NC contra N0 en cada paso (por semilla y promedio); las ventanas (26-30 a 146-150); el
  embudo, en las 31-150 y en las 146-150; dónde se traba la puerta de hierro en NC (los grupos de `analizar_hierro.py`); el
  seguidor perfecto en los mapas de NC y de N0 (N0: llega de la llave dorada a la puerta de hierro en 1 de 600 mapas como
  hoy y en 12 deslizando); NCB0 contra NB0 (lo que la brújula hace sin aprender); la edad, la distancia y las manzanas; y
  cuánto tarda la tanda.

**Controles en la tanda.**
- Las 10 corridas terminan con `MEDICION inconsistencias=0 filas=9000` (las 10 líneas contadas, LEC-017). Con la brújula
  nueva, el control del sensor 11 de `medir_puerta.py` compara con la distancia de `camino.rumbo`.
- Los logs dicen `CURRICULO_HASTA_GENERACION=30` y `PESOS {..., 'HIT_ENERGY_COST': 0.0}`; la columna `pesos` termina en
  `HIT_ENERGY_COST:0`, y `brujula_camino` es 1 en todas las filas de `agentes_*.csv` y `geometria_*.csv`.
- **El costo fue 0** (LEC-010): `ENERGIA_GOLPE` da 0 por tick golpeando y sin golpear.
- **La gen 1 de NCB0 es la de NC** salvo `evolucion`: la misma población inicial y el mismo mundo.
- `etapa_inicial` es 1 en las gens 1-30 y 0 en las 31-150, y los `agentes_*` del `corrida_*.csv` son la suma de `abrio` y
  los agentes con su `etapa`.
- N0 con hierro y NB0 dan su SHA-256 publicado.

**El script.** Uno nuevo, `mediciones/analizar_brujula_camino.py`, con las funciones de `analizar_cadena.py` y
`analizar_hierro.py`. Se probó antes de lanzar, con N0 en el lugar de NC y NB0 en el de NCB0: dio lo publicado (el
criterio de [la cadena sin costo](#cadena-sin-costo), la llave roja, "En la puerta", la cadena de las 31-150, la puerta de
hierro de N0, 2.053 · 29 · 21, y el seguidor de N0, 1 · 12 de 600), que controla solo, con 0 errores.

**Tiempo:** las 10 a la vez, ~2 h (en la Sesión 3, 10 a la vez tardaron 1 h 48 min; la brújula suma la grilla en cada
generación y una lectura por agente y por tick).

**Cómo se corrió.** Las 10 a la vez con `python -u`, el 2026-11-22 de 20:48 a 23:06 (2 h 18 min; en la Sesión 3, 10 a la
vez sin la brújula tardaron 1 h 48 min). La salida, en `results/medicion_brujula_camino_20261122/` (fuera del repo). Las
tablas, con `python mediciones/analizar_brujula_camino.py results/medicion_brujula_camino_20261122
results/medicion_hierro_20261122 results/medicion_base_sin_costo_20261122`. Después de leer la tanda, una cuenta sin
criterio: la puerta de hierro y el cofre por semilla y por ventana, y por qué no llega nadie en la semilla 5.

**Controles, hechos** (0 errores en el script):
- **Las 10 líneas `MEDICION inconsistencias=0 filas=9000`,** contadas.
- Los logs dicen el currículo y los pesos; `pesos` termina en `HIT_ENERGY_COST:0` y `brujula_camino` es 1 en todas las
  filas de `agentes_*.csv` y `geometria_*.csv`.
- **El costo fue 0:** `ENERGIA_GOLPE` da 0,000000 por tick golpeando y sin golpear, de 1,8 a 6,5 millones de ticks golpeando
  por corrida.
- **La gen 1 de NCB0 es la de NC** salvo `evolucion`, 5 de 5.
- `etapa_inicial` es 1 en las gens 1-30 y 0 en las 31-150, y los `agentes_*` son la suma de `abrio` y los agentes con su
  `etapa`: 0 diferencias en NC y en NCB0.
- N0 con hierro y NB0 dan su SHA-256 publicado.

<details><summary>SHA-256 de la tanda (se regenera con medir_puerta.py ... hierro brujula-camino desde el commit de esta sesión)</summary>

| Semilla | NC, `corrida_*.csv` | NC, `agentes_*.csv` | NC, `geometria_*.csv` |
|---|---|---|---|
| 1 | `442f236bf4d62ad8fd5c0db725626122f6dcb6ac818d347308efbcc07362b512` | `6e202a46d7215f09b826d954baa9fa4e91d746f7d6c5a09df6dfbd977a0acdfc` | `fb42646fea2cf0c7ec717c5fd81d893a0f4fdf11d5ad2f42f7e6ff31a11c3318` |
| 2 | `3bc504bc3c7ada077f19c749b7e9fdfc397a0101088dbe2ed029c858e33e2000` | `fc90a88df6b44dad0b6e20575501949ece65afa35a462a1cbbdbde4fcabf0cbe` | `6087a8ef08940ff4c08b03aa10834b0f8ee67df98bbb1a9955b49086475c7b88` |
| 3 | `0191fdb6683dc70a04e4af3a8d825da8e894bddcf52748ffdc494e91719e7298` | `0ec731b6a95cf21e2dbb50f31d1de46821c38229831539d76c964f448626f11c` | `960d36a0078a14407dc871527f6e1140cb7e88aa2bdc16ed02b60ff44b962de2` |
| 4 | `27c49566dc780efab6659116b8454fb2049e84731ab7c61b6f72a5f561e4f90c` | `03e334d523bdf144d5e3bcbc195f836fcecde4176d6a3b575b742c27ab63e92b` | `625f5fb6e61ebf8d8a07281330e6a6e804ddb464fdd0afeab3ff31c0235b5f9e` |
| 5 | `1ea042b9287980d826a49f362502b7fde35144ba9ba21bc0bc7da897fa7ac77c` | `b87975c64635d54f85be752b55bcdcf8616f7986f1abf2a005fcfd0e8a5fff8d` | `c58464fbae99ec9541464dbf9a0c515696536b4ac2fc4a642ae18df026ad76c8` |

| Semilla | NCB0, `corrida_*.csv` | NCB0, `agentes_*.csv` | NCB0, `geometria_*.csv` |
|---|---|---|---|
| 1 | `b591da4251363891235c80b38917e5fe294731669f169577898c9d1d55e05b02` | `38d697bbbd42638311794a3ad612d7765132066d67b9378e89ccf8108a7f8b2e` | `72b5163504610845d577fc38bcbc351b85b108649b6f5366d77056e65996d54c` |
| 2 | `97bbfd903b1cd3e102764eb6f6122b0549f69012e6e7ebeb186445a03e03b611` | `8cf94e3956b8a39d9cd3b039962ced06608d2d926f1f1f297dd322f851f3bb8b` | `12be18f4a49277526dcc035ed15bac41b2d8967d9568df9d4aaf0873a3daedf5` |
| 3 | `a6ad626d9ceb4baaca959c725bc2cd4537919dcf5ebdaa2cae4ed5157aa890b4` | `801bd976ee84cda776f1722710afa94dc7846671f36c185a0b83ce6aea5fb587` | `b84889bb6d67568393e2e5a5985dafe46e0a6a68fff49c416b851bbdd01218f0` |
| 4 | `d6072aa26e25b70e91f51a8e23861b0e7ad6918140ffb6c1b8405a67e272253e` | `13453ed23052f9b74491dc7547876bfa419254d6b713751f566ba9c570015de3` | `2a1272c4fce58c1a8a88cc5c0e95338c74e4315f4113f904988e010bde52e20c` |
| 5 | `a7cd3a1a9faab2b03c9100570448e5aae6702e314db4b95fdf06cdbdb08a6fec` | `7e46eb67dc8f4ee668349007c486552b9857acdd3f7b112dcf554fab78dda342` | `0269c2f29ad66070be0b7f7abd9f1a3bc69d04d252d634d87ac6de5d06684548` |

</details>

**El criterio** (gens 146-150; agentes por generación que dan el paso, NC · NCB0; en negrita, donde NC cumple):

| Semilla | Llave roja | Puerta de madera | Llave dorada | Puerta de hierro | Cofre |
|---|---|---|---|---|---|
| 1 | **52,2** · 1,6 | **32,8** · 0 | **27,2** · 0 | **1,6** · 0 | 0,4 · 0 |
| 2 | **52,8** · 1,0 | **42,8** · 0 | **35,0** · 0 | **4,4** · 0 | 0,8 · 0 |
| 3 | **54,2** · 0,6 | **46,8** · 0 | **45,4** · 0 | **12,6** · 0 | **9,4** · 0 |
| 4 | **56,2** · 1,2 | **30,4** · 0 | **22,2** · 0 | 0,4 · 0 | 0 · 0 |
| 5 | **45,4** · 1,8 | **12,0** · 0 | **5,0** · 0 | 0 · 0 | 0 · 0 |
| **Promedio** | 52,16 · 1,24 | 32,96 · 0 | 26,96 · 0 | 3,80 · 0 | 2,12 · 0 |
| N0, sin la brújula nueva (sin criterio) | 42,52 | 7,60 | 4,00 | 0,16 | 0,08 |
| **El criterio** (pide 4 de 5) | **5 de 5: pasa** | **5 de 5: pasa** | **5 de 5: pasa** | 3 de 5: no pasa | 1 de 5: no pasa |

- **Los pasos 2 a 4 no pierden: pasan 5 de 5, y ganan.** Contra N0, la llave roja sube 1,2 veces (más en 4 de 5 semillas),
  la puerta de madera 4,3 veces y la llave dorada 6,7 (más en las 5).
- **El paso 5, la puerta de hierro, no pasa: 3 de 5.** Pasa con margen en las semillas 1 a 3 (1,6 · 4,4 · 12,6), y en la 4 y
  la 5 no llega a 1 por generación (0,4 y 0). En promedio, de 0,16 a 3,80 por generación (24 veces). En las 116-120 da lo
  mismo, 3 de 5 (6,4 · 3,2 · 15,0 · 0,4 · 0).
- **El paso 6, el cofre, no pasa: 1 de 5** (la semilla 3, 9,4 por generación). En las 116-120 hubiera sido 3 de 5 (4,4 · 1,6
  · 10,4 · 0 · 0): el veredicto de la ventana 146-150 es el que vale, y se anota.

**Las medidas independientes:**

| Paso | Medida | NC | Contra | Acompaña |
|---|---|---|---|---|
| 2, llave roja | por 1.000 px, gens 146-150 | 26,9 (las 5 arriba) | NCB0, 3,5 | sí |
| 3, puerta de madera | de los que tienen la llave roja, llegan a 25 px, gens 31-150 | 74% (18.127 de 24.441) | NCB0, 7% (47 de 671) | sí |
| 4, llave dorada | por 1.000 px | 14,0 | NCB0, 0 | no agrega: NCB0 da 0 |
| 5, puerta de hierro | de los que tienen la llave dorada, llegan a 25 px, gens 31-150 | 37% (4.070 de 10.915) | N0, 1% (29 de 2.053) | sí (el paso no pasa) |
| 6, cofre | por 1.000 px | 1,0 | NCB0, 0 | no agrega: NCB0 da 0 |

En la puerta de madera, N0 llegaba el 34% y NB0 el 4%. En la de hierro, en las 146-150, llega el 40% (N0, el 4%).

**El embudo** (sin criterio; sumados en las 5 semillas; entre paréntesis, la parte de los del paso anterior):

| | Llave roja | Puerta de madera | Llave dorada | Puerta de hierro | Cofre |
|---|---|---|---|---|---|
| NC, gens 31-150 | 24.441 | 12.498 (51%) | 10.919 (87%) | 1.504 (14%) | 856 (57%) |
| NC, gens 146-150 | 1.304 | 824 (63%) | 674 (82%) | 95 (14%) | 53 (56%) |
| N0, gens 31-150 | 17.918 | 3.881 (22%) | 2.056 (53%) | 21 (1%) | 7 (33%) |
| NCB0, gens 31-150 | 671 | 14 (2%) | 5 (36%) | 0 | 0 |
| NB0, gens 31-150 | 652 | 9 (1%) | 3 (33%) | 0 | 0 |

Por semilla, en las 31-150, NC abre la puerta de hierro 563 · 217 · 696 · 28 · 0 veces, y el cofre, 278 · 99 · 477 · 2 · 0.

**Por ventana** (agentes por generación, promedio de las 5 semillas):

| Gens | 26-30 | 31-35 | 56-60 | 86-90 | 116-120 | 146-150 |
|---|---|---|---|---|---|---|
| Puerta de madera, NC | 8,08 | 3,12 | 8,84 | 20,04 | 30,72 | 32,96 |
| Llave dorada, NC | 6,52 | 2,16 | 8,00 | 17,36 | 26,76 | 26,96 |
| Puerta de hierro, NC | 0,20 | 0,04 | 0,80 | 1,80 | 5,00 | 3,80 |
| Cofre, NC | 0,08 | 0 | 0,20 | 1,08 | 3,28 | 2,12 |
| Puerta de hierro, por semilla | | | | | 6,4 · 3,2 · 15,0 · 0,4 · 0 | 1,6 · 4,4 · 12,6 · 0,4 · 0 |

NCB0 da 0 en la puerta de hierro y el cofre en todas las ventanas. La semilla 2 sigue subiendo en la puerta de hierro (0,8 ·
3,2 · 4,4 en las tres últimas); la 1 y la 3 bajan en la última.

**Dónde se traba ahora la puerta de hierro** (NC, gens 31-150; la cuenta de [dónde se traba](#medicion-puerta-hierro)):

| | NC | N0 |
|---|---|---|
| Con la llave dorada | 10.915 | 2.053 |
| La abren | 1.504 (14%) | 21 (1%) |
| No llegan a 25 px | 6.845 (63%; el 73% de los que no la abren) | 2.024 (99%) |
| Llegan sin tiempo | 1.796 (16%; el 19%) | 7 |
| Llegan y no golpean ahí | 161 (1%) | 0 |
| No completan | 609 (6%) | 1 |

Sigue trabándose en "no llegan", pero ahora uno de cada cinco de los que no la abren llega sin tiempo: el camino que rodea
es más largo.

**Las semillas 4 y 5 van atrasadas en toda la cadena** (sin criterio, después de leer la tanda): en las 31-150, la 5 tiene
1.934 agentes con la llave roja (las otras, de 5.164 a 5.973), abre 231 puertas de madera y agarra 107 llaves doradas. Sus
106 agentes con la llave dorada y ticks en la etapa la agarran tarde (les quedan 168 ticks, mediana; en las otras, de 379 a
424) y casi no avanzan (quedan a 331 px como mínimo, mediana). La 4 abre la puerta de madera menos de la mitad de veces
que las otras (1.497, contra 3.165 a 4.295), y de sus 1.181 con la llave dorada llega el 30% (350). No es la geometría: el seguidor que desliza llega de la
llave dorada a la puerta de hierro en 117 y 119 de sus 120 mapas.

**El seguidor de brújula perfecto** (gens 31-150, 600 mapas): de la llave dorada a la puerta de hierro llega en 594 deslizando
y en 300 sin deslizar (N0: 12 y 1). A la puerta de madera, deslizando, llega desde el 99% al 100% de los arranques (N0, del
31% al 34%).

**Se informan, sin criterio** (gens 146-150):
- **La línea base con la brújula nueva no aprende nada nuevo:** NCB0 contra NB0, la llave roja 1,24 contra 1,24 por
  generación, la puerta 0 contra 0,04; en las 31-150, 671 contra 652 con la llave roja, 14 contra 9 puertas, 5 contra 3
  llaves doradas. Con la llave, llega a la puerta el 7% contra el 4%.
- **Comen menos y caminan más:** 0,849 manzanas contra 0,993 de N0, y 1.965 px contra 1.383. La edad, igual (1.041
  contra 1.046 ticks).

**Lectura.**
1. **La brújula por el camino suma en toda la cadena, y es aprendizaje:** los pasos 2 a 4 pasan 5 de 5 contra una línea base
   que con la misma brújula no mejora (LEC-001), y contra N0 la puerta de madera sube 4,3 veces y la llave dorada 6,7.
   La puerta de madera, que se trababa en llegar, ahora llega el 74% de los que tienen la llave (N0, el 34%).
2. **La puerta de hierro no pasa el criterio (3 de 5), pero dejó de ser una pared:** de 0,16 a 3,80 por generación, la abre
   el 14% de los que tienen la llave dorada (N0, el 1%) y llega el 37% (N0, el 1%). La medida independiente acompaña.
3. **Las dos semillas que no pasan van atrasadas en toda la cadena,** no se traban en otra cosa: la 5 agarra un tercio de
   las llaves rojas que las otras, y la llave dorada con 168 ticks por delante; la 4 abre menos de la mitad de puertas de
   madera.
4. **El cofre aparece:** 856 en las 31-150 (N0, 7). Lo abre el 57% de los que abren la puerta de hierro. Pasa en una
   semilla; en las 116-120 hubieran sido 3.
5. **Donde se traba ahora la de hierro sigue siendo llegar** (el 73% de los que no la abren), y crece "llegan sin tiempo"
   (el 19%). La recompensa por acercarse todavía mide la recta: salir de la fortaleza chica por la puerta de madera no suma
   hasta que el agente queda más cerca en línea recta que antes.
6. **El costo:** comen menos (0,85 manzanas contra 0,99) y caminan más. Comer ya iba para después de la cadena.

**Qué sugiere** (lo decide Fer, decisión 9):
- **La brújula por el camino, a la referencia.** Los pasos que pasaban pasan con más margen, y la puerta de hierro y el
  cofre se mueven dos órdenes de magnitud. La referencia nueva sería NC, con NCB0 de línea base (sus SHA-256, arriba).
  Prenderla por defecto en `config.py` es otra decisión, como `DESLIZAR` y `FORTALEZAS_MOVILES`.
- **Para el paso 5, con esa referencia, un cambio por vez** (decisión 4). Dos candidatos:
  - **(a) La recompensa por acercarse con la distancia por el camino** (la que sugiero; el segundo cambio de
    [dónde se traba](#medicion-puerta-hierro)): la brújula ya marca el camino, pero el fitness paga acercarse en línea
    recta, y ahí sigue el cuello ("no llegan"). Ayudaría en todos los pasos que rodean paredes, también a las semillas
    atrasadas. Es código: un switch apagado por defecto, con sus tests, que use `camino.rumbo` para la distancia.
  - **(b) Más generaciones** (300), sin código: la puerta de hierro sigue subiendo en la semilla 2, y diría si las semillas
    4 y 5 llegan solas. Con la brújula, la tanda tardaría ~4 h 30.

**Decidido por Fer (2026-11-22):** la brújula por el camino pasa a la referencia del spec: NC, con NCB0 de línea base (en
`results/medicion_brujula_camino_20261122/`, sus SHA-256 arriba). El valor por defecto de `config.py` no cambia. Lo
próximo, para la puerta de hierro: la recompensa por acercarse con la distancia por el camino, con un switch apagado por
defecto.

<a id="acercarse-camino"></a>
## La recompensa por acercarse, por el camino: los pasos 2 a 6 contra la línea base de la referencia (2026-11-22)

**La pregunta** (sesión 7 del spec [Que aprendan el puzzle solos](../specs/done/PUZZLE_SOLOS.md)): con la recompensa por
acercarse medida por el camino libre (`ACERCARSE_CAMINO`, decidida por Fer en [la brújula por el camino](#brujula-camino)),
¿pasa la puerta de hierro, el paso 5? ¿Y el cofre, el 6? Los pasos 2 a 4, que pasan con la referencia, no tienen que
perder.

**El cambio.** La sección [La recompensa por acercarse, por el
camino](../specs/done/PUZZLE_SOLOS.md#la-recompensa-por-acercarse-por-el-camino) del spec. `_medir_acercamiento` mide
d0 y dmín con la distancia por el camino de la brújula (`camino.distancia`, la de `camino.rumbo` leída para un punto); en
el objetivo, sin camino o sin celda libre cerca, la recta. No cambian la fórmula del avance, los pasos, `FITNESS_ACERCARSE`
ni la brújula. Con la recta, el agente que queda contra la pared de la fortaleza chica tiene el mejor avance que puede
tener ahí: desde el rincón donde queda el seguidor de la recta, ir hasta la puerta de madera lo aleja en línea recta.

**Cómo se probó el switch, antes de la tanda.**
- **Apagado no cambia nada.** Las 5 corridas cortas de la Sesión 6 (las 4 de la Sesión 5 y c6, la c5 con
  `brujula-camino`), corridas con el código de 7c2075b antes de tocarlo y otra vez con el switch, dan los mismos SHA-256 en
  sus 15 CSV, con `inconsistencias=0`; los `corrida_*.csv` de c5 y c6 dan `3db0df62…` y `2e484f8f…`, los de la Sesión 6.
- **Los tests nuevos** (`tests/test_acercarse_camino.py`, y dos líneas en `tests/test_resumen.py`): `camino.distancia` da
  lo mismo que la distancia de `camino.rumbo` en más de 3.000 puntos por etapa, con un árbol talado después de armar la
  grilla, en sus dos casos (la recta y la celda); leerla no consume azar; con la llave dorada, desde el rincón donde queda
  el seguidor de la recta (122, 123), ir a la puerta de madera sube el avance por el camino y no lo sube con la recta; en la
  gen 1 de `main._simular` cambia solo el fitness; los tres comandos rechazan `acercarse-camino` sin `acercarse`; y la
  ruta, el panel, el boletín y el resumen del experimento lo nombran.
- **Prendido, en la gen 1 cambia solo el fitness.** c7, la c6 con `acercarse-camino`: en el `corrida_*.csv`, solo
  `fitness_prom`, `fitness_max` y `fitness_desvio`; en `agentes_*.csv`, con las filas alineadas por `id` (el orden sale del
  fitness), solo `fitness`, `f_acercarse`, `lugar`, `en_pool` y `aporte`. `inconsistencias=0`: los términos siguen sumando
  el fitness.
- **Los saltos a la recta fuera del objetivo** (el diseño los dejaba para contar): en c7, 7 de 353.922 mediciones caen en
  una celda sin camino o sin celda libre cerca, todas en la etapa 1, y ninguna baja dmín. No se corrige.
- **Sin evolución, el fitness no cambia lo que hacen.** La configuración de NCB0 (semilla 5, 4 generaciones, `hierro
  brujula-camino`, sin `cruce=`), con `acercarse-camino` y sin él: en las 4 generaciones cambian solo las columnas del
  fitness en el `corrida_*.csv`, y `fitness`, `f_acercarse`, `lugar` y `en_pool` en `agentes_*.csv`. Por eso la línea
  base de NA es NCB0, y no se corre otra vez.
- **El tiempo** (el diseño lo dejaba para medir): sin evolución, donde los agentes hacen lo mismo, 93 s contra 92 s; c7
  contra c6, corridas a la vez, 146 s contra 142 s. `camino.rumbo` para un punto hubiera costado ~15 min más por corrida
  de 150 generaciones.

**Diseño.** Un solo cambio contra la referencia vigente, NC (decisión 4): la distancia de la recompensa. 5 corridas, a la
vez:
- **NA,** la referencia con la recompensa por acercarse por el camino: `medir_puerta.py .
  results/medicion_acercarse_camino_20261122 S evolucion 150 acercarse deslizar fortalezas-moviles curriculo=30
  sens-etapa0 sens-golpe cruce=0.2 pesos=FITNESS_ACERCARSE:40,FITNESS_EXPLORATION:0,FITNESS_ANTI_CIRCLE:0,HIT_ENERGY_COST:0
  hierro brujula-camino acercarse-camino`.
- **NCB0 no se corre:** sin evolución, el fitness no cambia lo que hacen (el control de arriba), así que la línea base de
  NA es la de NC, en `results/medicion_brujula_camino_20261122/` (sus SHA-256, en [la brújula por el
  camino](#brujula-camino)).
- **NC** tampoco: es la referencia, en la misma carpeta.

`hierro`, `sens-etapa0` y `sens-golpe` solo miden: no cambian la corrida.

**Criterio, fijado antes de lanzar** (la decisión 5 del spec; gens 146-150; por semilla, NA contra NCB0 de la misma
semilla; agentes por generación que dan el paso, del `corrida_*.csv`). Cada paso, del 2 al 6, por separado:
- **Pasa** si en 4 de 5 semillas NA tiene al menos 1 agente por generación que da el paso y más que NCB0 (un empate no
  cuenta). Con menos de 1 por generación no pasa, sea cual sea la línea base.
- **Los pasos 2 a 4 no pierden** si siguen pasando. Si alguno deja de pasar, la recompensa nueva cuesta lo que ya estaba
  aprendido, y se anota así.
- **Se lee con la medida independiente** (LEC-018), por paso:
  - **el 5, la puerta de hierro:** de los que tienen la llave dorada y ticks en la etapa 3, la parte que llega a 25 px de
    su centro (`h_dmin` < 25), NA contra NC, en las 31-150, las semillas juntas. NC: 4.070 de 10.915 (37%). Contra NC y no
    contra NCB0, porque sin evolución casi nadie tiene la llave dorada (NCB0: 5 en las 31-150; LEC-024). Acompaña si en NA
    es más alta;
  - **el 3, la puerta de madera:** de los que tienen la llave roja, la parte que llega a 25 px, NA contra NCB0, en las
    31-150 (NCB0: 47 de 671, el 7%). Acompaña si en NA es más alta;
  - **los pasos 2, 4 y 6, por 1.000 px,** NA contra NCB0. Acompaña si NA queda arriba en las semillas que pasan; si NCB0 da
    0 (en la llave dorada y el cofre dio 0), no agrega, y se anota.
  - Si un paso pasa y su medida no acompaña, se anota así y lo decide Fer.
- **Qué diría cada resultado:**
  - **el paso 5 pasa:** pagar el camino destraba la puerta de hierro. Si queda en la referencia lo decide Fer (decisión 9);
  - **no pasa, y la parte que llega sube:** llegar deja de ser el freno. El próximo cuello sale de dónde se traba: llegan
    sin tiempo, no golpean o no completan los 3 golpes;
  - **no pasa, y la parte que llega no sube:** pagar el camino no cambia adónde van. Queda la otra opción de la Sesión 6,
    más generaciones;
  - **un paso de 2 a 4 deja de pasar:** el costo de la recompensa nueva, para que lo decida Fer.
- **Se informan, sin criterio:** NA contra NC en cada paso (por semilla y promedio) y por ventana (26-30 a 146-150); el
  embudo, en las 31-150 y en las 146-150, también por semilla (las semillas 4 y 5 iban atrasadas en toda la cadena); dónde
  se traba la puerta de hierro en NA, contra NC; `f_acercarse` (NA mide el camino y NC la recta: no se comparan como
  fitness); la edad, la distancia y las manzanas; y cuánto tarda la tanda.

**Controles en la tanda.**
- Las 5 corridas terminan con `MEDICION inconsistencias=0 filas=9000` (las 5 líneas contadas, LEC-017).
- Los logs dicen `CURRICULO_HASTA_GENERACION=30` y `PESOS {..., 'HIT_ENERGY_COST': 0.0}`; la columna `pesos` termina en
  `HIT_ENERGY_COST:0`, y `brujula_camino` y `acercarse_camino` son 1 en todas las filas de `agentes_*.csv` y
  `geometria_*.csv`.
- **El costo fue 0** (LEC-010): `ENERGIA_GOLPE` da 0 por tick golpeando y sin golpear.
- **La gen 1 de NA es la de NC salvo el fitness:** en el `corrida_*.csv`, las columnas del fitness; en `agentes_*.csv`,
  alineadas por `id`, `fitness`, `f_acercarse`, `lugar`, `en_pool`, `elite` y `aporte`.
- `etapa_inicial` es 1 en las gens 1-30 y 0 en las 31-150, y los `agentes_*` del `corrida_*.csv` son la suma de `abrio` y
  los agentes con su `etapa`.
- NC y NCB0 dan su SHA-256 publicado.

**El script.** Uno nuevo, `mediciones/analizar_acercarse_camino.py`, con las funciones de `analizar_brujula_camino.py`. Se
probó antes de lanzar con NC en el lugar de NA: dio lo publicado en [la brújula por el camino](#brujula-camino) (el
criterio de NC contra NCB0, la puerta de madera, 24.441 · 18.127 y 671 · 47, la puerta de hierro de NC, 10.915 · 4.070 ·
1.504, y la puerta de hierro y el cofre de NC por semilla), que controla solo, con 0 errores.

**Tiempo:** las 5 a la vez, ~2 h (NC y NCB0, 10 a la vez, tardaron 2 h 18 min; la lectura nueva suma ~1%).

**Cómo se corrió.** Las 5 a la vez con `python -u`, del 2026-11-22 a las 23:38 al 2026-11-23 a la 1:19 (1 h 41 min). La
salida, en `results/medicion_acercarse_camino_20261122/` (fuera del repo). Las tablas, con `python
mediciones/analizar_acercarse_camino.py results/medicion_acercarse_camino_20261122 results/medicion_brujula_camino_20261122`.
Después de leer la tanda, dos cuentas sin criterio: la puerta de hierro y el cofre por semilla en las 116-120, y la llegada a
la puerta de hierro por semilla.

**Controles, hechos** (0 errores en el script):
- **Las 5 líneas `MEDICION inconsistencias=0 filas=9000`,** contadas.
- Los logs dicen el currículo y los pesos; `pesos` termina en `HIT_ENERGY_COST:0`, y `brujula_camino` y `acercarse_camino`
  son 1 en todas las filas de `agentes_*.csv` y `geometria_*.csv`.
- **El costo fue 0:** `ENERGIA_GOLPE` da 0 por tick, golpeando y sin golpear.
- **La gen 1 de NA es la de NC salvo el fitness,** 5 de 5: en el `corrida_*.csv`, solo las columnas del fitness; en
  `agentes_*.csv`, alineadas por `id`, solo las del fitness, en 16 a 21 de los 60 agentes según la semilla.
- `etapa_inicial` es 1 en las gens 1-30 y 0 en las 31-150, y los `agentes_*` son la suma de `abrio` y los agentes con su
  `etapa`: 0 diferencias.
- NC y NCB0 dan su SHA-256 publicado.

<details><summary>SHA-256 de la tanda (se regenera con medir_puerta.py ... hierro brujula-camino acercarse-camino desde el commit de esta sesión)</summary>

| Semilla | NA, `corrida_*.csv` | NA, `agentes_*.csv` | NA, `geometria_*.csv` |
|---|---|---|---|
| 1 | `019b795269d3b06346db9c02f7aa5e3742f9e338ef8f95ce6d56c27a9e78593e` | `52aa48c1099bf0069748cee294f1fde51ae60a58291c0253f309fba11ad2b39f` | `d6c8786f11f48195e6f8ead2a3b52d0b27490f73a77a2ebbb076f2caa6e752ad` |
| 2 | `b6a3167e163794f0fbe6389a73d17e1439d41fc5953c031cafa844da6d5feb3e` | `f08ee38c20ec3f92b00a4cd4b0313bb75bd44255ba696879e686e447acf01e5e` | `9886ea0e25fef57a80b8e5acb2c6675b7358b38d4ba01c75929634892eab0a30` |
| 3 | `8ded72bf6916ae36df4c2b807c609b50ce661afec0d3a166aee42efcf7c577d1` | `e41b7f541492e29069177361234b760c356c193e5813ee0e9c102c6821dd455e` | `d41dff244166014b4162be51bf3a4d271140706d1418715bf3fb7af97780528e` |
| 4 | `d7dc32d0c9f771a12a17d82671f06ef597c336d605f42a9c3ef778b7f9cb056a` | `874defdcdc826e0e365b03d0d39772fbce0b52a28a4dcc735e40240185b940ef` | `57814c02683ff434e826638032d1c62ad265ef931e190895b45d1e2f024de951` |
| 5 | `073548e4656a558137ade412a2e2278376043f805efe6151bf8fce718cdaa6f5` | `13bc285b928fa07844417b10bf22e83f01b7941ae0f014b587dbdc193700e6c0` | `67b5012c3300711215604e72d1d1152c7d525623994e1fb75fa08c2d2c747a2e` |

Los de NC y NCB0, en [la brújula por el camino](#brujula-camino).

</details>

**El criterio** (gens 146-150; agentes por generación que dan el paso, NA · NCB0; en negrita, donde NA cumple):

| Semilla | Llave roja | Puerta de madera | Llave dorada | Puerta de hierro | Cofre |
|---|---|---|---|---|---|
| 1 | **54,0** · 1,6 | **36,8** · 0 | **33,2** · 0 | **3,4** · 0 | **1,2** · 0 |
| 2 | **56,2** · 1,0 | **46,6** · 0 | **41,4** · 0 | **13,6** · 0 | **9,2** · 0 |
| 3 | **55,8** · 0,6 | **49,4** · 0 | **49,0** · 0 | **11,6** · 0 | **6,0** · 0 |
| 4 | **53,6** · 1,2 | **43,8** · 0 | **42,6** · 0 | **8,6** · 0 | **6,2** · 0 |
| 5 | **54,4** · 1,8 | **42,2** · 0 | **38,6** · 0 | **2,4** · 0 | **1,4** · 0 |
| **Promedio** | 54,80 · 1,24 | 43,76 · 0 | 40,96 · 0 | 7,92 · 0 | 4,80 · 0 |
| NC, la referencia (sin criterio) | 52,16 | 32,96 | 26,96 | 3,80 | 2,12 |
| **El criterio** (pide 4 de 5) | **5 de 5: pasa** | **5 de 5: pasa** | **5 de 5: pasa** | **5 de 5: pasa** | **5 de 5: pasa** |

- **El paso 5, la puerta de hierro, pasa: 5 de 5.** La semilla más baja, la 5, da 2,4 por generación. NC pasaba en 3.
- **El paso 6, el cofre, pasa: 5 de 5,** con poco margen en dos semillas: la 1 da 1,2 por generación y la 5, 1,4. NC pasaba
  en 1.
- **Los pasos 2 a 4 no pierden:** siguen 5 de 5, y suben contra NC.
- En las 116-120 (sin criterio), la puerta de hierro hubiera pasado 5 de 5 (5,8 · 10,2 · 13,2 · 5,2 · 1,0; la semilla 5,
  justo en 1) y el cofre 4 de 5 (4,4 · 7,8 · 10,4 · 2,6 · 0). El veredicto de las 146-150 es el que vale.

**Las medidas independientes:**

| Paso | Medida | NA | Contra | Acompaña |
|---|---|---|---|---|
| 2, llave roja | por 1.000 px, gens 146-150 | 27,0 (las 5 arriba) | NCB0, 3,5 | sí |
| 3, puerta de madera | de los que tienen la llave roja, llegan a 25 px, gens 31-150 | 78% (21.414 de 27.556) | NCB0, 7% (47 de 671) | sí |
| 4, llave dorada | por 1.000 px | 20,2 | NCB0, 0 | no agrega: NCB0 da 0 |
| 5, puerta de hierro | de los que tienen la llave dorada, llegan a 25 px, gens 31-150 | 43% (6.725 de 15.561) | NC, 37% (4.070 de 10.915) | sí |
| 6, cofre | por 1.000 px | 2,5 | NCB0, 0 | no agrega: NCB0 da 0 |

La llegada a la puerta de hierro, por semilla (sin criterio, después de leer la tanda: juntas, las semillas pesan distinto
en NA y en NC, y la 5 de NC tiene solo 106 agentes con la llave dorada): NA 42% · 48% · 58% · 43% · 23%, NC 36% · 27% ·
53% · 30% · 0%. NA es más alta en las 5. En las 146-150, NA 47% (484 de 1.024), NC 40%.

**El embudo** (sin criterio; sumados en las 5 semillas; entre paréntesis, la parte de los del paso anterior):

| | Llave roja | Puerta de madera | Llave dorada | Puerta de hierro | Cofre |
|---|---|---|---|---|---|
| NA, gens 31-150 | 27.556 | 17.009 (62%) | 15.568 (92%) | 3.192 (21%) | 2.174 (68%) |
| NA, gens 146-150 | 1.370 | 1.094 (80%) | 1.024 (94%) | 198 (19%) | 120 (61%) |
| NC, gens 31-150 | 24.441 | 12.498 (51%) | 10.919 (87%) | 1.504 (14%) | 856 (57%) |
| NC, gens 146-150 | 1.304 | 824 (63%) | 674 (82%) | 95 (14%) | 53 (56%) |
| NCB0, gens 31-150 | 671 | 14 (2%) | 5 (36%) | 0 | 0 |

Por semilla, en las 31-150, NA abre la puerta de madera 2.772 · 4.789 · 2.486 · 3.853 · 3.109 veces (NC: 4.295 · 3.310 ·
3.165 · 1.497 · 231), la de hierro 423 · 1.122 · 789 · 600 · 258 (NC: 563 · 217 · 696 · 28 · 0) y el cofre 276 · 809 · 585
· 432 · 72 (NC: 278 · 99 · 477 · 2 · 0). En las semillas 1 y 3, NA abre menos puertas de madera que NC en las 31-150 y más
en las 146-150: ahí arranca más lento.

**Por ventana** (agentes por generación, promedio de las 5 semillas):

| Gens | 26-30 | 31-35 | 56-60 | 86-90 | 116-120 | 146-150 |
|---|---|---|---|---|---|---|
| Puerta de madera, NA | 9,16 | 7,32 | 15,00 | 30,04 | 39,56 | 43,76 |
| Puerta de madera, NC | 8,08 | 3,12 | 8,84 | 20,04 | 30,72 | 32,96 |
| Llave dorada, NA | 6,40 | 6,80 | 12,68 | 27,84 | 36,28 | 40,96 |
| Llave dorada, NC | 6,52 | 2,16 | 8,00 | 17,36 | 26,76 | 26,96 |
| Puerta de hierro, NA | 0,04 | 0,32 | 0,56 | 3,96 | 7,08 | 7,92 |
| Puerta de hierro, NC | 0,20 | 0,04 | 0,80 | 1,80 | 5,00 | 3,80 |
| Cofre, NA | 0,04 | 0,12 | 0,40 | 2,72 | 5,04 | 4,80 |
| Cofre, NC | 0,08 | 0 | 0,20 | 1,08 | 3,28 | 2,12 |
| Puerta de hierro por semilla, NA | | | | | 5,8 · 10,2 · 13,2 · 5,2 · 1,0 | 3,4 · 13,6 · 11,6 · 8,6 · 2,4 |

La llave roja, en NA, da 20,12 por generación en las 31-35 (NC, 21,96) y 54,80 en las 146-150. NCB0 da 0 en la puerta de
hierro y el cofre en todas las ventanas.

**Dónde se traba ahora la puerta de hierro** (gens 31-150; la cuenta de [dónde se traba](#medicion-puerta-hierro)):

| | NA | NC |
|---|---|---|
| Con la llave dorada | 15.561 | 10.915 |
| La abren | 3.192 (21%) | 1.504 (14%) |
| No llegan a 25 px | 8.836 (57%; el 71% de los que no la abren) | 6.845 (63%; el 73%) |
| Llegan sin tiempo | 2.835 (18%; el 23%) | 1.796 (16%; el 19%) |
| Llegan y no golpean ahí | 59 (0,4%) | 161 (1%) |
| No completan | 639 (4%) | 609 (6%) |

**Se informan, sin criterio** (gens 146-150):
- **Comen como antes de la brújula por el camino:** 0,988 manzanas contra 0,849 de NC (N0, 0,993). Caminan un poco más
  (2.049 px contra 1.965), y la edad es la misma (1.046 contra 1.041 ticks).
- `f_acercarse`, 116,7 por agente contra 93,9 de NC: NA mide el camino y NC la recta, así que no se comparan.

**Lectura.**
1. **Con la recompensa por acercarse por el camino pasan los cinco pasos de la cadena, 5 de 5,** contra una línea base que
   no da ninguno de los cuatro últimos (LEC-001): la puerta de hierro pasa de 3,80 a 7,92 por generación y el cofre, de
   2,12 a 4,80. La medida independiente de la puerta de hierro acompaña: llega el 43% de los que tienen la llave dorada
   (NC, el 37%), y por semilla es más alta en las 5.
2. **Suma en toda la cadena, no solo en la puerta de hierro:** la puerta de madera sube de 32,96 a 43,76 por generación y la
   llave dorada, de 26,96 a 40,96, con NA arriba de NC en las 5 semillas. Llegar a la puerta de madera también pide rodear:
   el seguidor de la recta llegaba desde un tercio de los arranques ([la brújula por el camino](#brujula-camino)).
3. **Las semillas atrasadas se pusieron al día:** la 5, que con NC abría 12,0 puertas de madera por generación y ninguna de
   hierro, abre 42,2 y 2,4; la 4, que abría 30,4 y 0,4, abre 43,8 y 8,6. La 5 sigue siendo la más baja en la de hierro
   (llega el 23% de los que tienen la llave dorada).
4. **El margen es chico en el cofre de las semillas 1 y 5** (1,2 y 1,4 por generación, con un mínimo de 1) y en la puerta
   de hierro de la 5 (2,4). En las 116-120, el cofre hubiera sido 4 de 5.
5. **NA contra NC no tiene criterio:** lo que pasa es NA contra NCB0. Con 5 semillas, una diferencia en 4 de 5 sale por
   azar el 19% de las veces (LEC-018). En la puerta de hierro, NA es más alta en 4 de 5 (en la 3, 11,6 contra 12,6); en
   la de madera y la llave dorada, en 5 de 5 (el 3%).
6. **En la puerta de hierro, el freno sigue siendo llegar** (el 71% de los que no la abren), y crece "llegan sin tiempo" (el
   23%).
7. **Comen como antes de la brújula por el camino** (0,99 manzanas; NC, 0,85). Sin criterio.

**Qué sugiere** (lo decide Fer, decisión 9):
- **NA, a la referencia.** Pasa los pasos 2 a 6 en 5 de 5. La referencia nueva sería NA, con NCB0 de línea base (sus
  SHA-256, arriba y en [la brújula por el camino](#brujula-camino)). Prender `ACERCARSE_CAMINO` por defecto en `config.py`
  es otra decisión.
- **Con esa referencia, sigue el paso 1, comer,** que se retomaba después de la cadena. La tanda de NA y NCB0 ya tiene las
  columnas de la decisión 6 (`sens_comida` y `sens_comida0`, por `sens-etapa0`): se puede medir sin correr nada, con un
  script que use las cuentas de `analizar_comida.py` y el criterio escrito antes de leer. Si comer pasa, NA cumple los
  seis pasos en la misma tanda, sin nada dado al nacer en la ventana: puede ser la corrida final del paso 7.
- **Si comer no pasa,** el cambio para comer va contra NA, un cambio por vez (decisión 7). Con la referencia vieja, la
  comida al doble costó la llave roja.

**Decidido por Fer (2026-11-23):** NA pasa a la referencia del spec, con NCB0 de línea base (NA en
`results/medicion_acercarse_camino_20261122/` y NCB0 en `results/medicion_brujula_camino_20261122/`, sus SHA-256 arriba y
en [la brújula por el camino](#brujula-camino)). El valor por defecto de `config.py` no cambia. Lo próximo es el paso 1,
comer, medido sobre la tanda de NA y NCB0, sin correr nada.

<a id="comer-na"></a>
## Comer, en la referencia nueva: el paso 1 sobre la tanda de NA, contra NCB0 (2026-11-23)

**La pregunta** (sesión 8 del spec [Que aprendan el puzzle solos](../specs/done/PUZZLE_SOLOS.md), SOLOS-01, con su
decisión 6): en la referencia vigente, NA, ¿comer está aprendido? NA pasa los pasos 2 a 6 en 5 de 5 ([acercarse por el
camino](#acercarse-camino)); si comer pasa, la misma tanda cumple los seis. En la referencia de la Sesión 2 no pasaba
([comer](#comer)): la sensibilidad, 3 de 5. Sin corridas: la tanda de NA y la de NCB0 tienen las columnas de la decisión 6
(`sens_comida` y `sens_comida0`, por `sens-etapa0`).

**Los datos.** NA, en `results/medicion_acercarse_camino_20261122/`; NCB0, los `*_sin_evolucion.csv` de
`results/medicion_brujula_camino_20261122/`, y NC, sin criterio, en la misma carpeta. Antes de usarlos, los 15 CSV de NA y
los 15 de NCB0 dan el SHA-256 publicado (30 de 30), y los 10 logs (`log_s*_evolucion.txt` de NA y
`log_s*_sin_evolucion.txt` de NCB0) terminan con `MEDICION inconsistencias=0 filas=9000`. NCB0 no tiene `acercarse-camino`:
sin evolución, el fitness no cambia lo que hacen (el control de la Sesión 7), y la sensibilidad y las manzanas salen de lo
que hacen.

**Las medidas** (las de [comer](#comer), con la decisión 6 como quedó):
- **la sensibilidad a la comida antes de abrir la puerta:** por fila de agente, (`sens_comida` + `sens_comida0`) /
  (`sens_ticks` + `sens_ticks0`), promedio de las filas de la ventana. Es la cuenta de la brújula con el sensor 3: cuánto
  cambia el giro si marca la manzana a +90° contra −90°, con el resto de la percepción como la vio el agente. Un seguidor
  perfecto da +0,143. Se mide en las etapas 0 y 1: desde la 31, desde que nacen hasta que abren la puerta de madera;
- **dentro de cada generación** con 10 agentes medidos o más, el Spearman entre la sensibilidad a la comida y las manzanas
  de cada agente (de `f_comida` = 10 × √manzanas; NA no cambia `FITNESS_FOOD`). Uno por generación; la mediana de las
  121-150, con las 5 semillas juntas.

**Criterio, fijado antes de leer** (decisiones 5 y 6; gens 146-150; por semilla, NA contra NCB0 de la misma semilla):
1. **Giran hacia la comida:** en 4 de 5 semillas, la sensibilidad a la comida es ≥ 0,02 rad/tick y mayor que la de NCB0.
   **Tamaño mínimo:** el 0,02 por semilla, el umbral de la brújula (el 14% de un seguidor perfecto).
2. **Los que giran comen más que los de su generación** (la medida independiente, LEC-018): la mediana del Spearman en las
   121-150, con las 5 semillas, mayor que la de NCB0.
- **Comer está aprendido si cumple los dos** (decisión 6). Con uno solo no está aprendido, y se anota cuál cumple.
- **Qué diría cada resultado:**
  - **pasa:** NA cumple los seis pasos en la misma tanda, sin nada dado al nacer en la ventana. Si es la corrida final del
    paso 7 lo decide Fer; después van el README (SOLOS-08) y el cierre del spec;
  - **no pasa:** se mira por ventana dónde se pierde la sensibilidad, como en [comer](#comer), y se sugiere un cambio, uno
    por vez contra NA (decisión 7).

**Lo que puede mover la 1, contado antes de leer** (gens 146-150; con `conteo`, que imprime solo esto y los controles).
Con NA, el 73% de los agentes abre la puerta de madera en la ventana (el 80% de los que tienen la llave roja), y la
sensibilidad se mide hasta abrirla: en menos ticks por agente y en la primera parte de la vida.

| | Filas con ticks medidos | Mediana de los ticks medidos (etapas 0 y 1) | De la etapa 0 | De la 1 | Abren la puerta de madera |
|---|---|---|---|---|---|
| NA | 1.500 de 1.500 | 688 (por semilla, 906 · 578 · 572 · 657 · 776) | 268 | 329 | 73% |
| NCB0 | 1.500 de 1.500 | 1.001 (1.001 en las 5) | 1.001 | 0 | 0% |
| NC (sin criterio) | 1.500 de 1.500 | 922 (941 · 680 · 666 · 988 · 1.001) | 297 | 386 | 55% |
| N, la referencia de la Sesión 2 | 1.500 de 1.500 | 1.001 | 436 | 530 | 4% |

Ninguna fila de la ventana queda sin medir. La sensibilidad es un promedio por tick: menos ticks la hacen más ruidosa por
agente, no más chica. Lo que sí cambia es qué parte de la vida se mide: en NA, sobre todo la de ir a la llave y a la puerta.

**Se informan, sin criterio:** las manzanas por 1.000 px (LEC-022) y la comida comida de la disponible; el control
positivo (la sensibilidad a la brújula en las mismas filas); la sensibilidad por etapa (0 y 1); las ventanas (26-30 a
146-150), también por semilla; el Spearman con el fitness (lo que ve la selección) por tramo; el Spearman entre los ticks
medidos y las manzanas (si los que se miden menos comen distinto); y NC contra NCB0 con la misma cuenta.

**El script.** Uno nuevo, `mediciones/analizar_comer_na.py`, con las cuentas de `analizar_comida.py`. Se probó antes de leer
nada nuevo con N en el lugar de NA y NB en el de NCB0 (`python mediciones/analizar_comer_na.py prueba
results/medicion_golpe_20261121 results/medicion_sin_llave_20261120`): da lo publicado en [comer](#comer), que controla
solo (la sensibilidad por semilla, +0,0215 · +0,0281 · +0,0182 · +0,0313 · −0,0299 y la de NB; el promedio, +0,0138 con 3
de 5; el Spearman de las 121-150, +0,102 contra +0,041), y también las tablas por tramo, por ventana y por etapa, con 0
errores.

**Controles** (en el script, por semilla y por condición): el SHA-256 publicado de los `corrida_*.csv` y `agentes_*.csv`
de NA, NCB0 y NC; 60 filas en cada una de las 150 generaciones; las manzanas de cada agente, de `f_comida`, son enteras y
suman `manzanas_prom` × 60 en cada generación, con la tolerancia del redondeo (LEC-023); `etapa_inicial` es 1 en las gens
1-30 y 0 en las 31-150; desde la 31, todas las filas tienen ticks en la etapa 0; y ninguna fila de la ventana queda sin
medir. Con `conteo`: 0 errores.

**Cómo se calculó.** `python mediciones/analizar_comer_na.py results/medicion_acercarse_camino_20261122
results/medicion_brujula_camino_20261122`, sin corridas, después de la prueba y del conteo. **Controles, hechos:** 0
errores (los de arriba, en NA, NCB0 y NC). **Después de leer el criterio** se sumó al script una cuenta sin criterio: el
tope del fitness (abajo). Con ella, la prueba sigue dando lo publicado con 0 errores, y el resto de la salida no cambia.

**El criterio** (gens 146-150; la sensibilidad a la comida en rad/tick; en negrita, donde NA cumple):

| Semilla | NA | NCB0 | NC (sin criterio) |
|---|---|---|---|
| 1 | **+0,0245** | +0,0018 | −0,0321 |
| 2 | −0,0082 | −0,0003 | −0,0162 |
| 3 | **+0,0211** | +0,0017 | −0,0044 |
| 4 | +0,0072 | +0,0007 | −0,0028 |
| 5 | −0,0126 | −0,0022 | −0,0325 |
| **Promedio** | +0,0064 | +0,0003 | −0,0176 |

1. **Giran hacia la comida: 2 de 5** (la 1 y la 3; pide 4). La 4 queda en +0,007, y la 2 y la 5 giran al revés. **No
   cumple.**
2. **Los que giran comen más que los de su generación:** el Spearman con las manzanas, mediana de las 121-150, da +0,068
   (150 generaciones) contra +0,049 de NCB0. **Cumple, con poco margen:** por semilla, NA queda arriba en 3 de 5 (+0,021 ·
   +0,012 · +0,058 · +0,125 · +0,092, contra +0,036 · +0,061 · −0,009 · +0,107 · +0,071).

**Comer no está aprendido en NA: cumple la 2 y no la 1.** NC, con la misma cuenta: la 1 en 0 de 5, la 2 da +0,066.

**Dentro de cada generación** (Spearman con la sensibilidad a la comida, mediana de las generaciones del tramo de las 5
semillas y, entre paréntesis, la parte con r > 0):

| Gens | 1-30 | 31-60 | 61-90 | 91-120 | 121-150 |
|---|---|---|---|---|---|
| NA, con las manzanas | +0,086 (74%) | +0,117 (80%) | +0,087 (71%) | +0,082 (73%) | +0,068 (65%) |
| NA, con el fitness | +0,114 (73%) | **+0,155** (73%) | +0,013 (52%) | +0,018 (55%) | **−0,075** (38%) |
| NC, con las manzanas | +0,115 (77%) | +0,065 (72%) | +0,077 (71%) | +0,081 (70%) | +0,066 (73%) |
| NC, con el fitness | +0,098 (72%) | +0,047 (59%) | +0,068 (63%) | +0,010 (51%) | −0,030 (46%) |
| NCB0, con las manzanas | +0,035 (63%) | +0,021 (55%) | +0,018 (53%) | +0,047 (66%) | +0,049 (64%) |
| NCB0, con el fitness | +0,021 (57%) | −0,007 (47%) | −0,002 (48%) | +0,016 (54%) | +0,008 (53%) |
| N (Sesión 2), con el fitness | +0,141 (80%) | +0,180 (78%) | +0,024 (56%) | +0,047 (57%) | +0,040 (60%) |

- **Girar hacia la comida sigue haciendo comer más:** en todos los tramos, NA arriba de NCB0.
- **Pero desde la 60 la selección no lo ve, y al final lo castiga:** con el fitness, +0,155 en las 31-60 y −0,075 en las
  121-150, con r > 0 en el 38% de las generaciones. En N bajaba a +0,02 · +0,05, sin pasar a negativo.
- Los ticks medidos contra las manzanas (sin criterio, 121-150): NA +0,128, NC +0,207. En NCB0, +0,890: ahí se mide la
  vida entera, y el que vive más come más.

**Por ventana** (promedio de las 5 semillas: la sensibilidad a la comida · las manzanas por 1.000 px · la comida comida de
la disponible):

| Gens | 26-30 | 31-35 | 56-60 | 86-90 | 116-120 | 146-150 |
|---|---|---|---|---|---|---|
| NA | +0,015 · 0,76 · 91% | +0,016 · 0,76 · 93% | **+0,025** · 0,63 · 84% | +0,012 · 0,54 · 73% | +0,002 · 0,52 · 69% | +0,006 · 0,48 · 77% |
| NC | +0,011 · 0,68 · 82% | +0,008 · 0,66 · 82% | +0,007 · 0,54 · 76% | −0,005 · 0,48 · 75% | −0,019 · 0,43 · 70% | −0,018 · 0,43 · 65% |
| NCB0 | +0,001 · 0,97 · 29% | +0,001 · 1,04 · 31% | +0,002 · 1,06 · 30% | −0,001 · 0,94 · 29% | +0,001 · 0,98 · 28% | 0,000 · 1,12 · 33% |
| N (Sesión 2) | +0,026 · 0,86 · 91% | +0,030 · 0,85 · 95% | +0,047 · 0,80 · 91% | +0,038 · 0,70 · 88% | +0,022 · 0,75 · 84% | +0,014 · 0,77 · 84% |

- **Dónde se pierde:** como en la Sesión 2, la sensibilidad sube hasta las 56-60 (+0,025; tres semillas arriba de 0,02) y
  después cae (+0,002 en las 116-120), mientras se aprende la cadena: la puerta de madera pasa de 15,0 a 39,6 por
  generación en esas mismas ventanas ([acercarse por el camino](#acercarse-camino)). Con NA sube menos que con N (+0,025
  contra +0,047).
- **Por semilla** (NA, de 26-30 a 146-150): la 1 (+0,014 · +0,017 · +0,043 · +0,042 · +0,036 · +0,024) y la 3 (+0,033 ·
  +0,040 · +0,048 · +0,025 · +0,032 · +0,021) la mantienen; la 4 la pierde después de las 56-60 (+0,042 · +0,004 · −0,001
  · +0,007); la 2 y la 5 no la tienen nunca (de −0,029 a +0,009).
- **Por etapa** (gens 146-150): NA, +0,012 en la etapa 0 y +0,003 en la 1; NC, −0,021 y −0,015.

**Se informan, sin criterio** (gens 146-150; NA · NCB0 · NC): las manzanas por 1.000 px, 0,481 · 1,119 · 0,433; la comida
comida de la disponible, el 77% · 33% · 65%; las manzanas por agente, 0,988 · 0,389 · 0,849; la distancia, 2.049 · 348 ·
1.965 px; el término de la comida, 6,98 · 2,31 · 6,16; **la sensibilidad a la brújula** (el control positivo, en las
mismas filas), +0,1189 · −0,0006 · +0,1109; la edad, 1.046 · 1.030 · 1.041 ticks.

**El tope del fitness** (sin criterio, sumado después de leer). `_calculate_fitness` (`advanced_agent.py`) recorta la suma
de los términos a [0, 100], y a 50 + 50 × la parte vivida de `BASE_TICKS`. La parte de los agentes con el fitness en 100:

| Gens | 26-30 | 31-35 | 56-60 | 86-90 | 116-120 | 146-150 |
|---|---|---|---|---|---|---|
| NA | 11% | 13% | 27% | 52% | 67% | **74%** |
| NC | 11% | 6% | 15% | 34% | 52% | 56% |
| N (Sesión 2) | 0% | 0% | 0% | 1% | 2% | 2% |
| NCB0 | 0% | 0% | 0% | 0% | 0% | 0% |

- **En NA, en las 146-150, el 74% de los agentes está en 100** (por semilla, 61% · 78% · 83% · 74% · 72%), y a esos les
  sobran 96 puntos (mediana). Los términos suman 172,4 por agente en promedio (acercarse 116,7, el puzzle 43,7,
  supervivencia 10,0, comida 7,0, agua −4,9), y el fitness da 91,1. En N sumaban 69,2.
- **Por la etapa en que terminan** (NA, gens 146-150; agentes, en el tope, la suma de los términos, mediana):

  | Etapa | 0 | 1 | 2 | 3 | 4 | 5 |
  |---|---|---|---|---|---|---|
  | Agentes | 130 | 276 | 70 | 826 | 78 | 120 |
  | En el tope | 0% | 4% | 99% | 100% | 100% | 100% |
  | Suma de los términos | 43 | 79 | 123 | 193 | 273 | 342 |
  | Manzanas por agente | 0,85 | 0,98 | 1,17 | 0,95 | 1,05 | 1,26 |

  **Desde que abren la puerta de madera, todos tienen el mismo fitness:** el que abre el cofre (342) y el que solo abre la
  madera (123), y el que come 3 manzanas y el que no come ninguna.

**Lectura.**
1. **Comer no está aprendido en NA:** cumple la 2 (+0,068 contra +0,049; por semilla, 3 de 5) y no la 1 (2 de 5, +0,0064).
   La medida ve un giro aprendido en las mismas filas: la sensibilidad a la brújula da +0,119.
2. **Se pierde donde se perdía en la Sesión 2:** sube hasta las 56-60 y cae mientras se aprende la cadena. Dos semillas no
   la tienen nunca, y con NC termina negativa en las 5.
3. **Los que giran hacia la comida comen más, pero la selección deja de verlo desde la 60 y al final lo castiga** (−0,075
   con el fitness en las 121-150).
4. **El tope del fitness esconde la comida.** En las 146-150, el 74% de los agentes tiene el fitness en 100: los que abren
   la puerta de madera. A esos una manzana más no les cambia nada. La selección ve la comida solo en el 26% que no la abre,
   y ahí comer compite con la llave y la puerta, que pagan 40 por paso más su premio (en la Sesión 3, con la comida al
   doble, la llave cayó). Una explicación posible del −0,075, sin medir: entre los de la etapa 0 y 1, el que se desvía hacia la comida
   llega menos a la llave y a la puerta. El tope pesa más a medida que se aprende la cadena: el 2% en N, el 56% en NC y el
   74% en NA. Ninguna medición anterior lo miró (LEC-028).
5. **El tope también esconde los pasos 4 a 6:** para la selección, el que abre el cofre vale lo mismo que el que solo abre
   la puerta de madera. Los pasos 4 a 6 pasan 5 de 5 con NA ([acercarse por el camino](#acercarse-camino)), y lo que la
   selección premió para darlos fue llegar a la puerta de madera y abrirla. Una explicación posible, sin medir: los da lo
   mismo que aprendieron para los pasos 2 y 3, seguir la brújula y golpear.
6. **Comen más que NC** (0,99 manzanas contra 0,85), sin girar más hacia la comida: caminan 2.049 px.

**Qué sugiere** (lo decide Fer, decisión 9):
- **Sacar el tope del fitness, un cambio contra NA.** Hoy el fitness es la suma de los términos recortada a [0, 100] y a 50
  + 50 × la parte vivida de `BASE_TICKS`. Sin el tope, sería la suma con piso en 0 (el término de supervivencia ya cuenta
  lo vivido). Es código: va con un switch apagado por defecto y sus tests (decisión 7). Escalar los pesos con `pesos=`
  daría lo mismo para la selección (ordena por fitness), pero es una docena de pesos, van en el nombre del archivo, y la
  ruta pasaría los 260 caracteres (LEC-026). El diseño va en el spec antes del código, como los otros switches. Ahí hay que
  decidir qué pasa con el tope por tiempo vivido, y qué más lee el fitness como si fuera de 0 a 100: el color de los agentes
  (`fitness / 100`), el panel, el boletín y los umbrales de la guía del modo guiado (30 y 65). Lo de la guía importa
  porque el switch sería común a los dos modos.
  - **Qué se espera:** la selección ve la comida en todos, y también los pasos 4 a 6. **Puede no alcanzar para comer:** en
    N casi nadie llegaba al tope, y la selección tampoco veía la comida desde la 60 (+0,02 a +0,05), porque compite con la
    llave. Si no alcanza, el próximo cambio es `FITNESS_FOOD`, contra la referencia sin tope.
  - **La medición:** el criterio de la decisión 6, con las guardas de los pasos 2 a 6 (la decisión 5, contra NCB0). Antes,
    el control de que sin evolución el switch no cambia lo que hacen (como el de la Sesión 7). Si es así, NCB0 sigue siendo
    la línea base. Son 5 corridas (~1 h 40).
- **Subir `FITNESS_FOOD` con el tope, no:** al 74% no le cambia nada, y en el resto compite con la llave.
- **El paso 7, todo junto, depende de esto:** si el tope sale y comer pasa, esa tanda es la candidata a corrida final.
- **Que comer haga falta para vivir** (la otra forma de que se aprenda): hoy la energía alcanza para la generación sin
  comer, y con 70 manzanas sin reponer no alcanza para que coman todos (LEC-022). Pide comida que rebrota, el ítem 7 del
  [BACKLOG](../product/BACKLOG.md). Es una mecánica nueva, para después de este spec, salvo que Fer decida otra cosa.

**Decidido por Fer (2026-11-23):** para comer se prueba sacar el tope del fitness, con un switch apagado por defecto,
contra NA. Lo diseña e implementa la próxima sesión, con sus controles, y la tanda va en la siguiente ([el
spec](../specs/done/PUZZLE_SOLOS.md)). Para el diseño (sin criterio, después de decidir): en NA, en las 31-150, el tope
por tiempo vivido recorta el 0,1% de las filas (39 de 36.000) y el piso en 0, 19.

<a id="sin-tope"></a>
## El fitness sin tope: comer y los pasos 2 a 6, contra la línea base de la referencia (2026-11-23)

**La pregunta** (sesión 9 del spec [Que aprendan el puzzle solos](../specs/done/PUZZLE_SOLOS.md): SOLOS-01 con su
decisión 6, y SOLOS-02 a 06 como guardas): si la selección ordena por la suma de los términos del fitness, sin el tope de
100 (`FITNESS_SIN_TOPE`, decidido por Fer en [comer en la referencia nueva](#comer-na)), ¿comer pasa? ¿Y los pasos 2 a 6
siguen pasando?

**El cambio.** La sección [El fitness sin tope](../specs/done/PUZZLE_SOLOS.md#el-fitness-sin-tope) del spec. Con el
switch, `fitness` es la suma de los términos con piso en 0, sin el recorte a 100 y sin el tope por tiempo vivido (que vale
100 como mucho). La mutación adaptativa de `evolve` y la guía del modo guiado siguen leyendo el de 0 a 100
(`fitness_con_tope`, nuevo): **cambia solo el orden de la selección** (Fer, Sesión 9). Sin eso hubieran sido dos cambios:
en NA, el tope dispara la mutación adaptativa (la tasa, de 0,3 a 0,5) en 33 de las 150 generaciones de las 121-150 (62 de
600 en las 31-150; en N, casi nunca), y sin tope el desvío crece y casi seguro dejaría de dispararse.

**Cómo se probó el switch, antes de la tanda.**
- **Apagado no cambia nada.** Las 6 corridas cortas (c1, c2, c3 y c5 de la Sesión 5, c6 de la 6 y c7, la configuración de
  NA), con el código de 7923e09 antes de tocarlo y otra vez con el código final, dan los mismos SHA-256 en sus 18 CSV, con
  `inconsistencias=0`; los `corrida_*.csv` de c5 y c6 dan `3db0df62…` y `2e484f8f…`, los de la Sesión 6.
- **Los tests** (`tests/test_fitness_sin_tope.py`, 11; dos líneas en `tests/test_resumen.py`): prendido, la suma pasa de
  100 y el tope por tiempo no corre, y el piso es 0; no consume azar; con 60 agentes en 100, la élite es el de más puzzle y
  la mutación se dispara igual que apagado; la guía lee el de 0 a 100; en la gen 1 de `main._simular` cambian solo las
  columnas del fitness, en los dos modos, y sin evolución, en todas las generaciones; el reporte por consola no dice "/100";
  y los flags, la ruta, el panel, el boletín y el experimento lo nombran. Dos tests que fijaban `fitness` a mano para
  activar la guía (`test_reglas.py` y `test_puzzle.py`) fijan ahora también `fitness_con_tope`. La suite completa pasa.
- **Prendido, las corridas cortas casi no cambian:** en 6 generaciones con la llave dada nadie llega lejos. En c7 con el
  switch, un agente pasa de 100 (en la gen 4) sin cambiar el orden, y la configuración de NCB0 da los mismos CSV con el
  switch y sin él (en NCB0 nadie llega al tope: 0% en todas las ventanas de las 150 generaciones). Como control no dicen
  nada, así que se forzó el tope.
- **Forzado** (c8 y b8: c7 y la corta de NCB0 con `FITNESS_SURVIVAL:1,FITNESS_SURVIVAL_MAX:2000`, así todos pasan de 100;
  el fitness de la gen 1 va de 950 a 993), sin el switch y con él:
  - con evolución, en la gen 1 cambian solo las columnas del fitness del `corrida_*.csv` y, en `agentes_*.csv` alineadas
    por `id`, `fitness`, `lugar`, `en_pool`, `elite` y `aporte`. Desde la gen 2 cambia todo: la selección es otra. El de 0
    a 100 de la gen 1 con el switch es el fitness sin el switch, en los 60;
  - sin evolución, en las 6 generaciones cambian solo `fitness`, `lugar`, `en_pool` y `elite`, y las columnas del fitness
    del `corrida_*.csv`: lo que hacen es lo mismo. **La línea base sigue siendo NCB0,** y no se corre otra vez;
  - `inconsistencias=0` con el switch: los términos suman `fitness` (la suma con piso en 0), y la cuenta con los topes da
    `fitness_con_tope`.

**Diseño.** Un solo cambio contra la referencia vigente, NA (decisión 4): el orden de la selección. 5 corridas, a la vez:
- **NT,** la referencia con el fitness sin tope: `medir_puerta.py . results/medicion_sin_tope_20261123 S evolucion 150
  acercarse deslizar fortalezas-moviles curriculo=30 sens-etapa0 sens-golpe cruce=0.2
  pesos=FITNESS_ACERCARSE:40,FITNESS_EXPLORATION:0,FITNESS_ANTI_CIRCLE:0,HIT_ENERGY_COST:0 hierro brujula-camino
  acercarse-camino fitness-sin-tope`.
- **NCB0 no se corre** (el control de arriba); NA tampoco: es la referencia. NA en
  `results/medicion_acercarse_camino_20261122/` y NCB0 en `results/medicion_brujula_camino_20261122/`, con sus SHA-256
  publicados.

`hierro`, `sens-etapa0` y `sens-golpe` solo miden: no cambian la corrida.

**Criterio, fijado antes de lanzar** (gens 146-150; por semilla, NT contra NCB0 de la misma semilla):
1. **Comer** (la decisión 6, con las cuentas de [comer en la referencia nueva](#comer-na)):
   - **a. giran hacia la comida:** la sensibilidad a la comida antes de abrir la puerta ((`sens_comida` + `sens_comida0`) /
     (`sens_ticks` + `sens_ticks0`), promedio de las filas de la ventana) ≥ 0,02 rad/tick y mayor que la de NCB0, en 4 de
     5 semillas. NCB0: +0,0018 · −0,0003 · +0,0017 · +0,0007 · −0,0022;
   - **b. los que giran comen más que los de su generación** (la medida independiente, LEC-018): el Spearman entre la
     sensibilidad y las manzanas de cada agente dentro de cada generación con 10 agentes medidos o más, mediana de las
     121-150 con las 5 semillas, mayor que la de NCB0 (+0,049).
   - **Comer está aprendido si cumple las dos.** Con una sola no, y se anota cuál.
2. **Las guardas, los pasos 2 a 6** (la decisión 5, con las cuentas de [acercarse por el camino](#acercarse-camino)): cada
   paso, en 4 de 5 semillas, al menos 1 agente por generación que lo da y más que NCB0 (un empate no cuenta). Si alguno deja
   de pasar, sacar el tope cuesta lo aprendido, y se anota así. Se leen con las medidas independientes de esa sección, sin
   criterio nuevo: por 1.000 px (pasos 2, 4 y 6, contra NCB0), la parte de los que tienen la llave roja que llega a la
   puerta de madera (contra NCB0, 7%) y la de los que tienen la llave dorada que llega a la de hierro (contra NA, 43%).
- **Qué diría cada resultado:**
  - **comer pasa y las guardas también:** NT cumple los seis pasos en la misma tanda, sin nada dado al nacer en la ventana.
    Es la candidata a la corrida final (paso 7); si queda en la referencia, lo decide Fer (decisión 9);
  - **comer pasa y alguna guarda cae:** que la selección vea la comida cuesta la cadena. Lo decide Fer;
  - **comer no pasa y la selección ahora ve la comida** (el Spearman de la sensibilidad con el fitness, mediana de las
    121-150, mayor que 0; en NA, −0,075): sacar el tope no alcanza, y comer compite con la llave y la puerta. El próximo
    cambio sería `FITNESS_FOOD`, contra la referencia sin tope (lo decide Fer);
  - **comer no pasa y la selección sigue sin verla** (0 o menos): el tope no era lo que la escondía, o no lo único. Se mira
    por ventana dónde se pierde.
- **Se informan, sin criterio:** NT contra NA en comer y en cada paso (por semilla y por ventana); lo que ve la selección
  (el Spearman de la sensibilidad con el fitness, por tramo); la sensibilidad por etapa y por semilla; las manzanas por
  1.000 px y la comida comida de la disponible (LEC-022); el control positivo (la sensibilidad a la brújula); el embudo y
  dónde se traba la puerta de hierro; la mutación adaptativa (con el de 0 a 100, la misma cuenta en NT y NA: en NA, 62 de
  600 en las 31-150); la parte con el de 0 a 100 en el tope (NA, 74% en las 146-150) y el fitness que ordena por la etapa
  en que terminan.

**Antes de leer el criterio,** con `conteo`: las filas de la ventana con ticks medidos y su mediana de ticks, en NT (en NA,
1.500 de 1.500 y 688; si se aprende más cadena, se mide menos vida por agente).

**Controles en la tanda.**
- Las 5 corridas terminan con `MEDICION inconsistencias=0 filas=9000` (las 5 líneas contadas, LEC-017).
- Los logs dicen `CURRICULO_HASTA_GENERACION=30` y `PESOS {..., 'HIT_ENERGY_COST': 0.0}`; la columna `pesos` termina en
  `HIT_ENERGY_COST:0`, y `brujula_camino`, `acercarse_camino` y `fitness_sin_tope` son 1 en todas las filas de
  `agentes_*.csv` y `geometria_*.csv`.
- **El costo fue 0** (LEC-010): `ENERGIA_GOLPE` da 0 por tick golpeando y sin golpear.
- **La gen 1 de NT es la de NA salvo el fitness:** en el `corrida_*.csv`, las columnas del fitness; en `agentes_*.csv`,
  alineadas por `id`, `fitness`, `lugar`, `en_pool`, `elite` y `aporte`; y el de 0 a 100 de NT es el fitness de NA.
- `etapa_inicial` es 1 en las gens 1-30 y 0 en las 31-150; los `agentes_*` del `corrida_*.csv` son la suma de `abrio` y los
  agentes con su `etapa`; las manzanas de cada agente son enteras y suman `manzanas_prom` × 60 (LEC-023); desde la 31,
  todas las filas tienen ticks en la etapa 0.
- NA y NCB0 dan su SHA-256 publicado.

**El script.** Uno nuevo, `mediciones/analizar_sin_tope.py`, con las cuentas de `analizar_comer_na.py` (comer) y de
`analizar_acercarse_camino.py` (los pasos). Se probó antes de lanzar con NA en el lugar de NT (`python
mediciones/analizar_sin_tope.py results/medicion_acercarse_camino_20261122 results/medicion_acercarse_camino_20261122
results/medicion_brujula_camino_20261122`): da lo publicado en [comer en la referencia nueva](#comer-na) (la sensibilidad
por semilla de NA y de NCB0, sus promedios, la 1 en 2 de 5 y el Spearman, +0,068 y +0,049), en [acercarse por el
camino](#acercarse-camino) (el criterio de NA contra NCB0 en los cinco pasos, la puerta de madera, 27.556 · 21.414 y 671 ·
47, y la de hierro de NA, 15.561 · 6.725 · 3.192) y el tope de NA (74%), que controla solo, con 0 errores. La mutación
adaptativa contada desde las filas de `agentes_*.csv` da lo mismo que desde el `corrida_*.csv` (62 de 600).

**Tiempo:** las 5 a la vez, ~1 h 40 (NA tardó 1 h 41 min).

**Cómo se corrió.** Las 5 a la vez, del 2026-11-23 a las 15:07:32 a las 16:59:06 (1 h 51 min). **Cómo se calculó.** `python
mediciones/analizar_sin_tope.py results/medicion_sin_tope_20261123 results/medicion_acercarse_camino_20261122
results/medicion_brujula_camino_20261122`, primero con `conteo` y después completo. **Después de leer la tanda** se sumó
una cuenta sin criterio: el Spearman de la sensibilidad con la etapa en que terminan (abajo). Con ella, el resto de la
salida no cambia.

**El conteo, antes de leer** (gens 146-150): en NT, 1.500 de 1.500 filas con ticks medidos, con una mediana de 634 ticks
(244 en la etapa 0 y 330 en la 1), y abre la puerta de madera el 73%. NA: 1.500, 688 (268 · 329), 73%. NCB0: 1.500,
1.001, 0%. Por semilla, la mediana de NT es 560 · 536 · 978 · 586 · 690 (NA: 906 · 578 · 572 · 657 · 776).

**Controles, hechos** (0 errores en el script; los propios de NT no se habían podido probar antes de lanzar):
- **Las 5 líneas `MEDICION inconsistencias=0 filas=9000`,** contadas.
- Los logs dicen el currículo y los pesos; `pesos` termina en `HIT_ENERGY_COST:0`, y `brujula_camino`, `acercarse_camino` y
  `fitness_sin_tope` son 1 en todas las filas de `agentes_*.csv` y `geometria_*.csv`.
- **El costo fue 0:** `ENERGIA_GOLPE` da 0 por tick, golpeando y sin golpear.
- **La gen 1 de NT es la de NA,** 5 de 5, también en el fitness: en la gen 1 nadie pasa el tope (nacen con la llave roja y
  nadie llega lejos), y el de 0 a 100 de NT es el fitness de NA en los 60. **Este control no ve el switch** (LEC-029): lo
  vio el control forzado de arriba. NT se separa de NA cuando alguien pasa el tope y eso cambia el orden. Contado a mano,
  sin el script: el primer fitness distinto aparece en las gens 13 · 4 · 8 · 11 · 4, y las otras columnas cambian desde la
  15 · 14 · 25 · 24 · 17.
- `etapa_inicial` es 1 en las gens 1-30 y 0 en las 31-150, y los `agentes_*` son la suma de `abrio` y los agentes con su
  `etapa`: 0 diferencias.
- NA y NCB0 dan su SHA-256 publicado.

<details><summary>SHA-256 de la tanda (se regenera con medir_puerta.py ... hierro brujula-camino acercarse-camino fitness-sin-tope desde el commit de esta sesión)</summary>

| Semilla | NT, `corrida_*.csv` | NT, `agentes_*.csv` | NT, `geometria_*.csv` |
|---|---|---|---|
| 1 | `62ac2baff3ca34e138c69bf609506f9d7576a4a3734d0eb5bd8e62357908f739` | `0716d70de1a45f788c4121eb9949a4f833a6067bfb82ffcc4a92ceb41f5ca940` | `daa36f8075ae40f3285e7bfe5dbc1f1fefc703297c03faf98e48fbfd588abb11` |
| 2 | `d21f2a2fa8d57a56bdfd9cace88ab85b4f8295e09fc23fa8f1eb59519c929db3` | `d605e421f65a6b1b8dfd4e248e9eb89440a97d648614cc0016c32317899fcd79` | `09f90893f4061f03bba64f30d9f03f75f7d5abc943151c644ba1d2419c67bda7` |
| 3 | `9d612d4a7837137c1d0322235b77e49b68807392c38f8cd04ea24a3a4fa562e1` | `2d588a78598c2462711a73f3af828f49b2d5e0a65f7ad0d13ab40040ad761ca2` | `8725d3ddc740f1e4517b8d221b27f2654f2ede8182898137a28e89f5f9a86215` |
| 4 | `9c605e8f4caac9f45c5ff0ef97615e18b51ff79cff72e95004986619eca4ee8c` | `e1c74fa6ea28bee5e30b6eb3484da1832f16b43b27f1a7ac2a486cc697515369` | `9b9fe674ece7037e790afca4dca6f1b3e477548143db019272275378bf6cab2e` |
| 5 | `6c39f421ada646aa686ed75fa83395a9c944210eea9a06db7749b2388c9b019d` | `d4d61b645246e80b7ef46a17f994552b7e2616eda18c99341650017f4d87075a` | `9e82d228474624257cb4b6a92c9c0d53a6a8db4d1034caf31bc92c4ea1acd194` |

Los de NA, en [la recompensa por acercarse, por el camino](#acercarse-camino); los de NCB0, en [la brújula por el
camino](#brujula-camino).

</details>

**El criterio, 1: comer** (gens 146-150; la sensibilidad a la comida en rad/tick; en negrita, donde NT cumple):

| Semilla | NT | NCB0 | NA (sin criterio) |
|---|---|---|---|
| 1 | −0,0288 | +0,0018 | +0,0245 |
| 2 | −0,0073 | −0,0003 | −0,0082 |
| 3 | **+0,0311** | +0,0017 | +0,0211 |
| 4 | −0,0179 | +0,0007 | +0,0072 |
| 5 | −0,0131 | −0,0022 | −0,0126 |
| **Promedio** | −0,0072 | +0,0003 | +0,0064 |

- **a. Giran hacia la comida: 1 de 5** (la 3; pide 4). **No cumple.** NA, con la misma cuenta, 2 de 5.
- **b. Los que giran comen más que los de su generación:** el Spearman con las manzanas, mediana de las 121-150, da +0,097
  (150 generaciones) contra +0,049 de NCB0. **Cumple,** y por semilla en las 5 (+0,050 · +0,145 · +0,078 · +0,118 ·
  +0,152, contra +0,036 · +0,061 · −0,009 · +0,107 · +0,071). NA, +0,068, por semilla en 3 de 5.

**Comer no está aprendido con el fitness sin tope: cumple la b y no la a,** como NA.

**El criterio, 2: las guardas** (gens 146-150; agentes por generación que dan el paso, NT · NCB0; en negrita, donde NT
cumple):

| Semilla | Llave roja | Puerta de madera | Llave dorada | Puerta de hierro | Cofre |
|---|---|---|---|---|---|
| 1 | **55,8** · 1,6 | **49,6** · 0 | **47,8** · 0 | **19,4** · 0 | **13,4** · 0 |
| 2 | **57,6** · 1,0 | **46,8** · 0 | **45,8** · 0 | **25,0** · 0 | **22,6** · 0 |
| 3 | **54,4** · 0,6 | **30,4** · 0 | **27,0** · 0 | **4,4** · 0 | **3,8** · 0 |
| 4 | **53,6** · 1,2 | **48,2** · 0 | **48,2** · 0 | **10,8** · 0 | **6,6** · 0 |
| 5 | **53,6** · 1,8 | **44,4** · 0 | **43,4** · 0 | **5,8** · 0 | **1,8** · 0 |
| **Promedio** | 55,00 · 1,24 | 43,88 · 0 | 42,44 · 0 | 13,08 · 0 | 9,64 · 0 |
| NA, la referencia (sin criterio) | 54,80 | 43,76 | 40,96 | 7,92 | 4,80 |
| NT más que NA, por semilla (sin criterio) | 2 de 5 | 4 de 5 | 4 de 5 | 4 de 5 | 4 de 5 |
| **El criterio** (pide 4 de 5) | **5 de 5: pasa** | **5 de 5: pasa** | **5 de 5: pasa** | **5 de 5: pasa** | **5 de 5: pasa** |

**Las guardas pasan las cinco:** sacar el tope no cuesta lo aprendido. **NT no cumple los seis pasos en la misma tanda:**
falta comer. De la puerta de madera al cofre, la semilla en que NT queda abajo de NA es siempre la 3.

**Las medidas independientes** (las de [acercarse por el camino](#acercarse-camino)):

| Paso | Medida | NT | Contra | Acompaña |
|---|---|---|---|---|
| 2, llave roja | por 1.000 px, gens 146-150 | 26,2 (las 5 arriba) | NCB0, 3,5 | sí |
| 3, puerta de madera | de los que tienen la llave roja, llegan a 25 px, gens 31-150 | 77% (20.360 de 26.342) | NCB0, 7% (47 de 671) | sí |
| 4, llave dorada | por 1.000 px | 20,2 | NCB0, 0 | no agrega: NCB0 da 0 |
| 5, puerta de hierro | de los que tienen la llave dorada, llegan a 25 px, gens 31-150 | 51% (8.450 de 16.728) | NA, 43% (6.725 de 15.561) | sí; por semilla, 4 de 5 |
| 6, cofre | por 1.000 px | 4,6 | NCB0, 0 | no agrega: NCB0 da 0 |

La llegada a la puerta de hierro por semilla: NT 53% · 66% · 17% · 49% · 25%, NA 42% · 48% · 58% · 43% · 23%.

**Dentro de cada generación** (Spearman con la sensibilidad a la comida, mediana de las generaciones del tramo de las 5
semillas y, entre paréntesis, la parte con r > 0; la fila de la etapa, sumada después de leer):

| Gens | 1-30 | 31-60 | 61-90 | 91-120 | 121-150 |
|---|---|---|---|---|---|
| NT, con las manzanas | +0,088 (74%) | +0,099 (75%) | +0,104 (75%) | +0,122 (81%) | +0,097 (76%) |
| NT, con el fitness | +0,098 (72%) | +0,137 (75%) | +0,039 (57%) | +0,021 (55%) | **+0,049** (61%) |
| NT, con la etapa en que terminan | +0,030 (59%) | +0,106 (67%) | +0,019 (54%) | −0,015 (46%) | +0,024 (54%) |
| NA, con las manzanas | +0,086 (74%) | +0,117 (80%) | +0,087 (71%) | +0,082 (73%) | +0,068 (65%) |
| NA, con el fitness | +0,114 (73%) | +0,155 (73%) | +0,013 (52%) | +0,018 (55%) | **−0,075** (38%) |
| NA, con la etapa en que terminan | +0,072 (66%) | +0,123 (68%) | −0,011 (48%) | +0,002 (51%) | −0,085 (37%) |
| NCB0, con las manzanas | +0,035 (63%) | +0,021 (55%) | +0,018 (53%) | +0,047 (66%) | +0,049 (64%) |
| NCB0, con el fitness | +0,021 (57%) | −0,007 (47%) | −0,002 (48%) | +0,016 (54%) | +0,008 (53%) |
| NCB0, con la etapa en que terminan | −0,079 (35%) | +0,011 (52%) | +0,011 (53%) | +0,038 (55%) | −0,011 (49%) |

- **La selección ahora ve la comida, poco:** con el fitness, +0,049 en las 121-150, con r > 0 en el 61% de las
  generaciones (NA, −0,075 y 38%).
- **Dentro de la generación, girar hacia la comida ya no cuesta cadena:** con la etapa en que terminan, NT da +0,024 en las
  121-150 y NA, −0,085. En NA, el que giraba hacia la comida llegaba menos lejos, y eso era lo que la selección castigaba.

**Por ventana** (promedio de las 5 semillas: la sensibilidad a la comida · las manzanas por 1.000 px · la comida comida de
la disponible):

| Gens | 26-30 | 31-35 | 56-60 | 86-90 | 116-120 | 146-150 |
|---|---|---|---|---|---|---|
| NT | +0,016 · 0,75 · 90% | +0,020 · 0,70 · 92% | +0,019 · 0,55 · 88% | +0,017 · 0,50 · 78% | **+0,021** · 0,48 · 75% | −0,007 · 0,47 · 73% |
| NA | +0,015 · 0,76 · 91% | +0,016 · 0,76 · 93% | +0,025 · 0,63 · 84% | +0,012 · 0,54 · 73% | +0,002 · 0,52 · 69% | +0,006 · 0,48 · 77% |
| NCB0 | +0,001 · 0,97 · 29% | +0,001 · 1,04 · 31% | +0,002 · 1,06 · 30% | −0,001 · 0,94 · 29% | +0,001 · 0,98 · 28% | 0,000 · 1,12 · 33% |

- **Con NT la sensibilidad no cae mientras se aprende la cadena,** como caía con NA: en las 116-120 da +0,021, con tres
  semillas arriba de 0,02 (NA, +0,002). **Y en las 146-150 cae:** la 1 pasa de +0,028 a −0,029 y la 2, de +0,033 a −0,007.
- **Por semilla** (NT, de 26-30 a 146-150): solo la 3 la mantiene en toda la corrida (+0,037 · +0,043 · +0,058 · +0,070 ·
  +0,064 · +0,031); la 4 la tiene hasta las 86-90 (de +0,020 a +0,028) y la pierde; la 1, la 2 y la 5 suben y bajan
  (de −0,029 a +0,033).
- **Por etapa** (gens 146-150): NT, +0,0019 en la etapa 0 y −0,0135 en la 1; NA, +0,0115 y +0,0033.

**Se informan, sin criterio** (gens 146-150; NT · NA · NCB0): las manzanas por 1.000 px, 0,473 · 0,481 · 1,119; la comida
comida de la disponible, el 73% · 77% · 33%; las manzanas por agente, 0,990 · 0,988 · 0,389; la distancia, 2.101 · 2.049 ·
348 px; el término de la comida, 7,14 · 6,98 · 2,31; **la sensibilidad a la brújula** (el control positivo, en las mismas
filas), +0,1221 · +0,1189 · −0,0006; la edad, 1.042 · 1.046 · 1.030 ticks.

**Los pasos por ventana** (agentes por generación, promedio de las 5 semillas; sin criterio):

| Gens | 26-30 | 31-35 | 56-60 | 86-90 | 116-120 | 146-150 |
|---|---|---|---|---|---|---|
| Puerta de madera, NT | 11,40 | 7,40 | 23,60 | 31,64 | 37,56 | 43,88 |
| Puerta de madera, NA | 9,16 | 7,32 | 15,00 | 30,04 | 39,56 | 43,76 |
| Llave dorada, NT | 9,80 | 7,00 | 20,12 | 30,00 | 35,92 | 42,44 |
| Llave dorada, NA | 6,40 | 6,80 | 12,68 | 27,84 | 36,28 | 40,96 |
| Puerta de hierro, NT | 0,32 | 0 | 1,08 | 10,64 | 10,00 | 13,08 |
| Puerta de hierro, NA | 0,04 | 0,32 | 0,56 | 3,96 | 7,08 | 7,92 |
| Cofre, NT | 0,04 | 0 | 0,48 | 5,44 | 7,56 | 9,64 |
| Cofre, NA | 0,04 | 0,12 | 0,40 | 2,72 | 5,04 | 4,80 |

La llave roja, NT 24,96 por generación en las 31-35 (NA, 20,12) y 55,00 en las 146-150 (NA, 54,80).

**El embudo** (sin criterio; sumados en las 5 semillas; entre paréntesis, la parte de los del paso anterior):

| | Llave roja | Puerta de madera | Llave dorada | Puerta de hierro | Cofre |
|---|---|---|---|---|---|
| NT, gens 31-150 | 26.342 | 17.639 (67%) | 16.737 (95%) | 4.275 (26%) | 2.886 (68%) |
| NA, gens 31-150 | 27.556 | 17.009 (62%) | 15.568 (92%) | 3.192 (21%) | 2.174 (68%) |
| NT, gens 146-150 | 1.375 | 1.097 (80%) | 1.061 (97%) | 327 (31%) | 241 (74%) |
| NA, gens 146-150 | 1.370 | 1.094 (80%) | 1.024 (94%) | 198 (19%) | 120 (61%) |
| NCB0, gens 31-150 | 671 | 14 (2%) | 5 (36%) | 0 | 0 |

**Dónde se traba la puerta de hierro** (gens 31-150; la cuenta de [dónde se traba](#medicion-puerta-hierro)):

| | NT | NA |
|---|---|---|
| Con la llave dorada | 16.728 | 15.561 |
| La abren | 4.275 (26%) | 3.192 (21%) |
| No llegan a 25 px | 8.278 (49%; el 66% de los que no la abren) | 8.836 (57%; el 71%) |
| Llegan sin tiempo | 3.229 (19%; el 26%) | 2.835 (18%; el 23%) |
| Llegan y no golpean ahí | 144 (1%) | 59 (0,4%) |
| No completan | 801 (5%) | 639 (4%) |

**Lo que ve la selección** (sin criterio). La parte de los agentes con el de 0 a 100 en 100, que en NT no ordena:

| Gens | 26-30 | 31-35 | 56-60 | 86-90 | 116-120 | 146-150 |
|---|---|---|---|---|---|---|
| NT | 16% | 13% | 40% | 54% | 64% | 74% |
| NA | 11% | 13% | 27% | 52% | 67% | 74% |

El fitness que ordena, por la etapa en que terminan (gens 146-150; mediana, y entre paréntesis los agentes):

| Etapa | 0 | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|
| NT (la suma) | 42 (125) | 79 (278) | 120 (36) | 198 (734) | 274 (86) | 342 (241) |
| NA (con el tope) | 43 (130) | 79 (276) | 100 (70) | 100 (826) | 100 (78) | 100 (120) |

**Con NT, la selección distingue la cadena entera:** el que abre el cofre vale 342 y el que solo abre la puerta de madera,
120 (con NA, 100 los dos). El fitness promedio, 188,7 (NA, 91,1). Cada paso suma de 37 a 78 puntos (las diferencias entre
medianas). Una manzana suma 10, y la segunda, 4 más (`FITNESS_FOOD` × √manzanas).

**La mutación adaptativa** (generaciones en que el desvío del de 0 a 100 sobre su promedio baja de 0,15, de las 150 del
tramo con las 5 semillas): NT 0 · 2 · 13 · 22 · 42 (1-30 a 121-150; 79 de 600 en las 31-150); NA 0 · 2 · 5 · 22 · 33 (62
de 600); NCB0, 0. **NT la dispara más, y no es el switch:** la regla lee el de 0 a 100, como en NA, pero la población que
lee es otra. Llega más lejos, y más agentes quedan en 100 con esa cuenta (en las 56-60, el 40% contra el 27%).

**Lectura.**
1. **Comer no está aprendido con el fitness sin tope:** cumple la b (+0,097 contra +0,049; por semilla, 5 de 5) y no la a
   (1 de 5, la 3; −0,007 en promedio). Contra NA, peor en la a (2 de 5) y mejor en la b (+0,068). La medida ve un giro
   aprendido en las mismas filas: la sensibilidad a la brújula da +0,122.
2. **Las guardas pasan:** los pasos 2 a 6, 5 de 5 cada uno. Sacar el tope no cuesta nada de la cadena.
3. **La selección ahora ve la comida, poco:** +0,049 con el fitness en las 121-150 (NA, −0,075). Es la rama fijada antes de
   lanzar, "comer no pasa y la selección ahora ve la comida", que sugería `FITNESS_FOOD` contra la referencia sin tope.
4. **Pero no es que compita con la cadena,** como decía esa rama: dentro de la generación, con NT, girar hacia la comida no
   lleva a terminar en una etapa más baja (+0,024; con NA, −0,085). Lo que queda es que **la comida pesa poco:** una
   manzana suma 10 y un paso de la cadena, de 37 a 78. La sensibilidad se ve en las manzanas (+0,097), y las manzanas son
   una parte chica del fitness (el término de la comida, 7,1 de 188,7 en promedio). Si al subir su peso compite, lo dice la
   medición: en la Sesión 3, con el tope, la comida al doble costó la llave roja.
5. **La sensibilidad no cae mientras se aprende la cadena,** como caía con NA (+0,021 en las 116-120, tres semillas arriba de
   0,02), **pero no se sostiene:** en las 146-150 la 1 y la 2 la pierden. Con una selección que la ve tan poco, sube y baja.
   Solo la 3 la mantiene en toda la corrida, y es la semilla con menos cadena (30,4 puertas de madera por generación, 4,4 de
   hierro) y la que más ticks pasa antes de abrir la puerta (978 de mediana). Una explicación posible, sin medir y con una
   sola semilla: en la 3, comer sí le quita tiempo a la llave y la puerta.
6. **Sin criterio, la cadena mejora al final:** la puerta de hierro pasa de 7,92 a 13,08 por generación y el cofre, de 4,80 a
   9,64, con NT más alta en 4 de 5 semillas en cada uno (la 3, no), y el promedio también es más alto en las 86-90 y las
   116-120. La medida
   independiente acompaña: llega a la puerta de hierro el 51% de los que tienen la llave dorada (NA, el 43%), y la abre el
   26% (el 21%). Es lo que se esperaba: con el tope, el que abre el cofre valía lo mismo que el que solo abre la puerta de
   madera. Es NT contra NA, sin criterio: 4 de 5 sale por azar el 19% de las veces (LEC-018). El margen del cofre en la
   semilla 5 sigue chico (1,8 por generación).
7. **El freno de la puerta de hierro sigue siendo llegar** (el 66% de los que no la abren), y crece "llegan sin tiempo"
   (el 26%).

**Qué sugiere** (lo decide Fer, decisión 9):
- **NT, a la referencia.** Pasa los pasos 2 a 6 en 5 de 5, con más margen al final de la cadena (la puerta de hierro, 4,4
  por generación la semilla más baja, contra 2,4; el cofre, 1,8 contra 1,2), y la selección ve la cadena entera. Contra NA
  no tiene criterio, pero va en el mismo sentido en tres ventanas y con la medida independiente. La línea base sigue siendo
  NCB0 (el control de sin evolución). Prender `FITNESS_SIN_TOPE` por defecto en `config.py` es otra decisión.
- **Para comer, `FITNESS_FOOD` en 20, contra NT,** con `pesos=` (sin código, decisión 7). Es el valor de la Sesión 3: con el
  tope, comer pasaba (4 de 5, +0,045) y costaba la llave roja y la puerta. Sin el tope, la manzana pasaría de 10 a 20, y un
  paso de la cadena vale de 37 a 78: la pregunta es si sigue costando la cadena. Mismo criterio que esta tanda (comer y las
  guardas, contra NCB0). Sin evolución, el fitness no cambia lo que hacen: NCB0 sigue sirviendo. 5 corridas, ~1 h 50.
- **Si con 20 tampoco pasa,** que comer haga falta para vivir: comida que rebrota, el ítem 7 del
  [BACKLOG](../product/BACKLOG.md). Es una mecánica nueva, para después de este spec, salvo que Fer decida otra cosa.

**Decidido por Fer (2026-11-23):** NT pasa a la referencia del spec, con NCB0 de línea base (NT en
`results/medicion_sin_tope_20261123/`, sus SHA-256 arriba; NCB0 en `results/medicion_brujula_camino_20261122/`, en [la
brújula por el camino](#brujula-camino)). El valor por defecto de `config.py` no cambia. Para comer se prueba `FITNESS_FOOD`
en 20, contra NT, con `pesos=` ([el spec](../specs/done/PUZZLE_SOLOS.md)).

<a id="comida20-sin-tope"></a>
## La comida al doble, con el fitness sin tope: comer y los pasos 2 a 6, contra la línea base de la referencia (2026-11-23)

**La pregunta** (sesión 10 del spec [Que aprendan el puzzle solos](../specs/done/PUZZLE_SOLOS.md): SOLOS-01 con su
decisión 6, y SOLOS-02 a 06 como guardas): con `FITNESS_FOOD` en 20 contra la referencia NT (decidido por Fer en [el
fitness sin tope](#sin-tope)), ¿comer pasa? ¿Y los pasos 2 a 6 siguen pasando?

**El cambio.** Un peso del fitness, con `pesos=` (sin código, decisión 7): `FITNESS_FOOD` de 10 a 20. El término de la
comida es `FITNESS_FOOD` × √manzanas: la primera manzana pasa de sumar 10 a sumar 20, y la segunda, de 4 a 8 más. En NT,
cada paso de la cadena suma de 37 a 78 (las diferencias entre las medianas por etapa, gens 146-150), y el término de la
comida es 7,1 de 188,7 en promedio. El peso cambia la suma, que ordena, y también el de 0 a 100 (`fitness_con_tope`), que
lee la mutación adaptativa: es lo que hace cualquier peso, con el switch o sin él, y se informa. Con el tope (Sesión 3, la
[comida al doble](#costo-chico-comida20)), comer pasó (4 de 5, +0,045) y costó la llave roja (28,9 por generación contra
44,5) y la puerta (0 de 5).

**Diseño.** Un solo cambio contra la referencia vigente, NT (decisión 4). 5 corridas, a la vez:
- **NF,** NT con la comida al doble: `medir_puerta.py . results/medicion_comida20_sin_tope_20261123 S evolucion 150
  acercarse deslizar fortalezas-moviles curriculo=30 sens-etapa0 sens-golpe cruce=0.2
  pesos=FITNESS_ACERCARSE:40,FITNESS_EXPLORATION:0,FITNESS_ANTI_CIRCLE:0,HIT_ENERGY_COST:0,FITNESS_FOOD:20 hierro
  brujula-camino acercarse-camino fitness-sin-tope`.
- **NCB0 no se corre:** sin evolución no corre `evolve` (cada generación nace al azar), y en el modo autónomo `decide()` no
  lee el fitness: un peso del fitness no cambia lo que hacen. NT tampoco: es la referencia. NT en
  `results/medicion_sin_tope_20261123/` y NCB0 en `results/medicion_brujula_camino_20261122/`, con sus SHA-256 publicados.

`hierro`, `sens-etapa0` y `sens-golpe` solo miden: no cambian la corrida.

**Criterio, fijado antes de lanzar** (gens 146-150; por semilla, NF contra NCB0 de la misma semilla; el de [el fitness
sin tope](#sin-tope), con NF en el lugar de NT):
1. **Comer** (la decisión 6):
   - **a. giran hacia la comida:** la sensibilidad a la comida antes de abrir la puerta ((`sens_comida` + `sens_comida0`) /
     (`sens_ticks` + `sens_ticks0`), promedio de las filas de la ventana) ≥ 0,02 rad/tick y mayor que la de NCB0, en 4 de
     5 semillas. NCB0: +0,0018 · −0,0003 · +0,0017 · +0,0007 · −0,0022;
   - **b. los que giran comen más que los de su generación** (la medida independiente, LEC-018): el Spearman entre la
     sensibilidad y las manzanas de cada agente dentro de cada generación con 10 agentes medidos o más, mediana de las
     121-150 con las 5 semillas, mayor que la de NCB0 (+0,049). Las manzanas de cada agente salen de `f_comida` dividida
     por el peso de su columna `pesos` (20 en NF, 10 en NT y NCB0).
   - **Comer está aprendido si cumple las dos.** Con una sola no, y se anota cuál.
2. **Las guardas, los pasos 2 a 6** (la decisión 5): cada paso, en 4 de 5 semillas, al menos 1 agente por generación que lo
   da y más que NCB0 (un empate no cuenta). Si alguno deja de pasar, la comida al doble cuesta la cadena también sin el
   tope, y se anota así. Se leen con las medidas independientes de [el fitness sin tope](#sin-tope), sin criterio nuevo:
   por 1.000 px (pasos 2, 4 y 6, contra NCB0), la parte de los que tienen la llave roja que llega a la puerta de madera
   (contra NCB0, 7%) y la de los que tienen la llave dorada que llega a la de hierro (contra NT, 51%).
- **Qué diría cada resultado:**
  - **comer pasa y las guardas también:** NF cumple los seis pasos en la misma tanda, sin nada dado al nacer en la ventana.
    Es la candidata a la corrida final (paso 7); si queda en la referencia, lo decide Fer (decisión 9);
  - **comer pasa y alguna guarda cae:** la comida compite con la cadena aun sin el tope. Lo decide Fer: un valor intermedio
    o comida que rebrota;
  - **comer no pasa,** ni al doble: lo próximo sería comida que rebrota, el ítem 7 del
    [BACKLOG](../product/BACKLOG.md), una mecánica nueva (lo decide Fer). Se mira si la selección la ve más que en NT (el
    Spearman de la sensibilidad con el fitness, mediana de las 121-150; NT, +0,049) y por ventana dónde se pierde.
- **Se informan, sin criterio:** NF contra NT en comer y en cada paso (por semilla y por ventana); lo que ve la selección
  (el Spearman de la sensibilidad con el fitness, por tramo) y con la etapa en que terminan; la sensibilidad por ventana,
  por semilla y por etapa; las manzanas por 1.000 px y la comida comida de la disponible (LEC-022); el control positivo
  (la sensibilidad a la brújula); el embudo y dónde se traba la puerta de hierro; la mutación adaptativa (NT, 79 de 600 en
  las 31-150); la parte con el de 0 a 100 en el tope y el fitness que ordena por la etapa en que terminan.

**Antes de leer el criterio,** con `conteo`: las filas de la ventana con ticks medidos y su mediana de ticks, en NF (en NT,
1.500 de 1.500 y 634).

**Controles en la tanda.**
- Las 5 corridas terminan con `MEDICION inconsistencias=0 filas=9000` (las 5 líneas contadas, LEC-017).
- Los logs dicen `CURRICULO_HASTA_GENERACION=30`, `CROSSOVER_RATE=0.2` y `PESOS {..., 'HIT_ENERGY_COST': 0.0,
  'FITNESS_FOOD': 20.0}`; la columna `pesos` termina en `HIT_ENERGY_COST:0,FITNESS_FOOD:20`, y `brujula_camino`,
  `acercarse_camino` y `fitness_sin_tope` son 1 en todas las filas de `agentes_*.csv` y `geometria_*.csv`.
- **El costo fue 0** (LEC-010): `ENERGIA_GOLPE` da 0 por tick golpeando y sin golpear.
- **La gen 1 de NF es la de NT salvo el fitness, y el peso se ve** (LEC-029): en el `corrida_*.csv`, solo las columnas del
  fitness; en `agentes_*.csv`, alineadas por `id`, solo `fitness`, `fitness_con_tope`, `f_comida`, `lugar`, `en_pool`,
  `elite`, `aporte` y `pesos`; las manzanas de cada agente, las de NT; y `f_comida` de NF, el doble de la de NT en cada
  agente, con la tolerancia del redondeo a 4 decimales (LEC-023). Se anota en cuántos agentes de la gen 1 `f_comida` es
  mayor que 0: con 0, el control no vería el peso.
- `etapa_inicial` es 1 en las gens 1-30 y 0 en las 31-150; los `agentes_*` del `corrida_*.csv` son la suma de `abrio` y los
  agentes con su `etapa`; las manzanas de cada agente (con el peso 20) son enteras y suman `manzanas_prom` × 60; desde la
  31, todas las filas tienen ticks en la etapa 0, y ninguna fila de la ventana queda sin medir.
- NT y NCB0 dan su SHA-256 publicado.

**El script.** Uno nuevo, `mediciones/analizar_comida20_sin_tope.py`, con las cuentas de `analizar_sin_tope.py` (NF en el
lugar de NT y NT en el de NA) y las manzanas de `analizar_comida20.py` (de `f_comida` dividida por el peso de la columna
`pesos`). Se escribió y se probó con la tanda ya lanzada, sin leerla (la tanda no depende del script: tiene las columnas de
NT). **La prueba,** con NT en el lugar de NF (`python mediciones/analizar_comida20_sin_tope.py
results/medicion_sin_tope_20261123 results/medicion_sin_tope_20261123 results/medicion_brujula_camino_20261122`): da lo
publicado en [el fitness sin tope](#sin-tope) (la sensibilidad por semilla de NT y de NCB0, sus promedios, la 1a en 1 de
5, el Spearman, +0,097 y +0,049, las guardas de NT contra NCB0, la puerta de madera, 26.342 · 20.360 y 671 · 47, la de
hierro de NT, 16.728 · 8.450 · 4.275, el tope, 74%, lo de adentro de la generación, +0,049 con el fitness y +0,024 con la
etapa, y la mutación adaptativa, 79), con 0 errores. Los controles propios de NF corren también en la prueba, con lo que se
espera de NT (pesos y log sin `FITNESS_FOOD`). **El control del peso** (`f_comida` de NF, el doble de la de NT) en la
prueba compara NT consigo misma: se probó aparte con la tanda de la Sesión 3 (la comida al doble con el tope,
`results/medicion_comida20_20261122`, contra su N): con ×2, los 60 agentes de la gen 1 de cada semilla quedan dentro de la
tolerancia (la diferencia máxima, 0,0001); con ×1, falla en los que comen (17 · 9 · 7 · 11 · 10). En la gen 1 de NT comen
13 · 7 · 6 · 8 · 10: el control va a ver el peso.

**Tiempo:** las 5 a la vez, ~1 h 50 (NT tardó 1 h 51 min).

**Cómo se corrió.** Las 5 a la vez, del 2026-11-23 a las 18:14:34 a las 20:08:00 (1 h 53 min). **Cómo se calculó.** `python
mediciones/analizar_comida20_sin_tope.py results/medicion_comida20_sin_tope_20261123 results/medicion_sin_tope_20261123
results/medicion_brujula_camino_20261122`, primero con `conteo` y después completo. **Después de leer la tanda** se sumaron
dos cuentas sin criterio: la sensibilidad de a 5 generaciones en las 121-150, por semilla, y la puerta de madera por
semilla y por ventana (abajo). Con ellas, el resto de la salida no cambia. La sensibilidad generación por generación, de la
136 a la 150, se contó aparte, sin el script.

**El conteo, antes de leer** (gens 146-150): en NF, 1.500 de 1.500 filas con ticks medidos, con una mediana de 1.000 ticks
(416 en la etapa 0 y 332 en la 1), y abre la puerta de madera el 41%. NT: 1.500, 634 (244 · 330), 73%. Por semilla, la
mediana de NF es 637 · 694 · 1.008 · 1.015 · 1.001 (NT: 560 · 536 · 978 · 586 · 690).

**Controles, hechos** (0 errores en el script):
- **Las 5 líneas `MEDICION inconsistencias=0 filas=9000`,** contadas.
- Los logs dicen el currículo, el cruce y `PESOS {..., 'HIT_ENERGY_COST': 0.0, 'FITNESS_FOOD': 20.0}`; `pesos` termina en
  `HIT_ENERGY_COST:0,FITNESS_FOOD:20`, y `brujula_camino`, `acercarse_camino` y `fitness_sin_tope` son 1 en todas las filas
  de `agentes_*.csv` y `geometria_*.csv`.
- **El costo fue 0:** `ENERGIA_GOLPE` da 0 por tick, golpeando y sin golpear.
- **La gen 1 de NF es la de NT salvo el fitness, y el peso se ve,** 5 de 5: en el `corrida_*.csv` cambian solo las columnas
  del fitness, y en `agentes_*.csv` solo las del fitness y lo que sale del orden; las manzanas son las de NT; `f_comida` es
  el doble en los 60 agentes de cada semilla, y el fitness cambia justo en los que comen (13 · 7 · 6 · 8 · 10). NF se separa
  de NT en el fitness desde la gen 1 y en lo demás desde la 2, en las 5 semillas.
- `etapa_inicial` es 1 en las gens 1-30 y 0 en las 31-150; los `agentes_*` son la suma de `abrio` y los agentes con su
  `etapa`; las manzanas (con el peso 20) son enteras y suman `manzanas_prom` × 60; desde la 31, todas las filas tienen ticks
  en la etapa 0, y ninguna fila de la ventana queda sin medir: 0 diferencias.
- NT y NCB0 dan su SHA-256 publicado.

<details><summary>SHA-256 de la tanda (se regenera con medir_puerta.py ... pesos=...,FITNESS_FOOD:20 hierro brujula-camino acercarse-camino fitness-sin-tope desde el commit de esta sesión)</summary>

| Semilla | NF, `corrida_*.csv` | NF, `agentes_*.csv` | NF, `geometria_*.csv` |
|---|---|---|---|
| 1 | `fdaefd4c1cc87ffd10b243ebf4ca2b628498f60ca2429d40d97db4a7dc5a8a28` | `866154479713baab8995e210291cb454639e4c67e0c45eb2914202ccce16bfc1` | `db40ec8510a97d44cf42908fa20117898e406227f8cfc20512e8f4129cb36931` |
| 2 | `5e35009258ecbacce4cd019a818bdd0f0dae8399b99b5ad06ed64ce7679506d7` | `45f2e3a0620b9cc89ff1e3d52c23ebfdccf32403798403f1e3834b6c60887694` | `131b78d98e2aad46bdd4619c231959508169892375d59796e4b886c368efc8c9` |
| 3 | `df6cf80a3552b7602977fff3ce98c028c9887c226ddf354672f1600c7e9e0f2a` | `caa1d7b2a77bfc504df164c637c6bd68c4b47f805df681647e06879602151c2e` | `a16e53c2638419abb1c5269b9bf9d95a099a81e3ba7f0c712f04205715739bff` |
| 4 | `b9a752385508406570190d31e5927c09dc129ca92ebe3081e42959d7b495081a` | `e57f9184583492f19c5b3c8b991ada729064ecd6033243eb306758d208350082` | `889e20b7c97a65dad8617945b6e98bf0ec6609a4b53e367f7ab2c877fb0b44f8` |
| 5 | `1c3225e249017d3fa68b692aca8ed3ebf4ecedebef2086c1863724dfc3fcb137` | `085db3a2c584959e7f1192d991e883c3dca100613db4fba544683c79d2b258a8` | `fda46dbc24b553e23d318af410eb92ed1506d8a11877bab46e3bfcd73cdb058e` |

Los de NT, en [el fitness sin tope](#sin-tope); los de NCB0, en [la brújula por el camino](#brujula-camino).

</details>

**El criterio, 1: comer** (gens 146-150; la sensibilidad a la comida en rad/tick; en negrita, donde NF cumple):

| Semilla | NF | NCB0 | NT (sin criterio) |
|---|---|---|---|
| 1 | +0,0096 | +0,0018 | −0,0288 |
| 2 | −0,0121 | −0,0003 | −0,0073 |
| 3 | +0,0042 | +0,0017 | +0,0311 |
| 4 | **+0,0207** | +0,0007 | −0,0179 |
| 5 | −0,0028 | −0,0022 | −0,0131 |
| **Promedio** | +0,0039 | +0,0003 | −0,0072 |

- **a. Giran hacia la comida: 1 de 5** (la 4; pide 4). **No cumple.** NT, con la misma cuenta, 1 de 5 (la 3); NF más que NT
  en 3 de 5.
- **b. Los que giran comen más que los de su generación:** el Spearman con las manzanas, mediana de las 121-150, da +0,133
  (150 generaciones) contra +0,049 de NCB0. **Cumple,** y por semilla en 4 de 5 (+0,136 · +0,207 · +0,166 · +0,146 · +0,064,
  contra +0,036 · +0,061 · −0,009 · +0,107 · +0,071). NT, +0,097.

**Comer no está aprendido con la comida al doble: cumple la b y no la a,** como NT y NA.

**El criterio, 2: las guardas** (gens 146-150; agentes por generación que dan el paso, NF · NCB0; en negrita, donde NF
cumple):

| Semilla | Llave roja | Puerta de madera | Llave dorada | Puerta de hierro | Cofre |
|---|---|---|---|---|---|
| 1 | **58,0** · 1,6 | **46,4** · 0 | **42,0** · 0 | **18,0** · 0 | **11,4** · 0 |
| 2 | **53,0** · 1,0 | **44,4** · 0 | **43,4** · 0 | **11,2** · 0 | **8,6** · 0 |
| 3 | **24,2** · 0,6 | **9,0** · 0 | **1,2** · 0 | 0 · 0 | 0 · 0 |
| 4 | **48,0** · 1,2 | 0 · 0 | 0 · 0 | 0 · 0 | 0 · 0 |
| 5 | **53,2** · 1,8 | **22,4** · 0 | **17,8** · 0 | 0,6 · 0 | 0 · 0 |
| **Promedio** | 47,28 · 1,24 | 24,44 · 0 | 20,88 · 0 | 5,96 · 0 | 4,00 · 0 |
| NT, la referencia (sin criterio) | 55,00 | 43,88 | 42,44 | 13,08 | 9,64 |
| NF más que NT, por semilla (sin criterio) | 1 de 5 | 0 de 5 | 0 de 5 | 0 de 5 | 0 de 5 |
| **El criterio** (pide 4 de 5) | **5 de 5: pasa** | **4 de 5: pasa** | **4 de 5: pasa** | **2 de 5: no pasa** | **2 de 5: no pasa** |

**Las guardas no pasan: la puerta de hierro y el cofre caen,** 2 de 5 cada uno (antes, 5 de 5). La puerta de madera y la
llave dorada pasan en el mínimo: la semilla 4 no abre la puerta en toda la corrida, y la 3 agarra la llave dorada 1,2 veces
por generación. Cada paso queda debajo de NT en promedio, y en casi todas las semillas. **La comida al doble cuesta la
cadena también sin el tope.**

**Las medidas independientes** (las de [el fitness sin tope](#sin-tope)):

| Paso | Medida | NF | Contra | Acompaña |
|---|---|---|---|---|
| 2, llave roja | por 1.000 px, gens 146-150 | 23,2 (las 5 arriba) | NCB0, 3,5 | sí |
| 3, puerta de madera | de los que tienen la llave roja, llegan a 25 px, gens 31-150 | 58% (10.535 de 18.245) | NCB0, 7% (47 de 671) | sí; NT, 77% |
| 4, llave dorada | por 1.000 px | 10,1 | NCB0, 0 | no agrega: NCB0 da 0 |
| 5, puerta de hierro | de los que tienen la llave dorada, llegan a 25 px, gens 31-150 | 33% (1.837 de 5.610) | NT, 51% (8.450 de 16.728) | no: debajo de NT en las 5 semillas |
| 6, cofre | por 1.000 px | 1,9 | NCB0, 0 | no agrega: NCB0 da 0 |

La llegada a la puerta de hierro por semilla: NF 40% · 31% · 3% · 0% · 23%, NT 53% · 66% · 17% · 49% · 25%.

**Dentro de cada generación** (Spearman con la sensibilidad a la comida, mediana de las generaciones del tramo de las 5
semillas y, entre paréntesis, la parte con r > 0; NCB0, en [el fitness sin tope](#sin-tope)):

| Gens | 1-30 | 31-60 | 61-90 | 91-120 | 121-150 |
|---|---|---|---|---|---|
| NF, con las manzanas | +0,087 (72%) | +0,086 (75%) | +0,112 (81%) | +0,147 (87%) | **+0,133** (89%) |
| NF, con el fitness | +0,124 (75%) | +0,114 (72%) | +0,129 (69%) | +0,123 (69%) | +0,016 (55%) |
| NF, con la etapa en que terminan | +0,027 (52%) | +0,012 (54%) | +0,035 (55%) | +0,063 (57%) | −0,002 (49%) |
| NT, con las manzanas | +0,088 (74%) | +0,099 (75%) | +0,104 (75%) | +0,122 (81%) | +0,097 (76%) |
| NT, con el fitness | +0,098 (72%) | +0,137 (75%) | +0,039 (57%) | +0,021 (55%) | +0,049 (61%) |
| NT, con la etapa en que terminan | +0,030 (59%) | +0,106 (67%) | +0,019 (54%) | −0,015 (46%) | +0,024 (54%) |

- **La selección ve la comida más que en NT hasta la 120** (con el fitness, de +0,114 a +0,129; NT, de +0,021 a +0,137),
  **y en las 121-150 casi no:** +0,016 (NT, +0,049).
- Dentro de la generación, girar hacia la comida no lleva a terminar más abajo en la cadena (+0,063 en las 91-120, −0,002
  en las 121-150).

**Por ventana** (promedio de las 5 semillas: la sensibilidad a la comida · las manzanas por 1.000 px · la comida comida de
la disponible):

| Gens | 26-30 | 31-35 | 56-60 | 86-90 | 116-120 | 146-150 |
|---|---|---|---|---|---|---|
| NF | +0,024 · 0,74 · 93% | +0,030 · 0,71 · 96% | +0,034 · 0,64 · 89% | +0,028 · 0,67 · 88% | +0,033 · 0,59 · 87% | **+0,004** · 0,53 · 80% |
| NT | +0,016 · 0,75 · 90% | +0,020 · 0,70 · 92% | +0,019 · 0,55 · 88% | +0,017 · 0,50 · 78% | +0,021 · 0,48 · 75% | −0,007 · 0,47 · 73% |

**Por semilla: la sensibilidad a la comida · la puerta de madera por generación** (sumada después de leer, sin criterio):

| Semilla | 26-30 | 31-35 | 56-60 | 86-90 | 116-120 | 146-150 |
|---|---|---|---|---|---|---|
| NF 1 | +0,056 · 0 | +0,061 · 0 | +0,078 · 0,4 | +0,036 · 13,0 | +0,026 · 41,4 | +0,010 · 46,4 |
| NF 2 | +0,007 · 1,6 | +0,030 · 0 | +0,002 · 42,8 | −0,036 · 40,4 | −0,001 · 44,4 | −0,012 · 44,4 |
| NF 3 | +0,026 · 0 | +0,027 · 0 | +0,044 · 1,2 | +0,043 · 0,2 | +0,043 · 2,4 | +0,004 · 9,0 |
| NF 4 | +0,012 · 0 | +0,007 · 0 | +0,003 · 0 | +0,033 · 0 | +0,080 · 0 | +0,021 · 0 |
| NF 5 | +0,023 · 0 | +0,027 · 0,4 | +0,041 · 0,2 | +0,064 · 0 | +0,019 · 2,2 | −0,003 · 22,4 |
| NT 1 | +0,001 · 2,8 | +0,011 · 2,2 | +0,002 · 42,4 | +0,015 · 51,8 | +0,028 · 47,0 | −0,029 · 49,6 |
| NT 2 | +0,012 · 41,2 | +0,009 · 28,4 | −0,015 · 39,4 | −0,008 · 39,0 | +0,033 · 46,6 | −0,007 · 46,8 |
| NT 3 | +0,037 · 2,6 | +0,043 · 0,2 | +0,058 · 0 | +0,070 · 8,8 | +0,064 · 12,4 | +0,031 · 30,4 |
| NT 4 | +0,028 · 10,0 | +0,025 · 5,8 | +0,028 · 35,6 | +0,020 · 36,0 | −0,004 · 40,8 | −0,018 · 48,2 |
| NT 5 | +0,002 · 0,4 | +0,009 · 0,4 | +0,020 · 0,6 | −0,014 · 22,6 | −0,016 · 41,0 | −0,013 · 44,4 |

- **NF aprende a girar hacia la comida y lo pierde al final:** 4 semillas arriba de 0,02 en las 31-35 y en las 86-90 (sin
  comparar con NCB0 en esas ventanas). De a 5 generaciones (sumada después de leer), 4 en las 131-135 y las 136-140, y 1
  en las 146-150: la 1, +0,031 · +0,030 · +0,028 · +0,027 · +0,020 · +0,010; la 3, de +0,024 a +0,026 hasta la 145 y +0,004;
  la 4, de +0,069 a +0,021; la 5, de +0,009 a +0,022 y −0,003; la 2, alrededor de 0.
- **No es un salto de la medición:** la sensibilidad no depende de la generación en `medir_puerta.py`, y generación por
  generación baja de a poco (la 4 desde la 136, la 1 desde la 147).
- **En NF, cada semilla la pierde cuando aprende la puerta:** la 2 en las 56-60, la 1 de a poco desde las 86-90, la 3 y la
  5 en las 146-150 (la puerta pasa de 2,4 a 9,0 y de 2,2 a 22,4). La 4, que no abre la puerta en toda la corrida, es la
  única que la conserva. En NT es menos claro: la 3, la más atrasada en la cadena, la conserva toda la corrida, pero la 1 y
  la 2 la recuperan en las 116-120 con la puerta ya aprendida, y la pierden al final.
- **Por etapa** (gens 146-150): NF, +0,0090 en la etapa 0 y −0,0004 en la 1; NT, +0,0019 y −0,0135.

**Se informan, sin criterio** (gens 146-150; NF · NT · NCB0): las manzanas por 1.000 px, 0,525 · 0,473 · 1,119; la comida
comida de la disponible, el 80% · 73% · 33%; las manzanas por agente, 1,057 · 0,990 · 0,389; la distancia, 2.018 · 2.101 ·
348 px; el término de la comida, 14,88 · 7,14 · 2,31; **la sensibilidad a la brújula** (el control positivo), +0,0972 ·
+0,1221 · −0,0006; la edad, 1.047 · 1.042 · 1.030 ticks.

**Los pasos por ventana** (agentes por generación, promedio de las 5 semillas; sin criterio):

| Gens | 26-30 | 31-35 | 56-60 | 86-90 | 116-120 | 146-150 |
|---|---|---|---|---|---|---|
| Llave roja, NF | 60,00 | 8,44 | 23,80 | 30,88 | 44,40 | 47,28 |
| Llave roja, NT | 60,00 | 24,96 | 36,56 | 48,20 | 52,12 | 55,00 |
| Puerta de madera, NF | 0,32 | 0,08 | 8,92 | 10,72 | 18,08 | 24,44 |
| Puerta de madera, NT | 11,40 | 7,40 | 23,60 | 31,64 | 37,56 | 43,88 |
| Llave dorada, NF | 0,12 | 0 | 8,20 | 9,12 | 16,12 | 20,88 |
| Llave dorada, NT | 9,80 | 7,00 | 20,12 | 30,00 | 35,92 | 42,44 |
| Puerta de hierro, NF | 0 | 0 | 0,20 | 0,72 | 3,48 | 5,96 |
| Puerta de hierro, NT | 0,32 | 0 | 1,08 | 10,64 | 10,00 | 13,08 |
| Cofre, NF | 0 | 0 | 0,16 | 0,28 | 2,20 | 4,00 |
| Cofre, NT | 0,04 | 0 | 0,48 | 5,44 | 7,56 | 9,64 |

**El embudo** (sin criterio; sumados en las 5 semillas; entre paréntesis, la parte de los del paso anterior):

| | Llave roja | Puerta de madera | Llave dorada | Puerta de hierro | Cofre |
|---|---|---|---|---|---|
| NF, gens 31-150 | 18.245 | 6.525 (36%) | 5.615 (86%) | 836 (15%) | 520 (62%) |
| NT, gens 31-150 | 26.342 | 17.639 (67%) | 16.737 (95%) | 4.275 (26%) | 2.886 (68%) |
| NF, gens 146-150 | 1.182 | 611 (52%) | 522 (85%) | 149 (29%) | 100 (67%) |
| NT, gens 146-150 | 1.375 | 1.097 (80%) | 1.061 (97%) | 327 (31%) | 241 (74%) |

**Dónde se traba la puerta de hierro** (gens 31-150): NF, con la llave dorada 5.610; la abren 836 (15%); no llegan a 25 px
3.773 (67%; el 79% de los que no la abren); llegan sin tiempo 830 (15%; el 17%); llegan y no golpean ahí 8; no completan
163 (3%). NT, en [el fitness sin tope](#sin-tope): 26%, 49% (el 66%), 19% (el 26%).

**El tope y la mutación** (sin criterio). La parte con el de 0 a 100 en 100, NF 0% · 2% · 19% · 24% · 37% · 50% (de las
26-30 a las 146-150; NT, 16% a 74%). El fitness que ordena, en las 146-150: NF 134,0 (NT, 188,7), y por la etapa en que
terminan, 46 (318) · 89 (571) · 132 (89) · 200 (373) · 280 (49) · 352 (100) (NT: 42 · 79 · 120 · 198 · 274 · 342). La
mutación adaptativa, NF 0 · 0 · 0 · 6 · 13 (de las 1-30 a las 121-150; 19 de 600 en las 31-150; NT, 79): con menos cadena,
menos agentes quedan en 100 con esa cuenta.

**Lectura.**
1. **Comer no está aprendido con la comida al doble:** cumple la b (+0,133, la más alta medida; 4 de 5 por semilla) y no la
   a (1 de 5, la 4; +0,004 en promedio).
2. **Las guardas caen:** la puerta de hierro y el cofre, 2 de 5 cada uno; la puerta de madera y la llave dorada pasan en el
   mínimo, y todo queda debajo de NT. La comida al doble cuesta la cadena también sin el tope, como con el tope en la
   Sesión 3 (allá, la llave roja y la puerta).
3. **Lo que cuesta es tiempo: la cadena se aprende más tarde, o no se aprende.** En el currículo (26-30, nacen con la llave
   roja) NF abre la puerta de madera 0,32 veces por generación, contra 11,40 en NT; después del corte encuentra la llave
   roja 8,4 veces, contra 25,0. Cada semilla aprende la puerta de 30 a 60 generaciones después que en NT: la 1 en las 86-90
   (NT, en las 56-60), la 2 en las 56-60 (NT, ya en las 26-30), la 3 y la 5 en las 146-150 (NT, en las 86-90). La 4 no la
   abre nunca (NT, desde las 56-60). Con la comida pesando el doble, al principio se aprende
   comer antes que ir a la puerta.
4. **Girar hacia la comida se aprende y se pierde al final** (sin criterio): 4 semillas arriba de 0,02 en varias ventanas
   hasta la 140, y 1 en las 146-150. En NF, cada semilla lo pierde cuando aprende la puerta, y la única que lo conserva es la
   que no la abre. Con el tope (Sesión 3), comer pasó (4 de 5) con la puerta en 0 de 5: también ahí, comer se sostenía
   donde la puerta no se aprendía.
5. **La medida de comer mira solo antes de abrir la puerta** (las etapas 0 y 1 de `medir_puerta.py`), donde la brújula
   apunta a la llave roja y a la puerta, y girar hacia la comida es desviarse. Cuando se fijó la decisión 6 (Sesión 2),
   casi nadie abría la puerta y la medida cubría la vida entera; con la cadena aprendida, cubre lo que tardan en abrirla (en
   NT, una mediana de 634 ticks de ~1.040). Después de la puerta no se mide. Una explicación posible, sin medir: comer y la
   cadena compiten por el giro mientras la brújula apunta a algo, y un peso del fitness cambia una por la otra.
6. **La comida casi no sube:** 1,06 manzanas por agente (NT, 0,99), con el 80% de la disponible comida (NT, 73%). Son 70
   manzanas sin reponer para 60 agentes (LEC-022): comer tiene techo. Cada manzana son 80 ticks más de vida (+8 de energía,
   a 0,1 por tick, `config.py`), y viven ~1.050.

**Qué sugiere** (lo decide Fer, decisión 9):
- **NF no va a la referencia:** no cumple comer y cuesta la cadena. Un valor intermedio, como 15, daría probablemente menos
  de las dos cosas, y no se sugiere.
- **Lo que sigue, la rama fijada antes de lanzar: comida que rebrota,** la ecología del ítem 7 del
  [BACKLOG](../product/BACKLOG.md). Con 70 manzanas sin reponer, comer tiene techo (se come el 73-80%, ~1 manzana por
  agente), y subir su peso solo cambia comer por cadena. Si la comida rebrota, comer alarga la vida (80 ticks por manzana), y
  en NT el 19% de los que tienen la llave dorada llega a la puerta de hierro sin tiempo: comer podría servirle a la cadena
  en lugar de competir con ella (sin medir). Es una mecánica nueva: va con un switch y sus tests, y con ella se miden otra
  vez los pasos 2 a 6.
- **Una alternativa más barata, antes o en lugar de esa:** medir la sensibilidad a la comida también después de abrir la
  puerta (las etapas 2 a 5), con un argumento nuevo de `medir_puerta.py` que no cambia la corrida, sobre NT corrida otra vez
  (sus CSV tienen que dar las columnas de hoy byte a byte). Dice si con la cadena aprendida comen después de la puerta. Si
  la decisión 6 pasara a medir ahí, lo decide Fer antes de ver esa medición: si no, sería mover el arco.
- **O cerrar el paso 1 como no aprendido** y hacer la corrida final con NT, los pasos 2 a 6. Cambia el DoD del spec.

**Decidido por Fer (2026-11-23):** para comer se prueba comida que rebrota, con un switch apagado por defecto, contra la
referencia NT ([el spec](../specs/done/PUZZLE_SOLOS.md)). NF no va a la referencia, que sigue siendo NT. Medir comer
después de la puerta queda en [mejoras futuras](../product/mejoras_futuras.md).

---

<a id="rebrota"></a>
## La comida que rebrota: comer y los pasos 2 a 6, contra su línea base (2026-11-23)

**La pregunta** (sesión 11 del spec [Que aprendan el puzzle solos](../specs/done/PUZZLE_SOLOS.md): SOLOS-01 con su
decisión 6, y SOLOS-02 a 06 como guardas): con la comida que rebrota contra la referencia NT (decidida por Fer en [la
comida al doble, sin tope](#comida20-sin-tope); dónde, cuándo y R, por Fer en la Sesión 11), ¿comer pasa? ¿Y los pasos 2 a
6 siguen pasando?

**El cambio.** La sección [La comida que rebrota](../specs/done/PUZZLE_SOLOS.md#la-comida-que-rebrota) del spec. Con el
switch `COMIDA_REBROTA` (apagado por defecto), cada manzana comida vuelve 250 ticks después (`COMIDA_REBROTA_TICKS`), la
misma manzana, en un lugar al azar con las reglas del arranque y a 35 px o más de cada agente vivo. Consume azar solo
cuando vuelve una. En NT se comen ~60 de las 70 manzanas en una vida de ~1.040 ticks, y no vuelven; con R = 250, lo comido
al principio vuelve antes de abrir la puerta de madera (en NT, una mediana de 634 ticks medidos antes de abrirla).

**Antes de tocar el código** (con el código de 745a101): las 8 corridas cortas (c1, c2, c3 y c5 de la Sesión 5, c6 de la
6, c7 de la 8, c9 con la configuración de NT y b9 con la de NCB0, 3 a 6 generaciones), en `results/sesion11_antes/`, con 0
inconsistencias; los 18 CSV de c1 a c7 son iguales a los de `results/sesion9_final/`. Sus SHA-256 son el "antes" del
control de apagado:

<details><summary>SHA-256 de las 8 corridas cortas (se regeneran con los comandos de la bitácora del spec, Sesión 10, desde 745a101)</summary>

| Corrida | `corrida_*.csv` | `agentes_*.csv` | `geometria_*.csv` |
|---|---|---|---|
| c1 | `ead177360a74f4be67cf0c42a084c5afc5a868cb97bc46481358fb2a6524c90c` | `faeb85897c41e780b6fb937776de862aef2eed3874b901e5f81c382f0c5f6296` | `94a69526ea0b33634609651ef46007b7aecb7de883fbfaaff7505fc059b0fd43` |
| c2 | `d983932d858c8b9b36288d67f4504c082308bab1b3a24ab819966a6dec3ab29d` | `ed54ac2f4c206424d63ccc7111ce2b532368a843cb7e725c40e9e891d433d528` | `109849d92012fd254baef00ca1e6343f16d58db70e483006957f62eb3bc2e4e2` |
| c3 | `8c4b17116e390052218da38f28e62c9f70763216453fb7eac420689606890f42` | `75ae4d2ade76f18fdcb1e91db1d000d4f220d94d4005b961440e8a406f2b8d06` | `fc390ec13c2ecec89f12ead779e38ad15fe16ee9c460acbedf0fcab632f2a2d2` |
| c5 | `3db0df62a5f335e77e9106f0c72ea354b2e161f11b5d797dc17ffab2147d581f` | `a35be56201b6f3ba604dc46ec0107900fc83030cca0f34dbff77682937dc4d09` | `96ce867c1cd2b5c55b63fdc3c7ecb5fa630cb47083861a5671b5881da77ed732` |
| c6 | `2e484f8f5a290977a1e5eb3fc350c4484e5cc06d523460347c6df5b986b470cd` | `4e0050b353ecfb94d10937a8b221ada8d558070c1259dd3d6f352361371b8767` | `0a66ade78a5641217471c4d5c72d447aaddf0043f074f1e792064515c9e46b71` |
| c7 | `5cb47a292c1afea402a7dee8a1a183c194f09ba38197af9b72f71863d3448601` | `3966fdb74ce8813bab9025f00f05904b6c8d10af92632cc372408b948dddc5f8` | `be89fdcecab28e7da44735b1e82aa70588a37eaa27de5f10358b9efa8f63784e` |
| c9 | `845c5d6b8817828dc95e537b9bd33d0810a72bc79eb4fc977e25f1f281cd3889` | `bd59c3a6dae7f4985deab3bf953518ceaf8727e9feb48560bd4d1fff4c01e2df` | `bf098949328ba490a38ff92e58a8df83f447dca5c8eaf2ef6f56500a85d40d05` |
| b9 | `cd8e1b0f3f42d304a21344cfbb29d91044d380bab18a790f7eedcb8d12d156cd` | `5045493553b9b21aafaf0f4f9ed6eb1ddd2027426196d874b66a6deff44da7bd` | `f75e458816ce3d0468747900ce841b4c0c4a2e26262b5e59d0d18b468b5dda46` |

</details>

**Apagado no cambia nada:** con el código final, las 8 cortas (`results/sesion11_final/`) dan los mismos 24 CSV byte a
byte, con 0 inconsistencias. La suite pasa (231 tests; 11 nuevos en `tests/test_comida_rebrota.py`). Prendido y sin
ninguna vuelta (generaciones de 60 ticks, R = 250), el CSV de `main._simular` es el de apagado: no consume azar hasta que
vuelve una manzana (un test).

**Prendido, el switch se ve** (LEC-029; c9 y b9 con `comida-rebrota`, en `results/sesion11_prendido/`, 6 generaciones, con
0 inconsistencias): la gen 1 nace igual que sin el switch (los mismos agentes, y la misma geometría al final de la gen 1),
y en ella vuelven 18 de las 21 manzanas comidas. En todas las generaciones vuelve alguna, y nunca más que las comidas (c9r:
18 · 24 · 21 · 48 · 58 · 64 de 21 · 32 · 34 · 59 · 62 · 81). Desde la gen 2 el mapa es otro: el rebrote consumió azar, y
cambia todo lo que viene después (es parte del cambio). `comida_rebrota` es 1 en todas las filas de `agentes_*.csv` y
`geometria_*.csv`, y `rebrotes` está en `geometria_*.csv`.

**Diseño.** Un solo cambio contra la referencia vigente, NT (decisión 4). **La línea base cambia:** sin evolución, la comida
que rebrota cambia lo que hacen (comen más y viven más), así que NCB0 deja de ser la línea base y la tanda lleva la suya. 10
corridas, a la vez, en `results/medicion_rebrota_20261123/`:
- **NR,** NT con la comida que rebrota: `medir_puerta.py . results/medicion_rebrota_20261123 S evolucion 150 acercarse
  deslizar fortalezas-moviles curriculo=30 sens-etapa0 sens-golpe cruce=0.2
  pesos=FITNESS_ACERCARSE:40,FITNESS_EXPLORATION:0,FITNESS_ANTI_CIRCLE:0,HIT_ENERGY_COST:0 hierro brujula-camino
  acercarse-camino fitness-sin-tope comida-rebrota`;
- **NRB0,** NCB0 con la comida que rebrota: `medir_puerta.py . results/medicion_rebrota_20261123 S sin_evolucion 150
  acercarse deslizar fortalezas-moviles curriculo=30 sens-etapa0 sens-golpe
  pesos=FITNESS_ACERCARSE:40,FITNESS_EXPLORATION:0,FITNESS_ANTI_CIRCLE:0,HIT_ENERGY_COST:0 hierro brujula-camino
  comida-rebrota`.
- NT y NCB0 no se corren: van sin criterio, NT en `results/medicion_sin_tope_20261123/` y NCB0 en
  `results/medicion_brujula_camino_20261122/`, con sus SHA-256 publicados.

`hierro`, `sens-etapa0` y `sens-golpe` solo miden: no cambian la corrida. La ruta más larga queda en 235 caracteres (< 260,
LEC-026).

**Criterio, fijado antes de lanzar** (gens 146-150; por semilla, NR contra NRB0 de la misma semilla; el de [la comida al
doble, sin tope](#comida20-sin-tope), con NR en el lugar de NF y NRB0 en el de NCB0):
1. **Comer** (la decisión 6):
   - **a. giran hacia la comida:** la sensibilidad a la comida antes de abrir la puerta ((`sens_comida` + `sens_comida0`) /
     (`sens_ticks` + `sens_ticks0`), promedio de las filas de la ventana) ≥ 0,02 rad/tick y mayor que la de NRB0, en 4 de
     5 semillas;
   - **b. los que giran comen más que los de su generación** (la medida independiente, LEC-018): el Spearman entre la
     sensibilidad y las manzanas de cada agente dentro de cada generación con 10 agentes medidos o más, mediana de las
     121-150 con las 5 semillas, mayor que la de NRB0. No depende de cuánta comida queda (LEC-022): compara agentes de la
     misma generación, con la misma comida.
   - **Comer está aprendido si cumple las dos.** Con una sola no, y se anota cuál.
2. **Las guardas, los pasos 2 a 6** (la decisión 5): cada paso, en 4 de 5 semillas, al menos 1 agente por generación que lo
   da y más que NRB0 (un empate no cuenta). Si alguno deja de pasar, la comida que rebrota le cuesta la cadena, y se anota
   así. Se leen con las medidas independientes de [el fitness sin tope](#sin-tope), sin criterio nuevo: por 1.000 px
   (contra NRB0), la parte de los que tienen la llave roja que llega a la puerta de madera (contra NRB0) y la de los que
   tienen la llave dorada que llega a la de hierro (contra NT, 51%).
- **Qué diría cada resultado:**
  - **comer pasa y las guardas también:** NR cumple los seis pasos en la misma tanda, sin nada dado al nacer en la ventana.
    Es la candidata a la corrida final (paso 7); si queda en la referencia, lo decide Fer (decisión 9), y prender
    `COMIDA_REBROTA` por defecto es otra decisión;
  - **comer pasa y alguna guarda cae:** comer, con comida en toda la generación, compite con la cadena. Lo decide Fer: otro
    R, o la cadena sin comer;
  - **comer no pasa,** ni con comida en toda la generación: se mira por ventana dónde se pierde, y si la selección la ve
    más que en NT (el Spearman de la sensibilidad con el fitness, mediana de las 121-150; NT, +0,049). Lo que queda, lo
    decide Fer: medir comer también después de la puerta ([mejoras futuras](../product/mejoras_futuras.md)), otro R, o
    cerrar el paso 1 como no aprendido (cambia el DoD del spec);
  - **si NRB0 da más pasos que NCB0** (viven más), las guardas piden más que con NT: se informa, y se lee con NR contra NT.
- **Se informan, sin criterio:** NR contra NT en comer y en cada paso (por semilla y por ventana), y NRB0 contra NCB0;
  cuánto viven y cuánto duran las generaciones (ticks, edad, vivos al final), las manzanas por agente, las que volvieron,
  la comida comida de la disponible (contando las que volvieron) y los árboles talados; lo que ve la selección (el Spearman
  de la sensibilidad con el fitness, por tramo) y con la etapa en que terminan; la sensibilidad por ventana, por semilla, de
  a 5 generaciones en las 121-150 y por etapa; la puerta de madera por semilla y por ventana; el control positivo (la
  sensibilidad a la brújula); el embudo y dónde se traba la puerta de hierro; la mutación adaptativa (NT, 79 de 600 en las
  31-150); la parte con el de 0 a 100 en el tope y el fitness que ordena por la etapa en que terminan; el tiempo de cada
  corrida.

**Antes de leer el criterio,** con `conteo`: las filas de la ventana con ticks medidos y su mediana de ticks, en NR y NRB0
(NT: 1.500 de 1.500 y 634; NCB0: 1.500 de 1.500 y 1.001).

**Controles en la tanda** (en el script):
- Las 10 corridas terminan con `MEDICION inconsistencias=0 filas=9000` (las 10 líneas contadas, LEC-017).
- Los logs dicen `CURRICULO_HASTA_GENERACION=30` y `PESOS {..., 'HIT_ENERGY_COST': 0.0}`, y `CROSSOVER_RATE=0.2` solo los
  de NR; la columna `pesos` termina en `HIT_ENERGY_COST:0`; `brujula_camino`, `acercarse_camino` y `fitness_sin_tope` son 1
  en todas las filas de NR, y `brujula_camino` en las de NRB0, en `agentes_*.csv` y `geometria_*.csv`.
- **El costo fue 0** (LEC-010): `ENERGIA_GOLPE` da 0 por tick golpeando y sin golpear.
- **El switch se ve** (LEC-029): `comida_rebrota` es 1 en todas las filas; `rebrotes` es mayor que 0 en la gen 1 y en el
  total de cada corrida, y en ninguna generación vuelven más manzanas que las comidas.
- **La gen 1 nace como la de NT** (NR) **y la de NCB0** (NRB0): los mismos agentes y, si en ninguna de las dos se taló, la
  misma geometría al final de la gen 1. Desde cuándo se separan, el mapa y la corrida, se informa.
- `etapa_inicial` es 1 en las gens 1-30 y 0 en las 31-150; los `agentes_*` del `corrida_*.csv` son la suma de `abrio` y los
  agentes con su `etapa`; las manzanas de cada agente son enteras y suman `manzanas_prom` × 60; desde la 31, todas las
  filas tienen ticks en la etapa 0, y ninguna fila de la ventana queda sin medir.
- NT y NCB0 dan su SHA-256 publicado.

**El script.** Uno nuevo, `mediciones/analizar_rebrota.py`, con las cuentas de `analizar_comida20_sin_tope.py` (NR en el
lugar de NF y NRB0 en el de NCB0), NT y NCB0 sin criterio, y la comida comida de la disponible con las que volvieron
(`rebrotes`). **La prueba, antes de lanzar,** con NT y NCB0 en el lugar de NR y NRB0 (`python mediciones/analizar_rebrota.py
results/medicion_sin_tope_20261123 results/medicion_sin_tope_20261123 results/medicion_brujula_camino_20261122`): da lo
publicado en [el fitness sin tope](#sin-tope) (la sensibilidad por semilla de NT y NCB0 y su promedio, la 1a en 1 de 5, el
Spearman, +0,097 y +0,049, las guardas de NT contra NCB0, la puerta de madera, la de hierro, el tope, lo de adentro de la
generación y la mutación adaptativa), con 0 errores. Los controles propios de NR y NRB0 corren también en la prueba, con lo
que se espera sin el switch (sin las columnas `comida_rebrota` ni `rebrotes`).

**Tiempo, estimado antes de lanzar:** NT tardó 1 h 51 (5 a la vez) y NCB0, 1 h 35 (10 a la vez, con NC). El tiempo va con
los agentes × tick. Con R = 250, el tope por energía (si comieran todo lo que vuelve) da como mucho ~2,6 veces los de NT;
si la población sostiene a los que comen bien, ~2 veces. Y 10 a la vez van más lentas (en la Sesión 6, NC tardó 2 h 18;
con 5 a la vez, ~1 h 45), hasta que terminan las de NRB0, que sin evolución comen poco y tardan poco más que NCB0: NR, de
~4 h a ~5 h 30. No hubo una corrida aparte para medirlo (ver la bitácora del spec): lo dicen las primeras generaciones de
la tanda.

**Cómo se corrió.** Las 10 a la vez con `python -u`, desde `a011ead`, del 2026-11-23 a las 22:28:19 al 2026-11-24 a la
1:16:55 (2 h 49 min). La sesión que la lanzó se cerró a los pocos minutos y la tanda siguió: los procesos no dependen de
ella. Cada corrida, en horas: NR 2,37 · 2,30 · 2,34 · 2,42 · 2,81, y NRB0 1,63 · 1,62 · 1,64 · 1,61 · 1,63 (NT, 5 a la
vez, de 1,78 a 1,86; NCB0, 1,59). **Tardó la mitad de lo estimado** (NR, de ~4 h a ~5 h 30): en las 146-150, las
generaciones de NR duran 1,7 veces las de NT en ticks (2.350 contra 1.360), pero la edad sube un 12% (1.170 contra 1.042).
Las alargan unos pocos que viven mucho, y el tiempo va con los agentes × tick. **Cómo se calculó.** `python
mediciones/analizar_rebrota.py results/medicion_rebrota_20261123 results/medicion_sin_tope_20261123
results/medicion_brujula_camino_20261122`, primero con `conteo` y después completo. **Después de leer** se sumó una cuenta
sin criterio, sin el script: por semilla y por ventana, los ticks, la edad, las manzanas por agente, la llave roja y la
puerta de madera, de los `corrida_*.csv` de NR y NT (abajo).

**El conteo, antes de leer** (gens 146-150): en NR, 1.500 de 1.500 filas con ticks medidos, con una mediana de 644 ticks
(251 en la etapa 0 y 281 en la 1), y abre la puerta de madera el 67%; por semilla, la mediana es 506 · 468 · 533 · 800 ·
1.353. En NRB0, 1.500 de 1.500 y 1.001, toda en la etapa 0 (no la abre ninguno). NT: 1.500, 634 (244 · 330), 73%; NCB0:
1.500, 1.001.

**Controles, hechos** (0 errores en el script):
- **Las 10 líneas `MEDICION inconsistencias=0 filas=9000`,** contadas.
- Los logs dicen el currículo y `PESOS {..., 'HIT_ENERGY_COST': 0.0}`, y el cruce solo los de NR; `pesos` termina en
  `HIT_ENERGY_COST:0`; `brujula_camino`, `acercarse_camino` y `fitness_sin_tope` son 1 en todas las filas de NR, y
  `brujula_camino` en las de NRB0, en `agentes_*.csv` y `geometria_*.csv`.
- **El costo fue 0:** `ENERGIA_GOLPE` da 0 por tick, golpeando y sin golpear.
- **El switch se ve:** `comida_rebrota` es 1 en todas las filas. En la gen 1 vuelven 19 · 21 · 10 · 10 · 18 manzanas (las
  mismas en NR y en NRB0), y en toda la corrida, NR 15.342 · 10.048 · 12.738 · 16.046 · 50.891 y NRB0 3.727 · 3.461 · 3.622
  · 3.457 · 3.647. No hay generación sin rebrotes, y en ninguna vuelven más manzanas que las comidas.
- **La gen 1 nace como la de NT** (NR) **y la de NCB0** (NRB0), 5 de 5: los mismos agentes y la misma geometría al final de
  la gen 1 (no se taló en ninguna). Se separan en la corrida desde la gen 1 (lo que vuelve dentro de la gen 1 cambia lo que
  comen) y en el mapa desde la 2.
- `etapa_inicial` es 1 en las gens 1-30 y 0 en las 31-150; los `agentes_*` son la suma de `abrio` y los agentes con su
  `etapa`; las manzanas son enteras y suman `manzanas_prom` × 60; desde la 31, todas las filas tienen ticks en la etapa 0,
  y ninguna fila de la ventana queda sin medir: 0 diferencias.
- NT y NCB0 dan su SHA-256 publicado.

<details><summary>SHA-256 de la tanda (se regenera con los comandos de arriba desde a011ead)</summary>

| Corrida y semilla | `corrida_*.csv` | `agentes_*.csv` | `geometria_*.csv` |
|---|---|---|---|
| NR 1 | `bd93083d89aafafae2f2ff690d1e896d35ee522b8b3f3a7ee64b858ea04e8172` | `652234b38025d4072ba79af53aaba7bf7fc2e0be90df7da4c92cd46e8ad6b6c6` | `d677cc83c5aa96ca9b88d921107fcf2fa766d6b1d74e0d542cd8e7e8b9b0eaee` |
| NR 2 | `04a03943971f7f7174d6b2c83067ee548a51211eaa3a069b5505c87c990aa7f7` | `c321e35c3633b12af6d55e9e0f578f60d22d1c5ef9b615a53f58ebf7f024b546` | `c89a3572655cd54d389422ff1a84d38c682317589602b913808d5ce405f17e47` |
| NR 3 | `4386f6cb407ef419c703add708a1dce6af937ae9efaac048869cb1193147f38c` | `a6c141d978c79c65e8c145ecb556aac8f5c319dc6bc16f50cb3251cfe51c5d52` | `83275d8e920c20c2cabc27f4781b2416c314f7a38dada7915a12b86424cb99de` |
| NR 4 | `5f1b9f4716921978c33136ed9494f6c37be87e5522ab7c3f0dfa93b84e5bca92` | `002cacf67fb26968ef8794efb03c20bcf196d121bd988cf4743024c77df75ebf` | `66722aed968a6fcbc9ec2fe362a88e018a05c399878bb851bc37ad03e6eeaefd` |
| NR 5 | `f64abfd200c092eab5e635d09f7dfdb6c3d04d3c40d3bf8720776b3f57f820c6` | `7f8d47cf212321df499a296744d4bfbc8e542b2042be7d96585d1afb1d1ce959` | `f576a3a8f20bc12c27ba9078b00f2ea586c137566f6065cee9c95eaf62a3ef49` |
| NRB0 1 | `f187f29664adb14ee473f4b14f70a46270bdc4b571262b5903c721feef4477f9` | `a85e3422c2bac158c275cff8fc8ba822096363f464c26c69addda3a3ee50a935` | `e96dc120140fbb8ccb95421473cc108869731d0933a4ccf38db48fab2cbc42de` |
| NRB0 2 | `b4e15e2801782c6276c216ebf00ac85c3f949e4e48a6e3dafbd9b09aa04e493b` | `412c07236a2059c73a0562bc4ad977e1dfdfc7a9bcde72b3461a20c854234f70` | `c2d79895b22dbc72ed5c1f2bfd2fbddc8bd724c6c6383bb0f886bf738a63c267` |
| NRB0 3 | `2f834ee38c2e1824d036626fdbe6990535e014c96d05f28fb692c74d5fd4d378` | `099c945f4022d8f8fbe108ef929858941aad5970576de492ea21aaae5e11903d` | `75fba6c7afd2bce381fbdef73a18aa84709a7fb8d490e3d82c2f673cc47e6157` |
| NRB0 4 | `05fa644d7f2a252b152b20912357a9a3687e01ff3e2c9a240acb9dfbd0032c3b` | `0c37af58b6cafe6188e39d8127379bc6382a1dce76d20562c2b774be676eaf8c` | `d7206c744170916a626afc57ef3a8b236e27001cbe71cf5215bdd5ef90ae44a2` |
| NRB0 5 | `4750d9eda7744e0be9d66033346bc04ef8065d54b537f9ba4d7cc77918e5f713` | `888a553f5e0553ba5a58fe1bc89afa19e75f220d551af98f3d4b632d79e550d2` | `21cc6ae7017c3680ebc3c0568436d676e3087a1636192289ba132788f2262f15` |

Los de NT, en [el fitness sin tope](#sin-tope); los de NCB0, en [la brújula por el camino](#brujula-camino).

</details>

**El criterio, 1: comer** (gens 146-150; la sensibilidad a la comida en rad/tick; en negrita, donde NR cumple):

| Semilla | NR | NRB0 | NT (sin criterio) |
|---|---|---|---|
| 1 | −0,0229 | +0,0022 | −0,0288 |
| 2 | +0,0090 | +0,0017 | −0,0073 |
| 3 | **+0,0416** | +0,0024 | +0,0311 |
| 4 | **+0,0273** | −0,0015 | −0,0179 |
| 5 | **+0,0589** | −0,0005 | −0,0131 |
| **Promedio** | +0,0228 | +0,0009 | −0,0072 |

- **a. Giran hacia la comida: 3 de 5** (la 3, la 4 y la 5; pide 4). **No cumple.** NT, con la misma cuenta contra NCB0, 1 de
  5, y NF, 1 de 5. NR más que NT en 5 de 5.
- **b. Los que giran comen más que los de su generación:** el Spearman con las manzanas, mediana de las 121-150, da +0,134
  (150 generaciones) contra +0,031 de NRB0. **Cumple,** y por semilla en 5 de 5 (+0,072 · +0,078 · +0,154 · +0,137 · +0,308,
  contra +0,051 · +0,014 · +0,031 · +0,077 · +0,012). NT, +0,097; NCB0, +0,049.

**Comer no está aprendido con la comida que rebrota: cumple la b y no la a,** como NA, NT y NF. La a queda más cerca que
en ellas (3 de 5; NA, 2 de 5; NT y NF, 1 de 5).

**El criterio, 2: las guardas** (gens 146-150; agentes por generación que dan el paso, NR · NRB0; en negrita, donde NR
cumple):

| Semilla | Llave roja | Puerta de madera | Llave dorada | Puerta de hierro | Cofre |
|---|---|---|---|---|---|
| 1 | **58,6** · 1,0 | **54,8** · 0 | **54,0** · 0 | **35,2** · 0 | **30,8** · 0 |
| 2 | **57,6** · 0,8 | **55,0** · 0 | **54,0** · 0 | **35,8** · 0 | **31,0** · 0 |
| 3 | **56,4** · 0,8 | **51,4** · 0 | **50,6** · 0 | **21,2** · 0 | **16,8** · 0 |
| 4 | **57,4** · 1,8 | **38,6** · 0 | **29,0** · 0 | **1,6** · 0 | 0,8 · 0 |
| 5 | **14,6** · 0,8 | 0 · 0 | 0 · 0 | 0 · 0 | 0 · 0 |
| **Promedio** | 48,92 · 1,04 | 39,96 · 0 | 37,52 · 0 | 18,76 · 0 | 15,88 · 0 |
| NT, la referencia (sin criterio) | 55,00 | 43,88 | 42,44 | 13,08 | 9,64 |
| NR más que NT, por semilla (sin criterio) | 3 de 5 | 3 de 5 | 3 de 5 | 3 de 5 | 3 de 5 |
| **El criterio** (pide 4 de 5) | **5 de 5: pasa** | **4 de 5: pasa** | **4 de 5: pasa** | **4 de 5: pasa** | **3 de 5: no pasa** |

**Las guardas no pasan: el cofre cae,** 3 de 5 (la 4, 0,8 por generación; la 5, 0). La puerta de madera, la llave dorada
y la puerta de hierro pasan en el mínimo, con la 5 en 0 y la 4 apenas (la puerta de hierro, 1,6). **Con el criterio, la
comida que rebrota le cuesta la cadena.** No en todas las semillas: en la 1, la 2 y la 3 la cadena termina mejor que en
NT (la puerta de hierro, 35,2 · 35,8 · 21,2 contra 19,4 · 25,0 · 4,4; el cofre, 30,8 · 31,0 · 16,8 contra 13,4 · 22,6 ·
3,8), y en promedio la puerta de hierro y el cofre quedan arriba de NT. Lo que cae son dos semillas: la 4 aprende la
puerta de madera recién en las 146-150, y la 5 no la aprende.

**Las medidas independientes** (las de [el fitness sin tope](#sin-tope)):

| Paso | Medida | NR | Contra | Acompaña |
|---|---|---|---|---|
| 2, llave roja | por 1.000 px, gens 146-150 | 22,4 (las 5 arriba) | NRB0, 2,8 | sí |
| 3, puerta de madera | de los que tienen la llave roja, llegan a 25 px, gens 31-150 | 82% (21.408 de 26.229) | NRB0, 7% (53 de 773) | sí; NT, 77% |
| 4, llave dorada | por 1.000 px | 17,6 | NRB0, 0 | no agrega: NRB0 da 0 |
| 5, puerta de hierro | de los que tienen la llave dorada, llegan a 25 px, gens 31-150 | 63% (9.781 de 15.648) | NT, 51% (8.450 de 16.728) | sí en total; por semilla, arriba de NT en 3 de 5 |
| 6, cofre | por 1.000 px | 7,6 | NRB0, 0 | no agrega: NRB0 da 0 |

La llegada a la puerta de hierro por semilla: NR 70% · 75% · 44% · 18% · 0%, NT 53% · 66% · 17% · 49% · 25%.

**Dentro de cada generación** (Spearman con la sensibilidad a la comida, mediana de las generaciones del tramo de las 5
semillas y, entre paréntesis, la parte con r > 0):

| Gens | 1-30 | 31-60 | 61-90 | 91-120 | 121-150 |
|---|---|---|---|---|---|
| NR, con las manzanas | +0,197 (89%) | +0,169 (85%) | +0,149 (81%) | +0,177 (82%) | **+0,134** (79%) |
| NR, con el fitness | +0,109 (72%) | +0,004 (51%) | +0,021 (55%) | +0,118 (69%) | +0,123 (65%) |
| NR, con la etapa en que terminan | −0,090 (33%) | −0,090 (40%) | −0,033 (45%) | +0,080 (62%) | +0,040 (53%) |
| NRB0, con las manzanas | +0,036 (64%) | +0,051 (61%) | +0,018 (57%) | +0,041 (63%) | +0,031 (63%) |
| NRB0, con el fitness | +0,012 (55%) | +0,020 (53%) | +0,003 (51%) | +0,006 (51%) | +0,001 (51%) |
| NT, con las manzanas | +0,088 (74%) | +0,099 (75%) | +0,104 (75%) | +0,122 (81%) | +0,097 (76%) |
| NT, con el fitness | +0,098 (72%) | +0,137 (75%) | +0,039 (57%) | +0,021 (55%) | +0,049 (61%) |
| NT, con la etapa en que terminan | +0,030 (59%) | +0,106 (67%) | +0,019 (54%) | −0,015 (46%) | +0,024 (54%) |

- **La selección ve la comida más que en NT en las 91-150:** +0,118 y +0,123 con el fitness (NT, +0,021 y +0,049; NF, en
  las 121-150, +0,016). En las 31-90, casi no (+0,004 y +0,021).
- Dentro de la generación, girar hacia la comida va con terminar más abajo en la cadena hasta la 90 (−0,090 · −0,090 ·
  −0,033) y algo más arriba desde la 91 (+0,080 · +0,040).

**Por ventana** (promedio de las 5 semillas: la sensibilidad a la comida · las manzanas por 1.000 px · la comida comida de
la disponible, contando las que volvieron):

| Gens | 26-30 | 31-35 | 56-60 | 86-90 | 116-120 | 146-150 |
|---|---|---|---|---|---|---|
| NR | +0,026 · 1,24 · 63% | +0,028 · 1,20 · 64% | +0,011 · 0,90 · 58% | +0,019 · 1,05 · 60% | +0,025 · 0,97 · 58% | +0,023 · 0,95 · 55% |
| NT | +0,016 · 0,75 · 90% | +0,020 · 0,70 · 92% | +0,019 · 0,55 · 88% | +0,017 · 0,50 · 78% | +0,021 · 0,48 · 75% | −0,007 · 0,47 · 73% |
| NRB0 | +0,001 · 1,02 · 24% | +0,001 · 1,22 · 27% | +0,002 · 1,24 · 26% | +0,000 · 1,00 · 24% | +0,000 · 0,98 · 22% | +0,001 · 1,16 · 26% |

**Por semilla: la sensibilidad a la comida · la puerta de madera por generación · las manzanas por agente** (las
manzanas, sumadas después de leer, sin criterio):

| Semilla | 26-30 | 31-35 | 56-60 | 86-90 | 116-120 | 146-150 |
|---|---|---|---|---|---|---|
| NR 1 | +0,061 · 15,4 · 4,51 | +0,054 · 8,4 · 4,12 | −0,008 · 43,4 · 1,66 | −0,001 · 49,8 · 1,04 | −0,016 · 54,2 · 0,99 | −0,023 · 54,8 · 0,84 |
| NR 2 | +0,001 · 47,2 · 1,26 | +0,006 · 29,4 · 1,46 | −0,010 · 44,2 · 1,06 | −0,025 · 52,4 · 1,17 | −0,002 · 50,8 · 1,10 | +0,009 · 55,0 · 0,97 |
| NR 3 | −0,010 · 36,4 · 0,89 | +0,004 · 15,6 · 1,13 | −0,005 · 30,8 · 1,32 | +0,017 · 43,6 · 1,47 | +0,035 · 46,8 · 1,71 | +0,042 · 51,4 · 1,50 |
| NR 4 | +0,029 · 0 · 1,95 | +0,029 · 0 · 2,05 | +0,022 · 0 · 1,51 | +0,044 · 0 · 2,18 | +0,051 · 1,8 · 1,70 | +0,027 · 38,6 · 1,23 |
| NR 5 | +0,051 · 1,8 · 3,64 | +0,049 · 0,4 · 3,78 | +0,055 · 0 · 4,84 | +0,058 · 0 · 7,67 | +0,057 · 0,2 · 6,16 | +0,059 · 0 · 8,77 |
| NT 1 | +0,001 · 2,8 · 1,09 | +0,011 · 2,2 · 1,18 | +0,002 · 42,4 · 0,94 | +0,015 · 51,8 · 0,76 | +0,028 · 47,0 · 0,88 | −0,029 · 49,6 · 0,96 |
| NT 2 | +0,012 · 41,2 · 1,15 | +0,009 · 28,4 · 1,19 | −0,015 · 39,4 · 0,91 | −0,008 · 39,0 · 0,99 | +0,033 · 46,6 · 0,85 | −0,007 · 46,8 · 0,97 |
| NT 3 | +0,037 · 2,6 · 1,30 | +0,043 · 0,2 · 1,23 | +0,058 · 0 · 1,30 | +0,070 · 8,8 · 1,29 | +0,064 · 12,4 · 1,40 | +0,031 · 30,4 · 1,18 |
| NT 4 | +0,028 · 10,0 · 1,18 | +0,025 · 5,8 · 1,42 | +0,028 · 35,6 · 1,29 | +0,020 · 36,0 · 1,18 | −0,004 · 40,8 · 1,06 | −0,018 · 48,2 · 0,94 |
| NT 5 | +0,002 · 0,4 · 1,24 | +0,009 · 0,4 · 1,10 | +0,020 · 0,6 · 1,15 | −0,014 · 22,6 · 0,97 | −0,016 · 41,0 · 0,88 | −0,013 · 44,4 · 0,91 |

- **Dos maneras de vivir, y cada semilla termina en una** (sin criterio): forrajear, comiendo lo que vuelve, o la cadena.
  La 5 forrajea toda la corrida: de 3,6 a 8,8 manzanas por agente, viven de 1.236 a 1.627 ticks y sus generaciones duran de
  2.112 a 5.326; agarran la llave roja de 7 a 15 veces por generación después del corte (las otras, ~55), y la puerta de
  madera no la abren. La 4 forrajea hasta la 120 (~2 manzanas) y aprende la puerta en las 146-150, cuando sus manzanas
  bajan a 1,23. La 1 empieza forrajeando (4,5 manzanas en las 26-30) y lo deja cuando aprende la puerta, en las 56-60. La
  2 aprende la puerta en el currículo y no forrajea nunca.
- **Las que hacen la cadena comen como en NT:** en las 146-150, la 1, 0,84 manzanas por agente, y la 2, 0,97 (NT, de 0,91
  a 1,18), con la comida volviendo toda la generación. La 3 come algo más, 1,50.
- **Girar hacia la comida sigue yendo con no hacer la cadena,** con una excepción: la 3 lo gana con la puerta ya aprendida
  (de +0,017 en las 86-90 a +0,042, con la puerta de 43,6 a 51,4) y termina con las dos. En NT, la 3 también terminaba con
  las dos (+0,031 y 30,4). La 1 lo pierde cuando aprende la puerta, y en la 4 baja cuando la aprende (de +0,051 a +0,027).
- **Por etapa** (gens 146-150): NR, +0,0196 en la etapa 0 y +0,0184 en la 1; NT, +0,0019 y −0,0135; NRB0, +0,0009 y
  +0,0128.

**Se informan, sin criterio** (gens 146-150; NR · NT · NRB0 · NCB0): las manzanas por agente, 2,66 · 0,99 · 0,44 · 0,39;
las que volvieron por generación, 160 · 0 · 26 · 0; la comida comida de la disponible (contando las que volvieron), 55% ·
73% · 26% · 33%; los ticks de la generación, 2.350 · 1.360 · 1.770 · 1.600; la edad, 1.170 · 1.042 · 1.037 · 1.030 ticks;
la distancia, 2.379 · 2.101 · 376 · 348 px; el término de la comida, 11,13 · 7,14 · 2,45 · 2,31; **la sensibilidad a la
brújula** (el control positivo), +0,1024 · +0,1221 · −0,0004 · −0,0006; los árboles talados por generación, 0,32 · 0,60 ·
0 · 0. **El tope de ticks:** en las 26-35 (un tope de 2.040 a 2.400 ticks), algunas generaciones de NR terminan por el tope
con vivos (1,7 y 0,8 al final, en promedio); en las 146-150 (7.440), 0.

**Los pasos por ventana** (agentes por generación, promedio de las 5 semillas; sin criterio):

| Gens | 26-30 | 31-35 | 56-60 | 86-90 | 116-120 | 146-150 |
|---|---|---|---|---|---|---|
| Llave roja, NR | 60,00 | 32,48 | 43,32 | 44,32 | 46,32 | 48,92 |
| Llave roja, NT | 60,00 | 24,96 | 36,56 | 48,20 | 52,12 | 55,00 |
| Puerta de madera, NR | 20,16 | 10,76 | 23,68 | 29,16 | 30,76 | 39,96 |
| Puerta de madera, NT | 11,40 | 7,40 | 23,60 | 31,64 | 37,56 | 43,88 |
| Llave dorada, NR | 17,52 | 9,48 | 22,88 | 27,72 | 30,12 | 37,52 |
| Llave dorada, NT | 9,80 | 7,00 | 20,12 | 30,00 | 35,92 | 42,44 |
| Puerta de hierro, NR | 0,84 | 0,56 | 3,32 | 10,80 | 13,28 | 18,76 |
| Puerta de hierro, NT | 0,32 | 0 | 1,08 | 10,64 | 10,00 | 13,08 |
| Cofre, NR | 0,20 | 0,36 | 2,08 | 8,96 | 11,20 | 15,88 |
| Cofre, NT | 0,04 | 0 | 0,48 | 5,44 | 7,56 | 9,64 |

**El embudo** (sin criterio; sumados en las 5 semillas; entre paréntesis, la parte de los del paso anterior):

| | Llave roja | Puerta de madera | Llave dorada | Puerta de hierro | Cofre |
|---|---|---|---|---|---|
| NR, gens 31-150 | 26.229 | 16.409 (63%) | 15.654 (95%) | 5.383 (34%) | 4.448 (83%) |
| NT, gens 31-150 | 26.342 | 17.639 (67%) | 16.737 (95%) | 4.275 (26%) | 2.886 (68%) |
| NR, gens 146-150 | 1.223 | 999 (82%) | 938 (94%) | 469 (50%) | 397 (85%) |
| NT, gens 146-150 | 1.375 | 1.097 (80%) | 1.061 (97%) | 327 (31%) | 241 (74%) |

**Dónde se traba la puerta de hierro** (gens 31-150): NR, con la llave dorada 15.648; la abren 5.383 (34%); no llegan a 25
px 5.867 (37%; el 57% de los que no la abren); llegan sin tiempo 3.509 (22%; el 34%); llegan y no golpean ahí 110 (1%); no
completan 779 (5%; el 8%). NT, en [el fitness sin tope](#sin-tope): 26%, 49% (el 66%), 19% (el 26%).

**El tope y la mutación** (sin criterio). La parte con el de 0 a 100 en 100, NR 28% · 20% · 42% · 52% · 53% · 69% (de las
26-30 a las 146-150; NT, 16% a 74%). El fitness que ordena, en las 146-150: NR 192,4 (NT, 188,7), y por la etapa en que
terminan, 47 (277) · 88 (224) · 115 (61) · 197 (469) · 266 (72) · 342 (397) (NT: 42 (125) · 79 (278) · 120 (36) · 198
(734) · 274 (86) · 342 (241)). La mutación adaptativa, NR 4 · 18 · 24 · 32 · 41 (de las 1-30 a las 121-150; 115 de 600 en
las 31-150; NT, 79).

**Lectura.**
1. **Comer no está aprendido con la comida que rebrota:** cumple la b (+0,134; 5 de 5 por semilla) y no la a (3 de 5: la
   3, la 4 y la 5; pide 4). Es lo más cerca que estuvo con la cadena aprendida: NA, 2 de 5; NT y NF, 1 de 5.
2. **Las guardas no pasan: el cofre cae** (3 de 5), y la puerta de madera, la llave dorada y la de hierro pasan en el
   mínimo. Con el criterio, la comida que rebrota le cuesta la cadena. No en promedio: la puerta de hierro y el cofre quedan
   arriba de NT (18,76 y 15,88, contra 13,08 y 9,64), por tres semillas que terminan la cadena mejor que en NT; las otras
   dos no la terminan.
3. **Aparecen dos maneras de vivir, forrajear o la cadena, y cada semilla termina en una** (sin criterio). La 5 forrajea
   toda la corrida: casi 9 manzanas por agente, viven ~1.600 ticks y no abren la puerta. La 4 forrajea hasta la 120 y la 1
   al principio, y lo dejan cuando aprenden la puerta. Las que hacen la cadena comen ~1 manzana, como en NT, aunque la
   comida vuelva toda la generación. **Con la comida que rebrota, comer no se suma a la cadena: la reemplaza.**
4. **De las tres semillas que cumplen la a, dos son las que forrajean** (la 5, sin la puerta; la 4, que la aprende en la
   última ventana). La 3 es la única que termina con las dos: gana el giro hacia la comida con la puerta ya aprendida. La 1
   y la 2, que aprenden la puerta primero, terminan con el giro en 0 o negativo.
5. **La selección ve la comida más que en NT** desde la 91 (+0,118 y +0,123 con el fitness; NT, +0,021 y +0,049), y
   dentro de la generación girar hacia la comida va con terminar algo más arriba en la cadena (+0,080 y +0,040). Con eso,
   la a no llega a 4 de 5.
6. **La línea base casi no cambia con el rebrote:** NRB0 come 0,44 manzanas por agente (NCB0, 0,39) y da los mismos pasos
   (la llave roja, 1,04 contra 1,24; la puerta, 0). Las guardas no piden más que con NT.
7. **El tiempo, la mitad de lo estimado:** vivir más se concentra en pocos agentes (la edad sube un 12%; las generaciones,
   un 73%).

**Qué sugiere** (lo decide Fer, decisión 9):
- **NR no va a la referencia:** no cumple comer y cuesta el cofre. La referencia sigue siendo NT, y `COMIDA_REBROTA` queda
  apagado por defecto.
- **Desde que la cadena se aprende (NA, NT, NF y NR), comer cumple la b y no la a,** y girar hacia la comida aparece sobre
  todo donde la puerta no se aprende (la única vez que la a pasó, en la Sesión 3, la puerta estaba en 0 de 5). Con la
  comida al doble, comer compitió con la cadena; con la comida que rebrota, la reemplaza.
- **La sugerencia: cerrar el paso 1 como no aprendido** y hacer la corrida final (paso 7) con NT, los pasos 2 a 6. Cambia
  el DoD del spec, y lo aprendido queda escrito: comer y la cadena compiten por el giro, y ningún cambio del peso o de la
  comida los sumó.
- **La alternativa, medir comer también después de la puerta** ([mejoras futuras](../product/mejoras_futuras.md)): no
  cambia la corrida, pero pide un argumento nuevo de `medir_puerta.py` y otra tanda. Lo que se ve hoy no la favorece: con
  la comida volviendo toda la generación, las semillas que hacen la cadena comen ~1 manzana en toda la vida, antes y
  después de la puerta. Si la decisión 6 pasara a medir ahí, se decide antes de ver esa medición.
- **Otro R no se sugiere:** con más comida, forrajear rinde más (la 5); con menos, se vuelve a NT.

**Decidido por Fer (2026-11-24):** el paso 1 se cierra como no aprendido (la decisión 10 del
[spec](../specs/done/PUZZLE_SOLOS.md)), y la corrida final (paso 7) es NT, con los pasos 2 a 6; comer se informa, sin
criterio. NR no va a la referencia, que sigue siendo NT, y `COMIDA_REBROTA` sigue apagado por defecto. Medir comer después
de la puerta queda en [mejoras futuras](../product/mejoras_futuras.md).

<a id="corrida-final"></a>
## La corrida final: los pasos 2 a 6 en la referencia, otra vez desde el último commit (2026-11-24, SOLOS-07)

**La pregunta** (sesión 13 del spec [Que aprendan el puzzle solos](../specs/done/PUZZLE_SOLOS.md), el paso 7): la
referencia (NT) y su línea base (NCB0), corridas otra vez desde el commit de la Sesión 12 (`91c8478`, con el código de los
cuatro switches del spec), ¿dan lo publicado byte a byte? Si es así, NT es la referencia final, y sus números son los de
[el fitness sin tope](#sin-tope), regenerables desde ese commit (LEC-011). Comer va sin criterio (la decisión 10).

**Los switches por defecto** (la decisión 9; Fer, 2026-11-24, antes de lanzar): ninguno. `BRUJULA_CAMINO`,
`ACERCARSE_CAMINO`, `FITNESS_SIN_TOPE` y `COMIDA_REBROTA` quedan apagados en `config.py`. La referencia también lleva
acercarse, deslizar, fortalezas móviles, el currículo hasta la 30, el cruce en 0,2 y cuatro pesos, así que prender solo
esos cuatro no da la referencia. Además, la brújula por el camino y el fitness sin tope cambiarían el modo guiado, que es el
de por defecto y donde nunca se midieron.

**Cómo se corrió.** Las 10 a la vez, en `results/corrida_final_20261124/`, con el árbol limpio en `91c8478`, del 2026-11-24
a las 20:21:24 a las 22:39:02 (2 h 17 min):
- **NT,** semillas 1 a 5: `medir_puerta.py . results/corrida_final_20261124 S evolucion 150 acercarse deslizar
  fortalezas-moviles curriculo=30 sens-etapa0 sens-golpe cruce=0.2
  pesos=FITNESS_ACERCARSE:40,FITNESS_EXPLORATION:0,FITNESS_ANTI_CIRCLE:0,HIT_ENERGY_COST:0 hierro brujula-camino
  acercarse-camino fitness-sin-tope`, el comando de [el fitness sin tope](#sin-tope);
- **NCB0,** semillas 1 a 5: el comando de NC ([la brújula por el camino](#brujula-camino)) con `sin_evolucion` y sin
  `cruce=`.

**El control** (un script de la sesión, probado antes de leer con una copia de las tandas publicadas, que dio 30 de 30, y
con tres defectos sembrados en la copia, que encontró):
- las 10 líneas `MEDICION inconsistencias=0 filas=9000`, contadas (LEC-017);
- **los 30 CSV dan el SHA-256 publicado:** los 15 de NT, los de [el fitness sin tope](#sin-tope), y los 15 de NCB0, los de
  [la brújula por el camino](#brujula-camino). Son también iguales byte a byte a los de
  `results/medicion_sin_tope_20261123/` y `results/medicion_brujula_camino_20261122/`;
- **nada dado al nacer en la ventana:** `etapa_inicial` es 0 en las 1.500 filas de `agentes_*.csv` de NT de las gens
  146-150 y en sus 25 filas de `corrida_*.csv`.

Con los CSV iguales, valen los controles de la tanda de [el fitness sin tope](#sin-tope) (los pesos, el costo de golpear en
0, el currículo y las sumas de los pasos).

**El resultado: NT es la referencia final.** Sus números son los publicados. En resumen (gens 146-150; agentes por
generación que dan el paso, promedio de las 5 semillas, y la semilla más baja de NT):

| Paso | NT | NCB0 | La semilla más baja de NT | El criterio (pide 4 de 5) |
|---|---|---|---|---|
| 2, llave roja | 55,00 | 1,24 | 53,6 | **5 de 5** |
| 3, puerta de madera | 43,88 | 0 | 30,4 (la 3) | **5 de 5** |
| 4, llave dorada | 42,44 | 0 | 27,0 (la 3) | **5 de 5** |
| 5, puerta de hierro | 13,08 | 0 | 4,4 (la 3) | **5 de 5** |
| 6, cofre | 9,64 | 0 | 1,8 (la 5) | **5 de 5** |

Las medidas independientes acompañan: de los que tienen la llave roja, el 77% llega a la puerta de madera (NCB0, el 7%), y
de los que tienen la llave dorada, el 51% llega a la de hierro (gens 31-150). Por semilla, en [el fitness sin
tope](#sin-tope).

**Comer, sin criterio** (la decisión 10): la sensibilidad a la comida antes de abrir la puerta da −0,0072 rad/tick en
promedio, y pasa de 0,02 y de NCB0 en 1 de 5 semillas (la 3). Dentro de la generación, los que giran hacia la comida comen
más (el Spearman, +0,097 contra +0,049 de NCB0). Comen 0,99 manzanas por agente (NCB0, 0,39).

**SOLOS-07: PASA.** Los pasos 2 a 6 cumplen el criterio común en la misma tanda, 5 de 5 cada uno, sin nada dado al nacer
en la ventana que se mide.

**Qué sugiere:** cerrar el spec, con el hacha y los árboles en el BACKLOG como el paso que sigue.

---

<a id="qa-puzzle-solos"></a>
## QA /qa-spec — Que aprendan el puzzle solos (2026-11-25)
**Veredicto:** APROBADO (los checkers dieron PARCIAL en tres criterios; ninguno se sostiene contra el texto del spec:
ver SOLOS-QA-04 y 06, 09 y 10)
**Verificación técnica:** sintaxis ✅ (`compileall` de `main.py`, `config.py`, `src`, `experimento.py`, `mediciones` y
`tests`) · tests 231/231 en 84,8 s · build N/A (Python, sin build)
**Método:** cuatro checkers independientes (Explore/haiku, solo lectura) contra el DoD y el QA manual de
`docs/specs/active/PUZZLE_SOLOS.md` (hoy en `done/`), sin su bitácora: los pasos 2 a 6 (SOLOS-02 a 06), la corrida final
(SOLOS-07), comer y el README (SOLOS-01 y 08), y la referencia final, los switches y el hacha (los puntos 3, 4 y 6 del
DoD). No se corrió ninguna simulación: los checkers recalcularon con Python de solo lectura desde los CSV de
`results/corrida_final_20261124/` (la tanda de la Sesión 13, desde `91c8478`). Cada `archivo:línea` de la tabla se imprimió
antes de copiarlo (LEC-006); un checker citó el reenvío de los flags en `medir_puerta.py:916-917`, y es `:912-924`. Los IDs
`SOLOS-NN` son los del QA manual del spec; SOLOS-QA-09 a 11 son los puntos del DoD que no tienen ID.

Los tres PARCIAL, y por qué no cuentan:
- **Los pasos 4 y 6:** su medida independiente (por 1.000 px) "no agrega", porque NCB0 da 0 (:6031 y :6033). El criterio
  fijado antes de lanzar en [acercarse por el camino](#acercarse-camino) ya lo preveía: "si NCB0 da 0 (en la llave dorada
  y el cofre dio 0), no agrega, y se anota" (:5454-5455). La decisión 5 pide leer el paso junto con la medida, no que la
  medida agregue (LEC-006). En el 6, el checker sumó el margen de la semilla 5 (1,8 por generación): el mínimo del
  criterio es 1.
- **La referencia final:** el spec no copia los SHA-256, los linkea; el proyecto no duplica (CLAUDE.md). Están en las
  secciones linkeadas y coinciden con la tanda (SOLOS-QA-07).
- **Los tests del fitness sin tope:** el checker contó 10 `def test_` en `test_fitness_sin_tope.py`; uno está parametrizado
  en los dos modos (`:154`) y pytest junta 11 (`--collect-only`), los del DoD.

| ID | Criterio | Resultado | Evidencia / Gap |
|----|----------|-----------|-----------------|
| SOLOS-QA-01 | Comer (decisión 6; cerrado como no aprendido, no bloquea) | ✅ | Medido con la decisión 6 en las 5 semillas de NT: la sensibilidad por semilla (:5993-5997), 1 de 5 (:6000), y el Spearman, +0,097 contra +0,049 (:6001-6003). El checker recalculó la sensibilidad desde `agentes_*_evolucion.csv`: −0,0288 · −0,0073 · +0,0311 · −0,0179 · −0,0131, igual. El cierre como no aprendido, en la decisión 10 (`PUZZLE_SOLOS.md:52`) y en el paso 1 del estado (`:268`); en la corrida final, comer sin criterio (:6932-6934) (SOLOS-01) |
| SOLOS-QA-02 | Llave roja (decisión 5) | ✅ | Recalculado desde los `corrida_*.csv`, gens 146-150: 55,8 · 57,6 · 54,4 · 53,6 · 53,6 contra 1,6 · 1,0 · 0,6 · 1,2 · 1,8 de NCB0; 5 de 5 arriba y ≥ 1; 55,00 contra 1,24, como lo publicado (:6012-6017, :6922). Medida independiente: por 1.000 px, 26,2 contra 3,5, acompaña (:6029) (SOLOS-02) |
| SOLOS-QA-03 | Puerta de madera (decisión 5) | ✅ | 49,6 · 46,8 · 30,4 · 48,2 · 44,4 contra 0 en las 5; 43,88 (:6012-6017, :6923). Medida: llega a la puerta el 77% de los que tienen la llave roja, contra el 7% de NCB0 (:6030) (SOLOS-03) |
| SOLOS-QA-04 | Llave dorada (decisión 5) | ✅ | 47,8 · 45,8 · 27,0 · 48,2 · 43,4 contra 0; 42,44 (:6012-6017, :6924). Medida: por 1.000 px, 20,2 contra 0, "no agrega: NCB0 da 0" (:6031), como fijaba el criterio antes de lanzar (:5454-5455). **El checker dio PARCIAL** por esa medida (arriba) (SOLOS-04) |
| SOLOS-QA-05 | Puerta de hierro (decisión 5) | ✅ | 19,4 · 25,0 · 4,4 · 10,8 · 5,8 contra 0; 13,08 (:6012-6017, :6925). Medida: llega el 51% de los que tienen la llave dorada, contra el 43% de NA, y por semilla 4 de 5 (:6032) (SOLOS-05) |
| SOLOS-QA-06 | Cofre (decisión 5) | ✅ | 13,4 · 22,6 · 3,8 · 6,6 · 1,8 contra 0; 9,64 (:6012-6017, :6926). Medida: por 1.000 px, 4,6 contra 0, no agrega (:6033), como en el paso 4. **El checker dio PARCIAL** por eso y por el margen de la semilla 5 (arriba) (SOLOS-06) |
| SOLOS-QA-07 | Todo junto | ✅ | Los 30 CSV de `results/corrida_final_20261124/` dan el SHA-256 publicado (`sha256sum`; cada hash aparece una vez en este archivo: NT en :5976-5982, NCB0 en :5257-5262). `etapa_inicial` es 0 en las 25 filas de `corrida_*` y las 1.500 de `agentes_*` de NT de las gens 146-150. Los 10 logs, con su línea `MEDICION inconsistencias=0 filas=9000`. El comando de NT (:6898-6901) es el del spec (`PUZZLE_SOLOS.md:246-249`). Comer, sin criterio (:6932-6934), y los pasos 2 a 6 en la misma tanda (:6936-6937) (SOLOS-07) |
| SOLOS-QA-08 | Lo que dice el README | ✅ | "Lo que aprende el modo autónomo" (`README.md:585-620`): los 10 números de la tabla, la semilla más baja de la puerta de hierro (4,4) y del cofre (1,8), "1 de 5" y las manzanas por agente (0,99 contra 0,39), iguales a la corrida final (:6922-6926, :6932-6934) y a [el fitness sin tope](#sin-tope) (:6074), y recalculados desde los CSV. Los seis valores de `config.py` y sus valores por defecto (`config.py:29`, `:54`, `:123`, `:127`, `:130`, `:134`), los argumentos de `medir_puerta.py` y los flags de `main.py`, verificados. **Corregido en la sesión** (observación del checker): las manzanas por agente no decían la ventana, las gens 146-150; el número no cambia (SOLOS-08) |
| SOLOS-QA-09 | La referencia final, con sus SHA-256 (DoD) | ✅ | "La referencia final" (`PUZZLE_SOLOS.md:240-262`): el comando, los switches, los seis valores con el de por defecto (iguales a `config.py`) y lo que va por defecto. `medir_puerta.py` acepta cada argumento, fija los valores con `setattr` sin tocar `config.py` (`:875`) y pasa los flags a `main.py` (`:912-924`). Los SHA-256, linkeados: NT en [el fitness sin tope](#sin-tope) (:5976-5982) y NCB0 en [la brújula por el camino](#brujula-camino) (:5257-5262). **El checker dio PARCIAL** porque el spec los linkea en lugar de copiarlos (arriba) |
| SOLOS-QA-10 | Los switches, sus tests y la decisión de Fer (DoD) | ✅ | Los cuatro, apagados por defecto: `BRUJULA_CAMINO` (`config.py:60`), `ACERCARSE_CAMINO` (`:63`), `FITNESS_SIN_TOPE` (`:67`) y `COMIDA_REBROTA`, con `COMIDA_REBROTA_TICKS` en 250 (`:89-90`). Sus flags, en `main.py:159-172`, aplicados en `:327-334`; los leen `advanced_agent.py:178` (la brújula, con `camino.py:203`), `:229` (acercarse) y `:833` (el fitness), y `main.py:551-552` con `world.py:376` (el rebrote). Tests, con `pytest --collect-only`: `test_brujula_camino.py` 12, `test_acercarse_camino.py` 7, `test_fitness_sin_tope.py` 11 y `test_comida_rebrota.py` 11, los del DoD. Ninguno por defecto, decidido por Fer (`PUZZLE_SOLOS.md:261`; :6890). **El checker dio PARCIAL** por contar 10 en el del fitness (arriba) |
| SOLOS-QA-11 | El hacha y los árboles, en el BACKLOG (DoD) | ✅ | Su ítem, "el paso que sigue al cofre", que el autónomo aprenda a talar contra la referencia final, sin spec todavía (`BACKLOG.md:46`) |

**Fuera de criterio** (sin gap): las medidas independientes de los pasos 4 y 6 se informan pero no distinguen nada mientras
la línea base dé 0. Si el hacha y los árboles usan la misma referencia, conviene fijar antes una medida que sí agregue.

<a id="hacha-referencia"></a>
## El hacha y los árboles: la referencia sin el umbral de comida, NU contra NUB0 (2026-11-26)

**La pregunta** (sesión 1 del spec [El hacha y los árboles](../specs/done/HACHA_Y_ARBOLES.md), el bloque 1: HACHA-01 a
06): sin el umbral de comida, con una línea base que también puede talar, ¿el modo autónomo aprende a talar? ¿Y la cadena
del puzzle (los pasos 2 a 6) sigue pasando? Con el umbral, la referencia final (NT) tala 0,6 · 0,8 · 1,0 · 0 · 0,6 árboles
por generación en las 146-150 y su línea base (NCB0) ninguno, porque nunca le quedan 30 manzanas o menos: con el criterio
de abajo, NT pasaría en 1 de 5.

**Dos cambios antes de correr, que no cambian la corrida:**
- **`TREE_HITS_TO_CUT` leído, en 3** (la decisión 7, HACHA-02): `Tree.should_be_cut` (`world.py:33`) tenía el 3 fijo y
  `config.py` decía 2, sin que nadie lo leyera (LEC-010). Ahora lo lee, y en `config.py` vale 3. Dos tests nuevos en
  `tests/test_arboles.py`, que fallaron contra el código de antes: con 3, el árbol cae con el tercer golpe que le cuenta, no
  con el segundo; con 2 (monkeypatch), con el segundo. `Obstacle.hit` (`obstacles.py:134`) tiene otra rama de árbol con el
  3 fijo, pero solo la llaman las casitas: es código muerto, anotado en mejoras futuras.
- **La medición del hacha** (la decisión 6, HACHA-01): el argumento `hacha` de `medir_puerta.py` (su docstring). Envuelve,
  sin consumir azar, `World.check_axe_pickup`, `World.process_tree_hit`, `World.process_hut_hit` y
  `AdvancedAgent._try_cut_tree`, y suma a `agentes_*.csv`, por agente: `ar_t_hacha` (el tick en que agarra el hacha),
  `ar_golpes` (los golpes que le contaron a un árbol), `ar_cortes` (los árboles que cortó: el golpe número
  `TREE_HITS_TO_CUT`, aunque los anteriores fueran de otros), `ar_ticks_25` y `ar_ticks_golpe_25` (los ticks con el hacha a
  menos de 25 px de la esquina de un árbol sin cortar, la regla del mundo, y de esos, golpeando), `ar_ticks` y
  `ar_ticks_golpe` (todos los ticks con el hacha, y golpeando), qué frenó cada golpe a distancia que no contó
  (`ar_bloq_agente`, la espera del agente, compartida con la puerta; `ar_bloq_mapa`, los 30 ticks después de cualquier
  corte; `ar_bloq_arbol`, los 120 ticks del árbol) y `ar_casitas`; a `geometria_*.csv`, `ar_arboles`. Cada llamada a
  `_try_cut_tree` con el hacha se predice antes (golpes y corte, replicando el loop de `process_tree_hit`) y va contra
  `MEDICION inconsistencias`, igual que la suma de `ar_cortes` contra `arboles_cortados` de cada generación y `ar_t_hacha`
  contra `tiene_hacha`. Cuatro tests en `tests/test_arboles.py`, con una corrida corta sin evolución con y sin el
  argumento: el mismo `corrida_*.csv` byte a byte, las columnas de antes iguales, 0 inconsistencias.

**Una rareza más del árbol,** que el spec no tenía: si un golpe no corta, `process_tree_hit` sigue el loop, así que un mismo
golpe cuenta en todos los árboles a menos de 25 px de su esquina con la espera cumplida. Queda como regla del mundo, con las
otras de la decisión 7 (anotada en mejoras futuras).

**Los controles, con corridas cortas** (las 5 a la vez; `P` es el `pesos=` de NT):
- **El antes,** con el código de `afcebf3`, en `results/hacha_antes/`: **c9** y **b9** (NT y NCB0, semilla 5, 6
  generaciones; los comandos de la Sesión 10 del spec anterior) dan los 6 CSV de `results/sesion11_final/` (sus SHA-256, en
  [la comida que rebrota](#rebrota)); **u9** y **ub9** (c9 y b9 con `,TREE_CUTTING_THRESHOLD:9999` en `pesos=`, la
  configuración de NU y NUB0) y **g7** (`main.py --sin-ventana --generaciones 3 --semilla 7`, la corrida por defecto, en el
  modo guiado). 0 inconsistencias. **En ninguna se corta un árbol:** u9 y ub9 dan el mismo `corrida_*.csv` y
  `geometria_*.csv` que c9 y b9 (en `agentes_*.csv` cambia solo la columna `pesos`).
- **El después,** con el código nuevo, en `results/hacha_despues/`: las cinco, byte a byte iguales al antes. **u9h** y
  **ub9h** (u9 y ub9 con `hacha`): el mismo `corrida_*.csv` que u9 y ub9, y las columnas de antes de `agentes_*.csv` y
  `geometria_*.csv`, iguales. Ahí sí se golpea: en u9h, en la generación 6, 11 golpes contados y 141 frenados por la espera
  del árbol; en ub9h, 1 golpe, 5 frenados por la espera del agente y 27 por la del árbol; ningún corte. 0 inconsistencias.
- **El control que corta** (LEC-029: las cortas no cortan nada): **n4** y **n4h**, NT semilla 4, 14 generaciones, sin y con
  `hacha`. En la referencia publicada, la semilla 4 corta en las generaciones 9, 12, 13 y 14. Los dos `corrida_*.csv` son
  byte a byte las primeras 14 filas del publicado (`results/corrida_final_20261124/`): **`TREE_HITS_TO_CUT` en 3 corta
  igual que el 3 fijo, y la medición no cambia la corrida.** En `agentes_*.csv`, las columnas publicadas son iguales salvo
  `aporte` en la generación 14, la última de la corrida corta (no evoluciona). Con `hacha`, `ar_cortes` da 1 en la 9, la
  12, la 13 y la 14, como `arboles_cortados`, y 0 inconsistencias con los cortes: la predicción acierta también cuando
  corta.
- **Con el código final** (las dos columnas de la condicional, `ar_ticks` y `ar_ticks_golpe`, sumadas después), u9h, ub9h y
  n4h otra vez, en `results/hacha_final/`: los mismos `corrida_*.csv`, las demás columnas iguales y 0 inconsistencias. La
  condicional no da 0 al azar: en ub9h golpean en el 23% de sus ticks con el hacha y en el 14% de los que están a golpe de
  un árbol; en u9h, 31% y 42%.

<details><summary>SHA-256 de las corridas cortas (antes = después)</summary>

| Corrida | `corrida_*.csv` | `agentes_*.csv` | `geometria_*.csv` |
|---|---|---|---|
| c9 | `845c5d6b8817828dc95e537b9bd33d0810a72bc79eb4fc977e25f1f281cd3889` | `bd59c3a6dae7f4985deab3bf953518ceaf8727e9feb48560bd4d1fff4c01e2df` | `bf098949328ba490a38ff92e58a8df83f447dca5c8eaf2ef6f56500a85d40d05` |
| b9 | `cd8e1b0f3f42d304a21344cfbb29d91044d380bab18a790f7eedcb8d12d156cd` | `5045493553b9b21aafaf0f4f9ed6eb1ddd2027426196d874b66a6deff44da7bd` | `f75e458816ce3d0468747900ce841b4c0c4a2e26262b5e59d0d18b468b5dda46` |
| u9 | `845c5d6b8817828dc95e537b9bd33d0810a72bc79eb4fc977e25f1f281cd3889` | `a24224331389fe557b915aae0813b89aab601b2e071002c1d5a37340ff6588b2` | `bf098949328ba490a38ff92e58a8df83f447dca5c8eaf2ef6f56500a85d40d05` |
| ub9 | `cd8e1b0f3f42d304a21344cfbb29d91044d380bab18a790f7eedcb8d12d156cd` | `d7a23cba0afc14e8caecb865dbec9e50737f7cfae2181be6e58e784013ba029a` | `f75e458816ce3d0468747900ce841b4c0c4a2e26262b5e59d0d18b468b5dda46` |
| g7 | `2fe0604cbc596227b71586a0dc10c5bb69443a3f6d7458e066e4cbe1620f5688` (el CSV de `main.py`) | | |
| n4, n4h | `85bac7f4ad150b90cf14933da02d1cec5953cc366b571421835f0e818a237969` (las primeras 14 filas del publicado) | | |

</details>

**Diseño.** La decisión 3 del spec: un solo cambio contra NT, el umbral fuera (`TREE_CUTTING_THRESHOLD:9999` en `pesos=`),
con `hacha`, que solo mide. **La línea base cambia:** sin el umbral, los agentes sin evolución también pueden talar, así que
NCB0 deja de ser la línea base y la tanda lleva la suya. 10 corridas, a la vez, en `results/medicion_hacha_20261126/`:
- **NU:** `medir_puerta.py . results/medicion_hacha_20261126 S evolucion 150 acercarse deslizar fortalezas-moviles
  curriculo=30 sens-etapa0 sens-golpe cruce=0.2
  pesos=FITNESS_ACERCARSE:40,FITNESS_EXPLORATION:0,FITNESS_ANTI_CIRCLE:0,HIT_ENERGY_COST:0,TREE_CUTTING_THRESHOLD:9999 hierro
  brujula-camino acercarse-camino fitness-sin-tope hacha`;
- **NUB0:** `medir_puerta.py . results/medicion_hacha_20261126 S sin_evolucion 150 acercarse deslizar fortalezas-moviles
  curriculo=30 sens-etapa0 sens-golpe
  pesos=FITNESS_ACERCARSE:40,FITNESS_EXPLORATION:0,FITNESS_ANTI_CIRCLE:0,HIT_ENERGY_COST:0,TREE_CUTTING_THRESHOLD:9999 hierro
  brujula-camino hacha`.
- NT y NCB0 no se corren: van sin criterio, desde `results/corrida_final_20261124/` (sus SHA-256, en [el fitness sin
  tope](#sin-tope) y en [la brújula por el camino](#brujula-camino)).

La ruta más larga queda en 252 caracteres (< 260, LEC-026); un `pesos=` más largo en otra tanda no entraría.

**Criterio, fijado antes de lanzar** (gens 146-150; por semilla, NU contra NUB0 de la misma semilla):
1. **Talar** (la decisión 5, HACHA-06): `arboles_cortados` por generación, **al menos 1 y más que NUB0** (un empate no
   cuenta), **en 4 de 5 semillas**. Se lee con dos medidas independientes (LEC-018), cada una NU por arriba de NUB0 en 4 de
   5:
   - **a. la de la decisión 5:** de los agentes que agarran el hacha en la ventana, la parte que corta al menos un árbol
     (`ar_cortes` ≥ 1). Separa cortar de agarrar el hacha;
   - **b. la condicional** (pedida por Fer el 2026-11-26, antes de lanzar): de los agentes con el hacha que pasan a golpe de
     un árbol, por agente, la parte de esos ticks en que golpea menos la parte de todos sus ticks con el hacha en que
     golpea, promediada en la semilla. Al azar tiene que dar alrededor de 0; si aprendieron a talar, positiva. **Por qué hace
     falta** (LEC-024): en ub9h, 6 agentes agarraron el hacha, hubo 1 golpe y ningún corte, así que en NUB0 la medida (a)
     va a dar 0% o casi, y entonces se cumple apenas NU corta algo, sin agregar nada (lo advirtió el QA del spec anterior).
     Y golpear más al lado de un árbol, sin restarle lo que golpean en general, tampoco agrega: NT golpea en el 51% al 85%
     de los ticks y NCB0 en el 36% (`ENERGIA_GOLPE` de la corrida final).
   - Una semilla donde NUB0 no tiene casos en la ventana (agentes con hacha, para la a; con hacha y a golpe de un árbol,
     para la b) no se compara; si quedan menos de 4 comparables, la medida se informa sin comparar. **Casos esperados en
     NUB0:** no hay una línea base publicada con el hacha medida; en ub9h, de 0 a 2 agentes con hacha por generación (1 · 1
     · 0 · 1 · 2 · 2), y los agentes sin evolución viven lo mismo en las 146-150 que al principio (~1.030 ticks en NCB0):
     unos 5 a 10 por semilla en la ventana, y menos para la b. Si (a) da 0% en NUB0 en todas, se anota que no agrega.
   - **Talar está aprendido si cumple el criterio y la condicional (b) acompaña.** La (a) se lee al lado: si las dos
     acompañan, mejor. Si pasa el criterio sin la (b), se anota así y lo decide Fer.
2. **La cadena** (la decisión 4, HACHA-04): cada paso 2 a 6 (`agentes_llave_roja`, `agentes_puerta_madera`,
   `agentes_llave_dorada`, `agentes_puerta_hierro`, `agentes_cofre`), **al menos 1 agente por generación y más que NUB0, en
   4 de 5**. Si alguno deja de pasar, sacar el umbral le cuesta la cadena: se anota, NU no va a la referencia como está, y
   lo decide Fer.
- **Qué diría cada resultado:**
  - **talar pasa y la cadena también:** NU cumple el bloque 1 (talar aprendido en la referencia, con la cadena). Si NU
    queda como la referencia, lo decide Fer (decisión 9);
  - **talar no pasa y la cadena sí:** NU es la referencia candidata, y lo que sigue es diagnosticar dónde se traba talar
    con lo que mide `hacha` (agarrarla, llegar al árbol, golpear ahí, las esperas) para elegir un cambio (decisión 8: un
    sensor nuevo, el pago de talar o una rareza de la decisión 7). Lo elige Fer;
  - **la cadena cae:** lo decide Fer (decisión 4);
  - **si NUB0 tala 1 árbol por generación o más:** la línea base tala sola, sin aprender; el criterio pide más que ella, y se
    informa.
- **Se informan, sin criterio** (HACHA-05): el hacha por ventana y por semilla (cuántos la agarran por generación y en qué
  tick, los ticks a golpe de un árbol, la parte golpeando ahí, los golpes, los cortes, qué frena los golpes, la condicional
  y las casitas); NU contra NT y NUB0 contra NCB0 (los árboles, la cadena, las manzanas, la edad y los ticks, por
  ventana); el tiempo de cada corrida.
- **El script,** `mediciones/analizar_hacha.py` (con `conteo`, lo que se anota antes de leer), probado antes de lanzar: con
  la tanda de la corrida final como si fuera NU y NUB0 (sin las columnas `ar_`), da lo publicado (la cadena de NT y NCB0
  en las 146-150 y los árboles de NT) con 0 errores; con u9h y ub9h (`semillas=5`), la parte del hacha, con 0 errores.

**Cómo se corrió.** Las 10 a la vez, desde `011d387` con el árbol limpio (`commit.txt`), en
`results/medicion_hacha_20261126/`, del 2026-11-26 a las 21:02:37 a las 23:20:38 (2 h 18 min; NU, 2,20 h a 2,30 h; NUB0,
1,65 h). Las 10 líneas `MEDICION inconsistencias=0 filas=9000`. La salida del script, en `analisis.txt` de esa carpeta.

**Antes de leer** (`conteo`): agentes con el hacha en las 146-150, NU 51 · 13 · 42 · 50 · 67 (8,9 por generación) y NUB0 5
· 1 · 6 · 5 · 3 (0,8): la medida (a) se puede comparar en las 5 semillas. Los controles, 0 errores: 9.000 filas por
corrida, nada dado al nacer en la ventana, el umbral en 9999 en `pesos` y en el log, los cortes de cada uno suman
`arboles_cortados` en cada generación, y la gen 1 de NUB0 es la de NU salvo `evolucion` y el fitness.

**Resultados** (gens 146-150, por semilla, 1 a 5):

| | NU | NUB0 | Pasa (pide 4 de 5) |
|---|---|---|---|
| **Talar:** árboles por generación | 0,6 · 0,4 · 0,8 · 0,2 · 0,8 (0,56) | 0 en las 5 | ❌ **0 de 5** (ninguna llega a 1) |
| (a) de los que agarran el hacha, los que cortan | 6% · 15% · 10% · 2% · 6% | 0% en las 5 | 5 de 5, pero **no agrega**: en NUB0 no corta nadie |
| (b) la condicional, por agente (agentes) | +0,035 (40) · +0,139 (13) · −0,091 (36) · +0,030 (20) · −0,012 (60) | +0,000 (1) · − (0) · −0,256 (3) · +0,000 (1) · −0,517 (1) | 4 de 4 comparables, pero **no dice nada** (abajo) |
| Llave roja | 57,8 · 55,2 · 50,0 · 55,4 · 56,4 (54,96) | 1,0 · 1,2 · 1,2 · 2,0 · 1,4 (1,36) | ✅ 5 de 5 |
| Puerta de madera | 52,8 · 51,6 · 23,0 · 52,6 · 53,2 (46,64) | 0 | ✅ 5 de 5 |
| Llave dorada | 52,6 · 49,0 · 19,4 · 52,4 · 52,4 (45,16) | 0 | ✅ 5 de 5 |
| Puerta de hierro | 22,6 · 19,0 · 2,6 · 29,4 · 24,6 (19,64) | 0 | ✅ 5 de 5 |
| Cofre | 13,0 · 13,4 · 0,4 · 22,2 · 23,6 (14,52) | 0 | ✅ 4 de 5 (la 3, 0,4) |

**Lectura.**
1. **Talar no está aprendido en NU** (HACHA-06 ❌, por ahora). Sin el umbral talan lo mismo que NT con él: 0,56 árboles por
   generación en la ventana contra 0,60, y ninguna semilla llega al mínimo de 1. En toda la corrida cortan más (52 · 137 ·
   26 · 113 · 148, contra 30 · 64 · 96 · 91 · 80 de NT), con el pico en las 91-120 (1,05 por generación), y no lo
   sostienen. NUB0 ahora también corta, poco: 7 · 5 · 16 · 7 · 6 en toda la corrida (de 0,04 a 0,10 por generación) y
   ninguno en la ventana.
2. **Las dos medidas independientes no agregan, por motivos distintos.** La (a) da 0% en NUB0 en las 5 semillas, como se
   previó. La (b) "acompaña" en 4 de 4 solo porque la línea base tiene 1 a 3 agentes por semilla en la ventana: −0,517 y
   −0,256 son de uno y de tres agentes. En las ventanas con más casos las dos dan alrededor de 0 (NU, de −0,035 a +0,009,
   con 337 a 949 agentes; NUB0, de −0,024 a +0,029, con 57 a 78), y en las 146-150 NU da −0,001 con 169. **Con el hacha,
   NU no golpea más al lado de un árbol que en general:** golpea lo mismo en todos lados, del 21% al 88% de los ticks
   según la semilla (46 · 84 · 21 · 67 · 88%; NUB0, el 36%; `ENERGIA_GOLPE`). Lo que tala sale de golpear en general, no
   de una conducta propia de los árboles.
3. **La cadena no se rompe** (HACHA-04 ✅ en NU, la decisión 4): los cinco pasos pasan, el cofre en 4 de 5 (la semilla 3 cae
   a 0,4 por generación; en NT, con 3,8, pasaba en 5 de 5). En promedio, la puerta de hierro y el cofre quedan arriba de NT
   (19,64 y 14,52 contra 13,08 y 9,64), por la 4 y la 5; la 3 queda abajo en toda la cadena. Es un cambio contra NT y una
   sola tanda: no se atribuye a sacar el umbral sin otra tanda.
4. **Dónde se traba talar** (el hacha, HACHA-05, sin criterio). En la ventana, 223 agentes de NU agarran el hacha (en el
   tick 163, mediana) y el 76% pasa a golpe de un árbol, pero **solo 2 se quedan los más de 240 ticks que piden 3 golpes**
   con 120 ticks de espera entre golpes al mismo árbol: la mediana de los que pasan cerca es 28 ticks. Golpean ahí (149 de
   169), y de los golpes a distancia que no cuentan, 3.664 los frena la espera del árbol, 399 la del agente y 209 la del
   mapa. Los 14 cortes de la ventana se arman entre varios: 10 de los 14 que cortan le dieron 1 a 3 golpes al árbol, casi
   siempre 1, y algunos pasaron 1 tick a golpe (los golpes se suman entre agentes, la decisión 7). Son 163 golpes para 14
   cortes, 11,6 por corte. **Lo que traba no es agarrar el hacha ni golpear: es quedarse al lado del mismo árbol.**
5. **Las casitas:** NU destruye 18 en toda la tanda (5 · 4 · 5 · 3 · 1 por ventana, ninguna en la 146-150); NUB0, ninguna.

**Qué sugiere** (lo decide Fer, decisión 9). NU cumple la cadena y es la referencia del spec (decisión 3). Para talar, el
diagnóstico apunta al tiempo al lado del árbol. Los candidatos de la decisión 8, de a uno:
- **`TREE_HITS_TO_CUT` en menos golpes, sin código** (`pesos=TREE_HITS_TO_CUT:1`, ahora que el árbol lo lee): prueba
  directo si lo que traba son los 240 ticks. Le cambia la regla también a NUB0 (lleva su línea base) y hace talar más
  fácil, no lo enseña. Ojo: con ese `pesos=`, la ruta pasa los 260 caracteres en esta carpeta (LEC-026); va con una
  carpeta de salida más corta.
- **Un sensor al árbol más cercano** (dirección y distancia, solo con el hacha): la red hoy no ve los árboles, y un sensor
  le daría con qué volver y quedarse. Es código, con switch, y cambia la red (12 entradas o más), así que lleva su línea
  base propia.
- **El pago de talar** (`pesos=TREE_CUT_REWARD`, sin código): hoy el que da el último golpe cobra 15 y casi siempre dio 1
  golpe; subirlo le paga más a la suerte de llegar último, no a quedarse. No es el primero que sugeriría.

**Decidido por Fer (2026-11-27):** NU es la referencia vigente, con NUB0 de línea base. Lo próximo es **un sensor al árbol
más cercano**, con su switch y su línea base propia. La condicional se vuelve a fijar antes de esa tanda, con un mínimo de
casos por semilla (LEC-032).

<details><summary>SHA-256 de la tanda (corrida · agentes · geometría; se regenera desde 011d387 con los comandos de arriba)</summary>

| Corrida | `corrida_*.csv` | `agentes_*.csv` | `geometria_*.csv` |
|---|---|---|---|
| NU s1 | `3aba4265a40878d79eb0e7039e975a0b225d075f7d6f05b15f16dfd199bd1b4c` | `313efb3112232940883ef8f1e9c0818d7feecee23df1801a1e744a463a17009c` | `0c9880ba684c392257a0c125eb1a06d0ee069730394c6a5c7e0b2306e6acbcb9` |
| NU s2 | `d0586bd771c624a3aedd6b46c2733dc1ecbaddbfd546b16fc554aa9274f7f0f8` | `2328bd0ee0c059f30c6df9428371041f338d73fbc6383fcbefa313cf6332e793` | `940a3344e8174e4f5e901ab5fb82a4b23518c84c3561c9e3cea8b30b3df84c11` |
| NU s3 | `ce539d7a2455edad7a10a88979370b266cd20bc80c3714c9bd923cbf96c98b9d` | `510dbdb7663d51041b891289177e112fb8c48458e56292a7d82ac7f2c5524e6c` | `a7f5dfa3b3c84ca5f6fcec5e2f0412f82483e262bc27344e81a7c4109b5830a3` |
| NU s4 | `5bc2dd505e9d2e3acaf424f2eca7999d4d38672e7d04a2cb2286fe378b5daaa3` | `a5ea4fd379794cb8852d2e9c673c1fc56f3bc5f098bd64920e90c498c265927c` | `b5b5a0f9e1f4e747aa992b30a618d2ca198cec966834420cd4123c76bd668d1d` |
| NU s5 | `f1b301daf61de7886c256096cb799be895dfcbf476891d68795540f815c2f5a5` | `277b1136c1f812e197835835d2b9c11dfdb25162b9aa5d1535593af26330bc89` | `4bc37261705f06f774c253a719a0da34ebd19ab402994341d8b65c8b45baf8ee` |
| NUB0 s1 | `d03fe502364d8b40319342498b4c2eea90987e5d18f7d598d37e018f33395f53` | `59f2bbdaba55bbeebaf62a614d8a737ee78837576d35e3028649c27e3edbd191` | `1a7c2d84f0013ff02e4b138cda5a8aff87aff05093cfa153b896e9951948521a` |
| NUB0 s2 | `f7a531831f274319ff690eb8d2596673137c7309450f06748a7467931b00982e` | `0fa961d83569d715b8e3e1c8d7ddcd5bedc5597f45ba8bd531faafc054a38ab7` | `6a8b4c95dd4205bc8a12bcc5d35b2fa81628095bcf65e4960976f304951476f7` |
| NUB0 s3 | `56f0b126c9004ba1da87fb2d01b7bf37025bd8444949e2e4cd6530fafdd9ed99` | `d80a4852f22489d99a069446c4dd6103002ef2cbb4528859b427d550650196aa` | `31b2a70d355ffbb8215dbc7d052fe49962f6aacddbb0b14586c67463df3a181b` |
| NUB0 s4 | `39b7441b1422c1567fc9df614fbdafab562f55ec74c6c1935fdde62235e728ac` | `57c28d33486be3941b68990b5c6436241bd6ecef4fc74541a5a2e07535f1585a` | `7c12c34d1c39a4f7122d551a197b63ea1daf431a6ad9cfec487bcff3784e94ef` |
| NUB0 s5 | `fb2547383cbad8c1ae3e7606ade8faea13161ea304ac6b9905e53b6b09844f2f` | `4dd807f5b6ddfaffd3180eaf331a563c3edaafa1df9d372c52356be09f6a9752` | `c133ff1da66f88ee8dcae57e2919e76fe04bfa9a276647ba4b265ca0bc87b6eb` |

</details>

<a id="sensor-arbol"></a>
## El sensor al árbol: NS contra su línea base, NSB0 (2026-11-27)

**La pregunta** (sesión 2 del spec [El hacha y los árboles](../specs/done/HACHA_Y_ARBOLES.md#el-sensor-al-árbol), el
cambio que eligió Fer después de [la referencia](#hacha-referencia), decisión 8): con un sensor al árbol más cercano, ¿el
modo autónomo aprende a talar? ¿Y la cadena sigue pasando? En NU, la referencia vigente, se talan 0,56 árboles por
generación en las 146-150, y lo que traba es quedarse al lado del mismo árbol: el 76% de los que tienen el hacha pasa a
golpe de un árbol y golpea ahí, pero solo 2 de 223 se quedan los más de 240 ticks que piden 3 golpes. La red no ve los
árboles.

**El cambio** (el spec, "El sensor al árbol"): `SENSOR_ARBOL` en `config.py`, apagado por defecto (`--sensor-arbol` en
`main.py` y `experimento.py`, `sensor-arbol` en `medir_puerta.py`). Prendido, la red tiene 13 entradas: el sensor 12 es la
dirección, relativa al rumbo, y el 13 la distancia, sobre la visión, a un punto 8 px afuera de la esquina de arriba a la
izquierda, en diagonal (`SENSOR_ARBOL_AFUERA`), del árbol que se puede cortar con ese punto más cerca; solo con el hacha
(sin ella, o sin árbol, 0 y 1). Los cerebros se crean con `SimulationConfig.entradas()` (11, o 13 con el switch): da lo
mismo prenderlo en `config.py`, con el flag o en un test. Es común a los dos modos: con el switch cambia también la red
del guiado, no su guía. Nueve tests en `tests/test_sensor_arbol.py`, controlados con tres sensores rotos a propósito (que
apunte a la esquina, que no mire el hacha, que cuente los árboles cortados): cada uno hace fallar su test. La suite, 246.
Con `sensor-arbol`, `medir_puerta.py` recalcula aparte los sensores 12 y 13 en cada percepción (lo distinto va a
`MEDICION inconsistencias`) e imprime cuántas percepciones con el hacha tuvieron el árbol a la vista.

**El seguidor perfecto, antes de elegir el punto** (LEC-025). Fer eligió primero la esquina, que es desde donde se mide
el golpe, con un dato que la sesión dio mal: que deslizando se llegaba a golpe desde casi cualquier lado. Un agente que
sigue la dirección del sensor sin error, deslizando como `act()`, 400 pasos, en 40 mapas de verdad (semillas 1 a 5,
generaciones 1 a 8, fortalezas móviles), desde el hacha y desde 40 puntos al azar de cada mapa: ¿llega a menos de 25 px
de la esquina de un árbol?

| Apunta a | Llegan | Desde el hacha | Pasos (mediana · p90) |
|---|---|---|---|
| La esquina | 1.127 de 1.640 (69%) | 27 de 40 | 14 · 37 |
| El centro | 851 de 1.640 (52%) | 18 de 40 | 13 · 39 |
| 4 px afuera de la esquina | 1.229 (75%) | 31 de 40 | 15 · 39 |
| **8 px afuera de la esquina** | **1.566 (95%)** | **37 de 40** | 19 · 47 |
| 12 px afuera de la esquina | 1.555 (95%) | 37 de 40 | 18 · 41 |

Apuntando a la esquina, 462 de los 500 que no llegan quedan pegados al tronco a la derecha o abajo, a 26-28 px de la
esquina: deslizando hacia ella se converge a su altura contra el tronco, 1 a 3 px fuera de alcance. Con estos números Fer
cambió a 8 px afuera. La guía del modo guiado lleva a la esquina (`_find_nearest_cuttable_tree`): anotado en [mejoras
futuras](../product/mejoras_futuras.md#aparecido-en-el-hacha-y-los-árboles--2026-11-26), fuera de alcance.

**Los controles, con corridas cortas** (los comandos de [la referencia](#hacha-referencia); `P` es el `pesos=` de NT):
- **Apagado, antes y después:** c9, b9, u9, ub9, n4h y g7 con el código de `981976e` (`results/sa_antes/`) y con el
  código nuevo (`results/sa_final/`): los 16 CSV, byte a byte iguales entre sí y con los SHA-256 publicados en la
  referencia; el `agentes_*.csv` y el `geometria_*.csv` de n4h, que no estaban publicados, `a32aedcd…` y `a4cdc986…` en
  los dos. 0 inconsistencias.
- **Prendido se ve** (LEC-029): **s9** y **sb9**, u9 y ub9 con `hacha sensor-arbol`, en `results/sa_prendido/`: la red,
  13→[24, 16]→5; 0 inconsistencias (los sensores 12 y 13, recalculados aparte en cada percepción); el árbol a la vista en
  9.073 de las 9.322 percepciones con el hacha de s9 y en las 4.203 de sb9.
- Los dos juegos, del 2026-11-27, desde `981976e` con el código de esta sesión sin commitear (los SHA-256 de arriba son
  los que se controlan); el después, de 10:21 a 10:29.

**Diseño.** Un cambio contra NU (decisión 8), con su línea base: el sensor cambia la red, así que cambia también lo que
hacen los agentes sin evolución, y NUB0 deja de servir. 10 corridas, a la vez, en `results/hacha_s2/` (la ruta más larga,
243 caracteres; con una carpeta como la de la referencia pasaría los 260, LEC-026):
- **NS:** `medir_puerta.py . results/hacha_s2 S evolucion 150 acercarse deslizar fortalezas-moviles curriculo=30
  sens-etapa0 sens-golpe cruce=0.2
  pesos=FITNESS_ACERCARSE:40,FITNESS_EXPLORATION:0,FITNESS_ANTI_CIRCLE:0,HIT_ENERGY_COST:0,TREE_CUTTING_THRESHOLD:9999 hierro
  brujula-camino acercarse-camino fitness-sin-tope hacha sensor-arbol`;
- **NSB0:** `medir_puerta.py . results/hacha_s2 S sin_evolucion 150 acercarse deslizar fortalezas-moviles curriculo=30
  sens-etapa0 sens-golpe
  pesos=FITNESS_ACERCARSE:40,FITNESS_EXPLORATION:0,FITNESS_ANTI_CIRCLE:0,HIT_ENERGY_COST:0,TREE_CUTTING_THRESHOLD:9999 hierro
  brujula-camino hacha sensor-arbol`.
- NU y NUB0 no se corren: van sin criterio, desde `results/medicion_hacha_20261126/` (sus SHA-256, en [la
  referencia](#hacha-referencia)).

**Criterio, fijado antes de lanzar** (gens 146-150; por semilla, NS contra NSB0 de la misma semilla):
1. **Talar** (la decisión 5, HACHA-06): `arboles_cortados` por generación, **al menos 1 y más que NSB0** (un empate no
   cuenta), **en 4 de 5 semillas**. Dos medidas independientes (LEC-018):
   - **a. la de la decisión 5** (de los que agarran el hacha, la parte que corta al menos un árbol): se lee al lado. En
     NUB0 dio 0% en las 5 semillas, así que no agrega;
   - **b. la condicional, fijada otra vez por Fer el 2026-11-27** (LEC-032): de los agentes con el hacha que pasan a golpe
     de un árbol, por agente, la parte de esos ticks en que golpea menos la parte de todos sus ticks con el hacha en que
     golpea. **Acompaña si, en 4 de 5 semillas, NS en las 146-150 tiene al menos 10 agentes con el hacha a golpe de un
     árbol, una condicional de al menos +0,10, y mayor que la de NSB0 en las generaciones 31-150 juntas.** Por qué: en
     NUB0, en las 146-150, hubo 1 · 0 · 3 · 1 · 1 casos por semilla, y la condicional de la referencia "acompañó" en 4 de 5
     con uno a tres agentes. Sin evolución, después del currículo cada generación es la misma población al azar (lo único
     que cambia es que se alargan 180 ticks cada 4): juntas, las 31-150 de NUB0 tienen 49 · 49 · 72 · 56 · 50 casos, con
     −0,023 · +0,072 · −0,022 · −0,027 · −0,006 y un desvío por agente de 0,20 a 0,27. El +0,10 es el tamaño mínimo
     (LEC-018): con 10 a 60 agentes, de 1 a 3 errores estándar. **Aplicada a NU contra NUB0, da 1 de 5** (la semilla 2,
     +0,139 con 13 agentes): no acompaña, como se leyó en la referencia;
   - **talar está aprendido si cumple el criterio y la condicional acompaña.** Si pasa el criterio sin la condicional, se
     anota así y lo decide Fer: golpear no cuesta (`HIT_ENERGY_COST:0`), y si aprenden a quedarse al lado del árbol
     golpeando todo el tiempo, la condicional da 0 aunque talen.
2. **La cadena** (la decisión 4, HACHA-04): cada paso 2 a 6 (`agentes_llave_roja`, `agentes_puerta_madera`,
   `agentes_llave_dorada`, `agentes_puerta_hierro`, `agentes_cofre`), **al menos 1 agente por generación y más que NSB0, en
   4 de 5**.
- **Qué diría cada resultado:**
  - **talar pasa, con la condicional, y la cadena también:** el sensor enseña a talar sin romper la cadena (el bloque del
    DoD). Si NS pasa a ser la referencia lo decide Fer (decisión 9);
  - **talar pasa sin la condicional:** talan más, sin golpear más al lado del árbol; se mira si se quedan más (los ticks a
    golpe de un árbol) y lo decide Fer;
  - **talar no pasa:** se diagnostica con lo que mide `hacha` (¿llegan más al árbol?, ¿se quedan más?, ¿cuántos pasan los
    240 ticks?) y Fer decide si sigue con otro cambio de la decisión 8 (el pago de talar, una rareza de la decisión 7) o
    cierra talar como no aprendido;
  - **la cadena cae:** NS no va a la referencia como está (decisión 4), y lo decide Fer;
  - **si NSB0 tala 1 árbol por generación o más:** la línea base tala sola con el sensor; el criterio pide más que ella, y
    se informa.
- **Se informan, sin criterio:** el hacha por ventana (la decisión 6: cuántos la agarran y cuándo, los ticks a golpe de un
  árbol, la parte golpeando ahí, los golpes, los cortes, qué frena los golpes, las casitas); NS contra NU y NSB0 contra
  NUB0 (los árboles, la cadena, las manzanas, la edad, por ventana); las líneas `SENSOR_ARBOL`; el tiempo de cada corrida.
- **El script:** `mediciones/analizar_sensor_arbol.py`, nuevo, escrito mientras corría la tanda (el plan era extender
  `analizar_hacha.py`; un script aparte no toca el que dio lo publicado). Suma al diagnóstico cuántos de los que tienen el
  hacha pasan más de 240 ticks a golpe de un árbol. Probado antes de leer: con NU y NUB0 como NS y NSB0 da lo publicado en
  [la referencia](#hacha-referencia) y la condicional nueva, 1 de 5, con 0 errores.

**Cómo se corrió.** Las 10 a la vez, desde `0a62763` con el árbol limpio (`commit.txt`), en `results/hacha_s2/`, del
2026-11-27 a las 10:44:58 a las 13:27:07 (2 h 42 min; NS, 2,62 h a 2,70 h; NSB0, 1,95 h a 1,97 h). Las 10 líneas
`MEDICION inconsistencias=0 filas=9000`, todas con la red `13→[24, 16]→5`. Las líneas `SENSOR_ARBOL` (percepciones con el
hacha, con el árbol a la vista): NS 691.100 y 649.851 · 735.172 y 656.080 · 741.931 y 670.483 · 666.304 y 600.716 ·
586.766 y 544.235; NSB0 131.856 y 116.379 · 131.534 y 110.869 · 131.373 y 113.190 · 123.093 y 107.416 · 134.373 y
120.203. La salida del script, en `analisis.txt` de esa carpeta.

**Antes de leer** (`conteo`): agentes con el hacha en las 146-150, NS 10 · 17 · 60 · 39 · 42 (6,7 por generación; NU tenía
8,9) y NSB0 4 · 8 · 5 · 11 · 4 (1,3). **A golpe de un árbol en la ventana, NS 8 · 5 · 48 · 30 · 11:** la condicional se
compara en las semillas 3, 4 y 5. En la 1 y la 2 no llega a los 10 casos. **Con 3 comparables no puede acompañar en 4 de
5, dé lo que dé:** se lee igual y se informa. La base de NSB0 en las 31-150 tiene 56 · 52 · 46 · 50 · 52 casos. Los
controles, 0 errores: 9.000 filas por corrida, nada dado al nacer desde la 31, el umbral en 9999 en `pesos`, los cortes de
cada uno suman `arboles_cortados`, la columna `sensor_arbol` en 1, la red de 13 en el log, y la gen 1 de NSB0 es la de NS
salvo `evolucion` y el fitness.

**Resultados** (gens 146-150, por semilla, 1 a 5):

| | NS | NSB0 | Pasa (pide 4 de 5) |
|---|---|---|---|
| **Talar:** árboles por generación | 0 · 0 · 2,4 · 1,6 · 0,2 (0,84) | 0,4 · 0 · 0 · 0,2 · 0 (0,12) | ❌ **2 de 5** (la 3 y la 4) |
| (a) de los que agarran el hacha, los que cortan | 0% (0 de 10) · 0% (0 de 17) · 18% (11 de 60) · 21% (8 de 39) · 2% (1 de 42) | 50% (2 de 4) · 0% (0 de 8) · 0% (0 de 5) · 9% (1 de 11) · 0% (0 de 4) | se lee al lado: más que NSB0 en 3 de 5 |
| (b) la condicional, NS en la ventana (agentes) contra NSB0 en las 31-150 | −0,469 (8) · −0,053 (5) · +0,009 (48) · −0,063 (30) · −0,083 (11) | +0,041 (56) · +0,011 (52) · +0,003 (46) · +0,042 (50) · −0,031 (52) | ❌ **0 de 5** (comparables, la 3, la 4 y la 5; ninguna llega a +0,10) |
| Llave roja | 56,0 · 53,2 · 57,0 · 32,2 · 54,0 (50,48) | 1,2 · 1,2 · 0,6 · 1,4 · 1,4 (1,16) | ✅ 5 de 5 |
| Puerta de madera | 53,2 · 47,0 · 53,4 · 9,8 · 49,2 (42,52) | 0 | ✅ 5 de 5 |
| Llave dorada | 53,2 · 45,6 · 53,2 · 7,6 · 48,4 (41,60) | 0 | ✅ 5 de 5 |
| Puerta de hierro | 39,0 · 11,6 · 16,2 · 0,4 · 19,2 (17,28) | 0 | ✅ 4 de 5 (la 4, 0,4) |
| Cofre | 35,0 · 8,2 · 12,6 · 0,2 · 16,4 (14,48) | 0 | ✅ 4 de 5 (la 4, 0,2) |

**Lectura.**
1. **Talar no pasa con el sensor** (HACHA-06 ❌ en NS): 2 de 5. La 3 y la 4 son las primeras semillas del spec que llegan a
   1 árbol por generación (2,4 y 1,6), y el promedio de la ventana sube de 0,56 (NU) a 0,84. Pero en toda la corrida NS
   corta lo mismo que NU: 438 árboles contra 476 (104 · 61 · 133 · 104 · 36, contra 52 · 137 · 26 · 113 · 148), y por
   ventana de 0,11 a 0,85 por generación, contra 0,29 a 1,05 de NU. La ventana de NS queda dentro de lo que NU varió entre
   sus propias ventanas: con una tanda, no hay un cambio en talar que se le pueda atribuir al sensor. NSB0 corta poco (34
   árboles en toda la tanda; NUB0, 41): en la ventana, 0,4 por generación en la semilla 1, con 2 de sus 4 agentes con el
   hacha. No llega a 1: no hace falta el aviso del criterio.
2. **La condicional no acompaña, tampoco en las semillas comparables:** +0,009, −0,063 y −0,083, con 48, 30 y 11 agentes.
   NS no golpea más al lado de un árbol que en general. Los que tienen el hacha, en la ventana, golpean en el 87 · 62 · 89
   · 82 · 70% de esos ticks, y a golpe de un árbol en el 44 · 68 · 94 · 69 · 51% (la misma cuenta en NU: 84 · 83 · 21 · 90
   · 85% y 89 · 97 · 14 · 95 · 76%). Todos los agentes, en toda la corrida (`ENERGIA_GOLPE`, la cuenta que publicó la
   referencia): NS golpea en el 72 · 61 · 71 · 70 · 42% de los ticks; NU, en el 46 · 84 · 21 · 67 · 88%. Como en NU, lo
   que tala sale de golpear en todos lados.
3. **La cadena se sostiene** (HACHA-04 ✅ en NS): los cinco pasos, la puerta de hierro y el cofre en 4 de 5. La semilla 4
   cae en toda la cadena desde la puerta de madera (9,8 por generación; el cofre, 0,2), como la 3 en NU, y es una de las
   dos que talan. En la 3, la otra, la cadena está entera (el cofre, 12,6): no se ve que talar le quite a la cadena. En
   promedio, NS queda como NU (el cofre, 14,48 contra 14,52).
4. **El sensor se ve, pero la población no aprende a quedarse** (el hacha, sin criterio). El árbol está a la vista en el 89
   al 94% de las percepciones con el hacha de NS (las líneas `SENSOR_ARBOL`). En la ventana, 6 de los 168 que tienen el hacha
   pasan más de 240 ticks a golpe de un árbol (NU, 2 de 223); en toda la corrida, 264 de 4.833, el 5,5% (NU, 148 de 5.321,
   el 2,8%). Las líneas base se quedan más que las dos: NSB0, 72 de 830 (8,7%); NUB0, 66 de 793 (8,3%). Son redes al azar,
   algunas de las cuales se quedan quietas. La mediana de ticks a golpe, en la ventana, es 10 (NU, 18). Los 21 cortes de
   la ventana son de 20 agentes, con una mediana de 3 golpes y 86,5 ticks a golpe de un árbol, y 5 de ellos pasaron los
   240 ticks (NU: 14 cortes de 14 agentes, con una mediana de 1 golpe y 38 ticks). Son 197 golpes para 21 cortes, 9,4 por
   corte (NU, 11,6). Los que cortan se quedan algo más que en NU, pero son la excepción: **con la información del árbol, la
   selección no premió quedarse.**
5. **El hacha, menos y más tarde:** 6,72 agentes por generación en la ventana, en el tick 345,5 (mediana), contra 8,92 en
   el 163 de NU. Las casitas: NS destruye 20 en toda la tanda (2 · 8 · 4 · 3 · 1 · 2 por ventana); NSB0, ninguna.

**Qué sugiere** (lo decide Fer, decisión 9). NS no pasó talar, así que la referencia sigue siendo NU (decisión 3), y el
switch queda apagado por defecto: no hay una mejora que se le pueda atribuir. El sensor descarta una explicación: la red
ahora ve el árbol y la población igual no se queda. Lo que falta no es información, es una razón para quedarse: el corte
le paga 15 al que da el último golpe, y para eso hay que quedarse 240 ticks. Quedan dos caminos de la decisión 8, más
cerrar:
- **`TREE_HITS_TO_CUT:1` contra NU, sin código** (`pesos=`, con su línea base NUB0 con el mismo `pesos=` y una carpeta
  corta, LEC-026): prueba directo si la traba son los 240 ticks. Lo previsible, escrito antes de medir: como golpean en
  todos lados, con un golpe cortarían mucho más, y probablemente pase. Diría que la regla era la traba, no que aprendieron
  a quedarse; y cambia el puzzle, así que si queda lo decide Fer y va al README.
- **El pago de talar** (`TREE_CUT_REWARD`, sin código): le paga más al último golpe. Con 3 golpes, sigue premiando llegar
  último más que quedarse.
- **Cerrar talar como no aprendido** (decisión 9), como comer: dos intentos (NU y NS), con el mismo diagnóstico. Queda el
  cierre del spec: el README con los números de NU y el sensor, las rarezas en mejoras futuras.

**Decidido por Fer (2026-11-27):** NU sigue siendo la referencia vigente, con NUB0 de línea base. El sensor al árbol queda
en el código, apagado por defecto. Lo próximo es **`TREE_HITS_TO_CUT:1` contra NU**, sin código: NG (NU con un golpe) y su
línea base NGB0 (NUB0 con un golpe), con el criterio y la condicional fijados antes de lanzar.

<details><summary>SHA-256 de la tanda (corrida · agentes · geometría; se regenera desde 0a62763 con los comandos de arriba)</summary>

| Corrida | `corrida_*.csv` | `agentes_*.csv` | `geometria_*.csv` |
|---|---|---|---|
| NS s1 | `8270c474c3c65c2d114deaf8b67a355c56650faabf30da902a23b19ffb10df33` | `6ea008db78cdc150e782b83daa2934b39c9582c0a6d382793ba81818a9411863` | `ab5c875169e3ecf20a66e4f25e7f457ec0fa4685a500ef20ae05a70f6ca84352` |
| NS s2 | `a56cc09dd8c6bbea170743e81e8b753d04df14766dbdfb696261bd6b2534757a` | `994c7a9775cc3d39859325761420ee92649abf4f400db9fdf5d6c89d4fac5204` | `55b06bc57236346c1bca4ea8ff07679aa25b273ba71c9addd68f1263f40f4302` |
| NS s3 | `859e410cb56f60b8d3a4ff4adc498bb00da5f1c208e1745ca2a802ac5bb1ebe7` | `9ad7e18dd7f96f125804a73fdcb9825155861947e150fdd6c1e2f4044ae3f416` | `7567bafc2e7ab0106e5ca50591341a97c9829a3a7bfa73ba155c5d14e727688c` |
| NS s4 | `86a21e4e5b1c213f26e4bcd735fab271cedf55ff6bc46a8747d61e2a76877ce6` | `279532ea0f4a2b4b6d170db1e88fdc204a016ea5a4b0c4832e55b8465aa7e58e` | `235477f336d1e4bac9a9cd9805af90a5c9adda9103cf8c7f07d6c649cbec799f` |
| NS s5 | `599f70c25a8e5a0eba99c9f7ca4ff4c1282d5d7543a16b2d257ad56a8766e495` | `79cb5eca1eb9ba3ce98e5c3a14954e619e7386700fca729f905d30196c5e2e3d` | `35e1ecf7dd75ca006f40041b0af1808a02d5048d1573d0ff6ab107335c951591` |
| NSB0 s1 | `18d6ea83abbfac70f05be0e7f0ab3c5cdd04712775f3908d18741109cafd26d2` | `9b0a491db4661265a18d0cef1cda0b27238d2e62d07359ef5689b104a1f2f90a` | `cbcb65b971a19ceb57fa4335a0f58897c85f55985ceb9ad129451286b6f4923a` |
| NSB0 s2 | `c97a3ee47a12aaef314a04b4c6aa705359e8601c32b4aebbbb170a0d0821cc37` | `9ef637091aa7c7af949f09b51dbcc49cdb3d39a353555463b6fd775ebb841398` | `924e169fb1102c78083e2f88b57da8616d78ec4fa994959ad241578562408ace` |
| NSB0 s3 | `b717ebf5ace60934d3880df2020f830c206e71a9e6c382c2025dfc8c9e2967aa` | `855c92966b4d5d59ea8672b64779a575723b8923a4af60b179231fbfa675c35a` | `888a97b3a768ad748bb55a537c0e71f7e57ee7470b1ce75a14412de615b353fb` |
| NSB0 s4 | `2e3d86f521728f135a846b299b2a8714e0728e56bbc9337e7d7a7ba3504de916` | `a353cdfbff838fba191e2aa8447a248e84d82c98a9e2d1641a06bbc3bbe86a6a` | `e2875508dc4251df0edce4f2d910becaeb8ecf7af51b68847015ce11f88a76d3` |
| NSB0 s5 | `8f2c7d79e58146388565df03d88af5bb7209212b4f677ffc36d2bcbd7a65f1d5` | `aa4b531acc2171d6b7437b0a7a592c89027e4805f18e34a13b6ea06ff2763024` | `0a9a799cebff312898174738daac7b7535d4b6ac9a5934bf3ae0924562ba753b` |

</details>

<a id="un-golpe"></a>
## Un golpe por árbol: NG contra su línea base, NGB0 (2026-11-27)

**La pregunta** (sesión 3 del spec [El hacha y los árboles](../specs/done/HACHA_Y_ARBOLES.md), el cambio que eligió
Fer después de [el sensor al árbol](#sensor-arbol), decisión 8): con un golpe por árbol (`TREE_HITS_TO_CUT:1` en el
`pesos=`, sin código en la simulación), ¿el modo autónomo tala? ¿Y la cadena sigue pasando? En NU, la referencia vigente,
y en NS, lo que traba es quedarse: el 76% de los que tienen el hacha pasa a golpe de un árbol y golpea ahí, pero casi
nadie se queda los más de 240 ticks que piden 3 golpes. NG prueba directo si la traba eran esos 240 ticks.

**Lo previsible, escrito antes de medir** (en [el sensor al árbol](#sensor-arbol)): como golpean en todos lados, con un
golpe cortarían mucho más, y probablemente pase. Diría que la regla era la traba, no que aprendieron a quedarse: con un
golpe no hace falta quedarse. Y cambia el puzzle: si la regla queda, lo decide Fer y va al README.

**Qué cambia con un golpe, en el código** (mirado antes de fijar el criterio):
- el árbol cae en el tick en que le cuenta el golpe (`Tree.should_be_cut`), queda como tronco (no choca) y no vuelve en
  la generación; en la siguiente, el mapa se arma de nuevo con todos en pie (`reset_food`). `process_tree_hit` vuelve con
  el primer corte: cada golpe que cuenta corta un árbol, y un golpe ya no cuenta en varios árboles;
- `ar_ticks_25` y `ar_ticks_golpe_25` cuentan los árboles sin cortar (con el umbral en 9999, todos se pueden cortar): con
  un golpe, la pasada a golpe de un árbol termina en el tick en que golpea;
- siguen las dos esperas: la del agente, 120 ticks después de cortar, que es la misma que pone abrir una puerta, así que
  un corte demora su próxima puerta; y la del mapa, 30 ticks después de cualquier corte;
- cada corte le paga 15 al que corta y suelta 20 manzanas: con muchos cortes, cambia la comida.

**La condicional, otra vez** (LEC-032; elegida por Fer el 2026-11-27, antes de lanzar). La de la Sesión 2 (de los ticks a
golpe de un árbol, la parte en que golpea, menos la de todos sus ticks con el hacha) no sirve con un golpe: la pasada se
corta justo cuando golpea. Se midió con un modelo, no con el juego (LEC-033): agentes que golpean sin mirar dónde están
(sin aprendizaje: la medida tendría que dar 0), con una cadena de Markov de dos estados (la parte golpeando, p de 0,1 a 0,9;
rachas de golpe de largo medio 1, 10 o 100 ticks), 2.000 ticks con el hacha, 3 pasadas a golpe de un árbol de 12 ticks de
media (geométricas) y 1.500 agentes por casilla. Con un golpe, la pasada termina en el primer tick golpeando:

| Cómo golpean | La de la Sesión 2, con 3 golpes | La de la Sesión 2, con 1 golpe | **Al llegar**, con 1 golpe |
|---|---|---|---|
| Al azar, tick a tick | −0,004 a +0,002 | +0,023 a +0,074 | −0,008 a +0,003 |
| En rachas de 10 ticks | −0,002 a +0,005 | −0,185 a −0,062 | −0,006 a +0,011 |
| En rachas de 100 ticks | −0,007 a +0,009 | −0,245 a −0,075 | −0,010 a +0,005 |

La de la Sesión 2 se mueve sola, para un lado o para el otro según cómo golpeen; la línea base tiene el mismo sesgo, pero
las redes al azar no golpean como las evolucionadas, así que comparar no lo cancela. **La condicional al llegar:** por
agente, la parte de sus llegadas a golpe de un árbol (el primer tick de cada pasada, antes del golpe de ese tick) en que
golpea, menos la parte de todos sus ticks con el hacha en que golpea. El primer tick no depende de que el árbol caiga.
Razonado, no medido: si hay árboles pegados, cortar uno puede dar una llegada al de al lado que no habría sin golpear; la
espera de 120 ticks del agente después de cortar lo limita, y la línea base tiene el mismo efecto.

**El diagnóstico, otro** (elegido por Fer): "más de 240 ticks a golpe" no diagnostica con un golpe. Lo reemplaza, sin
criterio, **el embudo y los frenos**: de los que tienen el hacha, cuántos llegan a golpe de un árbol, golpean ahí, cortan
y cortan 2 o más; los golpes frenados por la espera del agente y por la del mapa; y los golpes a las puertas frenados por
un corte (`bloq_agente_corte`, la de madera; `h_bloq_agente`, la de hierro, que también frena abrir la de madera).

**La medición nueva:** el argumento `llegadas` de `medir_puerta.py` (va con `hacha`, solo mide) suma `ar_llegadas` y
`ar_llegadas_golpe` a `agentes_*.csv`. Va contra `MEDICION inconsistencias` que cada agente con ticks a golpe de un árbol
tenga al menos una llegada, que las llegadas no pasen de esos ticks y que las llegadas golpeando no pasen de las llegadas
ni de `ar_ticks_golpe_25`. Tres tests nuevos en `tests/test_arboles.py` (la corrida corta con `hacha llegadas`: suma sus
dos columnas y deja lo demás igual que con `hacha`; cada pasada empieza con una llegada y hay menos llegadas que ticks a
golpe; sin `hacha` no corre).

**Los controles, con corridas cortas** (u9h: NU semilla 5, 6 generaciones, con `hacha`; g9h: lo mismo, con
`,TREE_HITS_TO_CUT:1` al final del `pesos=`):
- **Un golpe se ve** (LEC-029; con el código de `14e70c1`, en `results/s3c/`, de 15:04 a 15:07): u9h da 11 golpes
  contados y ningún corte, como en la referencia, y su `corrida_*.csv` es el de u9 publicado (`845c5d6b…`). g9h corta 3
  árboles en la generación 6, cada golpe contado corta uno (3 golpes, 3 cortes), los cortes de cada uno suman
  `arboles_cortados` y el `pesos` del CSV termina en `TREE_HITS_TO_CUT:1`. 0 inconsistencias en las dos.
- **`llegadas` solo mide** (con el código nuevo, en `results/s3n/`, de 15:49 a 15:52): sin el argumento, u9h y g9h dan los
  tres CSV byte a byte iguales que con el código de antes (corrida, agentes y geometría: `845c5d6b…`, `6325d9ad…` y
  `029ccad0…`; `e3031d93…`, `28d87d39…` y `32e6b2c8…`). Con `llegadas`, la corrida y la geometría, iguales, y
  `agentes_*.csv` suma sus dos columnas con el resto igual. 0 inconsistencias en las cuatro. Prendido se ve: 13 y 9
  llegadas, 9 y 7 de ellas golpeando, y 3 y 2 agentes con dos llegadas o más.
- La suite, 249 tests (246 y los 3 nuevos), en 2 min 21 s.

**Diseño.** Un cambio contra NU (decisión 8), con su línea base: un golpe también le cambia el mundo a la línea base, así
que NUB0 deja de servir. 10 corridas, a la vez, en `results/hacha_s3/` (la ruta más larga, 255 caracteres, LEC-026):
- **NG:** `medir_puerta.py . results/hacha_s3 S evolucion 150 acercarse deslizar fortalezas-moviles curriculo=30
  sens-etapa0 sens-golpe cruce=0.2
  pesos=FITNESS_ACERCARSE:40,FITNESS_EXPLORATION:0,FITNESS_ANTI_CIRCLE:0,HIT_ENERGY_COST:0,TREE_CUTTING_THRESHOLD:9999,TREE_HITS_TO_CUT:1
  hierro brujula-camino acercarse-camino fitness-sin-tope hacha llegadas`;
- **NGB0:** `medir_puerta.py . results/hacha_s3 S sin_evolucion 150 acercarse deslizar fortalezas-moviles curriculo=30
  sens-etapa0 sens-golpe
  pesos=FITNESS_ACERCARSE:40,FITNESS_EXPLORATION:0,FITNESS_ANTI_CIRCLE:0,HIT_ENERGY_COST:0,TREE_CUTTING_THRESHOLD:9999,TREE_HITS_TO_CUT:1
  hierro brujula-camino hacha llegadas`.
- NU y NUB0 no se corren: van sin criterio, desde `results/medicion_hacha_20261126/` (sus SHA-256, en [la
  referencia](#hacha-referencia)).

**Criterio, fijado antes de lanzar** (gens 146-150; por semilla, NG contra NGB0 de la misma semilla):
1. **Talar** (la decisión 5, HACHA-06): `arboles_cortados` por generación, **al menos 1 y más que NGB0** (un empate no
   cuenta), **en 4 de 5 semillas**. Dos medidas independientes (LEC-018):
   - **a. la de la decisión 5** (de los que agarran el hacha, la parte que corta al menos un árbol): se lee al lado;
   - **b. la condicional al llegar.** **Acompaña si, en 4 de 5 semillas, NG en las 146-150 tiene al menos 10 agentes con
     el hacha que llegan a golpe de un árbol y una condicional de al menos +0,10, y NGB0 en las generaciones 31-150 juntas
     tiene al menos 10 y una condicional menor que la de NG.** Una semilla con menos de 10 en NG o en NGB0 no compara
     (LEC-032): si quedan menos de 4 comparables, no puede acompañar, y se informa. El +0,10 es el tamaño mínimo de la
     Sesión 2; el modelo, sin aprendizaje, da de −0,010 a +0,011;
   - **talar está aprendido si cumple el criterio y la condicional acompaña.** Si pasa el criterio sin la condicional, se
     anota así (lo previsible: talan porque golpean en todos lados) y lo decide Fer.
2. **La cadena** (la decisión 4, HACHA-04): cada paso 2 a 6 (`agentes_llave_roja`, `agentes_puerta_madera`,
   `agentes_llave_dorada`, `agentes_puerta_hierro`, `agentes_cofre`), **al menos 1 agente por generación y más que NGB0, en
   4 de 5**.
- **Qué diría cada resultado:**
  - **talar pasa, con la condicional, y la cadena también:** con un golpe, golpean más al llegar a un árbol que en
    general: talar aprendido, con la regla de un golpe. Si la regla y NG quedan como la referencia, lo decide Fer
    (decisión 9), y va al README;
  - **talar pasa sin la condicional:** lo previsible. La traba eran los 240 ticks, y talan porque golpean en todos lados;
    Fer decide si la regla queda y si talar se cierra así;
  - **talar no pasa:** ni con un golpe. El embudo dice dónde se traba (¿llegan?, ¿golpean ahí?, ¿los frena una espera?),
    y Fer decide;
  - **la cadena cae:** NG no va a la referencia como está (decisión 4); se miran los golpes a las puertas frenados por un
    corte, y lo decide Fer;
  - **si NGB0 tala 1 árbol por generación o más:** la línea base tala sola con un golpe; el criterio pide más que ella, y
    se informa.
- **Se informan, sin criterio:** el embudo y los frenos por ventana, los golpes a las puertas frenados por un corte, la
  condicional de la Sesión 2 (con su sesgo), NG contra NU y NGB0 contra NUB0 (los árboles, la cadena, las manzanas, la
  edad, por ventana) y el tiempo de cada corrida.
- **El script:** `mediciones/analizar_un_golpe.py`, nuevo (no toca los que dieron lo publicado). Probado antes de lanzar:
  con NU y NUB0 como NG y NGB0 da lo publicado en [la referencia](#hacha-referencia) y en [el sensor al
  árbol](#sensor-arbol), con 0 errores. Y con un par corto de un golpe (g9h con `llegadas` como NG, y NGB0 semilla 5, 6
  generaciones, en `results/s3t/`), 0 errores: encontró que el script se caía con la base vacía de la condicional de la
  Sesión 2, corregido antes de lanzar. Antes de leer, `conteo`: los casos de la condicional al llegar y los controles
  (entre ellos, que con un golpe cada golpe contado corte un árbol y que el `pesos` termine en `TREE_HITS_TO_CUT:1`).

**Cómo se corrió.** Las 10 a la vez, desde `2ab5e15` con el árbol limpio (`commit.txt`), en `results/hacha_s3/`, del
2026-11-27 a las 16:00:12 a las 18:49:54 (2 h 50 min; NG, 2,68 h a 2,83 h; NGB0, 1,92 h a 1,94 h). Las 10 líneas
`MEDICION inconsistencias=0 filas=9000`, todas con la red de 11 entradas. El control del script, antes de leer: con la
referencia como NG y NGB0 da lo publicado, 0 errores. La salida de la lectura, en `analisis.txt` de esa carpeta.

**Antes de leer** (`conteo`): agentes con el hacha en las 146-150, NG 10 · 41 · 19 · 15 · 24 (4,4 por generación; NU tenía
8,9) y NGB0 4 · 4 · 3 · 6 · 1 (0,7). **Llegan a golpe de un árbol en la ventana, NG 6 · 15 · 10 · 9 · 19:** la condicional
al llegar se compara en las semillas 2, 3 y 5; en la 1 y la 4 no llega a los 10 casos. **Con 3 comparables no puede
acompañar en 4 de 5, dé lo que dé:** se lee igual y se informa. La base de NGB0 en las 31-150 tiene 60 · 56 · 60 · 48 · 57
casos. Los controles, 0 errores: 9.000 filas por corrida, nada dado al nacer desde la 31, el `pesos` termina en
`TREE_CUTTING_THRESHOLD:9999,TREE_HITS_TO_CUT:1`, cada golpe contado corta un árbol (golpes igual a cortes), los cortes de
cada uno suman `arboles_cortados`, las columnas de `llegadas` están, la red de 11 en el log, y la gen 1 de NGB0 es la de NG
salvo `evolucion` y el fitness.

**Resultados** (gens 146-150, por semilla, 1 a 5):

| | NG | NGB0 | Pasa (pide 4 de 5) |
|---|---|---|---|
| **Talar:** árboles por generación | 1,6 · 4,6 · 3,2 · 1,6 · 6,8 (3,56) | 0,8 · 0,2 · 1,0 · 0 · 0,6 (0,52) | ✅ **5 de 5** |
| (a) de los que agarran el hacha, los que cortan | 40% (4 de 10) · 37% (15 de 41) · 47% (9 de 19) · 20% (3 de 15) · 75% (18 de 24) | 50% (2 de 4) · 25% (1 de 4) · 67% (2 de 3) · 0% (0 de 6) · 100% (1 de 1) | se lee al lado: más que NGB0 en 2 de 5 |
| (b) la condicional al llegar, NG en la ventana (agentes) contra NGB0 en las 31-150 | +0,089 (6) · +0,041 (15) · +0,000 (10) · −0,019 (9) · +0,021 (19) | +0,006 (60) · +0,024 (56) · −0,030 (60) · +0,039 (48) · −0,004 (57) | ❌ **0 de 5** (comparables, la 2, la 3 y la 5; ninguna llega a +0,10) |
| Llave roja | 55,0 · 56,4 · 43,0 · 18,6 · 55,0 (45,60) | 1,6 · 1,4 · 1,4 · 1,0 · 2,0 (1,48) | ✅ 5 de 5 |
| Puerta de madera | 45,0 · 47,6 · 41,0 · 0,4 · 49,6 (36,72) | 0 · 0 · 0,2 · 0,2 · 0,2 (0,12) | ✅ 4 de 5 (la 4, 0,4) |
| Llave dorada | 43,0 · 47,4 · 40,8 · 0 · 48,6 (35,96) | 0 · 0 · 0,2 · 0,2 · 0,2 (0,12) | ✅ 4 de 5 (la 4, 0) |
| Puerta de hierro | 17,8 · 21,6 · 17,6 · 0 · 16,2 (14,64) | 0 | ✅ 4 de 5 (la 4, 0) |
| Cofre | 12,6 · 18,0 · 12,0 · 0 · 11,2 (10,76) | 0 | ✅ 4 de 5 (la 4, 0) |

**Lectura.**
1. **Talar pasa el criterio en 5 de 5** (HACHA-06, el criterio ✅ en NG): 3,56 árboles por generación en la ventana, contra
   0,52 de NGB0 y 0,56 de NU. En toda la corrida, NG corta 3.021 árboles (620 · 177 · 791 · 711 · 722), seis veces los 476
   de NU. La línea base también corta más con un golpe (NGB0, 279 en toda la tanda; NUB0, 41), y en la semilla 3 llega a
   1,0 por generación en la ventana: el aviso del criterio. Esa semilla igual pasa, con 3,2.
2. **La condicional al llegar no acompaña:** con 3 comparables no podía, y en esas tres da +0,041, +0,000 y +0,021, lejos
   de +0,10. La de la semilla 1, +0,089, es con 6 agentes. Por ventana, las cinco semillas juntas: +0,052 · +0,033 · +0,026
   · +0,017 · +0,001 · +0,023; baja, no sube. **Talar pasa el criterio, pero no está aprendido** como lo define el spec: lo
   previsible.
3. **Golpean en todos lados, y cada vez más** (medido aparte con los `agentes_*.csv`, la suma de `ar_ticks_golpe` sobre la
   de `ar_ticks` de los que tienen el hacha, y lo mismo con las llegadas; la misma cuenta da para NU los números
   publicados). En la ventana, los que tienen el hacha golpean en el 78 · 94 · 100 · 15 · 84% de sus ticks con el hacha, y
   en el 65 · 98 · 100 · 15 · 75% de sus llegadas a golpe de un árbol. Por ventana, todas las semillas, sus ticks golpeando
   suben del 47% en las 1-30 al 86% en las 121-145 (83% en la ventana), y sus llegadas golpeando, del 46% al 82% (69%);
   en NGB0 quedan entre 31% y 42%. Lo que sube con la evolución es golpear en general (golpear no cuesta: `HIT_ENERGY_COST`
   en 0), y lo que tala sale de ahí. NU golpeaba casi lo mismo (84 · 83 · 21 · 90 · 85%) y no talaba: la traba era la
   regla de 3 golpes.
4. **El embudo dice dónde cambió** (la ventana): de los 109 que tienen el hacha, el 54% llega a golpe de un árbol, el 50%
   golpea ahí y el 45% corta (24, el 22%, cortan 2 o más). En NU llegaba el 76% y golpeaba ahí el 67%, pero cortaba el 6%:
   de los que golpean al lado de un árbol, NG corta el 91% y NU el 9%. En las 31-145, corta el 34% de los que tienen el
   hacha en NG y el 25% en NGB0. Los frenos, por generación en la ventana: 36 golpes por la espera del agente y 5 por la
   del mapa (NU, 16 y 8, más 147 por la del árbol, que con un golpe no frena).
5. **La cadena se sostiene** (HACHA-04 ✅ en NG): los cinco pasos, 4 de 5. La semilla 4 nunca armó la cadena: la puerta de
   madera, de 0,4 a 2,7 por generación en todas las ventanas, mientras corta de 4,6 a 6,6 árboles por generación en las del
   medio; en la ventana, sus agentes con el hacha golpean en el 15% de sus ticks. En NU se quedó corta la 3 (la puerta de madera, 23), en
   NS la 4 (9,8): que una semilla de cinco se quede corta en la cadena pasó en las tres tandas. Contando las cuatro que la arman en cada una, NG queda debajo
   de NU: la puerta de madera, 45,8 contra 52,6 por generación; la de hierro, 18,3 contra 23,9; el cofre, 13,5 contra 18,1.
6. **Los golpes a las puertas frenados por un corte se multiplican:** a la de madera, 37 por generación en la ventana (NU,
   4,4), y de 820 a 3.051 por ventana en toda la corrida (NU, de 7 a 596); a la de hierro, por la espera del agente, 5 por
   generación en la ventana (NU, 0), y de 244 a 1.665 por ventana (NU, de 0 a 208). No está medido cuánto le cuestan a la
   cadena: un golpe frenado demora la puerta, pero el agente sigue golpeando. Con una tanda, la diferencia con NU en la
   cadena no se le puede atribuir.
7. **La condicional de la Sesión 2** (sin criterio, con su sesgo): +0,044 (6) · +0,010 (15) · +0,000 (10) · −0,078 (9) ·
   +0,015 (19), contra NGB0 +0,023 · +0,038 · −0,037 · +0,001 · −0,071. Ninguna cerca de +0,10: dice lo mismo que la de
   llegar.
8. **Más comida, generaciones más largas:** cada corte suelta 20 manzanas. En la ventana, NG tiene 1,43 manzanas por agente
   (NU, 0,92), vive 1.081 ticks (NU, 1.039) y la generación dura 1.742 ticks (NU, 1.399); por eso cada corrida de NG tardó
   de 2,7 a 2,8 h. El hacha: 4,36 agentes por generación en la ventana, en el tick 219 (mediana; NU, 8,92 en el 163); en
   las ventanas del medio, de 7,5 a 8,6, como NU. Las casitas: NG destruye 1 en toda la tanda; NGB0, ninguna (NU, 18).

**Qué sugiere** (lo decide Fer, decisión 9). Pasó lo previsible: con un golpe, talar pasa el criterio y la cadena se
sostiene, pero no hay aprendizaje del árbol. Talan porque golpean en todos lados, cada vez más, y un golpe alcanza. Quedan
tres caminos:
- **La regla de un golpe queda y talar se cierra así**, como "pasa, sin condicional": NG pasa a ser la referencia del modo
  autónomo, y el README lo dice. Hay dos maneras:
  - **NG con su `pesos=`, sin tocar `config.py`**, como NU con sus switches;
  - **`TREE_HITS_TO_CUT` en 1 en `config.py`:** cambia el puzzle de los dos modos y la corrida por defecto. El modo guiado
    con un golpe no se midió, y hay un test que pide 3 (`test_tree_hits_to_cut_vale_3_y_el_arbol_se_corta_con_el_tercer_golpe`).
- **Que golpeen donde hay un árbol:** el costo de golpear ya se probó con la puerta (0,05, 0,01 y 0; en [el costo
  chico](#costo-chico-comida20)): mueve una perilla entre no golpear y golpear siempre, y ninguno de los tres valores condiciona el
  golpe. Lo que podría darlo es código, sin medir: que golpear lejos de algo cueste y al lado no.
- **Volver a 3 golpes y cerrar talar como no aprendido:** NU sigue de referencia.

**Decidido por Fer (2026-11-27):** la regla de un golpe queda y talar se cierra como "pasa, sin condicional". NG pasa a
ser la referencia vigente del modo autónomo, con NGB0 de línea base, **con su `pesos=` y sin tocar `config.py`**: por
defecto, el umbral sigue en 30 manzanas y `TREE_HITS_TO_CUT` en 3 (el modo guiado con un golpe no se midió). Queda el
cierre del spec: el README con los números de NG (HACHA-07) y las rarezas en mejoras futuras.

<details><summary>SHA-256 de la tanda (corrida · agentes · geometría; se regenera desde 2ab5e15 con los comandos de arriba)</summary>

| Corrida | `corrida_*.csv` | `agentes_*.csv` | `geometria_*.csv` |
|---|---|---|---|
| NG s1 | `88160bf54599c0a38b9b39eeea066415a8f4ca7b9595bd324d3704a52a8484e5` | `171c70459e34e4c79cddbfaa52270fea8160251002dc3f23c948d86602298b05` | `1e70013a52efd72be21662422eedd896941aa6b83d444e987291a81e0081b468` |
| NG s2 | `b24ce26178677e678ef98e5cd886a57031eb5c1ff50782e74a3c82e334e52328` | `f288b393421d6512fd147391f7771ff2d3967e8d3230ad6418b11ad03ea7a926` | `b7aef233776176a53beabf6a4a0e8d95d0b16352d49ea7115f0c28cf0729ba88` |
| NG s3 | `4728d155390c36eebe4c458961d948cf5b59155a109d4553a2d407cd81f1e650` | `64f39d3886ae4206d62e138efec3c2761316afe24ebc2400f45b1614045c690e` | `6d0c2bdb92e89a37c82c4600bdb12f3b2791e757b35399fbbf73a90b04a93d00` |
| NG s4 | `57ade74fcd0dcf2056e33df87062c61d49c3c03531882feec3783b6d4772ccb1` | `beb46ef78151e6d7a1a5a0f6374a510e4b0dc1043fc42421e563644337bad8a1` | `198f08116a0b573bc823c02cd42634be3b05d51af4645dc6de88eecfe2abad25` |
| NG s5 | `fc32b6896e5e860959f075810c90acfcd884302f2398d31b147d22c6dfcd4214` | `82e5a862fb017e21b7c9872841231d97c1480e29e08b346ec668bc877a08a5dd` | `d09d5671ccdc639261af9ac65c7f42789c387ba3ce56ed393557844698e85c66` |
| NGB0 s1 | `318d3e5500d312392e0e1b4957443a3bb0ebf49de557d610dee64aad9f845c04` | `d14c1f7eb4eca8bcd5f59dd466a3a242ab8c6dad792ee93142142b5925b36179` | `aa38d487738f0e85118f346bbb843c9f0f0d7cfedd4d35ebbddc4e79af784533` |
| NGB0 s2 | `a45b5302a910bd5f0bf3b778a3153b835c27b9ef0bd1d95b4a2e0b182ee25853` | `27831ceef040fa3b516b2d07d68c4fc14b137b87f260602884513ab86839dc1b` | `12c5d08a7f42975b2ede5cd120339d9562e2ae27ebe292e7efe0658fc62ba024` |
| NGB0 s3 | `f25fda0a41a7e1b0ae4d81c83b42fdea34afa9364e3273b716fa1100fcb8c2eb` | `bf333e2d0ccea3e7696f6735de02694b4d44fd1c2491fcffb86085a65a73da75` | `8b411038a912d544f48f5e3d50a8c83c621c925f2c0357886a07c64540c657f9` |
| NGB0 s4 | `5fc3e462e7c86efbab07bec63de8329c4edb430d2f310aca47f15bed48399124` | `9c83718228ad8f4e1f4dda43b9576c069108b18d31211463ecba82d3f2be690f` | `26d7dbca7b469d273b7a199b86c84dae88a2dcc4650e927b52ee490a5aa4255c` |
| NGB0 s5 | `39650f02ed38c535defa1de2bd3d6dfd5028d2787e35a61c97ce2b1fce971d42` | `fd14444a0be373c9e57d9622558602e5ea752eda9eb96f4dd087b4974938df91` | `baeddac72194d83d6114fe1e345a78a40c3115281e2a47be242771688042da8e` |

</details>

---

<a id="qa-hacha-arboles"></a>
## QA /qa-spec — El hacha y los árboles (2026-11-28)
**Veredicto:** APROBADO 9/9 (los checkers dieron un FAIL y cuatro PARCIAL: el FAIL lo resolvió Fer en el cierre, dos
PARCIAL se arreglaron antes de aprobar y los otros no se sostienen contra el texto del spec; ver abajo)
**Verificación técnica:** sintaxis ✅ (`compileall` de `main.py`, `config.py` y `src`) · tests 249/249 en 150 s · build
N/A (Python, sin build)
**Método:** cuatro checkers independientes (Explore/haiku, solo lectura) contra el DoD y el QA manual de
`docs/specs/active/HACHA_Y_ARBOLES.md` (hoy en `done/`), sin su bitácora como evidencia: HACHA-01 y 02; HACHA-03 a 06; el
README (HACHA-07); y los switches y las rarezas (los puntos 5 y 7 del DoD). No se corrió ninguna simulación: los checkers
recalcularon con Python de solo lectura desde los CSV de `results/medicion_hacha_20261126/` (NU y NUB0) y
`results/hacha_s3/` (NG y NGB0), y compararon fila por fila los 60 SHA-256 publicados de las dos tandas. Cada
`archivo:línea` de la tabla se imprimió antes de copiarlo (LEC-006). Los IDs `HACHA-QA-01` a `07` son HACHA-01 a 07 del QA
manual; `HACHA-QA-08` y `09`, los puntos del DoD que no tienen ID.

Lo que dieron los checkers, y qué se hizo:
- **HACHA-06, FAIL estricto:** el DoD pide que talar "cumple la decisión 5 [...] o Fer lo cierra como no aprendido", y se
  había cerrado como "pasa, sin condicional", que en la letra no es ninguna de las dos. **Fer lo resolvió en el cierre
  (2026-11-28):** es la segunda rama, talar no aprendido como lo define la decisión 5 (el criterio pasa y la condicional
  no acompaña). La lectura de [un golpe por árbol](#un-golpe) y el README ya lo decían así ("pasa, pero no está
  aprendido").
- **HACHA-07, PARCIAL, arreglado antes de aprobar:** dos frases del README decían más que los datos. "La semilla 4 nunca
  armó la cadena" vale para las 146-150, no para la corrida (un agente abrió la puerta de hierro en 2 generaciones y el
  cofre en 1); y "el sensor al árbol no lo cambió", cuando la ventana de NS subió a 0,84 y talar no pasó (2 de 5). Las dos
  se corrigieron; ningún número cambia. La frase de la semilla 4 en la lectura de [un golpe por árbol](#un-golpe) (el
  punto 5) va con su cifra por ventana y queda como está.
- **HACHA-01, PARCIAL, no cuenta:** el checker pidió una corrida de `main.py` sola con `hacha`, pero `hacha` es un
  argumento de `medir_puerta.py`, que corre el loop de `main.py` y escribe su CSV: "con y sin él" solo puede ser con
  `medir_puerta.py` (LEC-006). Con cortes, n4 y n4h dan el mismo `corrida_*.csv` (`85bac7f4…`).
- **Las rarezas (HACHA-QA-09), PARCIAL:** la línea de `world.py` estaba corrida en uno (899 por 900), corregida. La otra
  objeción, que "30 ticks sin golpes" no es lo que hace el código, lee la frase sin su comienzo ("un corte frena a todos").
- **HACHA-05:** el checker anotó que la decisión 6 pide "por generación" y la lectura da la ventana. "Por generación" es la
  unidad (agentes por generación), no un desglose (LEC-006).

| ID | Criterio | Resultado | Evidencia / Gap |
|----|----------|-----------|-----------------|
| HACHA-QA-01 | La medición solo mide (HACHA-01) | ✅ | El argumento `hacha` (`medir_puerta.py:75-87`, `:160`) envuelve el árbol, el hacha y las casitas solo si se pasa (`:1027-1031`). `tests/test_arboles.py:131-134`: con y sin `hacha`, el mismo `corrida_*.csv` byte a byte; `:137`, las columnas de antes, iguales. Los controles cortos, en `results/hacha_despues/`: n4 y n4h, con cortes, dan `85bac7f4…`; u9 y u9h, `845c5d6b…`; ub9 y ub9h, `cd8e1b0f…` (:7018-7052). El checker dio PARCIAL (arriba) |
| HACHA-QA-02 | `TREE_HITS_TO_CUT` (HACHA-02) | ✅ | `config.py:102`, en 3; lo lee `Tree.should_be_cut` (`world.py:33-36`), que se llama en `:922`. Antes, fijo: en `afcebf3`, `self.hit_count >= 3`. Tests: `test_arboles.py:76-78` (con 3, el tercer golpe) y `:81-84` (con 2 por monkeypatch, el segundo). c9 y b9, el mismo CSV antes y después (`845c5d6b…`, `cd8e1b0f…`). Queda un 3 fijo en `obstacles.py:134`, la rama muerta de `Obstacle.hit`, anotada en mejoras futuras |
| HACHA-QA-03 | La referencia (HACHA-03) | ✅ | Los 30 SHA-256 de NU y NUB0 (:7177-7188) y los 30 de NG y NGB0 (:7594-7605) coinciden con los archivos, fila por fila. Los comandos de NU y NUB0, en :7057-7064 |
| HACHA-QA-04 | La cadena (HACHA-04) | ✅ | En NU, los cinco pasos; el cofre, 4 de 5 (la 3, 0,4) (:7127-7131). En NG, la tanda donde talar pasa, los cinco en 4 de 5 (la 4, de 0 a 0,4) (:7528-7532). Recalculado desde los `corrida_*.csv`: 45,60 · 36,72 · 35,96 · 14,64 · 10,76, iguales |
| HACHA-QA-05 | El hacha (HACHA-05) | ✅ | Se informa en las tres tandas, sin criterio: NU (:7103-7106, :7150-7157), NS (:7289-7291) y NG (:7497-7499, :7551-7572: cuántos la agarran por generación y en qué tick, el embudo y los frenos) |
| HACHA-QA-06 | Talar (HACHA-06) | ✅ | En NG, la referencia vigente: el criterio, 5 de 5 (1,6 · 4,6 · 3,2 · 1,6 · 6,8 contra 0,8 · 0,2 · 1,0 · 0 · 0,6; recalculado) y la condicional al llegar, 0 de 5 (:7525-7527). El criterio, escrito antes de lanzar (:7471-7485; `2ab5e15` es de las 16:00:06 y la tanda arrancó a las 16:00:12). **Talar, no aprendido** como lo define la decisión 5: lo confirmó Fer en el cierre (arriba). El checker dio FAIL estricto, antes de esa respuesta |
| HACHA-QA-07 | Lo que dice el README (HACHA-07) | ✅ | "Lo que aprende el modo autónomo" y el Sistema de Corte: cada número, igual a [un golpe por árbol](#un-golpe) y recalculado desde `results/hacha_s3/` (la tabla; 3,56 y 0,52, de 1,6 a 6,8; el 83% de los ticks con el hacha golpeando, 82,6% recalculado; 16,2 y 11,2; 0,4) y desde la referencia (0,56 de NU). Los valores por defecto y las esperas, iguales al código (`config.py:101-104`; `world.py:836`, `:907`, `:912-918`; `advanced_agent.py:119`, `:683`, `:720`). `medir_puerta.py` acepta cada argumento del comando y `main.py` cada flag del de ventana. La ruta más larga con `results/referencia`, 257. Dos frases, corregidas antes de aprobar (arriba) |
| HACHA-QA-08 | Cada cambio a la simulación, con su switch (DoD) | ✅ | El sensor al árbol: `SENSOR_ARBOL = False` (`config.py:73`), `entradas()` (`:225-228`), `--sensor-arbol` (`main.py:173-176`, `:341`; `experimento.py:379`), `sensor-arbol` (`medir_puerta.py:164`, `:1123`), 9 tests en `test_sensor_arbol.py` (apagado, `:72-73`), su línea base NSB0 (:7250-7253) y la decisión de Fer: apagado (:7369-7371). Un golpe por árbol no tocó la simulación: va en el `pesos=` (`medir_puerta.py:170`), y `config.py` queda en 3 por decisión de Fer (:7587-7590) |
| HACHA-QA-09 | Las rarezas, en mejoras futuras (DoD) | ✅ | Las tres de la decisión 7, y dos más, en `mejoras_futuras.md` ("Aparecido en El hacha y los árboles"), contrastadas con el código: `world.py` no cambió desde `011d387`, el commit que hizo leer `TREE_HITS_TO_CUT`. Revisadas contra NG al cerrar. El checker dio PARCIAL (arriba) |

---

<a id="eco-calibracion"></a>
## La calibración del núcleo nuevo: los chequeos a a g (2026-11-28, ECO-07)

**La pregunta** (sesión 2 de la fase 0 del spec [Un ecosistema que aprenda solo](../specs/active/ECOSISTEMA_SOLO.md)):
antes del aprendiz, ¿el mundo nuevo y su economía son los que supone el diseño? Si no, la prueba chica podría fallar por
el mundo y no por el aprendiz (LEC-025). Si un chequeo no se cumple, la sesión no toca el valor: trae lo medido y una
propuesta, y elige Fer (decisión 24).

**Las condiciones, escritas antes de correr.** Son las de la tabla del spec ("La calibración (fase 0)"); la del e, con la
decisión de Fer del 2026-11-28 (pasó de la corrida sin herencia a la con herencia). Los números viven en
`src/eco/parametros.py` (`chequeo_*`, `banco_objetivo`).

| # | Chequeo | Condición | Con qué se mide |
|---|---------|-----------|-----------------|
| a | El azar no se sostiene | `examen_balance` menor que 0 en los 5 juegos | `ecosistema.py --calibrar`: 64 cerebros al azar puros por juego, sorteados con `Generator(PCG64(S))`, S de 1 a 5 |
| b | Recolectar se sostiene | El recolector: `examen_manzanas` de 12 o más y `examen_balance` mayor que 0 | `--calibrar` |
| c | Talar paga | El talador: `examen_arboles` de 3 o más y `examen_balance` de al menos 1,5 veces el del recolector | `--calibrar` |
| d | Golpear en todos lados no paga | Golpea siempre: `examen_precision` de 0,20 o menos y `examen_balance` menor que el del talador | `--calibrar` |
| e | La evolución puede arrancar | La corrida con herencia, semilla 1, 300.000 ticks: 100 nacimientos o más, sin contar los inmigrantes. La sin herencia se informa, sin condición | `ecosistema.py --semilla 1 --ticks 300000`, con el examen, y lo mismo con `--sin-herencia` |
| f | La velocidad | `ecosistema.py --banco` (el mundo de la semilla 1 con 256 cerebros al azar, sin muertes ni nacimientos, 5.000 ticks, sin la compilación): 300.000 pasos de agente por segundo o más | `--banco`, tres veces seguidas |
| g | La reproducibilidad | Dos corridas de 20.000 ticks con la misma semilla dan los mismos `corrida.csv` y `examen.csv`, byte a byte; con `--sin-examen`, las columnas de la corrida son iguales | `--semilla 1 --ticks 20000` dos veces, y una tercera con `--sin-examen` |

**El examen y los programados, como quedaron en el código** (lo que el spec no fijaba; también en la bitácora del spec):
- **el azar del examen:** la muestra de 64 cerebros sale de `SeedSequence([semilla, tick])`, así un examen no depende de
  los anteriores. Cada lugar del examen (el mapa m y el cerebro k de la muestra) tiene su propio generador,
  `SeedSequence([9001 + m, k])`, que da el lugar y el rumbo de salida y, después, dónde reaparecen las manzanas y
  rebrotan los árboles: el mismo cerebro en el mismo lugar juega siempre el mismo episodio, en cualquier corrida,
  semilla o aprendiz, y los dos brazos de cada comparación se examinan con el mismo azar;
- **"una manzana a un costado", con empate** (la misma muestra en dos rayos): cuenta el rayo más cercano al centro;
- **las proporciones sin casos quedan vacías:** `examen_precision` sin golpes con el hacha (lo dice el spec) y
  `examen_giro` sin ticks a un costado;
- **el talador, mientras golpea,** sigue yendo hacia el árbol (avanza y gira hacia él): un rayo puede ver el tronco a
  12 px con el centro a más de 26 (la celda de 4 px corre el toque), y quieto golpearía el aire para siempre; pegado al
  tronco, el centro está a 20. Fuera de eso, si chocó, gira a la derecha antes de ir hacia un árbol o un hacha, como el
  recolector.

**El turno del agente, sacado del mundo sin cambiarlo** (`mundo.actuar_agente` y `mundo.rebrotar`, que el examen usa
con las mismas reglas): con el código nuevo, `--semilla 1 --ticks 20000 --sin-examen` da el `corrida.csv` de la sesión
1, `be67aaeab653d1b2ac34dd08ffa13282b0402d39d833db25392f20d360bb5308`, igual que con el código de antes en esta máquina.

### Lo que dio

Con el código de la sesión 2, en `results/eco_calibracion/`, `results/eco_e_con/`, `results/eco_e_sin/` y
`results/eco_g1/` a `eco_g3/` (fuera de git). El banco, solo en la máquina; lo demás, con dos corridas a la vez como mucho.

| # | Lo medido | Resultado |
|---|-----------|-----------|
| a | `examen_balance` del azar: −37,10 · −37,69 · −37,17 · −36,55 · −37,33 | ✅ cumple |
| b | El recolector: `examen_manzanas` 11,33 y `examen_balance` +72,23 | ❌ 11,33 < 12 → **Fer: cumple así** (abajo) |
| c | El talador: `examen_arboles` 7,52 y `examen_balance` +278,11 (1,5 × el del recolector: 108,35) | ✅ cumple |
| d | Golpea siempre: `examen_precision` 0,371 (con 30.667 golpes con el hacha) y `examen_balance` +236,18 (el talador, 278,11) | ❌ 0,371 > 0,20 → **Fer: cumple así**, releído (abajo) |
| e | Con herencia: **16.623 nacimientos** (3.309, 6.415 y 6.899 por tramo de 100.000 ticks); 452 inmigrantes, todos en el primer tramo. Sin herencia, informado: 43 (13, 13 y 17), con 20 vivos sostenidos por ~1.200 inmigrantes por tramo | ✅ cumple |
| f | 526.561 · 519.831 · 528.561 pasos de agente por segundo (5.000 ticks en ~2,4 s) | ✅ cumple |
| g | Dos corridas de 20.000 ticks con el examen: `corrida.csv` `e1a7eb56…` y `examen.csv` `22c841ab…` en las dos; con `--sin-examen`, `be67aaea…` (el de la sesión 1) y las 17 columnas de la corrida iguales | ✅ cumple |

Las dos corridas del e, con el examen, dan las 17 columnas de la corrida iguales a las de la sesión 1 (que se corrieron
sin examen): el examen no tocó la corrida en 300.000 ticks. Tardaron 114 s (con herencia, ~200 vivos) y 27 s (sin
herencia, 20 vivos); un examen de 64 cerebros, ~1 s.

**La calibración entera** (`calibracion.csv`, `a446d86b…`; 256 episodios por fila, ~1 s cada una):

| Programado | Manzanas | Giro (costado) | Hacha | Árboles | Precisión (golpes con el hacha) | Balance |
|------------|----------|----------------|-------|---------|----------------------------------|---------|
| azar 1 | 0,21 | 0,138 (265.451) | 0,012 | 0 | 0 (252) | −37,10 |
| azar 2 | 0,27 | 0,139 (256.545) | 0,016 | 0,004 | 0,066 (121) | −37,69 |
| azar 3 | 0,19 | 0,153 (237.701) | 0,016 | 0,002 | 0,015 (196) | −37,17 |
| azar 4 | 0,16 | 0,140 (241.993) | 0,027 | 0 | 0 (808) | −36,55 |
| azar 5 | 0,29 | 0,156 (244.293) | 0,012 | 0 | 0 (247) | −37,33 |
| recolector | 11,33 | 0,885 (101.883) | 0,219 | 0 | — (0) | +72,23 |
| talador | 33,06 | 0,354 (190.932) | 0,691 | 7,52 | 0,9999 (11.610) | +278,11 |
| golpea siempre | 32,23 | 0,331 (191.912) | 0,691 | 7,36 | 0,371 (30.667) | +236,18 |

**b, de dónde sale la diferencia** (diagnóstico sin cambiar nada del spec; scripts descartables). El 12 se había fijado
como margen sobre los 16,5 del seguidor del prototipo de la sesión de diseño (`results/perfil_20261128/seguidor_vision.py`),
que en esta máquina da 16,52 otra vez. Con 12 rayos en 180°, cada rayo está a 7,5° o más del rumbo, más que los 0,1 rad
(5,7°) de giro: **el prototipo ya giraba en pasos discretos de 0,1**, hacia cualquier rayo. En el examen, girar también
hacia los 2 del centro da 10,48 (menos). Con las reglas del mundo nuevo, de a una, en el prototipo (200 episodios):

| El prototipo, con… | Manzanas por 1.000 ticks |
|--------------------|--------------------------|
| nada cambiado | 16,52 ± 0,68 |
| **trabado: gira a la derecha 0,1 por tick** (en vez de 0,6 rad de una vez) | **10,34 ± 0,61** |
| come una por tick | 16,56 ± 0,69 |
| los árboles a 50 px o más | 16,71 ± 0,72 |
| la manzana reaparece a más de 35 px del agente | 17,25 ± 0,69 |
| no gira con los 2 rayos del centro | 17,60 ± 0,68 |
| los rayos desde los 9 px | 16,51 ± 0,68 |
| todo menos lo de los rayos del centro | 10,72 ± 0,58 |
| todo | 12,19 ± 0,65 |

La diferencia es **cómo se destraba**: trabado contra un tronco con una manzana detrás, el recolector gira 0,1, se suelta
un paso, vuelve a apuntar a la manzana y se traba otra vez; el prototipo giraba 0,6 de una vez y se iba. Sin memoria y con
giros de 0,1 por tick, un agente no puede hacer lo del prototipo. El resto (12,2 contra 11,33) es la visión por grilla y
lo que no se replicó. **No es el mundo:** el recolector se sostiene de sobra (+72, unas 50 veces las manzanas del azar).

**d, por qué 0,37.** Golpea siempre es el talador que además golpea en todos los ticks: golpea cada 10 ticks esté donde
esté, así que su precisión es la parte de su tiempo con el hacha que pasa a alcance de un árbol (3 golpes con 10 ticks de
espera son 20 ticks o más por árbol, a 7,4 árboles por 1.000 ticks). Es el mejor caso de golpear en todos lados: busca los
árboles como el talador; uno que los busque peor acierta menos. El 0,20 se había razonado, sin medir (LEC-033). Lo que d
protege es que la condicional del criterio 16 (0,50) separe golpear en todos lados de golpear en el árbol, y la separa:
0,371 < 0,50 < 0,9999. Golpear en todos lados cuesta 42 por 1.000 ticks (236 contra 278), el 15% del balance del talador.

**Decidido por Fer el 2026-11-28 (decisión 24):**
- **b cumple así.** Recolectar se sostiene, y el 12 era un margen sobre un seguidor que se destrababa de otra manera. No
  cambia nada. El techo del examen para comer pasa a ser 11,33, y el mínimo de 6,0 del criterio 15 queda en el 53% del
  recolector (el spec decía el 36% del seguidor). Las otras opciones eran darle al recolector otra forma de destrabarse y
  medir otra vez, o bajar el umbral a 10.
- **d cumple así, releído:** golpea siempre queda debajo de la condicional del criterio 16 (0,50) y gana menos que el
  talador. No cambia nada del mundo ni de los criterios; el margen es 0,13. Las otras opciones eran subir la condicional
  a 0,60 o hacer golpear más caro (de 0,5 a 1,0). Desde la sesión 3, `--calibrar` compara d con `criterio_precision`
  (menor que 0,50) y da "d cumple", con el mismo `calibracion.csv`.

**Dos frases del spec que no se sostienen** (razonadas, sin medir; corregidas en el spec con el número, sin cambiar
reglas):
- "El azar da cerca de 1/3" de giro hacia la manzana: da de 0,13 a 0,16. Muchos cerebros al azar no giran, o se quedan
  quietos con una manzana al costado (por eso el azar suma tantos ticks a un costado). El criterio pide 0,50 y más que la
  línea base: no cambia.
- "Con 100 de energía, el azar no muere antes de terminar": en el examen del tick 0 muere la mitad (128 de 256 episodios).
  El que avanza, gira y golpea siempre gasta 0,095 por tick sin comer y dura ~1.050 ticks. Lo dice el examen tal cual: el
  resto del episodio cuenta como nada.

**Un adelanto, sin criterio** (la corrida del e con herencia, semilla 1: una sola semilla y 300.000 de los 3.000.000 de
ticks; no es la lectura):

| Tick | Vivos | Manzanas | Giro | Hacha | Árboles | Precisión (golpes con el hacha) | Balance |
|------|-------|----------|------|-------|---------|----------------------------------|---------|
| 0 | 100 | 0,22 | 0,143 | 0,012 | 0 | 0 (136) | −38,06 |
| 100.000 | 169 | 8,86 | 0,511 | 0,422 | 0,21 | 0,073 (9.133) | +28,17 |
| 200.000 | 197 | 5,56 | 0,600 | 0,305 | 0,03 | 0,171 (683) | +7,38 |
| 300.000 | 207 | 6,84 | 0,591 | 0,309 | 0,06 | 0,389 (311) | +19,19 |

En los primeros 100.000 ticks ya comen 40 veces lo del azar y giran hacia la manzana más de la mitad de las veces; la sin
herencia queda en el azar (0,15 a 0,50 manzanas, giro de 0,11 a 0,19). Talar, todavía no. `mediciones/analizar_eco.py`,
con este par (`--tanda results/eco_e_con --base results/eco_e_sin --semillas 1`), da 7,08 contra 0,29 manzanas y giro
0,562 contra 0,136 (comer: las dos condiciones, en 1 de 1), y talar 0,10 contra 0, con precisión 0,089: lo mismo que los
resúmenes de `corrida.csv`, recalculado a mano. Con 5 semillas lo leyó en una mini tanda de 20.000 ticks
(`results/eco_pt/`): los dos brazos en el azar, ninguna condición, y el aviso de que no es la lectura.

<details>
<summary>SHA-256 de los CSV</summary>

| Corrida | `corrida.csv` | `examen.csv` |
|---------|---------------|--------------|
| e, con herencia | `e93d783a8c5f4094e05be218765439968e06afa7ae2f62d5d122a9617a4e91ab` | `7853a2fbe7984706f873f59ad5527ed1c8dd66bfd5be71433982e9c47d2073f9` |
| e, sin herencia | `901f9c77f3467f36c5b2f6672017941ca93ff97ba3144b0ab8fff6e679b81330` | `cf0450502788f8ca212bc4b304a07cb5540a0a44d6632c691cca798560df26ea` |
| g, las dos con el examen | `e1a7eb56412babf6c45d40aac56897f3b7e0939316519b77e4bbfb59de973a91` | `22c841ab8755b7552183c5fe887ea052cad0909c4b89f903a3de715d33d5c491` |
| g, sin el examen | `be67aaeab653d1b2ac34dd08ffa13282b0402d39d833db25392f20d360bb5308` | `967a5fcdfc80e8f75bfc7f6c5e441822e6940f1476ff688f97db7e91435462a2` |
| la calibración | `calibracion.csv`: `a446d86b9bc05d2ce2aee70fc1c49063440a1e6b0a563b4f92485715d9e090ee` | — |

</details>

<a id="eco-visor"></a>
## El visor del núcleo nuevo (2026-11-28, ECO-08)

**La pregunta** (sesión 3, la fase 1 del spec [Un ecosistema que aprenda solo](../specs/active/ECOSISTEMA_SOLO.md)):
¿el visor abre una foto, la sigue, muestra el panel y los rayos del agente elegido, sin tocar la corrida? Cada cosa, con
su `print` en el log (LEC-004).

**Cómo se verificó.** Sin ventana (`SDL_VIDEODRIVER=dummy`), con un script descartable que maneja la clase `Visor` como
lo hace la ventana: 30 cuadros por segundo con el reloj de verdad, ×4, un clic después de cada salto y una captura por
foto. Miró `results/eco_s1_evolucion/` mientras `python ecosistema.py --semilla 1 --ticks 300000` andaba, con la línea
base de la misma semilla (`--sin-herencia`) ya corrida al lado. Las capturas se miraron: el mapa con los sprites de v1,
el panel con las dos curvas y los rayos del elegido, cada uno del color de lo que toca.

| Qué | Lo que dejó el log | Resultado |
|-----|--------------------|-----------|
| Abre la carpeta | `📸 Foto del tick 0 (results/eco_s1_evolucion\foto_ultima.npz): 100 vivos; la corrida, semilla 1, con herencia; 1 exámenes en su corrida.csv y 1 en la línea base` | ✅ |
| La sigue | `🔄 La foto de la carpeta cambió: salto a la nueva` y `📸 Foto del tick 100.000`, `200.000` y `300.000`, a los 6, 2 y 6 s de que la corrida las escribiera | ✅ |
| El panel | En el último salto, `4 exámenes en su corrida.csv y 4 en la línea base`: las dos curvas, en la captura | ✅ |
| Un clic | `🔎 Agente 84: energía 38,1, edad 145, con hacha. Sus rayos, de izquierda a derecha: nada, nada, árbol a 135, nada, nada, hacha a 138, agente a 138, agente a 123, nada, nada, nada, nada` | ✅ |
| Las teclas | `⏩ Velocidad ×4 (120 ticks por segundo)`; espacio, + y −, y ESC, en `test_las_teclas` | ✅ |
| A velocidad de ojo | 3.854 cuadros en 130 s: 29,7 por segundo | ✅ |
| No toca la corrida | La corrida seguida da los SHA-256 del chequeo e con herencia (`e93d783a…` y `7853a2fb…`), y la línea base, los de la sin herencia (`901f9c77…` y `cf045050…`) | ✅ |

**El hueco que apareció** (LEC-036). La foto se escribía en un temporal y se renombraba, para que el visor nunca leyera
una a medias. Eso protege al que lee, no al que escribe: en Windows, `os.replace` no puede pisar un archivo que otro
proceso tiene abierto. Si el visor estaba leyendo la foto justo cuando la corrida la reemplazaba, se caía la corrida.
Medido: con la foto abierta y un solo intento, `PermissionError`. Ahora el visor lee la foto entera a memoria y la cierra
enseguida (`leer_foto`), y la corrida reintenta el reemplazo hasta 20 veces, cada 0,1 s (`guardar_foto`). Lo prueban
`test_leer_foto_no_deja_la_foto_abierta` y `test_guardar_foto_espera_si_alguien_la_tiene_abierta`, con el archivo
abierto de verdad.

**El control** del código nuevo (`Mundo.desde_foto`, `leer_foto`, el reintento y los números del visor en
`ParametrosEco`): `--semilla 1 --ticks 20000 --sin-examen` da `be67aaea…`, el de la sesión 1.

---

<a id="eco-evolucion"></a>
## La evolución en el núcleo nuevo: la tanda de 10 contra su línea base (2026-11-28, ECO-09 y ECO-10)

**La pregunta** (la fase 2 del spec [Un ecosistema que aprenda solo](../specs/active/ECOSISTEMA_SOLO.md), la prueba
chica): ¿aprenden a comer y a talar por evolución, contra el mismo ecosistema sin herencia? Cualquier rama es un
resultado válido (LEC-034). Si una no es "aprendido", el diagnóstico de dónde se traba va en la sesión siguiente, sin
cambiar la simulación, y después se hace PPO igual (decisión 23).

**El criterio, escrito antes de lanzar la tanda.** Es el de "Los criterios" del spec (decisiones 15 y 16); los números
viven en `src/eco/parametros.py` (`criterio_*`). Se lee en los exámenes de los ticks 2.800.000, 2.900.000 y 3.000.000,
juntos: por semilla, hasta 768 episodios de cada corrida (3 × 64 cerebros × 4 mapas; la línea base, con ~20 vivos,
examina los que haya). Cada comparación es contra la línea base de la misma semilla, y las dos condiciones de cada
criterio se cuentan por separado: no tienen que cumplirse en las mismas semillas. "4 de 5" sale por azar el 19% de las
veces, y los mínimos son la protección (LEC-018).

**Comer aprendido** (decisión 15):
1. en 4 de 5 semillas, `examen_manzanas` es al menos el doble que el de la línea base (`criterio_manzanas_veces`, 2,0) y
   al menos 6,0 por 1.000 ticks (`criterio_manzanas_min`: el 53% del recolector, que dio 11,33; el azar da de 0,16 a
   0,29);
2. la medida independiente, en 4 de 5 semillas: `examen_giro` es al menos 0,50 (`criterio_giro`) y mayor que el de la
   línea base (el azar da de 0,13 a 0,16). Una semilla cuenta si cada una de sus dos corridas tiene al menos 500 ticks con
   una manzana a un costado en esos 3 exámenes (`criterio_costado_min`; LEC-024 y LEC-032); si no, no cumple.

| Resultado | Rama |
|---|---|
| 1 y 2 | **Comer aprendido.** |
| 1 sin 2 | No aprendido: come más sin ir a buscar la comida (lo que pasó en v1). |
| 2 sin 1 | No aprendido: gira hacia la comida, pero no come lo pedido. |
| Ni 1 ni 2 | No aprendido. |

**Talar aprendido** (decisión 16):
1. en 4 de 5 semillas, `examen_arboles` es mayor que el de la línea base y al menos 1,0 por 1.000 ticks
   (`criterio_arboles_min`; el talador da 7,52);
2. la condicional, en 4 de 5 semillas: `examen_precision` es al menos 0,50 (`criterio_precision`), con al menos 30 golpes
   con el hacha en esos 3 exámenes de la corrida que aprende (`criterio_golpes_hacha_min`; si no, no cumple). Contra un
   número fijo y no contra la línea base, que casi no tiene el hacha (LEC-024). Golpea siempre da 0,371; el talador,
   0,9999.

| Resultado | Rama |
|---|---|
| 1 y 2 | **Talar aprendido.** |
| 1 sin 2 | No aprendido: tala golpeando en todos lados (lo de v1, LEC-034). |
| 2 sin 1 | No aprendido: golpea bien, pero tala poco. |
| Ni 1 ni 2 | No aprendido. |

**Se informa, sin criterio:** la población, los nacimientos, los inmigrantes y las muertes por causa, la energía, los
árboles cortados en la corrida, `examen_hacha` y el tick en que agarran el hacha, `examen_balance` y la curva de los 31
exámenes por semilla.

**La tanda.** Desde `main` en `3584bf2` (el commit de la sesión 3), sin tocar `src/eco/` mientras anda: 10 corridas a la
vez (no más, LEC-017) de 3.000.000 de ticks, las semillas 1 a 5 con herencia y sin herencia.

| Qué | Cómo |
|---|---|
| El script | `results/eco_tanda_f2/tanda.sh` (fuera de git), lanzado con `bash results/eco_tanda_f2/tanda.sh` en segundo plano |
| Cada corrida | `.venv/Scripts/python.exe -u ecosistema.py --semilla S` y lo mismo con `--sin-herencia`, S de 1 a 5, sin `--salida` |
| Las carpetas | `results/eco_s<S>_evolucion/` y `results/eco_s<S>_evolucion_sin_herencia/`. Las de la semilla 1 pisan el par del chequeo e corrido otra vez en la sesión 3, que dio los SHA-256 de `eco_e_con/` y `eco_e_sin/` (#eco-calibracion) |
| La salida de cada una | `results/eco_tanda_f2/<carpeta>.out` |
| El fin | `results/eco_tanda_f2/fin.txt`: cuántos `log.txt` dicen `Fin: 3000000 ticks` (el `wait` da 0 aunque una se caiga, LEC-017) |
| La lectura | `python mediciones/analizar_eco.py`: las semillas 1 a 5, cada `eco_s<S>_evolucion` contra su `eco_s<S>_evolucion_sin_herencia` |

### Lo que dio

La tanda anduvo de las 21:22:55 a las 21:56:51: **34 min** (el spec estimaba de 1 h 30 a 2 h). `fin.txt`: 10 de 10, cada
`corrida.csv` con sus 31 filas. Las corridas con herencia tardaron de 1.363 a 2.035 s; las sin herencia, ~450 s. Los
primeros 300.000 ticks de la semilla 1 con herencia dan, byte a byte, las filas del chequeo e (`eco_e_con/`: las 4 de
`corrida.csv` y los 1.024 episodios de `examen.csv`).

**La lectura** (`analizar_eco.py`, los exámenes de 2.800.000, 2.900.000 y 3.000.000; la línea base examina 20 cerebros, no
64: 240 episodios contra 768). Todas las corridas pasan los 500 ticks con una manzana a un costado.

| S | Manzanas: tanda / base | Giro (costado): tanda / base | Árboles: tanda / base | Precisión (golpes con el hacha) | Comer 1 | Comer 2 | Talar 1 | Talar 2 |
|---|---|---|---|---|---|---|---|---|
| 1 | 2,75 / 0,27 | 0,491 (441.582) / 0,162 (231.920) | 0,14 / 0,00 | 0,593 (1.216) | no | no | no | sí |
| 2 | 6,55 / 0,30 | 0,626 (422.887) / 0,103 (217.292) | 0,04 / 0,00 | 0,519 (570) | sí | sí | no | sí |
| 3 | 2,90 / 0,28 | 0,548 (539.824) / 0,117 (215.617) | 0,35 / 0,00 | 0,661 (2.494) | no | sí | no | sí |
| 4 | 1,79 / 0,29 | 0,424 (536.633) / 0,146 (238.639) | 0,12 / 0,00 | 0,279 (2.236) | no | no | no | no |
| 5 | 2,40 / 0,25 | 0,602 (599.117) / 0,114 (258.280) | 0,12 / 0,00 | 0,163 (3.980) | no | sí | no | no |

- **Comer: la condición 1 en 1 de 5 y la 2 en 3 de 5 → ni 1 ni 2 → No aprendido** (ECO-09). Comen de 6 a 22 veces lo
  de la línea base, pero solo la semilla 2 llega al mínimo de 6,0. Giran hacia la manzana de 0,42 a 0,63 (la línea base,
  de 0,10 a 0,16): tres semillas pasan el 0,50.
- **Talar: la condición 1 en 0 de 5 y la 2 en 3 de 5 → ni 1 ni 2 → No aprendido** (ECO-10). Ninguna semilla llega a un
  árbol por 1.000 ticks (de 0,04 a 0,35; el talador, 7,52), aunque la línea base no tala nada. Las semillas 1 a 3
  aciertan más de la mitad de los golpes con el hacha.

**Se informa, sin criterio** (las cuentas, de la corrida entera; `examen_hacha`, `examen_balance` y las muertes en el
examen, de sus 3 últimos exámenes):

| S | Brazo | Vivos al final | Nacimientos | Inmigrantes | Muertes: hambre / vejez | Energía al final | Árboles cortados | Con el hacha al final | `examen_hacha` | `examen_balance` | En el examen, mueren |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | con herencia | 204 | 220.372 | 452 | 8.658 / 212.062 | 80,7 | 304.861 | 65 | 0,125 | −22,20 | 215 de 768 (28%) |
| 1 | sin herencia | 20 | 456 | 36.440 | 33.549 / 3.427 | 26,3 | 69 | 2 | 0,008 | −37,88 | 115 de 240 (48%) |
| 2 | con herencia | 212 | 139.923 | 7.198 | 8.930 / 138.079 | 83,0 | 51.655 | 80 | 0,079 | +17,69 | 89 de 768 (12%) |
| 2 | sin herencia | 20 | 472 | 36.699 | 33.882 / 3.369 | 29,4 | 125 | 0 | 0,004 | −36,24 | 114 de 240 (48%) |
| 3 | con herencia | 235 | 210.871 | 2.464 | 6.651 / 206.549 | 85,5 | 295.974 | 157 | 0,073 | −21,97 | 534 de 768 (70%) |
| 3 | sin herencia | 20 | 457 | 36.410 | 33.496 / 3.451 | 40,3 | 69 | 0 | 0,000 | −36,94 | 113 de 240 (47%) |
| 4 | con herencia | 236 | 114.697 | 17.976 | 19.333 / 113.204 | 83,6 | 160.987 | 134 | 0,092 | −27,86 | 386 de 768 (50%) |
| 4 | sin herencia | 20 | 530 | 36.557 | 33.772 / 3.395 | 22,3 | 144 | 0 | 0,004 | −33,40 | 93 de 240 (39%) |
| 5 | con herencia | 226 | 189.575 | 3.769 | 7.909 / 185.309 | 83,6 | 224.035 | 96 | 0,117 | −18,37 | 241 de 768 (31%) |
| 5 | sin herencia | 20 | 457 | 36.660 | 33.767 / 3.430 | 34,1 | 115 | 0 | 0,013 | −35,09 | 100 de 240 (42%) |

> Corregido en la sesión 5 ([#eco-diagnostico](#eco-diagnostico)): la última columna contó como muertos los episodios
> con `ticks_vivo` menor que 2.000, y en la semilla 3 sin herencia uno murió justo en el tick 2.000. Contando la energía
> final de 0 o menos, son **114 de 240 (48%)**; las otras nueve celdas no cambian.

**La curva de los 31 exámenes, con herencia** (`examen_manzanas` / `examen_giro` / `examen_arboles` · los vivos en la
corrida en ese tick). La línea base queda en el azar en los 30 exámenes después del 0, en las 5 semillas: manzanas de
0,15 a 0,74, giro de 0,04 a 0,26 y árboles de 0 a 0,04, con 20 vivos.

<details>
<summary>La curva, examen por examen</summary>

| Tick | S1 | S2 | S3 | S4 | S5 |
|---|---|---|---|---|---|
| 0 | 0,22 / 0,143 / 0,00 · 100 | 0,19 / 0,150 / 0,00 · 100 | 0,34 / 0,128 / 0,00 · 100 | 0,21 / 0,133 / 0,00 · 100 | 0,27 / 0,145 / 0,00 · 100 |
| 100.000 | 8,86 / 0,511 / 0,21 · 169 | 0,24 / 0,197 / 0,00 · 20 | 0,42 / 0,129 / 0,00 · 20 | 0,34 / 0,166 / 0,00 · 20 | 0,34 / 0,115 / 0,00 · 20 |
| 200.000 | 5,56 / 0,600 / 0,03 · 197 | 0,16 / 0,171 / 0,00 · 20 | 0,62 / 0,194 / 0,00 · 20 | 0,20 / 0,157 / 0,00 · 20 | 0,26 / 0,162 / 0,00 · 20 |
| 300.000 | 6,84 / 0,591 / 0,06 · 207 | 0,17 / 0,187 / 0,00 · 20 | 2,87 / 0,146 / 0,08 · 197 | 0,25 / 0,108 / 0,00 · 20 | 0,45 / 0,124 / 0,00 · 20 |
| 400.000 | 8,19 / 0,525 / 0,11 · 197 | 0,26 / 0,182 / 0,00 · 20 | 2,32 / 0,466 / 0,11 · 217 | 0,23 / 0,162 / 0,00 · 20 | 4,09 / 0,278 / 0,00 · 158 |
| 500.000 | 4,34 / 0,566 / 0,12 · 204 | 0,28 / 0,258 / 0,00 · 20 | 2,20 / 0,484 / 0,07 · 221 | 0,17 / 0,112 / 0,00 · 20 | 7,61 / 0,530 / 0,00 · 154 |
| 600.000 | 4,06 / 0,562 / 0,31 · 216 | 4,11 / 0,314 / 0,05 · 169 | 1,40 / 0,455 / 0,04 · 218 | 0,27 / 0,144 / 0,00 · 20 | 11,82 / 0,479 / 0,00 · 160 |
| 700.000 | 3,07 / 0,490 / 0,26 · 226 | 7,22 / 0,455 / 0,03 · 190 | 2,28 / 0,568 / 0,06 · 222 | 0,29 / 0,142 / 0,00 · 20 | 12,78 / 0,533 / 0,00 · 163 |
| 800.000 | 4,34 / 0,415 / 0,38 · 210 | 12,75 / 0,557 / 0,00 · 168 | 3,10 / 0,511 / 0,08 · 227 | 0,28 / 0,116 / 0,00 · 20 | 13,43 / 0,579 / 0,09 · 212 |
| 900.000 | 3,38 / 0,316 / 0,20 · 231 | 13,22 / 0,579 / 0,00 · 159 | 1,92 / 0,573 / 0,17 · 232 | 0,21 / 0,147 / 0,00 · 20 | 8,73 / 0,587 / 0,14 · 202 |
| 1.000.000 | 3,61 / 0,387 / 0,30 · 223 | 12,54 / 0,624 / 0,00 · 162 | 2,77 / 0,618 / 0,15 · 221 | 0,23 / 0,111 / 0,00 · 20 | 6,09 / 0,499 / 0,13 · 210 |
| 1.100.000 | 3,36 / 0,433 / 0,28 · 222 | 9,80 / 0,672 / 0,00 · 154 | 4,87 / 0,623 / 0,22 · 206 | 0,17 / 0,177 / 0,00 · 20 | 3,19 / 0,368 / 0,04 · 208 |
| 1.200.000 | 4,88 / 0,393 / 0,50 · 223 | 9,60 / 0,625 / 0,00 · 164 | 3,25 / 0,624 / 0,06 · 229 | 0,21 / 0,151 / 0,00 · 20 | 2,59 / 0,428 / 0,11 · 224 |
| 1.300.000 | 6,91 / 0,370 / 0,88 · 226 | 12,47 / 0,647 / 0,00 · 150 | 1,65 / 0,637 / 0,06 · 232 | 0,25 / 0,129 / 0,00 · 20 | 2,34 / 0,486 / 0,10 · 215 |
| 1.400.000 | 4,68 / 0,392 / 0,55 · 236 | 10,75 / 0,619 / 0,00 · 165 | 1,57 / 0,551 / 0,11 · 228 | 0,26 / 0,140 / 0,00 · 20 | 2,32 / 0,416 / 0,07 · 225 |
| 1.500.000 | 6,05 / 0,403 / 0,62 · 213 | 12,51 / 0,653 / 0,00 · 162 | 2,12 / 0,551 / 0,22 · 231 | 4,16 / 0,317 / 0,06 · 171 | 3,24 / 0,391 / 0,08 · 217 |
| 1.600.000 | 6,55 / 0,396 / 0,66 · 229 | 9,88 / 0,730 / 0,00 · 165 | 1,80 / 0,550 / 0,12 · 230 | 4,59 / 0,402 / 0,43 · 227 | 5,23 / 0,520 / 0,20 · 220 |
| 1.700.000 | 5,91 / 0,399 / 0,57 · 234 | 10,66 / 0,630 / 0,00 · 165 | 3,28 / 0,601 / 0,21 · 233 | 3,09 / 0,555 / 0,21 · 225 | 4,08 / 0,428 / 0,12 · 224 |
| 1.800.000 | 5,77 / 0,402 / 0,52 · 227 | 8,99 / 0,616 / 0,00 · 155 | 2,65 / 0,589 / 0,21 · 234 | 3,67 / 0,526 / 0,25 · 214 | 2,36 / 0,467 / 0,08 · 207 |
| 1.900.000 | 8,42 / 0,446 / 0,47 · 210 | 8,02 / 0,555 / 0,00 · 162 | 3,49 / 0,531 / 0,43 · 230 | 2,04 / 0,521 / 0,17 · 225 | 2,04 / 0,326 / 0,08 · 223 |
| 2.000.000 | 5,35 / 0,454 / 0,34 · 224 | 8,49 / 0,587 / 0,00 · 162 | 4,08 / 0,546 / 0,17 · 215 | 3,34 / 0,534 / 0,22 · 221 | 4,30 / 0,389 / 0,15 · 215 |
| 2.100.000 | 3,98 / 0,399 / 0,33 · 220 | 13,50 / 0,650 / 0,00 · 162 | 2,32 / 0,566 / 0,09 · 235 | 1,77 / 0,549 / 0,10 · 226 | 2,65 / 0,345 / 0,09 · 218 |
| 2.200.000 | 4,09 / 0,330 / 0,29 · 235 | 14,24 / 0,657 / 0,00 · 168 | 2,55 / 0,562 / 0,29 · 233 | 0,92 / 0,525 / 0,02 · 227 | 4,12 / 0,410 / 0,09 · 220 |
| 2.300.000 | 3,26 / 0,239 / 0,16 · 225 | 12,50 / 0,704 / 0,00 · 165 | 3,03 / 0,482 / 0,34 · 214 | 1,96 / 0,476 / 0,17 · 227 | 3,70 / 0,530 / 0,25 · 227 |
| 2.400.000 | 2,89 / 0,379 / 0,11 · 214 | 14,35 / 0,679 / 0,00 · 159 | 3,11 / 0,528 / 0,41 · 238 | 2,95 / 0,464 / 0,15 · 228 | 2,51 / 0,529 / 0,13 · 223 |
| 2.500.000 | 2,95 / 0,570 / 0,13 · 231 | 14,06 / 0,657 / 0,02 · 178 | 4,05 / 0,521 / 0,56 · 221 | 1,12 / 0,448 / 0,04 · 226 | 2,09 / 0,589 / 0,08 · 220 |
| 2.600.000 | 2,67 / 0,516 / 0,14 · 217 | 5,32 / 0,644 / 0,07 · 219 | 3,13 / 0,474 / 0,40 · 235 | 1,48 / 0,505 / 0,09 · 231 | 3,71 / 0,571 / 0,21 · 227 |
| 2.700.000 | 2,91 / 0,492 / 0,20 · 219 | 6,99 / 0,686 / 0,03 · 214 | 2,64 / 0,531 / 0,31 · 233 | 1,55 / 0,498 / 0,13 · 235 | 3,28 / 0,586 / 0,17 · 223 |
| 2.800.000 | 2,19 / 0,483 / 0,10 · 231 | 6,10 / 0,704 / 0,05 · 208 | 3,19 / 0,556 / 0,40 · 226 | 2,07 / 0,392 / 0,16 · 228 | 3,08 / 0,626 / 0,13 · 222 |
| 2.900.000 | 3,00 / 0,471 / 0,16 · 213 | 7,69 / 0,664 / 0,04 · 205 | 3,54 / 0,543 / 0,43 · 229 | 1,78 / 0,396 / 0,13 · 225 | 2,12 / 0,568 / 0,10 · 240 |
| 3.000.000 | 3,04 / 0,523 / 0,15 · 204 | 5,85 / 0,518 / 0,04 · 212 | 1,96 / 0,545 / 0,20 · 235 | 1,51 / 0,484 / 0,09 · 236 | 2,00 / 0,611 / 0,14 · 226 |

</details>

**Lo que se vio, sin criterio** (no es el diagnóstico; lo hace la sesión siguiente, decisión 23):
- **El despegue llega en cualquier momento.** Con herencia, la población sale de los 20 vivos (los inmigrantes, como
  en la línea base) antes del tick 100.000 en la semilla 1, entre 200.000 y 300.000 en la 3, entre 300.000 y 400.000 en
  la 5, entre 500.000 y 600.000 en la 2 y entre 1.400.000 y 1.500.000 en la 4. Después se queda en ~150 a 240 vivos.
- **En la corrida les va bien.** Al final viven de 204 a 236, con energía de 81 a 86, y mueren casi todos de vejez (en
  la semilla 1, 212.062 de vejez contra 8.658 de hambre). Las semillas 1, 3 y 4, desde el tramo siguiente al despegue,
  y la 5 desde el tramo que termina en 900.000 (en los de 400.000 a 700.000, de 49 a 844, y en el de 800.000, 3.653),
  cortan de 7.500 a 11.600 árboles cada
  100.000 ticks; la 2 cortó 7.188 en el tramo que termina en 700.000,
  casi nada hasta el 2.500.000 (de 4 a 1.355 por tramo) y de 6.400 a 8.900 desde el 2.600.000. En los 3 últimos
  exámenes quedan de 3 a 16 árboles en pie de 40 y de 22 a 43 manzanas en el mapa. La línea base vive de los
  inmigrantes (~36.500 por corrida) y muere de hambre.
- **En el examen, no.** Ahí está cada uno solo, con 40 árboles en pie y 70 manzanas, un mundo que la corrida ya no
  tiene. Comen de 1,8 a 6,6 por 1.000 ticks, pierden energía en 4 de 5 semillas (de −18 a −28; la 2, +17,7) y se mueren
  en el 12 al 70% de los episodios, aunque arrancan con 100. Agarran el hacha en el 7 al 13% de los episodios; al final
  de la corrida la tienen de un tercio a dos tercios de los vivos (de 65 de 204 a 157 de 235).
- **El examen de comer sube y después baja, cuando la corrida empieza a talar en masa.** La semilla 2 llegó a 14,35
  manzanas en el examen del 2.400.000, más que el recolector (11,33), y la 5 a 13,43 en el del 800.000. Las dos caen
  cuando la población empieza a cortar: la 2, a entre 5,3 y 7,7 en los 5 últimos exámenes (1.207 árboles cortados en el
  tramo que termina en 2.500.000 y 6.417 en el siguiente); la 5, a entre 2,0 y 5,2 desde el examen del 1.100.000 (3.653
  en el tramo que termina en 800.000 y 9.613 en el siguiente). La 1 tala desde el comienzo y comió 8,86 en el examen
  del 100.000; en los 3 últimos, de 2,2 a 3,0.
- **Una hipótesis para el diagnóstico, no una conclusión:** lo que evoluciona es vivir en el mundo talado y lleno de la
  corrida, y el examen los pone en el mundo del comienzo, solos. Con los golpes de cualquiera sumando para talar, un
  agente puede comer lo que sueltan los árboles que cortan otros, y eso solo no se puede. Que el examen fuera solo era a
  propósito (LEC-022). El diagnóstico tiene que medir qué deja afuera, sin cambiar la simulación.

<details>
<summary>SHA-256 de los CSV</summary>

| Corrida | `corrida.csv` | `examen.csv` |
|---|---|---|
| `eco_s1_evolucion` | `5378416cd66d5c2db21f7bfc0c1f35af18cfadca5a218de9ed14b8f104c0fa15` | `d62b8b72624b793fbedfe6c13107c13d1df5d42999390345490de21b4cced0b6` |
| `eco_s1_evolucion_sin_herencia` | `9390aced0772a3e1f9d401315c532a44c7d06a5825e614ff64842dddf855bfa7` | `6a8987fdf5588579a02fa15138e30a1f324c7c12fae74adc1cf839bdbeccb61c` |
| `eco_s2_evolucion` | `fd3df781ab59ad45c3b75547610362db7c32d8b12bad0a2e7838b02f020c61f3` | `cbd1d83c9d0622d997d75c95849cc000df73ca189a1a72b054a42203d4f5d550` |
| `eco_s2_evolucion_sin_herencia` | `4313f22387809a992e73d7868fdb30ce9c0b98b91e742c034c3016c732cbc938` | `b8d6eb73e9670797e27944d55352024a5f4125a373dfff0675eb14ac580b1f85` |
| `eco_s3_evolucion` | `ee580a44fe9731d49d643f78e5c02b590dfc8b6f1aba76ae14bd6d5379ceb883` | `d18e56ce107433f137bf5c490130bd99ec8a6a70320ae9544706c5bd85a0b65f` |
| `eco_s3_evolucion_sin_herencia` | `a82a03bc487ac88be72a3cafcd255a16c9a521c35d9e2af92b77eab8188f021c` | `2994eeeaad462496b11ba2bb2b127ce17988d26ff257aa8ab8fc9ca5f6602025` |
| `eco_s4_evolucion` | `ab8e3e01315809d88a20409bc4bdaf0d3840a82c8de763803ec4d8ab714fa01b` | `b52ecd9befe0f0b6fdf4c32a7e6b0b3d439e7f1d81ee18409a28856b91cfbc82` |
| `eco_s4_evolucion_sin_herencia` | `b572f0ac68827bb8dc5b8f28f7af823d214fde7c17d0ca6783a1ea041937401a` | `5b8616928c8fc633f35a2400fb22d307de46e5d82e78150410a596513c2e7cb4` |
| `eco_s5_evolucion` | `2fa8ba9b151330ec6a6a666e221279b16fd835d55c9197411e53b5077ac1b302` | `e5bf183ef2745b2baf065c353e4ccd1477e8f3fc3c3e778e5dc722674503dd34` |
| `eco_s5_evolucion_sin_herencia` | `ffffab6c97e6e029e8d6f4332e9b47a93de8b2c5440f75125c22103985db5d02` | `8efa75f87db33704fc677565ef781104c7df108b4b553dca17310f72fa832ca6` |

</details>

<a id="eco-diagnostico"></a>
## El diagnóstico de la evolución: de qué viven en la corrida y qué mide el examen (2026-11-28, decisión 23)

**Por qué** (la fase 2 del spec [Un ecosistema que aprenda solo](../specs/active/ECOSISTEMA_SOLO.md), sesión 5): la
tanda dio comer y talar "No aprendido" ([#eco-evolucion](#eco-evolucion)). Antes de PPO, un diagnóstico de dónde se
traba, que lee los CSV y las fotos de la tanda sin cambiar la simulación (decisión 23). La hipótesis de la sesión 4: lo
que evoluciona es vivir en el mundo talado y lleno de la corrida, y el examen los pone solos en el mundo del comienzo.

**Las fotos.** Las `foto_3000000.npz` de las 5 corridas con herencia y, para la pregunta c, la `foto_2500000.npz` de la
semilla 2. Lo que tenía cada una, de su `corrida.csv`:

| Foto | Vivos | Árboles en pie (de 40) | Manzanas en el mapa | Con el hacha | Árboles cortados en el tramo que termina ahí |
|---|---|---|---|---|---|
| S1, 3.000.000 | 204 | 11 | 29 | 65 | 10.551 |
| S2, 2.500.000 | 178 | 36 | 30 | 55 | 1.207 |
| S2, 3.000.000 | 212 | 7 | 30 | 80 | 8.926 |
| S3, 3.000.000 | 235 | 3 | 24 | 157 | 11.497 |
| S4, 3.000.000 | 236 | 7 | 28 | 134 | 11.117 |
| S5, 3.000.000 | 226 | 7 | 31 | 96 | 10.465 |

### Las preguntas, escritas antes de medir

**a. ¿De qué viven en la corrida los cerebros del final?** Desde cada foto, `Mundo.desde_foto(foto, S)`, con la semilla S
de la corrida como azar del diagnóstico (como el visor), 20.000 ticks con la herencia de la corrida. Por agente (con un
número propio, aunque su lugar en los arreglos lo tome otro que nace): los ticks que vivió; las manzanas que comió,
según de dónde vienen:
- las que aparecieron solas;
- las que soltó un árbol al que él le dio algún golpe ("de un árbol propio");
- las que soltó un árbol al que no le pegó ("de un árbol ajeno");
- las de un árbol que tenía golpes de antes de la foto y al que él no le pegó después ("dudosas": la foto no dice de
  quién eran esos golpes);
- y, aparte, las que ya estaban en la foto: `desde_foto` deja `man_suelta` en False, porque la foto no lo guarda.

Y los golpes, con el hacha y sin ella; los golpes con el hacha que dieron en un árbol, y los cortes. Por foto se
resume: las manzanas por 1.000 ticks de agente, la parte de cada origen, los golpes por 1.000 ticks, la precisión en la
corrida (golpes con el hacha en un árbol sobre golpes con el hacha), los cortes, cuántos agentes distintos le pegan a
cada árbol cortado y las manzanas por 1.000 ticks con el hacha y sin ella.

Qué diría cada respuesta:
- **Si la mayor parte de lo que comen viene de árboles,** la corrida selecciona talar, como población. Si viene sobre todo
  de árboles propios, cada uno tala lo suyo (con los golpes de otros sumando); si viene sobre todo de árboles ajenos,
  viven de lo que cortan otros, y eso, solos en el examen, no existe.
- **Si la mayor parte viene de las que aparecen solas,** en la corrida recolectan, y lo que les va mal en el examen no es
  talar: lo dice b.

**b. ¿Cuánto de lo que pasa en el examen es el mapa y cuánto es estar solo?** Los 64 cerebros que examinó el examen de
cada foto (la misma muestra: `SeedSequence([S, tick])` sobre los vivos de la foto), con el código del examen (`_jugar`:
solos, 2.000 ticks, con 100 de energía, sin hacha y sin hijos), en tres mundos. Cada cerebro sale de 4 lugares (los del
examen: `SeedSequence([9001 + m, k])`, m de 0 a 3): 256 episodios por mundo.
- **A, el examen:** sus 4 mapas (40 árboles en pie y 70 manzanas). Es el examen de esa foto.
- **B, la foto:** los árboles en pie, las hachas y las manzanas de la foto. Con la regla del examen, la manzana comida que
  había aparecido sola reaparece en otro lugar, y las de la foto cuentan como aparecidas solas: la densidad queda en la
  de la foto.
- **C, la foto con 70 manzanas:** lo de B más las manzanas que faltan hasta 70, al azar con las reglas del mundo
  (`poner_manzana`), con un generador fijo por foto. A contra C cambia los árboles; C contra B, la densidad de manzanas
  (LEC-019: A contra B sola cambiaría las dos cosas).

**En B y C, los árboles que la foto tiene cortados no rebrotan** (decidido antes de medir). En la corrida, la población
mantiene el mapa talado: corta de 8.900 a 11.500 árboles cada 100.000 ticks, y con 300 ticks de rebrote quedan de 3 a 11
en pie. Un agente solo no lo sostiene: con las reglas del mundo, los cortados de la foto volverían en los primeros 300
ticks, y B sería el mapa de 40 árboles en el 85% del episodio. Así que su `arbol_cortado` va en −1 y no vuelven; los que
corte el agente en el episodio vuelven a los 300 ticks, con las reglas del examen, así que en pie nunca hay más que en la
foto. Los contadores de golpes de los árboles en pie arrancan en 0, como en el examen.

De referencia, con el mismo código en los tres mundos: el recolector, el talador y 64 cerebros al azar (los del juego 1
de la calibración, `Generator(PCG64(1))`).

Se mide en cada mundo: las manzanas por 1.000 ticks, el giro (con sus ticks a un costado), los árboles por 1.000 ticks,
la precisión, la proporción de episodios en que agarran el hacha, el balance por 1.000 ticks y cuántos se mueren
(energía final de 0 o menos).

Qué diría cada respuesta. Cada mundo se compara con el recolector del mismo mundo, porque con menos manzanas come menos
cualquiera:
- **Si en B o en C comen cerca del recolector de ese mundo,** con balance positivo y pocos muertos, **y en A no,** lo que
  falla en el examen es el mapa: la evolución se adaptó al mapa talado, y el examen mide uno que no ven nunca.
- **Si en B y en C les va tan mal como en A** frente a su recolector, no es el mapa: es estar solos (sin los otros que
  cortan, o que se ven en los rayos), y la pregunta a dice de qué dependen.
- **En el medio,** las dos cosas, cada una con su parte.

**c. ¿Qué cambió en la semilla 2 entre el examen del 2.500.000 (14,06 manzanas) y el del 3.000.000 (5,85)?**
- Las filas de `eco_s2_evolucion/examen.csv` de esos dos ticks (256 cada uno): las manzanas, las muertes, los ticks
  vividos, los golpes, los golpes con el hacha y en un árbol, el hacha, el balance y el giro; y las manzanas de los que
  no se mueren, para separar comer menos de morirse antes.
- a y b también con la `foto_2500000.npz` de la semilla 2: 36 árboles en pie y 1.207 cortados en el tramo, contra 7 y
  8.926 en la del 3.000.000.
- Qué diría: si en el 2.500.000 comían en la corrida sobre todo manzanas que aparecen solas, y en el 3.000.000 de árboles,
  el cambio de la corrida (talar en masa) coincide con la caída del examen. Si además en el examen del 3.000.000 golpean
  más y se mueren más, lo que la corrida premia les cuesta cuando están solos.

**Después:** con lo medido, una propuesta para Fer. Si el examen no mide lo que aprende la corrida, cambiar el examen o
los criterios es un desvío, y lo decide Fer antes de la fase 3 (decisión 24). Si no, sigue la fase 3, PPO, como está
(decisión 23).

### Cómo se mide

| Qué | Cómo |
|---|---|
| El script | `mediciones/diagnostico_eco.py`. Lee las fotos y escribe en `results/eco_diag/` (nunca en las carpetas de la tanda); usa las funciones de `src/eco/` sin cambiarlas |
| Las cuentas por agente (a) | No salen de comparar el estado antes y después de `Mundo.paso`, como decía la bitácora: con ~220 agentes por tick, en orden al azar, de ahí no se sabe quién comió qué manzana ni a qué árbol le pegó. El script copia los pasos 3 a 5 del tick (`_actuar_y_mundo`), llamando a `actuar_agente` y `rebrotar` de `src/eco/mundo.py`, y mira cada turno: el origen de cada manzana se sigue por su lugar en el mapa |
| Control de a | Los 20.000 ticks dan el mismo mundo que `Mundo.paso` desde la misma foto y con la misma semilla, arreglo por arreglo; con otra semilla, la comparación da distinto (el control puede fallar, LEC-029). La suma por agente da las cuentas del `Mundo` (golpes, golpes en un árbol, cortes). Cada manzana nueva tiene origen en un árbol si y solo si su `man_suelta` es True |
| Control de b | El mundo A da las filas de `examen.csv` del tick de la foto (los enteros, iguales; el balance y la energía final, con la tolerancia del redondeo a 4 cifras, LEC-023). El código de B y C, con los mapas del examen, da lo mismo que `examinar_cerebros` |
| Controles de todo | Dos veces con la misma semilla dan los mismos CSV, y los SHA-256 de la tanda ([#eco-evolucion](#eco-evolucion)) no cambian. Las tablas salen de los CSV del diagnóstico (LEC-016) |

### Lo que dio

Desde `main` en `109d163` (el commit de la sesión 4), con `python mediciones/diagnostico_eco.py`: por foto, a en 26 a 41 s
(con `Mundo.paso` andando al lado) y b en 14 a 19 s; las 6 fotos, en ~6 min. **Los controles pasan todos:**
- a: en las 6 fotos, el mundo medido es el de `Mundo.paso` en las 23 comparaciones (los 20 arreglos, las manzanas, el
  tick y el generador); con la semilla 1.001 en lugar de la 1, la misma comparación da distinto en 20 (el control puede
  fallar). La suma por agente da las cuentas del `Mundo` (en S1: 37.051 golpes, 6.311 en un árbol y 2.104 cortes), las
  manzanas del final tienen su origen de acuerdo con `man_suelta`, y el seguimiento no tuvo ningún error;
- b: con los mapas del examen, el código de B y C da lo mismo que `examinar_cerebros`, y el mundo A da las 256 filas de
  `examen.csv` del tick de cada foto;
- la repetición (`--salida results/eco_diag_repeticion`) da los 5 CSV iguales byte a byte, y los 20 SHA-256 de la tanda
  son los publicados.

**a. De qué viven en la corrida** (20.000 ticks desde cada foto; las manzanas por 1.000 ticks, sobre los ticks vividos de
todos los agentes; entre paréntesis, cuántas):

| Foto | Vivos (inicio → fin) | Manzanas por 1.000 ticks | Solas | De un árbol propio | De un árbol ajeno | Dudosas | De la foto |
|---|---|---|---|---|---|---|---|
| S1, 3.000.000 | 204 → 235 | 9,54 | 70% (29.822) | 12% (5.151) | 18% (7.456) | 14 | 29 |
| S2, 2.500.000 | 178 → 198 | 9,45 | 85% (29.877) | 7% (2.479) | 7% (2.496) | 95 | 30 |
| S2, 3.000.000 | 212 → 214 | 9,55 | 75% (30.048) | 10% (4.177) | 14% (5.763) | 8 | 30 |
| S3, 3.000.000 | 235 → 231 | 9,46 | 69% (29.839) | 13% (5.480) | 19% (8.145) | 5 | 24 |
| S4, 3.000.000 | 236 → 232 | 9,42 | 69% (29.956) | 12% (5.192) | 18% (7.980) | 16 | 28 |
| S5, 3.000.000 | 226 → 219 | 9,42 | 70% (29.823) | 13% (5.352) | 18% (7.527) | 7 | 31 |

| Foto | Golpes por 1.000 ticks (con el hacha) | Precisión | Cortes (por 1.000 ticks) | Cortes con 2 o 3 golpeadores | Ticks con el hacha | Manzanas por 1.000 ticks: con el hacha / sin | Vidas completas: tuvieron el hacha / le pegaron a un árbol / cortaron |
|---|---|---|---|---|---|---|---|
| S1, 3.000.000 | 8,32 (43%) | 0,398 | 2.104 (0,47) | 56% | 48% | 10,50 / 8,65 | 1.310: 71% / 62% / 54% |
| S2, 2.500.000 | 4,20 (21%) | 0,768 | 845 (0,23) | 73% | 37% | 10,28 / 8,96 | 1.048: 59% / 45% / 32% |
| S2, 3.000.000 | 7,33 (22%) | 0,733 | 1.658 (0,40) | 50% | 36% | 10,92 / 8,79 | 1.186: 54% / 47% / 41% |
| S3, 3.000.000 | 4,99 (37%) | 0,810 | 2.272 (0,49) | 68% | 58% | 9,84 / 8,95 | 1.307: 86% / 77% / 65% |
| S4, 3.000.000 | 6,20 (43%) | 0,536 | 2.198 (0,48) | 60% | 51% | 9,95 / 8,88 | 1.299: 78% / 69% / 60% |
| S5, 3.000.000 | 8,06 (71%) | 0,247 | 2.148 (0,47) | 57% | 48% | 9,98 / 8,91 | 1.292: 77% / 68% / 59% |

"Cortes con 2 o 3 golpeadores": sobre los cortes de árboles sin golpes de antes de la foto. "Vidas completas": los que
nacieron y murieron en los 20.000 ticks.

- **Se comen todo lo que aparece.** En 20.000 ticks aparecen solas unas 30.000 manzanas (1,5 por tick), y se comen de
  29.822 a 30.048; de los árboles, 6 por corte (S3: 2.272 cortes, 13.632 manzanas, y se comen 13.630). Lo que come cada
  uno es la comida que aparece dividida por los que son: **de 9,42 a 9,55 por 1.000 ticks en las 6 fotos,** igual con los
  cerebros que mejor comen solos en el examen (S2 en el 2.500.000, 14,06) que con los que peor (S4, 1,51). Con ~2
  manzanas nuevas por tick y de 22 a 43 en el mapa, una manzana dura del orden de 15 ticks (una cuenta, L = λW, no una
  medida): come el que está cerca cuando aparece.
- **Recolectan, sobre todo:** del 69 al 75% de lo que comen apareció solo (el 85% en S2 en el 2.500.000), y los árboles
  dan del 25 al 31% (el 15%). Es la segunda respuesta escrita antes: en la corrida recolectan, y lo que les va mal en el
  examen no es talar.
- **Talar es de la población, no de cada uno.** De las vidas completas, del 54 al 86% tuvo el hacha, del 45 al 77% le
  pegó a un árbol y del 32 al 65% cortó uno; de la mitad a tres cuartos de los cortes tienen 2 o 3 golpeadores. Pero cada
  agente corta de 0,23 a 0,49 árboles por 1.000 ticks (el criterio pide 1,0 a uno solo; el talador da 7,52), y del 49 al
  61% de las manzanas de un árbol se las come uno que no le pegó. Con el hacha comen del 10 al 24% más.

**b. El mapa o estar solos** (los 64 cerebros del examen de cada foto; 256 episodios por mundo; cada mundo, frente al
recolector del mismo mundo):

| Foto | Mundo (árboles en pie / manzanas) | Manzanas: cerebros / recolector (proporción) | Balance | Mueren | Golpes por 1.000 ticks vividos (con el hacha) | Giro | Árboles |
|---|---|---|---|---|---|---|---|
| S1, 3.000.000 | A (40 / 70) | 3,04 / 11,33 (0,27) | −20,52 | 32% | 23,8 (4%) | 0,523 | 0,15 |
| | B (11 / 29) | 2,14 / 5,14 (0,42) | −26,64 | 19% | 12,4 (6%) | 0,413 | 0,15 |
| | C (11 / 70) | 5,51 / 15,41 (0,36) | +5,41 | 15% | 13,8 (9%) | 0,487 | 0,27 |
| S2, 2.500.000 | A (40 / 70) | 14,06 / 11,33 (1,24) | +99,80 | 2% | 5,1 (4%) | 0,657 | 0,02 |
| | B (36 / 30) | 6,67 / 5,94 (1,12) | +21,94 | 5% | 5,3 (2%) | 0,727 | 0,01 |
| | C (36 / 70) | 15,13 / 10,23 (1,48) | +110,83 | 1% | 4,0 (3%) | 0,606 | 0,01 |
| S2, 3.000.000 | A (40 / 70) | 5,85 / 11,33 (0,52) | +9,86 | 12% | 25,2 (3%) | 0,518 | 0,04 |
| | B (7 / 30) | 5,99 / 6,03 (0,99) | +12,74 | 5% | 8,5 (1%) | 0,663 | 0,01 |
| | C (7 / 70) | 13,11 / 14,64 (0,90) | +87,95 | 2% | 9,8 (1%) | 0,656 | 0,01 |
| S3, 3.000.000 | A (40 / 70) | 1,96 / 11,33 (0,17) | −29,92 | 65% | 57,4 (3%) | 0,545 | 0,20 |
| | B (3 / 24) | 5,16 / 3,58 (1,44) | +2,24 | 23% | 21,0 (9%) | 0,644 | 0,35 |
| | C (3 / 70) | 13,47 / 15,74 (0,86) | +82,93 | 12% | 24,7 (4%) | 0,623 | 0,26 |
| S4, 3.000.000 | A (40 / 70) | 1,51 / 11,33 (0,13) | −29,55 | 45% | 46,9 (5%) | 0,484 | 0,09 |
| | B (7 / 28) | 2,54 / 4,91 (0,52) | −19,09 | 29% | 30,6 (15%) | 0,484 | 0,11 |
| | C (7 / 70) | 6,27 / 14,69 (0,43) | +16,71 | 18% | 31,6 (8%) | 0,541 | 0,14 |
| S5, 3.000.000 | A (40 / 70) | 2,00 / 11,33 (0,18) | −23,39 | 38% | 38,8 (9%) | 0,611 | 0,14 |
| | B (7 / 31) | 2,45 / 6,65 (0,37) | −21,33 | 26% | 29,6 (25%) | 0,570 | 0,07 |
| | C (7 / 70) | 5,81 / 17,96 (0,32) | +9,98 | 18% | 31,8 (13%) | 0,636 | 0,08 |

Las referencias, en los mismos mundos: el recolector no se muere nunca; su balance es 72,23 en A, de −4,46 (S3: 3
árboles y 24 manzanas) a 26,06 en B y de 61 a 139 en C. El talador corta 7,52 árboles en A, de 0,34 a 2,10 en B (7,34
en S2 en el 2.500.000, con 36 árboles), y nunca se muere. El azar come de 0,11 a 0,32, pierde de 35 a 38 y se muere del
38 al 48% en todos los mundos.

- **Del mapa del examen al de su foto, mejoran en las cinco semillas,** frente a su recolector: en A, de 0,13 a 0,52; en
  C (cambian solo los árboles), de 0,32 a 0,90; en B, de 0,37 a 1,44.
- **S2 y S3: en su mapa, son el recolector** (0,99 y 1,44 en B; 0,90 y 0,86 en C), y en A, 0,52 y 0,17. Para ellas, lo
  que falla en el examen es el mapa.
- **S1, S4 y S5: en su mapa mejoran, pero quedan entre un tercio y la mitad del recolector** (de 0,32 a 0,52), con
  balance negativo en B. El mapa es una parte; la otra, que solos comen poco aun en su mundo.
- **En el mapa del examen golpean mucho, y sin el hacha:** de 24 a 57 golpes por 1.000 ticks vividos (S2 en el
  2.500.000, 5), del 91 al 97% sin el hacha (la agarran en el 5 al 13% de los episodios). En la corrida dan de 4 a 8 por
  1.000 ticks, del 21 al 71% con el hacha. En A, los golpes les cuestan de 12 a 29 de energía por 1.000 ticks vividos: en
  S1, S3, S4 y S5, de la mitad a tres cuartos del déficit (sin los golpes, su balance seguiría de −6 a −11 por 1.000 ticks
  vividos). Con menos árboles golpean menos: en B y C, de 4 a 32.

**c. La semilla 2, del examen del 2.500.000 al del 3.000.000** (las filas de su `examen.csv`, y a y b con las dos fotos):

| | 2.500.000 | 3.000.000 |
|---|---|---|
| Manzanas por 1.000 ticks | 14,06 | 5,85 |
| De los que no se mueren | 14,38 | 6,46 |
| Mueren | 6 de 256 (2%) | 30 de 256 (12%) |
| Golpes por 1.000 ticks vividos | 5,06 | 25,17 |
| Agarran el hacha | 28% | 7% |
| Precisión (golpes con el hacha) | 0,509 (116) | 0,338 (317) |
| Giro | 0,657 | 0,518 |
| Balance | +99,80 | +9,86 |
| En la corrida (a): manzanas de árboles · golpes · cortes por 1.000 ticks | 15% · 4,20 · 0,23 | 25% · 7,33 · 0,40 |
| Frente al recolector en A / B / C (b) | 1,24 / 1,12 / 1,48 | 0,52 / 0,99 / 0,90 |

- **La caída no es morirse antes:** los que no se mueren también comen menos (de 14,38 a 6,46), y las muertes pasan del 2
  al 12%. Golpean 5 veces más (de 5,06 a 25,17 por 1.000 ticks vividos) y agarran menos el hacha (del 28 al 7%).
- **En la corrida, entre las dos fotos, la población se puso a talar:** las manzanas de árboles, del 15 al 25%; los
  golpes, de 4,20 a 7,33 por 1.000 ticks. Son las dos cosas que se habían escrito: el cambio de la corrida coincide con la
  caída del examen, y en el examen del 3.000.000 golpean más y se mueren más. En su mapa, los cerebros del 3.000.000
  siguen siendo el recolector (0,99 en B).

### El diagnóstico

- **a. En la corrida se comen todo lo que aparece, y recolectan:** del 69 al 75% de lo que comen apareció solo. Talar
  suma del 25 al 31%, y es de la población (la mitad de los cortes, con 2 o 3 golpeadores), no de cada uno. Lo que come
  cada uno lo fija la comida que aparece y cuántos son (de 9,4 a 9,5 por 1.000 ticks en las 6 fotos), no lo bien que
  busca.
- **b. El examen falla por dos cosas.** El mapa: las cinco mejoran en el suyo, y S2 y S3 llegan al recolector; con un
  mecanismo medido, golpear cerca de los árboles sin el hacha, que en un mapa de 40 árboles es todo el tiempo. Y, en S1,
  S4 y S5, que solos comen poco aun en su mapa.
- **c. En S2, el examen cayó cuando la corrida se puso a talar:** golpean 5 veces más y comen menos estando vivos, y en
  su mapa siguen siendo el recolector.
- **¿Mide el examen lo que aprende la corrida? En parte, no.** El examen pide comer y talar solos en un mapa de 40 árboles
  con 70 manzanas que esperan. La corrida entrena en un mapa de 3 a 11 árboles, con ~220 agentes, donde cada manzana se
  la come el que está cerca a los ~15 ticks de aparecer. Lo que falla en el examen es de verdad (golpean sin el hacha,
  comen menos que el recolector), pero es la generalización a un mundo que la corrida ya no tiene.

### La propuesta y lo que decidió Fer

Se le presentaron a Fer tres caminos, con sus contras:
1. **PPO como está** (la recomendada): el mismo mundo, el mismo examen y los mismos criterios (decisión 23), y en la
   lectura de PPO, sin criterio, el examen en el mapa de su propia foto (el mundo B), para comparar a los dos aprendices
   en los dos mapas. Si PPO también se adapta al mapa talado, el techo es del mundo, y el cambio va en la fase 4. Contra:
   es probable que PPO choque con lo mismo.
2. **Cambiar el mundo antes de PPO,** para que la corrida entrene en un mundo parecido al del examen, y repetir la tanda.
   Contras: se sale del orden de las fases (decisión 21), y el cambio hay que diseñarlo.
3. **Cambiar el examen o los criterios,** para examinar en el mapa de la corrida. Contras: mueve el criterio después de
   ver el resultado, y ese mapa cambia según la semilla y el tick.

**Fer eligió la 1 el 2026-11-29** (la decisión 26 del spec). La rama de la fase 2 no cambia: comer y talar, "No
aprendido" ([#eco-evolucion](#eco-evolucion)). Lo que el diagnóstico deja para la fase 4, en [mejoras
futuras](../product/mejoras_futuras.md#aparecido-en-el-diagnóstico-de-la-evolución--2026-11-28).

<details>
<summary>SHA-256 de los CSV del diagnóstico (results/eco_diag/, desde 109d163)</summary>

| Archivo | Filas | SHA-256 |
|---|---|---|
| `a_agentes.csv` | 10.062 | `9a924c1863671629e8a53c58897573aa0b332b087983d45994489fca79d085cb` |
| `a_resumen.csv` | 6 | `d2afaecad9174475a64cfc639af8a8271954899edc06a442ca6dd40655d8b9ff` |
| `b_episodios.csv` | 18.432 | `7d0eb4d5ee0ab0820b29530c096cb479c7deb5c936e969bf19d8c5e889386b5b` |
| `b_resumen.csv` | 72 | `286f4ecd0e1e742bda38cf8efafb542d6deb653358e92ef606ee58e8f31b1319` |
| `c_resumen.csv` | 2 | `113be87ebbdecde86c247cddfadf44e1fbd6778d7d0361bf5575f5fcd8548c96` |

</details>

---

<a id="eco-ppo-codigo"></a>
## PPO en el núcleo nuevo: el código, el tiempo y cómo se lo examina (2026-11-29, ECO-02, ECO-05 y decisión 27)

**La pregunta** (sesión 6, la fase 3 del spec [Un ecosistema que aprenda solo](../specs/active/ECOSISTEMA_SOLO.md)):
¿PPO entra al ecosistema sin cambiar la evolución, repite byte a byte, y cuánto tarda una corrida? La tanda y su
criterio, en la sesión que sigue.

**Cómo entra al tick.** `Mundo.paso` recibe una función que decide, con las entradas ya vistas (`PPO.decidir`: si la
tanda de 256 ticks está llena, aprende, y después sortea); el kernel deja lo comido y lo gastado de cada uno
(`Mundo.comido`, `Mundo.gastado`), y `PPO.anotar` saca de ahí la recompensa; `Mundo(..., compartido=True)` da a todos,
a los hijos y a los inmigrantes el mismo cerebro. Los detalles que el spec no fijaba (lo comido sin el tope de 200,
float64, el costo del valor y el eps de Adam de SB3), en su tabla "PPO (fase 3)".

| Qué | Cómo | Resultado |
|-----|------|-----------|
| La evolución no cambió | Con todo el código nuevo: `--semilla 1 --ticks 20000 --sin-examen` da `be67aaea…`; con el examen, `corrida.csv` `e1a7eb56…` y `examen.csv` `22c841ab…` (los del chequeo g); `--calibrar`, `a446d86b…` | ✅ |
| numpy sin moverse (ECO-02) | `python -m pip show numpy torch`: numpy 2.3.4, torch 2.9.0; `requirements.txt` lista `torch>=2.9` | ✅ |
| La reproducibilidad (ECO-05) | Dos corridas de 20.000 ticks con la semilla 1, en dos procesos a la vez, con la tanda del spec (78 actualizaciones) y el examen entero: `corrida.csv` `2e0e31a5…`, `examen.csv` `b025bfbf…` y `examen_mas_alta.csv` `ab5c7730…` en las dos. En la suite, `test_la_misma_semilla_da_los_mismos_csv_byte_a_byte` (1.500 ticks con tandas de 64), con el control que puede fallar: otra semilla da otra corrida, y el cerebro cambió | ✅ |
| El examen no toca el entrenamiento | Antes de la decisión 27, las mismas dos corridas daban `examen.csv` `ab5c7730…` (con la salida más alta): es el `examen_mas_alta.csv` de después, y las 17 columnas de la corrida son iguales | ✅ |
| La red de torch | Con la salida más alta decide lo mismo que `cerebro.decidir` con los mismos pesos (20 cerebros × 50 entradas); los pesos van y vuelven exactos | ✅ |
| La recompensa y los episodios | Un caso armado: el que come con la energía en 200 cobra +1; el que tiene un hijo no paga los 100 en la recompensa; el que muere termina, y el hijo que nace en su lugar empieza otro episodio | ✅ |
| GAE | Un caso de 3 ticks y 2 lugares, hecho a mano | ✅ |
| El sorteo | Con 20.000 sorteos, las frecuencias de cada grupo son las del softmax; el examen sorteando repite y es otro que el de la salida más alta; con las salidas × 10⁹, es el mismo | ✅ |
| La foto | Una sola fila de pesos. `Mundo.desde_foto` se la da a todos y al hijo, y sortean; `muestra_examen` la pone en los lugares del examen; ese cerebro da las filas de `examen.csv` (sorteando) y de `examen_mas_alta.csv` del tick de la foto; el visor la abre ("PPO") | ✅ |
| La suite | 9 tests nuevos en `tests/test_eco_ppo.py`; `python -m pytest -q`: 360 pasan, en 2 min 58 s. Los dos tests que cargan el diagnóstico ahora lo registran en `sys.modules` (LEC-039) | ✅ |

**El tiempo.** `--aprendiz ppo --semilla 1 --ticks 300000`, desde el código de antes de la decisión 27 (un solo examen),
sola: **1.194 s**, unos 400 s cada 100.000 ticks con ~250 vivos. Un paso de la actualización (4.096 transiciones, float64,
un hilo) tarda ~8 ms, y cada tanda tiene ~64: las actualizaciones son más de la mitad del tiempo; decidir con torch en
cada tick, ~0,8 ms, y el mundo, el resto. El modo determinista de torch no cambia el tiempo. Estimado: una corrida de
3.000.000 de ticks, ~3,4 h con los dos exámenes; **la tanda de 5 a la vez, de 3,5 a 4,5 h** (el spec estimaba de 2 a 3).

**Lo que apareció: el examen con la salida más alta mide otra política** (LEC-038). En la corrida de 300.000 ticks, a PPO
le fue bien en la corrida (~250 vivos; 8.437 nacimientos y 10.276 árboles cortados en el último tramo de 100.000, contra
6.899 y 8.871 de la evolución de la semilla 1) y mal en el examen del spec: de 0,71 a 1,16 manzanas por 1.000 ticks,
contra 5,56 a 8,86 de la evolución en los mismos ticks. Con un script descartable que juega el examen igual (controlado:
con la salida más alta da exactamente el examen oficial), el cerebro del tick 300.000:

| Cómo decide en el examen | Manzanas por 1.000 ticks | Giro hacia la manzana | Avanza | No gira | Árboles por 1.000 |
|---|---|---|---|---|---|
| La salida más alta (el spec) | 0,81 | 0,18 | 12% de los ticks | 88% | 0,01 |
| Sorteando, como en la corrida | 7,97 | 0,41 | 43% | 49% | 0,45 |

La entropía de la política estaba en 1,18 (la máxima es 2,48): la salida más alta de cada grupo es una política que PPO
nunca jugó. **Fer decidió el 2026-11-29 que el criterio se lea con PPO sorteando, y que la salida más alta se informe**
(la decisión 27 del spec). Las otras opciones eran el examen del spec con el sorteo informado, y el examen del spec solo.
Con el código nuevo, en la corrida de 20.000 ticks, el examen sorteando da 1,19 manzanas en el tick 0 (el cerebro al
azar) y 6,64 en el 20.000.

<details>
<summary>SHA-256 de los CSV de esta sección</summary>

| Corrida | `corrida.csv` | `examen.csv` | `examen_mas_alta.csv` |
|---|---|---|---|
| PPO, semilla 1, 20.000 ticks (las dos) | `2e0e31a57bd999f77a97e6849981be47f8cdd99931ba723984b6dd52a56f7fa7` | `b025bfbf551e2cb46a355319cb87dd89234ef94fbc2fe32f247a8b619f147e1e` | `ab5c7730696ff8fff30080307914289daf3aa2612cce48d94efd8f48e298ccff` |
| PPO, semilla 1, 300.000 ticks, antes de la decisión 27 (`results/eco_ppo_tiempo/`) | `e72bb78973ba31dea0ed11a430f49303c62e798663708ab589b3399f99a5640b` | `730ebd1877a36bf70eeb2d033e9de07a2593ccc01e60c47c8060b34b0faedd0a` | — |

</details>

<a id="eco-ppo"></a>
## PPO en el núcleo nuevo: la tanda de 5 contra la línea base (2026-11-29, ECO-11 y ECO-12)

**La pregunta** (la fase 3 del spec [Un ecosistema que aprenda solo](../specs/active/ECOSISTEMA_SOLO.md), sesión 7):
¿aprende PPO a comer y a talar, contra el mismo ecosistema sin herencia de la fase 2? Cualquier rama es un resultado
válido (LEC-034). Con este resultado y el de la evolución ([#eco-evolucion](#eco-evolucion)), la fase 4 la decide Fer
(decisión 23).

**El criterio, escrito antes de lanzar la tanda.** Es el de "Los criterios" del spec (decisiones 15 y 16), el mismo que
leyó la evolución, con los números de `src/eco/parametros.py` (`criterio_*`). Dos cosas son de PPO, las dos fijadas
antes:
- PPO se examina **sorteando**, con el azar del examen (decisión 27): el criterio se lee en `examen.csv`. La salida más
  alta, en `examen_mas_alta.csv`, se informa sin criterio;
- cada examen de PPO es el cerebro compartido en los 64 lugares de los 4 mapas: 256 episodios por examen y 768 en los 3
  últimos (2.800.000, 2.900.000 y 3.000.000).

La línea base es la sin herencia de la fase 2 (`results/eco_s<S>_evolucion_sin_herencia/`, con los SHA-256 de
[#eco-evolucion](#eco-evolucion)): no se corre otra vez. Se examina con la salida más alta, que es como decide en su
corrida, y con ~20 vivos examina 20 cerebros (240 episodios). Cada comparación es contra la línea base de la misma
semilla, y las dos condiciones de cada criterio se cuentan por separado: no tienen que cumplirse en las mismas semillas.
"4 de 5" sale por azar el 19% de las veces, y los mínimos son la protección (LEC-018).

**Comer aprendido** (decisión 15):
1. en 4 de 5 semillas, `examen_manzanas` es al menos el doble que el de la línea base (`criterio_manzanas_veces`, 2,0) y
   al menos 6,0 por 1.000 ticks (`criterio_manzanas_min`: el 53% del recolector, que dio 11,33);
2. la medida independiente, en 4 de 5 semillas: `examen_giro` es al menos 0,50 (`criterio_giro`) y mayor que el de la
   línea base. Una semilla cuenta si cada una de sus dos corridas tiene al menos 500 ticks con una manzana a un costado en
   esos 3 exámenes (`criterio_costado_min`; LEC-024 y LEC-032); si no, no cumple.

| Resultado | Rama |
|---|---|
| 1 y 2 | **Comer aprendido.** |
| 1 sin 2 | No aprendido: come más sin ir a buscar la comida (lo que pasó en v1). |
| 2 sin 1 | No aprendido: gira hacia la comida, pero no come lo pedido. |
| Ni 1 ni 2 | No aprendido. |

**Talar aprendido** (decisión 16):
1. en 4 de 5 semillas, `examen_arboles` es mayor que el de la línea base y al menos 1,0 por 1.000 ticks
   (`criterio_arboles_min`; el talador da 7,52);
2. la condicional, en 4 de 5 semillas: `examen_precision` es al menos 0,50 (`criterio_precision`), con al menos 30 golpes
   con el hacha en esos 3 exámenes de la corrida de PPO (`criterio_golpes_hacha_min`; si no, no cumple). Contra un
   número fijo y no contra la línea base, que casi no tiene el hacha (LEC-024). Golpea siempre da 0,371; el talador,
   0,9999.

| Resultado | Rama |
|---|---|
| 1 y 2 | **Talar aprendido.** |
| 1 sin 2 | No aprendido: tala golpeando en todos lados (lo de v1, LEC-034). |
| 2 sin 1 | No aprendido: golpea bien, pero tala poco. |
| Ni 1 ni 2 | No aprendido. |

**Lo que la comparación con la línea base no protege: cada uno se examina con su regla** (la contra de la decisión 27).
El cerebro al azar de PPO, sorteando, come 1,19 manzanas por 1.000 ticks en el tick 0 ([#eco-ppo-codigo](#eco-ppo-codigo));
la línea base, con la salida más alta, de 0,25 a 0,30 en sus 3 últimos exámenes. "El doble que la línea base" casi lo da
sortear, y "mayor que la línea base" en el giro también: sortear al azar entre tres opciones casi parejas gira hacia la
manzana cerca de 1/3 de las veces (razonado; el tick 0 de la tanda lo mide), y la línea base da de 0,10 a 0,16. **La
protección son los números fijos:** 6,0 manzanas (5 veces lo que come el cerebro al azar sorteando, razonado con la
semilla 1: corregido en la nota de abajo) y un giro de 0,50. En talar, la línea base no tala (0,00 en las 5 semillas),
y la protección es el mínimo de 1,0 árbol y la condicional. La lectura lo repite.

> **Medido en el tick 0 de la tanda, ya lanzada** (el criterio no cambia). El cerebro al azar de cada semilla, sorteando,
> come de 1,19 a 4,53 manzanas por 1.000 ticks (S1 1,19; S2 3,61; S3 4,53; S4 1,61; S5 4,12) y gira hacia la manzana de
> 0,306 a 0,330. El "5 veces" salía de la semilla 1 sola: en las semillas 2, 3 y 5, el mínimo de 6,0 es de 1,3 a 1,7
> veces lo que come sortear al azar. En comer, la protección firme es el giro de 0,50. La lectura informa, sin criterio,
> cada semilla contra su cerebro al azar del tick 0.

**Se informa, sin criterio:**
- `examen_mas_alta.csv`, con la misma cuenta (`analizar_eco.py --aprendiz ppo --examen examen_mas_alta.csv`);
- la curva de los 31 exámenes por semilla, sorteando y con la salida más alta;
- la población, los nacimientos, los inmigrantes y las muertes por causa, la energía, los árboles cortados en la
  corrida, `examen_hacha`, `examen_balance` y las muertes en el examen;
- **el examen en el mapa de su foto** (decisión 26): el cerebro de `foto_3000000.npz` de cada semilla en los mundos de la
  pregunta b del diagnóstico ([#eco-diagnostico](#eco-diagnostico)): A (el del examen), B (los árboles de su foto) y C
  (los árboles de su foto con 70 manzanas), sorteando y con la salida más alta, con el recolector y el talador en los
  mismos mundos. Se compara con la evolución en los mismos tres mundos.

**La tanda.** Desde `main` en `669db15` (el commit de la sesión 6), sin tocar `src/eco/` mientras anda: 5 corridas a la
vez de 3.000.000 de ticks con `--aprendiz ppo`, las semillas 1 a 5. Estimado: de 3,5 a 4,5 h.

| Qué | Cómo |
|---|---|
| El script | `results/eco_tanda_f3/tanda.sh` (fuera de git), lanzado con `bash results/eco_tanda_f3/tanda.sh` en segundo plano |
| Cada corrida | `.venv/Scripts/python.exe -u ecosistema.py --aprendiz ppo --semilla S`, S de 1 a 5, sin `--salida` |
| Las carpetas | `results/eco_s<S>_ppo/` |
| La salida de cada una | `results/eco_tanda_f3/eco_s<S>_ppo.out` |
| El fin | `results/eco_tanda_f3/fin.txt`: cuántos `log.txt` dicen `Fin: 3000000 ticks`, de 5 (el `wait` da 0 aunque una se caiga, LEC-017) |
| La lectura | `python mediciones/analizar_eco.py --aprendiz ppo` (el criterio) y lo mismo con `--examen examen_mas_alta.csv` (informado) |
| El mapa de su foto | `python mediciones/diagnostico_eco.py --aprendiz ppo` (se escribe mientras corre la tanda y se prueba con una corrida corta de PPO en otra carpeta) |

### Lo que dio

La tanda anduvo de las 15:25:56 a las 20:00:05: **4 h 34 min** (el spec estimaba de 3,5 a 4,5 h), de 16.390 a 16.448 s
cada corrida. `fin.txt`: 5 de 5, cada `corrida.csv` con sus 31 filas. Los controles:
- las columnas de la corrida (de `semilla` a `golpes_en_arbol`) de los primeros 300.000 ticks de la semilla 1 dan, byte
  a byte, las de la corrida que midió el tiempo en la sesión 6 (`results/eco_ppo_tiempo/`, de antes de la decisión 27):
  el examen nuevo no tocó la corrida;
- el tick 0 de la semilla 1 (su fila de `corrida.csv` y los 256 episodios de `examen.csv` y de `examen_mas_alta.csv`)
  da, byte a byte, el de la corrida corta de esta sesión (`results/eco_prueba_diag_ppo/eco_s1_ppo/`, 20.000 ticks, que
  repite los SHA-256 de la sesión 6: `2e0e31a5…`, `b025bfbf…` y `ab5c7730…`);
- en el diagnóstico, el mundo A da las 256 filas de `examen.csv` y las de `examen_mas_alta.csv` del tick 3.000.000 en las
  5 semillas, y la repetición (`--salida results/eco_diag_ppo_repeticion`) da sus 2 CSV byte a byte. El diagnóstico de la
  evolución, corrido otra vez con el script nuevo (`results/eco_diag_control_s7/`), da sus 5 CSV byte a byte.

**La lectura** (`analizar_eco.py --aprendiz ppo`: `examen.csv`, sorteando, en los exámenes de 2.800.000, 2.900.000 y
3.000.000, 768 episodios por semilla; la línea base, con la salida más alta, 240). Todas las corridas pasan los 500 ticks
con una manzana a un costado, y las de PPO, los 30 golpes con el hacha.

| S | Manzanas: PPO / base | Giro (costado): PPO / base | Árboles: PPO / base | Precisión (golpes con el hacha) | Comer 1 | Comer 2 | Talar 1 | Talar 2 |
|---|---|---|---|---|---|---|---|---|
| 1 | 5,10 / 0,27 | 0,357 (356.508) / 0,162 (231.920) | 0,12 / 0,00 | 0,773 (873) | no | no | no | sí |
| 2 | 4,16 / 0,30 | 0,372 (364.143) / 0,103 (217.292) | 0,23 / 0,00 | 0,847 (1.392) | no | no | no | sí |
| 3 | 6,61 / 0,28 | 0,366 (332.902) / 0,117 (215.617) | 0,25 / 0,00 | 0,666 (2.166) | sí | no | no | sí |
| 4 | 6,23 / 0,29 | 0,369 (267.969) / 0,146 (238.639) | 0,29 / 0,00 | 0,678 (2.302) | sí | no | no | sí |
| 5 | 5,34 / 0,25 | 0,456 (346.291) / 0,114 (258.280) | 0,20 / 0,00 | 0,713 (1.500) | no | no | no | sí |

- **Comer: la condición 1 en 2 de 5 y la 2 en 0 de 5 → ni 1 ni 2 → No aprendido** (ECO-11). Comen de 4,16 a 6,61 por
  1.000 ticks: S3 y S4 llegan al 6,0. Giran hacia la manzana de 0,357 a 0,456: ninguna semilla llega al 0,50.
- **Talar: la condición 1 en 0 de 5 y la 2 en 5 de 5 → 2 sin 1 → No aprendido: golpea bien, pero tala poco** (ECO-12).
  Aciertan del 67 al 85% de los golpes con el hacha, pero talan de 0,12 a 0,29 árboles por 1.000 ticks (el talador,
  7,52): agarran el hacha en el 3 al 7% de los episodios.

**Lo que la comparación con la línea base no protege, medido** (escrito antes: cada uno se examina con su regla). "El
doble que la línea base" y "un giro mayor que el de la línea base" los cumplen las 5 semillas, y también los cumplía el
cerebro al azar de cada una en el tick 0, sorteando. Frente a ese cerebro al azar (un examen de 256 episodios contra los
3 últimos, sin criterio):

| S | Manzanas: tick 0 / 3 últimos | Giro: tick 0 / 3 últimos | Árboles: tick 0 / 3 últimos |
|---|---|---|---|
| 1 | 1,19 / 5,10 | 0,306 / 0,357 | 0,06 / 0,12 |
| 2 | 3,61 / 4,16 | 0,327 / 0,372 | 0,28 / 0,23 |
| 3 | 4,53 / 6,61 | 0,319 / 0,366 | 0,40 / 0,25 |
| 4 | 1,61 / 6,23 | 0,330 / 0,369 | 0,15 / 0,29 |
| 5 | 4,12 / 5,34 | 0,327 / 0,456 | 0,28 / 0,20 |

Comen más que su cerebro al azar en las 5 semillas, de 1,15 a 4,3 veces (S1 y S4, que arrancaban con 1,19 y 1,61, son
las que más suben), y giran hacia la manzana de 0,04 a 0,13 más. Las dos que llegan al 6,0 comen 1,46 veces (S3) y 3,9
veces (S4) lo de su cerebro al azar. Talan menos que él en S2, S3 y S5.

**Con la salida más alta** (`analizar_eco.py --aprendiz ppo --examen examen_mas_alta.csv`, sin criterio): comen de 0,67
a 0,76 y giran de 0,050 a 0,144 (S1 0,72 / 0,076; S2 0,76 / 0,144; S3 0,72 / 0,050; S4 0,69 / 0,121; S5 0,67 / 0,133);
talan de 0,00 a 0,02, con una precisión de 0,010 a 0,260. Ninguna condición, en ninguna semilla. Como en la corrida de
prueba de la sesión 6, la salida más alta es otra política: la que aprende PPO es la que sortea (decisión 27).

**Se informa, sin criterio** (las cuentas, de la corrida entera; `examen_hacha`, `examen_balance` y las muertes en el
examen, de sus 3 últimos exámenes). Al lado, la evolución con herencia de la fase 2:

| S | Brazo | Vivos al final | Nacimientos | Inmigrantes | Muertes: hambre / vejez | Energía al final | Árboles cortados | Con el hacha al final | `examen_hacha` | `examen_balance` | En el examen, mueren |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | PPO | 272 | 259.112 | 0 | 349 / 258.591 | 90,0 | 335.949 | 99 | 0,027 | +24,98 | 2 de 768 (0%) |
| 1 | evolución | 204 | 220.372 | 452 | 8.658 / 212.062 | 80,7 | 304.861 | 65 | 0,125 | −22,20 | 215 de 768 (28%) |
| 2 | PPO | 270 | 259.671 | 0 | 276 / 259.225 | 86,1 | 338.624 | 81 | 0,040 | +15,88 | 1 de 768 (0%) |
| 2 | evolución | 212 | 139.923 | 7.198 | 8.930 / 138.079 | 83,0 | 51.655 | 80 | 0,079 | +17,69 | 89 de 768 (12%) |
| 3 | PPO | 265 | 259.330 | 0 | 498 / 258.667 | 87,8 | 341.465 | 100 | 0,069 | +39,86 | 0 de 768 (0%) |
| 3 | evolución | 235 | 210.871 | 2.464 | 6.651 / 206.549 | 85,5 | 295.974 | 157 | 0,073 | −21,97 | 534 de 768 (70%) |
| 4 | PPO | 266 | 259.262 | 0 | 367 / 258.729 | 86,9 | 335.031 | 100 | 0,072 | +35,76 | 2 de 768 (0%) |
| 4 | evolución | 236 | 114.697 | 17.976 | 19.333 / 113.204 | 83,6 | 160.987 | 134 | 0,092 | −27,86 | 386 de 768 (50%) |
| 5 | PPO | 256 | 259.744 | 0 | 351 / 259.237 | 92,5 | 338.346 | 98 | 0,040 | +26,61 | 0 de 768 (0%) |
| 5 | evolución | 226 | 189.575 | 3.769 | 7.909 / 185.309 | 83,6 | 224.035 | 96 | 0,117 | −18,37 | 241 de 768 (31%) |

- **La población despega enseguida y no vuelve a bajar:** en el examen del 100.000 ya son de 236 a 254 vivos, y al final,
  de 256 a 272. No entró ningún inmigrante, y mueren casi todos de vejez: de 276 a 498 de hambre por corrida, contra
  6.651 a 19.333 en la evolución.
- **Talan el mapa desde el primer tramo:** de 8.411 a 9.166 árboles en los primeros 100.000 ticks y unos 11.500 por tramo
  al final. En los 3 últimos exámenes quedan de 2 a 10 árboles en pie y de 16 a 31 manzanas en el mapa.
- **En el examen, solos, no se mueren:** de 0 a 2 episodios de 768, con balance positivo en las 5 semillas (de +15,9 a
  +39,9 por 1.000 ticks). La evolución se moría en el 12 al 70% de los episodios, con balance negativo en 4 de 5.

**La curva de los 31 exámenes** (sorteando: `examen_manzanas` / `examen_giro` / `examen_arboles` · con la salida más alta:
manzanas · los vivos en la corrida). **Sube en el primer tramo y baja en el segundo:** en el examen del 100.000, S2 a S5
comen de 10,64 a 14,97 y giran de 0,510 a 0,576 (con los números del criterio en un solo examen, que no es el criterio,
las dos condiciones de comer, en 4 de 5); en el del 200.000, de 4,17 a 7,27 y de 0,408 a 0,488. S1 sube menos (4,60 y
0,442). Desde el 300.000 va de 2,15 a 10,85 manzanas de un examen a otro, sin tendencia: del promedio de los exámenes de
300.000 a 1.600.000 al de 1.700.000 a 3.000.000, las manzanas cambian de −0,49 a +1,04 y el giro, de −0,023 a +0,035.

<details>
<summary>La curva, examen por examen</summary>

| Tick | S1 | S2 | S3 | S4 | S5 |
|---|---|---|---|---|---|
| 0 | 1,19 / 0,306 / 0,06 · 0,08 · 100 | 3,61 / 0,327 / 0,28 · 0,21 · 100 | 4,53 / 0,319 / 0,40 · 0,14 · 100 | 1,61 / 0,330 / 0,15 · 0,08 · 100 | 4,12 / 0,327 / 0,28 · 0,15 · 100 |
| 100.000 | 4,60 / 0,442 / 0,23 · 1,16 · 249 | 11,61 / 0,570 / 0,48 · 1,52 · 247 | 13,78 / 0,576 / 0,74 · 1,44 · 236 | 10,64 / 0,510 / 0,63 · 0,86 · 254 | 14,97 / 0,522 / 1,03 · 1,06 · 254 |
| 200.000 | 3,11 / 0,331 / 0,26 · 0,71 · 260 | 6,28 / 0,488 / 0,29 · 0,93 · 245 | 7,27 / 0,439 / 0,48 · 0,74 · 256 | 4,17 / 0,408 / 0,23 · 0,70 · 259 | 6,47 / 0,427 / 0,47 · 0,79 · 250 |
| 300.000 | 8,42 / 0,414 / 0,55 · 0,81 · 248 | 5,10 / 0,402 / 0,41 · 0,74 · 250 | 6,53 / 0,391 / 0,38 · 0,69 · 256 | 3,18 / 0,267 / 0,16 · 0,65 · 262 | 3,65 / 0,440 / 0,21 · 0,88 · 270 |
| 400.000 | 9,56 / 0,412 / 0,55 · 1,07 · 245 | 6,01 / 0,432 / 0,39 · 1,12 · 269 | 3,33 / 0,277 / 0,26 · 0,79 · 252 | 5,51 / 0,352 / 0,28 · 0,73 · 266 | 3,00 / 0,439 / 0,22 · 0,85 · 259 |
| 500.000 | 5,04 / 0,374 / 0,27 · 0,81 · 249 | 4,27 / 0,336 / 0,27 · 0,83 · 259 | 3,70 / 0,313 / 0,25 · 0,81 · 255 | 4,50 / 0,326 / 0,38 · 0,64 · 260 | 2,99 / 0,297 / 0,26 · 0,75 · 268 |
| 600.000 | 3,39 / 0,420 / 0,16 · 0,88 · 250 | 3,87 / 0,393 / 0,20 · 0,80 · 266 | 5,92 / 0,339 / 0,34 · 0,88 · 259 | 6,02 / 0,412 / 0,37 · 0,79 · 257 | 3,89 / 0,505 / 0,19 · 0,92 · 263 |
| 700.000 | 5,36 / 0,377 / 0,40 · 0,70 · 258 | 5,38 / 0,368 / 0,44 · 0,88 · 254 | 6,14 / 0,402 / 0,37 · 0,78 · 273 | 8,19 / 0,505 / 0,40 · 1,14 · 254 | 5,68 / 0,523 / 0,19 · 1,12 · 260 |
| 800.000 | 2,51 / 0,324 / 0,15 · 0,82 · 257 | 3,24 / 0,345 / 0,19 · 0,98 · 268 | 3,10 / 0,382 / 0,22 · 0,58 · 264 | 7,70 / 0,420 / 0,49 · 1,01 · 262 | 5,10 / 0,506 / 0,29 · 0,86 · 251 |
| 900.000 | 2,78 / 0,395 / 0,16 · 0,81 · 266 | 4,83 / 0,456 / 0,22 · 0,95 · 253 | 4,59 / 0,274 / 0,27 · 0,71 · 274 | 5,63 / 0,545 / 0,32 · 1,13 · 260 | 6,02 / 0,470 / 0,27 · 1,00 · 252 |
| 1.000.000 | 2,15 / 0,453 / 0,09 · 0,88 · 259 | 5,96 / 0,434 / 0,37 · 0,73 · 252 | 3,30 / 0,335 / 0,10 · 0,67 · 273 | 5,49 / 0,358 / 0,30 · 0,74 · 265 | 6,92 / 0,427 / 0,33 · 0,83 · 258 |
| 1.100.000 | 4,88 / 0,406 / 0,25 · 1,03 · 262 | 4,52 / 0,406 / 0,32 · 0,77 · 248 | 3,14 / 0,219 / 0,17 · 0,58 · 257 | 7,04 / 0,481 / 0,18 · 1,01 · 255 | 5,91 / 0,425 / 0,21 · 0,72 · 258 |
| 1.200.000 | 4,17 / 0,458 / 0,24 · 0,96 · 262 | 3,61 / 0,426 / 0,14 · 0,74 · 267 | 4,59 / 0,238 / 0,28 · 0,63 · 266 | 6,39 / 0,424 / 0,42 · 0,68 · 275 | 5,88 / 0,606 / 0,22 · 0,98 · 252 |
| 1.300.000 | 3,35 / 0,491 / 0,24 · 0,97 · 258 | 5,91 / 0,450 / 0,29 · 0,73 · 268 | 5,20 / 0,319 / 0,22 · 0,87 · 254 | 8,13 / 0,443 / 0,47 · 0,74 · 257 | 7,35 / 0,439 / 0,29 · 0,63 · 264 |
| 1.400.000 | 3,57 / 0,487 / 0,17 · 0,92 · 265 | 3,69 / 0,362 / 0,24 · 0,84 · 266 | 6,92 / 0,285 / 0,40 · 0,76 · 255 | 6,04 / 0,405 / 0,21 · 0,68 · 256 | 8,95 / 0,529 / 0,40 · 1,11 · 267 |
| 1.500.000 | 3,94 / 0,476 / 0,16 · 0,98 · 267 | 5,08 / 0,322 / 0,39 · 0,74 · 259 | 5,69 / 0,353 / 0,27 · 0,86 · 262 | 7,66 / 0,406 / 0,34 · 0,79 · 262 | 4,88 / 0,524 / 0,18 · 0,78 · 251 |
| 1.600.000 | 3,40 / 0,450 / 0,15 · 1,04 · 255 | 4,46 / 0,338 / 0,24 · 0,59 · 266 | 3,93 / 0,499 / 0,25 · 0,94 · 254 | 10,56 / 0,538 / 0,48 · 0,99 · 263 | 10,04 / 0,464 / 0,40 · 0,95 · 272 |
| 1.700.000 | 4,66 / 0,380 / 0,25 · 0,93 · 259 | 3,78 / 0,548 / 0,19 · 0,89 · 262 | 5,11 / 0,363 / 0,32 · 0,83 · 257 | 6,25 / 0,427 / 0,41 · 1,02 · 257 | 4,05 / 0,503 / 0,15 · 0,93 · 259 |
| 1.800.000 | 6,19 / 0,341 / 0,25 · 0,82 · 258 | 3,73 / 0,498 / 0,12 · 0,62 · 266 | 4,67 / 0,235 / 0,27 · 0,87 · 269 | 6,99 / 0,359 / 0,46 · 0,70 · 250 | 6,91 / 0,447 / 0,27 · 0,79 · 265 |
| 1.900.000 | 3,31 / 0,365 / 0,18 · 0,72 · 269 | 3,93 / 0,433 / 0,21 · 0,86 · 260 | 6,43 / 0,335 / 0,26 · 0,77 · 267 | 5,19 / 0,366 / 0,19 · 0,67 · 261 | 6,53 / 0,429 / 0,24 · 0,63 · 271 |
| 2.000.000 | 3,77 / 0,306 / 0,14 · 0,90 · 260 | 7,16 / 0,472 / 0,37 · 0,88 · 260 | 3,30 / 0,477 / 0,20 · 0,75 · 256 | 7,60 / 0,475 / 0,34 · 0,79 · 269 | 8,66 / 0,415 / 0,43 · 0,63 · 256 |
| 2.100.000 | 3,74 / 0,430 / 0,15 · 0,76 · 265 | 3,59 / 0,368 / 0,20 · 0,76 · 266 | 5,31 / 0,422 / 0,25 · 0,76 · 257 | 5,80 / 0,296 / 0,29 · 0,72 · 264 | 4,55 / 0,453 / 0,10 · 0,69 · 264 |
| 2.200.000 | 3,78 / 0,493 / 0,16 · 1,07 · 253 | 3,00 / 0,360 / 0,15 · 0,58 · 266 | 5,97 / 0,276 / 0,21 · 0,71 · 264 | 7,76 / 0,531 / 0,31 · 1,08 · 264 | 5,55 / 0,544 / 0,18 · 0,83 · 258 |
| 2.300.000 | 3,79 / 0,501 / 0,13 · 0,97 · 254 | 5,51 / 0,429 / 0,25 · 0,80 · 267 | 6,81 / 0,317 / 0,27 · 0,94 · 268 | 5,29 / 0,329 / 0,27 · 0,74 · 267 | 4,63 / 0,375 / 0,18 · 0,64 · 263 |
| 2.400.000 | 8,95 / 0,414 / 0,18 · 0,93 · 262 | 3,46 / 0,437 / 0,14 · 0,80 · 258 | 4,39 / 0,273 / 0,23 · 0,71 · 265 | 7,10 / 0,368 / 0,40 · 0,69 · 266 | 4,19 / 0,465 / 0,17 · 0,70 · 267 |
| 2.500.000 | 7,46 / 0,381 / 0,21 · 0,73 · 272 | 4,49 / 0,433 / 0,25 · 0,67 · 261 | 4,44 / 0,282 / 0,19 · 0,69 · 258 | 4,07 / 0,417 / 0,17 · 0,58 · 253 | 4,16 / 0,545 / 0,14 · 1,23 · 261 |
| 2.600.000 | 10,85 / 0,519 / 0,18 · 1,05 · 254 | 4,30 / 0,439 / 0,21 · 0,76 · 267 | 5,74 / 0,350 / 0,26 · 0,75 · 259 | 5,50 / 0,420 / 0,16 · 0,70 · 268 | 5,11 / 0,461 / 0,17 · 0,88 · 262 |
| 2.700.000 | 5,38 / 0,483 / 0,20 · 0,97 · 266 | 3,58 / 0,426 / 0,14 · 0,79 · 257 | 6,64 / 0,351 / 0,27 · 0,72 · 258 | 8,60 / 0,455 / 0,35 · 1,10 · 265 | 6,61 / 0,277 / 0,22 · 0,59 · 262 |
| 2.800.000 | 4,34 / 0,362 / 0,12 · 0,72 · 253 | 3,86 / 0,363 / 0,24 · 0,68 · 273 | 7,57 / 0,329 / 0,31 · 0,61 · 248 | 5,71 / 0,370 / 0,23 · 0,65 · 263 | 4,00 / 0,457 / 0,22 · 0,68 · 265 |
| 2.900.000 | 5,73 / 0,378 / 0,14 · 0,75 · 265 | 5,06 / 0,418 / 0,25 · 0,93 · 273 | 5,29 / 0,424 / 0,20 · 0,80 · 268 | 6,52 / 0,420 / 0,27 · 0,81 · 250 | 6,95 / 0,491 / 0,23 · 0,73 · 264 |
| 3.000.000 | 5,24 / 0,331 / 0,11 · 0,70 · 272 | 3,57 / 0,337 / 0,19 · 0,68 · 270 | 6,97 / 0,348 / 0,25 · 0,75 · 265 | 6,46 / 0,325 / 0,38 · 0,62 · 266 | 5,08 / 0,423 / 0,14 · 0,59 · 256 |

</details>

**El examen en el mapa de su foto** (decisión 26; `diagnostico_eco.py --aprendiz ppo`, el cerebro de `foto_3000000.npz` en
los 64 lugares; 256 episodios por mundo; cada uno, frente al recolector del mismo mundo). Los mundos B y C de PPO y los de
la evolución salen de fotos distintas: cada uno se compara con su recolector. La evolución, de
[#eco-diagnostico](#eco-diagnostico):

| S | Mundo (árboles / manzanas): PPO; evolución | Recolector: PPO; evolución | PPO sorteando (proporción) | PPO, salida más alta (proporción) | Evolución (proporción) | PPO sorteando: balance / mueren / giro / árboles |
|---|---|---|---|---|---|---|
| 1 | A (40 / 70; 40 / 70) | 11,33; 11,33 | 5,24 (0,46) | 0,70 (0,06) | 3,04 (0,27) | +26,61 / 0% / 0,331 / 0,11 |
|  | B (2 / 23; 11 / 29) | 4,17; 5,14 | 3,18 (0,76) | 0,10 (0,02) | 2,14 (0,42) | +6,62 / 0% / 0,386 / 0,03 |
|  | C (2 / 70; 11 / 70) | 18,88; 15,41 | 13,14 (0,70) | 0,60 (0,03) | 5,51 (0,36) | +103,19 / 0% / 0,457 / 0,02 |
| 2 | A (40 / 70; 40 / 70) | 11,33; 11,33 | 3,57 (0,32) | 0,68 (0,06) | 5,85 (0,52) | +10,11 / 0% / 0,337 / 0,19 |
|  | B (4 / 26; 7 / 30) | 4,53; 6,03 | 2,72 (0,60) | 0,17 (0,04) | 5,99 (0,99) | +2,41 / 0% / 0,332 / 0,11 |
|  | C (4 / 70; 7 / 70) | 13,51; 14,64 | 6,95 (0,51) | 0,50 (0,04) | 13,11 (0,90) | +42,80 / 0% / 0,374 / 0,12 |
| 3 | A (40 / 70; 40 / 70) | 11,33; 11,33 | 6,97 (0,61) | 0,75 (0,07) | 1,96 (0,17) | +43,48 / 0% / 0,348 / 0,25 |
|  | B (5 / 29; 3 / 24) | 5,44; 3,58 | 7,16 (1,32) | 0,27 (0,05) | 5,16 (1,44) | +42,57 / 0% / 0,390 / 0,32 |
|  | C (5 / 70; 3 / 70) | 14,91; 15,74 | 18,15 (1,22) | 0,72 (0,05) | 13,47 (0,86) | +149,26 / 0% / 0,483 / 0,38 |
| 4 | A (40 / 70; 40 / 70) | 11,33; 11,33 | 6,46 (0,57) | 0,62 (0,05) | 1,51 (0,13) | +37,43 / 0% / 0,325 / 0,38 |
|  | B (6 / 17; 7 / 28) | 2,79; 4,91 | 2,35 (0,84) | 0,15 (0,05) | 2,54 (0,52) | −0,75 / 0% / 0,420 / 0,08 |
|  | C (6 / 70; 7 / 70) | 13,30; 14,69 | 8,72 (0,66) | 0,63 (0,05) | 6,27 (0,43) | +60,67 / 0% / 0,446 / 0,14 |
| 5 | A (40 / 70; 40 / 70) | 11,33; 11,33 | 5,08 (0,45) | 0,59 (0,05) | 2,00 (0,18) | +24,29 / 0% / 0,423 / 0,14 |
|  | B (2 / 23; 7 / 31) | 3,80; 6,65 | 5,02 (1,32) | 0,14 (0,04) | 2,45 (0,37) | +22,63 / 0% / 0,496 / 0,03 |
|  | C (2 / 70; 7 / 70) | 13,62; 17,96 | 18,98 (1,39) | 0,61 (0,04) | 5,81 (0,32) | +157,97 / 0% / 0,566 / 0,14 |

- **Del mapa del examen al de su foto, PPO mejora en las cinco semillas,** frente a su recolector: en A, de 0,32 a 0,61;
  en C (cambian solo los árboles), de 0,51 a 1,39; en B, de 0,60 a 1,32. S3 y S5 comen más que el recolector en B y en C.
- **Frente a la evolución, cada uno con su regla:** PPO queda más cerca de su recolector en S1, S4 y S5 en los tres
  mundos y en S3 en A y C; la evolución, en S2 en los tres y en S3 en B.
- **PPO no se muere en ningún mundo** (0% en las 15 filas), y su balance es positivo salvo en B de S4 (−0,75). Con la
  salida más alta come del 2 al 7% del recolector en todos.

**Lo que se vio, sin criterio** (no es un diagnóstico; con los dos resultados, la fase 4 la decide Fer):
- **En la corrida, PPO aprende a no golpear el aire.** En el primer tramo golpean de 385.555 a 746.225 veces, y solo del
  4 al 7% de esos golpes dan con el hacha en un árbol; en el último, de 36.582 a 42.453, y del 83 al 90%. En el examen,
  la precisión con el hacha pasa de 0,03–0,09 en el tick 0 a 0,58–0,84 en el 3.000.000: es lo que pide la condicional, y
  lo cumple en las 5 semillas.
- **Aprende a moverse menos.** Lo que gasta en el examen en avanzar y girar (de `examen.csv`: 10 por manzana, menos el
  balance, vivir y los golpes, sobre los ticks vividos; avanzar y girar siempre cuesta 25 por 1.000 ticks) baja de 11,9 a
  14,8 por 1.000 ticks en el tick 0, a de 8,2 a 11,4 en el 100.000 y a de 4,5 a 7,3 en los 3 últimos: avanza en menos del
  37% de los ticks. La evolución con herencia gasta de 6,4 a 24,6 en sus 3 últimos. Una cuenta, no una medida: con ~265
  vivos y de 16 a 31 manzanas en el mapa, cada manzana se la come el que está cerca (lo medido en la evolución, en
  [#eco-diagnostico](#eco-diagnostico)), y avanzar siempre cuesta 2 manzanas por 1.000 ticks. En la corrida, moverse
  menos paga; en el examen, solo y con 70 manzanas que esperan, no.
- **Lo que comía en el examen del 100.000 no duró.** El primer tramo arrancó con 40 árboles y 150 manzanas, y en el
  100.000 ya quedaban de 7 a 22 árboles y de 23 a 35 manzanas. Como en la evolución (la semilla 2 después del 2.500.000,
  la 5 después del 800.000), el examen de comer baja cuando el mundo de la corrida ya es otro; con PPO pasa en el segundo
  tramo, porque la población despega enseguida.
- **Una hipótesis para la fase 4, no una conclusión:** los dos aprendices chocan con lo mismo. La corrida, talada y con
  ~250 vivos que se comen cada manzana enseguida, premia otra cosa que la que pide el examen: estar cerca, moverse poco y
  vivir en un mapa con pocos árboles. Las dos candidatas de [mejoras
  futuras](../product/mejoras_futuras.md#aparecido-en-el-diagnóstico-de-la-evolución--2026-11-28) apuntan ahí.

**Comparado con la evolución** (cada uno con su regla de examen):

| | Evolución (fase 2) | PPO (fase 3) |
|---|---|---|
| Comer: condición 1 / 2 | 1 / 3 de 5 | 2 / 0 de 5 |
| Talar: condición 1 / 2 | 0 / 3 de 5 | 0 / 5 de 5 |
| Manzanas en los 3 últimos | de 1,79 a 6,55 (salida más alta) | de 4,16 a 6,61 (sorteando) |
| Giro | de 0,424 a 0,626 | de 0,357 a 0,456 |
| En el examen, mueren | del 12 al 70% | del 0 al 0,3% |
| En el mapa de su foto (B), frente al recolector | de 0,37 a 1,44 | de 0,60 a 1,32 |
| La tanda | 10 corridas en 34 min | 5 corridas en 4 h 34 min |

<details>
<summary>SHA-256 de los CSV (la tanda, desde 669db15, y el diagnóstico en results/eco_diag_ppo/)</summary>

| Corrida | `corrida.csv` | `examen.csv` | `examen_mas_alta.csv` |
|---|---|---|---|
| `eco_s1_ppo` | `07317174fe6b685c1ffb985c05b1297936bb49f82db4a5a31874a315c4d50ec8` | `ec8206337d73dd351dcc408c365ddb0f461bfed51183c3149e2ccfdd8a025e38` | `0e66390388ce22850c9d57c94da0f4fef0fdc84c44ab754aa710b0b25e5eb05b` |
| `eco_s2_ppo` | `9c533d5243b2a79833176a96a5a8e72b462efa4d1d812d5b97a65e308a92b221` | `5d85d5c3eca743a224759a68d16f3d50dda18ea73547ef152ba46f540993afb1` | `192e323fa3d7f7c2efeb764378c1f805659f16bec217fe36b6802f3178033ee3` |
| `eco_s3_ppo` | `82df05294c885ef95d13c63b80d848153f7d61c368471e763067ddd8eb23b302` | `8e43312dd3f7f091f2eabda769b25391772d462c8f5d4b534f2d27456d698ed1` | `f5669e482441d79e80ad9352a6f61161d2323d00797ac936980323d6d37ab1cc` |
| `eco_s4_ppo` | `7b06de416c89bd5567673e3df10d49167aa0bd4d2dfda41f51f8046d2023048b` | `20149f9a31a98393ab092e94f6f4f77a7b8daf4beb97d46e68ab0c20f10c31bb` | `49eea1b7d6a9a3e1bfcefd52f87494349855102f07a7fe88a6315e09d56f6be0` |
| `eco_s5_ppo` | `551825f46d8f626b0927cb203e6b5977146ae4f573b9fc9ec7ca4d143b272c5b` | `0434733e0bfd67eee0e301c8fd8e3ff1126acd69e20b136b79f554d829ed5920` | `f860fe2ae4e5168966dc87c5285ade2f004ebcb1779bab5307043f9a90f6e7c0` |

| Archivo del diagnóstico | Filas | SHA-256 |
|---|---|---|
| `b_episodios.csv` | 19.200 | `3508b339d154c079ccc74b65eea2ae76a128ba65275bc449ba55d8f9e8429e5e` |
| `b_resumen.csv` | 75 | `46e121c6a530cd1b0c47b3586ae9dac9b0043e029db775e97065f6a5a50638e2` |

</details>

### Lo que decidió Fer

Se le presentaron a Fer tres caminos para la fase 4 (decisión 23), con sus contras:
1. **Seguir con PPO, un cambio por vez** (la recomendada): PPO quedó más cerca en lo que el criterio no cuenta (solo, en
   el examen, no se muere; cumple la condicional de talar en 5 de 5; en el examen del 100.000 comía con los números del
   criterio en 4 de 5 antes de adaptarse a la corrida). Lo medido apunta al mundo de la corrida, que premia otra cosa que
   el examen. Contra: cada tanda de PPO tarda ~4,5 h.
2. **Seguir con la evolución y el mismo tipo de cambio:** tandas de ~35 min y el giro en 3 de 5. Contras: llega al 6,0
   en 1 de 5, y sola en el examen se muere del 12 al 70%.
3. **Cerrar el spec** con "No aprendido" en los dos. Contra: el spec del puzzle no arranca, porque la prueba chica no
   pasó.

**Fer eligió la 1 el 2026-11-29** (la decisión 28 del spec). Las ramas no cambian: comer y talar, "No aprendido", con la
evolución ([#eco-evolucion](#eco-evolucion)) y con PPO. El cambio de la primera vuelta lo propone la sesión siguiente, con
lo medido; las candidatas, en [mejoras
futuras](../product/mejoras_futuras.md#aparecido-en-el-diagnóstico-de-la-evolución--2026-11-28).

<a id="eco-pilotos"></a>
## PPO en el núcleo nuevo: los pilotos de la primera vuelta (2026-11-30, fase 4)

**La pregunta** (sesión 8 del spec [Un ecosistema que aprenda solo](../specs/active/ECOSISTEMA_SOLO.md), decisión 28):
de las dos candidatas de [mejoras
futuras](../product/mejoras_futuras.md#aparecido-en-el-diagnóstico-de-la-evolución--2026-11-28), ¿cuál mueve el mundo de
la corrida y el examen? Son pilotos, sin criterio: una semilla y 300.000 ticks, para proponer el cambio con el número
(LEC-033), no para leer un criterio.

**Cómo.** Desde `099b186` (el commit de la sesión 7), un script descartable, fuera de git, llama a `corrida.correr(1,
ticks=300_000, salida=..., p=ParametrosEco()._replace(...), aprendiz="ppo")` con un solo parámetro cambiado. Las tres
corridas (los dos pilotos y el control) anduvieron a la vez, de las 08:39:40 a las 09:07:07.

| Piloto | El cambio | El valor, razonado (no medido) | Carpeta |
|---|---|---|---|
| Que buscar pague | `techo=150` (hoy 400) | PPO vive en ~265 sin llegar al techo, así que solo actúa uno menor; con 150, ~1,8 veces más comida por cabeza | `results/eco_piloto_techo150/` |
| Que el mapa no se tale entero | `rebrote=100` (hoy 300 ticks) | Con ~0,115 cortes por tick, ~35 de los 40 árboles están cortados (L = λW); con 100, del orden de 12, si no cortan más | `results/eco_piloto_rebrote100/` |

**Los controles:**
- el script, sin `_replace` y con 20.000 ticks (`results/eco_piloto_control/`), da los tres SHA-256 de la sesión 6
  ([#eco-ppo-codigo](#eco-ppo-codigo)): `2e0e31a5…`, `b025bfbf…` y `ab5c7730…`;
- con `techo=150`, el examen del tick 0 (las 256 filas de `examen.csv` y las de `examen_mas_alta.csv`) es byte a byte el
  de la semilla 1 de la sesión 7: el techo no toca el examen ni el cerebro inicial, y el piso de LEC-040 (el cerebro al
  azar, sorteando) es el ya medido;
- con `rebrote=100`, el examen del tick 0 ya es otro (1,1836 manzanas contra 1,1914): **el examen usa los parámetros de
  la corrida** (`mundo.p`), así que ahí los árboles talados también vuelven a los 100 ticks. Con otro script descartable,
  el cerebro del 300.000 del piloto, en el examen del spec (`rebrote=300`), da 4,70 manzanas, un giro de 0,377 y 0,31
  árboles, contra 4,65, 0,376 y 0,29 en el suyo (controlado: con `rebrote=100` da su fila del 300.000). Para este
  cerebro la diferencia es chica, pero un flag del rebrote tendría que dejar el examen como está;
- la cuenta de lo que gasta en moverse ([#eco-ppo](#eco-ppo), "Lo que se vio"), sobre los CSV de la sesión 7, da sus
  números: de 11,9 a 14,8 por 1.000 ticks en el tick 0, de 8,2 a 11,4 en el 100.000 y de 4,5 a 7,3 examen por examen en
  los 3 últimos.

**Lo que dio.** El examen, sorteando, como lo lee el criterio: las manzanas y los árboles por 1.000 ticks, lo que gasta
en moverse por 1.000 ticks vividos y los episodios en que muere, de 256. El mundo, en el tick del examen; los cortes y
los nacimientos, del tramo de 100.000 que termina ahí. La referencia son los primeros 300.000 ticks de la semilla 1 de la
sesión 7 (`results/eco_s1_ppo/`). En el tick 0, las tres dan 1,19 manzanas (`rebrote=100`, 1,18), un giro de 0,306 y
0,06 árboles, con 236 de 256 episodios muertos.

| Tick | Corrida | Manzanas | Giro | Árboles | Gasto en moverse | Balance | Mueren | Vivos | Energía | Árboles en pie | Manzanas en el mapa | Cortados | Nacimientos |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 100.000 | referencia | 4,60 | 0,442 | 0,23 | 8,58 | −16,32 | 121 | 249 | 84,4 | 9 | 28 | 8.908 | 7.425 |
| | `techo=150` | 5,06 | 0,382 | 0,35 | 12,28 | −13,61 | 158 | 150 | 124,6 | 16 | 36 | 8.694 | 5.024 |
| | `rebrote=100` | 3,07 | 0,512 | 0,28 | 8,68 | −28,65 | 217 | 365 | 84,4 | 17 | 18 | 21.384 | 9.935 |
| 200.000 | referencia | 3,11 | 0,331 | 0,26 | 9,44 | −23,30 | 124 | 260 | 84,2 | 10 | 27 | 10.581 | 8.428 |
| | `techo=150` | 10,19 | 0,413 | 0,79 | 11,54 | +43,91 | 46 | 150 | 140,0 | 10 | 34 | 9.865 | 4.990 |
| | `rebrote=100` | 3,93 | 0,424 | 0,30 | 8,51 | +2,00 | 7 | 348 | 88,4 | 16 | 21 | 26.610 | 11.966 |
| 300.000 | referencia | 8,42 | 0,414 | 0,55 | 11,08 | +47,17 | 13 | 248 | 85,2 | 7 | 22 | 10.276 | 8.437 |
| | `techo=150` | 11,19 | 0,447 | 0,92 | 10,75 | +61,42 | 20 | 150 | 135,0 | 7 | 38 | 10.342 | 5.002 |
| | `rebrote=100` | 4,65 | 0,376 | 0,29 | 7,28 | +14,63 | 6 | 348 | 86,1 | 15 | 23 | 26.373 | 12.050 |

- **`techo=150` mueve el examen y la comida por cabeza, no el mapa.** Llega al techo antes del 100.000 y se queda en 150:
  nacen tantos como mueren de vejez (~5.000 por tramo). La energía promedio sube de ~85 a 125–140, y en el mapa quedan de
  34 a 38 manzanas (la referencia, de 22 a 28). El mapa sigue talado: de 7 a 16 árboles en pie (la referencia, de 7 a
  10). En los exámenes del 200.000 y del 300.000 come 10,19 y 11,19 manzanas (el recolector, 11,33), gira 0,413 y 0,447
  y tala 0,79 y 0,92 árboles. No aprende a moverse menos: gasta de 10,8 a 12,3, como el cerebro al azar (11,9).
- **`rebrote=100` da más árboles y más agentes, y menos comida por cabeza.** Quedan de 15 a 17 árboles en pie, no los ~28
  de la cuenta: talan 2,6 veces más (~26.000 por tramo, ~26 cortados a la vez). La población sube a 348–365 y en el mapa
  quedan de 18 a 23 manzanas. El examen baja: de 3,07 a 4,65 manzanas, y gasta en moverse de 7,3 a 8,7, menos que la
  referencia.
- **Cuánto pesa una semilla.** En la sesión 7, el promedio de 3 exámenes seguidos (9 ventanas que no se pisan, del
  300.000 al 2.900.000) varía entre ventanas con un desvío de 0,45 (S2) a 2,03 (S1) manzanas; el examen solo, de 1,01 a
  2,20. S1 va de 3,27 a 9,09 entre ventanas, y su examen solo, de 2,15 a 10,85. Los 10,19 y 11,19 de `techo=150` quedan
  por encima de todas las ventanas de S1, pero son dos exámenes de una semilla.
- **El tiempo:** con las tres a la vez, `techo=150` tardó 1.001 s y `rebrote=100`, 1.641 s; la referencia, en la tanda
  de 5 a la vez, 1.368 s hasta el 300.000. Cada actualización de `techo=150` tiene 38.400 transiciones (150 × 256),
  contra ~64.000 de la referencia y ~90.000 de `rebrote=100`.

**La propuesta a Fer.** Cambiar el mundo es un desvío del spec: lo elige Fer (decisión 24), y queda como decisión 29.
1. **`techo=150`** (la recomendada): es la única que movió el examen, y hacia donde apunta la hipótesis de
   [#eco-ppo](#eco-ppo): con más comida por cabeza, moverse paga y no aprende a quedarse quieto. Contras: cambia la
   decisión 10 (el techo de 400) y frena en 150 el endurecimiento por la población (decisión 12); el mapa sigue talado,
   así que el examen sigue siendo otro mundo que el de la corrida (LEC-037); son una semilla y dos exámenes; y cada
   actualización tiene ~40% menos transiciones. A favor: la tanda tardaría de 3 a 4 h (estimado con el piloto), no 4,5.
2. **`rebrote=100`:** deja más árboles en pie, pero la población crece y cada uno come menos; el examen bajó. Además, el
   flag tendría que separar el rebrote de la corrida del del examen.
3. **Ninguna, todavía:** otro piloto (por ejemplo, otro techo, o los dos cambios juntos) antes de elegir.

**Fer eligió `techo=150` el 2026-11-30** (la decisión 29 del spec), y que la tanda se lea con los criterios 15 y 16
contra una línea base nueva con el mismo techo, con la tanda de la sesión 7 al lado, sin criterio (abajo,
[#eco-ppo-vuelta1](#eco-ppo-vuelta1)). Entra como `--techo N` de `ecosistema.py`: los valores por defecto no cambian
(`--semilla 1 --ticks 20000 --sin-examen` sigue dando `be67aaea…`).

<details>
<summary>SHA-256 de los pilotos (desde 099b186, con el script descartable)</summary>

| Corrida | `corrida.csv` | `examen.csv` | `examen_mas_alta.csv` |
|---|---|---|---|
| `eco_piloto_control` (20.000 ticks) | `2e0e31a57bd999f77a97e6849981be47f8cdd99931ba723984b6dd52a56f7fa7` | `b025bfbf551e2cb46a355319cb87dd89234ef94fbc2fe32f247a8b619f147e1e` | `ab5c7730696ff8fff30080307914289daf3aa2612cce48d94efd8f48e298ccff` |
| `eco_piloto_techo150` | `efabfac18dd02a9e07517510b6c7c579b7a74b9a794781a74ce9b0d0fbcc59bd` | `4b608925e928b1e75c1b7d706315a848d775bd051fccbf03a2c96c63d1034d55` | `5c9ada4144ac4ba522b5ef7af460fb7926c8f1ec8a3a73eee72823b2c8309737` |
| `eco_piloto_rebrote100` | `4ce8ddeeaa90412d1e27102541de739151e0f24d08d6e0448eae201bdf1a8666` | `a0315906554382b55b4b2406b782627f455db9d27943786aa7f5bbb6c3430701` | `9ebbc2e572a062fe1ad4b7bc1c8c926f77a35ab8dc930934083e4a99777198c7` |

</details>

<a id="eco-ppo-vuelta1"></a>
## PPO en el núcleo nuevo: la primera vuelta, con el techo en 150 (2026-11-30, fase 4)

**La pregunta** (la fase 4 del spec [Un ecosistema que aprenda solo](../specs/active/ECOSISTEMA_SOLO.md), decisiones 28
y 29): con el techo en 150 vivos, ¿aprende PPO a comer y a talar, contra el mismo ecosistema sin herencia con el mismo
techo? Cualquier rama es un resultado válido (LEC-034). Cambia una sola cosa contra la tanda de la sesión 7
([#eco-ppo](#eco-ppo)): el techo (LEC-019).

**El criterio, escrito antes de lanzar la tanda.** Es el de "Los criterios" del spec (decisiones 15 y 16), el mismo de
[#eco-ppo](#eco-ppo), con los números de `src/eco/parametros.py` (`criterio_*`), que no cambian:
- PPO se examina **sorteando** (decisión 27): el criterio se lee en `examen.csv`, y `examen_mas_alta.csv` se informa sin
  criterio. Cada examen de PPO es el cerebro compartido en los 64 lugares de los 4 mapas: 768 episodios en los 3 últimos
  (2.800.000, 2.900.000 y 3.000.000);
- **la línea base es nueva:** el ecosistema sin herencia con el mismo techo (`--sin-herencia --techo 150`), examinado
  con la salida más alta, como decide en su corrida. Con ~22 vivos (en la fase 2, de 20 a 100), nunca llega a 150: su
  mundo tiene las mismas reglas que el de la fase 2, y cambia su azar (`Mundo.paso` sortea `3 × techo` uniformes por
  tick). La de la fase 2 no se usa para el criterio;
- cada comparación es contra la línea base de la misma semilla, y las dos condiciones de cada criterio se cuentan por
  separado. "4 de 5" sale por azar el 19% de las veces, y los mínimos son la protección (LEC-018).

**Comer aprendido** (decisión 15):
1. en 4 de 5 semillas, `examen_manzanas` es al menos el doble que el de la línea base (2,0) y al menos 6,0 por 1.000
   ticks (el 53% del recolector, que dio 11,33);
2. en 4 de 5 semillas, `examen_giro` es al menos 0,50 y mayor que el de la línea base. Una semilla cuenta si cada una de
   sus dos corridas tiene al menos 500 ticks con una manzana a un costado en esos 3 exámenes; si no, no cumple.

| Resultado | Rama |
|---|---|
| 1 y 2 | **Comer aprendido.** |
| 1 sin 2 | No aprendido: come más sin ir a buscar la comida (lo que pasó en v1). |
| 2 sin 1 | No aprendido: gira hacia la comida, pero no come lo pedido. |
| Ni 1 ni 2 | No aprendido. |

**Talar aprendido** (decisión 16):
1. en 4 de 5 semillas, `examen_arboles` es mayor que el de la línea base y al menos 1,0 por 1.000 ticks (el talador da
   7,52);
2. la condicional, en 4 de 5 semillas: `examen_precision` es al menos 0,50, con al menos 30 golpes con el hacha en esos 3
   exámenes de la corrida de PPO (si no, no cumple). Contra un número fijo: la línea base casi no tiene el hacha.

| Resultado | Rama |
|---|---|
| 1 y 2 | **Talar aprendido.** |
| 1 sin 2 | No aprendido: tala golpeando en todos lados (lo de v1, LEC-034). |
| 2 sin 1 | No aprendido: golpea bien, pero tala poco. |
| Ni 1 ni 2 | No aprendido. |

**El piso, escrito antes (LEC-040).** PPO sortea y la línea base usa la salida más alta: "el doble que la línea base" y
"un giro mayor" los cumplía el cerebro al azar de PPO en el tick 0 de la sesión 7, en las 5 semillas. El techo no toca el
examen ni el cerebro inicial (en el piloto, el tick 0 de la semilla 1 salió byte a byte el de la sesión 7), así que el
piso es el ya medido: sorteando al azar, S1 come 1,19 manzanas por 1.000 ticks; S2, 3,61; S3, 4,53; S4, 1,61; y S5,
4,12; gira hacia la manzana de 0,306 a 0,330 y tala de 0,06 a 0,40 árboles. En S2, S3 y S5, el 6,0 es de 1,3 a 1,7
veces ese piso: en comer, la protección firme es el giro de 0,50; en talar, el mínimo de 1,0 y la condicional. **El
control:** el tick 0 de cada semilla de la tanda (su fila de `corrida.csv` y los 256 episodios de cada examen) tiene que
dar el de la sesión 7; si no, la lectura lo dice y mide el piso de nuevo. La lectura informa cada semilla contra su piso.

**Al lado, sin criterio: la tanda de la sesión 7** (decisión de Fer: la anterior se informa, no decide). Por semilla, en
los 3 últimos: las manzanas, el giro, los árboles y la precisión, con y sin el techo en 150; el mismo examen, las mismas
semillas y el mismo aprendiz. Medido antes (en [#eco-pilotos](#eco-pilotos)): en la sesión 7, el promedio de 3 exámenes
seguidos varía entre ventanas con un desvío de 0,45 (S2) a 2,03 (S1) manzanas, así que una diferencia de ese tamaño en
una semilla no dice nada sola.

**Se informa, sin criterio:** `examen_mas_alta.csv`, con la misma cuenta; la curva de los 31 exámenes por semilla; la
población, los nacimientos, los inmigrantes y las muertes por causa, la energía, los árboles en pie y los cortados en la
corrida, las manzanas en el mapa, `examen_hacha`, `examen_balance`, las muertes en el examen y lo que gasta en moverse
(la cuenta de [#eco-ppo](#eco-ppo)); y el examen en el mapa de su foto (decisión 26: el cerebro de `foto_3000000.npz` en
los mundos A, B y C del diagnóstico, sorteando y con la salida más alta).

**Las tandas.** Desde `main` en el commit de la sesión 8, sin tocar `src/eco/` ni `ecosistema.py` mientras andan:
primero la línea base, después PPO.

| Qué | La línea base | PPO |
|---|---|---|
| El script (fuera de git) | `results/eco_tanda_v1_base/tanda.sh` | `results/eco_tanda_v1/tanda.sh` |
| Cada corrida | `.venv/Scripts/python.exe -u ecosistema.py --sin-herencia --techo 150 --semilla S` | `.venv/Scripts/python.exe -u ecosistema.py --aprendiz ppo --techo 150 --semilla S` |
| Las carpetas | `results/eco_s<S>_evolucion_sin_herencia_techo150/` | `results/eco_s<S>_ppo_techo150/` |
| El fin | `fin.txt` de su carpeta: cuántos `log.txt` dicen `Fin: 3000000 ticks`, de 5 (LEC-017) | ídem |
| Estimado | ~450 s cada una, las 5 a la vez | de 3 a 4 h, las 5 a la vez (con el piloto: 1.001 s cada 300.000 con tres a la vez) |

**La lectura** (en la sesión siguiente): `python mediciones/analizar_eco.py --aprendiz ppo --tanda
results/eco_s{s}_ppo_techo150 --base results/eco_s{s}_evolucion_sin_herencia_techo150` (el criterio) y lo mismo con
`--examen examen_mas_alta.csv` (informado). **El control de la tanda:** los primeros 300.000 ticks de la semilla 1 (las
filas de `corrida.csv` y los episodios de los dos exámenes) tienen que dar, byte a byte, los del piloto
`results/eco_piloto_techo150/` (el mismo código de la corrida y el mismo `p`, por el script en lugar del comando).

### Lo que ya corrió (sesión 8)

- **La línea base,** desde `32da84f`: de las 09:59:35 a las 10:06:14 (de 393 a 399 s cada una), `fin.txt` 5 de 5, cada
  `corrida.csv` con sus 31 filas. Ninguna llegó al techo: 100 vivos como máximo (los del comienzo) y 22,6 en promedio,
  como en la fase 2.
- **La tanda de PPO,** desde `32da84f`, lanzada a las 10:06:29. **El control del piso**, ya hecho: en las 5 semillas, el
  tick 0 (la fila de `corrida.csv` y los 256 episodios de `examen.csv` y de `examen_mas_alta.csv`) es byte a byte el de
  la sesión 7. El piso de LEC-040 es el escrito arriba.

<details>
<summary>SHA-256 de la línea base (desde 32da84f)</summary>

| Corrida | `corrida.csv` | `examen.csv` |
|---|---|---|
| `eco_s1_evolucion_sin_herencia_techo150` | `04288b662fdc14c397633f380da2b5eef19acf20ece550fabf619a99899097bb` | `2456156ac1273c736a59db22991ecaf54089b48bc3239b9606df75e51b865eb5` |
| `eco_s2_evolucion_sin_herencia_techo150` | `12db40b45fcfe70f58f8ab1c88104e383dd68c34c2da74019cafe0dede8890db` | `acfbc31861b720efcfe1f5f85e17974391424af23c9a002c23f7d581b951cc3b` |
| `eco_s3_evolucion_sin_herencia_techo150` | `f60c7a72be50134cf14f70cef7786f343502d055a96e02505b7d770a158b6979` | `85e03aabb57a39e1fbbe84026962f45fb1ad4703013a2449825b1867d03f46dd` |
| `eco_s4_evolucion_sin_herencia_techo150` | `6965eae0626b0c6a22e230fd2660f3aa9e2a5130ed12bf2eae46c05102e4898d` | `d8c52fa36466858d9482177b450ae2f451af5c0c652d0090ab1c8c53dd9627d7` |
| `eco_s5_evolucion_sin_herencia_techo150` | `d9c9e835c65d001a3dad05820de0e42047c47ef93128d039539d7c2d0b202d54` | `3129e1d5a9a0af36a03e18ec156e1f86898316443c0fb39da141197c969d1f13` |

</details>

### Lo que dio (sesión 9)

La tanda anduvo de las 10:06:29 a las 13:18:16: **3 h 12 min** (el estimado, de 3 a 4 h), de 11.448 a 11.505 s cada
corrida. `fin.txt`: 5 de 5, cada `corrida.csv` con sus 31 filas. Los controles:
- los primeros 300.000 ticks de la semilla 1 (las 4 filas de `corrida.csv` y los 1.024 episodios de `examen.csv` y de
  `examen_mas_alta.csv`) dan, byte a byte, los del piloto `results/eco_piloto_techo150/`: el comando corre lo mismo que
  el script del piloto;
- el tick 0 de las 5 semillas, byte a byte el de la sesión 7 (sesión 8): el piso es el escrito;
- el script descartable de lo informado (fuera de git), corrido sobre la tanda de la sesión 7, da sus números ya
  publicados ([#eco-ppo](#eco-ppo) y [#eco-pilotos](#eco-pilotos)): las cuentas de la corrida, la curva, lo que gasta en
  moverse y el desvío entre ventanas;
- el diagnóstico con `--tanda` (nuevo en esta sesión, abajo) apuntado a `results/eco_s{s}_ppo` da los dos CSV de la
  sesión 7 byte a byte (`3508b339…` y `46e121c6…`), y en la tanda nueva el mundo A da las 256 filas de `examen.csv` y de
  `examen_mas_alta.csv` del tick 3.000.000 en las 5 semillas.

**La lectura** (`analizar_eco.py --aprendiz ppo --tanda results/eco_s{s}_ppo_techo150 --base
results/eco_s{s}_evolucion_sin_herencia_techo150`: `examen.csv`, sorteando, 768 episodios por semilla en los exámenes
de 2.800.000, 2.900.000 y 3.000.000; la línea base, con la salida más alta). Todas las corridas pasan los 500 ticks con
una manzana a un costado, y las de PPO, los 30 golpes con el hacha.

| S | Manzanas: PPO / base | Giro (costado): PPO / base | Árboles: PPO / base | Precisión (golpes con el hacha) | Comer 1 | Comer 2 | Talar 1 | Talar 2 |
|---|---|---|---|---|---|---|---|---|
| 1 | 8,49 / 0,29 | 0,467 (296.663) / 0,135 (220.295) | 0,37 / 0,00 | 0,707 (2.827) | sí | no | no | sí |
| 2 | 10,32 / 0,24 | 0,477 (316.633) / 0,092 (240.594) | 0,81 / 0,00 | 0,726 (5.774) | sí | no | no | sí |
| 3 | 14,70 / 0,25 | 0,514 (374.674) / 0,123 (236.354) | 1,14 / 0,00 | 0,692 (8.744) | sí | sí | sí | sí |
| 4 | 8,61 / 0,29 | 0,501 (367.523) / 0,164 (223.420) | 0,55 / 0,00 | 0,722 (3.925) | sí | sí | no | sí |
| 5 | 9,90 / 0,27 | 0,472 (336.084) / 0,185 (239.835) | 0,70 / 0,00 | 0,666 (5.423) | sí | no | no | sí |

- **Comer: la condición 1 en 5 de 5 y la 2 en 2 de 5 → 1 sin 2 → No aprendido: come más sin ir a buscar la comida.**
  Comen de 8,49 a 14,70 manzanas por 1.000 ticks: las 5 pasan el 6,0, y S3 come más que el recolector (11,33). Giran
  hacia la manzana de 0,467 a 0,514: S3 y S4 llegan al 0,50; S1, S2 y S5 quedan de 0,023 a 0,033 abajo.
- **Talar: la condición 1 en 1 de 5 y la 2 en 5 de 5 → 2 sin 1 → No aprendido: golpea bien, pero tala poco.** Aciertan
  del 67 al 73% de los golpes con el hacha y talan de 0,37 a 1,14 árboles por 1.000 ticks: solo S3 llega al 1,0.

**Contra el piso, escrito antes (LEC-040):** el cerebro al azar de cada semilla en el tick 0, sorteando (un examen de 256
episodios contra los 3 últimos, sin criterio).

| S | Manzanas: tick 0 / 3 últimos | Giro: tick 0 / 3 últimos | Árboles: tick 0 / 3 últimos |
|---|---|---|---|
| 1 | 1,19 / 8,49 | 0,306 / 0,467 | 0,06 / 0,37 |
| 2 | 3,61 / 10,32 | 0,327 / 0,477 | 0,28 / 0,81 |
| 3 | 4,53 / 14,70 | 0,319 / 0,514 | 0,40 / 1,14 |
| 4 | 1,61 / 8,61 | 0,330 / 0,501 | 0,15 / 0,55 |
| 5 | 4,12 / 9,90 | 0,327 / 0,472 | 0,28 / 0,70 |

Comen de 2,4 a 7,1 veces lo de su cerebro al azar (en S2, S3 y S5, donde el 6,0 era de 1,3 a 1,7 veces el piso, de 2,4
a 3,2), giran hacia la manzana de 0,145 a 0,195 más y talan de 2,5 a 6,2 veces más. En la sesión 7, comían de 1,15 a
4,3 veces el piso y giraban de 0,04 a 0,13 más.

**Al lado, sin criterio: la tanda de la sesión 7** (el mismo examen, las mismas semillas y el mismo aprendiz; cambia el
techo). Los 3 últimos, sesión 7 / techo 150:

| S | Manzanas | Giro | Árboles | Precisión |
|---|---|---|---|---|
| 1 | 5,10 / 8,49 | 0,357 / 0,467 | 0,12 / 0,37 | 0,773 / 0,707 |
| 2 | 4,16 / 10,32 | 0,372 / 0,477 | 0,23 / 0,81 | 0,847 / 0,726 |
| 3 | 6,61 / 14,70 | 0,366 / 0,514 | 0,25 / 1,14 | 0,666 / 0,692 |
| 4 | 6,23 / 8,61 | 0,369 / 0,501 | 0,29 / 0,55 | 0,678 / 0,722 |
| 5 | 5,34 / 9,90 | 0,456 / 0,472 | 0,20 / 0,70 | 0,713 / 0,666 |

Comen de 2,38 a 8,09 más (en la sesión 7, el promedio de 3 exámenes variaba entre ventanas con un desvío de 0,45 a 2,03,
según la semilla: cada diferencia es de 1,7 a 13,7 veces el desvío de su semilla). El giro sube de 0,105 a 0,148 en S1
a S4 (de 2,4 a 3,5 veces el desvío de su semilla, de 0,030 a 0,045) y 0,016 en S5, que queda en el ruido. Los árboles,
de 0,25 a 0,89 más. La precisión cambia de −0,12 a +0,04.

**Cuánto varía entre ventanas** (como en [#eco-pilotos](#eco-pilotos): el promedio de 3 exámenes seguidos en 9
ventanas que no se pisan, del 300.000 al 2.900.000, con la cuenta del criterio). El giro está en el umbral:

| S | Manzanas: desvío (de … a …) | Giro: desvío (de … a …) · ventanas con 0,50 o más | Árboles: desvío (de … a …) · ventanas con 1,0 o más |
|---|---|---|---|
| 1 | 1,76 (5,62 a 11,06) | 0,051 (0,416 a 0,577) · 2 de 9 | 0,16 (0,33 a 0,80) · 0 de 9 |
| 2 | 2,32 (7,43 a 14,79) | 0,031 (0,432 a 0,534) · 3 de 9 | 0,15 (0,54 a 1,06) · 1 de 9 |
| 3 | 4,09 (4,92 a 17,76) | 0,055 (0,381 a 0,542) · 5 de 9 | 0,27 (0,34 a 1,21) · 1 de 9 |
| 4 | 1,96 (5,83 a 12,80) | 0,051 (0,424 a 0,566) · 5 de 9 | 0,17 (0,39 a 0,97) · 0 de 9 |
| 5 | 1,08 (6,81 a 10,61) | 0,016 (0,428 a 0,473) · 0 de 9 | 0,08 (0,49 a 0,78) · 0 de 9 |

Ventana por ventana, las manzanas llegan al 6,0 en 4 o 5 semillas de 5 en las 9; el giro llega al 0,50 en 0, 1, 1, 2,
2, 1, 2, 4 y 2 semillas (en 4 de 5 solo en la del 2.400.000 al 2.600.000), y los árboles al 1,0, en 0 o 1. La condición
1 de comer es firme; la 2, una ventana más o menos la cambia. En la sesión 7, el giro llegaba al 0,50 en 2 de 45
ventanas (las dos de S5).

**Con la salida más alta** (`analizar_eco.py ... --examen examen_mas_alta.csv`, sin criterio): comen de 1,28 a 2,02 y
giran de 0,184 a 0,460 (S1 1,28 / 0,184; S2 2,02 / 0,354; S3 1,59 / 0,287; S4 1,49 / 0,460; S5 1,75 / 0,284); talan de
0,01 a 0,12, con una precisión de 0,039 a 0,381. Ninguna condición, en ninguna semilla. En la sesión 7 comían de 0,67 a
0,76.

**Se informa, sin criterio** (las cuentas, de la corrida entera; `examen_hacha`, `examen_balance` y las muertes en el
examen, de sus 3 últimos exámenes). Al lado, la sesión 7 (de [#eco-ppo](#eco-ppo)):

| S | Tanda | Vivos al final | Nacimientos | Inmigrantes | Muertes: hambre / vejez | Energía al final | Árboles cortados | Con el hacha al final | `examen_hacha` | `examen_balance` | En el examen, mueren |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | techo 150 | 150 | 150.017 | 0 | 237 / 149.730 | 140,0 | 326.989 | 47 | 0,077 | +52,60 | 2 de 768 (0%) |
| 1 | sesión 7 | 272 | 259.112 | 0 | 349 / 258.591 | 90,0 | 335.949 | 99 | 0,027 | +24,98 | 2 de 768 (0%) |
| 2 | techo 150 | 150 | 150.090 | 0 | 273 / 149.767 | 142,5 | 332.911 | 64 | 0,121 | +69,81 | 2 de 768 (0%) |
| 2 | sesión 7 | 270 | 259.671 | 0 | 276 / 259.225 | 86,1 | 338.624 | 81 | 0,040 | +15,88 | 1 de 768 (0%) |
| 3 | techo 150 | 150 | 150.076 | 0 | 243 / 149.783 | 138,4 | 331.392 | 78 | 0,206 | +112,05 | 0 de 768 (0%) |
| 3 | sesión 7 | 265 | 259.330 | 0 | 498 / 258.667 | 87,8 | 341.465 | 100 | 0,069 | +39,86 | 0 de 768 (0%) |
| 4 | techo 150 | 150 | 150.019 | 0 | 250 / 149.719 | 140,1 | 332.893 | 58 | 0,085 | +54,55 | 6 de 768 (1%) |
| 4 | sesión 7 | 266 | 259.262 | 0 | 367 / 258.729 | 86,9 | 335.031 | 100 | 0,072 | +35,76 | 2 de 768 (0%) |
| 5 | techo 150 | 150 | 150.041 | 0 | 162 / 149.829 | 125,3 | 331.791 | 74 | 0,126 | +66,78 | 0 de 768 (0%) |
| 5 | sesión 7 | 256 | 259.744 | 0 | 351 / 259.237 | 92,5 | 338.346 | 98 | 0,040 | +26,61 | 0 de 768 (0%) |

- **La población llega a 150 antes del 100.000 y no se mueve de ahí:** nacen ~5.000 por tramo, tantos como mueren de
  vejez, y de hambre mueren de 162 a 273 por corrida. La energía en la corrida, de 120 a 149 desde el 300.000 (en la
  sesión 7, de 82 a 94).
- **El mapa sigue talado:** de 1 a 8 árboles en pie en los 3 últimos exámenes (desde el 300.000, de 1 a 15), con de 31 a
  45 manzanas en el mapa (en la sesión 7, de 2 a 10 árboles y de 16 a 31 manzanas). Cortan de 326.989 a 332.911 árboles
  por corrida, casi lo mismo que con ~265 vivos. Una cuenta, no una medida: con ~0,11 cortes por tick y ~5 en pie, cada
  árbol que vuelve dura en pie del orden de 50 ticks (L = λW).
- **En el examen, solos, no se mueren:** de 0 a 6 episodios de 768, con un balance de +52,6 a +112,1 por 1.000 ticks
  (en la sesión 7, de +15,9 a +39,9).
- **No aprende a moverse menos:** lo que gasta en avanzar y girar en el examen (la cuenta de [#eco-ppo](#eco-ppo)) da de
  7,7 a 13,4 por 1.000 ticks vividos, examen por examen, en los 3 últimos; el cerebro al azar, de 11,9 a 14,8, y la
  sesión 7, de 4,5 a 7,3. Es lo que proponía la hipótesis de [#eco-ppo](#eco-ppo): con más comida por cabeza, moverse
  paga.
- **Con el hacha tala; ir a buscarla no lo aprende.** En las 5 semillas, el cerebro entrenado agarra el hacha en menos
  episodios que su cerebro al azar del tick 0, aunque en más que en la sesión 7; el que la agarra tala de 9,6 a 13,4
  árboles en el episodio de 2.000 ticks (el cerebro al azar, de 1,3 a 2,9; el talador da 7,52 por 1.000 ticks, ~15 por
  episodio). Lo que limita `examen_arboles` es llegar al hacha.

| S | Agarran el hacha: tick 0 / 3 últimos (sesión 7) | Árboles por episodio con el hacha: tick 0 / 3 últimos | El tick en que la agarra, promedio en los 3 últimos |
|---|---|---|---|
| 1 | 0,090 / 0,077 (0,027) | 1,30 / 9,64 | 613 |
| 2 | 0,207 / 0,121 (0,040) | 2,68 / 13,37 | 450 |
| 3 | 0,297 / 0,206 (0,069) | 2,70 / 11,05 | 552 |
| 4 | 0,102 / 0,085 (0,072) | 2,88 / 12,97 | 529 |
| 5 | 0,293 / 0,126 (0,040) | 1,91 / 11,05 | 490 |

**La curva de los 31 exámenes** (sorteando: `examen_manzanas` / `examen_giro` / `examen_arboles` · con la salida más alta:
manzanas · los vivos en la corrida). **No baja después del primer tramo,** como bajaba en la sesión 7: desde el 300.000
va de 3,23 a 22,19 manzanas de un examen a otro, sin tendencia salvo en S3. Del promedio de los exámenes de 300.000 a
1.600.000 al de 1.700.000 a 3.000.000, las manzanas cambian de −1,78 a +4,54 (S3) y el giro, de −0,012 a +0,084 (S3).

<details>
<summary>La curva, examen por examen</summary>

| Tick | S1 | S2 | S3 | S4 | S5 |
|---|---|---|---|---|---|
| 0 | 1,19 / 0,306 / 0,06 · 0,08 · 100 | 3,61 / 0,327 / 0,28 · 0,21 · 100 | 4,53 / 0,319 / 0,40 · 0,14 · 100 | 1,61 / 0,330 / 0,15 · 0,08 · 100 | 4,12 / 0,327 / 0,28 · 0,15 · 100 |
| 100.000 | 5,06 / 0,382 / 0,35 · 1,34 · 150 | 10,27 / 0,521 / 0,62 · 2,66 · 150 | 5,63 / 0,509 / 0,42 · 1,79 · 150 | 17,33 / 0,540 / 1,42 · 3,35 · 150 | 6,86 / 0,382 / 0,49 · 1,41 · 150 |
| 200.000 | 10,19 / 0,413 / 0,79 · 1,62 · 150 | 22,70 / 0,514 / 1,79 · 2,38 · 150 | 8,54 / 0,529 / 0,72 · 1,86 · 150 | 5,86 / 0,429 / 0,38 · 1,15 · 150 | 12,12 / 0,513 / 0,78 · 1,55 · 150 |
| 300.000 | 11,19 / 0,447 / 0,92 · 1,80 · 150 | 11,24 / 0,494 / 0,77 · 1,51 · 150 | 5,50 / 0,426 / 0,40 · 1,65 · 150 | 13,28 / 0,396 / 1,11 · 1,08 · 150 | 8,31 / 0,529 / 0,57 · 1,13 · 150 |
| 400.000 | 9,60 / 0,390 / 0,79 · 1,10 · 150 | 14,70 / 0,459 / 1,09 · 2,79 · 150 | 3,50 / 0,380 / 0,19 · 1,82 · 150 | 8,79 / 0,452 / 0,67 · 1,50 · 150 | 7,22 / 0,451 / 0,60 · 1,47 · 150 |
| 500.000 | 8,58 / 0,467 / 0,70 · 1,14 · 150 | 8,53 / 0,486 / 0,54 · 2,05 · 150 | 5,76 / 0,438 / 0,44 · 1,89 · 150 | 16,33 / 0,468 / 1,12 · 1,64 · 150 | 10,66 / 0,441 / 0,69 · 1,27 · 150 |
| 600.000 | 7,51 / 0,366 / 0,60 · 1,43 · 150 | 16,05 / 0,565 / 1,05 · 1,33 · 150 | 8,15 / 0,407 / 0,68 · 1,78 · 150 | 8,83 / 0,419 / 0,62 · 1,99 · 150 | 16,04 / 0,484 / 1,15 · 0,94 · 150 |
| 700.000 | 6,82 / 0,421 / 0,48 · 1,58 · 150 | 12,57 / 0,530 / 0,95 · 3,06 · 150 | 10,06 / 0,474 / 0,90 · 2,33 · 150 | 5,62 / 0,458 / 0,41 · 1,25 · 150 | 5,80 / 0,419 / 0,41 · 1,44 · 150 |
| 800.000 | 5,12 / 0,465 / 0,25 · 1,45 · 150 | 9,86 / 0,494 / 0,77 · 1,87 · 150 | 6,54 / 0,460 / 0,49 · 2,61 · 150 | 9,91 / 0,400 / 0,61 · 1,26 · 150 | 6,14 / 0,451 / 0,47 · 1,09 · 150 |
| 900.000 | 7,48 / 0,465 / 0,54 · 1,57 · 150 | 8,69 / 0,566 / 0,46 · 1,24 · 150 | 11,07 / 0,406 / 0,99 · 1,39 · 150 | 5,51 / 0,422 / 0,43 · 1,04 · 150 | 11,54 / 0,449 / 0,77 · 1,35 · 150 |
| 1.000.000 | 8,50 / 0,446 / 0,60 · 1,52 · 150 | 13,48 / 0,442 / 0,82 · 1,36 · 150 | 3,62 / 0,389 / 0,23 · 1,72 · 150 | 7,52 / 0,395 / 0,47 · 1,01 · 150 | 7,00 / 0,384 / 0,51 · 1,65 · 150 |
| 1.100.000 | 3,76 / 0,429 / 0,31 · 2,57 · 150 | 22,19 / 0,537 / 1,71 · 1,89 · 150 | 4,15 / 0,344 / 0,28 · 2,19 · 150 | 4,47 / 0,460 / 0,26 · 1,17 · 150 | 5,27 / 0,465 / 0,40 · 0,97 · 150 |
| 1.200.000 | 11,75 / 0,548 / 0,72 · 2,28 · 150 | 13,59 / 0,533 / 0,86 · 1,61 · 150 | 5,25 / 0,416 / 0,45 · 1,45 · 150 | 9,07 / 0,462 / 0,62 · 1,29 · 150 | 7,20 / 0,422 / 0,57 · 1,35 · 150 |
| 1.300.000 | 12,25 / 0,499 / 0,92 · 1,77 · 150 | 17,94 / 0,490 / 1,04 · 1,56 · 150 | 3,23 / 0,442 / 0,22 · 1,33 · 150 | 5,59 / 0,580 / 0,29 · 2,15 · 150 | 10,22 / 0,460 / 0,63 · 1,27 · 150 |
| 1.400.000 | 9,19 / 0,471 / 0,63 · 2,53 · 150 | 9,72 / 0,449 / 0,67 · 1,54 · 150 | 18,13 / 0,497 / 0,94 · 1,56 · 150 | 7,95 / 0,511 / 0,47 · 1,53 · 150 | 6,50 / 0,472 / 0,58 · 1,11 · 150 |
| 1.500.000 | 4,35 / 0,425 / 0,34 · 1,31 · 150 | 10,92 / 0,431 / 0,77 · 1,46 · 150 | 8,43 / 0,549 / 0,59 · 2,74 · 150 | 10,80 / 0,525 / 0,77 · 1,16 · 150 | 9,24 / 0,456 / 0,63 · 1,42 · 150 |
| 1.600.000 | 9,36 / 0,503 / 0,56 · 1,46 · 150 | 7,35 / 0,407 / 0,60 · 1,78 · 150 | 6,16 / 0,479 / 0,38 · 1,40 · 150 | 8,12 / 0,555 / 0,48 · 1,97 · 150 | 11,52 / 0,479 / 0,90 · 1,58 · 150 |
| 1.700.000 | 13,02 / 0,506 / 0,72 · 1,67 · 150 | 9,78 / 0,454 / 0,85 · 1,33 · 150 | 5,83 / 0,503 / 0,38 · 1,42 · 150 | 5,53 / 0,538 / 0,46 · 0,88 · 150 | 11,07 / 0,459 / 0,80 · 1,38 · 150 |
| 1.800.000 | 5,32 / 0,389 / 0,26 · 2,29 · 150 | 8,21 / 0,492 / 0,68 · 1,98 · 150 | 12,57 / 0,531 / 0,96 · 2,07 · 150 | 10,59 / 0,489 / 0,71 · 1,33 · 150 | 8,60 / 0,460 / 0,61 · 1,17 · 150 |
| 1.900.000 | 6,32 / 0,493 / 0,42 · 2,24 · 150 | 12,10 / 0,433 / 1,10 · 1,04 · 150 | 10,65 / 0,542 / 0,90 · 1,88 · 150 | 6,05 / 0,495 / 0,45 · 1,04 · 150 | 6,41 / 0,364 / 0,49 · 1,61 · 150 |
| 2.000.000 | 11,33 / 0,416 / 0,72 · 1,25 · 150 | 12,71 / 0,466 / 1,01 · 1,12 · 150 | 10,06 / 0,548 / 0,45 · 1,59 · 150 | 9,43 / 0,515 / 0,71 · 1,31 · 150 | 11,21 / 0,499 / 0,70 · 1,64 · 150 |
| 2.100.000 | 6,08 / 0,438 / 0,37 · 1,27 · 150 | 18,79 / 0,544 / 1,61 · 4,14 · 150 | 7,26 / 0,440 / 0,47 · 2,48 · 150 | 8,58 / 0,527 / 0,44 · 1,36 · 150 | 7,61 / 0,458 / 0,59 · 1,59 · 150 |
| 2.200.000 | 4,61 / 0,410 / 0,20 · 1,94 · 150 | 9,62 / 0,434 / 0,74 · 1,29 · 150 | 5,96 / 0,575 / 0,33 · 3,34 · 150 | 7,47 / 0,467 / 0,54 · 1,02 · 150 | 4,94 / 0,369 / 0,34 · 2,08 · 150 |
| 2.300.000 | 10,08 / 0,497 / 0,68 · 1,40 · 150 | 12,12 / 0,481 / 0,82 · 1,99 · 150 | 7,55 / 0,493 / 0,55 · 1,38 · 150 | 9,57 / 0,539 / 0,57 · 1,21 · 150 | 7,87 / 0,466 / 0,55 · 1,72 · 150 |
| 2.400.000 | 5,63 / 0,562 / 0,24 · 2,46 · 150 | 7,61 / 0,566 / 0,56 · 1,97 · 150 | 9,12 / 0,489 / 0,60 · 1,60 · 150 | 5,18 / 0,510 / 0,45 · 1,36 · 150 | 4,92 / 0,399 / 0,38 · 1,19 · 150 |
| 2.500.000 | 8,46 / 0,564 / 0,34 · 1,91 · 150 | 8,72 / 0,555 / 0,70 · 1,23 · 150 | 9,99 / 0,495 / 0,78 · 1,63 · 150 | 6,83 / 0,524 / 0,45 · 1,34 · 150 | 8,47 / 0,506 / 0,56 · 1,13 · 150 |
| 2.600.000 | 10,70 / 0,604 / 0,73 · 2,91 · 150 | 5,97 / 0,409 / 0,36 · 1,07 · 150 | 21,39 / 0,560 / 1,19 · 1,82 · 150 | 18,96 / 0,642 / 1,22 · 2,50 · 150 | 9,80 / 0,391 / 0,64 · 1,25 · 150 |
| 2.700.000 | 5,15 / 0,467 / 0,35 · 1,46 · 150 | 15,33 / 0,501 / 1,18 · 1,55 · 150 | 18,70 / 0,559 / 1,04 · 2,20 · 150 | 5,31 / 0,495 / 0,40 · 1,51 · 150 | 6,53 / 0,400 / 0,46 · 1,61 · 150 |
| 2.800.000 | 5,21 / 0,403 / 0,32 · 1,23 · 150 | 9,86 / 0,479 / 0,86 · 2,36 · 150 | 14,14 / 0,525 / 1,13 · 1,56 · 150 | 6,79 / 0,510 / 0,44 · 1,27 · 150 | 7,38 / 0,360 / 0,56 · 1,76 · 150 |
| 2.900.000 | 6,50 / 0,403 / 0,30 · 1,10 · 150 | 7,73 / 0,462 / 0,53 · 1,56 · 150 | 20,44 / 0,496 / 1,46 · 1,54 · 150 | 10,78 / 0,512 / 0,63 · 1,72 · 150 | 10,63 / 0,539 / 0,69 · 1,83 · 150 |
| 3.000.000 | 13,77 / 0,575 / 0,49 · 1,50 · 150 | 13,38 / 0,486 / 1,04 · 2,13 · 150 | 9,51 / 0,526 / 0,83 · 1,67 · 150 | 8,25 / 0,473 / 0,58 · 1,50 · 150 | 11,70 / 0,517 / 0,85 · 1,66 · 150 |

</details>

**El examen en el mapa de su foto** (decisión 26; `diagnostico_eco.py --aprendiz ppo --tanda
results/eco_s{s}_ppo_techo150 --salida results/eco_diag_ppo_techo150`: el cerebro de `foto_3000000.npz` en los 64
lugares, 256 episodios por mundo, cada uno frente al recolector del mismo mundo). Al lado, la sesión 7 (de
[#eco-ppo](#eco-ppo)); los mundos B y C de cada tanda salen de su foto:

| S | Mundo (árboles / manzanas): techo 150; sesión 7 | Recolector: techo 150; sesión 7 | Sorteando (proporción): techo 150; sesión 7 | Salida más alta (proporción): techo 150 | Techo 150 sorteando: balance / mueren / giro / árboles / hacha |
|---|---|---|---|---|---|
| 1 | A (40 / 70; 40 / 70) | 11,33; 11,33 | 13,77 (1,21); 5,24 (0,46) | 1,50 (0,13) | +102,91 / 0% / 0,575 / 0,49 / 0,137 |
|  | B (6 / 39; 2 / 23) | 7,60; 4,17 | 12,69 (1,67); 3,18 (0,76) | 2,62 (0,35) | +92,65 / 0% / 0,569 / 0,32 / 0,281 |
|  | C (6 / 70; 2 / 70) | 16,86; 18,88 | 23,14 (1,37); 13,14 (0,70) | 4,46 (0,26) | +194,73 / 0% / 0,595 / 0,37 / 0,336 |
| 2 | A (40 / 70; 40 / 70) | 11,33; 11,33 | 13,38 (1,18); 3,57 (0,32) | 2,13 (0,19) | +99,43 / 0% / 0,486 / 1,04 / 0,168 |
|  | B (3 / 34; 4 / 26) | 8,18; 4,53 | 10,17 (1,24); 2,72 (0,60) | 3,76 (0,46) | +69,33 / 0% / 0,622 / 0,38 / 0,379 |
|  | C (3 / 70; 4 / 70) | 13,21; 13,51 | 22,47 (1,70); 6,95 (0,51) | 7,92 (0,60) | +188,52 / 0% / 0,606 / 0,41 / 0,457 |
| 3 | A (40 / 70; 40 / 70) | 11,33; 11,33 | 9,51 (0,84); 6,97 (0,61) | 1,67 (0,15) | +62,11 / 0% / 0,526 / 0,83 / 0,117 |
|  | B (8 / 35; 5 / 29) | 6,07; 5,44 | 10,92 (1,80); 7,16 (1,32) | 3,68 (0,61) | +76,34 / 0% / 0,537 / 0,90 / 0,289 |
|  | C (8 / 70; 5 / 70) | 12,83; 14,91 | 13,63 (1,06); 18,15 (1,22) | 4,87 (0,38) | +103,62 / 0% / 0,544 / 0,47 / 0,188 |
| 4 | A (40 / 70; 40 / 70) | 11,33; 11,33 | 8,25 (0,73); 6,46 (0,57) | 1,50 (0,13) | +52,40 / 0,4% / 0,473 / 0,58 / 0,086 |
|  | B (7 / 39; 6 / 17) | 6,57; 2,79 | 3,77 (0,57); 2,35 (0,84) | 1,86 (0,28) | +10,36 / 0% / 0,430 / 0,13 / 0,051 |
|  | C (7 / 70; 6 / 70) | 15,52; 13,30 | 11,76 (0,76); 8,72 (0,66) | 3,54 (0,23) | +87,38 / 0% / 0,466 / 0,37 / 0,164 |
| 5 | A (40 / 70; 40 / 70) | 11,33; 11,33 | 11,70 (1,03); 5,08 (0,45) | 1,66 (0,15) | +84,47 / 0% / 0,517 / 0,85 / 0,156 |
|  | B (1 / 42; 2 / 23) | 8,72; 3,80 | 17,81 (2,04); 5,02 (1,32) | 16,09 (1,84) | +141,50 / 0% / 0,637 / 0,23 / 0,625 |
|  | C (1 / 70; 2 / 70) | 15,69; 13,62 | 23,23 (1,48); 18,98 (1,39) | 15,09 (0,96) | +195,84 / 0% / 0,620 / 0,19 / 0,516 |

- **En el mapa del examen (A), el cerebro del 3.000.000 come de 0,73 a 1,21 del recolector** (en la sesión 7, de 0,32 a
  0,61), y S1, S2 y S5, más que él. Es un examen solo por semilla: en los 3 últimos, de 0,75 a 1,30.
- **En el mapa de su foto (B), de 1,24 a 2,04 del recolector, salvo S4 (0,57)**; con 70 manzanas (C), de 0,76 a 1,70.
  En B y C giran hacia la manzana de 0,537 a 0,637, salvo S4 (en A, de 0,473 a 0,575), y en B agarran el hacha más que
  en A (de 0,28 a 0,63, contra de 0,12 a 0,17), salvo S4.
- **No se muere en ningún mundo** (0% salvo A de S4, 0,4%), con balance positivo en las 15 filas. Con la salida más alta
  come de 0,13 a 0,61 del recolector, salvo S5 en B y C (1,84 y 0,96).

**Lo que se vio, sin criterio** (no es un diagnóstico; con lo medido, decide Fer):
- **El techo movió lo que apuntaba la hipótesis:** con más comida por cabeza, moverse paga, y PPO no aprende a quedarse
  quieto. El examen de comer sube en las 5 semillas, de 2,38 a 8,09 manzanas, y no baja después del primer tramo.
- **Comer queda en el umbral del giro:** la condición 1 es firme (4 o 5 semillas en todas las ventanas) y la 2 va de 0 a
  4 semillas según la ventana. Una vuelta que no cambie el giro puede pasar o no pasar por el ruido: la lectura de la
  próxima tiene que llevar las ventanas al lado.
- **Talar se traba en el hacha:** con ella tala casi como el talador, pero la agarra menos que el cerebro al azar. En una
  corrida con de 1 a 8 árboles en pie, cada uno dura del orden de 50 ticks (la cuenta de arriba): el hacha paga poco.
  Apunta a la candidata que quedó, [que el mapa no se tale
  entero](../product/mejoras_futuras.md#aparecido-en-el-diagnóstico-de-la-evolución--2026-11-28).

**Comparado con la sesión 7** (el mismo examen, sorteando):

| | PPO, sesión 7 (techo 400) | PPO, primera vuelta (techo 150) |
|---|---|---|
| Comer: condición 1 / 2 | 2 / 0 de 5 | 5 / 2 de 5 |
| Talar: condición 1 / 2 | 0 / 5 de 5 | 1 / 5 de 5 |
| Manzanas en los 3 últimos | de 4,16 a 6,61 | de 8,49 a 14,70 |
| Giro | de 0,357 a 0,456 | de 0,467 a 0,514 |
| Árboles | de 0,12 a 0,29 | de 0,37 a 1,14 |
| El giro en 0,50 o más, por ventana | 2 de 45 | 15 de 45 |
| Frente al recolector en el mapa del examen (el 3.000.000) | de 0,32 a 0,61 | de 0,73 a 1,21 |
| Lo que gasta en moverse en el examen | de 4,5 a 7,3 | de 7,7 a 13,4 |
| Agarran el hacha | de 0,027 a 0,072 | de 0,077 a 0,206 (al azar, de 0,090 a 0,297) |
| La tanda | 4 h 34 min | 3 h 12 min |

<details>
<summary>SHA-256 de los CSV (la tanda, desde 32da84f, y el diagnóstico en results/eco_diag_ppo_techo150/)</summary>

| Corrida | `corrida.csv` | `examen.csv` | `examen_mas_alta.csv` |
|---|---|---|---|
| `eco_s1_ppo_techo150` | `7821e7596df8e5995e674b826f96e8912583b731eb1d422b5500ad0c76949384` | `12b4435ac91e37c648a5806a786db61c02c4bba3dc7b7d0d48a659f54aa9bb03` | `2dfa0d7055ff20734f0635c41bba75b88a4b6cac9b6f0e928eabe35f87f7a36d` |
| `eco_s2_ppo_techo150` | `1845de1c0089764b0aa583e69702d8f070fa43ebc3f164d003c79f71d1598f12` | `9e350c807b84a7b0e599eb1b56693a50623e9d17b2d72260e1400242b99e4126` | `9aed7b0970788b26fed15162900359bd6ef994ee3b261d583495b8f7caf9858c` |
| `eco_s3_ppo_techo150` | `893150dfdcb3544728fb9206185f15e730012ef4f46daad27dac5f3cc11d1813` | `bc543ac2a09e61dfd9cd943da313933254da3049af219ea79c8cbf0d00919652` | `66f2cb59ac9ba78ae2e33b81aa8a7bd37f6907c291c6975f641225702fc61700` |
| `eco_s4_ppo_techo150` | `0501d3ad244b4061fc4fa6b4237e0521ddc2130dc95bbbb5cf9e9670a208cd11` | `d1a8850f6484db086c267a01707f96930ec41e76a6b75831103f72231d8dbf72` | `49d74cd0935627f31ec076482a5ce874b391373774d2740bf5c4a00ebd684eae` |
| `eco_s5_ppo_techo150` | `3b53b54057f7b771265ee3707a8d3d57b6b14b732bfbcf47b9eecbeecd29deb7` | `945e7d090c0757ca7d59498110f4b4e31a9185ae6332c61d9f0335cdaddc6a08` | `530cfd7527f045ccd34fb41c44ac88da7b3948d1704d41469e3c53f1fa17a0c6` |

| Archivo del diagnóstico | Filas | SHA-256 |
|---|---|---|
| `b_episodios.csv` | 19.200 | `b70abd4af5e015798eddc49def1f32d78741fddf4a658010beaef714a2a89525` |
| `b_resumen.csv` | 75 | `ca2d7b71d57bf64f27623cbf08c2560ad2983b9492035fdabd323b2ef7c521a7` |

</details>

### La propuesta y lo que decidió Fer

Se le presentaron a Fer tres caminos, con sus contras (la decisión 30 del spec):
1. **La segunda vuelta: el rebrote de los árboles en 100 ticks (hoy 300), solo en la corrida, con el techo en 150** (la
   recomendada). Va a lo que traba talar: con de 1 a 8 árboles en pie, el hacha paga poco en la corrida, y en el examen
   la agarra menos que el cerebro al azar. Primero el código (`--rebrote N`, que deja el examen con su rebrote de 300:
   LEC-041) y un piloto; con el piloto, Fer confirma la tanda. Contras: en el piloto de la sesión 8, con el techo de 400,
   el examen bajó, pero la población subió a ~350, y el techo en 150 ahora lo impide; puede no mover el giro; son unas
   dos sesiones (el código y el piloto; la tanda, ~3 h 15 min).
2. **Cerrar el spec** con "No aprendido" en los dos, con lo medido: comer, en el umbral del giro; talar, trabado en ir a
   buscar el hacha. Contra: el spec del puzzle no arranca, porque la prueba chica no pasó.
3. **Otra vuelta con otro cambio** (por ejemplo, la red de PPO de 64×64, la candidata del spec). Contra: nada de lo
   medido apunta ahí, y la red más grande cambia el aprendiz (decisión 18) y hace la tanda más lenta.

**Fer eligió la 1 el 2026-11-30** (la decisión 30 del spec). Las ramas no cambian: comer, "No aprendido: come más sin ir
a buscar la comida"; talar, "No aprendido: golpea bien, pero tala poco". El techo en 150 queda en la segunda vuelta,
que cambia una sola cosa contra esta: el rebrote de la corrida (LEC-019). La lectura de la segunda vuelta lleva al lado,
sin criterio, las ventanas de 3 exámenes (LEC-042) y esta tanda.

<a id="eco-piloto-rebrote"></a>
## PPO en el núcleo nuevo: el piloto de la segunda vuelta, el rebrote en 100 (2026-11-30, fase 4)

**La pregunta** (sesión 10 del spec [Un ecosistema que aprenda solo](../specs/active/ECOSISTEMA_SOLO.md), decisión 30):
con el techo en 150, ¿qué mueve el rebrote de los árboles en 100 ticks (hoy 300), solo en la corrida? Es un piloto, sin
criterio: una semilla y 300.000 ticks, para que Fer confirme la tanda con el número (LEC-033), no para leer un criterio.

**Cómo.** Con el comando, no con un script: `ecosistema.py --aprendiz ppo --techo 150 --rebrote 100 --semilla 1 --ticks
300000 --salida results/eco_piloto_techo150_rebrote100`. Se compara con los primeros 300.000 ticks de
`results/eco_s1_ppo_techo150/` (la semilla 1 de la primera vuelta, que son byte a byte el piloto `techo=150` de
[#eco-pilotos](#eco-pilotos)), con la tabla de ahí y `examen_hacha`.

**La cuenta, escrita antes de correr** (L = λW: los árboles cortados a la vez son los cortes por tick por lo que tarda
cada uno en volver). En la referencia, con el rebrote en 300, cortan de 8.694 a 10.342 por tramo de 100.000 (λ de 0,087
a 0,103 por tick) y quedan de 7 a 16 en pie; ~30 cortados a la vez, ~10 en pie, cierra.
- Si cortan al mismo ritmo (λ ≈ 0,10), con 100 ticks quedan ~10 cortados y **~30 en pie**. Es la cuenta de la sesión 8,
  que falló: con el techo de 400 talaron 2,6 veces más.
- Si a cada árbol en pie lo talan igual de rápido que hoy (con ~10 en pie y 0,10 cortes por tick, cada uno dura ~100
  ticks en pie), en el equilibrio quedan 40 / (1 + 100/100) = **~20 en pie**, con ~20.000 cortes por tramo. Esta cuenta,
  con los números de la referencia de la sesión 8 (techo de 400), daba de 16 a 20 en pie; dieron de 15 a 17.

Lo esperado: de ~20 a ~30 árboles en pie y de 10.000 a 20.000 cortes por tramo. Con el techo, la población no puede subir
como en la sesión 8 (de 348 a 365): se queda en 150. Del examen no hay cuenta: es lo que el piloto viene a mostrar.

**Los controles del código** (`--rebrote N`, con el examen en el rebrote del spec, LEC-041):
- los valores por defecto no cambian: `--semilla 1 --ticks 20000 --sin-examen` da `be67aaea…`;
- con `--techo 150 --rebrote 100 --ticks 0`, el tick 0 de la semilla 1 (la fila de `corrida.csv` y los 256 episodios de
  `examen.csv` y de `examen_mas_alta.csv`) es byte a byte el de `results/eco_s1_ppo_techo150/`. Podía fallar: en la
  sesión 8, con el rebrote en 100 también en el examen, el tick 0 cambiaba (1,1836 manzanas contra 1,1914);
- el test del examen (`test_con_otro_rebrote_el_arbol_vuelve_a_sus_n_ticks_en_la_corrida_y_a_los_300_en_el_examen`)
  falla sin el cambio de `examinar`.

**Lo que dio.** El piloto anduvo solo, de las 19:01:08 a las 19:12:50 (700 s; el estimado, de 15 a 20 min), y su tick 0
es el de la referencia (1,19 manzanas, un giro de 0,306, 0,06 árboles y 236 de 256 episodios muertos). La tabla, con
las columnas de [#eco-pilotos](#eco-pilotos) y `examen_hacha` (en qué parte de los episodios agarra el hacha), sale de un
script descartable (fuera de git) que da, sobre las carpetas de la sesión 8, las filas ya publicadas de `techo=150` y de
`rebrote=100`, columna por columna.

| Tick | Corrida | Manzanas | Giro | Árboles | `examen_hacha` | Gasto en moverse | Balance | Mueren | Vivos | Energía | Árboles en pie | Manzanas en el mapa | Cortados | Nacimientos |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 100.000 | referencia (techo 150) | 5,06 | 0,382 | 0,35 | 0,070 | 12,28 | −13,61 | 158 | 150 | 124,6 | 16 | 36 | 8.694 | 5.024 |
| | `--rebrote 100` | 5,42 | 0,398 | 0,57 | 0,074 | 8,67 | −8,19 | 186 | 150 | 132,6 | 12 | 62 | 17.780 | 5.029 |
| 200.000 | referencia (techo 150) | 10,19 | 0,413 | 0,79 | 0,144 | 11,54 | +43,91 | 46 | 150 | 140,0 | 10 | 34 | 9.865 | 4.990 |
| | `--rebrote 100` | 17,70 | 0,521 | 1,70 | 0,297 | 13,39 | +114,55 | 20 | 150 | 137,4 | 17 | 47 | 21.433 | 5.017 |
| 300.000 | referencia (techo 150) | 11,19 | 0,447 | 0,92 | 0,133 | 10,75 | +61,42 | 20 | 150 | 135,0 | 7 | 38 | 10.342 | 5.002 |
| | `--rebrote 100` | 15,09 | 0,488 | 1,60 | 0,250 | 13,51 | +89,42 | 36 | 150 | 158,3 | 11 | 54 | 24.681 | 4.995 |

- **La cuenta falló otra vez: talan más.** Quedan de 11 a 17 árboles en pie, no los de ~20 a ~30 esperados, porque
  cortan de 17.780 a 24.681 por tramo (λ de 0,18 a 0,25 por tick, por encima del 0,20 de la cuenta alta), y el ritmo
  sube tramo a tramo. Con L = λW cierra a grandes rasgos: de 18 a 25 cortados a la vez dejan de 15 a 22 en pie; la foto
  de cada tick dio de 11 a 17. Contra la referencia, de 7 a 16 en pie: el mapa sigue bastante talado.
- **El examen sube en manzanas, árboles y hacha.** En el 200.000 y el 300.000 come 17,70 y 15,09 manzanas (la referencia,
  10,19 y 11,19; el recolector, 11,33), tala 1,70 y 1,60 árboles (0,92 como mucho en la referencia; el criterio pide 1,0)
  y agarra el hacha en el 30% y el 25% de los episodios: tres veces el cerebro al azar (0,090), que la semilla 1 de la
  primera vuelta no pasó en sus 3 últimos exámenes (0,077).
- **El giro, no tanto:** 0,521 y 0,488 (0,413 y 0,447). En la primera vuelta, un examen solo de S1 desde el 300.000 va de
  0,366 a 0,604, y 10 de 28 pasan el 0,488.
- **Cuánto pesa:** en la primera vuelta, ningún examen solo de S1 desde el 300.000 llegó a 15,09 manzanas ni a 1,60
  árboles (fueron de 3,76 a 13,77 y de 0,20 a 0,92, con un desvío de 2,85 y 0,21), pero en otras semillas algún examen
  solo sí (hasta 22,70 y 1,79). Y el piloto de la primera vuelta también daba más en el 200.000 y el 300.000 (10,19 y
  11,19) que los 3 últimos de S1 (8,49). Son dos exámenes de una semilla.
- **No aprende a moverse menos:** gasta de 13,4 a 13,5 por 1.000 ticks en el 200.000 y el 300.000 (la referencia, de
  10,8 a 11,5); come más y le sobra (balance de +89 a +115).
- **El mundo:** 150 vivos, con la energía de 133 a 158 (la referencia, de 125 a 140) y de 47 a 62 manzanas en el mapa
  (de 34 a 38): cada árbol talado suelta 6. Con la salida más alta (sin criterio), 3,82 y 1,61 manzanas (la referencia,
  1,62 y 1,80).

**La propuesta a Fer** (la decisión 31 del spec):
1. **Seguir a la tanda** (la recomendada): es la primera vez que el examen pasa el 1,0 en árboles y que agarra el hacha
   más que el cerebro al azar, y va hacia lo que trababa talar. El criterio, escrito antes en
   [#eco-ppo-vuelta2](#eco-ppo-vuelta2) (los criterios 15 y 16 contra una línea base nueva, `--sin-herencia --techo 150
   --rebrote 100`), y las tandas: la línea base (~7 min) y PPO (de 3 a 4 h; la primera vuelta tardó 3 h 12 min). Contras:
   una semilla y dos exámenes, y el piloto de la primera vuelta también prometía más que lo que dio al final; el giro
   puede no moverse; el mapa sigue talado (de 11 a 17 en pie), así que el examen sigue siendo otro mundo que la corrida.
2. **Un piloto más largo antes** (la semilla 1 hasta el 1.000.000, ~40 min), para ver si se sostiene. Contra: sigue
   siendo una semilla, y la tanda es la que contesta.
3. **No seguir:** cerrar el spec con lo medido en la primera vuelta.

**Lo que decidió Fer** (2026-12-01, la decisión 31): la 1, seguir a la tanda, con el criterio escrito antes en
[#eco-ppo-vuelta2](#eco-ppo-vuelta2).

<details>
<summary>SHA-256 del piloto (corrido antes del commit, con el código de ee72fd7)</summary>

| Corrida | `corrida.csv` | `examen.csv` | `examen_mas_alta.csv` |
|---|---|---|---|
| `eco_piloto_techo150_rebrote100` | `c20311ff0cb93f1af18986e5410a40ac4c20902dde14518b37b376cd8006c3cb` | `961cc3a3cc2bc5115b9582862c52d380cf5b03141c27820f98323594fc0b2dfa` | `3ee58b5a285ca434195d8805ef772d583d60969b58642887f1d3ac98fefa475e` |

</details>

<a id="eco-ppo-vuelta2"></a>
## PPO en el núcleo nuevo: la segunda vuelta, con el techo en 150 y el rebrote en 100 (2026-12-01, fase 4)

**La pregunta** (la fase 4 del spec [Un ecosistema que aprenda solo](../specs/active/ECOSISTEMA_SOLO.md), decisiones 30
y 31): con el techo en 150 vivos y el rebrote de los árboles en 100 ticks en la corrida, ¿aprende PPO a comer y a talar,
contra el mismo ecosistema sin herencia con el mismo techo y el mismo rebrote? Cualquier rama es un resultado válido
(LEC-034). Cambia una sola cosa contra la primera vuelta ([#eco-ppo-vuelta1](#eco-ppo-vuelta1)): el rebrote de la
corrida (LEC-019). El examen sigue con su rebrote de 300 (LEC-041).

**El criterio, escrito antes de lanzar la tanda.** Es el de "Los criterios" del spec (decisiones 15 y 16), el mismo de
[#eco-ppo](#eco-ppo) y de la primera vuelta, con los números de `src/eco/parametros.py` (`criterio_*`), que no cambian:
- PPO se examina **sorteando** (decisión 27): el criterio se lee en `examen.csv`, y `examen_mas_alta.csv` se informa sin
  criterio. Cada examen de PPO es el cerebro compartido en los 64 lugares de los 4 mapas: 768 episodios en los 3 últimos
  (2.800.000, 2.900.000 y 3.000.000);
- **la línea base es nueva:** el ecosistema sin herencia con el mismo techo y el mismo rebrote (`--sin-herencia --techo
  150 --rebrote 100`), examinado con la salida más alta, como decide en su corrida. No llega al techo (en la primera
  vuelta, ~22 vivos); con el rebrote en 100 cambian sus árboles en pie y, con ellos, su corrida. La de la primera vuelta
  no se usa para el criterio;
- cada comparación es contra la línea base de la misma semilla, y las dos condiciones de cada criterio se cuentan por
  separado. "4 de 5" sale por azar el 19% de las veces, y los mínimos son la protección (LEC-018).

**Comer aprendido** (decisión 15):
1. en 4 de 5 semillas, `examen_manzanas` es al menos el doble que el de la línea base (2,0) y al menos 6,0 por 1.000
   ticks (el 53% del recolector, que dio 11,33);
2. en 4 de 5 semillas, `examen_giro` es al menos 0,50 y mayor que el de la línea base. Una semilla cuenta si cada una de
   sus dos corridas tiene al menos 500 ticks con una manzana a un costado en esos 3 exámenes; si no, no cumple.

| Resultado | Rama |
|---|---|
| 1 y 2 | **Comer aprendido.** |
| 1 sin 2 | No aprendido: come más sin ir a buscar la comida (lo que pasó en v1). |
| 2 sin 1 | No aprendido: gira hacia la comida, pero no come lo pedido. |
| Ni 1 ni 2 | No aprendido. |

**Talar aprendido** (decisión 16):
1. en 4 de 5 semillas, `examen_arboles` es mayor que el de la línea base y al menos 1,0 por 1.000 ticks (el talador da
   7,52);
2. la condicional, en 4 de 5 semillas: `examen_precision` es al menos 0,50, con al menos 30 golpes con el hacha en esos 3
   exámenes de la corrida de PPO (si no, no cumple). Contra un número fijo: la línea base casi no tiene el hacha.

| Resultado | Rama |
|---|---|
| 1 y 2 | **Talar aprendido.** |
| 1 sin 2 | No aprendido: tala golpeando en todos lados (lo de v1, LEC-034). |
| 2 sin 1 | No aprendido: golpea bien, pero tala poco. |
| Ni 1 ni 2 | No aprendido. |

**El piso, escrito antes (LEC-040).** El rebrote de la corrida no toca el examen ni el cerebro inicial: con `--techo 150
--rebrote 100`, el tick 0 de la semilla 1 salió byte a byte el de la primera vuelta, que es el de la sesión 7
([#eco-piloto-rebrote](#eco-piloto-rebrote)). El piso es el ya medido: sorteando al azar, S1 come 1,19 manzanas por
1.000 ticks; S2, 3,61; S3, 4,53; S4, 1,61; y S5, 4,12; gira hacia la manzana de 0,306 a 0,330 y tala de 0,06 a 0,40
árboles. Como en la primera vuelta, en comer la protección firme es el giro de 0,50; en talar, el mínimo de 1,0 y la
condicional. **El control:** el tick 0 de cada semilla de la tanda (su fila de `corrida.csv` y los 256 episodios de cada
examen) tiene que dar el de la primera vuelta (`results/eco_s<S>_ppo_techo150/`); si no, la lectura lo dice y mide el
piso de nuevo. La lectura informa cada semilla contra su piso.

**Al lado, sin criterio:**
- **la primera vuelta:** por semilla, en los 3 últimos, las manzanas, el giro, los árboles, la precisión y
  `examen_hacha`, con el rebrote en 300 y en 100 (el mismo examen, las mismas semillas, el mismo aprendiz y el mismo
  techo). Medido antes (la tabla de desvíos de [#eco-ppo-vuelta1](#eco-ppo-vuelta1)): ahí, el promedio de 3 exámenes
  varía entre ventanas con un desvío de 1,08 (S5) a 4,09 (S3) manzanas, de 0,016 a 0,055 en el giro y de 0,08 a 0,27
  árboles, así que una diferencia de ese tamaño en una semilla no dice nada sola;
- **las ventanas** (`--ventanas` de `analizar_eco.py`, LEC-042): cuántas semillas cumplen cada condición en cada una de
  las 9 ventanas de 3 exámenes que no se pisan, del 300.000 al 2.900.000, y el desvío por semilla, en esta tanda y en la
  primera vuelta (ahí, el giro cumple en 0, 1, 1, 2, 2, 1, 2, 4 y 2 semillas). Si una condición cambia de lado según la
  ventana, un cambio que la quiera mover tiene que moverla más que su desvío.

**Se informa, sin criterio:** `examen_mas_alta.csv`, con la misma cuenta; la curva de los 31 exámenes por semilla; la
población, los nacimientos, los inmigrantes y las muertes por causa, la energía, los árboles en pie y los cortados en la
corrida, las manzanas en el mapa; `examen_hacha` contra el del tick 0 de cada semilla (en la primera vuelta, menos que el
cerebro al azar en las 5), `examen_balance`, las muertes en el examen y lo que gasta en moverse (la cuenta de
[#eco-ppo](#eco-ppo)); y el examen en el mapa de su foto (decisión 26: `diagnostico_eco.py --aprendiz ppo --tanda
results/eco_s{s}_ppo_techo150_rebrote100 --salida results/eco_diag_ppo_techo150_rebrote100`, sorteando y con la salida
más alta).

**Las tandas.** Desde `main` en el commit de la sesión 10, sin tocar `src/eco/` ni `ecosistema.py` mientras andan:
primero la línea base, después PPO.

| Qué | La línea base | PPO |
|---|---|---|
| El script (fuera de git) | `results/eco_tanda_v2_base/tanda.sh` | `results/eco_tanda_v2/tanda.sh` |
| Cada corrida | `.venv/Scripts/python.exe -u ecosistema.py --sin-herencia --techo 150 --rebrote 100 --semilla S` | `.venv/Scripts/python.exe -u ecosistema.py --aprendiz ppo --techo 150 --rebrote 100 --semilla S` |
| Las carpetas | `results/eco_s<S>_evolucion_sin_herencia_techo150_rebrote100/` | `results/eco_s<S>_ppo_techo150_rebrote100/` |
| El fin | `fin.txt` de su carpeta: cuántos `log.txt` dicen `Fin: 3000000 ticks`, de 5 (LEC-017) | ídem |
| Estimado | ~400 s cada una, las 5 a la vez (en la primera vuelta, de 393 a 399 s) | de 3 a 4 h, las 5 a la vez (la primera vuelta, 3 h 12 min) |

**La lectura** (en la sesión siguiente): `python mediciones/analizar_eco.py --aprendiz ppo --tanda
results/eco_s{s}_ppo_techo150_rebrote100 --base results/eco_s{s}_evolucion_sin_herencia_techo150_rebrote100
--ventanas` (el criterio y las ventanas) y lo mismo con `--examen examen_mas_alta.csv` (informado). **El control de la
tanda:** los primeros 300.000 ticks de la semilla 1 (las 4 filas de `corrida.csv` y los 1.024 episodios de cada examen)
tienen que dar, byte a byte, los del piloto `results/eco_piloto_techo150_rebrote100/` (el mismo comando, con otros
`--ticks` y `--salida`).

### Lo que ya corrió (sesión 10)

- **La línea base,** desde `ee72fd7`: de las 20:29:42 a las 20:37:10 (de 443 a 446 s cada una), `fin.txt` 5 de 5, cada
  `corrida.csv` con sus 31 filas y el log con `rebrote 100 (el examen, 300)`. Ninguna llegó al techo: 100 vivos como
  máximo (los del comienzo) y 20 en promedio sin el tick 0 (con él, de 22,6 a 22,7, como en la primera vuelta). Casi no tala (de 95 a 125 árboles en toda la corrida; de 39 a 40 en pie en
  cada fila), así que el rebrote casi no la toca: en los 3 últimos, de 0,21 a 0,38 manzanas, un giro de 0,107 a 0,147 y 0
  árboles (la de la primera vuelta, de 0,24 a 0,29, de 0,092 a 0,185 y 0; promedio de las 3 filas de `corrida.csv`, no la
  cuenta de la lectura). Su tick 0 es byte a byte el de la línea base de la primera vuelta; el resto de sus CSV, no.
- **La tanda de PPO,** desde `ee72fd7`, lanzada a las 20:37:28. **El control del piso**, ya hecho: en las 5 semillas, el
  tick 0 (la fila de `corrida.csv` y los 256 episodios de `examen.csv` y de `examen_mas_alta.csv`) es byte a byte el de
  la primera vuelta, que es el de la sesión 7. El piso de LEC-040 es el escrito arriba.

<details>
<summary>SHA-256 de la línea base (desde ee72fd7)</summary>

| Corrida | `corrida.csv` | `examen.csv` |
|---|---|---|
| `eco_s1_evolucion_sin_herencia_techo150_rebrote100` | `521a2c18eccc316772be7ded4812c71ba9314eb7850a4a7a7ca955a93b443b34` | `8fcc1db551142090a632022db2af4ad84c3400417eefbfbc41ef3f17881efcb6` |
| `eco_s2_evolucion_sin_herencia_techo150_rebrote100` | `416d600a95ac9659d50c3bfe9f84924b93108f5bd273af37fdc8f02768bec44a` | `b2e4ab9d29a88acd4bbe2a9be57c01a02bf1b47b7d7848cbbf7b58762db6d159` |
| `eco_s3_evolucion_sin_herencia_techo150_rebrote100` | `6d1b15b2d370afae63f026a71eab24624ecda9679696393a104b42008a65bb91` | `d4491154004ea7470409fc49a7336d67e641cff02cb3562f913a6a92e9362085` |
| `eco_s4_evolucion_sin_herencia_techo150_rebrote100` | `54511db4aa18075457b7aff4623a9a6cea46c6c1f8ac9c91ad7d66419da42979` | `ec2d02e950fe304c6832ef1be4136aaec358cbf98ecd708b66f27d0c87a26944` |
| `eco_s5_evolucion_sin_herencia_techo150_rebrote100` | `fcdd9d5d11780e71082d4ada40afcd781bbbb12dcc3f9ffb97d69d4d457fb815` | `f19bae3abb9e533104f26f69691eee86cc5334e874caca2152de06fd539f8279` |

</details>

### Lo que dio (sesión 11)

La tanda anduvo de las 20:37:28 a las 23:34:02: **2 h 56 min** (el estimado, de 3 a 4 h; la primera vuelta, 3 h 12 min),
de 10.528 a 10.592 s cada corrida. `fin.txt`: 5 de 5, cada `corrida.csv` con sus 31 filas. Los controles:
- los primeros 300.000 ticks de la semilla 1 (las 4 filas de `corrida.csv` y los 1.024 episodios de `examen.csv` y de
  `examen_mas_alta.csv`) dan, byte a byte, los del piloto `results/eco_piloto_techo150_rebrote100/`;
- el tick 0 de las 5 semillas, byte a byte el de la primera vuelta (sesión 10): el piso es el escrito;
- los scripts descartables de lo informado (fuera de git: los de la sesión 9, con las carpetas por argumento, y uno que
  pone dos tandas lado a lado), corridos sobre la primera vuelta y la sesión 7, dan sus números ya publicados: las
  cuentas de la corrida, la curva, el hacha, el gasto en moverse, la tabla del diagnóstico y el desvío entre ventanas;
- el diagnóstico da, en el mundo A, las 256 filas de `examen.csv` y de `examen_mas_alta.csv` del tick 3.000.000 en las
  5 semillas, y la línea base conserva los SHA-256 de la sesión 10.

**La lectura** (`analizar_eco.py --aprendiz ppo --tanda results/eco_s{s}_ppo_techo150_rebrote100 --base
results/eco_s{s}_evolucion_sin_herencia_techo150_rebrote100 --ventanas`: `examen.csv`, sorteando, 768 episodios por
semilla en los exámenes de 2.800.000, 2.900.000 y 3.000.000; la línea base, con la salida más alta). Todas las corridas
pasan los 500 ticks con una manzana a un costado, y las de PPO, los 30 golpes con el hacha.

| S | Manzanas: PPO / base | Giro (costado): PPO / base | Árboles: PPO / base | Precisión (golpes con el hacha) | Comer 1 | Comer 2 | Talar 1 | Talar 2 |
|---|---|---|---|---|---|---|---|---|
| 1 | 10,00 / 0,38 | 0,493 (408.418) / 0,148 (244.445) | 1,07 / 0,00 | 0,744 (7.102) | sí | no | sí | sí |
| 2 | 10,24 / 0,27 | 0,480 (372.106) / 0,133 (254.697) | 1,16 / 0,00 | 0,822 (6.774) | sí | no | sí | sí |
| 3 | 9,47 / 0,33 | 0,478 (365.122) / 0,113 (236.660) | 1,02 / 0,00 | 0,763 (6.486) | sí | no | sí | sí |
| 4 | 9,28 / 0,30 | 0,473 (400.919) / 0,146 (229.577) | 1,01 / 0,00 | 0,775 (6.488) | sí | no | sí | sí |
| 5 | 10,07 / 0,21 | 0,470 (361.031) / 0,108 (210.866) | 1,03 / 0,00 | 0,772 (6.497) | sí | no | sí | sí |

- **Comer: la condición 1 en 5 de 5 y la 2 en 0 de 5 → 1 sin 2 → No aprendido: come más sin ir a buscar la comida.**
  Comen de 9,28 a 10,24 manzanas por 1.000 ticks (el recolector, 11,33) y giran hacia la manzana de 0,470 a 0,493:
  ninguna semilla llega al 0,50.
- **Talar: la condición 1 en 5 de 5 y la 2 en 5 de 5 → 1 y 2 → Talar aprendido.** Talan de 1,01 a 1,16 árboles por
  1.000 ticks (el mínimo, 1,0; el talador, 7,52) y aciertan del 74 al 82% de los golpes con el hacha. **Está en el
  umbral:** cuatro semillas pasan el 1,0 por 0,07 o menos, con un desvío entre ventanas de 0,22 a 0,43 (abajo, LEC-042).

**Contra el piso, escrito antes (LEC-040):** el cerebro al azar de cada semilla en el tick 0, sorteando (un examen de 256
episodios contra los 3 últimos, sin criterio).

| S | Manzanas: tick 0 / 3 últimos | Giro: tick 0 / 3 últimos | Árboles: tick 0 / 3 últimos |
|---|---|---|---|
| 1 | 1,19 / 10,00 | 0,306 / 0,493 | 0,06 / 1,07 |
| 2 | 3,61 / 10,24 | 0,327 / 0,480 | 0,28 / 1,16 |
| 3 | 4,53 / 9,47 | 0,319 / 0,478 | 0,40 / 1,02 |
| 4 | 1,61 / 9,28 | 0,330 / 0,473 | 0,15 / 1,01 |
| 5 | 4,12 / 10,07 | 0,327 / 0,470 | 0,28 / 1,03 |

Comen de 2,1 a 8,4 veces lo de su cerebro al azar, giran hacia la manzana de 0,143 a 0,187 más y talan de 2,6 a 17,8
veces más.

**Al lado, sin criterio: la primera vuelta** (el mismo examen, las mismas semillas, el mismo aprendiz y el mismo techo;
cambia el rebrote de la corrida). Los 3 últimos, primera vuelta / segunda:

| S | Manzanas | Giro | Árboles | Precisión | `examen_hacha` |
|---|---|---|---|---|---|
| 1 | 8,49 / 10,00 | 0,467 / 0,493 | 0,37 / 1,07 | 0,707 / 0,744 | 0,077 / 0,134 |
| 2 | 10,32 / 10,24 | 0,477 / 0,480 | 0,81 / 1,16 | 0,726 / 0,822 | 0,121 / 0,130 |
| 3 | 14,70 / 9,47 | 0,514 / 0,478 | 1,14 / 1,02 | 0,692 / 0,763 | 0,206 / 0,126 |
| 4 | 8,61 / 9,28 | 0,501 / 0,473 | 0,55 / 1,01 | 0,722 / 0,775 | 0,085 / 0,116 |
| 5 | 9,90 / 10,07 | 0,472 / 0,470 | 0,70 / 1,03 | 0,666 / 0,772 | 0,126 / 0,130 |

Los 3 últimos solos no alcanzan para comparar: en S3, las manzanas bajan 5,23 y los árboles 0,12, y el desvío de S3
entre ventanas era de 4,09 y 0,27. Por eso, las ventanas.

**Cuánto varía entre ventanas** (`--ventanas`: el promedio de 3 exámenes seguidos en 9 ventanas que no se pisan, del
300.000 al 2.900.000, con la cuenta del criterio). En la segunda vuelta:

| S | Manzanas: desvío (de … a …) | Giro: desvío (de … a …) | Árboles: desvío (de … a …) | Ventanas que cumplen, de 9: comer 1 · 2 · talar 1 · 2 |
|---|---|---|---|---|
| 1 | 4,40 (9,41 a 21,50) | 0,020 (0,438 a 0,498) | 0,43 (0,97 a 2,16) | 9 · 0 · 8 · 9 |
| 2 | 2,39 (10,07 a 17,01) | 0,032 (0,452 a 0,540) | 0,22 (1,07 a 1,68) | 9 · 2 · 9 · 9 |
| 3 | 2,23 (8,28 a 15,15) | 0,030 (0,417 a 0,506) | 0,24 (0,76 a 1,57) | 9 · 1 · 8 · 9 |
| 4 | 2,57 (8,59 a 15,84) | 0,033 (0,434 a 0,535) | 0,26 (0,89 a 1,57) | 9 · 3 · 5 · 9 |
| 5 | 1,52 (7,46 a 12,10) | 0,039 (0,409 a 0,527) | 0,24 (0,62 a 1,33) | 9 · 1 · 2 · 9 |

Ventana por ventana, de 5 semillas: la condición 1 de comer, en 5 en las 9; la 2 (el giro), en 2, 2, 0, 0, 1, 0, 1, 0 y
1; la condición 1 de talar, en 3, 3, 4, 3, 4, 2, 4, 5 y 4; la 2, en 5 en las 9. **La condición 1 de talar cambia de lado
según la ventana (LEC-042):** llega a 4 de 5 en 5 de las 9 ventanas, y los 3 últimos cayeron del lado que cumple.

**Las dos vueltas, ventana contra ventana** (un script descartable sobre `--ventanas`, que da los desvíos ya publicados
de la primera vuelta): la media de las 9 ventanas, primera vuelta / segunda, con el desvío de cada una entre paréntesis,
y la diferencia medida en desvíos de la primera.

| S | Manzanas | Giro | Árboles | La diferencia, en desvíos: manzanas, giro, árboles |
|---|---|---|---|---|
| 1 | 7,92 (1,76) / 13,80 (4,40) | 0,463 (0,051) / 0,471 (0,020) | 0,52 (0,16) / 1,44 (0,43) | +3,3, +0,2, +5,8 |
| 2 | 11,68 (2,32) / 12,85 (2,39) | 0,490 (0,031) / 0,488 (0,032) | 0,85 (0,15) / 1,34 (0,22) | +0,5, 0,0, +3,2 |
| 3 | 9,38 (4,09) / 12,14 (2,23) | 0,478 (0,055) / 0,462 (0,030) | 0,64 (0,27) / 1,21 (0,24) | +0,7, −0,3, +2,1 |
| 4 | 8,62 (1,96) / 11,17 (2,57) | 0,491 (0,051) / 0,486 (0,033) | 0,58 (0,17) / 1,14 (0,26) | +1,3, −0,1, +3,3 |
| 5 | 8,45 (1,08) / 9,70 (1,52) | 0,447 (0,016) / 0,446 (0,039) | 0,60 (0,08) / 0,89 (0,24) | +1,2, 0,0, +3,5 |

- **Talar se movió más que su desvío:** la media de las ventanas sube de 2,1 a 5,8 desvíos por semilla, de 0,52-0,85 a
  0,89-1,44 árboles. En la primera vuelta, los árboles llegaban al 1,0 en 2 de 45 ventanas; ahora, en 32 de 45. Pero la
  media queda cerca del mínimo (en S5, abajo), así que la condición 1, ventana por ventana, cae de un lado o del otro.
- **El giro no se movió:** de −0,3 a +0,2 desvíos. Llega al 0,50 en 7 de 45 ventanas (la primera vuelta, 15 de 45). El
  techo lo había subido (de 0,357-0,456 en la sesión 7 a 0,467-0,514); el rebrote, no.
- **Las manzanas, de +0,5 a +3,3 desvíos;** la condición 1 de comer sigue firme (5 de 5 en todas las ventanas).

**Con la salida más alta** (`analizar_eco.py ... --examen examen_mas_alta.csv`, sin criterio): comen de 2,05 a 3,37 y
giran de 0,328 a 0,535 (S1 2,65 / 0,535; S2 2,94 / 0,481; S3 2,05 / 0,380; S4 3,37 / 0,523; S5 2,52 / 0,328); talan de
0,18 a 0,34, con una precisión de 0,249 a 0,527. Comer, 0 y 2 de 5; talar, 0 y 1 de 5: no aprendido en los dos. En la
primera vuelta comían de 1,28 a 2,02 y talaban de 0,01 a 0,12.

**Se informa, sin criterio** (las cuentas, de la corrida entera; `examen_hacha`, `examen_balance` y las muertes en el
examen, de sus 3 últimos exámenes). Al lado, la primera vuelta (de [#eco-ppo-vuelta1](#eco-ppo-vuelta1)):

| S | Vuelta | Vivos al final | Nacimientos | Inmigrantes | Muertes: hambre / vejez | Energía al final | Árboles cortados | Con el hacha al final | `examen_hacha` | `examen_balance` | En el examen, mueren |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | segunda | 150 | 150.041 | 0 | 296 / 149.695 | 162,3 | 776.859 | 96 | 0,134 | +63,22 | 14 de 768 (2%) |
| 1 | primera | 150 | 150.017 | 0 | 237 / 149.730 | 140,0 | 326.989 | 47 | 0,077 | +52,60 | 2 de 768 (0%) |
| 2 | segunda | 150 | 150.094 | 0 | 255 / 149.789 | 151,1 | 790.739 | 82 | 0,130 | +68,63 | 7 de 768 (1%) |
| 2 | primera | 150 | 150.090 | 0 | 273 / 149.767 | 142,5 | 332.911 | 64 | 0,121 | +69,81 | 2 de 768 (0%) |
| 3 | segunda | 150 | 150.045 | 0 | 167 / 149.828 | 157,6 | 796.104 | 102 | 0,126 | +62,46 | 5 de 768 (1%) |
| 3 | primera | 150 | 150.076 | 0 | 243 / 149.783 | 138,4 | 331.392 | 78 | 0,206 | +112,05 | 0 de 768 (0%) |
| 4 | segunda | 150 | 150.060 | 0 | 339 / 149.671 | 155,9 | 775.736 | 90 | 0,116 | +56,68 | 2 de 768 (0%) |
| 4 | primera | 150 | 150.019 | 0 | 250 / 149.719 | 140,1 | 332.893 | 58 | 0,085 | +54,55 | 6 de 768 (1%) |
| 5 | segunda | 150 | 150.103 | 0 | 268 / 149.785 | 149,7 | 769.230 | 86 | 0,130 | +67,02 | 5 de 768 (1%) |
| 5 | primera | 150 | 150.041 | 0 | 162 / 149.829 | 125,3 | 331.791 | 74 | 0,126 | +66,78 | 0 de 768 (0%) |

- **La población, en 150 todo el tiempo:** nacen ~5.000 por tramo, tantos como mueren de vejez, y de hambre mueren de 167
  a 339 por corrida. La energía en la corrida, de 145 a 168 desde el 300.000 (la primera vuelta, de 120 a 149).
- **El mapa, menos talado:** de 8 a 16 árboles en pie en los 3 últimos exámenes (desde el 300.000, de 6 a 19; la
  primera vuelta, de 1 a 8 y de 1 a 15), con de 35 a 55 manzanas en el mapa (desde el 300.000, de 29 a 59). Cortan de
  769.230 a 796.104 árboles por corrida, 2,3 a 2,4 veces los de la primera vuelta.
- **En el examen, solos, casi no se mueren:** de 2 a 14 episodios de 768, con un balance de +56,7 a +68,6 por 1.000
  ticks (la primera vuelta, de 0 a 6 y de +52,6 a +112,1).
- **No aprende a moverse menos:** lo que gasta en avanzar y girar en el examen (la cuenta de [#eco-ppo](#eco-ppo)) da de
  7,6 a 16,5 por 1.000 ticks vividos, examen por examen, en los 3 últimos (la primera vuelta, de 7,7 a 13,4; el cerebro
  al azar, de 11,9 a 14,8).
- **Con el hacha tala más; ir a buscarla, sigue sin aprenderlo.** El que la agarra tala de 15,9 a 17,8 árboles en el
  episodio de 2.000 ticks (la primera vuelta, de 9,6 a 13,4; el talador da 7,52 por 1.000 ticks, ~15 por episodio) y la
  agarra antes (en el tick 287 a 456, contra 450 a 613). Pero la agarra en el 12 al 13% de los episodios en las 5
  semillas: S1 y S4, más que su cerebro al azar; S2, S3 y S5, menos. `examen_arboles` sube por lo que tala con el hacha,
  no por agarrarla más.

| S | Agarran el hacha: tick 0 / 3 últimos (primera vuelta) | Árboles por episodio con el hacha: tick 0 / 3 últimos (primera vuelta) | El tick en que la agarra, promedio en los 3 últimos (primera vuelta) |
|---|---|---|---|
| 1 | 0,090 / 0,134 (0,077) | 1,30 / 16,01 (9,64) | 382 (613) |
| 2 | 0,207 / 0,130 (0,121) | 2,68 / 17,77 (13,37) | 312 (450) |
| 3 | 0,297 / 0,126 (0,206) | 2,70 / 16,23 (11,05) | 417 (552) |
| 4 | 0,102 / 0,116 (0,085) | 2,88 / 17,47 (12,97) | 287 (529) |
| 5 | 0,293 / 0,130 (0,126) | 1,91 / 15,88 (11,05) | 456 (490) |

**La curva de los 31 exámenes** (sorteando: `examen_manzanas` / `examen_giro` / `examen_arboles` · con la salida más alta:
manzanas · los vivos en la corrida). **Sube en el primer tramo y no sigue subiendo:** S1 y S2 tienen sus mejores exámenes
antes del 1.000.000 (S1, de 22,60 a 24,16 manzanas y de 2,28 a 2,45 árboles del 400.000 al 700.000) y bajan en la
segunda mitad; S3 a S5, no. Del promedio de los exámenes de 300.000 a 1.600.000 al de 1.700.000 a 3.000.000, las
manzanas cambian de −5,32 (S1) a +2,02 (S5); el giro, de −0,031 a +0,030; los árboles, de −0,51 (S1) a +0,36 (S5).

<details>
<summary>La curva, examen por examen</summary>

| Tick | S1 | S2 | S3 | S4 | S5 |
|---|---|---|---|---|---|
| 0 | 1,19 / 0,306 / 0,06 · 0,08 · 100 | 3,61 / 0,327 / 0,28 · 0,21 · 100 | 4,53 / 0,319 / 0,40 · 0,14 · 100 | 1,61 / 0,330 / 0,15 · 0,08 · 100 | 4,12 / 0,327 / 0,28 · 0,15 · 100 |
| 100.000 | 5,42 / 0,398 / 0,57 · 2,50 · 150 | 5,00 / 0,464 / 0,43 · 3,18 · 150 | 4,76 / 0,420 / 0,43 · 1,21 · 150 | 19,56 / 0,584 / 1,63 · 3,07 · 150 | 3,89 / 0,418 / 0,42 · 2,95 · 150 |
| 200.000 | 17,70 / 0,521 / 1,70 · 3,82 · 150 | 14,79 / 0,596 / 1,38 · 5,81 · 150 | 14,34 / 0,534 / 1,17 · 1,91 · 150 | 5,33 / 0,386 / 0,47 · 2,55 · 150 | 13,02 / 0,453 / 1,11 · 3,60 · 150 |
| 300.000 | 15,09 / 0,488 / 1,60 · 1,61 · 150 | 20,78 / 0,583 / 1,75 · 3,18 · 150 | 5,86 / 0,376 / 0,60 · 2,33 · 150 | 19,29 / 0,511 / 1,77 · 3,14 · 150 | 8,34 / 0,463 / 0,71 · 1,94 · 150 |
| 400.000 | 23,03 / 0,516 / 2,38 · 4,19 · 150 | 13,04 / 0,512 / 1,26 · 2,20 · 150 | 6,26 / 0,499 / 0,57 · 2,99 · 150 | 12,17 / 0,483 / 1,30 · 2,28 · 150 | 12,88 / 0,410 / 1,00 · 1,90 · 150 |
| 500.000 | 24,16 / 0,488 / 2,45 · 2,28 · 150 | 17,22 / 0,514 / 1,86 · 2,79 · 150 | 12,73 / 0,485 / 1,10 · 1,89 · 150 | 16,07 / 0,537 / 1,64 · 3,03 · 150 | 6,59 / 0,428 / 0,53 · 1,74 · 150 |
| 600.000 | 23,25 / 0,523 / 2,44 · 2,64 · 150 | 14,45 / 0,514 / 1,55 · 3,16 · 150 | 17,92 / 0,526 / 1,65 · 4,40 · 150 | 10,28 / 0,469 / 1,01 · 2,13 · 150 | 7,36 / 0,435 / 0,69 · 1,08 · 150 |
| 700.000 | 22,60 / 0,462 / 2,28 · 2,10 · 150 | 19,55 / 0,544 / 2,11 · 3,86 · 150 | 14,63 / 0,544 / 1,18 · 2,16 · 150 | 12,10 / 0,524 / 1,20 · 4,37 · 150 | 8,25 / 0,438 / 0,65 · 1,84 · 150 |
| 800.000 | 18,67 / 0,443 / 1,76 · 3,53 · 150 | 13,39 / 0,562 / 1,38 · 6,68 · 150 | 12,21 / 0,444 / 1,03 · 1,41 · 150 | 5,79 / 0,483 / 0,50 · 1,67 · 150 | 6,77 / 0,503 / 0,53 · 2,21 · 150 |
| 900.000 | 12,89 / 0,434 / 1,36 · 1,86 · 150 | 16,49 / 0,501 / 1,83 · 1,94 · 150 | 14,02 / 0,499 / 1,40 · 2,41 · 150 | 10,45 / 0,504 / 1,14 · 3,54 · 150 | 6,54 / 0,381 / 0,50 · 1,67 · 150 |
| 1.000.000 | 12,43 / 0,438 / 1,38 · 1,84 · 150 | 11,52 / 0,497 / 1,15 · 1,66 · 150 | 9,18 / 0,466 / 0,71 · 1,62 · 150 | 10,26 / 0,471 / 1,10 · 4,23 · 150 | 10,40 / 0,402 / 0,81 · 1,81 · 150 |
| 1.100.000 | 16,97 / 0,443 / 1,61 · 2,70 · 150 | 7,11 / 0,432 / 0,67 · 1,61 · 150 | 12,18 / 0,447 / 1,08 · 2,55 · 150 | 8,11 / 0,400 / 0,82 · 1,92 · 150 | 10,01 / 0,441 / 0,82 · 1,95 · 150 |
| 1.200.000 | 15,33 / 0,458 / 1,63 · 2,54 · 150 | 17,18 / 0,515 / 1,74 · 3,48 · 150 | 7,99 / 0,412 / 0,77 · 1,93 · 150 | 6,93 / 0,389 / 0,72 · 1,77 · 150 | 9,77 / 0,483 / 0,78 · 2,50 · 150 |
| 1.300.000 | 13,49 / 0,462 / 1,49 · 2,22 · 150 | 13,78 / 0,440 / 1,41 · 1,41 · 150 | 14,84 / 0,441 / 1,29 · 1,83 · 150 | 9,91 / 0,422 / 0,99 · 1,99 · 150 | 9,30 / 0,421 / 0,71 · 2,26 · 150 |
| 1.400.000 | 10,69 / 0,472 / 1,05 · 2,26 · 150 | 10,74 / 0,433 / 1,06 · 1,53 · 150 | 14,47 / 0,496 / 1,40 · 1,65 · 150 | 8,94 / 0,485 / 0,97 · 3,02 · 150 | 8,36 / 0,362 / 0,78 · 1,52 · 150 |
| 1.500.000 | 12,71 / 0,411 / 1,40 · 2,20 · 150 | 15,55 / 0,476 / 1,66 · 3,66 · 150 | 13,70 / 0,436 / 1,36 · 1,82 · 150 | 13,03 / 0,517 / 1,30 · 3,43 · 150 | 11,03 / 0,449 / 1,01 · 1,38 · 150 |
| 1.600.000 | 9,11 / 0,447 / 0,96 · 1,15 · 150 | 11,47 / 0,503 / 1,13 · 2,68 · 150 | 9,93 / 0,488 / 0,87 · 1,27 · 150 | 10,60 / 0,513 / 1,10 · 2,59 · 150 | 6,45 / 0,381 / 0,53 · 1,33 · 150 |
| 1.700.000 | 13,36 / 0,482 / 1,49 · 1,90 · 150 | 8,15 / 0,474 / 0,88 · 3,11 · 150 | 21,83 / 0,502 / 2,48 · 3,23 · 150 | 14,88 / 0,543 / 1,58 · 4,08 · 150 | 8,34 / 0,418 / 0,83 · 2,20 · 150 |
| 1.800.000 | 7,85 / 0,456 / 0,84 · 1,99 · 150 | 13,24 / 0,526 / 1,42 · 2,91 · 150 | 13,54 / 0,486 / 1,50 · 3,04 · 150 | 6,65 / 0,442 / 0,65 · 3,26 · 150 | 8,31 / 0,368 / 0,76 · 1,97 · 150 |
| 1.900.000 | 7,42 / 0,488 / 0,79 · 1,35 · 150 | 9,94 / 0,457 / 0,97 · 2,31 · 150 | 15,82 / 0,473 / 1,63 · 2,26 · 150 | 8,85 / 0,516 / 0,91 · 4,31 · 150 | 7,14 / 0,422 / 0,61 · 2,15 · 150 |
| 2.000.000 | 12,97 / 0,482 / 1,29 · 2,97 · 150 | 11,04 / 0,448 / 1,23 · 1,81 · 150 | 10,66 / 0,471 / 1,23 · 1,69 · 150 | 11,62 / 0,469 / 1,18 · 3,94 · 150 | 14,75 / 0,478 / 1,49 · 2,71 · 150 |
| 2.100.000 | 10,94 / 0,504 / 1,14 · 1,96 · 150 | 10,11 / 0,439 / 1,09 · 1,57 · 150 | 8,37 / 0,332 / 0,79 · 1,28 · 150 | 16,10 / 0,565 / 1,61 · 4,21 · 150 | 8,91 / 0,472 / 0,78 · 2,69 · 150 |
| 2.200.000 | 12,94 / 0,450 / 1,30 · 2,32 · 150 | 10,18 / 0,460 / 1,02 · 1,64 · 150 | 11,35 / 0,509 / 1,23 · 1,94 · 150 | 11,00 / 0,515 / 1,14 · 4,43 · 150 | 7,05 / 0,348 / 0,67 · 1,35 · 150 |
| 2.300.000 | 10,09 / 0,462 / 1,12 · 3,05 · 150 | 11,06 / 0,497 / 1,09 · 2,45 · 150 | 17,04 / 0,428 / 1,80 · 1,46 · 150 | 15,15 / 0,521 / 1,55 · 5,36 · 150 | 13,14 / 0,484 / 1,38 · 2,15 · 150 |
| 2.400.000 | 7,96 / 0,486 / 0,84 · 1,71 · 150 | 13,03 / 0,519 / 1,41 · 4,47 · 150 | 11,29 / 0,397 / 1,23 · 1,55 · 150 | 14,08 / 0,561 / 1,38 · 6,36 · 150 | 9,47 / 0,482 / 0,86 · 2,81 · 150 |
| 2.500.000 | 11,71 / 0,522 / 1,25 · 3,65 · 150 | 17,51 / 0,507 / 2,10 · 4,44 · 150 | 9,23 / 0,432 / 1,11 · 1,42 · 150 | 8,47 / 0,452 / 0,85 · 5,53 · 150 | 14,70 / 0,495 / 1,55 · 3,02 · 150 |
| 2.600.000 | 16,70 / 0,475 / 1,77 · 2,36 · 150 | 10,28 / 0,451 / 0,95 · 1,16 · 150 | 13,66 / 0,419 / 1,50 · 1,86 · 150 | 12,46 / 0,401 / 1,45 · 3,97 · 150 | 11,87 / 0,488 / 1,17 · 1,93 · 150 |
| 2.700.000 | 14,00 / 0,464 / 1,63 · 2,65 · 150 | 8,57 / 0,380 / 0,97 · 1,83 · 150 | 8,18 / 0,438 / 0,84 · 1,89 · 150 | 12,52 / 0,470 / 1,18 · 4,50 · 150 | 16,51 / 0,543 / 1,88 · 2,66 · 150 |
| 2.800.000 | 7,76 / 0,501 / 0,87 · 2,71 · 150 | 9,10 / 0,481 / 0,96 · 3,90 · 150 | 9,60 / 0,524 / 1,08 · 2,49 · 150 | 6,86 / 0,449 / 0,79 · 2,91 · 150 | 9,97 / 0,522 / 1,10 · 1,52 · 150 |
| 2.900.000 | 8,44 / 0,473 / 0,84 · 2,25 · 150 | 12,53 / 0,488 / 1,51 · 2,60 · 150 | 11,30 / 0,502 / 1,25 · 1,92 · 150 | 9,13 / 0,509 / 0,95 · 3,60 · 150 | 9,83 / 0,513 / 1,02 · 4,41 · 150 |
| 3.000.000 | 13,80 / 0,506 / 1,51 · 3,01 · 150 | 9,08 / 0,468 / 1,00 · 2,31 · 150 | 7,51 / 0,393 / 0,75 · 1,75 · 150 | 11,84 / 0,461 / 1,30 · 3,61 · 150 | 10,42 / 0,379 / 0,99 · 1,62 · 150 |

</details>

**El examen en el mapa de su foto** (decisión 26; `diagnostico_eco.py --aprendiz ppo --tanda
results/eco_s{s}_ppo_techo150_rebrote100 --salida results/eco_diag_ppo_techo150_rebrote100`: el cerebro de
`foto_3000000.npz` en los 64 lugares, 256 episodios por mundo, cada uno frente al recolector del mismo mundo, con el
rebrote del examen, 300). Al lado, la primera vuelta; los mundos B y C de cada tanda salen de su foto:

| S | Mundo (árboles / manzanas): segunda; primera | Recolector: segunda; primera | Sorteando (proporción): segunda; primera | Salida más alta (proporción): segunda | Segunda, sorteando: balance / mueren / giro / árboles / hacha |
|---|---|---|---|---|---|
| 1 | A (40 / 70; 40 / 70) | 11,33; 11,33 | 13,80 (1,22); 13,77 (1,21) | 3,01 (0,27) | +97,41 / 2,7% / 0,506 / 1,51 / 0,215 |
|  | B (16 / 36; 6 / 39) | 6,65; 7,60 | 6,36 (0,96); 12,69 (1,67) | 2,94 (0,44) | +32,50 / 0% / 0,534 / 0,67 / 0,121 |
|  | C (16 / 70; 6 / 70) | 17,07; 16,86 | 15,89 (0,93); 23,14 (1,37) | 4,17 (0,24) | +122,75 / 0% / 0,514 / 1,38 / 0,305 |
| 2 | A (40 / 70; 40 / 70) | 11,33; 11,33 | 9,08 (0,80); 13,38 (1,18) | 2,31 (0,20) | +59,78 / 0,4% / 0,468 / 1,00 / 0,105 |
|  | B (10 / 55; 3 / 34) | 13,34; 8,18 | 7,00 (0,52); 10,17 (1,24) | 4,93 (0,37) | +39,54 / 0,4% / 0,450 / 0,38 / 0,082 |
|  | C (10 / 70; 3 / 70) | 15,94; 13,21 | 8,88 (0,56); 22,47 (1,70) | 5,87 (0,37) | +57,42 / 0,4% / 0,478 / 0,45 / 0,105 |
| 3 | A (40 / 70; 40 / 70) | 11,33; 11,33 | 7,51 (0,66); 9,51 (0,84) | 1,75 (0,15) | +42,97 / 0% / 0,393 / 0,75 / 0,082 |
|  | B (11 / 43; 8 / 35) | 7,75; 6,07 | 10,81 (1,40); 10,92 (1,80) | 3,44 (0,44) | +75,88 / 0% / 0,430 / 0,93 / 0,238 |
|  | C (11 / 70; 8 / 70) | 13,90; 12,83 | 12,57 (0,90); 13,63 (1,06) | 5,00 (0,36) | +92,65 / 0% / 0,395 / 0,87 / 0,215 |
| 4 | A (40 / 70; 40 / 70) | 11,33; 11,33 | 11,84 (1,04); 8,25 (0,73) | 3,61 (0,32) | +77,04 / 0,8% / 0,461 / 1,30 / 0,160 |
|  | B (10 / 48; 7 / 39) | 9,86; 6,57 | 13,60 (1,38); 3,77 (0,57) | 10,07 (1,02) | +96,64 / 1,6% / 0,514 / 1,22 / 0,340 |
|  | C (10 / 70; 7 / 70) | 12,82; 15,52 | 17,10 (1,33); 11,76 (0,76) | 12,24 (0,95) | +130,73 / 0,8% / 0,473 / 1,12 / 0,367 |
| 5 | A (40 / 70; 40 / 70) | 11,33; 11,33 | 10,42 (0,92); 11,70 (1,03) | 1,62 (0,14) | +71,18 / 0,4% / 0,379 / 0,99 / 0,133 |
|  | B (11 / 38; 1 / 42) | 6,16; 8,72 | 5,68 (0,92); 17,81 (2,04) | 2,88 (0,47) | +24,78 / 0% / 0,364 / 0,54 / 0,109 |
|  | C (11 / 70; 1 / 70) | 13,20; 15,69 | 11,23 (0,85); 23,23 (1,48) | 5,48 (0,42) | +78,46 / 0% / 0,368 / 0,60 / 0,144 |

- **En el mapa del examen (A), el cerebro del 3.000.000 come de 0,66 a 1,22 del recolector** (la primera vuelta, de
  0,73 a 1,21). Es un examen solo por semilla.
- **En el mapa de su foto (B), ahora con 10 a 16 árboles en pie** (la primera vuelta, de 1 a 8), come de 0,52 a 1,40
  del recolector (antes, de 0,57 a 2,04) y tala de 0,38 a 1,22 árboles; con 70 manzanas (C), de 0,56 a 1,33 del
  recolector (antes, de 0,76 a 1,70). El giro, en B y C, de 0,364 a 0,534 (antes, de 0,430 a 0,637).
- **Casi no se muere en ningún mundo** (de 0 a 2,7%), con balance positivo en las 15 filas. Con la salida más alta come
  de 0,14 a 0,47 del recolector, salvo S4 en B y C (1,02 y 0,95).

**Lo que se vio, sin criterio** (no es un diagnóstico; con lo medido, decide Fer):
- **El rebrote movió talar, como apuntaba:** de 2,1 a 5,8 desvíos entre ventanas, y con el hacha tala ~16 a 18 árboles
  por episodio. Por el criterio, "Talar aprendido", con la condición 1 en el umbral: según la ventana, de 2 a 5 semillas.
- **Ir a buscar el hacha no lo aprendió:** la agarra en el 12 al 13% de los episodios, menos que su cerebro al azar en
  S2, S3 y S5. Lo que subió es lo que hace con ella.
- **El giro no se movió,** y es lo que separa la prueba chica de pasar: comer cumple la condición 1 en todas las ventanas
  y la 2 en 7 de 45. De los dos cambios del mundo, el techo lo subió una vez (de ~0,40 a ~0,48) y el rebrote, nada.

**Comparado con la primera vuelta** (el mismo examen, sorteando):

| | PPO, primera vuelta (rebrote 300) | PPO, segunda vuelta (rebrote 100) |
|---|---|---|
| Comer: condición 1 / 2 | 5 / 2 de 5 | 5 / 0 de 5 |
| Talar: condición 1 / 2 | 1 / 5 de 5 | 5 / 5 de 5 |
| Manzanas en los 3 últimos | de 8,49 a 14,70 | de 9,28 a 10,24 |
| Giro | de 0,467 a 0,514 | de 0,470 a 0,493 |
| Árboles | de 0,37 a 1,14 | de 1,01 a 1,16 |
| El giro en 0,50 o más, por ventana | 15 de 45 | 7 de 45 |
| Los árboles en 1,0 o más, por ventana | 2 de 45 | 32 de 45 |
| Frente al recolector en el mapa del examen (el 3.000.000) | de 0,73 a 1,21 | de 0,66 a 1,22 |
| Lo que gasta en moverse en el examen | de 7,7 a 13,4 | de 7,6 a 16,5 |
| Agarran el hacha | de 0,077 a 0,206 | de 0,116 a 0,134 (al azar, de 0,090 a 0,297) |
| Árboles por episodio con el hacha | de 9,6 a 13,4 | de 15,9 a 17,8 |
| Árboles en pie en la corrida, desde el 300.000 | de 1 a 15 | de 6 a 19 |
| La tanda | 3 h 12 min | 2 h 56 min |

<details>
<summary>SHA-256 de los CSV (la tanda, desde ee72fd7, y el diagnóstico en results/eco_diag_ppo_techo150_rebrote100/)</summary>

| Corrida | `corrida.csv` | `examen.csv` | `examen_mas_alta.csv` |
|---|---|---|---|
| `eco_s1_ppo_techo150_rebrote100` | `51377f33ef68aa346deaa2964298b92dc940909a28af0d0779a0f4e8bc844a01` | `9627c48dd728f0134ad19ec575d5aa3d79c7b613bfc2e27312d99ef220b6ca3a` | `1548aa4cadf4bf2ddc103913441d8c61590c77f9bcfcc81c603f0bbd071f6cf9` |
| `eco_s2_ppo_techo150_rebrote100` | `35e7accd98bfa3b6ddaa6a18546741651e04546a322e8bf8ebf90cf761f5c2ed` | `588d743a2e80c08fc0416ac4d14983ff8d23ae846ac4648f9c0940c116487a42` | `84a8e7b5ce2e602d806e7ad3f20b7cf869a0943479a001ea87f7ad7d6d14a4a6` |
| `eco_s3_ppo_techo150_rebrote100` | `fdc7297b7d782da1e7572a29df70a7149b4792a6c563377a9c29eaf5a48c14ed` | `ccccf7a3a2a91d3995dd53cf1bcd2a2a32029bd96aa2408ee0e0eef87a641ebc` | `f6ca1d634959a1ee4d84bfc65e4d022f4b08e391ef4460a2cd737f2579455f9b` |
| `eco_s4_ppo_techo150_rebrote100` | `2863cad1952e077e479035c2fcb8016a57608e0a02987be2ca039a315cc79730` | `d9726f3c7145b80154c035bcefa7df6b431b4ca83634da646f8ba4c85650acf5` | `425823a54d1757c0143a8f773a3c5fd63cb78159c53aad28c8863e57ccd16ef4` |
| `eco_s5_ppo_techo150_rebrote100` | `681020f84395c30ecdd3edc79dd9614ee3c1eb1531b2aa0173b700803b146994` | `d04da72109f421da3adae013f814dade7e443b48d9370e51b0816080d115f68c` | `8825304cf409ce2334ccbc22081c43f5fcba60c7836fa0b6ecf82589e071719e` |

| Archivo del diagnóstico | Filas | SHA-256 |
|---|---|---|
| `b_episodios.csv` | 19.200 | `c3766a7a08f850f9d1007c4a8d88f9236c59c06d234b9b0f61f4df6c9076bf9f` |
| `b_resumen.csv` | 75 | `b0210472962cc523d89a97dd0b11c9ccb5616f59596626f81a5b9f1baba55a38` |

</details>

### La propuesta y lo que decidió Fer

Se le presentaron a Fer tres caminos, con sus contras (la decisión 32 del spec):
1. **Un diagnóstico del giro** (la recomendada): una sesión que mide, sin cambiar la simulación, por qué el giro se queda
   en ~0,48. Con el cerebro del 3.000.000 en el examen, en los ticks con una manzana a un costado: qué rayo la ve, a qué
   distancia, si hay otra adelante, si hay hacha o árbol a la vista, y qué hace la red frente a lo que haría el
   recolector. Con eso, Fer elige el cambio de la tercera vuelta (cada vuelta: diagnóstico → un cambio → tanda). Contras:
   una sesión sin tanda; puede mostrar que en muchos de esos ticks no girar paga, y el criterio no cambia por eso (está
   escrito: decisión 15).
2. **Cerrar el spec:** comer, "No aprendido: come más sin ir a buscar la comida" (el giro en el umbral, quieto con el
   rebrote); talar, "Talar aprendido", en el umbral. La prueba chica no pasa, y el spec del puzzle no arranca. Contra:
   queda a una condición.
3. **Una tercera vuelta directa,** con un cambio sin diagnóstico (por ejemplo, la red de PPO de 64×64, la candidata del
   spec). Contras: nada de lo medido apunta a la capacidad; cambia el aprendiz (decisión 18) y hace la tanda más lenta, y
   puede bajar talar, que está en el umbral.

**Fer eligió la 1 el 2026-12-02** (la decisión 32 del spec). Las ramas de esta tanda no cambian: comer, "No aprendido:
come más sin ir a buscar la comida"; talar, "Talar aprendido", con la condición 1 en el umbral (LEC-042). El techo en 150
y el rebrote en 100 quedan para la tercera vuelta, que se lee contra esta y con talar en las ventanas al lado: un cambio
que mueva el giro no puede dar por resuelto talar.

---

<a id="eco-giro"></a>
## PPO en el núcleo nuevo: el diagnóstico del giro (2026-12-02, fase 4, decisión 32)

**Por qué** (la fase 4 del spec [Un ecosistema que aprenda solo](../specs/active/ECOSISTEMA_SOLO.md), sesión 12): la
segunda vuelta dio comer "No aprendido: come más sin ir a buscar la comida", con el giro hacia la manzana de 0,470 a
0,493 contra el 0,50, y el rebrote no lo movió ([#eco-ppo-vuelta2](#eco-ppo-vuelta2)). Antes de la tercera vuelta, un
diagnóstico de por qué el giro se queda ahí, sin cambiar la simulación (decisión 32). El criterio no cambia (decisión
15): lo que diga es información para elegir el cambio.

**Lo que ya se sabe, de los CSV publicados** (el mundo A del diagnóstico de la sesión 11, `b_resumen.csv`): en el mismo
examen, el recolector gira hacia la manzana en el 0,885 de sus ticks con una manzana a un costado (101.883 en 256
episodios; el resto son ticks en que chocó, y entonces gira a la derecha), y el talador, que come 33,06 manzanas por
1.000 ticks (3 veces el recolector), en el 0,354: mientras va al árbol, la manzana a un costado no le importa. PPO de la
segunda vuelta pasa más ticks con una manzana a un costado que el recolector: de 361.031 a 408.418 en 768 episodios
(de ~470 a ~530 por episodio, contra ~400).

**Los cerebros.** Tres por semilla, todos de PPO y examinados sorteando, como en su examen (decisión 27):
- el del 3.000.000 de la segunda vuelta (`results/eco_s{s}_ppo_techo150_rebrote100/foto_3000000.npz`);
- el del 3.000.000 de la primera (`results/eco_s{s}_ppo_techo150/foto_3000000.npz`);
- el cerebro al azar (`foto_0.npz` de la segunda vuelta: el mismo de la primera y de la sesión 7).

### Las preguntas, escritas antes de medir

En el examen (el mundo A: los 4 mapas, los 64 lugares, 256 episodios por cerebro, con el azar del examen y su rebrote
de 300), cada tick con una manzana a un costado se anota con: el rayo que la ve (su ángulo, de 22,5° a 82,5°, y su lado)
y a qué distancia; la más cercana de las que ven los 2 rayos del centro, si hay (siempre más lejos que la del costado:
si no, la del centro sería la más cercana); el árbol más cercano a la vista; si tiene el hacha; si chocó; lo que decidió
(hacia, nada o al otro lado); lo que decidiría con la salida más alta; lo que haría el recolector; y la probabilidad de
girar hacia ella y la de no girar (el softmax del grupo de girar, sin sortear).

1. **¿Es la política o el sorteo?** La probabilidad media de girar hacia es el giro que se espera; la parte de los ticks
   en que "hacia" es la salida más alta del grupo dice qué prefiere la red.
   - Si "hacia" es la más alta en 2 de cada 3 ticks o más, y la probabilidad media queda en ~0,48, la red prefiere girar
     y el sorteo lo diluye: la política está repartida. Apunta a cómo aprende PPO (el coeficiente de entropía,
     `ppo_entropia` 0,01), no al mundo.
   - Si "hacia" es la más alta en la mitad de los ticks o menos, la red no prefiere girar en esos ticks, y las preguntas 2
     a 4 dicen dónde.
   - Cuando no gira hacia, si lo que hace es "nada" (sigue derecho) o "al otro lado": lo primero es una elección; lo
     segundo, ruido.
2. **¿Dónde está la manzana cuando no gira?** El giro y la probabilidad por ángulo (los dos lados juntos) y por
   distancia (de 9 a 49 px, de 50 a 99 y de 100 a 150), y "al paso": si siguiendo derecho la pasaría a menos de 20 px
   (el radio de comer), con la cuenta d · sen(ángulo) < 20 sobre el rayo (aproximada: la manzana puede estar a ±5 px del
   rayo).
   - **Si no gira sobre todo con la manzana al paso,** no girar paga: se la come igual y no paga el giro. El examen
     cuenta como no ir a buscar la comida ticks en que no hace falta. Es información para Fer; el criterio no cambia.
   - **Si gira hacia las cercanas y no hacia las lejanas** (de 100 a 150 px), aprendió a ir solo por lo cercano. Es lo
     que paga en la corrida: con 150 vivos, de 35 a 55 manzanas en el mapa y ~3 nuevas por tick (1,5 solas y ~1,6 de los
     árboles), una manzana dura del orden de 15 ticks (una cuenta, L = λW, no una medida), unos 45 px de camino, antes
     de que se la coma otro. Apunta a la competencia de la corrida (el mundo), y explicaría que el techo en 150 subiera el
     giro (de ~0,40 a ~0,48) y el rebrote no.
   - **Si no gira con la manzana muy al costado** (67,5° y 82,5°), a cualquier distancia: llevarla al centro toma de 10
     a 14 ticks de giro (0,1 rad por tick), y la red no lo hace. Apunta a que girar mucho no le paga en la corrida.
3. **¿Gira menos si ve otra manzana adelante?** El giro con y sin una manzana en los 2 rayos del centro. Si con otra
   adelante no gira y sin ella sí, va a la de adelante: no es no ir a buscar la comida, y es información para Fer, como
   el "al paso".
4. **¿Gira menos con el hacha, o con un árbol más cerca que la manzana?** Si con el hacha gira mucho menos, talar le
   quita giro en esos ticks, como al talador (0,354): es talar contra comer, y la parte de los ticks con el hacha dice
   cuánto del giro explica (la agarra en el 12 al 13% de los episodios: poco, salvo que sean muchos ticks). Si sin el
   hacha gira menos con un árbol más cerca que la manzana, el árbol le tapa el camino o lo distrae (la evolución
   golpeaba sin el hacha al lado de los árboles, [#eco-diagnostico](#eco-diagnostico)).
5. **¿Dónde subió?** Las mismas cuentas del cerebro al azar, de la primera vuelta y de la segunda: si el giro subió solo
   en algunas casillas (las cercanas, las de poco ángulo), lo aprendido es eso, y lo que falta está en las otras.
6. **Frente al recolector:** en esos mismos ticks, el recolector giraría hacia la manzana salvo si chocó con la manzana a
   la izquierda (gira a la derecha). Su giro en esos ticks es el de la regla, y "chocó" dice cuánto pesa chocar.

**Después:** con lo medido, una propuesta para Fer: el cambio de la tercera vuelta y su piloto, o el cierre (la
decisión 33).

### Cómo se mide

| Qué | Cómo |
|---|---|
| El script | `mediciones/diagnostico_giro.py`. Lee las fotos y escribe en `results/eco_diag_giro/` (nunca en las carpetas de las tandas); usa las funciones de `src/eco/` sin cambiarlas. El examen de cada cerebro se juega con una copia de `examen._jugar` (solo sorteando, la política de PPO) que, en cada tick con una manzana a un costado, anota la fila; el examen corre con `ParametrosEco()` (el rebrote de 300), como `examinar` |
| El control | Por episodio, las filas anotadas dan `costado` y `giro_hacia`, y los 256 episodios dan las filas de `examen.csv` del tick de la foto, en la carpeta de la foto (todas las columnas; el balance y la energía, con la tolerancia del redondeo, LEC-023). Si no, no repite el examen y no se lee. En los tests, la copia da lo mismo que `examinar_cerebros` |
| Las tablas | De los CSV del diagnóstico (LEC-016): `ticks.csv`, una fila por tick con una manzana a un costado, y `resumen.csv`, las cuentas de cada pregunta por semilla y cerebro |

### Lo que dio

Desde `main` en `222d6e0` más el script, con `python mediciones/diagnostico_giro.py`: 1 s por cerebro, 15 cerebros.
**Los controles pasan todos:**
- en los 15 cerebros, por episodio, las filas anotadas dan `costado` y `giro_hacia`, y los 256 episodios dan las filas
  de `examen.csv` del tick de la foto, columna por columna;
- en los tests, la copia de `_jugar` da lo mismo que `examinar_cerebros`, y el control falla con una decisión cambiada
  en las filas o un costado cambiado en `examen.csv`;
- el giro y los ticks a un costado de cada cerebro, sacados de `resumen.csv` por el script descartable de las tablas,
  son los de `examen_giro` y `examen_costado` de su `corrida.csv` (por ejemplo, la segunda vuelta en el 3.000.000: S1
  0,5057, S2 0,4680, S3 0,3927, S4 0,4611, S5 0,3791);
- la repetición (`--salida results/eco_diag_giro_repeticion`) da los dos CSV iguales byte a byte, y los SHA-256 de la
  tanda de la segunda vuelta son los publicados.

Es un examen por cerebro (el del 3.000.000), no los 3 del criterio: la segunda vuelta gira de 0,379 a 0,506 en este y de
0,470 a 0,493 en los 3 últimos. Salvo que se diga otra cosa, las tablas juntan las 5 semillas, pesando cada tick igual.

**1. ¿Es la política o el sorteo?** Por semilla, la segunda vuelta, y juntas, los tres cerebros:

| | Ticks a un costado | Giro (decidió hacia) | Probabilidad media de girar hacia | "Hacia" es la salida más alta | Sigue derecho | Al otro lado | El recolector giraría hacia |
|---|---|---|---|---|---|---|---|
| S1 | 137.048 | 0,506 | 0,505 | 0,567 | 0,320 | 0,175 | 0,913 |
| S2 | 118.366 | 0,468 | 0,467 | 0,490 | 0,349 | 0,183 | 0,947 |
| S3 | 104.845 | 0,393 | 0,394 | 0,363 | 0,463 | 0,144 | 0,872 |
| S4 | 132.430 | 0,461 | 0,460 | 0,489 | 0,358 | 0,181 | 0,810 |
| S5 | 123.091 | 0,379 | 0,380 | 0,315 | 0,497 | 0,123 | 0,964 |
| Segunda vuelta | 615.780 | 0,444 | 0,444 | 0,450 | 0,393 | 0,162 | 0,901 |
| Primera vuelta | 541.786 | 0,515 | 0,516 | 0,560 | 0,346 | 0,138 | 0,988 |
| Cerebro al azar | 905.645 | 0,323 | 0,323 | 0,249 | 0,348 | 0,329 | 0,964 |

- **No es el sorteo:** "hacia" es la salida más alta en la misma parte de los ticks que el giro (0,450 contra 0,444; en
  la primera vuelta, 0,560 contra 0,515). Es la segunda rama escrita: la red no prefiere girar en la mitad de esos ticks.
- Cuando no gira hacia, sobre todo sigue derecho (0,393), pero gira al otro lado en el 0,162 (el azar, 0,329).

**2. ¿Dónde está la manzana cuando no gira?** Por distancia (la parte de los ticks · el giro):

| La manzana a | Cerebro al azar | Primera vuelta | Segunda vuelta |
|---|---|---|---|
| 9 a 29 px | 0,116 · 0,314 | 0,132 · 0,686 | 0,113 · 0,647 |
| 30 a 49 | 0,235 · 0,319 | 0,180 · 0,608 | 0,147 · 0,553 |
| 50 a 69 | 0,202 · 0,323 | 0,156 · 0,563 | 0,150 · 0,465 |
| 70 a 89 | 0,132 · 0,324 | 0,126 · 0,535 | 0,147 · 0,460 |
| 90 a 109 | 0,132 · 0,325 | 0,142 · 0,458 | 0,148 · 0,391 |
| 110 a 129 | 0,106 · 0,330 | 0,147 · 0,391 | 0,164 · 0,350 |
| 130 a 150 | 0,079 · 0,330 | 0,117 · 0,321 | 0,131 · 0,285 |

- **Gira hacia las cercanas y casi nada hacia las lejanas:** de 100 a 150 px, la segunda vuelta gira 0,330, lo mismo
  que el cerebro al azar (0,329), y son el 36% de sus ticks a un costado (el azar, 24%). Por semilla, de 0,243 (S5,
  menos que su azar, 0,338) a 0,414 (S1). Por ángulo, el más bajo es el de 82,5° (0,346; el de 52,5°, 0,522); a 22,5°,
  gira 0,414 y sigue derecho 0,479.
- **"Al paso" no lo explica:** son el 16,5% de los ticks, y ahí gira más (0,572), porque son manzanas cercanas.
- Una cuenta, no el criterio: sin las de 100 a 150 px, el giro sería 0,509 en la segunda vuelta y 0,583 en la primera.

**3. ¿Gira menos si ve otra manzana adelante?** No: con otra en los 2 rayos del centro (el 12% de los ticks) gira 0,440,
y sin ella, 0,445.

**4. ¿Gira menos con el hacha, o con un árbol más cerca que la manzana?** (la parte de los ticks · el giro)

| | Cerebro al azar | Primera vuelta | Segunda vuelta |
|---|---|---|---|
| Con el hacha | 0,166 · 0,320 | 0,230 · 0,570 | 0,260 · 0,498 |
| Sin el hacha, con un árbol más cerca que la manzana | 0,421 · 0,328 | 0,560 · 0,450 | 0,631 · 0,392 |
| Sin el hacha, sin un árbol más cerca | 0,414 · 0,319 | 0,210 · 0,631 | 0,109 · 0,621 |

- **Con el hacha gira más, no menos** (0,498): talar no le quita el giro. La primera rama de la pregunta no va.
- **Sin el hacha y con un árbol más cerca que la manzana, gira 0,392, y es el 63% de los ticks.** Como el árbol antes
  va con la manzana lejos, el cruce con la distancia (un script descartable sobre `ticks.csv`, que da el giro de cada
  cerebro de la tabla de la pregunta 1). La segunda vuelta, sin el hacha (entre paréntesis, los ticks):

| La manzana a | Un árbol a 9-29 px | A 30-59 | A 60-99 | Sin un árbol más cerca que la manzana |
|---|---|---|---|---|
| 9 a 49 px | 0,575 (24.660) | 0,512 (3.049) | — | 0,625 (46.403, en 1.110 episodios) |
| 50 a 99 | 0,433 (146.523) | 0,490 (15.195) | 0,492 (3.603) | 0,615 (17.979, en 961) |
| 100 a 150 | 0,323 (182.071) | 0,345 (7.970) | 0,391 (4.748) | 0,602 (2.602, en 520) |

  En la primera vuelta, lo mismo: sin un árbol antes, 0,633, 0,627 y 0,610; con uno a 9-29 px, 0,622, 0,509 y 0,363.
  Por semilla (la segunda vuelta, sin el hacha, con la manzana de 50 a 150 px), sin un árbol antes / con uno: S1 0,628
  / 0,471; S2 0,621 / 0,419; S3 0,588 / 0,327; S4 0,624 / 0,397; S5 0,598 / 0,280.
- **Lejos de los árboles, gira ~0,60 a cualquier distancia, en las 5 semillas. Pegado a un árbol** (el tronco a menos
  de 30 px), **gira hacia la manzana lejana como el cerebro al azar.** La distancia sola no lo explica: lo que baja el
  giro es la manzana lejos con el árbol al lado.
- **Y pasa cada vez más tiempo pegado:** un árbol a 9-29 px en el 66% de sus ticks a un costado (la primera vuelta, el
  52%; el cerebro al azar, en el mismo mapa, el 30%).

**5. ¿Dónde subió?** Del cerebro al azar a la segunda vuelta, en las cercanas (de 0,32 a 0,65 de 9 a 29 px) y en las
medias, y nada de 100 a 150 px (de 0,329 a 0,330). De la primera vuelta a la segunda bajó en todos los tramos (lo más,
de 50 a 109 px), con más tiempo pegado a un árbol.

**6. Frente al recolector:** en los ticks de la segunda vuelta, el recolector giraría hacia la manzana en el 0,901 (en
los de la primera, 0,988): la segunda vuelta chocó en el 12,4% de sus ticks a un costado (la primera, 2,8%; el azar,
7,5%), casi siempre contra un tronco (el 99% con un árbol a 9-29 px). Pero chocada gira 0,461: chocar no explica el
giro. La segunda vuelta tiene además la manzana a la izquierda en el 59,5% de sus ticks (la primera, 44,4%) y gira
menos hacia ese lado (0,410 contra 0,495).

**En la corrida, sin criterio** (una cuenta sobre las fotos del 3.000.000, con un script descartable, LEC-016): la
parte de los vivos con el centro a menos de 43 px del de un árbol en pie (el tronco a menos de 29 px), contra 200.000
puntos al azar del mapa de la foto en lugares para un agente. Es una foto por semilla, de 48 a 68 vivos sin el hacha.

| S | Árboles en pie | Sin el hacha | Con el hacha | Al azar |
|---|---|---|---|---|
| 1 | 16 | 0,17 | 0,09 | 0,09 |
| 2 | 10 | 0,15 | 0,10 | 0,06 |
| 3 | 11 | 0,10 | 0,06 | 0,06 |
| 4 | 10 | 0,15 | 0,13 | 0,06 |
| 5 | 11 | 0,12 | 0,13 | 0,06 |

Sin el hacha están junto a un árbol de 1,7 a 2,5 veces lo que daría el azar; con el hacha, de 1,0 a 2,2. En la primera
vuelta, con de 1 a 8 árboles en pie, de 0,00 a 0,21 contra 0,01 a 0,05.

### El diagnóstico

- **El giro se queda en ~0,48 por la manzana lejana con un árbol al lado.** Sin el hacha y lejos de los árboles, PPO
  gira hacia la manzana ~0,60 a cualquier distancia, en las 5 semillas; pegado a un árbol, hacia la lejana gira como el
  cerebro al azar. En el mapa del examen (40 árboles) pasa 2 de cada 3 ticks con una manzana a un costado pegado a un
  árbol, cada vez más (del 52% en la primera vuelta al 66% en la segunda, con el rebrote).
- **No es el sorteo, ni el "al paso", ni otra manzana adelante, ni talar:** las primeras ramas escritas de las preguntas
  1 a 4 no van. Es la segunda de la 4: el árbol lo distrae.
- **Por qué está pegado a un árbol, no lo dice esto.** En la corrida también se juntan junto a los árboles sin el hacha
  (el doble que el azar, en una foto). Una explicación que cierra, sin medir: ahí, junto a un árbol caen las 6 manzanas
  cuando lo corta otro (en la evolución, del 7 al 19% de lo que comían venía de árboles ajenos, [#eco-diagnostico](#eco-diagnostico));
  solo en el examen, sin el hacha, nadie lo corta. Sería otra vez la corrida entrenando para un mundo que el examen no
  tiene (LEC-037). La otra explicación es de la red: el tronco a menos de 30 px entra fuerte (más de 0,8) y tapa a la
  manzana lejana, que entra débil (menos de 0,33). Las dos se separan midiendo en la corrida.
- Leída sola, la tabla por distancia apuntaba a otra rama de las escritas (la 2, "va solo por lo cercano", la
  competencia de la corrida): el 88% de los ticks con la manzana de 100 a 150 px tienen un árbol más cerca, y la
  distancia se llevaba el efecto del árbol. Cruzadas, la distancia sola no lo explica (LEC-044).

### La propuesta y lo que decidió Fer

Se le presentaron a Fer tres caminos, con sus contras (la decisión 33 del spec):
1. **Medir en la corrida por qué está pegado a los árboles** (la recomendada): una sesión que no cambia la simulación.
   Desde la foto del 3.000.000, la corrida con el cerebro de PPO congelado y sorteando, contando de qué vive cada uno
   (manzanas aparecidas solas, de un árbol que cortó él, de uno que cortó otro) y qué hace pegado a un árbol sin el
   hacha. Separa las dos explicaciones, y con eso se elige el cambio de la tercera vuelta. Contras: otra sesión sin
   tanda; hace falta código (la pregunta a de `diagnostico_eco.py` no anda con PPO); y puede dar "las dos cosas".
2. **La tercera vuelta, directa,** con un cambio de la corrida (con un flag, el examen igual) que saque el premio de
   esperar junto al árbol; por ejemplo, que la energía de talar vaya al que corta, sin soltar manzanas. Contras: la
   causa no está confirmada (si es la red, no mueve el giro); toca talar, que está en el umbral; la regla hay que
   diseñarla; la tanda son unas 3 h.
3. **Cerrar el spec:** comer, "No aprendido: come más sin ir a buscar la comida", con este diagnóstico; talar, "Talar
   aprendido", en el umbral. La prueba chica no pasa y el spec del puzzle no arranca. Contra: queda a una condición.

**Fer eligió la 1 el 2026-12-03** (la decisión 33 del spec). Las ramas de la segunda vuelta no cambian; el criterio
tampoco (decisión 15).

<details>
<summary>SHA-256 de los CSV del diagnóstico (results/eco_diag_giro/, desde 222d6e0 con el script)</summary>

| Archivo | Filas | SHA-256 |
|---|---|---|
| `ticks.csv` | 2.063.211 | `106bcb58e16a407f0e046caad7945138a70a0ec22d45f95b8f4e3c5d273b2ec0` |
| `resumen.csv` | 600 | `a301652bc8717ab3e5274401fb3157a7ce0ecc5c05f9957930af05af428a5835` |

</details>
