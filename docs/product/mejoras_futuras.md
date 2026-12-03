# Mejoras futuras — Ecosistema Evolutivo IA

Ideas que todavía no son trabajo decidido: sin priorizar y sin spec. Cuando una se decide, pasa al
[BACKLOG](BACKLOG.md) como ítem (y de ahí a un spec), y acá se marca con la fecha y el link.
También viene acá lo que aparece fuera de alcance mientras se ejecuta un spec, con de dónde salió.

Convención: `- [ ]` abierta · `- [x]` pasó al BACKLOG o se descartó (con fecha y por qué).

---

## Ideas de Fer — 2026-11-14

- [ ] **Assets:** revisar la carpeta `C:\Users\usuario\eclipse-workspace\2DGame\res` (fuera del repo): hay de todo para usar.
- [ ] **Enemigos.**
- [ ] **Más objetos.**
- [ ] **Transición de mapa, historia, storytelling.**
- [x] 2026-11-15 — pasó al [BACKLOG](BACKLOG.md), ítem 6. **Mecánicas nuevas para que aprendan otras cosas.** Se cruza con el modo autónomo (BACKLOG ítem 3): mirarla al escribir ese spec. *Mirada el 2026-11-14:* el spec [MODO_GUIADO_Y_AUTONOMO](../specs/active/MODO_GUIADO_Y_AUTONOMO.md) suma golpear y el puzzle por agente, pero ninguna mecánica nueva; esta idea sigue abierta para después.

## Para ver aprender y para jugar — 2026-11-15

Charladas con Fer al cerrar el spec de los modos. Fer prefiere mirar cómo aprenden antes que jugarlo: lo de jugar (el sandbox) va para más adelante.

- [ ] **Ver qué piensa un agente:** clic en un agente y se ven sus 11 sensores y sus 5 salidas como barras en vivo, con la flecha de la brújula.
- [ ] **Colores por linaje:** cada familia de un color, para ver cómo un linaje exitoso toma la población. Pide que el genético guarde de qué padres viene cada agente.
- [ ] **La estela del mejor:** al arrancar cada generación, el recorrido del mejor de la anterior, tenue.
- [ ] **Sandbox (más adelante):** cambiar parámetros en vivo desde la ventana, guardar el mejor cerebro y volver a verlo, guiado y autónomo lado a lado.
- [ ] **Publicar:** repo público con un GIF y la historia del experimento; después, quizás itch.io (PyInstaller o pygbag). Antes, revisar la licencia de los sprites de `assets/sprites/` (no hay archivo de licencia).

## Fuera de alcance del spec Modo guiado y modo autónomo — 2026-11-14

Decidido con Fer al escribir el [spec](../specs/active/MODO_GUIADO_Y_AUTONOMO.md): primero la versión simple, y estas cuando haya una medición con qué compararlas.

- [ ] **Un par de sensores (dirección y distancia) por objeto del puzzle,** más el inventario, en lugar de la brújula al próximo paso. La red tendría que aprender el orden del puzzle; es mucho más difícil.
- [ ] **Visión por rayos:** N rayos con la distancia y el tipo de lo que tocan.
- [ ] **Sensor de obstáculos con dirección:** hoy el sensor 4 da la distancia al obstáculo más cercano, sin dirección (DIAG-02).
- [ ] **Brújula al hacha y a los árboles:** en el spec quedan sin brújula.
- [ ] **Que comer cueste** (energía o quedarse quieto): hoy una red que siempre come no pierde nada, así que "aprender a comer" es aprender a llegar a la manzana.
- [ ] **Los umbrales de la guía a `config.py`** (30, 65 y 40%): en el spec quedan en el código, comentados como guía.

## Aparecido al ejecutar el spec Modo guiado y modo autónomo

