# Spec: Un ecosistema que aprenda solo

**Estado:** 🟢 Activo — en ejecución desde el 2026-11-28 (la fase 0 cerrada en las sesiones 1 y 2, la 1, el visor, en la 3, y la fase 2 en la 4 y la 5: comer y talar, no aprendidos, y el diagnóstico: la corrida tala el mapa y entrena en otro mundo que el del examen; sigue PPO, como está, decisión 26; la fase 3, PPO, con el código en la sesión 6, donde PPO pasó a examinarse sorteando, decisión 27, y la tanda en la 7: comer y talar, no aprendidos; la fase 4 sigue con PPO, un cambio por vez, decisión 28, y la primera vuelta, con el techo en 150, decisión 29, con su tanda en la sesión 8 y su lectura en la 9: comer y talar, no aprendidos, más cerca; sigue la segunda vuelta, el rebrote en 100 ticks en la corrida, decisión 30, con su código y su piloto en la sesión 10 y su tanda, decisión 31, leída en la sesión 11: talar, aprendido, en el umbral, y comer, no aprendido, por el giro; sigue un diagnóstico del giro, decisión 32, hecho en la sesión 12: el giro se pierde pegado a los árboles sin el hacha; sigue medir en la corrida por qué, decisión 33); decisiones cerradas con Fer el 2026-11-28 (siete rondas), la 26 a la 28 el 2026-11-29, la 29 y la 30 el 2026-11-30, la 31 el 2026-12-01, la 32 el 2026-12-02 y la 33 el 2026-12-03
**Prioridad:** Alta — es el ítem 8 del [BACKLOG](../../product/BACKLOG.md), que va antes que el 6 y el 7 (Fer, 2026-11-28)
**Gate:** Ninguno
**Bloquea:** el spec del puzzle en el núcleo nuevo (se diseña solo si pasa la prueba chica) y las mecánicas nuevas (ítem 6), que corren sobre el núcleo nuevo
**Depende de:** lo aprendido en v1 ([Que aprendan el puzzle solos](../done/PUZZLE_SOLOS.md), [El hacha y los árboles](../done/HACHA_Y_ARBOLES.md) y las [lecciones](../../operations/LECCIONES_APRENDIDAS.md)), la propuesta de [mejoras futuras](../../product/mejoras_futuras.md#un-ecosistema-que-aprenda-solo--2026-11-28) y lo medido en la sesión de diseño (abajo)

---

## Problema

v1 llegó a su techo. Al cerrar [El hacha y los árboles](../done/HACHA_Y_ARBOLES.md) quedó esto, medido:

- **Aprenden la suma de premios que diseñamos, por el camino más barato.** Con golpear gratis, golpean siempre (el 83%
  de los ticks con el hacha, en NG). Comer paga poco frente al puzzle (una manzana, 10; un paso, de 37 a 78).
- **La brújula hace lo difícil.** La cadena se aprendió siguiéndola (5 de 5 en NT). Lo que no señala no se aprendió:
  comer (1 de 5) y talar (no aprendido).
- **La energía no es una moneda.** Un agente que no come vive 1.000 ticks (energía 100, gasta 0,1 por tick), y las
  primeras generaciones duran 960: comer no hace falta para llegar al final.
- **Poco cómputo y mucho ruido.** 60 agentes por 150 generaciones son 9.000 vidas en 2 a 3 h, y el fitness de una vida
  es casi todo suerte (entre episodios, el orden se repite 0,05: [el ruido del fitness](../../qa/AnalisisQA.md#ruido-fitness)).
- **El simulador es lento por cómo está hecho.** ~9.900 pasos de agente por segundo, y la red es el 4% del tiempo: el
  resto es el mundo en Python, agente por agente (abajo).

## Objetivo

Un núcleo nuevo, al lado de v1 y sin tocarla, donde:

1. la energía es la única moneda: todo cuesta, comer paga, y se reproduce el que junta (no hay fitness escrito);
2. ven el mundo con rayos, sin brújula ni sensores hechos para una tarea;
3. la simulación de entrenamiento es unas 30 veces más rápida que la de hoy (numba, sin pygame);
4. aprenden dos aprendices enchufables sobre el mismo mundo y el mismo examen: la evolución primero y PPO después;
5. se responde la prueba chica, con los criterios escritos antes de correr: **¿aprenden a comer y a talar, contra una
   línea base sin herencia?**

Si pasa, el puzzle se diseña en un spec siguiente. Si no, la comparación entre los dos aprendices dice si el techo es del
aprendiz o del mundo.

## Lo medido antes de decidir

En la sesión de diseño, el 2026-11-28, sin tocar el código. Los archivos (perfiles, CSV, prototipos y sus salidas)
quedaron en `results/perfil_20261128/`, fuera de git: los números que importan están acá.

**El tiempo de hoy** (3 generaciones de 960 ticks, semilla 1, `--sin-ventana`):

| Corrida | Tiempo | Pasos de agente por segundo |
|---|---|---|
| `--modo autonomo` | 19,1 s (~3 s de arranque): ~5,4 s por generación | ~9.900 |
| con los switches de la referencia (deslizar, fortalezas móviles, brújula y acercarse por el camino, sin tope, currículo) | 32,4 s | ~5.400 |

Con el perfilador (autónomo): los sensores (`perceive`) son el 39% del tiempo; `act`, el 43% (comer el 11%, porque
recorre las 70 manzanas en cada intento; los choques el 12%; las métricas de movimiento el 9%; las zonas el 6%); **la
red, el 4%**. En la de la referencia, la brújula por el camino suma otro 20%.

**El hardware:** AMD Ryzen 5 8500G (6 núcleos, 12 hilos), 31 GB de RAM y una GPU integrada Radeon 740M, sin CUDA: todo
corre en CPU. **PyTorch 2.9.0+cpu ya está en el `.venv`**, aunque `requirements.txt` no lo lista (una red de
4.096×64×64 con tanh hace 1.000 pasadas en 0,35 s). **numba 0.68.1 entra en el `.venv` sin mover numpy** (2.3.4), según
`pip install --dry-run numba`; se probó en un entorno aparte.

**Qué se conserva de v1:** v1 queda entera y congelada (decisión 3). El núcleo nuevo reusa los sprites y las fuentes
(`assets/`) y, como ideas y no como código, las reglas de choque y de deslizamiento. Se rehacen el agente
(`advanced_agent.py`, 1.146 líneas), el AG, el loop (`main.py`) y la UI, que lee los objetos directo. De los ~208 tests,
ninguno prueba el mundo solo (casi todos pasan por `AdvancedAgent`), y se quedan con v1.

**El prototipo de velocidad** (descartable: un tick completo con rayos, red, movimiento y comer, en un hilo):

| Variante | Pasos de agente por segundo |
|---|---|
| numpy, rayos contra cada objeto | ~28.000; viendo también a los otros agentes, de 6.000 a 9.000 (cuesta N²) |
| numpy, rayos que avanzan por una grilla del mundo | ~70.000, casi igual de 60 a 2.048 agentes (los rayos, el 75%) |
| **numba, la misma grilla** | **~400.000 a 600.000** con 256 a 2.048 agentes (con 60, 140.000) |

**El seguidor perfecto de la visión** (LEC-025 y LEC-033: antes de preguntar a qué apunta un sensor, se corre su
seguidor). Un agente programado, solo en un mapa de 960×800 con 40 árboles (radio 14, son obstáculos) y 70 manzanas
(radio 5; la que come reaparece en otro lugar, así la densidad no cambia). Avanza 3 px por tick, gira hasta 0,1 rad por
tick, desliza y come al pasar a menos de 20 px. Va hacia lo que ve. 200 episodios de 2.000 ticks:

| Lo que ve | Manzanas por 1.000 ticks (± error estándar) |
|---|---|
| azar (acciones al azar) | 2,0 ± 0,1 |
| explorador (no ve manzanas; avanza y gira al chocar) | 1,9 ± 0,1 |
| omnisciente (va a la más cercana del mapa, en línea recta) | 11,2 ± 0,8 |
| conos: 8 o 12 sectores en 180°, sin oclusión | 10,6 ± 0,7 |
| rayos: 8 / 12 / 16 / 24 en 120° | 5,7 / 6,0 / 6,3 / 7,2 |
| **rayos: 12 en 180°, hasta 150 px** | **16,5 ± 0,7** |
| rayos: 8 / 16 / 24 en 180° | 13,3 / 17,6 / 19,6 |
| rayos: 12 en 360° | 16,4 |
| rayos: 12 en 180°, hasta 100 / 200 / 300 px | 13,5 / 18,8 / 22,2 |

El omnisciente y los conos rinden menos que los rayos: ven a través de los árboles y persiguen manzanas que tienen un
tronco adelante (lo de la brújula en línea recta, LEC-025). Con 120° se pierde la mitad; 360° no suma.

## Qué NO es esta feature

- **El puzzle** (llaves, puertas, cofre): se diseña en un spec siguiente si pasa la prueba chica. El esbozo, en "Después
  de este spec".
- **Cambiar v1.** El guiado y el autónomo quedan congelados: `python main.py` da los mismos CSV byte a byte, con sus
  tests y sus mediciones. Solo recibe arreglos de bugs, con su registro de siempre.
- **La búsqueda por novedad, la memoria (red recurrente), el endurecimiento explícito, la ecología del ítem 7 y las
  mecánicas del ítem 6:** quedan para después (decisiones 6, 12, 19 y 20).
- **Agua, zonas, casitas, pociones y fortalezas:** el mundo de la prueba chica no las tiene.
- **Comparar con v1 número a número:** el mundo y la medida son otros. Lo aprendido se mide contra la línea base sin
  herencia.

## Decisiones cerradas

Con Fer, el 2026-11-28, en siete rondas, cada una con una recomendación y sus contras. Los números de cada regla, con
su porqué, están en las secciones que siguen.

| # | Decisión |
|---|----------|
| 1 | **Dos aprendices sobre una interfaz común; la evolución primero, PPO después.** El mundo recibe las decisiones y devuelve lo que ve cada agente y su energía; no sabe quién aprende. La evolución es la fase 2; PPO, la 3, sobre el mismo mundo, el mismo examen y la misma línea base. |
| 2 | **Reproducción continua, por energía.** Un mundo que no se reinicia: el que junta suficiente energía tiene un hijo, que es una copia mutada suya, sin cruce (en v1 el cruce fue el freno: [el laboratorio con menos cruce](../../qa/AnalisisQA.md#laboratorio-menos-cruce)). No hay fitness: la selección es vivir y juntar. |
| 3 | **v1 queda congelada,** como "v1". El núcleo nuevo vive en `src/eco/` con su comando, `ecosistema.py`, y puede importar de v1 sin modificarla (los sprites, las fuentes). |
| 4 | **El alcance: el núcleo nuevo y la prueba chica** (comer y talar). El puzzle va en otro spec, con lo aprendido acá. |
| 5 | **La visión: 12 rayos en 180°, hasta 150 px,** con 5 tipos (pared, árbol, manzana, hacha y otro agente): 60 entradas. Sin brújula ("La visión"). |
| 6 | **Sin memoria.** Lo que tiene (el hacha), la energía y si chocó son entradas. Una capa oculta de 32 ("El cerebro"). |
| 7 | **Tres decisiones por tick: avanzar, girar y golpear. Se come al pasar.** "Aprender a comer" es ir a buscar la comida; "cuándo actuar" es golpear, que cuesta ("Las acciones y la energía"). |
| 8 | **numba, con un objetivo de 300.000 pasos de agente por segundo o más** en el banco fijo, en un hilo por corrida; las semillas, en paralelo. |
| 9 | **Todo cuesta, con los valores calibrados con el seguidor:** manzana +10; vivir 0,02 por tick, avanzar +0,02, girar +0,005, golpear 0,5 por golpe (uno cada 10 ticks como máximo); energía máxima 200 ("Las acciones y la energía"). |
| 10 | **La población:** al llegar a 150 tiene un hijo, que nace con 50, y paga 100; muere con 0 o a los 3.000 ticks; arrancan 100; entre 20 (inmigrantes al azar) y 400 (no nace nadie) ("La población"). |
| 11 | **El mundo de la prueba chica:** el mapa de v1 (960×800) sin puzzle; 40 árboles; manzanas al azar, 1,5 por tick hasta 300; 3 hachas; talar son 3 golpes con el hacha y suelta 6 manzanas ("El mundo"). |
| 12 | **El mundo se endurece solo por la población:** no hay reglas que endurezcan; cuanto mejores son, más son, y menos comida hay por cabeza. El endurecimiento explícito queda para el spec del puzzle. |
| 13 | **Lo aprendido se mide con un examen de cerebros congelados,** solos, en 4 mapas fijos, cada 100.000 ticks; el examen tiene su propio azar y no cambia la corrida ("El examen"). |
| 14 | **La línea base es el mismo ecosistema sin herencia:** cada hijo nace con un cerebro al azar. Se examina igual. Los cerebros al azar puros y los agentes programados se informan como piso y techo ("La línea base"). |
| 15 | **Comer aprendido:** al menos el doble de manzanas que la línea base y 6 como mínimo, y girar hacia la manzana que ve, en 4 de 5 semillas ("Los criterios"). |
| 16 | **Talar aprendido:** más árboles que la línea base y 1 como mínimo por 1.000 ticks, y que al menos la mitad de los golpes con el hacha den en un árbol, en 4 de 5 semillas ("Los criterios"). |
| 17 | **Un visor aparte que sigue la corrida:** la corrida guarda fotos; el visor las abre con los sprites de v1, las deja andar a velocidad de ojo y salta a la nueva cuando aparece ("El visor"). |
| 18 | **PPO, con el mismo cerebro y en el mismo ecosistema; la recompensa es la energía.** Cambia solo el aprendiz (LEC-019) ("PPO"). |
| 19 | **La búsqueda por novedad queda fuera:** sería una segunda moneda. Es candidata, en mejoras futuras, si la prueba chica falla por falta de exploración. |
| 20 | **No absorbe los ítems 6 ni 7.** El 8 va primero. El 6 queda para después de este spec y del spec del puzzle, sobre el núcleo nuevo; la parte visual del 7 se puede hacer en v1 cuando Fer quiera; la ecología del 7 (manzanas bajo los árboles) pasa a candidata del núcleo nuevo, después de la prueba chica. |
| 21 | **Las fases, en orden:** el mundo nuevo y su calibración → el visor → la evolución → PPO → lo que decide Fer y el cierre ("Fases y sesiones"). |
| 22 | **Cada corrida dura 3.000.000 de ticks, con las semillas 1 a 5.** Hay un examen cada 100.000 ticks, y el criterio se lee en los 3 últimos. |
| 23 | **Si la evolución no pasa, se hace PPO igual,** después de un diagnóstico de dónde se traba que no cambia la simulación. Con los dos resultados, decide Fer. |
| 24 | **Si un chequeo de la calibración falla, la sesión no ajusta sola:** trae lo medido y una propuesta, y elige Fer (es un desvío, LEC-014). |
| 25 | **Los detalles** (séptima ronda): los agentes no chocan entre sí; las hachas se mudan cada 50.000 ticks; la mutación suma a cada peso un ruido de desvío 0,02; PPO usa los hiperparámetros de manual; en el examen arrancan con 100 de energía y sin hijos, y hay examen en el tick 0; la calibración pide que talar rinda 1,5 veces lo que recolectar; los parámetros van en `src/eco/parametros.py`. |
| 26 | **Después del diagnóstico de la evolución, PPO como está** (Fer, 2026-11-29): el mismo mundo, el mismo examen y los mismos criterios. En su lectura se informa, sin criterio, el examen en el mapa de su propia foto (el mundo B de `mediciones/diagnostico_eco.py`), así los dos aprendices se comparan en los dos mapas. El diagnóstico: la corrida tala el mapa hasta dejar de 3 a 11 árboles y se adapta a ese mapa, no al del examen ([AnalisisQA](../../qa/AnalisisQA.md#eco-diagnostico), LEC-037). Las otras opciones eran cambiar el mundo antes de PPO y cambiar el examen o los criterios. |
| 27 | **En el examen, PPO decide sorteando, como en la corrida; la salida más alta se informa sin criterio** (Fer, 2026-11-29, en la sesión 6). La política que aprende PPO es la que sortea: con el cerebro del tick 300.000 de la corrida de prueba, sorteando come 7,97 manzanas por 1.000 ticks en el examen y con la salida más alta, 0,81 (casi nunca avanza ni gira: no gira el 88% de los ticks). El criterio se lee con `examen.csv` (sorteando, con el azar del examen), y `examen_mas_alta.csv` se informa. La evolución y su línea base siguen con la salida más alta, que es como deciden en su corrida. Las otras opciones eran el examen del spec con el sorteo informado, y el examen del spec solo. Contra la elegida: PPO y la línea base se examinan cada uno con su regla. |
| 28 | **La fase 4 sigue con PPO, un cambio por vez** (Fer, 2026-11-29, en la sesión 7). Con PPO, comer y talar tampoco se aprenden (la condición 1 de comer en 2 de 5, el giro en 0 de 5; la condicional de talar en 5 de 5, la condición 1 en 0 de 5), pero PPO quedó más cerca en lo que el criterio no cuenta: solo, en el examen, no se muere (la evolución, del 12 al 70%), y en el examen del 100.000 comía con los números del criterio en 4 de 5 antes de adaptarse a la corrida, donde aprende a moverse menos ([AnalisisQA](../../qa/AnalisisQA.md#eco-ppo)). Cada vuelta: diagnóstico → un cambio → tanda contra la anterior, con su criterio escrito antes ("Fases y sesiones"). Las otras opciones eran seguir con la evolución y cerrar el spec. Contra la elegida: cada tanda de PPO tarda ~4,5 h. |
| 29 | **La primera vuelta de PPO: el techo en 150 vivos** (Fer, 2026-11-30, en la sesión 8). Es un cambio del mundo de la corrida, un desvío de la decisión 10 (el techo de 400), y entra como `--techo N` de `ecosistema.py`, sin cambiar los valores por defecto; el examen no cambia. En los pilotos (semilla 1, 300.000 ticks), con 150 el examen del 200.000 y del 300.000 dio 10,19 y 11,19 manzanas por 1.000 ticks (la referencia de la sesión 7, 3,11 y 8,42), con más comida por cabeza (energía de 125 a 140, contra ~85) y el mapa igual de talado; con el rebrote en 100 ticks quedaron más árboles en pie, pero la población subió a ~350 y el examen bajó ([AnalisisQA](../../qa/AnalisisQA.md#eco-pilotos)). La tanda se lee con los criterios 15 y 16 contra una línea base sin herencia nueva, con el mismo techo; la de la sesión 7 se informa al lado, sin criterio ([AnalisisQA](../../qa/AnalisisQA.md#eco-ppo-vuelta1)). Las otras opciones eran el rebrote en 100 y otro piloto antes de elegir, y para la lectura, sumar una condición contra la sesión 7. Contras de la elegida: frena en 150 el endurecimiento por la población (decisión 12); el mapa sigue talado (LEC-037); fue una semilla y dos exámenes. |
| 30 | **La segunda vuelta de PPO: el rebrote de los árboles en 100 ticks (hoy 300), solo en la corrida, con el techo en 150** (Fer, 2026-11-30, en la sesión 9). La primera vuelta dio "No aprendido" en los dos, más cerca: comer, la condición 1 en 5 de 5 (de 8,49 a 14,70 manzanas; en la sesión 7, de 4,16 a 6,61) y el giro en 2 de 5 (de 0,467 a 0,514), que según la ventana de 3 exámenes cumple en 0 a 4 semillas (LEC-042); talar, la condicional en 5 de 5 y el mínimo en 1 de 5: con el hacha tala casi como el talador, pero la agarra menos que el cerebro al azar, y en la corrida quedan de 1 a 8 árboles en pie ([AnalisisQA](../../qa/AnalisisQA.md#eco-ppo-vuelta1)). Es otro desvío del mundo de la corrida (el rebrote de 300 ticks de "El mundo", decisión 11), y entra como `--rebrote N` de `ecosistema.py`: el examen se queda con su rebrote de 300 (LEC-041) y los valores por defecto no cambian. Primero el código y un piloto; con el piloto, Fer confirma la tanda. Las otras opciones eran cerrar el spec y otra vuelta con otro cambio (la red de 64×64). Contras de la elegida: en el piloto de la sesión 8, con el techo de 400, el examen bajó (con ~350 vivos, que el techo en 150 ahora impide); puede no mover el giro; son unas dos sesiones. |
| 31 | **La tanda de la segunda vuelta, después de su piloto** (Fer, 2026-12-01, en la sesión 10). En el piloto (semilla 1, 300.000 ticks, sin criterio), con el rebrote en 100 y el techo en 150, el examen del 200.000 y del 300.000 dio 17,70 y 15,09 manzanas por 1.000 ticks y 1,70 y 1,60 árboles (la primera vuelta, 10,19 y 11,19, y 0,79 y 0,92), y agarra el hacha en el 30% y el 25% de los episodios (el cerebro al azar, en el 9%): es la primera vez que el examen pasa el 1,0 en árboles. El giro casi no se movió (0,521 y 0,488, dentro de lo que varía un examen solo), y quedan de 11 a 17 árboles en pie (la cuenta esperaba de 20 a 30: talan de 2 a 2,4 veces más) ([AnalisisQA](../../qa/AnalisisQA.md#eco-piloto-rebrote)). La tanda se lee con los criterios 15 y 16 contra una línea base sin herencia nueva, con el mismo techo y el mismo rebrote; la primera vuelta y las ventanas de 3 exámenes van al lado, sin criterio ([AnalisisQA](../../qa/AnalisisQA.md#eco-ppo-vuelta2)). Las otras opciones eran un piloto más largo (la semilla 1 hasta el 1.000.000) y cerrar el spec con la primera vuelta. Contras de la elegida: fueron una semilla y dos exámenes, y el piloto de la primera vuelta también prometía más de lo que dio; el giro puede no moverse; el mapa sigue talado. |
| 32 | **Un diagnóstico del giro antes de la tercera vuelta** (Fer, 2026-12-02, en la sesión 11). La segunda vuelta dio **"Talar aprendido"**, con la condición 1 en el umbral: de 1,01 a 1,16 árboles por 1.000 ticks contra el 1,0, y según la ventana de 3 exámenes cumplen de 2 a 5 semillas (LEC-042), aunque la media de las ventanas subió de 2,1 a 5,8 desvíos contra la primera vuelta. Comer sigue en **"No aprendido: come más sin ir a buscar la comida"**: de 9,28 a 10,24 manzanas, pero el giro hacia la manzana queda de 0,470 a 0,493, y el rebrote no lo movió (de −0,3 a +0,2 desvíos) ([AnalisisQA](../../qa/AnalisisQA.md#eco-ppo-vuelta2)). El diagnóstico mide, sin cambiar la simulación, qué hace el cerebro del 3.000.000 en los ticks del examen con una manzana a un costado (qué rayo la ve, a qué distancia, qué más ve) frente a lo que haría el recolector; con eso, Fer elige el cambio de la tercera vuelta. El criterio no cambia (decisión 15). Las otras opciones eran cerrar el spec y una tercera vuelta directa (la red de 64×64). Contras de la elegida: una sesión sin tanda, y puede mostrar que no girar paga. |
| 33 | **Medir en la corrida por qué PPO está pegado a los árboles, antes de la tercera vuelta** (Fer, 2026-12-03, en la sesión 12). El diagnóstico del giro (decisión 32) mostró que sin el hacha y lejos de los árboles PPO gira hacia la manzana ~0,60 a cualquier distancia, en las 5 semillas, y que pegado a un árbol (el tronco a menos de 30 px) gira hacia la manzana lejana como el cerebro al azar (0,32); en el examen pasa así 2 de cada 3 ticks con una manzana a un costado (66%; la primera vuelta, 52%; el azar, 30%). No es el sorteo, ni la manzana al paso, ni otra adelante, ni talar ([AnalisisQA](../../qa/AnalisisQA.md#eco-giro)). En la corrida también se juntan junto a los árboles sin el hacha (~2 veces el azar, en una foto). Falta el porqué: o esperan las manzanas que caen cuando otro corta el árbol (lo que paga en la corrida y no existe solo en el examen, LEC-037), o el tronco cercano entra fuerte a la red y tapa a la manzana lejana. La medición: desde la foto del 3.000.000, la corrida con el cerebro de PPO congelado y sorteando, sin cambiar la simulación; de qué vive cada uno y qué hace pegado a un árbol sin el hacha. Con eso, Fer elige el cambio de la tercera vuelta. El criterio no cambia (decisión 15). Las otras opciones eran la tercera vuelta directa, con un cambio de la corrida que saque el premio de esperar junto al árbol, y cerrar el spec. Contras de la elegida: otra sesión sin tanda, hace falta código, y puede dar "las dos cosas". |

## El mundo

| Qué | Regla | Por qué |
|---|---|---|
| **El mapa** | 960×800 px; los bordes son pared. Sin agua, zonas, casitas ni puzzle. | Es el área de juego de v1 (1.200 × 0,8 por 800): entran los sprites, y ahí se midió el seguidor. |
| **El tiempo** | Un tick es una vuelta del mundo para todos ("El orden del tick"). No hay generaciones: la corrida es un solo mundo de 3.000.000 de ticks. | Decisión 2. |
| **Los árboles** | 40. El tronco es un círculo de radio 14 px y es obstáculo. Al empezar, al azar, con el centro a 30 px o más del borde y a 50 px o más del de otro árbol. | Unos 40 por mapa, como en v1. 50 px entre centros dejan 22 px de paso, y el agente mide 12. |
| **Un lugar para un agente** | El centro a 21 px o más del de todo árbol y a 6 px o más del borde: fuera de los troncos y adentro del mapa. Lo usan los agentes del comienzo, los hijos, los inmigrantes y los lugares de salida del examen. | 21 = 14 de tronco + 6 de radio + 1. |
| **Las manzanas** | Radio 5 px. Arranca con 150. En cada tick, si hay menos de 300 en el mapa (todas, también las que soltó un árbol), aparecen 1 o 2: una, más otra con probabilidad 0,5 (1,5 en promedio). El lugar, al azar: con el centro a 21 px o más del de todo árbol, a 5 px o más del borde y a más de 35 px de todo agente vivo; si en 20 intentos no hay, sin la condición de los agentes. | 1,5 por tick sostiene unos 200 agentes con la eficacia del seguidor (cada uno necesita ~7,6 manzanas por 1.000 ticks: 4,25 para vivir y moverse, y 3,3 para un hijo por vida). Con el tope de 300, un agente que solo camina (el explorador: ~8 manzanas por 1.000 ticks con 300 en el mapa, 80 de energía contra 40 de gasto) llega a tener un hijo por vida, y así arranca la evolución. Cuanto mejores son, menos manzanas quedan (decisión 12). Los 35 px vienen de la comida que rebrota de v1. |
| **Las hachas** | 3, de radio 8 px. Al azar, a 20 px o más del borde y a 24 px o más del centro de todo árbol. Se agarran al pasar a menos de 20 px y quedan en el mapa para los demás; el que la agarra la tiene hasta morir, y el hijo nace sin ella. Cada 50.000 ticks, cada una se muda a otro lugar al azar, con las mismas reglas. | Con 200 agentes, una sola hacha mediría la suerte de uno (Fer). Se mudan porque en una corrida que no se reinicia los linajes que nacen al lado la tendrían sin buscarla (decisión 25). |
| **Talar** | Con el hacha, un golpe ("Las acciones y la energía") a un árbol cuyo centro está a 26 px o menos del centro del agente (6 px o menos de su tronco, desde cualquier lado) le suma 1 a ese árbol; con dos a alcance, al más cercano. Con 3, se corta: los golpes de cualquiera suman, el contador no baja, y el corte cuenta para el que da el tercero. El árbol cortado desaparece y suelta 6 manzanas a 20-35 px de su centro, en ángulos al azar, a 21 px o más del centro de otros árboles y a 5 px o más del borde (hasta 10 intentos cada una; si no hay lugar, esa manzana no aparece); esas no miran el tope. A los 300 ticks vuelve a crecer en otro lugar al azar, con las reglas del comienzo y a más de 35 px de todo vivo y de toda hacha (hasta 100 intentos; si no hay lugar, prueba en el tick siguiente); las manzanas que queden adentro del tronco nuevo (con el centro a menos de 14 px del suyo) se borran. Con `--rebrote N`, a los N ticks en la corrida; el examen sigue con 300 (decisión 30, LEC-041). | 3 golpes, como en v1 (`TREE_HITS_TO_CUT`). 6 manzanas son 60 de energía, por tres golpes de 0,5. Con un árbol casi siempre a la vista (40 árboles a ~140 px uno de otro, con 150 de visión), un talador puede cortar uno cada ~60 ticks: mucho más que recolectar, y eso lo confirma la calibración (chequeo c). Con 300 ticks de rebrote, los 40 árboles dan como mucho 0,8 manzanas por tick en todo el mapa: un recurso rico, pero con techo. |

## Las acciones y la energía

| Qué | Regla | Por qué |
|---|---|---|
| **Las decisiones** | Tres por tick: avanzar (no, sí), girar (izquierda, nada, derecha) y golpear (no, sí). | Decisión 7. Discretas, porque PPO las maneja mejor y la interfaz es la misma para los dos aprendices. |
| **Avanzar** | 3 px en la dirección del rumbo. Si choca contra un borde o un tronco, desliza: prueba solo en x y, si no, solo en y (como `DESLIZAR` en v1). Si no se mueve nada, "chocó". Los agentes no chocan entre sí. | 3 px por tick, como v1 (`AGENT_SPEED`). Deslizar abrió el camino en v1 (llegaban 3 veces más a la puerta). Sin choques entre agentes: con 400 se forman tapones, y cuesta cálculo (decisión 25). |
| **Girar** | 0,1 rad por tick. | El seguidor se midió con 0,1; v1 gira hasta ~0,07. |
| **Golpear** | Si decide golpear y pasaron 10 ticks o más desde su último golpe, golpea: paga 0,5, tenga el hacha o no y dé en algo o no. Con el hacha y un árbol a alcance, cuenta para talar; sin el hacha, no hace nada más. | Que golpear en todos lados no convenga: golpeando siempre se pagan 50 por 1.000 ticks, tanto como vivir. Con los 10 ticks, talar pide quedarse ~20 ticks al lado del árbol, no los 240 de v1. |
| **Comer** | Al final de su turno, si hay una manzana a menos de 20 px de su centro, come la más cercana: +10, hasta 200 (con 200, la come igual y lo que sobra se pierde). Una por tick. No es una decisión. | Es el radio de comer de v1 y del seguidor. |
| **El hacha** | Al final de su turno, si no la tiene y hay un hacha a menos de 20 px, la agarra. | Como en v1: por contacto, y queda en el mapa. |
| **Los costos** | Vivir, 0,02 por tick; avanzar, 0,02 más en cada tick que decide avanzar (aunque choque); girar, 0,005 más en cada tick que decide girar; golpear, 0,5 por golpe. | Con 70 manzanas en el mapa y 50 de energía, el azar pierde ~38 por 1.000 ticks y muere en ~1.300; el seguidor gana ~120. Un recién nacido que no hace nada vive 2.500 ticks, y uno que camina sin comer, 1.250: lo que mata es no juntar. Lo verifica la calibración (chequeos a y b). |
| **La energía** | Máxima, 200; lo que pasa se pierde. El hijo y el inmigrante nacen con 50, y los 100 del comienzo, también. | |
| **Lo que sabe de sí** | La energía sobre 200, si tiene el hacha (0 o 1) y si chocó en el tick anterior (0 o 1). | Decisión 6: el inventario como entrada, sin memoria. |

## La población

| Qué | Regla | Por qué |
|---|---|---|
| **El comienzo** | 100 agentes con cerebros al azar, con energía 50 y rumbo al azar, cada uno en un lugar para un agente ("El mundo") a más de 35 px de los demás. | |
| **Nacer** | Al final del tick, los vivos con energía 150 o más, en un orden al azar, tienen un hijo mientras haya menos de 400 vivos: el padre paga 100, y el hijo nace con 50 a 15-25 px del padre, en un ángulo al azar, en un lugar para un agente (hasta 10 intentos; si no hay lugar, prueba en el tick siguiente), con rumbo al azar y edad 0. | El padre queda en 50: la mitad de lo que paga es el costo de criar. El seguidor tendría un hijo cada ~800 ticks, unos 3 por vida: en 3.000.000 de ticks, del orden de 3.000 generaciones (en v1 eran 150). |
| **El cerebro del hijo** | En la evolución, el del padre más el ruido de la mutación ("El cerebro"). Sin herencia, uno al azar. En PPO, el cerebro compartido. | Decisiones 2, 14 y 18. |
| **Morir** | Con energía 0 o menos, o a los 3.000 ticks de edad. | La vejez renueva: sin ella, con el techo lleno no nace nadie y la evolución se frena (Fer). |
| **Los inmigrantes** | Al final del tick, si hay menos de 20 vivos, entran agentes nuevos hasta llegar a 20: cerebro al azar (en PPO, el compartido), energía 50, rumbo al azar, en un lugar para un agente a más de 35 px de todo vivo (hasta 100 intentos; si no, sin la condición de los vivos). | Que el ecosistema no se apague mientras nadie sabe juntar. |
| **El techo** | 400 vivos. Con el techo lleno no nace nadie, y la energía se sigue juntando hasta 200. Con `--techo N`, otro (decisión 29: la primera vuelta de PPO, con 150). | Es el tamaño de los arreglos, y con 400 el mapa ya está lleno (un agente cada ~1.900 px²). |

## El orden del tick

1. **Ver:** se estampan los agentes vivos en la grilla y cada uno tira sus 12 rayos ("La visión").
2. **Decidir:** la red de cada vivo da sus tres decisiones.
3. **Actuar,** en un orden al azar de los vivos (una permutación nueva en cada tick): girar, avanzar, golpear (y
   talar), agarrar el hacha y comer; después paga vivir y envejece 1. El orden al azar reparte las manzanas disputadas
   y el tercer golpe sin favorecer a nadie por su número.
4. **Morir:** los que quedaron con energía 0 o menos, o con 3.000 ticks (cada muerte, con su causa).
5. **El mundo:** vuelven los árboles que cumplieron sus 300 ticks, aparecen las manzanas y, cada 50.000 ticks, se mudan
   las hachas.
6. **Nacer:** los hijos y, si hacen falta, los inmigrantes.
7. **Cada 100.000 ticks** (y en el tick 0, antes del primero): el examen, la fila de `corrida.csv` y la foto.

El azar de la corrida sale de un solo `numpy.random.Generator(PCG64(semilla))`: se sortea con numpy, y numba recibe los
números ya sorteados. El examen tiene su propio generador (decisión 13). En PPO, torch usa la misma semilla.

## La visión

| Qué | Regla | Por qué |
|---|---|---|
| **Los rayos** | 12, cada uno en el centro de uno de los 12 sectores de 15° de los 180° de adelante: a −82,5°, −67,5°, …, +82,5° del rumbo. | El seguidor: 16,5 manzanas por 1.000 ticks (decisión 5). |
| **Hasta dónde** | Cada rayo mira la grilla cada 3 px, desde los 9 px del centro (3 más allá del propio radio) hasta los 150: 48 muestras. Lo primero que toca es lo que ve, a la distancia de esa muestra. Una muestra afuera del mapa es pared. | 150 px es la visión de v1. Con pasos de 3 px, un rayo no saltea una manzana (5 px de radio). |
| **La grilla** | Celdas de 4 px (240×200). Cada celda guarda un tipo. Se estampan, en este orden y pisando lo anterior, los árboles, las hachas, las manzanas y los agentes vivos, cada objeto en las celdas cuyo centro queda adentro de su radio. La celda de un agente guarda su número, y un rayo no se ve a sí mismo. Los árboles y las hachas se reestampan cuando cambian; las manzanas, cuando aparecen o se comen; los agentes, en cada tick. | Es lo que hizo rápido al prototipo (~70.000 pasos por segundo con numpy, ~400.000 con numba). |
| **Lo que entra a la red** | Por rayo y por tipo (pared, árbol, manzana, hacha, agente): 1 − d/150 si lo primero que toca el rayo es de ese tipo, a d px; si no, 0. Son 12 × 5 = 60 entradas. | Una sola cifra por tipo dice qué es y qué tan cerca está; sin nada a la vista, todo da 0. |

Ningún rayo mira justo adelante: los dos del centro van a ±7,5°. Una manzana adelante se ve con los dos cuando está a
menos de ~38 px, y antes con uno de los dos si está un poco corrida. El seguidor se midió así.

## El cerebro

| Qué | Regla | Por qué |
|---|---|---|
| **Las entradas** | 63: las 60 de la visión, la energía sobre 200, si tiene el hacha y si chocó. Ni la posición ni el rumbo en el mapa, que v1 sí tenía. | Lo que ve y lo que sabe de sí, nada más (decisiones 5 y 6). |
| **La red** | Una capa oculta de 32 con tanh y 7 salidas lineales: avanzar (2), girar (3) y golpear (2). Cada decisión es la salida más alta de su grupo. Son 2.279 parámetros (v1: 773). | Decisión 6: lo más simple que alcanza para la prueba chica; con solo mutación, menos pesos evolucionan más rápido. |
| **El cálculo** | En lote, para todos los vivos a la vez (numpy); en la evolución, cada agente con sus pesos. | En el prototipo, la red fue del 4 al 30% del tick. |
| **Los pesos al azar** | Normales, de media 0 y desvío 1/√(entradas de la capa): 0,126 en la primera capa y 0,177 en la segunda. Los sesgos, en 0. | La escala habitual para tanh. Es la misma para los cerebros al azar, los inmigrantes, la línea base y el comienzo de PPO. |
| **La mutación** | El hijo suma a cada peso y a cada sesgo un ruido normal de desvío 0,02. Es fija, sin mutación adaptativa. | El ruido mueve ~15% el vector de pesos (0,02 × √2.279 ≈ 0,95, contra un largo de ~6,2). La adaptativa de v1 leía el desvío del fitness (LEC-030), y acá no hay fitness. |

## El examen

| Qué | Regla | Por qué |
|---|---|---|
| **Cuándo** | En el tick 0 y cada 100.000 ticks: 31 exámenes por corrida. | El del tick 0 es el punto de partida (decisión 25). |
| **A quién** | 64 cerebros al azar entre los vivos (con el azar del examen); si hay menos de 64, todos (`examen_cerebros` dice cuántos). En PPO, el cerebro compartido, en los mismos 64 lugares. | Decisión 13. |
| **Dónde** | 4 mapas fijos, con las semillas 9001 a 9004, iguales para todas las corridas, semillas y aprendices: 40 árboles, 3 hachas y 70 manzanas, con las reglas del mundo. Una de las 70 que se come reaparece en otro lugar al azar (con el azar del examen); las que suelta un árbol no reaparecen. Las hachas no se mudan. | La misma densidad que el seguidor: sus 16,5 manzanas son el techo con que se compara. |
| **Cómo** | Cada cerebro juega solo cada mapa durante 2.000 ticks, desde un lugar y un rumbo que salen de la semilla del mapa y del número del cerebro en la muestra (de 0 a 63). Arranca con energía 100 y sin hacha; no tiene hijos (la energía se junta hasta 200); si muere, el resto del episodio cuenta como nada. Decide con la salida más alta de cada grupo; PPO, sorteando con softmax, como en la corrida, y con la salida más alta aparte, sin criterio (decisión 27). | Solo: sin competencia ni densidad que cambie (LEC-022). Se razonó que con 100 de energía el azar no muere antes de terminar; medido en la calibración, muere la mitad (128 de 256 episodios en el tick 0): el que avanza, gira y golpea siempre gasta 0,095 por tick y dura ~1.050. |
| **El azar del examen** (fijado en la sesión 2) | La muestra de cerebros sale de `SeedSequence([semilla, tick])`. Cada lugar del examen (el mapa m y el cerebro k) tiene su generador, `SeedSequence([9001 + m, k])`: da el lugar y el rumbo de salida y, después, dónde reaparecen las manzanas y rebrotan los árboles. Los uniformes del sorteo de PPO salen de otro generador por lugar, `SeedSequence([9001 + m, k, 1])`, uno por grupo y por tick (sesión 6). | Un examen no depende de los anteriores, y el mismo cerebro en el mismo lugar juega siempre el mismo episodio: los dos brazos de una comparación se examinan con el mismo azar. |
| **Lo que no toca** | El examen no consume el azar de la corrida: con `--sin-examen`, las columnas de la corrida en `corrida.csv` salen iguales byte a byte. | Que medir no cambie lo que se mide. |
| **Lo que mide** | Por episodio, una fila de `examen.csv`: las manzanas comidas; los ticks con una manzana a un costado y, de esos, los que gira hacia ese lado; el tick en que agarra el hacha (−1 si no la agarra); los golpes, los golpes con el hacha y los golpes con el hacha que dieron en un árbol; los árboles que cortó; el balance (la energía que ganó comiendo menos la que gastó, sin el tope de 200); la energía final y los ticks que vivió. | |
| **"Una manzana a un costado"** | En ese tick, el rayo que ve la manzana más cercana (entre los rayos cuyo primer toque es una manzana) es uno de los 5 de la izquierda (de −82,5° a −22,5°) o de los 5 de la derecha (de +22,5° a +82,5°). Los 2 del centro (±7,5°) no cuentan: la manzana ya está adelante. Si dos rayos la ven a la misma distancia, cuenta el más cercano al centro (sesión 2). "Gira hacia ese lado": su decisión de girar en ese tick va hacia el lado de esa manzana. | Separa "come más porque camina más", lo que pasó en v1, de ir a buscar la comida. |
| **Lo que resume** (por examen, en `corrida.csv`) | `examen_manzanas`: las manzanas por 1.000 ticks (las de cada episodio, sobre 2), promedio de los episodios. `examen_giro`: los ticks que gira hacia la manzana sobre los ticks con una manzana a un costado, sumados todos los episodios (vacío si no hubo ninguno); `examen_costado`, esa suma. `examen_hacha`: la proporción de episodios en que agarra el hacha. `examen_arboles`: los árboles por 1.000 ticks, promedio. `examen_precision`: los golpes con el hacha que dieron en un árbol sobre los golpes con el hacha, sumados (vacío si no hubo ninguno); `examen_golpes_hacha`, esa suma. `examen_balance`: el balance por 1.000 ticks, promedio. | |
| **El costo** | 64 × 4 × 2.000 = 512.000 pasos: ~2 s si los 256 episodios se juegan en lote, cerca del 2% de la corrida con 300 vivos. | |

## La línea base

- **El mismo ecosistema sin herencia** (`--sin-herencia`): la misma corrida, con la misma semilla, pero cada hijo nace con
  un cerebro al azar en lugar de la copia mutada del padre. Se examina igual. Tiene la selección dentro de la vida
  (sobreviven los que juntan) sin la herencia: es la línea base de v1 (LEC-001), traducida. No depende del aprendiz: la
  de la fase 2 sirve también para la 3.
- **El piso y el techo, informados sin criterio:** 64 cerebros al azar puros por semilla y los agentes programados de la
  calibración, en el mismo examen, medidos una vez en la fase 0.

## Los criterios

Se escriben en AnalisisQA antes de lanzar cada tanda, con estos números. Se leen en los exámenes de los ticks 2.800.000,
2.900.000 y 3.000.000, juntos: por semilla, hasta 3 × 64 cerebros × 4 mapas = 768 episodios de cada corrida (en PPO,
3 × 256 del cerebro compartido). Cada comparación es contra la línea base de la misma semilla, y las dos condiciones de cada criterio se
cuentan por separado (no tienen que cumplirse en las mismas semillas, como en v1). "4 de 5" sale por azar el 19% de las
veces, y los mínimos son la protección (LEC-018).

**Comer aprendido** (decisión 15):

1. En 4 de 5 semillas, `examen_manzanas` es al menos el doble que el de la línea base y al menos 6,0 (3 veces el azar,
   un 36% del seguidor, razonado con el prototipo; medido en la calibración, el azar del examen da de 0,16 a 0,29 y el
   recolector 11,33, así que 6,0 es el 53% del recolector).
2. **La medida independiente,** en 4 de 5 semillas: `examen_giro` es al menos 0,50 y mayor que el de la línea base. El
   azar da de 0,13 a 0,16 (medido en la calibración; se había razonado cerca de 1/3). Una semilla cuenta si cada una de las dos corridas tiene al menos 500 ticks con una manzana a
   un costado en esos 3 exámenes (LEC-024 y LEC-032); si no, cuenta como que no cumple.

| Resultado | Rama |
|---|---|
| 1 y 2 | **Comer aprendido.** |
| 1 sin 2 | No aprendido: come más sin ir a buscar la comida (lo que pasó en v1). |
| 2 sin 1 | No aprendido: gira hacia la comida, pero no come lo pedido. |
| Ni 1 ni 2 | No aprendido. |

**Talar aprendido** (decisión 16):

1. En 4 de 5 semillas, `examen_arboles` es mayor que el de la línea base y al menos 1,0 por 1.000 ticks.
2. **La condicional,** en 4 de 5 semillas: `examen_precision` es al menos 0,50, con al menos 30 golpes con el hacha en
   esos 3 exámenes de la corrida que aprende (si no, cuenta como que no cumple). Se compara contra un número fijo y no contra la línea base,
   porque la línea base casi no tiene el hacha (LEC-024). Golpear siempre da poca precisión: lo mide el chequeo d de la
   calibración.

| Resultado | Rama |
|---|---|
| 1 y 2 | **Talar aprendido.** |
| 1 sin 2 | No aprendido: tala golpeando en todos lados (lo de v1, LEC-034). |
| 2 sin 1 | No aprendido: golpea bien, pero tala poco. |
| Ni 1 ni 2 | No aprendido. |

**Se informa, sin criterio:** la población, los nacimientos, los inmigrantes y las muertes por causa, la energía, los
árboles cortados en la corrida, `examen_hacha` y el tick en que agarran el hacha, `examen_balance`, y la curva de los 31
exámenes.

## La calibración (fase 0)

Antes del aprendiz, con agentes programados en el examen (los 64 lugares × 4 mapas: 256 episodios cada uno). Valida la
economía y el mundo: si no se cumplen, la prueba podría fallar por el mundo y no por el aprendiz (LEC-025).

Los programados (`src/eco/programados.py`) deciden con lo mismo que ve la red:

- **azar:** 64 cerebros al azar puros por juego, sorteados con `Generator(PCG64(S))` para S de 1 a 5 (5 juegos);
- **recolector:** el seguidor del prototipo, con las decisiones discretas. Si el rayo que ve la manzana más cercana es
  uno de los 2 del centro, no gira; si está a un costado, gira hacia ese lado. Siempre avanza. Si chocó, gira a la
  derecha hasta que vuelve a moverse. No golpea;
- **talador:** con el hacha, si un rayo ve un árbol a 12 px o menos (así sabe que lo tiene a alcance, si lo tiene
  adelante: el borde del tronco a 12 px es el centro a 26), golpea; si ve un árbol más lejos, va hacia el más cercano, con la misma regla de giro; si no, recolecta. Sin
  el hacha, si ve un hacha, va hacia la más cercana; si no, recolecta. Fijado en la sesión 2: mientras golpea, sigue yendo
  hacia el árbol (un rayo puede verlo a 12 px con el centro a más de 26, y quieto golpearía el aire); fuera de eso, si
  chocó, gira a la derecha antes de ir hacia un árbol o un hacha, como el recolector;
- **golpea siempre:** el talador, que además decide golpear en todos los ticks.

| # | Chequeo | Condición |
|---|---|---|
| a | El azar no se sostiene | `examen_balance` menor que 0, en los 5 juegos. |
| b | Recolectar se sostiene | El recolector: `examen_manzanas` de 12 o más (el prototipo dio 16,5 en un mundo parecido; 12 deja margen por las diferencias) y `examen_balance` mayor que 0. **Dio 11,33 y +72; Fer lo dio por cumplido el 2026-11-28 (decisión 24):** el 12 suponía el seguidor del prototipo, que se destrababa girando 0,6 rad de una vez; con el recolector de acá, el prototipo da 10,3. |
| c | Talar paga | El talador: `examen_arboles` de 3 o más y `examen_balance` de al menos 1,5 veces el del recolector. Si talar paga apenas más, la selección no lo encuentra en 3.000.000 de ticks. |
| d | Golpear en todos lados no paga | Golpea siempre: `examen_precision` menor que la condicional del criterio 16 (0,50) y `examen_balance` menor que el del talador. **Releído por Fer el 2026-11-28 (decisión 24):** pedía una precisión de 0,20 o menos, razonada sin medir, y dio 0,371: golpea cada 10 ticks esté donde esté, y su precisión es la parte de su tiempo con el hacha que pasa a alcance de un árbol. |
| e | La evolución puede arrancar | La corrida con herencia, semilla 1, 300.000 ticks: 100 nacimientos o más (sin contar los inmigrantes). La sin herencia se informa, sin condición: no acumula, porque cada hijo es un cerebro al azar (lo decidió Fer el 2026-11-28; antes pedía los 100 a la sin herencia, que dio 43). |
| f | La velocidad | El banco (`ecosistema.py --banco`: el mundo de la semilla 1 con 256 cerebros al azar, sin muertes ni nacimientos, 5.000 ticks, una corrida sola, sin contar la compilación): 300.000 pasos de agente por segundo o más. |
| g | La reproducibilidad | Dos corridas de 20.000 ticks con la misma semilla dan los mismos `corrida.csv` y `examen.csv`, byte a byte; con `--sin-examen`, las columnas de la corrida son iguales. |

Si uno no se cumple, la sesión no toca el valor: trae lo medido y una propuesta, y elige Fer (decisión 24). El ajuste
queda como desvío en la bitácora y su valor nuevo, en la tabla del spec.

## PPO (fase 3)

| Qué | Regla | Por qué |
|---|---|---|
| **El cerebro** | La red de "El cerebro" (63 → 32 tanh → 7), compartida por todos los cuerpos, más una salida de valor desde la capa oculta (32 → 1, con los pesos iniciales en 0). Los mismos pesos iniciales al azar. Fijado en la sesión 6: en float64, como el resto del núcleo, así con la salida más alta decide lo mismo que `cerebro.decidir`; el cerebro inicial sale del generador de la corrida, antes que los agentes (`Mundo(..., compartido=True)`), y el mundo lo copia a los vivos después de cada actualización (`cambiar_compartido`). | Decisión 18: cambia solo el aprendiz (LEC-019). |
| **El ecosistema** | Las mismas reglas: nacen, mueren y pagan sus hijos; los hijos y los inmigrantes son cuerpos nuevos con el mismo cerebro. Los mismos 3.000.000 de ticks, el mismo examen y la misma línea base (la sin herencia de la fase 2). | |
| **Decidir** | Al entrenar, cada decisión se sortea con las probabilidades de su grupo (softmax). En el examen, también sorteando, con el azar del examen; la salida más alta se informa sin criterio, en `examen_mas_alta.csv` (decisión 27; el spec decía la más alta, como en la evolución). | |
| **La recompensa** | Por cuerpo y por tick: (la energía que ganó comiendo − la que gastó en vivir, avanzar, girar y golpear) / 10, así una manzana vale +1. Lo que paga por un hijo no cuenta. Morir (energía 0 o vejez) termina el episodio de ese cuerpo, sin valor futuro. Fijado en la sesión 6: lo comido es 10 por manzana, también con la energía en 200 (sin el tope, como el balance del examen); el kernel lo deja por agente en `Mundo.comido` y `Mundo.gastado`. | La energía es la única moneda. Si tener un hijo restara, aprendería a no tenerlos. |
| **Los hiperparámetros** | Tandas de 256 ticks con todos los cuerpos vivos; γ 0,995 (horizonte de ~200 ticks: alcanza para hacha → árbol → manzanas); GAE con λ 0,95; recorte 0,2; Adam con tasa 3·10⁻⁴; 4 épocas por tanda; minilotes de 4.096 transiciones; entropía 0,01; valor 0,5; recorte del gradiente 0,5; ventajas normalizadas por minilote. Fijado en la sesión 6, como SB3: el costo del valor es 0,5 × el error cuadrático medio, y Adam usa eps 10⁻⁵. | Los de manual (decisión 25). |
| **La reproducibilidad** | `torch.manual_seed(semilla)`, `torch.set_num_threads(1)` y `torch.use_deterministic_algorithms(True)`: misma semilla, mismos CSV byte a byte. | Como en la evolución. |
| **El tiempo** | Estimado: ~2,5 veces el de la evolución, por la actualización cada 256 ticks. La fase 3 lo mide. Medido en la sesión 6: 300.000 ticks en 1.194 s, una corrida sola (unos 400 s cada 100.000, con ~250 vivos); un paso de la actualización tarda ~8 ms y cada tanda tiene ~64 (más de la mitad del tiempo). Una corrida de 3.000.000, ~3,4 h con los dos exámenes; la tanda de 5 a la vez, de 3,5 a 4,5 h. Medido en la tanda (sesión 7): 4 h 34 min las 5 a la vez, de 16.390 a 16.448 s cada una. | |

## El visor (fase 1)

| Qué | Regla |
|---|---|
| **Las fotos** | La corrida guarda `foto_ultima.npz` en cada examen (cada 100.000 ticks, pisando la anterior) y `foto_<tick>.npz` cada 500.000 ticks (con el 0). Una foto es el estado del mundo (agentes, árboles con sus contadores y rebrotes, manzanas y hachas), los cerebros de los vivos (en PPO, el compartido: una sola fila en `pesos`, fijado en la sesión 6) y el tick. Se escribe en un archivo temporal y se renombra, para que el visor nunca lea una a medias. El visor la lee entera a memoria y la cierra enseguida; si justo la tiene abierta, la corrida reintenta el reemplazo (hasta 20 veces, cada 0,1 s): en Windows, un archivo abierto no se puede reemplazar (sesión 3, LEC-036). |
| **Abrir** | `python ecosistema.py --visor RUTA`, con una foto o con la carpeta de una corrida (abre su `foto_ultima.npz`). Ventana de 1.200×800: el mapa a la izquierda (960) y el panel a la derecha (240), como v1. |
| **Andar** | Desde la foto, con las mismas reglas (nacen con mutación, mueren) y su propio azar; no guarda nada. A 30 ticks por segundo. Teclas: espacio, pausa; + y −, la velocidad (×1, ×4, ×16). Fijado en la sesión 3: sigue con la herencia de la corrida de la foto (la de una línea base, sin herencia); su azar sale de `--semilla` o, sin ella, se sortea y se imprime; ESC sale, como en v1. Con una foto de PPO (sesión 6), todos y los que nacen tienen el cerebro compartido y sortean, como en la corrida, con el azar del visor (decisión 27). |
| **Seguir** | Si mira una carpeta, cada 10 s revisa si `foto_ultima.npz` cambió y, si cambió, salta a la nueva. |
| **El panel** | El tick de la foto, la población, la energía promedio, los nacimientos y las muertes (por causa) de los últimos 1.000 ticks del visor, y las curvas del examen (`examen_manzanas` y `examen_arboles` de los 31 exámenes, leídas de `corrida.csv`; si existe `results/eco_s<S>_evolucion_sin_herencia/corrida.csv` de la misma semilla, también, en otro color). |
| **Un agente** | Con un clic, el agente elegido muestra sus 12 rayos, cada uno del color de lo que toca, y su energía, su edad y si tiene el hacha. |
| **Cómo se ve** | Con los sprites de v1 (`assets/sprites`); lo que no tenga sprite se dibuja como en v1. Cada tecla y cada salto de foto dejan su `print` en el log (LEC-004). |

## El código

| Qué | Dónde |
|---|---|
| **El paquete** | `src/eco/`: `parametros.py` (`ParametrosEco`: cada número de este spec, con su porqué en un comentario; decisión 25), `mundo.py` (el estado en arreglos y el tick, con numba), `vision.py` (la grilla y los rayos, con numba), `cerebro.py` (la red en lote, los pesos al azar y la mutación), `examen.py`, `programados.py`, `corrida.py` (el loop, los CSV y las fotos), `visor.py` (fase 1, pygame) y `ppo.py` (fase 3, torch). v1 no se toca. |
| **El comando** | `ecosistema.py`, en la raíz. Flags: `--semilla S` (sin ella se sortea y se imprime, como en `main.py`), `--ticks N` (por defecto 3.000.000), `--aprendiz evolucion\|ppo` (por defecto `evolucion`), `--sin-herencia` (solo con `evolucion`), `--salida CARPETA` (por defecto `results/eco_s<S>_<aprendiz>[_sin_herencia][_techo<N>][_rebrote<N>]/`), `--sin-examen`, `--banco`, `--calibrar`, `--visor RUTA`, `--techo N` (sesión 8, decisión 29: el techo de la corrida, o el del visor; con otro que 400, la carpeta por defecto termina en `_techo<N>` y el log lo dice; no va con `--banco` ni con `--calibrar`, y pide 100 o más) y `--rebrote N` (sesión 10, decisión 30: a cuántos ticks vuelve un árbol talado en la corrida, o en el visor; el examen sigue con 300; con otro que 300, la carpeta por defecto suma `_rebrote<N>` después de `_techo<N>` y el log lo dice; no va con `--banco` ni con `--calibrar`, y pide 1 o más). |
| **Lo que deja una corrida** | En su carpeta: `corrida.csv` (una fila por examen; si el último tick no es múltiplo de 100.000, una más en ese tick, con su examen y su foto), `examen.csv` (una fila por episodio de examen; con PPO, sorteando), con PPO `examen_mas_alta.csv` (el mismo examen con la salida más alta, sin criterio: decisión 27), las fotos y `log.txt` (con los pasos por segundo, que no van al CSV porque no se repiten byte a byte; con PPO, también lo de la última actualización). `--calibrar` deja `calibracion.csv`: una fila por programado y juego, con las columnas del examen. |
| **`corrida.csv`** | `semilla, aprendiz, herencia, tick, vivos, nacimientos, inmigrantes, muertes_hambre, muertes_vejez, energia_prom, edad_prom, manzanas_mapa, arboles_en_pie, arboles_cortados, con_hacha, golpes, golpes_en_arbol` y las de "Lo que resume" del examen. Son cuentas desde la fila anterior `nacimientos`, `inmigrantes`, las muertes, `arboles_cortados`, `golpes` y `golpes_en_arbol` (los golpes con el hacha que dieron en un árbol); las demás son el estado en ese tick. Los decimales, con 4 cifras, como en v1. |
| **`examen.csv`** | `semilla, aprendiz, herencia, tick, cerebro, mapa, manzanas, costado, giro_hacia, tick_hacha, golpes, golpes_hacha, golpes_hacha_arbol, arboles, balance, energia_final, ticks_vivo`. |
| **La lectura** | `mediciones/analizar_eco.py`: lee las carpetas de una tanda y de su línea base, calcula los criterios por semilla e imprime la tabla y la rama (con `--examen examen_mas_alta.csv`, la de PPO con la salida más alta, sin criterio). Se escribe y se prueba en la fase 0 con las corridas cortas de la calibración, antes de la primera tanda. |
| **El diagnóstico** | `mediciones/diagnostico_eco.py` (sesión 5, decisión 23): lee las fotos de una tanda y mide de qué viven en la corrida (las cuentas por agente, con el tick copiado y controlado contra `Mundo.paso`) y cómo les va solos en tres mundos (el del examen, el de su foto y el de su foto con 70 manzanas). Escribe en `results/eco_diag/`. El mundo de su foto vuelve en la lectura de PPO (decisión 26): con `--aprendiz ppo` (sesión 7), solo la pregunta b, sobre `eco_s<S>_ppo/foto_3000000.npz`, sorteando y con la salida más alta, con el control de A contra `examen.csv` y `examen_mas_alta.csv`; escribe en `results/eco_diag_ppo/`. Con `--tanda` (sesión 9, con `{s}` en lugar de la semilla), las fotos de PPO salen de otras carpetas: la lectura de la primera vuelta escribió en `results/eco_diag_ppo_techo150/`. El diagnóstico del giro (sesión 12, decisión 32), en `mediciones/diagnostico_giro.py`: el examen de PPO con una copia de `examen._jugar` que anota cada tick con una manzana a un costado (lo que ve, lo que decide y la probabilidad de girar hacia ella), controlado contra `examen.csv`; escribe en `results/eco_diag_giro/`. |
| **Las dependencias** | `numba` (0.68.1 o más, en la fase 0) y `torch` (2.9 o más, en la fase 3), a `requirements.txt`. Al instalar numba se verifica que numpy siga en 2.3.4: si cambiara, podrían cambiar los CSV de v1. |
| **Los tests** | `tests/test_eco_*.py`: las reglas del mundo, los rayos con casos geométricos, el cerebro, el examen, la reproducibilidad, los programados y las columnas de los CSV. La suite de hoy tarda ~2 min; los nuevos, menos de 1 min más (numba compila con `cache=True`). |

## Fases y sesiones

Las sesiones van en secuencia, con la bitácora de abajo. Al arrancar la primera, el spec pasa a `active/`.

| Fase | Qué | Sesiones (estimado) |
|---|---|---|
| 0. El mundo nuevo | numba al `.venv`; `parametros.py`, el mundo, la visión, el cerebro (con la mutación), la corrida (evolución y sin herencia), los CSV, las fotos y el banco, con sus tests (sesión 1). El examen, los programados, la calibración (chequeos a-g, en AnalisisQA) y `analizar_eco.py` probado (sesión 2). Si un chequeo falla, decide Fer (decisión 24). | 2 |
| 1. El visor | `visor.py` y `--visor`, verificado con una foto de la calibración. | 1 |
| 2. La evolución | La tanda: 10 corridas (semillas 1 a 5, con y sin herencia), a la vez (no más de 10, LEC-017), en segundo plano y con `fin.txt`, y el criterio escrito antes en AnalisisQA. La lectura: su sección en AnalisisQA (el criterio, los resultados por semilla, la rama, la curva y los SHA-256 de los CSV). Si no pasa, un diagnóstico de dónde se traba, que lee los CSV y las fotos sin cambiar la simulación, y se sigue a PPO (decisión 23). Estimado: de ~1 h 30 a 2 h la tanda (la fase 0 mide la velocidad). | 2 |
| 3. PPO | `ppo.py`, `torch` a `requirements.txt` y sus tests (la reproducibilidad, incluida); la tanda de 5 contra la línea base de la fase 2 (estimado, de ~2 a 3 h); la lectura, igual que en la fase 2, y la comparación con la evolución, también en el mapa de su foto (el mundo B del diagnóstico, sin criterio; decisión 26). | 2 |
| 4. Lo que decide Fer y el cierre | Con los dos resultados, Fer decide si sigue con un cambio por vez sobre el aprendiz que quedó más cerca (cada vuelta: diagnóstico → un cambio → tanda contra la anterior, con su criterio escrito antes; sin tope de vueltas) o cierra. Al cerrar: el README (una sección del núcleo nuevo, con sus números, y lo de hoy rotulado como v1), el CLAUDE.md (la estructura, el comando y que los parámetros de cada núcleo viven en su archivo), OPERACIONES (correr el núcleo nuevo y sus tiempos), el BACKLOG y `/close-spec`. Si la prueba chica pasó, el spec del puzzle se diseña aparte. | 1 o más |

## Criterios de done (DoD)

- [ ] **v1, congelada:** `tests/test_humo.py` pasa (los CSV de v1, byte a byte), y desde el commit del diseño no cambió
      ningún archivo de v1 (`main.py`, `config.py`, `experimento.py`, `src/agents/`, `src/evolution/`, `src/world/`,
      `src/analytics/`, `src/ui/`, sus tests, ni lo que ya estaba en `mediciones/`), salvo un arreglo de bug con su
      registro.
- [x] **Las dependencias:** `numba` y `torch` en `requirements.txt`, y numpy en 2.3.4 en el `.venv` (sesión 6).
- [x] **El núcleo:** `src/eco/` con los módulos de "El código" y `ecosistema.py` con sus flags; cada número de este spec,
      en `parametros.py` (sesión 6: `ppo.py`, `--aprendiz ppo` y los `ppo_*`).
- [x] **El mundo, la visión y el cerebro** cumplen sus tablas, con tests (sesión 1: `tests/test_eco_mundo.py`,
      `test_eco_vision.py` y `test_eco_cerebro.py`): los choques y el deslizamiento, comer, golpear
      y talar (3 golpes compartidos, 6 manzanas, el rebrote a los 300), el hacha (agarrarla, que quede, que se mude),
      los costos, nacer, morir, los inmigrantes y el techo; los rayos, con casos geométricos (una manzana en la
      dirección de un rayo, la oclusión de un árbol, el propio cuerpo que no se ve); la red y la mutación.
- [x] **La calibración:** los chequeos a-g, con sus números, en AnalisisQA; cada uno cumple su condición o tiene la
      decisión de Fer registrada (decisión 24). Sesión 2: a, c, e, f y g cumplen; b y d, con la decisión de Fer
      ([AnalisisQA](../../qa/AnalisisQA.md#eco-calibracion)).
- [x] **El visor:** abre una foto, la sigue, muestra el panel y los rayos del agente elegido (verificado en el log,
      LEC-004). Sesión 3: `tests/test_eco_visor.py` y el seguimiento de una corrida en vivo, en
      [AnalisisQA](../../qa/AnalisisQA.md#eco-visor).
- [x] **La evolución:** la tanda de 10, leída con los criterios 15 y 16 escritos antes en AnalisisQA, con la rama de
      cada uno (una de las de "Los criterios") y los SHA-256 de los CSV. Sesión 4: comer y talar, "No aprendido"
      ([AnalisisQA](../../qa/AnalisisQA.md#eco-evolucion)).
- [x] **PPO:** la tanda de 5, leída igual y contra la misma línea base, con su rama y sus SHA-256, y la comparación con
      la evolución, también en el mapa de su foto (el mundo B del diagnóstico, sin criterio; decisión 26). El criterio,
      con el examen sorteando; la salida más alta, informada (decisión 27). Sesión 7: comer y talar, "No aprendido"
      ([AnalisisQA](../../qa/AnalisisQA.md#eco-ppo)).
- [ ] **Lo que decide Fer,** registrado en el spec y en el BACKLOG. Sesión 7: seguir con PPO, un cambio por vez
      (decisión 28); sesión 8: la primera vuelta, con el techo en 150 (decisión 29); sesión 9: la segunda, con el
      rebrote en 100 ticks en la corrida (decisión 30); sesión 10: su tanda, después del piloto (decisión 31); sesión
      11: un diagnóstico del giro antes de la tercera vuelta (decisión 32); sesión 12: medir en la corrida por qué está
      pegado a los árboles (decisión 33); se marca cuando Fer decida cerrar.
- [ ] **Los docs:** README, CLAUDE.md, OPERACIONES y mejoras futuras al día; `python -m pytest -q` pasa.

## QA manual (IDs propuestos)

En ECO-09 a ECO-12, cualquier rama es un resultado válido: se verifica que la tanda esté leída con el criterio escrito
antes y que la rama sea una de las de "Los criterios" (LEC-034).

| ID | Caso | Criterio |
|----|------|----------|
| ECO-01 | v1 sigue igual | `test_humo` pasa; `git diff` desde el commit del diseño no toca los archivos de v1 |
| ECO-02 | numba sin mover numpy | `pip show numpy` da 2.3.4 después de instalar numba; `requirements.txt` lista numba (y torch desde la fase 3) |
| ECO-03 | Las reglas del mundo | Los tests de `tests/test_eco_*.py` pasan y cubren cada fila de "El mundo", "Las acciones y la energía" y "La población" |
| ECO-04 | Los rayos | Una manzana a 100 px en la dirección del rayo de +7,5°: ese rayo la ve, y ningún otro, con 1 − d/150 y d de 93 a 99 (su borde está a 95 px y la celda de 4 px corre el primer toque hasta 2,8 px; corregido en la sesión 1, que antes decía "± el paso de 3 px"); con un árbol en el medio, ve el árbol; el propio cuerpo no se ve |
| ECO-05 | La reproducibilidad | Misma semilla → `corrida.csv` y `examen.csv` iguales byte a byte (evolución y PPO); con `--sin-examen`, las columnas de la corrida iguales |
| ECO-06 | La velocidad | `--banco` da 300.000 pasos de agente por segundo o más, con una corrida sola |
| ECO-07 | La calibración | Los chequeos a-g cumplen o tienen la decisión de Fer, en AnalisisQA |
| ECO-08 | El visor | Abre una foto, salta a la nueva, el panel tiene sus curvas y un clic muestra los rayos; cada cosa, con su `print` en el log |
| ECO-09 | Comer, evolución | La rama de comer de la tanda de la fase 2, con su tabla por semilla |
| ECO-10 | Talar, evolución | La rama de talar de la tanda de la fase 2, con su tabla por semilla |
| ECO-11 | Comer, PPO | La rama de comer de la tanda de la fase 3, con su tabla por semilla |
| ECO-12 | Talar, PPO | La rama de talar de la tanda de la fase 3, con su tabla por semilla |
| ECO-13 | El registro | AnalisisQA (la calibración y cada tanda, con los SHA-256), el BACKLOG, mejoras futuras, el README, el CLAUDE.md y OPERACIONES, al día |

## Después de este spec (fuera de alcance)

- **El puzzle,** si pasa la prueba chica, en un spec propio. El esbozo: el orden de v1 (llave roja → puerta de madera →
  llave dorada → puerta de hierro → cofre), entrando de a un paso, cada uno con su examen y su criterio; cada paso paga
  en energía por sí mismo, no solo como camino al cofre (por ejemplo, detrás de la puerta de madera, un huerto donde
  crecen más manzanas; el cofre, mucha energía de una vez); tipos nuevos en los rayos (llave, puerta); quizás memoria;
  y el endurecimiento explícito, si hace falta.
- **Las mecánicas nuevas** (ítem 6), sobre el núcleo nuevo y después del puzzle.
- **Candidatas, en mejoras futuras:** la búsqueda por novedad (si la prueba chica falla por falta de exploración, por
  ejemplo, si nadie llega al hacha), la memoria, el endurecimiento explícito, la ecología del ítem 7 (manzanas bajo los
  árboles) y PPO con una red más grande (64×64).

## Bitácora de ejecución

### Sesión 0 — 2026-11-28 — El diseño

- **Hecho:** el spec, con las decisiones 1 a 25 cerradas con Fer en siete rondas. Lo que cambió el diseño, medido en la
  sesión: la red es el 4% del tiempo de v1; los rayos rinden más que el omnisciente y que los conos (16,5 manzanas por
  1.000 ticks contra 11,2 y 10,6), porque no ven a través de los árboles; numba da ~400.000 pasos por segundo contra
  ~9.900; y en v1 un agente que no come vive más que la generación.
- **Estados:** todo ⏳.
- **Desvíos del spec:** ninguno.
- **A medias o bloqueado:** nada.
- **Para verificar en producción:** N/A (no hay producción).
- **Próxima sesión:** la fase 0, sesión 1: el mundo nuevo.
  1. Mover el spec a `active/` (`git mv`) y su fila en el manifiesto.
  2. `pip install numba==0.68.1` en el `.venv`. `pip show numpy` tiene que seguir dando 2.3.4 (si no, parar y avisar a
     Fer). `numba>=0.68.1` a `requirements.txt`. `tests/test_humo.py` tiene que pasar.
  3. `src/eco/parametros.py`, con cada número de las tablas y su porqué.
  4. El mundo, la visión, el cerebro y la corrida (evolución y `--sin-herencia`), con los CSV y las fotos. El examen
     puede quedar como un stub que deja vacías sus columnas hasta la sesión 2. Los tests de las reglas, de los rayos y
     de la reproducibilidad (el chequeo g, sin el examen).
  5. El banco (`--banco`, el chequeo f), con su número en la bitácora.
  - **Trampas:** la reproducibilidad (numba en un hilo, sin `parallel` ni `fastmath`, y el azar sorteado con numpy,
    fuera de numba); los archivos nuevos van en LF (LEC-027), y después de editar se mira `git diff` (LEC-002); las
    carpetas de salida, cortas (LEC-026); v1 no se toca: si algo de v1 parece necesitar un cambio, se anota en mejoras
    futuras.

### Sesión 1 — 2026-11-28 — Fase 0, el mundo nuevo

- **Hecho:**
  - el spec pasó a `active/` (el manifiesto, y los links del BACKLOG y de mejoras futuras);
  - numba 0.68.1 (con llvmlite 0.50.0) en el `.venv`; numpy sigue en 2.3.4 y `tests/test_humo.py` pasa (15 de 15);
    `numba>=0.68.1` en `requirements.txt` y en la línea de las dependencias de CLAUDE.md;
  - `src/eco/`: `parametros.py` (`ParametrosEco`, una NamedTuple que numba recibe entera; cada número, con su porqué),
    `vision.py` (la grilla y los rayos), `cerebro.py` (los pesos al azar, la mutación y la red de un agente),
    `mundo.py` (el estado en arreglos; el tick en tres kernels, ver, decidir y actuar más el mundo, y uno de nacer; los
    uniformes se sortean con numpy en bloques y numba los consume con un cursor), `examen.py` (un stub: sus columnas
    quedan vacías) y `corrida.py` (el loop, los CSV, las fotos, el log y el banco);
  - `ecosistema.py` con `--semilla`, `--ticks`, `--aprendiz` (por ahora, solo `evolucion`), `--sin-herencia`,
    `--salida`, `--sin-examen` y `--banco`. `--calibrar`, `--visor` y `ppo` entran en sus sesiones;
  - 56 tests en `tests/test_eco_*.py` (el mundo 33, la visión 8, el cerebro 5, la corrida 10). La suite: 305, en
    2 min 35 s (los nuevos suman ~15 s);
  - el commit, al cerrar la sesión.
- **El banco (chequeo f):** 475.221, 479.390 y 457.815 pasos de agente por segundo en tres corridas seguidas (la primera
  de la sesión, recién compilada, dio 375.047, y otra, 555.750). **Cumple** (300.000 o más). Va a AnalisisQA con los
  demás chequeos en la sesión 2.
- **El chequeo g, sin el examen:** dos corridas de 20.000 ticks con la semilla 1, y una tercera con `--sin-examen`, dan
  el mismo `corrida.csv` (SHA-256 `be67aaeab653d1b2ac34dd08ffa13282b0402d39d833db25392f20d360bb5308`) y el mismo
  `examen.csv` (`967a5fcd…62a2`, solo el encabezado). Se repite con el examen en la sesión 2. Las 17 columnas de la
  corrida no tienen que cambiar cuando entre el examen.
- **Lectura anticipada del chequeo e.** El chequeo formal es de la sesión 2, pero el examen no cambia la corrida, así que
  va a dar lo mismo. La corrida sin herencia, semilla 1, 300.000 ticks (`--sin-examen`, `results/eco_lectura_e/`), da
  **43 nacimientos** (13, 13 y 17 en cada tramo de 100.000 ticks), **contra 100: no cumpliría.** La población queda
  clavada en 20, sostenida por los inmigrantes: cada 100.000 ticks entran ~1.200, y mueren ~1.140 de hambre y ~110 de
  vejez. **Con herencia, la misma semilla despega** (`results/eco_lectura_e_herencia/`, 105 s): 3.309, 6.415 y 6.899
  nacimientos por tramo (16.623 en total; ningún inmigrante después del tick 100.000), ~200 vivos con energía ~80, la
  mitad con el hacha, 19.898 árboles cortados, casi todas las muertes de vejez (6.569 contra 320 de hambre en el último
  tramo) y ~35 manzanas en el mapa: la población se come el mundo (decisión 12). Por la decisión 24, no se tocó
  ningún valor: lo decide Fer, con la propuesta de abajo.
- **Estados:** el ítem del DoD "El mundo, la visión y el cerebro", ✅. ECO-01: v1 no se tocó (`git diff` sin archivos de
  v1; `test_humo` pasa). ECO-02, ✅ en lo de numba (torch, en la fase 3). ECO-03, ✅. ECO-04, ✅, con el criterio
  corregido (desvío 2). ECO-05: la evolución sin el examen, ✅; con el examen, en la sesión 2; PPO, en la fase 3.
  ECO-06, ✅.
- **Desvíos del spec, y por qué:**
  1. **La fila del último tick.** Si la corrida termina fuera de un múltiplo de 100.000, `corrida.csv` lleva una fila
     más en ese tick, con su examen y su foto. Sin ella, la corrida de 20.000 ticks del chequeo g tendría solo la fila
     del tick 0, y compararla no probaría nada. Las corridas de 3.000.000 de ticks no cambian. Anotado en "El código".
  2. **ECO-04 decía "± el paso de 3 px", y eso no puede cumplirse siempre.** El borde de la manzana está a 95 px, y la
     celda de 4 px corre el primer toque hasta 2,8 px (media diagonal). En 2.000 lugares al azar, el rayo de +7,5° la ve
     siempre, y ningún otro rayo la ve, a 96 px (72%), 99 (25%) o 93 (2%). El criterio pasa a "d de 93 a 99". Es lo de LEC-033: la
     tolerancia se escribió razonada, sin medir. Fer puede pedir otra cosa.
  3. **"Adentro del tronco nuevo"** se lee como el centro de la manzana a menos de 14 px del centro del árbol (el radio
     del tronco), y quedó escrito así en la fila de "Talar". Las que quedan tocando el tronco se pueden comer igual.
  - Del código, sin cambiar reglas: las manzanas viven en un arreglo de 2.048 (si se llenara, la que no entra no
    aparece, como cuando no hay lugar); "chocó" compara la posición real (de frente contra una pared, deslizar mueve
    ~10⁻¹⁶ px y el float no cambia); con 299 manzanas pueden aparecer 2 y quedar 301 (el spec dice "si hay menos de 300,
    aparecen 1 o 2"); si en los 20 intentos de una manzana (o los 100 de un inmigrante) no hay ninguno que cumpla ni
    siquiera sin la condición de los vivos (probabilidad de ~10⁻²³), esa no aparece en ese tick.
- **El chequeo e, decidido por Fer el 2026-11-28 (decisión 24):** eligió la propuesta de abajo, y la tabla de los
  chequeos ya la dice. Es un desvío del spec: el chequeo pasa a pedirle los 100 nacimientos a la corrida con herencia.
  La propuesta era **que el chequeo e mire la corrida con herencia** (100
  nacimientos o más en 300.000 ticks, semilla 1: dio 16.623), y que la sin herencia se informe sin condición (43). El
  chequeo pregunta si la evolución puede arrancar, y la línea base no acumula por cómo está hecha: cada hijo es un
  cerebro al azar, como un inmigrante. Que tenga 43 hijos en 300.000 ticks dice que el azar casi no junta, que es lo que
  piden los chequeos a y b. La otra salida es tocar la economía (por ejemplo, el umbral de 150 o el tope de 300
  manzanas) hasta que la sin herencia llegue a 100, pero eso cambia el mundo de los dos brazos y fortalece la línea
  base. Contra la propuesta: con 20 vivos, el examen de la línea base va a tomar los 20 que haya, no 64.
- **A medias o bloqueado:** el examen es un stub (sesión 2).
- **Para verificar en producción:** N/A (no hay producción).
- **Próxima sesión:** la fase 0, sesión 2: el examen y la calibración.
  1. `src/eco/examen.py`, de verdad: 64 cerebros al azar entre los vivos, 4 mapas fijos (semillas 9001 a 9004), 2.000
     ticks, en lote (los 256 episodios a la vez, cada uno con su grilla: ~24 MB en int16), con `rayos_agente` y
     `decidir` de la sesión 1. Las filas de `examen.csv` y el resumen de `corrida.csv`, como dice "El examen". El
     generador del examen: el spec no fija su semilla; la propuesta es uno por examen, `PCG64(SeedSequence([semilla,
     tick]))`, así un examen no depende de los anteriores. El lugar y el rumbo de salida, de la semilla del mapa y del
     número del cerebro (por ejemplo, `SeedSequence([9001, k])`).
  2. Las reglas de actuar están adentro de `mundo._actuar_y_mundo`. Para que el examen use las mismas, se saca el cuerpo
     de cada agente a una función njit común. El control: `python ecosistema.py --semilla 1 --ticks 20000 --sin-examen`
     sigue dando el `corrida.csv` del chequeo g de arriba (`be67aaea…`). Con `--sin-examen`, porque con el examen sus
     columnas se llenan y el archivo cambia.
  3. `src/eco/programados.py` (el azar, el recolector, el talador y el que golpea siempre, decidiendo con las 63
     entradas) y `--calibrar`, que deja `calibracion.csv`.
  4. Los chequeos a a g: sus condiciones se escriben en AnalisisQA antes de correr; después, sus números. El f, con el
     banco otra vez. El g, otra vez, ahora con el examen. El e, como lo dice la tabla
     desde la decisión de Fer: los 100 nacimientos, en la corrida con herencia; la sin herencia, solo informada.
  5. `mediciones/analizar_eco.py`, probado con las corridas cortas de la calibración.
  - **Trampas:** el examen no puede tocar `mundo.rng` ni `mundo.azar`; lo controla el test
    `test_sin_examen_las_columnas_de_la_corrida_son_iguales`, que hoy pasa sin hacer nada porque el examen es un stub.
    Si un agente muere en el examen, el resto del episodio cuenta como nada. "Una manzana a un costado" usa el rayo de
    la manzana más cercana, entre los rayos cuyo primer toque es una manzana. `examen_precision` queda vacío si no hubo
    golpes con el hacha. Con ~200 vivos la corrida va a ~470.000 pasos por segundo: unos 20 min por corrida de
    3.000.000 de ticks sola, sin contar el examen.

### Sesión 2 — 2026-11-28 — Fase 0, el examen y la calibración

- **Hecho:**
  - el turno de cada agente y el rebrote de los árboles, sacados de `_actuar_y_mundo` a `mundo.actuar_agente` y
    `mundo.rebrotar`, que el examen usa con las mismas reglas; el mundo lleva `man_suelta` (si la manzana la soltó un
    árbol), que el examen necesita para reponer solo las otras. Control: `--semilla 1 --ticks 20000 --sin-examen` da
    `be67aaea…` antes y después, y el banco sigue en ~500.000;
  - `src/eco/examen.py`, de verdad: la muestra, los 4 mapas fijos (un `Mundo` con las semillas 9001 a 9004), los
    episodios de a uno con una sola grilla que se rehace solo cuando cambian las manzanas o los árboles (el agente está
    solo y no se ve), las filas de `examen.csv` y el resumen de `corrida.csv`. ~1 s por examen de 64 cerebros;
  - `src/eco/programados.py` (el recolector, el talador y el que golpea siempre, con las 63 entradas; el azar son
    cerebros al azar) y `--calibrar`, que deja `calibracion.csv` y los veredictos de a a d en el log (`corrida.calibrar`);
    en `vision.py`, `rayo_mas_cercano` y `lado_rayo`; en `parametros.py`, los números de la calibración y de los
    criterios;
  - `mediciones/analizar_eco.py`, probado con el par del chequeo e y con una mini tanda de 5 semillas × 2 de 20.000
    ticks (`results/eco_pt/`), y con tests de cada rama;
  - 25 tests nuevos (`test_eco_examen.py` 12, `test_eco_programados.py` 7, `test_eco_analizar.py` 5 y uno en
    `test_eco_corrida.py`); el examen chico en `P_CORTA`. La suite: 330, en 2 min 24 s;
  - la calibración, en [AnalisisQA](../../qa/AnalisisQA.md#eco-calibracion): las condiciones, escritas antes de correr;
    después, los números. **a, c, e, f y g cumplen; b y d, con la decisión de Fer** (abajo). LEC-035.
- **Estados:** el DoD de la calibración, ✅. ECO-05: la evolución, con el examen, ✅ (PPO, en la fase 3). ECO-07, ✅.
  ECO-01: v1 no se tocó (`git diff` sin archivos de v1). ECO-03: 81 tests del núcleo nuevo.
- **Desvíos del spec, y por qué:**
  1. **b, dado por cumplido por Fer (decisión 24):** el recolector come 11,33 (pedía 12) con +72 de balance. El 12 era un
     margen sobre el seguidor del prototipo, que se destrababa girando 0,6 rad de una vez: con el "gira a la derecha
     hasta que vuelve a moverse" del spec, el prototipo cae de 16,5 a 10,3 (las otras reglas nuevas no restan). El
     techo del examen para comer pasa a ser 11,33, y el 6,0 del criterio 15, el 53% del recolector.
  2. **d, releído por Fer (decisión 24):** golpea siempre acierta 0,371 (pedía 0,20 o menos). Golpea cada 10 ticks esté
     donde esté, así que su precisión es la parte de su tiempo con el hacha a alcance de un árbol. d pasa a pedir que
     quede debajo de la condicional del criterio 16 (0,50) y gane menos que el talador: 0,371 y 236 contra 278.
  3. **Dos frases razonadas que no se sostienen,** corregidas con el número sin cambiar reglas: el azar gira hacia la
     manzana 0,13 a 0,16 (no "cerca de 1/3"), y en el examen muere la mitad de los cerebros al azar (no "no muere").
  4. **Lo que el spec no fijaba, fijado en el código y escrito en sus tablas:** el azar del examen (la muestra, de
     `SeedSequence([semilla, tick])`; cada lugar, de `SeedSequence([9001 + m, k])`, que también da dónde reaparecen las
     manzanas y rebrotan los árboles: el mismo cerebro en el mismo lugar juega siempre el mismo episodio); el empate de
     "una manzana a un costado" (el rayo más cercano al centro); `examen_giro` vacío sin ticks a un costado; el talador
     sigue hacia el árbol mientras golpea, y si chocó gira a la derecha antes de ir hacia un árbol o un hacha.
- **Lo que se vio, sin criterio:** la corrida del e con herencia ya come 8,9 manzanas por 1.000 ticks en el examen del
  tick 100.000 (el azar, 0,2) y gira hacia la manzana 0,51 a 0,60; talar, todavía no. Es una semilla y un décimo de la
  corrida: no es la lectura.
- **A medias o bloqueado:** nada.
- **Para verificar en producción:** N/A (no hay producción).
- **Próxima sesión:** la fase 1, el visor ("El visor (fase 1)"; DoD "El visor"; ECO-08).
  1. Un `Mundo` desde una foto (por ejemplo, `Mundo.desde_foto(ruta, semilla)`: arma un mundo vacío y copia los
     arreglos de la foto; `man_suelta` en False, la foto no lo guarda). Control: `--semilla 1 --ticks 20000
     --sin-examen` sigue dando `be67aaea…` y la suite pasa.
  2. `src/eco/visor.py` (pygame) y `--visor RUTA` en `ecosistema.py`: con una foto o con una carpeta (abre su
     `foto_ultima.npz`); ventana de 1.200×800, el mapa a la izquierda (960) y el panel a la derecha (240). Anda desde
     la foto con las mismas reglas y su propio azar, a 30 ticks por segundo; espacio, pausa; + y −, ×1, ×4 y ×16. Con
     una carpeta, cada 10 s mira si `foto_ultima.npz` cambió y salta a la nueva. No guarda nada.
  3. El panel: el tick de la foto, la población, la energía promedio, los nacimientos y las muertes por causa de los
     últimos 1.000 ticks del visor, y las curvas de `examen_manzanas` y `examen_arboles` de `corrida.csv` (y, si existe,
     las de `results/eco_s<S>_evolucion_sin_herencia/corrida.csv`, en otro color). Un clic elige un agente: sus 12
     rayos del color de lo que tocan, su energía, su edad y si tiene el hacha.
  4. Los sprites de v1: qué archivo es cada cosa, en `src/ui/renderer.py:45` en adelante (`assets/sprites/characters/`
     y `environment/NNN.png`); lo que no tenga sprite, como lo dibuja v1. Cada tecla y cada salto de foto, con su
     `print` (LEC-004).
  5. Verificarlo con el par del chequeo e, corrido otra vez con los nombres por defecto, así el panel encuentra la
     curva de la línea base: `ecosistema.py --semilla 1 --ticks 300000` (deja `results/eco_s1_evolucion/`, ~2 min) y lo
     mismo con `--sin-herencia` (`results/eco_s1_evolucion_sin_herencia/`, ~30 s); tienen que dar los SHA-256 de
     `results/eco_e_con/` y `eco_e_sin/` publicados en AnalisisQA (#eco-calibracion). La tanda de la fase 2 los pisa
     después. Para "seguir", el visor mirando `results/eco_s1_evolucion/` mientras esa corrida anda (una foto cada
     100.000 ticks, ~40 s). Los tests, con `SDL_VIDEODRIVER=dummy`, como `tests/test_pantallas.py:38`.
  - **Trampas:** el visor no puede tocar una corrida ni sus archivos (solo lee); su azar no es el de la corrida (la
    foto no guarda el generador). Los archivos nuevos en LF (LEC-027), y después de editar, `git diff` (LEC-002). La
    tanda de la fase 2, después del visor: una corrida con herencia sola, ~19 min (300.000 ticks en 114 s con ~200
    vivos; si la población crece hacia 400, más); las 10 a la vez, a medir.

### Sesión 3 — 2026-11-28 — Fase 1, el visor

- **Hecho:**
  - `Mundo.desde_foto(foto, semilla)`: un mundo vacío (`poblacion=0`) con los arreglos de la foto, cada agente en su
    número y el tick de la foto; `corrida.leer_foto`, que lee la foto entera a memoria y la cierra. Control:
    `--semilla 1 --ticks 20000 --sin-examen` da `be67aaea…` con todo el código nuevo;
  - `src/eco/visor.py` y `--visor RUTA` en `ecosistema.py` (con una foto o con una carpeta; con `--semilla`, el azar
    del visor): el mapa con los sprites de v1 (`SpriteManager`, el pasto en damero, el árbol a 32 px), el panel (el tick
    de la foto y el de ahora, la velocidad, la corrida, la población, la energía, los nacimientos y las muertes de los
    últimos 1.000 ticks, las curvas de `examen_manzanas` y `examen_arboles` con la línea base de la misma semilla si
    existe, el agente elegido y las teclas), los rayos del elegido, las teclas y el seguimiento cada 10 s. La clase
    `Visor` no abre la ventana (la abre `abrir`), así los tests y la verificación la manejan sin pantalla;
  - en `parametros.py`, los números del visor (`visor_*`); en `guardar_foto`, el reintento del reemplazo (abajo);
  - 17 tests en `tests/test_eco_visor.py`. La suite: 347, en 2 min 28 s;
  - el par del chequeo e otra vez, con los nombres por defecto (`results/eco_s1_evolucion/` en 123 s y
    `eco_s1_evolucion_sin_herencia/` en 32 s): dan los SHA-256 publicados de `eco_e_con/` y `eco_e_sin/`, y el de
    herencia, con el visor leyendo sus fotos mientras andaba;
  - la verificación, en [AnalisisQA](../../qa/AnalisisQA.md#eco-visor): el visor siguió esa corrida en vivo y saltó a
    las fotos de 100.000, 200.000 y 300.000 a los 6, 2 y 6 s de escritas, a 29,7 cuadros por segundo; cada cosa, con
    su línea en el log.
- **Estados:** el DoD del visor, ✅. ECO-08, ✅. ECO-01: v1 no se tocó (`git diff` desde el diseño sin archivos de v1;
  el visor importa de `src/ui/` sin cambiarlo, decisión 3). ECO-03: 98 tests del núcleo nuevo.
- **Desvíos del spec, y por qué:**
  1. **La foto, con el que escribe esperando al que lee** (LEC-036). En Windows, `os.replace` no puede pisar un archivo
     abierto: si el visor leía la foto justo cuando la corrida la reemplazaba, se caía la corrida. Medido: con la foto
     abierta y un solo intento, `PermissionError`. Ahora la corrida reintenta hasta 20 veces, cada 0,1 s
     (`REEMPLAZO_INTENTOS` y `REEMPLAZO_ESPERA`, del código), y el visor tiene la foto abierta lo que tarda en leerla.
     Escrito en la fila "Las fotos".
  2. **Lo que el spec no fijaba, fijado y escrito en la fila "Andar":** el visor sigue con la herencia de la corrida de
     la foto; su azar sale de `--semilla` o se sortea y se imprime; ESC sale, como en v1.
  - Del código, sin cambiar reglas: el clic elige al vivo más cercano a 12 px o menos (el sprite mide 16); si el elegido
    muere, o su número lo toma un recién nacido en el mismo tick, deja de estar elegido, con su `print`; los rayos del
    elegido son los del estado de ahora (`rayos_de` llena la grilla, que el tick siguiente vuelve a llenar); un rayo que
    no toca nada se dibuja fino hasta los 150 px.
- **Corregido con el OK de Fer:** en `parametros.py` quedaban frases de la sesión 0 que la sesión 2 corrigió en el spec y
  no en el código (`examen_energia`: "con 100, el azar no muere"; `criterio_giro`: "el azar da cerca de 1/3";
  `criterio_manzanas_min`: "un 36% del seguidor"), y el chequeo d comparaba con `chequeo_d_precision` (0,20): `--calibrar`
  imprimía "d NO cumple", aunque la fila del chequeo d, releída por Fer, pide menos de 0,50 y menos balance que el
  talador. Ahora los comentarios dicen lo medido, `chequeo_d_precision` ya no está y d compara con `criterio_precision`
  (menor que 0,50). El comentario de `chequeo_b_manzanas` dice que Fer lo dio por cumplido, y su condición no cambió.
  `--calibrar` da el mismo `calibracion.csv` (`a446d86b…`), con "d cumple"; el control sigue en `be67aaea…`.
- **A medias o bloqueado:** nada.
- **Para verificar en producción:** N/A (no hay producción).
- **Próxima sesión:** la fase 2, sesión 1: la tanda de la evolución ("Fases y sesiones"; "Los criterios"; DoD "La
  evolución"; ECO-09 y ECO-10).
  1. Arrancar desde `main` limpio (`git status -sb`) y anotar el commit: es el código de la tanda.
  2. **El criterio, en AnalisisQA, antes de lanzar:** una sección nueva (`<a id="eco-evolucion">`) con los criterios 15
     y 16 de "Los criterios", con sus números (`criterio_*` de `parametros.py`), sus ramas, las carpetas, el commit y
     los comandos de la tanda y de la lectura.
  3. **El script de la tanda,** escrito con la herramienta Write (no por heredoc) en `results/eco_tanda_f2/tanda.sh`:
     las 10 corridas a la vez (`.venv/Scripts/python.exe -u ecosistema.py --semilla S` y lo mismo con `--sin-herencia`, S de 1 a 5, sin
     `--salida`, así quedan en `results/eco_s<S>_evolucion[_sin_herencia]/`, donde las lee `analizar_eco.py`), cada una
     con su `.out` en `results/eco_tanda_f2/`, con `&` y `wait`. Al final, cuenta los `log.txt` que dicen
     `Fin: 3000000 ticks` y escribe la cuenta en `results/eco_tanda_f2/fin.txt` (el `wait` da 0 aunque una se caiga,
     LEC-017). Se lanza en segundo plano con `bash` y se espera a `fin.txt` en segundo plano.
  4. Mientras anda: el tiempo, de los `log.txt` (una línea cada 100.000 ticks, con los pasos por segundo). Fer puede
     mirarla con `python ecosistema.py --visor results/eco_s1_evolucion`.
  5. Con `fin.txt` en 10 de 10: cada `corrida.csv` con 31 filas (más el encabezado); `python mediciones/analizar_eco.py`
     da la tabla por semilla y la rama de comer y la de talar. A AnalisisQA: la tabla, las ramas, la curva de los 31
     exámenes por semilla, lo que se informa sin criterio y los SHA-256 de los 20 CSV. Si una rama no es "aprendido",
     el diagnóstico de la decisión 23 va en la sesión siguiente.
  - **Trampas:** la tanda pisa `results/eco_s1_evolucion/` y `eco_s1_evolucion_sin_herencia/` de esta sesión (sus CSV
    son los de `eco_e_con/` y `eco_e_sin/`, publicados). No editar `src/eco/` mientras anda: la tanda es la del commit
    del paso 1. El tiempo, a medir: sola, una con herencia tarda ~21 min (300.000 ticks en 123 s con ~200 vivos; si la
    población crece hacia 400, más) y una sin herencia ~5,5 min (32 s); las 10 a la vez en 6 núcleos, el spec estimaba
    de 1 h 30 a 2 h. En la línea base, con 20 vivos, el examen toma los 20 (`examen_cerebros`), no 64: `examen.csv`
    tiene menos filas, y está previsto.

### Sesión 4 — 2026-11-28 — Fase 2, la tanda de la evolución

- **Hecho:**
  - el criterio, en [AnalisisQA](../../qa/AnalisisQA.md#eco-evolucion), escrito antes de lanzar: los criterios 15 y 16
    con sus números (`criterio_*`), las ramas, el commit de la tanda (`3584bf2`), las carpetas y los comandos;
  - la tanda: 10 corridas de 3.000.000 de ticks a la vez (las semillas 1 a 5, con y sin herencia), lanzadas con
    `results/eco_tanda_f2/tanda.sh` (fuera de git). Tardó **34 min** (de las 21:22:55 a las 21:56:51): 10 de 10 en
    `fin.txt`, cada `corrida.csv` con 31 filas. Los primeros 300.000 ticks de la semilla 1 dan, byte a byte, las filas
    del chequeo e (`eco_e_con/`);
  - la lectura con `mediciones/analizar_eco.py` y, en AnalisisQA, la tabla por semilla, las ramas, lo que se informa sin
    criterio, la curva de los 31 exámenes y los SHA-256 de los 20 CSV. Las tablas salieron de un script descartable
    sobre los CSV (LEC-016);
  - fuera del spec: el `.venv` guardaba en sus scripts la ruta de la carpeta vieja del proyecto, y en la terminal MSYS2
    de Fer `python` era el de la Store (sin numba: el visor no abría). Fer pidió arreglar a mano la línea 38 de
    `.venv/Scripts/activate` (fuera de git); el resto, en [mejoras futuras](../../product/mejoras_futuras.md).
- **El resultado:** **comer, no aprendido** (la condición 1 en 1 de 5 semillas y la 2 en 3 de 5) y **talar, no
  aprendido** (la 1 en 0 de 5 y la 2 en 3 de 5). Comen de 6 a 22 veces lo de la línea base, pero solo la semilla 2 llega
  al mínimo de 6,0; giran hacia la manzana de 0,42 a 0,63 (la línea base, de 0,10 a 0,16); ninguna tala un árbol por
  1.000 ticks en el examen (de 0,04 a 0,35).
- **Lo que se vio, sin criterio** (el detalle, en AnalisisQA): la población con herencia despega de los 20 vivos en
  cualquier momento (de antes del tick 100.000 en la semilla 1 a cerca del 1.500.000 en la 4), y después **en la corrida
  le va bien**: ~220 vivos, que mueren casi todos de vejez y talan el mapa (al final quedan de 3 a 16 árboles en pie de
  40 y de 22 a 43 manzanas). **En el examen, no:** solos, con 40 árboles y 70 manzanas, comen de 1,8 a 6,6, pierden
  energía en 4 de 5 semillas y se mueren del 12 al 70% de los episodios. El examen de comer subió (la semilla 2 llegó a
  14,35, más que el recolector) y bajó cuando la población empezó a talar en masa. La hipótesis, para el diagnóstico:
  lo que evoluciona es vivir en el mundo talado y lleno de la corrida, y el examen mide el mundo del comienzo, solos.
- **Estados:** el DoD de la evolución, ✅. ECO-09 y ECO-10, ✅: la tanda leída con el criterio escrito antes, y las
  ramas son de las de "Los criterios" (LEC-034: cualquier rama vale). ECO-01: v1 no se tocó (`git diff` sin archivos de
  v1). No cambió código: la suite es la de la sesión 3.
- **Desvíos del spec:** ninguno en la simulación ni en los criterios. El tiempo: 34 min contra 1 h 30 a 2 h estimados.
  Las corridas sin herencia tardaron ~450 s, y las con herencia, de 1.363 a 2.035 s, porque cuatro de cinco pasaron
  cientos de miles de ticks en 20 vivos antes de despegar.
- **A medias o bloqueado:** nada.
- **Para verificar en producción:** N/A (no hay producción).
- **Próxima sesión:** la fase 2, sesión 2: el diagnóstico de dónde se traba (decisión 23; "Fases y sesiones"). No cambia
  la simulación ni los criterios: lee los CSV y las fotos de la tanda.
  1. Arrancar desde `main` limpio (`git status -sb`) y anotar el commit.
  2. **Las preguntas, escritas en AnalisisQA antes de medir** (una sección nueva, `<a id="eco-diagnostico">`), cada una
     con lo que se mide y qué diría cada respuesta:
     - **a. ¿De qué viven en la corrida los cerebros del final?** Desde `foto_3000000.npz` de cada
       `results/eco_s<S>_evolucion/` (leída con `corrida.leer_foto`; `Mundo.desde_foto(foto, S)` y `Mundo.paso`, con la semilla S de la corrida como
       azar del diagnóstico, como el visor), andar 20.000 ticks y medir por agente: las manzanas por 1.000 ticks; de
       esas, cuántas soltó un árbol (`man_suelta`) y si el que la come dio algún golpe a ese árbol; los golpes y los
       cortes, con el hacha y sin ella. El `Mundo` no lleva cuentas por agente: el script las saca sin cambiar
       `src/eco/`, comparando el estado antes y después de cada `paso`. Control: la suma por agente da las cuentas del
       `Mundo` en esos ticks (`Mundo.cuentas`: los golpes, los golpes en un árbol y los cortes).
     - **b. ¿Cuánto de lo que pasa en el examen es el mundo talado y cuánto es estar solo?** Los cerebros de esas mismas
       fotos, con el código del examen, solos, en dos mundos: los mapas del examen (40 árboles y 70 manzanas, la
       referencia) y mapas con los árboles en pie y las manzanas de la propia foto. Manzanas, giro, árboles, balance y
       cuántos se mueren, en cada uno.
     - **c. ¿Qué cambió en la semilla 2 entre el examen del 2.500.000 (14,06 manzanas) y el del 3.000.000 (5,85)?**
       Las filas de sus `examen.csv` (los golpes, el hacha, las muertes) y los cerebros de `foto_2500000.npz` y
       `foto_3000000.npz` en la pregunta a.
  3. El script, en `mediciones/diagnostico_eco.py`: lee las fotos y escribe en `results/eco_diag/`, nunca en las
     carpetas de la tanda. Control: dos veces con la misma semilla da lo mismo, y los SHA-256 de la tanda (en
     AnalisisQA) no cambian.
  4. Lo medido, en AnalisisQA, y con eso una propuesta para Fer. Si el diagnóstico dice que el examen no mide lo que
     aprende la corrida, cambiar el examen o los criterios es un desvío: lo decide Fer antes de la fase 3 (decisión 24).
     Si no, sigue la fase 3, PPO, como está (decisión 23).
  - **Trampas:** `desde_foto` deja `man_suelta` en False para las manzanas de la foto, porque la foto no lo guarda: en
    la pregunta a, las que ya estaban se cuentan aparte. En la pregunta b, un agente solo no sostiene el mapa talado:
    con las reglas del mundo, los árboles cortados de la foto vuelven a crecer a los 300 ticks. Antes de medir se escribe
    si en ese mapa rebrotan o no, y por qué. Las tablas, desde los CSV (LEC-016). En el examen, la línea
    base toma 20 cerebros y no 64 (está previsto). Una tanda nueva, si hiciera falta, tarda ~35 min con las 10 a la vez.
    Para el visor desde la terminal de Fer, `.venv/Scripts/python.exe` o el `activate` arreglado.

### Sesión 5 — 2026-11-28 — Fase 2, el diagnóstico

- **Hecho:**
  - las preguntas a, b y c, escritas en [AnalisisQA](../../qa/AnalisisQA.md#eco-diagnostico) antes de medir, cada una con
    lo que diría cada respuesta. También antes de medir: en el mapa de la foto, los árboles cortados no rebrotan (un
    agente solo no sostiene el mapa talado), y se suma un mundo C (los árboles de la foto con 70 manzanas) para separar
    los árboles de la densidad de manzanas (LEC-019);
  - `mediciones/diagnostico_eco.py`. a: 20.000 ticks desde cada foto, con las cuentas de cada agente y el origen de cada
    manzana. b: los 64 cerebros del examen en los mundos A (el examen), B (la foto) y C, con el recolector, el talador y
    el azar de referencia. c: la semilla 2 entre el 2.500.000 y el 3.000.000. Desde `109d163`, las 6 fotos en ~6 min;
  - los controles: en las 6 fotos, el mundo medido es el de `Mundo.paso` (con otra semilla, distinto); la suma por agente
    da las cuentas del `Mundo`; el mundo A da las filas de `examen.csv`; la repetición da los 5 CSV byte a byte, y los
    SHA-256 de la tanda no cambiaron;
  - 4 tests en `tests/test_eco_diagnostico.py`. La suite: 351, en 2 min 34 s;
  - fuera del diagnóstico: una celda de la tabla de la sesión 4 (las muertes en el examen de la línea base de S3, 114 de
    240 y no 113: contaba `ticks_vivo` menor que 2.000), corregida con una nota.
- **El resultado** (el detalle, en AnalisisQA):
  - a: en la corrida **se comen todo lo que aparece y recolectan** (del 69 al 75% de lo que comen apareció solo).
    Talan como población (la mitad de los cortes, con 2 o 3 golpeadores), no cada uno (de 0,23 a 0,49 cortes por 1.000
    ticks). Lo que come cada uno, de 9,4 a 9,5 manzanas por 1.000 ticks en las 6 fotos, lo fija la comida que aparece
    sobre los que son, no lo bien que busca;
  - b: **en el mapa de su foto mejoran las cinco semillas** frente al recolector (de 0,13–0,52 en el examen a
    0,37–1,44); S2 y S3 lo igualan, y S1, S4 y S5 quedan de 0,32 a 0,52. En el mapa del examen golpean sin el hacha
    (del 91 al 97% de sus golpes), y eso es de la mitad a tres cuartos de su déficit;
  - c: en S2, el examen cayó cuando la corrida se puso a talar: golpean 5 veces más y comen menos estando vivos, y en su
    mapa siguen igualando al recolector.
- **Decidido por Fer (2026-11-29):** la decisión 26, PPO como está, y en su lectura, sin criterio, el examen en el mapa
  de su foto. Escrita en "Decisiones cerradas", en la fila de la fase 3, en el DoD de PPO y en "El código".
- **Estados:** la fase 2, hecha. ECO-09 y ECO-10 no cambian: las ramas siguen siendo "No aprendido". ECO-01: v1 y
  `src/eco/` no se tocaron (`git diff` sin esos archivos). LEC-037, con su regla en OPERACIONES § Medir.
- **Desvíos de la bitácora, y por qué:**
  1. Las cuentas por agente no salen de comparar el estado antes y después de `Mundo.paso`: con ~220 agentes por tick,
     en orden al azar, de ahí no se sabe quién comió qué ni a qué árbol le pegó. El script copia los pasos 3 a 5 llamando
     a las funciones de `src/eco/`, y lo controla contra `Mundo.paso` arreglo por arreglo.
  2. El mundo C, que la bitácora no pedía (LEC-019), y b también con la foto del 2.500.000 de la semilla 2 (la pregunta c
     pedía solo a).
- **A medias o bloqueado:** nada.
- **Para verificar en producción:** N/A (no hay producción).
- **Próxima sesión:** la fase 3, sesión 1: PPO ("PPO (fase 3)", "Fases y sesiones"; decisiones 18, 23 y 26; DoD "PPO"
  y "Las dependencias"; ECO-02 y ECO-05). La tanda va en la sesión 2 de la fase.
  1. Arrancar desde `main` limpio (`git status -sb`) y anotar el commit.
  2. `torch>=2.9` a `requirements.txt`. Ya está en el `.venv` (2.9.0+cpu): no se instala nada. `python -m pip show
     numpy torch` tiene que dar numpy 2.3.4 (ECO-02).
  3. **Antes de escribir `ppo.py`, cómo entra PPO al tick.** `Mundo.paso` calcula las entradas adentro (`ver`) y decide con
     las redes de cada uno. Además, `_actuar_y_mundo` descarta la energía comida y gastada de cada agente
     (`actuar_agente` las devuelve), y la recompensa de PPO las necesita. Recomendado: cambiar `src/eco/mundo.py` (no es
     v1) para que `paso` reciba de afuera quién decide y el kernel guarde lo comido y lo gastado por agente. **Control:**
     `python ecosistema.py --semilla 1 --ticks 20000 --sin-examen` sigue dando `be67aaea…`, y la suite pasa. La otra
     opción es un paso propio en `ppo.py`, como `paso_medido` del diagnóstico, controlado contra `Mundo.paso`.
  4. `src/eco/ppo.py`, con la tabla "PPO (fase 3)":
     - la red de "El cerebro" en torch (63 → 32 tanh → 7), con los pesos iniciales de `cerebro_al_azar` para la semilla,
       más el valor (32 → 1, en 0);
     - al entrenar, cada decisión se sortea con softmax; la recompensa es (lo comido − lo gastado) / 10, por cuerpo y por
       tick, y lo del hijo no cuenta;
     - morir termina el episodio de ese cuerpo, y un lugar de los arreglos que toma un recién nacido empieza otro;
     - tandas de 256 ticks, GAE y la actualización con los hiperparámetros del spec, y la reproducibilidad
       (`manual_seed`, `set_num_threads(1)`, `use_deterministic_algorithms(True)`);
     - el examen: el cerebro compartido en los 64 lugares, con la salida más alta (los pesos, en el formato de
       `cerebro.py`, para `examinar_cerebros`).
  5. `--aprendiz ppo` en `ecosistema.py`, que hoy acepta solo `evolucion`. `--sin-herencia` va solo con `evolucion`. La
     foto guarda el cerebro compartido: fijar el formato y que lo lean el visor, `Mundo.desde_foto` y `muestra_examen` de
     `diagnostico_eco.py`, porque el mundo B vuelve en la lectura de PPO (decisión 26).
  6. Los tests:
     - la red de torch, con la salida más alta, decide lo mismo que `cerebro.decidir` con los mismos pesos;
     - la recompensa y GAE, con un caso armado a mano;
     - la reproducibilidad: dos corridas de 20.000 ticks con la misma semilla dan los mismos CSV (ECO-05);
     - la foto con el cerebro compartido.
  7. Una corrida corta para medir el tiempo (`--aprendiz ppo --semilla 1 --ticks 300000`) y, con eso, estimar la tanda.
     El spec estimaba ~2,5 veces la evolución: con las 5 a la vez, de 2 a 3 h.
  - **Trampas:**
    - la línea base de PPO es la sin herencia de la fase 2 (`results/eco_s<S>_evolucion_sin_herencia/`): no se corre otra
      vez, y `analizar_eco.py --aprendiz ppo` ya la usa;
    - un control de igualdad no lo prueba la misma corrida en los dos lados (LEC-023): la comparación tiene que poder
      fallar, como en el diagnóstico;
    - `diagnostico_eco.py` lee `foto["pesos"]` como una fila por vivo, y con PPO es uno solo;
    - torch, en un solo hilo, como pide el spec: con más hilos, el orden de las sumas puede cambiar, y con él el CSV.

### Sesión 6 — 2026-11-29 — Fase 3, el código de PPO

- **Hecho** (desde `7579a90`):
  - `torch>=2.9` en `requirements.txt`; `python -m pip show numpy torch` da numpy 2.3.4 y torch 2.9.0 (ECO-02);
  - cómo entra PPO al tick, con la opción recomendada: `Mundo.paso(decisiones)` acepta una función que recibe el mundo
    ya visto; el kernel deja `Mundo.comido` y `Mundo.gastado` de cada uno; `Mundo(..., compartido=True)` da a todos, a
    los hijos y a los inmigrantes el mismo cerebro (`cambiar_compartido` lo actualiza). Control: `be67aaea…`;
  - `src/eco/ppo.py`: la red en torch (float64), la recompensa y los episodios por lugar de los arreglos, GAE, la
    actualización con los hiperparámetros del spec (los `ppo_*` de `parametros.py`) y la reproducibilidad;
  - `--aprendiz ppo` en `ecosistema.py` (`--sin-herencia`, solo con la evolución); la foto de PPO con una sola fila de
    pesos, que leen `Mundo.desde_foto`, el visor ("PPO" en el panel) y `muestra_examen` del diagnóstico; el examen de PPO,
    el cerebro compartido en los 64 lugares;
  - la reproducibilidad: dos corridas de 20.000 ticks en dos procesos dan los mismos tres CSV (ECO-05); la corrida de
    300.000 ticks que mide el tiempo; 9 tests en `tests/test_eco_ppo.py`. Todo, en
    [AnalisisQA](../../qa/AnalisisQA.md#eco-ppo-codigo);
  - **la decisión 27**, de Fer: en la corrida de 300.000 ticks, a PPO le fue bien en la corrida y mal en el examen
    (0,81 manzanas). El mismo cerebro, sorteando, come 7,97: su salida más alta casi no avanza ni gira. Ahora el examen
    de PPO sortea (`POLITICA_SORTEO`, `cerebro.sortear`, con el azar del examen de cada lugar), y la salida más alta va
    a `examen_mas_alta.csv`, sin criterio; `analizar_eco.py --examen` lee uno u otro. LEC-038, con su regla en
    OPERACIONES § Medir;
  - el registro: la tabla de PPO (lo fijado en esta sesión y el tiempo), "El examen", el visor, "El código", la
    decisión 27, el BACKLOG, mejoras futuras (una corrida de PPO más rápida), CLAUDE.md (`torch` en el stack) y las
    lecciones LEC-038 y LEC-039.
- **Estados:** el DoD de las dependencias y el del núcleo, ✅. ECO-02, ✅ (torch). ECO-05, ✅ también con PPO. ECO-01: v1
  no se tocó (`git diff` sin archivos de v1; `test_humo` pasa). La suite: 360, en 2 min 58 s.
- **Desvíos del spec, y por qué:**
  1. La decisión 27: PPO, en el examen, sorteando (el spec decía la salida más alta). La decidió Fer con lo medido.
     Por coherencia, también sortea el mundo de una foto de PPO (el visor y el diagnóstico), con su propio azar: con la
     salida más alta, el visor mostraría una política que la corrida no juega.
  2. El tiempo: una corrida, ~3,4 h; la tanda de 5, de 3,5 a 4,5 h, contra 2 a 3 h estimadas. Más de la mitad es la
     actualización. No se optimizó: cambiaría los CSV y no hace falta para la tanda (queda en mejoras futuras).
  3. En la suite, la reproducibilidad de PPO corre 1.500 ticks con tandas de 64 (23 actualizaciones), no 20.000: tarda
     segundos. La de 20.000 con la tanda del spec se corrió con el comando, y sus SHA-256 están en AnalisisQA.
  4. Fuera de PPO: `test_eco_diagnostico` pasó una vez y falló la siguiente, por el caché de numba de un módulo cargado
     por ruta sin `sys.modules` (LEC-039). Los dos tests que cargan el diagnóstico ahora lo registran; el caché viciado
     se borró.
- **A medias o bloqueado:** nada.
- **Para verificar en producción:** N/A (no hay producción).
- **Próxima sesión:** la fase 3, sesión 2: la tanda de PPO y su lectura ("Fases y sesiones"; decisiones 23, 26 y 27; DoD
  "PPO"; ECO-11 y ECO-12).
  1. Arrancar desde `main` limpio (`git status -sb`) y anotar el commit (el de esta sesión).
  2. **El criterio, en AnalisisQA antes de lanzar** (una sección nueva, `<a id="eco-ppo">`): los criterios 15 y 16 con
     sus números (`criterio_*` de `parametros.py`), leídos en `examen.csv` (PPO sorteando, decisión 27) contra la línea
     base sin herencia de la fase 2 (`results/eco_s<S>_evolucion_sin_herencia/`: no se corre otra vez); las ramas, el
     commit, las carpetas y los comandos. Sin criterio: `examen_mas_alta.csv`, la curva de los 31 exámenes, la población,
     y el examen en el mapa de su foto (el mundo B, decisión 26).
  3. **La tanda:** 5 corridas de 3.000.000 de ticks a la vez (`python ecosistema.py --aprendiz ppo --semilla S`, S de 1
     a 5), en segundo plano, con un lanzador como `results/eco_tanda_f2/tanda.sh` (fuera de git): copiarlo a
     `results/eco_tanda_f3/tanda.sh` con las 5 de PPO y que cuente "de 5" en `fin.txt`. De 3,5 a 4,5 h. Mientras corre,
     el paso 4.
  4. **El mundo B para PPO** en `mediciones/diagnostico_eco.py`: hoy lee `eco_s<S>_evolucion` y pide fotos con
     herencia. Un `--aprendiz ppo` que lea `eco_s<S>_ppo/foto_3000000.npz` y corra solo la pregunta b (los mundos A, B y
     C; `muestra_examen` ya pone el cerebro compartido en los 64 lugares), con `POLITICA_SORTEO` (y la salida más alta,
     informada), y que el control de A sea contra el `examen.csv` de PPO (y `examen_mas_alta.csv`). Probarlo con una
     corrida corta de PPO (`--ticks 20000`, en otra carpeta), no con la tanda a medias.
  5. **La lectura,** cuando `fin.txt` diga 5 de 5: `python mediciones/analizar_eco.py --aprendiz ppo` (el criterio) y
     con `--examen examen_mas_alta.csv` (informado); en AnalisisQA, la tabla por semilla, las ramas, la curva, la
     comparación con la evolución en el mapa del examen y en el de su foto, y los SHA-256 de los 15 CSV. Con los dos
     resultados, la fase 4 la decide Fer (decisión 23).
  - **Trampas:**
    - la línea base se examina con la salida más alta (la evolución decide así) y PPO sorteando: el cerebro al azar de
      PPO, sorteando, ya come 1,19 en el tick 0, más que la línea base. El mínimo de 6,0 y el giro son la protección
      (LEC-018); decirlo en la lectura;
    - `results/eco_ppo_tiempo/` (300.000 ticks) es de antes de la decisión 27: su `examen.csv` es de la salida más alta.
      No sirve de tanda ni de control del examen nuevo;
    - la pregunta a del diagnóstico no va con PPO: su paso medido decide con `_decidir_todos` (la salida más alta), y
      el `Mundo.paso` de una foto de PPO sortea, así que su control fallaría;
    - al editar `diagnostico_eco.py`, correr sus tests dos veces: la segunda lee los kernels del caché de numba
      (LEC-039). Si el script, corrido directo, falla con un error de importación de numba, borrar
      `mediciones/__pycache__/diagnostico_eco.*.nbi` y `.nbc`;
    - nada pesado mientras corre la tanda: el tiempo estimado es con las 5 solas (cada una usa un núcleo de 6);
    - si la tanda no entra en la sesión, la lectura va en la siguiente: anotar en esta bitácora el commit y la hora de
      inicio de la tanda.

### Sesión 7 — 2026-11-29 — Fase 3, la tanda de PPO y su lectura

- **Hecho** (desde `669db15`):
  - el criterio, en [AnalisisQA](../../qa/AnalisisQA.md#eco-ppo), escrito antes de lanzar: los criterios 15 y 16 con sus
    números, leídos en `examen.csv` (sorteando) contra la línea base sin herencia de la fase 2; las ramas; lo que la
    comparación no protege (cada uno se examina con su regla) y que la protección son los números fijos;
  - la tanda: 5 corridas de PPO de 3.000.000 de ticks a la vez, con `results/eco_tanda_f3/tanda.sh` (fuera de git). Tardó
    **4 h 34 min** (de las 15:25:56 a las 20:00:05): 5 de 5 en `fin.txt`. Los primeros 300.000 ticks de la semilla 1
    dan, byte a byte, las columnas de la corrida de `results/eco_ppo_tiempo/` (sesión 6), y su tick 0, el de una corrida
    corta de esta sesión que repite los SHA-256 de la sesión 6 (ECO-05 entre sesiones);
  - `--aprendiz ppo` en `mediciones/diagnostico_eco.py`: solo la pregunta b, sobre `foto_3000000.npz`, sorteando y con la
    salida más alta, con el control de A contra `examen.csv` y `examen_mas_alta.csv`; un test en `tests/test_eco_ppo.py`
    (los tests del diagnóstico, dos veces: 14 y 14). El diagnóstico de la evolución, corrido otra vez, da sus 5 CSV byte
    a byte. La suite: 361, en 3 min 58 s;
  - la lectura: con `analizar_eco.py` (los dos exámenes) y el diagnóstico (`results/eco_diag_ppo/`, repetido byte a
    byte), en AnalisisQA la tabla por semilla, las ramas, el cerebro al azar del tick 0, la salida más alta, la
    población, la curva, el mapa de su foto, la comparación con la evolución y los SHA-256 de los 15 CSV y de los 2 del
    diagnóstico. Las tablas, de un script descartable sobre los CSV (LEC-016);
  - la decisión 28, de Fer, y el registro: el BACKLOG, mejoras futuras, LEC-040 con su regla en OPERACIONES § Medir.
- **El resultado:** **comer, no aprendido** (la condición 1 en 2 de 5 y la 2 en 0 de 5) y **talar, no aprendido: golpea
  bien, pero tala poco** (la 1 en 0 de 5 y la 2 en 5 de 5). Comen de 4,16 a 6,61 manzanas por 1.000 ticks (S3 y S4
  llegan al 6,0) y giran hacia la manzana de 0,357 a 0,456; aciertan del 67 al 85% de los golpes con el hacha, pero talan
  de 0,12 a 0,29 árboles. Con la salida más alta, de 0,67 a 0,76 manzanas.
- **Lo que se vio, sin criterio** (el detalle, en AnalisisQA): la población despega enseguida (~250 vivos en el
  100.000), tala el mapa desde el primer tramo y casi nadie muere de hambre. En el examen, solos, no se mueren (de 0 a 2
  episodios de 768, con balance positivo), y en el mapa de su foto quedan de 0,60 a 1,32 del recolector. El examen de
  comer sube en el primer tramo (S2 a S5, de 10,64 a 14,97 manzanas y un giro de 0,51 a 0,58 en el del 100.000) y baja en
  el segundo; en la corrida aprenden a no golpear el aire y a moverse menos (lo que gastan en avanzar y girar en el
  examen, de ~13 por 1.000 ticks a de 4,5 a 7,3).
- **Decidido por Fer (2026-11-29):** la decisión 28, seguir con PPO, un cambio por vez. Escrita en "Decisiones
  cerradas", en el DoD y en el BACKLOG.
- **Estados:** la fase 3, hecha. El DoD de PPO, ✅. ECO-11 y ECO-12, ✅: la tanda leída con el criterio escrito antes, y
  las ramas son de las de "Los criterios" (LEC-034). ECO-05, ✅ también entre sesiones. ECO-01: v1 y `src/eco/` no se
  tocaron (`git diff` sin esos archivos).
- **Desvíos del spec, y por qué:**
  1. El criterio decía que el 6,0 era "5 veces lo que come el cerebro al azar sorteando", razonado con la semilla 1. El
     tick 0 de la tanda lo midió en las 5: de 1,19 a 4,53, así que en S2, S3 y S5 el 6,0 es de 1,3 a 1,7 veces el azar.
     Se corrigió con una nota, sin cambiar el criterio, y la lectura informa cada semilla contra su cerebro al azar
     (LEC-040).
  2. `diagnostico_b` recibe los parámetros (`p`), para que el test use los de la corrida corta de PPO; por defecto, los
     del spec.
  3. Sumado a la lectura, sin criterio: lo que gasta PPO en moverse en el examen, sacado de `examen.csv` (10 por manzana,
     menos el balance, vivir y los golpes, sobre los ticks vividos).
  4. El tiempo: 4 h 34 min contra 3,5 a 4,5 h estimadas.
- **A medias o bloqueado:** nada.
- **Para verificar en producción:** N/A (no hay producción).
- **Próxima sesión:** la fase 4, primera vuelta con PPO (decisión 28; "Fases y sesiones"): los pilotos, la propuesta del
  cambio a Fer y, con lo que elija, el cambio, su criterio y la tanda. La lectura va en la sesión siguiente.
  1. Arrancar desde `main` limpio (`git status -sb`) y anotar el commit (el de esta sesión).
  2. **Los pilotos, sin criterio, antes de proponer** (LEC-033: la pregunta a Fer lleva el número). Una corrida de PPO de
     300.000 ticks, semilla 1, por candidata de [mejoras
     futuras](../../product/mejoras_futuras.md#aparecido-en-el-diagnóstico-de-la-evolución--2026-11-28), cada una con un
     solo parámetro de `ParametrosEco` cambiado. Los valores, razonados, no medidos:
     - **que buscar pague:** `techo=150` (hoy 400). PPO vive en ~265 sin llegar al techo, así que solo actúa un techo
       menor; con 150, hay ~1,8 veces más comida por cabeza;
     - **que el mapa no se tale entero:** `rebrote=100` (hoy 300 ticks). Con ~0,115 cortes por tick, ~35 de los 40
       árboles están cortados (una cuenta, L = λW); con 100, del orden de 12, si no cortan más.
     Con un script descartable que llama a `corrida.correr(1, ticks=300_000, salida=..., p=ParametrosEco()._replace(...),
     aprendiz="ppo")`, en `results/eco_piloto_techo150/` y `results/eco_piloto_rebrote100/`, nunca en las carpetas de las
     tandas. Las dos a la vez, ~20 min. **Control del script:** sin `_replace` y con `ticks=20_000` da el `corrida.csv`
     de la sesión 6 (`2e0e31a5…`, en [AnalisisQA](../../qa/AnalisisQA.md#eco-ppo-codigo)). Se lee, frente a los primeros
     300.000 ticks de `results/eco_s1_ppo/`: el examen del 100.000, del 200.000 y del 300.000 (manzanas, giro y lo que
     gasta en moverse, con la cuenta de AnalisisQA) y el mundo de la corrida (vivos, árboles en pie, manzanas en el mapa).
  3. **La propuesta a Fer,** con los pilotos en AnalisisQA (una sección nueva, `<a id="eco-pilotos">`): cada candidata,
     con lo que movió y sus contras. Si ningún piloto mueve el mundo de la corrida, se dice y se propone igual. Cambiar el
     mundo es un desvío del spec: elige Fer (decisión 24), y queda como decisión 29.
  4. **El cambio,** como un flag de `ecosistema.py` que cambia ese parámetro: los valores por defecto no cambian, así que
     `be67aaea…`, los tests y las tandas de las sesiones 4 y 7 se siguen regenerando. Con su test y su fila en la tabla
     del spec.
  5. **El criterio, en AnalisisQA antes de lanzar** (`<a id="eco-ppo-vuelta1">`): los criterios 15 y 16, con sus números,
     contra una línea base sin herencia nueva, con el mismo cambio. La tanda de la sesión 7, al lado, sin criterio. Si
     "contra la anterior" de "Fases y sesiones" parece pedir otra cosa, se pregunta antes de lanzar.
  6. **Las tandas:** primero la línea base (5 corridas `--sin-herencia` con el flag; ~450 s cada una), después las 5 de
     PPO con el flag (~4 h 30 min), cada una con un lanzador como `results/eco_tanda_f3/tanda.sh` y su `fin.txt`. La
     lectura, en la sesión siguiente: anotar en esta bitácora el commit y la hora de inicio.
  - **Trampas:**
    - `techo` es el tamaño de los arreglos, y `Mundo.paso` sortea `3 * techo` uniformes por tick: con otro techo cambia
      todo el azar de la corrida. El piloto se compara en lo que mide, no tick a tick;
    - con `techo=150`, cada tanda de PPO tiene menos transiciones (~150 × 256 contra ~265 × 256);
    - los pilotos son una semilla y 300.000 ticks: sirven para proponer, no para leer un criterio;
    - `results/eco_s<S>_ppo/` y `results/eco_diag_ppo/` son la referencia de esta sesión (los SHA-256, en AnalisisQA): no
      escribir ahí;
    - la cuenta de lo que gasta en moverse vivía en el scratchpad: está escrita en AnalisisQA (#eco-ppo), "Lo que se
      vio";
    - nada pesado mientras corre una tanda; si se edita `diagnostico_eco.py`, sus tests dos veces (LEC-039).

### Sesión 8 — 2026-11-30 — Fase 4, primera vuelta: los pilotos, el techo en 150 y las tandas

- **Hecho** (desde `099b186`):
  - los pilotos, sin criterio ([AnalisisQA](../../qa/AnalisisQA.md#eco-pilotos)): una corrida de PPO de 300.000 ticks,
    semilla 1, con `techo=150` y otra con `rebrote=100`, con un script descartable (fuera de git), las dos a la vez con
    el control, de las 08:39:40 a las 09:07:07. El control del script dio los tres SHA-256 de la sesión 6. La cuenta de lo
    que gasta en moverse, controlada contra los números de la sesión 7;
  - la propuesta a Fer, con los pilotos, y la **decisión 29**: el techo en 150; la tanda se lee con los criterios 15 y 16
    contra una línea base sin herencia nueva con el mismo techo, y la de la sesión 7 va al lado, sin criterio;
  - `--techo N` en `ecosistema.py`: la corrida y el visor; la carpeta por defecto termina en `_techo<N>` y el log lo dice;
    no va con `--banco` ni con `--calibrar` y pide 100 o más. Su test, en `tests/test_eco_corrida.py`. Los valores por
    defecto no cambian (`be67aaea…`). La suite: 362, en 2 min 34 s;
  - el criterio, en [AnalisisQA](../../qa/AnalisisQA.md#eco-ppo-vuelta1), escrito antes de lanzar, con el piso de
    LEC-040 y los controles de la tanda;
  - el registro: el BACKLOG, mejoras futuras, LEC-041 con su regla en OPERACIONES § Medir; commit `32da84f`;
  - la línea base desde `32da84f`: 5 corridas `--sin-herencia --techo 150`, de las 09:59:35 a las 10:06:14, `fin.txt` 5
    de 5; ninguna pasó de 100 vivos. Sus SHA-256, en AnalisisQA;
  - **la tanda de PPO, lanzada a las 10:06:29 desde `32da84f`** con `results/eco_tanda_v1/tanda.sh` (5 corridas
    `--aprendiz ppo --techo 150`, semillas 1 a 5, en `results/eco_s<S>_ppo_techo150/`). El tick 0 de las 5 semillas, byte
    a byte el de la sesión 7 (el piso es el escrito).
- **Los pilotos dieron** (una semilla, sin criterio): con `techo=150`, el examen del 200.000 y del 300.000 come 10,19 y
  11,19 manzanas por 1.000 ticks (la referencia, 3,11 y 8,42; el recolector, 11,33), con un giro de 0,413 y 0,447 y 0,79
  y 0,92 árboles. En la corrida, 150 vivos con energía de 125 a 140 (la referencia, ~85), más manzanas en el mapa y los
  mismos árboles en pie (de 7 a 16). Con `rebrote=100`, de 15 a 17 árboles en pie, pero de 348 a 365 vivos y el examen
  más bajo (de 3,07 a 4,65).
- **Estados:** la fase 4, primera vuelta: la tanda de PPO, andando. El DoD "Lo que decide Fer" lleva la decisión 29, sin
  tildar. ECO-01: v1 no se tocó (`git diff` sin esos archivos). ECO-05: el tick 0, byte a byte entre sesiones.
- **Desvíos del spec, y por qué:**
  1. El techo de 400 (decisión 10) pasa a 150 en esta vuelta: lo eligió Fer (decisión 29), como pedía la decisión 24.
  2. El piloto del rebrote cambió también el examen: el examen recibe los parámetros de la corrida (`mundo.p`). No estaba
     previsto; lo mostró el control del tick 0 (LEC-041). Con el techo no pasa: el examen del tick 0 salió byte a byte.
  3. La cuenta del rebrote (L = λW) decía ~28 árboles en pie y dieron de 15 a 17: talaron 2,6 veces más.
  4. Sumado al plan: la carpeta por defecto con `_techo<N>` (para no pisar las corridas con el techo de 400), el techo en
     el log y `--techo` en el visor (que ve la línea base del mismo techo). Abrir con `--techo 150` una foto de una corrida
     con más de 150 vivos da `IndexError`: es un error de uso, sin manejo.
- **A medias o bloqueado:** la tanda de PPO, en marcha. Estimado de 3 a 4 h: termina entre las 13:10 y las 14:10.
- **Para verificar en producción:** N/A (no hay producción).
- **Próxima sesión:** la lectura de la primera vuelta (fase 4), con el criterio de
  [#eco-ppo-vuelta1](../../qa/AnalisisQA.md#eco-ppo-vuelta1).
  1. `git status -sb` (limpio, en el commit de cierre de esta sesión) y `results/eco_tanda_v1/fin.txt`: tiene que decir
     `5 de 5 terminadas`. Si no existe, la tanda sigue o se cayó: mirar `results/eco_tanda_v1/eco_s<S>_ppo_techo150.out`
     y cada `log.txt`. Anotar `tiempos.txt`.
  2. **El control de la tanda:** los primeros 300.000 ticks de la semilla 1 dan, byte a byte, el piloto
     `results/eco_piloto_techo150/`: sus 4 filas de `corrida.csv` (ticks 0 a 300.000) y sus episodios de `examen.csv` y
     de `examen_mas_alta.csv` (4 × 256), contra las filas de esos ticks en `results/eco_s1_ppo_techo150/`. El tick 0 de
     las 5 semillas ya se controló en esta sesión.
  3. **La lectura del criterio:** `python mediciones/analizar_eco.py --aprendiz ppo --tanda results/eco_s{s}_ppo_techo150
     --base results/eco_s{s}_evolucion_sin_herencia_techo150`, y lo mismo con `--examen examen_mas_alta.csv` (informado).
     La tabla por semilla y las ramas, en AnalisisQA (#eco-ppo-vuelta1, "Lo que dio").
  4. **Lo que se informa, sin criterio:** cada semilla contra su piso (el del tick 0 de la sesión 7); al lado, la sesión 7
     (los 3 últimos de `results/eco_s<S>_ppo/`: manzanas, giro, árboles y precisión), recordando que el promedio de 3
     exámenes varía de 0,45 a 2,03 manzanas por semilla; la población, las muertes, la energía, los árboles en pie y las
     manzanas en el mapa, `examen_hacha`, `examen_balance`, las muertes en el examen y lo que gasta en moverse (la cuenta
     de #eco-ppo: 10 por manzana, menos el balance, 0,02 por tick vivido y 0,5 por golpe, sobre los ticks vividos, examen
     por examen); la curva de los 31 exámenes. Las tablas, con un script descartable sobre los CSV (LEC-016).
  5. **El mapa de su foto** (decisión 26): `mediciones/diagnostico_eco.py --aprendiz ppo` lee `RAIZ/eco_s<S>_ppo/`, así que
     necesita una opción para otras carpetas (por ejemplo `--tanda` con `{s}`, como `analizar_eco.py`). **El control:**
     con la opción apuntando a `results/eco_s{s}_ppo` y una `--salida` nueva, tiene que dar los `b_episodios.csv` y
     `b_resumen.csv` de la sesión 7 (`3508b339…` y `46e121c6…`); sus tests, dos veces (LEC-039). Después, sobre `results/eco_s{s}_ppo_techo150`, con otra `--salida` (por ejemplo
     `results/eco_diag_ppo_techo150`).
  6. Los SHA-256 de los 15 CSV de PPO y de los 2 del diagnóstico, en AnalisisQA; la propuesta a Fer con lo medido (otra
     vuelta, con qué cambio y su piloto, o el cierre), que queda como decisión 30; el registro de siempre y el commit con
     confirmación.
  - **Trampas:**
    - `results/eco_s<S>_ppo/`, `results/eco_s<S>_evolucion_sin_herencia/` y `results/eco_piloto_*/` son referencias: no
      escribir ahí;
    - una foto no guarda el techo: el visor de estas corridas va con `--techo 150` (sin él, la población puede crecer
      hasta 400);
    - la línea base con el techo en 150 no llega al techo (100 vivos como máximo): difiere de la de la fase 2 solo en su
      azar;
    - si la tanda todavía anda, nada pesado hasta que aparezca `fin.txt`.

### Sesión 9 — 2026-11-30 — Fase 4, la lectura de la primera vuelta y la decisión 30

- **Hecho** (desde `36ddc03`):
  - la tanda de PPO terminó: `fin.txt` 5 de 5, de las 10:06:29 a las 13:18:16 (3 h 12 min; de 11.448 a 11.505 s cada
    corrida);
  - **el control de la tanda:** los primeros 300.000 ticks de la semilla 1 (las 4 filas de `corrida.csv` y los 1.024
    episodios de cada examen) dan, byte a byte, los del piloto `results/eco_piloto_techo150/`;
  - la lectura del criterio y lo informado, en [AnalisisQA](../../qa/AnalisisQA.md#eco-ppo-vuelta1) ("Lo que dio
    (sesión 9)"), con scripts descartables fuera de git, controlados contra los números ya publicados de la sesión 7 (las
    cuentas de la corrida, la curva, lo que gasta en moverse y el desvío entre ventanas);
  - `--tanda` en `mediciones/diagnostico_eco.py` (con `{s}`; solo con `--aprendiz ppo`), con su test en
    `tests/test_eco_diagnostico.py`. El control: apuntado a `results/eco_s{s}_ppo` da los dos CSV de la sesión 7 byte a
    byte (`3508b339…` y `46e121c6…`). Los tests del diagnóstico y de PPO, dos veces (LEC-039): 15 y 15. El mapa de su
    foto, en `results/eco_diag_ppo_techo150/`;
  - los SHA-256 de los 15 CSV de la tanda y de los 2 del diagnóstico, en AnalisisQA;
  - la propuesta a Fer y la **decisión 30**: la segunda vuelta, el rebrote de los árboles en 100 ticks solo en la
    corrida, con el techo en 150; primero el código y un piloto;
  - el registro: el BACKLOG, mejoras futuras, LEC-042 con su regla en OPERACIONES § Medir, y los dos links de la decisión
    29 a AnalisisQA, que decían `../qa/` (de la sesión 8); el commit de cierre.
- **Lo que dio:** comer, la condición 1 en 5 de 5 (de 8,49 a 14,70 manzanas) y la 2 en 2 de 5 (el giro, de 0,467 a
  0,514) → "No aprendido: come más sin ir a buscar la comida"; talar, la condición 1 en 1 de 5 (de 0,37 a 1,14 árboles)
  y la 2 en 5 de 5 → "No aprendido: golpea bien, pero tala poco". Según la ventana de 3 exámenes, el giro cumple en 0 a
  4 semillas (LEC-042). Con el hacha tala de 9,6 a 13,4 árboles por episodio, pero la agarra menos que el cerebro al
  azar en las 5 semillas. No aprende a moverse menos (gasta de 7,7 a 13,4 por 1.000 ticks). En el mapa del examen, el
  cerebro del 3.000.000 come de 0,73 a 1,21 del recolector (en la sesión 7, de 0,32 a 0,61).
- **Estados:** la fase 4, primera vuelta: leída; la segunda, decidida (decisión 30), sin código. El DoD "Lo que decide
  Fer" suma la decisión 30, sin tildar. ECO-01: v1 no se tocó (`git diff` sin esos archivos).
- **Desvíos del spec, y por qué:**
  1. El rebrote de 300 ticks ("El mundo", decisión 11) pasa a 100 en la corrida de la segunda vuelta: lo eligió Fer
     (decisión 30), como pide la decisión 24.
  2. Sumado a lo planeado, en la lectura: las ventanas de 3 exámenes (cuántas semillas cumplen cada condición en cada
     una), porque el giro quedó en el umbral (LEC-042), y el hacha contra el cerebro al azar, porque talar se traba ahí.
  3. `--tanda` del diagnóstico va solo con PPO: con la evolución, la pregunta c lee la semilla 2 de `--raiz`, y un
     `--tanda` la dejaría leyendo otra carpeta que la a y la b.
- **A medias o bloqueado:** nada.
- **Para verificar en producción:** N/A (no hay producción).
- **Próxima sesión:** la segunda vuelta (fase 4, decisión 30): el código de `--rebrote` y el piloto.
  1. `git status -sb` (limpio, en el commit de cierre de esta sesión).
  2. **`--rebrote N` en `ecosistema.py`,** como `--techo` (decisión 29): la corrida y el visor; no va con `--banco` ni con
     `--calibrar`; la carpeta por defecto suma `_rebrote<N>` después de `_techo<N>` (`ruta_por_defecto` en
     `src/eco/corrida.py`), y el log lo dice. **El examen se queda con el rebrote del spec, 300:** `rebrotar`
     (`src/eco/mundo.py:343`) es la única lectura de `p.rebrote`, y la usan la corrida y el examen; el examen toma
     `mundo.p` (`src/eco/examen.py:280`). El diagnóstico examina con `P` por defecto: ahí el rebrote ya es el del spec.
  3. **Los controles:** los valores por defecto no cambian (`--semilla 1 --ticks 20000 --sin-examen` da `be67aaea…`); con
     `--techo 150 --rebrote 100`, el examen del tick 0 de la semilla 1 (las 256 filas de `examen.csv` y las de
     `examen_mas_alta.csv`) da byte a byte el de `results/eco_s1_ppo_techo150/` (LEC-041); un test que pueda fallar: el
     árbol talado vuelve a los N ticks en la corrida y a los 300 en el examen. La suite completa, y dos veces si se toca
     `mediciones/diagnostico_eco.py` (LEC-039).
  4. **El piloto,** sin criterio (LEC-033), escrito antes con su cuenta (L = λW: cuántos árboles en pie se esperan):
     `.venv/Scripts/python.exe -u ecosistema.py --aprendiz ppo --techo 150 --rebrote 100 --semilla 1 --ticks 300000
     --salida results/eco_piloto_techo150_rebrote100`, en segundo plano (estimado, de 15 a 20 min). Contra los primeros
     300.000 ticks de `results/eco_s1_ppo_techo150/`, con la tabla de [#eco-pilotos](../../qa/AnalisisQA.md#eco-pilotos):
     los exámenes del 100.000 al 300.000 (manzanas, giro, árboles, `examen_hacha`, gasto en moverse, balance y muertes) y
     el mundo (vivos, energía, árboles en pie, manzanas en el mapa, cortados y nacimientos).
  5. Mientras corre el piloto, **las ventanas en `mediciones/analizar_eco.py`** (por ejemplo, `--ventanas`: cuántas
     semillas cumplen cada condición en cada ventana de 3 exámenes que no se pisan, del 300.000 al 2.900.000, y el desvío
     por semilla), para que la lectura de la segunda vuelta las lleve sin un script descartable (LEC-042). Su test y su
     control: sobre `results/eco_s{s}_ppo_techo150` con su base, el giro cumple en 0, 1, 1, 2, 2, 1, 2, 4 y 2 semillas y
     las manzanas, en 4, 5, 4, 5, 5, 5, 5, 5 y 4, con los desvíos de la tabla de AnalisisQA; sobre `results/eco_s{s}_ppo`,
     el desvío de las manzanas va de 0,45 (S2) a 2,03 (S1).
  6. **La propuesta a Fer con el piloto** (seguir a la tanda o no: la decisión 31). Si sigue: el criterio, escrito antes
     en AnalisisQA (`#eco-ppo-vuelta2`: los criterios 15 y 16 contra una línea base nueva, `--sin-herencia --techo 150
     --rebrote 100`, como en la decisión 29; la primera vuelta y las ventanas al lado, sin criterio; el control del piso
     en el tick 0), el commit, y las tandas como en la sesión 8 (primero la línea base, ~7 min; después PPO, ~3 h 15 min;
     cada una con su `tanda.sh` y su `fin.txt` en `results/eco_tanda_v2_base/` y `results/eco_tanda_v2/`).
  - **Trampas:**
    - `results/eco_s<S>_ppo_techo150/`, `results/eco_s<S>_evolucion_sin_herencia_techo150/` y
      `results/eco_diag_ppo_techo150/` son referencias desde ahora, como las de antes (`results/eco_s<S>_ppo/`,
      `results/eco_piloto_*/`): no escribir ahí;
    - `results/eco_piloto_rebrote100/` (sesión 8) tiene el techo en 400 y el examen con el rebrote en 100: no se compara
      con el piloto nuevo;
    - una foto no guarda ni el techo ni el rebrote: el visor de estas corridas va con los dos flags;
    - la línea base con el techo en 150 no llega al techo (~22 vivos); con el rebrote en 100 cambian sus árboles en pie y
      su azar, así que es otra corrida. El piso de LEC-040 es el tick 0 de PPO: si el control del paso 3 sale byte a
      byte, es el ya medido.

### Sesión 10 — 2026-11-30 y 2026-12-01 — Fase 4, segunda vuelta: `--rebrote`, el piloto y las tandas

- **Hecho** (desde `94c70dd`):
  - `--rebrote N` en `ecosistema.py`: la corrida y el visor; la carpeta por defecto suma `_rebrote<N>` después de
    `_techo<N>` y el log lo dice (`rebrote 100 (el examen, 300)`); no va con `--banco` ni con `--calibrar` y pide 1 o
    más. **El examen se queda con el rebrote del spec:** `examinar` (`src/eco/examen.py`) examina con los parámetros de
    la corrida y `rebrote=300`. Sus tests, en `tests/test_eco_corrida.py` y `tests/test_eco_examen.py`; el del examen (el
    árbol talado vuelve a los N ticks en la corrida, y el examen recibe 300) falla sin el cambio de `examinar`;
  - los controles: los valores por defecto no cambian (`be67aaea…`); con `--techo 150 --rebrote 100 --ticks 0`, el tick
    0 de la semilla 1 es byte a byte el de `results/eco_s1_ppo_techo150/`. La suite: 365, en 2 min 43 s;
  - `--ventanas` en `mediciones/analizar_eco.py`, con su test. El control: sobre la primera vuelta da las cuentas por
    ventana (el giro en 0, 1, 1, 2, 2, 1, 2, 4 y 2 semillas; las manzanas en 4, 5, 4, 5, 5, 5, 5, 5 y 4) y los desvíos
    de AnalisisQA; sobre la sesión 7, el desvío de las manzanas de 0,45 a 2,03;
  - el piloto, sin criterio, con su cuenta escrita antes ([AnalisisQA](../../qa/AnalisisQA.md#eco-piloto-rebrote)):
    semilla 1, 300.000 ticks, con el comando, el 2026-11-30 de las 19:01:08 a las 19:12:50;
  - la propuesta a Fer y la **decisión 31** (2026-12-01): la tanda;
  - el criterio, en [AnalisisQA](../../qa/AnalisisQA.md#eco-ppo-vuelta2), escrito antes de lanzar; LEC-043 con su regla
    en OPERACIONES § Editar archivos; el BACKLOG y mejoras futuras; commit `ee72fd7`;
  - la línea base desde `ee72fd7`: 5 corridas `--sin-herencia --techo 150 --rebrote 100`, de las 20:29:42 a las
    20:37:10, `fin.txt` 5 de 5. Casi no tala (de 95 a 125 árboles en toda la corrida), así que queda casi igual que la de
    la primera vuelta. Su tick 0, byte a byte el de la primera vuelta; sus SHA-256, en AnalisisQA;
  - **la tanda de PPO, lanzada a las 20:37:28 desde `ee72fd7`** con `results/eco_tanda_v2/tanda.sh` (5 corridas
    `--aprendiz ppo --techo 150 --rebrote 100`, semillas 1 a 5, en `results/eco_s<S>_ppo_techo150_rebrote100/`). El tick
    0 de las 5 semillas, byte a byte el de la primera vuelta (el piso es el escrito).
- **El piloto dio** (una semilla, sin criterio): en el examen del 200.000 y del 300.000, 17,70 y 15,09 manzanas por
  1.000 ticks y 1,70 y 1,60 árboles (la primera vuelta, 10,19 y 11,19, y 0,79 y 0,92), y agarra el hacha en el 30% y el
  25% de los episodios (el cerebro al azar, en el 9%); el giro, 0,521 y 0,488, dentro de lo que varía un examen solo. En
  la corrida, 150 vivos, de 11 a 17 árboles en pie (antes, de 7 a 16) y de 17.780 a 24.681 cortes por tramo (de 8.694 a
  10.342).
- **Estados:** la fase 4, segunda vuelta: la tanda de PPO, andando. El DoD "Lo que decide Fer" lleva la decisión 31, sin
  tildar. ECO-01: v1 no se tocó (`git diff` sin esos archivos). ECO-05: el tick 0, byte a byte entre sesiones.
- **Desvíos del spec, y por qué:**
  1. La cuenta del piloto (L = λW) esperaba de ~20 a ~30 árboles en pie y quedaron de 11 a 17: talaron de 2 a 2,4 veces
     más que en la primera vuelta, con un ritmo que sube tramo a tramo. Es la segunda vez que falla por lo mismo (sesión
     8): con más árboles en pie, talan más.
  2. Sumado al plan: LEC-043. Para ver que el test del examen fallaba sin el cambio, un `git stash` y su `stash pop`
     dejaron `src/eco/examen.py` entero en CRLF, sin que `git diff` lo mostrara; se devolvió a LF.
  3. Las ventanas usan el desvío muestral (`statistics.stdev`) y empiezan en el 300.000, como las de AnalisisQA de las
     sesiones 8 y 9.
- **A medias o bloqueado:** la tanda de PPO, en marcha. Estimado de 3 a 4 h (la primera vuelta, 3 h 12 min): termina
  entre las 23:40 y las 00:40.
- **Para verificar en producción:** N/A (no hay producción).
- **Próxima sesión:** la lectura de la segunda vuelta (fase 4), con el criterio de
  [#eco-ppo-vuelta2](../../qa/AnalisisQA.md#eco-ppo-vuelta2).
  1. `git status -sb` (limpio, en el commit de cierre de esta sesión) y `results/eco_tanda_v2/fin.txt`: tiene que decir
     `5 de 5 terminadas`. Si no existe, la tanda sigue o se cayó: mirar
     `results/eco_tanda_v2/eco_s<S>_ppo_techo150_rebrote100.out` y cada `log.txt`. Anotar `tiempos.txt`.
  2. **El control de la tanda:** los primeros 300.000 ticks de la semilla 1 dan, byte a byte, el piloto
     `results/eco_piloto_techo150_rebrote100/`: sus 4 filas de `corrida.csv` (ticks 0 a 300.000) y sus episodios de
     `examen.csv` y de `examen_mas_alta.csv` (4 × 256), contra las filas de esos ticks en
     `results/eco_s1_ppo_techo150_rebrote100/`. El tick 0 de las 5 semillas ya se controló en esta sesión.
  3. **La lectura del criterio y las ventanas:** `python mediciones/analizar_eco.py --aprendiz ppo --tanda
     results/eco_s{s}_ppo_techo150_rebrote100 --base results/eco_s{s}_evolucion_sin_herencia_techo150_rebrote100
     --ventanas`, y lo mismo con `--examen examen_mas_alta.csv` (informado). La tabla por semilla, las ramas y las
     ventanas, en AnalisisQA (#eco-ppo-vuelta2, "Lo que dio").
  4. **Lo que se informa, sin criterio** (la lista de #eco-ppo-vuelta2): cada semilla contra su piso; al lado, la primera
     vuelta por semilla en los 3 últimos (manzanas, giro, árboles, precisión y `examen_hacha`), con sus desvíos entre
     ventanas; la población, las muertes, la energía, los árboles en pie y los cortados, las manzanas en el mapa,
     `examen_balance`, las muertes en el examen y lo que gasta en moverse; la curva de los 31 exámenes. Las tablas, con
     un script descartable sobre los CSV, controlado contra los números ya publicados de la primera vuelta (LEC-016).
  5. **El mapa de su foto** (decisión 26): `.venv/Scripts/python.exe mediciones/diagnostico_eco.py --aprendiz ppo
     --tanda results/eco_s{s}_ppo_techo150_rebrote100 --salida results/eco_diag_ppo_techo150_rebrote100`. El diagnóstico
     examina con `P` (el rebrote de 300), como el examen.
  6. Los SHA-256 de los 15 CSV de PPO y de los 2 del diagnóstico, en AnalisisQA; la propuesta a Fer con lo medido (otra
     vuelta, con qué cambio y su piloto, o el cierre), que queda como decisión 32; el registro de siempre y el commit con
     confirmación.
  - **Trampas:**
    - `results/eco_piloto_techo150_rebrote100/` y `results/eco_s<S>_evolucion_sin_herencia_techo150_rebrote100/` son
      referencias desde ahora, como las de antes (`results/eco_s<S>_ppo_techo150/`,
      `results/eco_s<S>_evolucion_sin_herencia_techo150/`, `results/eco_diag_ppo_techo150/`, `results/eco_s<S>_ppo/` y
      `results/eco_piloto_*/`): no escribir ahí;
    - una foto no guarda ni el techo ni el rebrote: el visor de estas corridas va con `--techo 150 --rebrote 100`;
    - la línea base casi no tala: el rebrote casi no la toca, y sus números quedan como los de la primera vuelta;
    - si la tanda todavía anda, nada pesado hasta que aparezca `fin.txt`.

### Sesión 11 — 2026-12-01 y 2026-12-02 — Fase 4, la lectura de la segunda vuelta y la decisión 32

- **Hecho** (desde `e8d5494`):
  - la tanda de PPO terminó de las 20:37:28 a las 23:34:02 (**2 h 56 min**; de 10.528 a 10.592 s cada corrida),
    `fin.txt` 5 de 5, cada `corrida.csv` con sus 31 filas. La sesión la esperó con una espera en segundo plano que
    también cortaba si ningún `log.txt` se movía en 20 min;
  - el control de la tanda: los primeros 300.000 ticks de la semilla 1 (las 4 filas de `corrida.csv` y los 1.024
    episodios de cada examen) dan, byte a byte, el piloto `results/eco_piloto_techo150_rebrote100/`;
  - los scripts descartables de lo informado (los de la sesión 9, con las carpetas por argumento, y uno que pone dos
    tandas lado a lado), controlados antes sobre la primera vuelta y la sesión 7 contra lo ya publicado (LEC-016);
  - la lectura, en [AnalisisQA](../../qa/AnalisisQA.md#eco-ppo-vuelta2) ("Lo que dio"): el criterio, el piso, la primera
    vuelta y las ventanas al lado, lo informado, la curva, el mapa de su foto
    (`results/eco_diag_ppo_techo150_rebrote100/`) y los SHA-256 de los 15 CSV de PPO y de los 2 del diagnóstico;
  - la propuesta a Fer y la **decisión 32** (2026-12-02): un diagnóstico del giro antes de la tercera vuelta;
  - el BACKLOG y mejoras futuras.
- **Lo que dio** (sorteando, en los 3 últimos exámenes, contra la línea base sin herencia con el mismo techo y rebrote):
  - **talar: "Talar aprendido"**, la primera vez en el spec. Talan de 1,01 a 1,16 árboles por 1.000 ticks (el mínimo,
    1,0) y aciertan del 74 al 82% de los golpes con el hacha. **En el umbral (LEC-042):** según la ventana de 3
    exámenes, la condición 1 se cumple en 2 a 5 semillas (en 4 o 5, en 5 de las 9 ventanas). Contra la primera vuelta,
    la media de las ventanas subió de 2,1 a 5,8 desvíos por semilla. Con el hacha talan de 15,9 a 17,8 árboles por
    episodio, pero la agarran en el 12 al 13% de los episodios, menos que su cerebro al azar en S2, S3 y S5;
  - **comer: "No aprendido: come más sin ir a buscar la comida".** De 9,28 a 10,24 manzanas (la condición 1, firme en
    todas las ventanas), y el giro de 0,470 a 0,493: 0 de 5 en el 0,50, y 7 de 45 ventanas. El rebrote no lo movió (de
    −0,3 a +0,2 desvíos);
  - en la corrida, 150 vivos, de 6 a 19 árboles en pie desde el 300.000 (la primera vuelta, de 1 a 15) y 2,3 veces más
    árboles cortados.
- **Estados:** la fase 4, segunda vuelta: leída; la tercera empieza por el diagnóstico del giro (decisión 32), sin
  código. El DoD "Lo que decide Fer" lleva la decisión 32, sin tildar. ECO-01: v1 no se tocó (`git diff` sin esos
  archivos). ECO-05: el control de la tanda contra el piloto, byte a byte.
- **Desvíos del spec, y por qué:**
  1. Sumado a la lectura, sin criterio: la media de las 9 ventanas de las dos vueltas, una contra otra, medida en desvíos
     de la primera (un script descartable sobre la cuenta de `--ventanas`, que da los desvíos ya publicados). Hacía falta
     para decir si talar se movió más que su desvío (LEC-042).
  2. En Windows, el tamaño y la fecha de un archivo que otro proceso tiene abierto no se actualizan en el listado: los
     `.out` de la tanda decían 626 bytes a las 20:43 cuando tenían el log hasta el 900.000. La fecha de `log.txt`, sí.
- **A medias o bloqueado:** nada.
- **Para verificar en producción:** N/A (no hay producción).
- **Próxima sesión:** la tercera vuelta (fase 4), primer paso: el diagnóstico del giro (decisión 32), sin cambiar la
  simulación.
  1. `git status -sb`: limpio, en el commit de cierre de esta sesión.
  2. **Antes de medir:** leer cómo se cuenta el giro (`src/eco/examen.py`, en `_jugar`: `rayo_mas_cercano`, `lado_rayo` y
     `gi == lado`) y cómo examina el diagnóstico (`mediciones/diagnostico_eco.py`, `examinar_en`). Escribir en
     AnalisisQA las preguntas y qué respuesta apuntaría a qué cambio, como en
     [#eco-diagnostico](../../qa/AnalisisQA.md#eco-diagnostico): en qué rayo y a qué distancia está la manzana cuando no
     gira; si gira cuando no ve otra adelante y cuando sí; si con el hacha o con un árbol a la vista gira menos; y dónde
     subió el giro del cerebro al azar al entrenado.
  3. **El código, en `mediciones/`:** en el examen (el mundo A, los 256 episodios, sorteando con el azar del examen),
     cada tick con una manzana a un costado, con su rayo, su distancia, si ve otra en los 2 rayos del centro, si tiene el
     hacha, si ve un árbol, lo que decidió (`gi`: hacia, nada o al otro lado) y la probabilidad de girar hacia ella (el
     softmax del grupo de girar, sin sortear). Para tres cerebros de cada semilla: `foto_3000000.npz` de
     `results/eco_s{s}_ppo_techo150_rebrote100/` y de `results/eco_s{s}_ppo_techo150/`, y `foto_0.npz` de
     `results/eco_s{s}_ppo_techo150_rebrote100/` (el cerebro al azar, el mismo en las dos vueltas). Escribe en
     `results/eco_diag_giro/`. Con su test.
  4. **El control:** por semilla y por cerebro, la suma de los ticks a un costado y la de los que gira hacia dan las de
     las 256 filas de `examen.csv` del tick de la foto (`costado` y `giro_hacia`), en su carpeta. Si no, no repite el
     examen: se arregla antes de leer.
  5. La lectura en AnalisisQA, con los SHA-256 de sus CSV; la propuesta a Fer con lo medido (el cambio de la tercera
     vuelta y su piloto, o el cierre), que queda como decisión 33; el registro de siempre y el commit con confirmación.
  - **Trampas:**
    - las carpetas de las tandas y los pilotos son referencias, también las de esta (`results/eco_s<S>_ppo_techo150_rebrote100/`,
      `results/eco_diag_ppo_techo150_rebrote100/`, `results/eco_tanda_v2/`): no escribir ahí;
    - una foto no guarda ni el techo ni el rebrote: el examen corre con `ParametrosEco()` (el rebrote de 300), como
      `examinar`;
    - PPO se examina sorteando (decisión 27): para que el control dé, cada decisión sale del azar del examen; la
      probabilidad de girar hacia es aparte;
    - el criterio no cambia (decisión 15): si el diagnóstico muestra que no girar paga, es información para Fer, no un
      criterio nuevo;
    - para ver un test fallar, sacar el cambio con un Edit, no con `git stash` (LEC-043);
    - para ver cómo va una corrida, leer su `log.txt`: el listado de Windows no actualiza el tamaño de un `.out` abierto.

### Sesión 12 — 2026-12-02 y 2026-12-03 — Fase 4, tercera vuelta: el diagnóstico del giro y la decisión 33

- **Hecho** (desde `222d6e0`):
  - las preguntas, escritas en [AnalisisQA](../../qa/AnalisisQA.md#eco-giro) antes de medir, con lo que apunta cada
    respuesta: si es la política o el sorteo; dónde está la manzana cuando no gira (ángulo, distancia, al paso); otra
    manzana adelante; el hacha o un árbol más cerca; dónde subió; y frente al recolector;
  - `mediciones/diagnostico_giro.py`: el examen de PPO (el mundo A, sorteando con el azar del examen) con una copia de
    `examen._jugar` que anota cada tick con una manzana a un costado; deja `ticks.csv` y `resumen.csv` en
    `results/eco_diag_giro/`. Sus tests, en `tests/test_eco_diagnostico_giro.py` (3): la copia da lo mismo que
    `examinar_cerebros`, el control falla con una decisión o un costado cambiados, la fila de un tick y el resumen. La
    suite: 369, en 3 min 3 s;
  - el diagnóstico, con 15 cerebros (el cerebro al azar del tick 0 y los del 3.000.000 de las dos vueltas, en las 5
    semillas), 1 s cada uno. El control pasa en los 15 (por episodio, las filas dan `costado` y `giro_hacia`, y las
    medidas, las 256 filas de `examen.csv` del tick de la foto, columna por columna); la repetición, byte a byte;
  - la lectura, con dos cruces descartables sobre `ticks.csv` y una cuenta sobre las fotos del 3.000.000 (sin
    criterio), en AnalisisQA ("Lo que dio" y "El diagnóstico"), con los SHA-256;
  - la propuesta a Fer y la **decisión 33** (2026-12-03): medir en la corrida por qué está pegado a los árboles;
  - LEC-044, con su regla en OPERACIONES § Medir; el BACKLOG y mejoras futuras.
- **Lo que dio** (el examen del 3.000.000, las 5 semillas juntas):
  - **no es el sorteo:** "hacia" es la salida más alta en el 0,450 de los ticks, y gira hacia la manzana en el 0,444;
  - **sin el hacha y lejos de los árboles gira ~0,60 a cualquier distancia, en las 5 semillas;** pegado a un árbol (el
    tronco a menos de 30 px), hacia la manzana lejana gira como el cerebro al azar (0,323 contra 0,329). Pasa así 2 de
    cada 3 ticks con una manzana a un costado (66%; la primera vuelta, 52%; el azar, 30%);
  - no lo explican la manzana al paso (ahí gira más, 0,572), otra adelante (0,440 contra 0,445), el hacha (con ella gira
    0,498) ni chocar (0,461);
  - en la corrida, sin el hacha están junto a un árbol de 1,7 a 2,5 veces lo que daría el azar (una foto por semilla).
- **Estados:** la fase 4, tercera vuelta: el diagnóstico del giro, hecho; sigue la medición en la corrida (decisión
  33), sin cambiar la simulación. El DoD "Lo que decide Fer" lleva la decisión 33, sin tildar. ECO-01: v1 no se tocó
  (`git diff` sin esos archivos).
- **Desvíos del spec, y por qué:**
  1. Sumado al plan: cada fila anota también si chocó, lo que decidiría con la salida más alta y lo que haría el
     recolector. La decisión 32 pide comparar con el recolector, y su regla depende de chocar.
  2. Sumado a la lectura, sin criterio: el cruce del árbol con la distancia (sin él, la pregunta 4 no se podía leer,
     LEC-044) y la cuenta de la corrida sobre las fotos.
  3. El control contra `examen.csv` compara todas las columnas, no solo `costado` y `giro_hacia`: reusa
     `control_examen` de `diagnostico_eco.py`.
- **A medias o bloqueado:** nada.
- **Para verificar en producción:** N/A (no hay producción).
- **Próxima sesión:** la tercera vuelta (fase 4), segundo paso: medir en la corrida por qué PPO está pegado a los
  árboles (decisión 33), sin cambiar la simulación.
  1. `git status -sb`: limpio, en el commit de cierre de esta sesión.
  2. **Antes de medir:** leer la pregunta a de `mediciones/diagnostico_eco.py` (`Medidor`, `paso_medido`,
     `_actuar_y_mundo_medido` y `diagnostico_a`) y la rama de PPO de `Mundo.paso` (`src/eco/mundo.py`: sin
     `decisiones`, el mundo de una foto de PPO sortea con `self._u` y `_decidir_todos_sorteando`). Escribir en
     AnalisisQA, en una sección nueva (`#eco-pegados`), las preguntas y qué respuesta apunta a qué cambio, como en
     [#eco-giro](../../qa/AnalisisQA.md#eco-giro):
     - pregunta 1, de qué viven en la corrida: las manzanas por 1.000 ticks y su origen (solas, de un árbol propio, de
       uno ajeno, dudosas, de la foto), con el hacha y sin ella;
     - pregunta 2, pegados a un árbol sin el hacha (el centro a menos de 43 px del de un árbol en pie, como la cuenta
       de las fotos de esta sesión): qué parte de sus ticks, cuánto comen ahí y de qué origen, contra lo que comen
       lejos de los árboles; si avanzan y si golpean.
     Qué diría: si sin el hacha, pegados, comen más que lejos y sobre todo de árboles ajenos, esperar junto al árbol
     paga en la corrida, y el cambio de la tercera vuelta es una regla de la corrida que lo saque (con un flag, el
     examen igual); si pegados no comen más que lejos, no es esperar, y apunta a la red (el tronco cercano tapa la
     manzana lejana).
  3. **El código, en `mediciones/diagnostico_eco.py`:** que la pregunta a ande con PPO: `paso_medido` decide como
     `Mundo.paso` con una foto de PPO (sorteando con `mundo._u(3 * p.techo)` y `_decidir_todos_sorteando`), y con
     `--aprendiz ppo` corre también a (hoy, solo b). Las cuentas de la pregunta 2 (pegado sin el hacha: los ticks, las
     manzanas por origen, los ticks que avanza y los golpes), en el `Medidor`. Los parámetros de la corrida, con flags
     (`--techo` y `--rebrote`): la foto no los guarda. Con sus tests: el tick medido con PPO es el de `Mundo.paso`, y
     sus cuentas cierran.
  4. **Las fotos y los controles:** las 5 `foto_3000000.npz` de `results/eco_s{s}_ppo_techo150_rebrote100/`, con
     `--techo 150 --rebrote 100`, en `results/eco_diag_ppo_corrida/`; al lado, las de `results/eco_s{s}_ppo_techo150/`,
     con `--techo 150` (el rebrote de 300), en `results/eco_diag_ppo_corrida_v1/`. El control de a, el de siempre: los
     20.000 ticks medidos dan el mismo mundo que `Mundo.paso` desde la misma foto y la misma semilla, arreglo por
     arreglo, y con otra semilla, distinto; la suma por agente da las cuentas del `Mundo`.
  5. La lectura en AnalisisQA, con sus SHA-256; la propuesta a Fer con lo medido (el cambio de la tercera vuelta y su
     piloto, o el cierre), que queda como decisión 34; el registro de siempre y el commit con confirmación.
  - **Trampas:**
    - una foto no guarda ni el techo ni el rebrote: la corrida desde una foto de la segunda vuelta va con `techo=150` y
      `rebrote=100`, y sin ellos es otro mundo (LEC-041);
    - PPO, congelado: sin `PPO.decidir`, que aprende; sortea con el azar del mundo, como el visor (decisión 27);
    - `Mundo.desde_foto` deja `man_suelta` en False: las manzanas de la foto cuentan como "de la foto" (el `Medidor` ya
      lo hace);
    - las carpetas de las tandas, de los pilotos y de los diagnósticos son referencias, también `results/eco_diag_giro/`:
      no escribir ahí;
    - el "pegado" del examen se midió por los rayos (un árbol a 9-29 px); en la corrida va por los centros (a menos de
      43 px): no es la misma medida, y la lectura lo dice;
    - para ver un test fallar, sacar el cambio con un Edit, no con `git stash` (LEC-043).