- [ ] **Colisión centrada con el estanque y el perímetro (DIAG-30):** al moverse, el agente mira una caja que va de su posición hacia abajo y a la derecha, y puede meterse medio cuerpo en el estanque. Apareció el 2026-11-14 en el bloque A, al verificar la ubicación de agentes (que ya usa una caja centrada). Cambiarlo cambia la simulación: va con una medición.
- [ ] **Código sin uso en `obstacles.py`:** la clase `Axe` (el hacha es un dict de `world.py`) y, desde el bloque B (2026-11-15), `Key.collect` y `Key.collected`: las llaves quedan en el mapa y nadie las recoge. El dibujo todavía mira `collected`. Sacarlo no cambia la simulación.
- [ ] **Parámetros de `config.py` que no mandan:** `STATS_UPDATE_FREQUENCY` y `PARTICLE_UPDATE_FREQUENCY` no los lee nadie; `PERIMETER_MARGIN` y `BASE_SPRITE_SIZE` solo los usan métodos que `print_config()` imprime al arrancar. Apareció el 2026-11-15 en el QA de cierre. `TREE_HITS_TO_CUT` salió de la lista el 2026-11-26: el árbol lo lee, puesto en 3, con el mismo CSV byte a byte (spec [El hacha y los árboles](../specs/done/HACHA_Y_ARBOLES.md), decisión 7; [AnalisisQA](../qa/AnalisisQA.md#hacha-referencia)). Los otros cuatro son del dibujo o de la consola: sacarlos o conectarlos no toca la simulación. De paso: los comentarios de `config.py:111` y de `_generate_fortresses` (`world.py`) dicen que la fortaleza chica es de 4x5, y los muros la arman de 5x5.
- [ ] **Sueltos del QA de cierre** (2026-11-15, detalle en [AnalisisQA](../qa/AnalisisQA.md#qa-modo-guiado-y-autonomo)): el popup decía cuántos agentes de la generación abrieron el cofre, pero no la primera generación de la corrida (la decisión 11 la pide): resuelto el 2026-11-15, el popup salió y el boletín final la dice (spec *Pantallas para ver aprender*); `_try_hit_door` comparte con el corte el cooldown de 120 ticks del agente, así que después de cortar un árbol o de abrir una puerta no puede golpear la siguiente por 120 ticks (ya era así antes del spec; cambiarlo cambia la simulación; en la [medición de la puerta](../qa/AnalisisQA.md#medicion-puerta-madera), con el currículo, después de cortar no frenó ningún golpe, y el de los primeros 120 ticks de cada generación solo demora a los que nacen cerca); el README dice que la mutación es del 30% y el genético la sube a 50% cuando la diversidad baja de 0,15.

## Fuera de alcance del spec Que el puzzle se pueda aprender — 2026-11-15

Aparecido al escribir el [spec](../specs/done/PUZZLE_APRENDIBLE.md) con Fer, con la medición de su § Problema.

- [ ] **Más presión selectiva en el genético:** el meeting pool elige al azar dentro del 60% de arriba, más una élite, así que un término del fitness solo pesa si cambia quién queda adentro de ese 60%. Cambiarlo cambia todo lo aprendido hasta ahora: va con una medición propia.
- [x] 2026-11-16 — **Una medida de "usa la brújula":** el coseno entre el rumbo y la brújula da negativo también con cerebros al azar (−0,09 a −0,19), probablemente porque el que camina derecho pasa cerca y se aleja. Una alternativa: si gira hacia el lado que marca la brújula más seguido que al azar. **Resuelto con un punto de control** en la [medición de la puerta](../qa/AnalisisQA.md#medicion-puerta-madera): el camino hecho hacia el objetivo de la brújula contra el camino hecho hacia un punto al que no apunta (la llave roja, con la etapa 1). Si la evolución los sube igual, caminan más; si sube solo el del objetivo, la usan.
- [ ] **Medir las dos ayudas en el modo guiado:** valen para los dos modos, pero el spec mide solo el autónomo.
- [ ] **Variantes descartadas, por si el resultado las vuelve a poner en juego:** un currículo que avanza cuando se aprende (la línea base no lo destraba nunca, y al final cada una corre en otro mundo); la llave roja sorteada cerca de la puerta (enseñaría "ir arriba a la izquierda" en lugar de seguir la brújula); una recompensa basada en potencial, por dónde termina el agente (castiga a los que caminan: −0,15 medido).

## Aparecido al ejecutar el spec Que el puzzle se pueda aprender — 2026-11-15

- [x] 2026-11-16 — **Dónde se traba la puerta de madera:** con la llave dada a los 60 agentes durante 15 generaciones, la evolución la abre lo mismo que el azar (8 veces contra 9 en el [experimento B](../qa/AnalisisQA.md#experimento-puzzle-b); 6 contra 9 en el C, con la recompensa por acercarse). Medir en el currículo, con evolución y sin ella, cuántos llegan a menos de 25 px del centro de la puerta, cuántos golpean ahí y cuántos golpes cuentan, sin consumir azar (como la medición del § Problema del spec). Es lo que diría si el paso siguiente es el camino, golpear o la selección. **Resultado:** el camino, por dos órdenes de magnitud (el 99,4% nunca llega a menos de 25 px, y los que llegan nacieron cerca); no usan la brújula (con evolución, el camino hacia la puerta sube lo mismo que hacia un punto de control); y aunque la usaran, chocar no desliza y un seguidor de brújula perfecto llega solo en el 12% de los arranques (50% deslizando). Golpear pierde ~la mitad de los que llegan y el segundo golpe ~un tercio; la selección sí elige a los que abren ([medición](../qa/AnalisisQA.md#medicion-puerta-madera)).
- [x] 2026-11-16 — **Que chocar deslice** (sugerido por la [medición de la puerta](../qa/AnalisisQA.md#medicion-puerta-madera), 2026-11-16): hoy, si el paso choca, el agente no se mueve, y queda trabado contra lo primero que encuentra en línea recta. Deslizando (moverse por el eje libre), un seguidor de brújula perfecto llega a la puerta en el 50% de los arranques, contra 12% hoy, y entra a la franja de la puerta por la pared sur. Cambia la simulación en los dos modos (también comer y caminar): con un switch, y medido como las ayudas (el B con y sin deslizar: la puerta, y el camino hacia la puerta contra el punto de control). Se cruza con DIAG-30 (la caja descentrada contra el estanque y el perímetro). **Hecho:** switch `DESLIZAR` (`--deslizar`), apagado por defecto; con las mismas colisiones de `act()`, DIAG-30 incluido; apagado, el CSV es el de antes byte a byte. **Resultado:** abre el camino para todos (con la llave dada, llegan a la puerta 3 veces más con evolución y 2,4 sin ella; comen más y agarran más la llave, 5 de 5 semillas), y la evolución abre la puerta más que el azar en las 15 generaciones del currículo (17 contra 10, 4 de 5 semillas), pero no lo aprende: no crece con las generaciones y el criterio del ítem 5 da 0 de 5. Siguen sin usar la brújula: el camino hacia la puerta y hacia el punto de control suben lo mismo ([medición y experimento](../qa/AnalisisQA.md#deslizar-al-chocar)).
- [x] 2026-11-16 — **Los tests de humo lanzan 12 corridas a la vez, y a veces una se cae:** pasó 2 veces en unas 12 corridas del humo del 2026-11-15. La primera, importando scipy, antes de simular, con la memoria virtual de la máquina al 72%; de la segunda no quedó el mensaje. Repetido, pasa. Si vuelve, guardar el log (`--basetemp`) y, según el error, limitar las corridas simultáneas del fixture u `OPENBLAS_NUM_THREADS=1` (controlando que el CSV no cambie). **Volvió el 2026-11-16, con el mensaje:** en la medición de la puerta, con 15 corridas a la vez (fuera del humo), una se cayó importando scipy con "DLL load failed while importing _lsoda: El archivo de paginación es demasiado pequeño para completar la operación". Es memoria virtual de Windows; con 10 a la vez no pasó (LEC-017). **Y otra vez el 2026-11-16, en el humo,** al terminar el experimento de deslizar: 2 de las 12 corridas se cayeron importando scipy con el mismo mensaje (`cython_blas` y `_matfuncs_expm`), y fallaron 10 tests; repetido, 15 de 15. Los logs quedaron en la carpeta temporal de pytest (`pytest-60/humo0`, fuera del repo). Tres veces en dos días: limitar las corridas simultáneas del fixture ya vale la pena. **Una cuarta, el 2026-11-16** en la sesión de la [brújula](../qa/AnalisisQA.md#brujula-c-deslizando), justo después de una tanda de 10 mediciones: fallaron 12 tests del humo y no quedó el mensaje (sin `--basetemp`); el humo solo, 15 de 15, y la suite repetida con `--basetemp`, 167 de 167. **Una quinta, el 2026-11-16** con las [fortalezas móviles](../qa/AnalisisQA.md#fortalezas-moviles), en la suite completa y sin otra corrida a la vez: 4 de las 12 se cayeron importando scipy con el mismo mensaje (`_matfuncs_expm`, `_decomp_update`, `_zpropack`, `cython_blas`; logs en `pytest-70/humo0`), y fallaron 12 tests; el humo solo, 15 de 15, y la suite repetida, 190 de 190. **Una sexta y una séptima, el 2026-11-16,** seguidas, en el gate del commit del [ruido del fitness](../qa/AnalisisQA.md#ruido-fitness), sin otra corrida a la vez y con unos 10 GB de memoria virtual libres: una corrida cada vez se cayó importando scipy con el mismo mensaje (`_decomp_lu_cython`; logs en `pytest-74/humo0` y `pytest-76/humo0`), y fallaron 10 y 11 tests; el humo solo, 15 de 15, y el tercer intento pasó. **Hecho el mismo día, pedido por Fer:** el fixture de `tests/test_humo.py` lanza las corridas de a 6 (`SIMULTANEAS`). Control: los 12 CSV del humo son los de antes byte a byte (12 de 12 SHA-256 iguales), el máximo de corridas a la vez (contado con la creación y la última escritura de cada log) baja de 12 a 6, el humo tarda 38 s en lugar de 32, y la suite completa, tres veces seguidas, 190 de 190 cada una (antes del cambio, en la misma sesión, falló 2 de 3).

## Aparecido al medir deslizar — 2026-11-16

Con la [medición y el experimento](../qa/AnalisisQA.md#deslizar-al-chocar) de deslizar.

- [x] 2026-11-16 — **Deslizar prendido por defecto** (decisión de Fer): mejora comer, la llave y llegar a la puerta, con evolución y sin ella, y la evolución sigue sumando encima (5 de 5 en fitness, manzanas y llave). Prenderlo cambia todas las corridas: los experimentos anteriores dejan de ser la línea base de los nuevos, y las corridas tardan ~1,5 veces. **Decidido por Fer: queda apagado por defecto;** se prende con `--deslizar`.
- [ ] **Que la brújula se aprenda:** deslizando, un seguidor de brújula perfecto llega a la puerta en el 50% de los arranques y los agentes en el 1,7%; la evolución sube igual el camino hacia la puerta y hacia un punto de control. Es el cuello que queda para la puerta de madera. Candidatos ya anotados: más presión selectiva y el sensor de obstáculos con dirección. **Medido el 2026-11-16** con la recompensa por acercarse y deslizando ([experimento y medición](../qa/AnalisisQA.md#brujula-c-deslizando)): no la aprenden. La red gira hacia donde marca la brújula el 3% de lo que gira un seguidor, y hacia la comida lo mismo; hay agentes que giran hacia la brújula y se acercan más a la puerta, pero la selección no los elige, porque acercarse a la puerta paga lo mismo que acercarse a cualquier lado (el fitness lo mueven la comida, el anti-círculo y la exploración; el término de acercarse pesa 0,7 en un desvío de 15). Ni más presión selectiva (el gradiente es ~0) ni un sensor de obstáculos (el cuello no es esquivar) atacan eso. Lo que sigue es el laboratorio de abajo. **Laboratorio, 2026-11-16:** faltan las dos cosas. Con el fitness de hoy no sube en 30 generaciones; con solo acercarse pagando sube, pero lento (al 13% de un seguidor en las gens 26-30), y el freno es el cruce ([laboratorio](../qa/AnalisisQA.md#laboratorio-brujula)). Lo que sigue, en la sección de abajo. **Con menos cruce (2026-11-16), en el laboratorio se aprende:** con `CROSSOVER_RATE` 0,2, la red gira hacia la brújula el 43% de lo que gira un seguidor, en las 5 semillas ([medición](../qa/AnalisisQA.md#laboratorio-menos-cruce)). Falta en el juego, con su fitness. **En el juego, menos cruce solo no alcanza** (2026-11-16): la selección no ve la brújula; lo que sigue es el rebalance con cruce 0,2 ([medición](../qa/AnalisisQA.md#menos-cruce-juego)). **El rebalance, tampoco** (2026-11-16): con acercarse 40 la selección empieza a verla y la sensibilidad sube a 1,6 veces el control, sin llegar y comiendo 12% menos; sin exploración ni anti-círculo, no la ve ([medición](../qa/AnalisisQA.md#rebalance-fitness)). Lo que sigue, acercarse 40 sin lo que paga caminar (abajo). **Con acercarse 40 sin caminar (2026-11-16), lo más cerca fuera del laboratorio,** sin llegar (2 de 5) y sin perder comida; donde se aprende la brújula, se abre la puerta (en las cuatro condiciones con cruce 0,2, la semilla que más gira hacia ella es la que más la abre) ([medición](../qa/AnalisisQA.md#acercarse-sin-caminar)).
- [x] 2026-11-16 — **Laboratorio de la brújula** (sugerido el 2026-11-16 por la [medición de la brújula](../qa/AnalisisQA.md#brujula-c-deslizando)): el C deslizando (`--curriculo --acercarse --deslizar`) con solo acercarse pagando: comida, exploración, anti-círculo y supervivencia en 0, desde un script de `mediciones/` que fija esos pesos de `config.py` antes de llamar a `main.main()`, sin tocar `src/`. Separa las dos causas posibles: si la sensibilidad a la brújula (la de `medir_puerta.py`) sube clara sobre la línea base, el aprendiz puede y falta rebalancear el fitness; si ni así sube, falta algo en el aprendiz (mutación de 0,1 por peso, 60 agentes, 15 a 30 generaciones, o cómo entra la brújula a la red: un ángulo en [−1, 1] entre 11 entradas con la misma escala de pesos). Criterio a fijar antes, con tamaño mínimo además del K de N (LEC-018): por ejemplo, sensibilidad promedio a la brújula ≥ 0,02 rad/tick (1/7 de un seguidor) en las gens 11-15 y mayor que la línea base en 4 de 5 semillas. **Hecho** (`medir_puerta.py ... laboratorio`, con el currículo hasta la 30 y un control que cambia solo el currículo). **Resultado:** el criterio no se cumple (2 de 5; secundario 3 de 5), pero la sensibilidad sube en las 5 semillas, a +0,019 en las gens 26-30 y +0,028 en la 30, y sigue subiendo. Con el fitness de hoy y las mismas 30 generaciones, no sube (+0,002): **el fitness es el primer bloqueo** (la selección no ve la brújula: +0,02 contra +0,25 en el laboratorio). **El aprendiz puede, pero lento:** el cruce uniforme, en el 95% de los hijos, pasa al hijo 0,2 a 0,45 de la sensibilidad de los padres, contra ~0,7 de una copia ([laboratorio](../qa/AnalisisQA.md#laboratorio-brujula)).
- [ ] **El anti-círculo juega en contra de doblar:** premia la rectitud y el giro suave de los últimos 240 movimientos (hasta 13,5 y 2,7 de los 23,4 del término), así que doblar hacia cualquier objetivo, la brújula o la comida, baja ese término (con evolución, girar más y anti-círculo: −0,33). Si el laboratorio dice que falta rebalancear el fitness, es el primer candidato, junto con el peso de acercarse. **Visto en el laboratorio (2026-11-16):** con el fitness de hoy y 30 generaciones, en las 26-30 el que más gira tiene menos anti-círculo (−0,64) y giran menos que al principio (42% de los ticks contra 49%); sin el término, giran más (68%). Va en el rebalance de abajo. **En el rebalance (2026-11-16):** sin el anti-círculo (y sin la exploración) giran el 73% de los ticks, con el doble de giro medio, pero no hacia la brújula: sacarlo no alcanza si lo que queda del fitness no es acercarse ([medición](../qa/AnalisisQA.md#rebalance-fitness)).

## Aparecido en el laboratorio de la brújula — 2026-11-16

Con el [laboratorio](../qa/AnalisisQA.md#laboratorio-brujula). El orden sugerido es el de la lista: primero el freno del aprendiz, después el fitness.

- [x] 2026-11-16 — **El laboratorio con menos cruce:** el mismo laboratorio con `CROSSOVER_RATE` 0,5 o 0,2 (más hijos por copia y mutación), fijado desde `medir_puerta.py` como los pesos, sin tocar `src/`. Una copia hereda ~0,7 de la sensibilidad y un cruce 0,2 a 0,45: si sube más rápido que el laboratorio, el freno es el cruce. Otra tanda de 15 min. En el mismo lugar: la señal llega por pocos (en las gens 1-5 cobra algo el 43% de los agentes y el resto empata en 0 y entra al pool por orden de lista). **Hecho** (`cruce=X`, los dos niveles). **Resultado: el cruce era el freno.** Con 0,2, la sensibilidad en las gens 26-30 es 3,3 veces la del laboratorio (+0,062, el 43% de un seguidor), mayor en 5 de 5 semillas, y pasa el criterio del laboratorio en las 5; con 0,5, en el medio. La herencia de todos los hijos sube de 0,26 a 0,70. El cuello de la puerta pasa a ser golpear: con 0,2 llegan 20 veces más que sin evolución, pero golpean ahí 1 de cada 9 ([medición](../qa/AnalisisQA.md#laboratorio-menos-cruce)).
- [ ] **El laboratorio más largo:** 60 generaciones. Al final de las 30 la sensibilidad sigue subiendo (+0,028 en la 30); si pasa el criterio, el aprendiz llega, lento. ~1 h. **Ya no hace falta** (2026-11-16): con menos cruce, el aprendiz llega en 30 generaciones.
- [x] 2026-11-16 — **Menos cruce en el juego, con el fitness de siempre:** el C30 (C deslizando, currículo hasta la 30) con `cruce=0.2`, contra el C30. Una sola cosa cambiada (LEC-019): si la sensibilidad no sube, el fitness sigue siendo el bloqueo y hace falta el rebalance de abajo. 15 min, solo con evolución. **Resultado: no alcanza.** Aprende, 1 de 5; sube algo, 3 de 5 con promedio 0,0090 (pedía 4 de 5 y 0,0093). La herencia sube (de 0,27 a 0,62) pero la selección no ve la brújula (±0,03), y la sensibilidad se mueve para los dos lados (dos semillas en −0,012). El fitness es el bloqueo; hacen falta las dos cosas ([medición](../qa/AnalisisQA.md#menos-cruce-juego)).
- [ ] **`CROSSOVER_RATE` por defecto:** hoy 0,95, y el cruce uniforme peso a peso es lo que frena aprender la brújula. Bajarlo en `config.py` cambia todas las corridas y deja atrás las de referencia, como deslizar: lo decide Fer, con una medición en el juego (comer, caminar, la llave, la puerta) con y sin evolución. **Primer dato (2026-11-16),** con el currículo hasta la 30: con 0,2, el mismo fitness (+1,5, 4 de 5) y las mismas manzanas, camina un 12% menos; no mide la llave ([medición](../qa/AnalisisQA.md#menos-cruce-juego)).
- [x] 2026-11-21 — **Golpear en la puerta, el cuello nuevo:** con menos cruce, los que llegan a la puerta se quedan (116 ticks de mediana) pero golpean ahí 104 de 910; la evolución bajó el golpe a 15% de los ticks (35% sin evolución), porque cuesta energía en todo el recorrido y paga solo al lado de la puerta. Medir antes de cambiar nada: si la red condiciona el golpe a la distancia al paso (sensor 11), con una sensibilidad como la de la brújula, y cuánto cuesta golpear contra lo que paga ([medición](../qa/AnalisisQA.md#laboratorio-menos-cruce)). **Visto en el rebalance (2026-11-16):** sin exploración ni anti-círculo, de los que llegan golpean ahí más de la mitad (89 de 162, contra 42 de 162 del control) y la abren casi el triple; una posibilidad, sin medir, es que dar vueltas al lado de la puerta ya no cueste ([medición](../qa/AnalisisQA.md#rebalance-fitness)). **Visto [sin la llave dada](../qa/AnalisisQA.md#sin-la-llave-dada) (2026-11-20):** es el cuello del autónomo sin ayuda. Con las mismas 30 primeras generaciones, la larga (la llave dada) aprende a golpear (de los que llegan a la puerta golpea ahí el 41% en las gens 26-30 y el 82% en las 146-150) y la corrida sin la llave no (baja al 18-23%), aunque al final llegan casi tantos (18,4 contra 20,8 por generación) y con el mismo tiempo por delante. Es un contraste limpio para medir si la red condiciona el golpe al sensor 11, en las dos. **Medido el 2026-11-21** con ese contraste (`sens-golpe` en `medir_puerta.py`, `mediciones/analizar_golpe.py`): la salida `hit` antes del tanh, con el sensor 11 en pegado y en lejos. **Resultado: son las dos cosas.** Pegada a la puerta, la red de la larga está 2,0 más arriba en z que la de sin la llave, en las 5 semillas: el 57%, porque golpea más en general (sin la llave, el golpe lejos de la puerta cae desde el corte, de −0,08 a −1,22; en la larga, no), y el 43%, porque condiciona el golpe a la distancia (la larga lo aprende tarde, en las últimas 30 generaciones; sin la llave, no). La red no separa las etapas: sin la llave, el golpe baja junto hacia la llave y hacia la puerta. Lo que queda, cuánto cuesta golpear contra lo que paga, va [abajo](#aparecido-al-medir-el-golpe--2026-11-21) ([medición](../qa/AnalisisQA.md#sens-golpe)).
- [x] 2026-11-16 — **Rebalancear el fitness para la brújula, medido** (el paso siguiente desde el 2026-11-16: menos cruce solo no alcanza en el juego): el C deslizando con el currículo hasta la 30, con el cambio del aprendiz que salga de los dos de arriba (desde el 2026-11-16: cruce 0,2), contra el control del laboratorio (desde el 2026-11-16: el C30 con cruce 0,2, para cambiar una sola cosa). `medir_puerta.py` necesita un argumento más para fijar esos pesos, como `cruce=X`. Dos niveles: acercarse 40 y anti-círculo 9, o exploración y anti-círculo en 0 con la comida como está. El chico probablemente no alcance (con acercarse a 100, la reconstrucción da +0,075 de correlación con el fitness, menos que el laboratorio). Criterio a fijar antes, con tamaño mínimo y sin perder manzanas. **Hecho** (`pesos=NOMBRE:VALOR,...` en `medir_puerta.py`). **Resultado: ninguno de los dos pasa** (sensibilidad ≥ 0,02, más que la línea base y más que el control, en 1 de 5 cada uno). El chico va en la dirección y paga con comida: la selección ve la brújula (+0,14 en las gens 16-30, la mitad del laboratorio), la sensibilidad llega a 1,6 veces el control y se estanca, y come 12% menos. El grande deja el fitness en manos de la comida: la selección no ve la brújula, y no pierde manzanas; abre la puerta más que el control sin girar hacia ella ([medición](../qa/AnalisisQA.md#rebalance-fitness)).
- [x] 2026-11-16 — **Acercarse 40 sin lo que paga caminar** (sugerido el 2026-11-16 por el [rebalance](../qa/AnalisisQA.md#rebalance-fitness)): `pesos=FITNESS_ACERCARSE:40,FITNESS_EXPLORATION:0,FITNESS_ANTI_CIRCLE:0`, con cruce 0,2, contra el grande (cambia solo acercarse, LEC-019). La selección ve la brújula en proporción a cuánto pesa acercarse contra lo demás (laboratorio +0,27, chico +0,14, grande y control ~0); así quedarían la comida y acercarse, con el mismo peso. Con el mismo criterio del rebalance. Si aprende la brújula comiendo menos, cuánta comida vale la puerta lo decide Fer; si sube el camino a la puerta sin la sensibilidad, van antes las fortalezas que se mueven (abajo). ~15 min, solo con evolución. **Resultado: no pasa** (2 de 5), pero es lo más cerca fuera del laboratorio: más brújula que el grande en 4 de 5, promedio +0,017, más que la comida y sin perder manzanas (102%). La selección no la ve más que en el chico (+0,11): con la comida y acercarse parejos, se reparte. El camino a la puerta sube también sin la sensibilidad (la ruta, en una semilla) ([medición](../qa/AnalisisQA.md#acercarse-sin-caminar)).
- [ ] **Acercarse más pesado que la comida** (sugerido el 2026-11-16 por [acercarse 40 sin caminar](../qa/AnalisisQA.md#acercarse-sin-caminar), la alternativa sin código a las fortalezas que se mueven): `pesos=FITNESS_ACERCARSE:80,FITNESS_EXPLORATION:0,FITNESS_ANTI_CIRCLE:0`, con cruce 0,2, contra acercarse 40 sin caminar. Con la comida y acercarse parejos la selección ve la brújula a la mitad que en el laboratorio; con acercarse por encima debería verla más, y el chico dice que el costo puede ser comida. Mismo criterio. ~15 min. **Con las fortalezas móviles (2026-11-16):** es el paso siguiente sugerido, contra la tanda de las móviles: sin la ruta, lo que suba acercarse solo se cobra con la brújula ([medición](../qa/AnalisisQA.md#fortalezas-moviles)). **Con el ruido medido (2026-11-16), ya no:** acercarse es el término que más ruido mete, y se repite entre episodios tan poco como la comida (0,09); pesarlo el doble no hace que la selección lo vea mejor ([medición](../qa/AnalisisQA.md#ruido-fitness)).
- [x] 2026-11-16 — **Las fortalezas no se mueven** (corregido el 2026-11-16: son más fijas de lo que decía este ítem, no solo en la corrida: `_generate_fortresses` las pone en las mismas esquinas en todas las semillas, la chica en (50, 50) y la grande en (718, 558), y `reset_food` las guarda; la puerta de madera estuvo en (90, 130) en todas las corridas medidas). **Hecho:** switch `FORTALEZAS_MOVILES` (`--fortalezas-moviles`), apagado por defecto: desde la generación 2 las dos fortalezas van a un lugar al azar en cada generación, con sus puertas, la llave dorada y el cofre. Medido con acercarse 40 sin caminar y cruce 0,2: no pasa el criterio (3 de 5), pero es lo mejor medido en el juego (sensibilidad +0,027, 1,55 veces la puerta fija, sin perder comida), la ruta de la semilla 4 no sobrevive y la puerta se abre más del doble ([medición](../qa/AnalisisQA.md#fortalezas-moviles)). Queda apagado por defecto, decidido por Fer el 2026-11-16: se prende con el flag en las mediciones que siguen. Lo que decía: **Las fortalezas no se mueven en la corrida:** `world.reset_food` regenera los obstáculos y la comida y guarda las fortalezas, así que la puerta queda en el mismo lugar las 30 generaciones, y la red ve x, y y el rumbo absoluto. En el control del laboratorio, el camino a la puerta contra el punto de control (la llave roja, que sí se mueve) subió en 4 de 5 semillas sin girar hacia la brújula. Pesa sobre la medida "camino a la puerta − al control" (que se lea con la sensibilidad) y sobre lo que dice el ítem 7 del BACKLOG ("obliga a aprender reglas, no un mapa"). Sortearlas en cada generación cambia todas las corridas: con un switch y medido. **Pesa más con acercarse más pesado (2026-11-16):** en el rebalance chico, el camino a la puerta contra el control sube en 5 de 5 semillas, también donde la sensibilidad a la brújula no llega ([medición](../qa/AnalisisQA.md#rebalance-fitness)). **Y con acercarse 40 sin caminar (2026-11-16):** otra vez, una semilla se acerca a la puerta sin la brújula (+0,12 de uso con +0,001 de sensibilidad). **Es el paso siguiente sugerido** para la brújula: con la puerta fija, la selección no distingue la ruta de la brújula. Medido con acercarse 40 sin caminar y cruce 0,2, contra lo mismo con la puerta fija ([medición](../qa/AnalisisQA.md#acercarse-sin-caminar)).

## Aparecido con las fortalezas móviles — 2026-11-16

Con los tests y la [medición](../qa/AnalisisQA.md#fortalezas-moviles) de las fortalezas móviles. Los dos son de antes del switch, y arreglarlos cambia el CSV de las corridas donde pasan: cada uno con su control, como deslizar.

- [ ] **Que nadie nazca adentro de una fortaleza** (DIAG-33): el agente que no encuentra lugar (500 intentos al azar y la grilla de respaldo) va a (100, 100) sin mirar nada, y con las fortalezas fijas eso es adentro de la chica: nace encerrado. Pasó a 49 agentes en 30 de los 130 logs de `results/`. Arreglo posible: que la salida de emergencia también pase por `_lugar_libre`, relajando la distancia a las manzanas o a los otros agentes antes de rendirse. Pasa en pocas generaciones: medirlo con las corridas de referencia de siempre, contando en cuántas cambia el CSV.
- [ ] **Que la llave roja no caiga en el estanque** (DIAG-34): `_generate_red_key` mira los obstáculos y las fortalezas, pero no `pond_obstacles`. En 3 de 600 generaciones de mapas nadie la puede agarrar. Arreglo: mirar también el estanque, como `_generate_food`. Con el currículo pesa solo después del corte.

## De una charla con Fer — 2026-11-16

Después de las [fortalezas móviles](../qa/AnalisisQA.md#fortalezas-moviles).

- [x] 2026-11-16 — **¿Cuánto del fitness es el cerebro y cuánto es suerte?** Cada agente juega un solo episodio, en un mapa al azar, naciendo en un lugar al azar y compitiendo por la comida con los otros 59. Si el ranking de una generación es mayormente suerte, el AG elige casi al azar y ningún ajuste de pesos del fitness alcanza; la selección ve poco la brújula (+0,13 en el juego, +0,27 en el laboratorio). Se mide con cerebros congelados: los mismos cerebros (los de la gen 1, al azar, y los de la gen 30, evolucionados) juegan 5 episodios cada uno, y se mira cuánto se repite el ranking. Decide el orden de lo que sigue: varias evaluaciones por agente, cambiar el aprendiz (solo mutación) o acercarse 80. **Hecho** (`congelar=G` en `medir_puerta.py`, `mediciones/analizar_ruido.py`). **Resultado: en los evolucionados es casi todo suerte.** El ranking entre episodios se repite 0,05 (Spearman; las 5 semillas por debajo de 0,3), el pool se repite como el azar (61% contra 60%) y el mejor de un episodio queda en el pool de otro el 60% de las veces; los clones dicen lo mismo. Al azar, 0,51. Acercarse y la comida se repiten igual de poco (0,09), así que los pesos no lo arreglan; la sensibilidad a la brújula sí es del cerebro (0,44). Con el promedio de 5 episodios, la selección vería la brújula +0,27, como en el laboratorio. Sugiere, en este orden: varias evaluaciones (abajo), después el aprendiz; acercarse 80, no ([medición](../qa/AnalisisQA.md#ruido-fitness)).
- [x] 2026-11-16 — **Varias evaluaciones por agente** (sugerido por el [ruido del fitness](../qa/AnalisisQA.md#ruido-fitness)): un switch, apagado por defecto, para que cada agente juegue K episodios y la selección use el promedio. Con K = 5, la selección vería la brújula +0,27 (medido con los cerebros congelados), el nivel con que se aprendió en el laboratorio; el ranking subiría de 0,05 a ~0,21 (Spearman-Brown), y cada generación costaría 5 veces más. Medido contra la tanda de las móviles, con el control de igual costo fijado antes (LEC-019): el mismo tiempo, contado en ticks, en más generaciones con una evaluación. Toca `main.py` (el loop de la generación) o el AG: es el primer cambio de la simulación de esta cadena desde las fortalezas móviles. ~1 h de corridas. **Medido primero, sin el switch** (Fer eligió la ruta de la medición: `evaluaciones=K` y `reloj=R` en `medir_puerta.py`, `mediciones/analizar_evaluaciones.py`). **Resultado: no va; por tick, pierde.** K = 5 da 0 de 5: el control de igual costo (una evaluación, ~150 generaciones) aprende la brújula 2,4 veces más, en las 5 semillas (+0,071 contra +0,030), como decía la teoría. Contra las móviles, a igual número de generaciones, K = 5 gana apenas (1,10 veces) por 5 veces el costo. El +0,27 promediaba también la sensibilidad: con la misma cuenta, la selección ve +0,145 (LEC-021). El switch no se hace ([medición](../qa/AnalisisQA.md#varias-evaluaciones)).
- [x] 2026-11-16 — **En qué generación se vuelve suerte el fitness:** la misma medición con `congelar=10` o `congelar=15` (~10 min, sin código). Al azar se repite 0,51 y en la gen 30, 0,05; si a la mitad todavía se repite, varias evaluaciones hacen falta solo al final. **Respondido sin correr nada más,** con la población de K = 5 de [varias evaluaciones](../qa/AnalisisQA.md#varias-evaluaciones): el ranking entre los 5 episodios de cada generación se repite 0,35 en las gens 1-5, 0,23 en las 6-10, 0,15 en las 11-15 y menos de 0,1 desde la 16. Cae a medida que la población converge.

## Aparecido con varias evaluaciones — 2026-11-16

Con la [medición](../qa/AnalisisQA.md#varias-evaluaciones): su control de igual costo, las mismas móviles corridas unas 150 generaciones con una evaluación, es lo mejor medido en el juego (brújula +0,071, más que el laboratorio; 4 de 5 semillas; la puerta, 3 de 5 en el criterio del ítem 5; tres semillas llegan a la llave dorada).

- [x] 2026-11-20 — **Las corridas largas como condición propia:** la condición de las móviles a 150 generaciones con el reloj de siempre, contra el control de varias evaluaciones (el mismo largo, con el reloj lento de `reloj=5`) y una línea base larga, con el criterio fijado antes. Diría si el reloj importa (a los ~38.000 ticks de las móviles, el control no iba adelante: lo que pesó fue el largo, pero cambia también el reloj, LEC-019) y dejaría la referencia nueva para lo que sigue. ~2 h de corridas, sin código. **Hecho,** con un argumento nuevo (`curriculo=N` en `medir_puerta.py`, para que el currículo siga hasta el final) y `mediciones/analizar_largas.py`. **Resultado: pasa todo, en las 5 semillas, y el reloj no se distingue.** Aprende la brújula (+0,087, 3,2 veces las móviles), come como ellas (101%) y pasa la puerta de madera (10,3 agentes por generación): es la referencia nueva y la primera condición que pasa el criterio del ítem 5, con la llave roja dada al nacer. Contra el control, q = 1,15 a igual generación y 1,21 a igual costo: lo que pesaba era el largo. Las semillas 3 y 5 aprenden en la larga, y la 4 llega al cofre, la primera vez en el autónomo ([medición](../qa/AnalisisQA.md#corridas-largas)).
- [ ] **El embudo después de la puerta de madera**, sobre los CSV del control, sin correr nada: en las semillas 1, 2 y 4, la llave dorada se la llevan 993, 569 y 804 agentes, y 4 abren la puerta de hierro; nadie, el cofre. Dónde se traban, como la [medición de la puerta](../qa/AnalisisQA.md#medicion-puerta-madera): la brújula ya apunta a la puerta de hierro, pero puede faltar golpear o el camino. **Con las [corridas largas](../qa/AnalisisQA.md#corridas-largas) (2026-11-20), también sobre sus CSV:** las 5 semillas pasan la puerta de madera, 2.028 agentes agarran la llave dorada y 8 abren la puerta de hierro; en la semilla 4, 6 abren el cofre.
- [ ] **Por qué las semillas 3 y 5 tardan o no aprenden:** en el control, la 3 pasa 0,02 de sensibilidad en la generación 95 y la 5 no lo pasa en 150 (+0,011), y ninguna de las dos abre la puerta más de 3 veces. ¿Se quedan en una estrategia de comer? Sobre los CSV, sin correr nada. **Casi respondido con las [corridas largas](../qa/AnalisisQA.md#corridas-largas) (2026-11-20):** con el reloj de siempre, las dos aprenden (pasan 0,02 en la generación 24 y en la 19) y abren la puerta, y la semilla 1, la más rápida del control, es la más lenta de la larga. Lo que tarda es la corrida, no la semilla. Queda, si interesa, por qué una corrida se queda.

## Aparecido con las corridas largas — 2026-11-20

Con la [medición](../qa/AnalisisQA.md#corridas-largas): la condición de las móviles a 150 generaciones con el reloj de siempre pasa la brújula, la comida y la puerta de madera en 5 de 5 semillas, con la llave roja dada al nacer en las 150.

- [x] 2026-11-20 — **Sin la llave dada:** la misma corrida larga con el currículo cortado (`curriculo=15` o `curriculo=30` en `medir_puerta.py`). Desde ahí nacen sin la llave roja y la brújula apunta a ella: ¿la encuentran solos y pasan la puerta? Es lo que falta para que el autónomo pase la puerta sin ayuda. La sensibilidad a la brújula se mide en la etapa 1 (`sens_ticks`): sin la llave dada, hay que ver qué mide antes de fijar el criterio. ~1 h 25 min de corridas, sin código. **Hecho** con `curriculo=30`, un argumento nuevo (`sens-etapa0` en `medir_puerta.py`, que mide la sensibilidad también hacia la llave) y `mediciones/analizar_sin_llave.py`. **Resultado: encuentran la llave y siguen la brújula, pero no pasan la puerta.** La llave, 44,5 de 60 por generación al final, 38 veces la línea base (9,8 por 1.000 px); la brújula, +0,110 en 5 de 5, más que la larga, y lo aprendido hacia la puerta sirvió hacia la llave desde el corte. La puerta, 2 de 5 (2,5 por generación, un cuarto de la larga), y la comida, el 89,8% de la larga (pedía el 90%). No es el camino ni el tiempo: llegan a la puerta más que en la larga, pero golpea ahí el 23% de los que llegan, contra el 82% ([medición](../qa/AnalisisQA.md#sin-la-llave-dada)).
- [ ] **Por qué la sensibilidad se aplana en ~+0,09 desde la generación 90,** aunque la selección la ve cada vez más (+0,36 en las gens 121-150): el 61% de lo que gira un seguidor de la brújula (0,143). Si es un techo del aprendiz o de lo que conviene girar (comer también pide girar). Sobre los CSV, sin correr nada. **Visto [sin la llave dada](../qa/AnalisisQA.md#sin-la-llave-dada) (2026-11-20):** con el currículo cortado en la 30 no se aplana: sigue hasta +0,11 (+0,120 hacia la puerta, en los que tienen la llave). El ~+0,09 no es un techo del aprendiz; queda por qué se aplana en la larga. **Visto al medir [comer](../qa/AnalisisQA.md#comer) (2026-11-22):** en la larga, la sensibilidad a la comida sube hasta +0,046 en las mismas generaciones en que la brújula se aplana; sin la llave dada, al revés: la brújula sigue subiendo y la comida cae (+0,014). Va con "comer también pide girar", sin medir.

## Aparecido sin la llave dada — 2026-11-20

Con la [medición](../qa/AnalisisQA.md#sin-la-llave-dada): la larga con el currículo cortado en la 30 encuentra la llave roja sola y sigue la brújula hacia la llave y hacia la puerta (5 de 5), pero pasa la puerta en 2 de 5 semillas: los que llegan a la puerta casi no golpean.

- [ ] **Más generaciones sin la llave dada:** la misma corrida a 300 generaciones. Al final llegan a la puerta casi tantos como en la larga (18,4 contra 20,8 por generación) y la puerta sube (0,9, 1,9 y 2,5 por generación en las últimas tres ventanas); en la larga, golpear se aprendió a medida que llegaban más (del 41% al 82% de los que llegan). Diría si golpear sigue a la llegada o quedó trabado. Unas 3 h las 10 corridas, sin código. **Con [el golpe medido](../qa/AnalisisQA.md#sens-golpe) (2026-11-21):** con `sens-golpe` se lee si el golpe condicionado a la distancia sube como en la larga, que lo aprendió en las últimas 30 generaciones con 20 a 26 llegando a la puerta por generación; el golpe en general dejó de caer en las dos últimas ventanas.

## Aparecido al medir el golpe — 2026-11-21

Con la [medición](../qa/AnalisisQA.md#sens-golpe): sin la llave dada, los que llegan a la puerta casi no golpean por las dos cosas, el golpe en general (cae desde el corte, en las dos etapas) y el golpe condicionado a la distancia (la larga lo aprende tarde; sin la llave, no).

- [x] 2026-11-21 — medido ([AnalisisQA](../qa/AnalisisQA.md#costo-golpe)): **el costo frena la puerta, por el golpe en general.** Sin costo, el golpe en general no cae desde el corte (4 de 5), la puerta pasa de 2,5 a 7,6 por generación (4 de 5) y la cadena llega al cofre en 2 semillas, pero golpean en todos lados (61% de los ticks lejos de la puerta) y el golpe condicionado sube en 3 de 5, no en 4. Lo que sigue, abajo, en "Aparecido al medir el costo de golpear". **El costo de golpear, sin la llave dada:** la corrida sin la llave con `HIT_ENERGY_COST` en 0 (`pesos=FITNESS_ACERCARSE:40,FITNESS_EXPLORATION:0,FITNESS_ANTI_CIRCLE:0,HIT_ENERGY_COST:0`, sin código), contra sin la llave, que ya está corrida (cambia una sola cosa, LEC-019). Si el golpe en general no cae y la puerta sube, esa parte es el costo: golpear cuesta siempre y paga solo en la puerta. Es un diagnóstico, no un arreglo (sin costo, golpear en todos lados es gratis); un cambio de golpear (el costo, que cueste solo si golpea algo, los cooldowns) se mediría después contra este. 5 corridas, ~1 h 30 min.
- [x] 2026-11-22 — medido en [comer](../qa/AnalisisQA.md#comer), el paso 1 del spec [Que aprendan el puzzle solos](../specs/done/PUZZLE_SOLOS.md): no es solo cuánto comen. El giro hacia la comida llega a +0,047 en la generación 60 y cae a +0,014, y desde la 60 la selección casi no lo ve. Lo que se prueba, decidido por Fer: `FITNESS_FOOD` en 20, dentro del spec. **La comida sin la llave dada:** baja del 1,10 al 0,99 a medida que aprenden la llave (el 89,8% de la larga), con la recompensa por acercarse pesando el doble (la llave es un paso dado más). Si importa, es de los pesos (`FITNESS_ACERCARSE` = 40, fijado con la llave dada); lo decide Fer.

## Aparecido al medir el costo de golpear — 2026-11-21

Con la [medición](../qa/AnalisisQA.md#costo-golpe): sin `HIT_ENERGY_COST`, la puerta sin la llave se triplica, pero
golpean en todos lados. Para el spec [Que aprendan el puzzle solos](../specs/done/PUZZLE_SOLOS.md), Fer decidió el
2026-11-22, después de medir el costo en 0,01, que la referencia sea sin costo ([BACKLOG](BACKLOG.md)).

- [x] 2026-11-22 — medido ([AnalisisQA](../qa/AnalisisQA.md#costo-chico-comida20)): **con 0,01 pasa la puerta (4 de 5),
  pero golpean en todos lados** en 3 de 5 semillas (P lejos 0,39), y el golpe condicionado no sube (2 de 5). Todo queda
  entre 0,05 y sin costo, y el cofre en ninguna. Lo que sigue, abajo, en "Aparecido con el costo en 0,01".
  **Un costo de golpear más chico:** la referencia con `HIT_ENERGY_COST` en 0,01 (`pesos=`, sin código), contra la
  corrida sin costo y contra la referencia. Si hay un costo que no hunde el golpe en general y con el que golpear en la
  puerta, y no en todos lados, paga (el golpe condicionado, S, sube en 4 de 5). 5 corridas, ~1 h 30 min. **Decidido por
  Fer (2026-11-22):** va en la próxima sesión del spec, en la misma tanda que `FITNESS_FOOD` en 20; con eso decide la
  referencia.
- [ ] **La larga con costo 0:** sin costo, el golpe en general ya está más arriba en el corte, con la llave dada, en 3 de 5
  semillas. La larga con `HIT_ENERGY_COST:0` diría si el costo frena también con la llave dada. No hace falta para el spec
  (su referencia es sin la llave).
- [ ] **La puerta sin costo no es estable al final:** 13,5 y 7,6 por generación en las dos últimas ventanas (la semilla 1,
  de 27,8 a 9,8; la 5, de 22,0 a 8,8). Si la referencia pasa a ser sin costo, mirarlo con más generaciones.

## Aparecido con el costo en 0,01 y la comida al doble — 2026-11-22

Con la [medición](../qa/AnalisisQA.md#costo-chico-comida20): el costo de golpear es una perilla entre no golpear y
golpear siempre, y con ninguno de los tres valores medidos (0,05, 0,01 y 0) la red condiciona el golpe a la distancia.

- [ ] **Que golpear al aire cueste y golpear algo no:** hoy golpear se paga golpee algo o no (decisión 14 de
  [Modo guiado y modo autónomo](../specs/done/MODO_GUIADO_Y_AUTONOMO.md)). Si el golpe que no toca nada golpeable (una
  puerta, el cofre, un árbol) cuesta y el que toca no, golpear en todos lados se paga y golpear en la puerta no: la
  selección vería el golpe condicionado. Sin medir. Es código, con un switch apagado por defecto y sus tests (decisión 7
  del spec [Que aprendan el puzzle solos](../specs/done/PUZZLE_SOLOS.md)). **Trampa:** el costo se cobra en el agente
  (`act()`, `advanced_agent.py`) antes de que `main.py` pruebe qué golpea (los `_try_*`), así que el cobro tendría que
  moverse después de esas pruebas.

## Aparecido con la brújula por el camino — 2026-11-22

Con la [brújula por el camino](../qa/AnalisisQA.md#brujula-camino), al probar su seguidor perfecto.

- [ ] **Que nada tape la puerta de madera** (DIAG-35): `_clear_area_around_doors` despeja desde 32 px debajo de la fila de
  la puerta, y la puerta mide 20. Un árbol o una casita con el centro en el medio queda pegado a la puerta y la tapa: en 2
  de 60 mapas de prueba, la fortaleza chica no tenía salida sin talar. Arreglo: despejar desde el borde de abajo de la
  puerta (`door.y + door.height`). Cambia el CSV de las corridas donde pasa: medirlo con las corridas de referencia,
  contando en cuántas cambia. La puerta de hierro (despeje hacia arriba) no se miró.
- [ ] **La brújula por el camino sin deslizar:** el seguidor que no desliza se traba en las esquinas que el camino roza (en
  la corrida corta de la semilla 5, llega a la puerta de hierro en 3 de 6 mapas; deslizando, en 6). Con `DESLIZAR` apagado,
  la brújula nueva ayuda menos. Si alguna vez se la quiere sin deslizar, el camino tendría que alejarse de las paredes (un
  costo por estar cerca de ellas).
- [ ] **Una brújula por el camino más rápida:** `camino.rumbo` es una sola función con numpy para un punto o para muchos
  (el sensor y el seguidor de `medir_puerta.py` usan la misma). Para un punto cuesta ~78 µs con la máquina cargada, y
  duplica `perceive` (de 76 a 154 µs). Un camino de cálculo aparte para un punto, en Python puro, lo bajaría, pero tendría
  que dar lo mismo que el de arrays bit a bit (`math.atan2` y `np.arctan2` pueden diferir en el último bit), con un test
  que lo compare.

## Aparecido con la comida que rebrota — 2026-11-23

Al diseñar [la comida que rebrota](../specs/done/PUZZLE_SOLOS.md#la-comida-que-rebrota) (`COMIDA_REBROTA`):

- [ ] **La tala, con la comida que rebrota:** los árboles se pueden talar con 30 manzanas sin comer o menos
  (`TREE_CUTTING_THRESHOLD`; las casitas, 20). Con rebrote puede que no se llegue nunca. Cuando se retomen el hacha y los
  árboles (después del cofre), con el switch prendido hay que mirar ese umbral antes de medir talar.

## Aparecido con la comida al doble, sin tope — 2026-11-23

Con la [medición](../qa/AnalisisQA.md#comida20-sin-tope): girar hacia la comida se aprende y, en cada semilla, se pierde
cuando aprende la puerta. Fer eligió probar comida que rebrota; esto quedó afuera.

- [ ] **Medir comer también después de abrir la puerta:** la sensibilidad a la comida de `medir_puerta.py` (la de la
  decisión 6 del spec [Que aprendan el puzzle solos](../specs/done/PUZZLE_SOLOS.md)) se mide solo en las etapas 0 y 1,
  donde la brújula apunta a la llave roja y a la puerta. Cuando se fijó, casi nadie abría la puerta y cubría la vida
  entera; con la cadena aprendida, cubre lo que tardan en abrirla (en NT, una mediana de 634 ticks de ~1.040). Un argumento
  nuevo que la mida en las etapas 2 a 5, sin cambiar la corrida, diría si comen después de la puerta. Si la decisión 6
  pasara a medir ahí, se decide antes de ver la medición. Con el paso 1 cerrado como no aprendido (Fer, 2026-11-24;
  decisión 10), es lo que queda si se retoma comer; con la [comida que rebrota](../qa/AnalisisQA.md#rebrota), las semillas
  que hacen la cadena comían ~1 manzana en toda la vida, antes y después de la puerta.
- [ ] **Las manzanas bajo los árboles** (la otra mitad de la ecología del ítem 7 del [BACKLOG](BACKLOG.md)): con la comida
  que rebrota, es un segundo cambio (la decisión 4 del spec: un cambio por vez), para después de medirla.

## El hacha y los árboles, después del cofre — 2026-11-21

Decidido con Fer al armar el spec [Que aprendan el puzzle solos](../specs/done/PUZZLE_SOLOS.md): talar va después del
cofre, como primer paso después de la cadena del puzzle. Lo que dice el código hoy, para la sesión que lo tome:

- [ ] **Talar, con lo que hay:** cortar pide golpear y el hacha propia (se agarra por contacto, a 30 px, y queda en el
  mapa), y se puede solo cuando quedan 30 manzanas o menos sin comer (`TREE_CUTTING_THRESHOLD`). Son 3 golpes (desde el
  2026-11-26, `TREE_HITS_TO_CUT`; antes, fijo en `world.py:35`), con 120 ticks entre golpes al mismo árbol y 30 entre cortes para
  todo el mundo (un corte frena a todos). Cortar suelta 20 manzanas (`TREE_CUT_FOOD_REWARD`) en lugares al azar del
  mapa, que son para todos: al que corta, la selección le paga solo los 15 de `TREE_CUT_REWARD`. Cortar también le pone
  al agente 120 ticks sin poder golpear la puerta. **La red no ve el hacha ni los árboles:** la brújula apunta a los pasos
  del puzzle, y el sensor 4 es la distancia al obstáculo más cercano, sin dirección. Aprender a talar probablemente pida
  un sensor nuevo, que cambia la red (11 entradas). En la referencia del spec (sin la llave dada) se cortaron 39, 4, 9, 1
  y 6 árboles en las 150 generaciones de cada semilla (`arboles_cortados`), y 0 en su línea base.

## Aparecido en El hacha y los árboles — 2026-11-26

Del spec [El hacha y los árboles](../specs/done/HACHA_Y_ARBOLES.md). Por la decisión 7, las rarezas del árbol quedan como
reglas del mundo: cambian solo si el diagnóstico muestra que traban talar, de a una y con su switch.

- [ ] **Las rarezas del árbol, sin tocar** (`world.process_tree_hit`, `world.py:900`):
  - el golpe se mide contra la **esquina de arriba a la izquierda** del árbol (`tree.x`, `tree.y`), no contra su centro:
    con el radio del agente, se golpea solo desde arriba o desde la izquierda (a las casitas se les mide el centro);
  - los golpes de varios agentes al mismo árbol **se suman**, y el corte (con su pago) es del que da el último;
  - **un mismo golpe cuenta en varios árboles:** si no corta, el loop sigue, y suma un golpe a cada árbol a menos de 25 px
    de su esquina con la espera cumplida (apareció al escribir la medición del hacha, Sesión 1);
  - la espera del agente después de cortar o de destruir una casita (120 ticks) es **la misma** que la de golpear una
    puerta (`last_tree_hit_tick`), y la puerta abierta la pone también para los árboles;
  - **un corte frena a todos:** 30 ticks sin golpes a ningún árbol ni casita en todo el mapa (`last_tree_cut_tick`).
  - **Revisadas contra NG al cerrar el spec** (2026-11-27, [un golpe por árbol](../qa/AnalisisQA.md#un-golpe)); no se
    tocó ninguna. Con un golpe, los golpes compartidos y el golpe que cuenta en varios árboles no pasan: cada golpe que
    cuenta corta uno, y `process_tree_hit` vuelve con el primer corte. La esquina no trabó talar: NG pasa el criterio.
    Las dos esperas sí pesan: en las generaciones 146-150, la del agente frena 36 golpes a un árbol por generación y la
    del mapa, 5; y la espera compartida frena 37 golpes por generación a la puerta de madera (NU, 4,4) y 5 a la de hierro
    (NU, 0). No se midió cuánto le cuesta a la cadena: el agente sigue golpeando, y la de NG queda algo debajo de la de NU.
- [ ] **La guía del modo guiado lleva a la esquina del árbol** (`_find_nearest_cuttable_tree`, `decide()`), y la esquina es
  el borde del tronco: el seguidor perfecto que va a la esquina, deslizando, llega a golpe solo el 69% de las veces (los
  demás quedan pegados al tronco a la derecha o abajo, a 26-28 px). El sensor al árbol apunta 8 px afuera y llega el 95%
  (spec, "El sensor al árbol", Sesión 2, 2026-11-27). Fuera de alcance: el guiado no se toca. Cambiarlo cambia la corrida
  del guiado.
- [ ] **La brújula por el camino no ve los árboles cortados** (`camino.campos`): las grillas se arman la primera vez que se
  piden en la generación y quedan hasta `World.reset_food`. Un árbol cortado después sigue siendo pared para el camino: el
  rumbo sigue siendo libre, pero puede ser más largo que el que hay. Con un golpe por árbol se corta más (Sesión 3,
  2026-11-27). Rearmarlas en cada corte cambia la corrida y cuesta tiempo; no se midió cuánto pesa.
- [ ] **Código muerto en `Obstacle.hit`** (`obstacles.py:132-136`): la rama de los árboles, con el 3 fijo, no la llama nadie
  (los árboles se golpean con `Tree.hit`, en `world.py`; `Obstacle.hit` solo lo llaman las casitas). Sacarla no cambia la
  simulación.

## Un ecosistema que aprenda solo — 2026-11-28

Pedido por Fer al cerrar [El hacha y los árboles](../specs/done/HACHA_Y_ARBOLES.md), para un spec nuevo que se diseña en
una sesión aparte: rehacer lo que haga falta (Fer lo autoriza) para que los agentes aprendan solos el mundo, las mecánicas
y el puzzle.

- [ ] **Por qué el núcleo de hoy no da para más** (la lectura de la sesión, con lo medido):
  - aprenden la suma de premios que diseñamos, por el camino más barato: con golpear gratis golpean siempre (el 83% de
    sus ticks con el hacha, en NG), y comer paga poco frente al puzzle (una manzana, 10; un paso, de 37 a 78);
  - la brújula hace lo difícil: la cadena se aprendió siguiéndola (5 de 5 en NT), y lo que no señala no se aprendió:
    comer (1 de 5) y talar (no aprendido);
  - poco cómputo: 60 agentes por 150 generaciones son 9.000 vidas, de 2 a 3 h por corrida, y el fitness de una vida es
    casi todo suerte ([el ruido del fitness](../qa/AnalisisQA.md#ruido-fitness)).
- [ ] **La propuesta, para discutir en el spec:**
  1. la energía como única moneda: sobrevive y se reproduce el que la junta; cada mecánica paga en energía y todo
     cuesta (golpear, caminar, girar);
  2. cada paso del puzzle vale por sí mismo (un escalón con su comida), no solo como camino al cofre;
  3. percepción cruda (visión por rayos que distingue pared, manzana, árbol, puerta y llave), sin brújula;
  4. mucho más cómputo: la simulación de entrenamiento sin pygame y vectorizada, población de cientos, miles de
     generaciones, y búsqueda por novedad además de por energía;
  5. un mundo que se endurece solo cuando la población lo domina, en lugar de ayudas al nacer.

  Primero, una prueba chica con el criterio escrito antes: energía, reproducción, visión por rayos, simulación rápida, y
  solo manzanas, árboles y hacha. ¿Aprenden a comer y a talar contra su línea base? Si no, el puzzle no tiene chance; si
  sí, se suma de a un paso.
- [ ] **La pregunta de Fer: ¿algoritmo genético, o solo redes neuronales?** Las redes necesitan algo que les ajuste los
  pesos: la evolución (una nota por vida entera; la metáfora natural de un ecosistema) o el aprendizaje por refuerzo
  (PPO: aprende durante la vida, con crédito por cada acción; pide PyTorch, y todos comparten un cerebro). Sugerido: un
  mundo con una interfaz común y dos aprendices enchufables, para compararlos. Cuál va primero, lo decide Fer en el spec.
- [x] **Decidido el 2026-11-28** → spec [Un ecosistema que aprenda solo](../specs/active/ECOSISTEMA_SOLO.md): la
  evolución primero y PPO después, sobre el mismo mundo; las cinco propuestas de arriba entran, salvo la búsqueda por
  novedad (sería una segunda moneda) y el mundo que se endurece con reglas propias (en la prueba chica lo endurece solo
  la población). El puzzle, en un spec siguiente si pasa la prueba chica.

## Fuera del spec Un ecosistema que aprenda solo — 2026-11-28

Lo que quedó afuera al diseñarlo, como candidato para después de la prueba chica.

- [ ] **La búsqueda por novedad:** premiar lo distinto, no solo lo que junta. Rompe "la energía es la única moneda".
  Candidata si la prueba chica falla por falta de exploración (por ejemplo, si nadie llega al hacha).
- [ ] **La memoria** (una red recurrente): la prueba chica no la necesita, porque lo que tiene es una entrada. Quizás la
  pida el puzzle (buscar algo que dejó de ver).
- [ ] **El mundo que se endurece con reglas propias** (por ejemplo, menos manzanas cuando la población pasa de 300
  durante 100.000 ticks): para el spec del puzzle, si la presión de la población no alcanza.
- [ ] **PPO con una red más grande** (64×64): quedó afuera para que en la comparación cambie solo el aprendiz
  (LEC-019). Candidata si PPO queda cerca y el tamaño parece el freno.
- [ ] **Las manzanas bajo los árboles** (la ecología del ítem 7 del BACKLOG): en el núcleo nuevo, después de la prueba
  chica. Talar daría un montón de una vez, pero se perdería la fuente hasta que el árbol rebrote.

## Aparecido al ejecutar Un ecosistema que aprenda solo — 2026-11-28

- [ ] **Recrear el `.venv`, que quedó con la ruta de la carpeta vieja del proyecto.** Se creó cuando el proyecto vivía en
  `C:\Fer\UCEMA\3° AÑO\Inteligencia Artificial\EcosistemaEvolutivo\`. `.venv/Scripts/python.exe` anda (lee su
  `pyvenv.cfg`), pero los scripts guardaron la ruta vieja: `activate` no ponía el entorno en el PATH, y en una terminal
  MSYS2 con `(.venv)` en el prompt, `python` era el de la Store (numpy sin numba: `ModuleNotFoundError: No module named
  'numba'` al abrir el visor). Arreglado a mano el 2026-11-28, fuera de git: la línea 38 de `.venv/Scripts/activate`
  pasó a `VIRTUAL_ENV="/c/Fer/EcosistemaEvolutivo/.venv"`. Siguen con la ruta vieja `activate.bat` y los `.exe` de
  `.venv/Scripts` (`pip.exe`, `f2py.exe`, `torchrun.exe` y otros); mientras tanto, `python -m pip`. **Con cuidado al
  recrearlo:** `requirements.txt` pide `numpy>=1.24.0`, así que un entorno nuevo traería otra versión, y con otro numpy
  pueden cambiar los CSV de v1 (`test_humo`, byte a byte). Antes, `pip freeze` del entorno de hoy (numpy 2.3.4, numba
  0.68.1, torch 2.9.0+cpu, que `requirements.txt` lista desde el 2026-11-29 como `torch>=2.9`); después, instalar esas versiones y correr
  `test_humo` y el control del núcleo nuevo (`ecosistema.py --semilla 1 --ticks 20000 --sin-examen` da `be67aaea…`). No
  mientras ande una tanda: las corridas usan ese `python.exe`.

## Aparecido en el diagnóstico de la evolución — 2026-11-28

Candidatas para la fase 4 del spec [Un ecosistema que aprenda solo](../specs/active/ECOSISTEMA_SOLO.md), si PPO tampoco
pasa (decisión 26), de a un cambio por vez. Lo medido, en [AnalisisQA](../qa/AnalisisQA.md#eco-diagnostico). **PPO
tampoco pasó** (sesión 7, [AnalisisQA](../qa/AnalisisQA.md#eco-ppo)), y Fer eligió seguir con PPO (decisión 28). Los
pilotos, en la sesión 8 ([AnalisisQA](../qa/AnalisisQA.md#eco-pilotos)): Fer eligió el techo en 150 para la primera
vuelta (decisión 29); el rebrote más rápido queda como candidata. La primera vuelta, leída en la sesión 9
([AnalisisQA](../qa/AnalisisQA.md#eco-ppo-vuelta1)): "No aprendido" en los dos, más cerca. Fer eligió el rebrote para la
segunda, con el techo en 150 (decisión 30), y con su piloto, la tanda (decisión 31). La segunda vuelta, leída en la
sesión 11 ([AnalisisQA](../qa/AnalisisQA.md#eco-ppo-vuelta2)): "Talar aprendido", en el umbral, y comer "No aprendido",
por el giro. Fer eligió un diagnóstico del giro antes de la tercera vuelta (decisión 32). El diagnóstico, en la sesión
12 ([AnalisisQA](../qa/AnalisisQA.md#eco-giro)): el giro se pierde pegado a los árboles sin el hacha; Fer eligió medir
en la corrida por qué, antes de elegir el cambio (decisión 33).

- [ ] **Que esperar junto al árbol no pague en la corrida.** Aparecido en el diagnóstico del giro (sesión 12): sin el
  hacha, PPO pasa 2 de cada 3 ticks con una manzana a un costado pegado a un árbol, y ahí no gira hacia la manzana
  lejana; en la corrida también se junta junto a los árboles (~2 veces el azar, en una foto). Si la medición en la
  corrida (decisión 33) muestra que pegados comen de los árboles que cortan otros, candidatas para la tercera vuelta,
  con un flag y el examen igual: que la energía de talar vaya al que corta, sin soltar manzanas, o que las manzanas de
  un árbol caigan lejos de él. Contras: tocan talar, que está en el umbral (decisión 32).
- [ ] **Que la corrida entrene en un mundo parecido al del examen.** La población tala el mapa hasta dejar de 3 a 11
  árboles de 40, y la evolución se adapta a ese mapa: en el de su foto, S2 y S3 igualan al recolector; en el del examen,
  con 40 árboles, quedan de 0,13 a 0,52 de él. Ahí golpean cerca de los árboles sin el hacha (del 91 al 97% de sus
  golpes), algo que en un mapa talado casi no les cuesta. A pensar: que los árboles cortados vuelvan antes o en su
  lugar, o que el mapa no se pueda talar entero. Con PPO pasa lo mismo: la corrida deja de 2 a 10 árboles en pie, y del
  mapa del examen al de su foto con 70 manzanas (cambian solo los árboles), PPO pasa de 0,32–0,61 a 0,51–1,39 del
  recolector. El piloto de la fase 4: `rebrote=100` (hoy 300). **Corrido en la sesión 8:** quedan de 15 a 17 árboles en
  pie (talan 2,6 veces más), pero la población sube a ~350, en el mapa quedan menos manzanas y el examen baja (4,65 en el
  300.000, contra 8,42). Además, el examen usa el rebrote de la corrida: un flag tendría que dejarle el suyo. Si vuelve,
  junto con un techo más bajo, que frene la población. **Elegida por Fer para la segunda vuelta** (sesión 9, decisión 30):
  con el techo en 150, talar se traba en ir a buscar el hacha (la agarra menos que el cerebro al azar, y con ella tala
  casi como el talador), y en la corrida quedan de 1 a 8 árboles en pie. Entra como `--rebrote N`, solo en la corrida.
  **Su piloto, en la sesión 10:** quedan de 11 a 17 árboles en pie (talan de 2 a 2,4 veces más) y el examen del 200.000
  y del 300.000 sube a 17,70 y 15,09 manzanas y a 1,70 y 1,60 árboles; Fer eligió la tanda (decisión 31,
  [AnalisisQA](../qa/AnalisisQA.md#eco-ppo-vuelta2)). **La tanda, leída en la sesión 11:** quedan de 6 a 19 árboles en
  pie (antes, de 1 a 15), y en el examen talan de 1,01 a 1,16 árboles ("Talar aprendido", en el umbral; la primera
  vuelta, de 0,37 a 1,14). Con el hacha talan de 15,9 a 17,8 por episodio, pero la agarran menos que el cerebro al azar
  en 3 de 5 semillas: ir a buscarla sigue sin aprenderse. El rebrote en 100 sigue en la tercera vuelta.
- [ ] **Que buscar la comida pague en la corrida.** Se comen todo lo que aparece, cada manzana dura del orden de 15 ticks
  y lo que come cada uno lo fija la comida que aparece sobre los que son (de 9,4 a 9,5 manzanas por 1.000 ticks en las 6
  fotos, coman bien o mal solos): la corrida premia estar cerca cuando aparece, no buscar. S1, S4 y S5 comen solos entre
  un tercio y la mitad que el recolector, aun en el mapa de su foto. A pensar: menos agentes por manzana (un techo más
  bajo), o manzanas que esperen. PPO, que aprende de la energía de cada tick, aprende a moverse menos: lo que gasta en
  avanzar y girar en el examen baja de ~13 por 1.000 ticks a de 4,5 a 7,3, y comer en el examen baja desde el 100.000.
  Vive en ~265 sin llegar al techo de 400. El piloto de la fase 4: `techo=150`. **Corrido en la sesión 8 y elegido por
  Fer para la primera vuelta** (decisión 29, `--techo 150`): el examen del 200.000 y del 300.000 da 10,19 y 11,19
  manzanas, con más comida por cabeza y el mapa igual de talado. La tanda, en [AnalisisQA](../qa/AnalisisQA.md#eco-ppo-vuelta1).
  **Leída en la sesión 9:** comer sube en las 5 semillas (de 8,49 a 14,70 manzanas, contra de 4,16 a 6,61) y ya no baja
  después del primer tramo; no aprende a moverse menos (gasta de 7,7 a 13,4 por 1.000 ticks, contra de 4,5 a 7,3). El
  giro queda en el umbral (2 de 5). El techo en 150 sigue en la segunda vuelta. **En la segunda (sesión 11),** el giro
  no se movió (de 0,470 a 0,493; 0 de 5): Fer eligió diagnosticarlo antes de la tercera vuelta (decisión 32). **El
  diagnóstico (sesión 12):** no es la distancia ni la competencia por la manzana lejana, como se había pensado: lejos de
  los árboles gira ~0,60 a cualquier distancia, y lo que baja el giro es estar pegado a un árbol sin el hacha (el ítem de
  arriba, "Que esperar junto al árbol no pague en la corrida").

## Aparecido en el código de PPO — 2026-11-29

- [ ] **Una corrida de PPO más rápida.** Una de 3.000.000 de ticks tarda ~3,4 h (medido en la sesión 6 del spec [Un
  ecosistema que aprenda solo](../specs/active/ECOSISTEMA_SOLO.md), en [AnalisisQA](../qa/AnalisisQA.md#eco-ppo-codigo)):
  más de la mitad es la actualización (~8 ms por paso de 4.096 transiciones, en float64 y un hilo) y ~0,8 ms por tick es
  decidir con torch. Se puede bajar decidiendo en numpy o numba con los pesos del mundo y armando las distribuciones a
  mano en la actualización (sin `Categorical`). Cambia los CSV de PPO (otro orden de las sumas): entre tandas, nunca en
  medio de una comparación. Solo si las tandas de PPO se vuelven frecuentes (la fase 4).
