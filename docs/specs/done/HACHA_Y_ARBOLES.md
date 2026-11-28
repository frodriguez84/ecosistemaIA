# Spec: El hacha y los árboles

**Estado:** ✅ Implementado (2026-11-28). Talar, no aprendido: con un golpe por árbol (NG, la referencia vigente, con su `pesos=`) pasa el criterio en 5 de 5, pero la condicional no acompaña (golpean en todos lados); con 3 golpes (NU) y con el sensor al árbol (`SENSOR_ARBOL`, apagado por defecto), no pasa. La cadena se sostiene en las tres tandas, y `config.py` no cambia. QA APROBADO 9/9 ([QA](../../qa/AnalisisQA.md#qa-hacha-arboles)); decisiones cerradas con Fer el 2026-11-25
**Prioridad:** Alta — es el ítem que sigue en el [BACKLOG](../../product/BACKLOG.md), decidido con Fer el 2026-11-21
**Gate:** Ninguno (el spec anterior, [Que aprendan el puzzle solos](../done/PUZZLE_SOLOS.md), cerró el 2026-11-25)
**Bloquea:** nada
**Depende de:** [Que aprendan el puzzle solos](../done/PUZZLE_SOLOS.md) y su [referencia final](../done/PUZZLE_SOLOS.md#la-referencia-final) (NT, con su línea base NCB0), `mediciones/medir_puerta.py` y lo anotado en [mejoras futuras](../../product/mejoras_futuras.md#el-hacha-y-los-árboles-después-del-cofre--2026-11-21)

---

## Problema

La referencia final del spec anterior (NT) ya tala: de 30 a 96 árboles por semilla en las 150 generaciones (30 · 64 ·
96 · 91 · 80), y en las últimas 5, 0,6 · 0,8 · 1,0 · 0 · 0,6 por generación. Su línea base (NCB0), ninguno.

Ese cero no dice que la línea base no sepa talar. Los árboles se cortan solo cuando quedan 30 manzanas o menos sin comer
(`TREE_CUTTING_THRESHOLD`), y NCB0 come unas 0,4 manzanas por agente (24 de 70): el umbral nunca se abre. NT come una por
agente y lo abre, y cada corte suelta 20 manzanas que lo vuelven a cerrar. Hoy los árboles cortados miden sobre todo
cuánto come la población, y comer no se aprendió ([decisión 10](../done/PUZZLE_SOLOS.md#decisiones-cerradas) del spec
anterior).

Además, la red no ve ni el hacha ni los árboles: la brújula apunta a los pasos del puzzle, y el sensor 4 es la distancia
al obstáculo más cercano (paredes, árboles y casitas), sin dirección.

## Objetivo

Que el modo autónomo aprenda a talar, medido contra una línea base que también puede talar, sin que se rompa la cadena
del puzzle que ya se aprende (de la llave roja al cofre).

## Lo que pide talar hoy

Lo que dice el código el 2026-11-25, igual en los dos modos (lo llama `main.py` en cada tick, después de `act()`):

- **El hacha propia:** una por mapa, en un lugar nuevo en cada generación; se agarra por contacto, a menos de 30 px, y
  queda en el mapa para los demás (`world.check_axe_pickup`).
- **Golpear** (la quinta salida, > 0,5) a menos de 25 px de un árbol. La distancia se mide contra la **esquina de arriba
  a la izquierda** del árbol, no contra su centro (`world.process_tree_hit`): con el radio del agente (6 px), un árbol se
  golpea solo desde arriba o desde la izquierda. A las casitas se les mide el centro.
- **El umbral:** quedan 30 manzanas o menos sin comer (`world.update_tree_cutting_status`).
- **3 golpes,** con 120 ticks entre golpes al mismo árbol: más de 240 ticks contra el mismo árbol (la puerta de hierro
  pide 3 golpes con 90 entre uno y otro). El 3 es fijo en `world.py:35`: el `TREE_HITS_TO_CUT` de `config.py` (2) no lo
  lee nadie. Los golpes de varios agentes al mismo árbol se suman, y el corte es del que da el tercero.
- **Un corte frena a todos:** 30 ticks sin golpes a ningún árbol en todo el mapa. Y al que corta, 120 ticks sin poder
  golpear la puerta (y al que abre una puerta, sin poder golpear un árbol): comparten `last_tree_hit_tick`.
- **El pago:** 15 al fitness del que corta (`TREE_CUT_REWARD`, en `cut_rewards`) y 20 manzanas al azar en el mapa, para
  todos (`TREE_CUT_FOOD_REWARD`). En NT, con el fitness sin tope, el que abre el cofre suma 342 en total.
- **Lo que mide el CSV:** `arboles_cortados` por generación (el de `main.py`). No dice quién tiene el hacha, quién golpea
  un árbol ni quién corta.

## Qué NO es esta feature

- **Un paso más de la cadena:** talar va aparte (decisión 1). La brújula no apunta al hacha ni a los árboles.
- **Las casitas:** también piden el hacha, pero tienen su umbral (20), 4 golpes y su pago, y `arboles_cortados` no las
  cuenta. Se informan si aparecen.
- **Comer:** cerrado como no aprendido en el spec anterior. Se informa, sin criterio.
- **El modo guiado:** no se toca (su conducción ya lleva al árbol, con el hacha y poca comida).
- **Prender switches por defecto:** lo decide Fer, como siempre. `python main.py` sigue siendo la corrida de antes.
- **Las mecánicas nuevas** (ítem 6 del BACKLOG): no esperan a este spec ni entran en él.

## Decisiones cerradas

Con Fer, el 2026-11-25.

| # | Decisión |
|---|----------|
| 1 | **Talar va aparte de la cadena,** como hoy en el código: con el hacha propia y en cualquier etapa. Prueba algo nuevo: un segundo comportamiento que la brújula no guía. Si hace falta un sensor nuevo, cambia la red (hoy, 11 entradas). |
| 2 | **Sin el umbral de comida, sin código:** `TREE_CUTTING_THRESHOLD:9999` en el `pesos=` de la referencia y de su línea base. Los árboles se pueden cortar siempre: la línea base también puede talar, y talar deja de depender de cuánto se come. `config.py` no cambia: por defecto, el umbral sigue en 30. Las casitas mantienen el suyo. |
| 3 | **La referencia del spec,** NU: el comando de NT con el umbral fuera. Por semilla S, de 1 a 5: `python mediciones/medir_puerta.py . SALIDA S evolucion 150 acercarse deslizar fortalezas-moviles curriculo=30 sens-etapa0 sens-golpe cruce=0.2 pesos=FITNESS_ACERCARSE:40,FITNESS_EXPLORATION:0,FITNESS_ANTI_CIRCLE:0,HIT_ENERGY_COST:0,TREE_CUTTING_THRESHOLD:9999 hierro brujula-camino acercarse-camino fitness-sin-tope`, más el argumento que mide el hacha (decisión 6). **Su línea base, NUB0:** el comando de NCB0 con el mismo `pesos=`, es decir, `sin_evolucion`, sin `cruce=` ni `acercarse-camino` ni `fitness-sin-tope` (sin evolución no cambian lo que hacen). NCB0 no sirve: con el umbral fuera, los agentes sin evolución también hacen otra cosa. Es un cambio contra NT (decisión 8). Cuando un cambio pasa su criterio y Fer decide quedárselo, la corrida con ese cambio pasa a ser la referencia, con su comando en la bitácora. |
| 4 | **La cadena no se rompe:** en la tanda de la referencia y en la tanda donde talar pase, los pasos 2 a 6 (llave roja, puerta de madera, llave dorada, puerta de hierro y cofre) cumplen el criterio común contra la línea base de esa tanda. Un cambio que hace pasar talar y rompe la cadena no va a la referencia (le pasó a comer con la comida al doble). Si la cadena no pasa en NU, la sesión lo informa y Fer decide. |
| 5 | **"Talar aprendido"** es el criterio común ([decisión 5](../done/PUZZLE_SOLOS.md#decisiones-cerradas) del spec anterior) sobre `arboles_cortados`: en las generaciones 146 a 150, en **4 de 5 semillas** más árboles por generación que la línea base de la misma semilla, con un **tamaño mínimo** de 1 árbol por generación en promedio. **La medida independiente** (LEC-018): de los agentes que agarran el hacha, la proporción que corta al menos un árbol, en las mismas generaciones, por arriba de la de la línea base en 4 de 5 semillas. Separa cortar de agarrar el hacha: si talan más solo porque más agentes pasan por el hacha, no acompaña. Si la línea base no tiene agentes con hacha en la ventana, la medida se informa sin comparar (LEC-024). **La condicional** (sumada por Fer el 2026-11-26, Sesión 1, antes de lanzar): en la línea base casi nadie golpea un árbol, así que la medida anterior va a dar 0% y se cumple apenas NU corta algo. La condicional no da 0: de los agentes con el hacha que pasan a golpe de un árbol, por agente, la parte de esos ticks en que golpea menos la parte de todos sus ticks con el hacha en que golpea, NU por arriba de NUB0 en 4 de 5. Talar está aprendido si cumple el criterio y la condicional acompaña; la otra se lee al lado. La sesión escribe los números en AnalisisQA **antes de correr**. |
| 6 | **El hacha se informa, sin criterio:** en cada tanda, cuántos la agarran por generación y cuándo. Sirve para diagnosticar dónde se traba talar; no bloquea. Lo mide `medir_puerta.py` con un argumento nuevo que solo mide, como `hierro` y `sens-golpe`: por agente, cuándo agarra el hacha, los golpes que le contaron a un árbol, los árboles que cortó y los ticks con el hacha a distancia de golpe de un árbol. Con y sin el argumento, el CSV de `main.py` sale igual byte a byte. |
| 7 | **Las rarezas del árbol quedan como reglas del mundo** (el golpe medido a la esquina, los golpes compartidos con el corte para el tercero, la espera compartida con la puerta): se anotan, y cambian solo si el diagnóstico muestra que traban talar, de a una y con su switch. Lo único que se arregla de entrada: el código lee `TREE_HITS_TO_CUT`, puesto en 3, y el CSV sale igual byte a byte (LEC-010). |
| 8 | **Un cambio por vez** contra la referencia vigente (LEC-019), con el ciclo del spec anterior ([decisión 7](../done/PUZZLE_SOLOS.md#decisiones-cerradas)): medir en la referencia → si pasa, se anota; si no, diagnosticar dónde se traba (una medición) → un cambio → medirlo contra la referencia, con su criterio escrito antes. Un cambio que toca la simulación entra con un switch apagado por defecto y sus tests. Si cambia lo que hacen los agentes sin evolución (un sensor nuevo, por ejemplo: cambia la red), lleva su línea base propia, como NRB0. Lo que se puede hacer con argumentos de `medir_puerta.py` (`pesos=`, como el pago de talar), sin código. Candidatos, sin elegir: un sensor nuevo (al hacha, al árbol más cercano, si tiene el hacha), el pago de talar y las rarezas de la decisión 7. |
| 9 | **Lo que decide Fer:** qué cambio se prueba cuando hay más de uno, si un cambio que pasó queda en la referencia, prender switches por defecto y **cuándo se cierra el spec.** Si talar no pasa, cada vuelta termina con Fer decidiendo si sigue con otro cambio o cierra el paso como no aprendido, como con comer. Sin tope fijo de intentos. La sesión sugiere; no elige sola. |
| 10 | **Cada sesión deja lo de siempre:** su sección en AnalisisQA (criterio previo, resultados, lectura, qué sugiere y SHA-256 de los CSV), lo que aparezca fuera de alcance en mejoras futuras, su línea en el BACKLOG, el estado en la tabla de abajo y su entrada en la bitácora. |

## El sensor al árbol

El cambio que eligió Fer el 2026-11-27 después de la referencia (decisión 8): el diagnóstico de NU dice que lo que traba
talar es quedarse al lado del mismo árbol, y la red no ve los árboles. Diseñado en la Sesión 2, con las dos preguntas de
Fer contestadas antes del código (decisión 9); la del punto, dos veces (abajo).

| Qué | Cómo |
|-----|------|
| **Qué ve** | Dos entradas más, al final: el sensor 12, la dirección al árbol relativa al rumbo, en [−1, 1], como el 9; el 13, la distancia sobre la visión, hasta 1, como el 11. |
| **A qué punto** | **8 px afuera de la esquina de arriba a la izquierda, en diagonal** (`SENSOR_ARBOL_AFUERA`, Fer): adentro de la zona donde el golpe cuenta (a 11 px de la esquina) y fuera del tronco. Fer eligió primero la esquina, desde donde se mide el golpe (`process_tree_hit`) y adonde lleva la guía (`_find_nearest_cuttable_tree`), con un dato que la sesión dio mal: que deslizando se llegaba a golpe desde casi cualquier lado. El seguidor perfecto (abajo) mostró que no, y Fer cambió al punto de afuera. |
| **El seguidor perfecto** (LEC-025, antes de la tanda) | Un agente que sigue la dirección del sensor sin error, deslizando como `act()`, 400 pasos, en 40 mapas de verdad (semillas 1 a 5, generaciones 1 a 8, fortalezas móviles) desde el hacha y desde 40 puntos al azar de cada uno: ¿llega a menos de 25 px de la esquina de un árbol? **A la esquina, el 69%** (desde el hacha, 27 de 40): los que no llegan quedan pegados al tronco a la derecha o abajo, a 26-28 px de la esquina (462 de 500), porque deslizando hacia la esquina se converge a su altura contra el tronco. **Al centro, el 52%** (18 de 40). Afuera de la esquina: 4 px, 75%; **8 px, 95% (37 de 40)**; 12 px, 95%. Con 8 px, los pasos hasta llegar: mediana 19, p90 47. |
| **Cuándo** | **Solo con el hacha** (Fer): sin ella, dirección 0 y distancia 1, como el sensor de comida sin comida. Sin hacha, un árbol es un obstáculo, y eso ya lo da el sensor 4. |
| **Qué árbol** | El de ese punto más cercano (`_punto_del_arbol`), entre los que se pueden cortar en ese momento (`can_be_cut` y sin cortar), como la guía. En NU (el umbral en 9999), todos los que están en pie; con el umbral de siempre, ninguno hasta que quedan 30 manzanas. En línea recta, no por el camino: hay unos 40 árboles por mapa, y el más cercano suele estar a unos 70 px. Sin árbol, "lejos". |
| **La red** | 13 entradas con el switch, 11 sin él. `INPUT_SIZE` sigue en 11 (los sensores de siempre) y `SimulationConfig.entradas()` le suma 2 con el switch: la leen el agente y el AG al crear los cerebros, así da lo mismo prenderlo en `config.py`, con el flag o en un test. Apagado, la red y el azar son los de antes. |
| **El switch** | `SENSOR_ARBOL` (`config.py`, apagado), `--sensor-arbol` en `main.py` y `experimento.py`, `sensor-arbol` en `medir_puerta.py`; `_sensor_arbol` en el nombre del CSV de `main.py` (después de `_rebrota`), `arbol_` en el de `medir_puerta.py` (corto, por la ruta: LEC-026), la columna `sensor_arbol` en `agentes_*.csv` y `geometria_*.csv`, el panel, el boletín y el resumen del experimento. No es columna del CSV de `main.py`, como los otros. |
| **El guiado** | Común a los dos modos: con el switch, la red del guiado también tiene 13 entradas y ve el árbol. La guía no cambia (lee el sensor 10), pero la corrida sí, porque cambia la red. |
| **La línea base** | NSB0: NUB0 con el switch (decisión 8: cambia la red, así que cambia lo que hacen los agentes sin evolución). |
| **La medición** | Con `sensor-arbol`, `medir_puerta.py` recalcula aparte los sensores 12 y 13 en cada percepción y los compara con los que vio la red (lo distinto va a `MEDICION inconsistencias`); al final imprime cuántas percepciones con el hacha tuvieron el árbol a la vista (distancia < 1): prendido se ve (LEC-029). Fuera de la columna del switch, no agrega columnas. |

## Estado por paso

| Qué | Estado | Dónde |
|-----|--------|-------|
| La referencia (NU y NUB0) | ✅ Corrida el 2026-11-26 (Sesión 1), desde `011d387`; Fer la dejó como la referencia vigente | [la referencia sin el umbral](../../qa/AnalisisQA.md#hacha-referencia) |
| La cadena en NU (pasos 2 a 6, decisión 4) | ✅ Pasa: los cinco pasos, el cofre en 4 de 5 (la semilla 3, 0,4 por generación) | ídem |
| El hacha (se informa, decisión 6) | ✅ Medido: el 76% de los que tienen el hacha pasa al lado de un árbol y golpea, y solo 2 de 223 se quedan los 240 ticks que piden 3 golpes | ídem |
| Talar (decisión 5) | ❌ No pasa en NU: 0,56 árboles por generación, ninguna semilla llega a 1. Lo próximo, decidido por Fer: un sensor al árbol más cercano | ídem |
| El sensor al árbol (`SENSOR_ARBOL`) | ✅ Implementado y controlado (Sesión 2, 2026-11-27): apagado, las corridas de antes byte a byte; 9 tests; su seguidor perfecto llega el 95%. **Queda apagado por defecto** (Fer, 2026-11-27): no enseñó a talar | [arriba](#el-sensor-al-árbol) y [el sensor al árbol](../../qa/AnalisisQA.md#sensor-arbol) |
| La cadena en NS (decisión 4) | ✅ Pasa: los cinco pasos, la puerta de hierro y el cofre en 4 de 5 (la semilla 4, 0,4 y 0,2 por generación) | [el sensor al árbol](../../qa/AnalisisQA.md#sensor-arbol) |
| Talar en NS (decisión 5) | ❌ No pasa: 0 · 0 · 2,4 · 1,6 · 0,2 árboles por generación (2 de 5), y en toda la corrida cortan lo mismo que NU; la condicional, 0 de 5. Ven el árbol (89-94% de los ticks con el hacha) y casi nadie se queda los 240 ticks. NU sigue de referencia; lo próximo, decidido por Fer: `TREE_HITS_TO_CUT:1` contra NU (NG contra NGB0) | ídem |
| Un golpe por árbol (NG contra NGB0, `TREE_HITS_TO_CUT:1` en el `pesos=`) | ✅ Sesión 3 (2026-11-27): la tanda, desde `2ab5e15`, leída con el criterio y la **condicional al llegar** escritos antes de lanzar (el argumento `llegadas` de `medir_puerta.py`, que solo mide). **NG queda como la referencia vigente** (Fer, 2026-11-27), con su `pesos=`: `config.py` no cambia | [un golpe por árbol](../../qa/AnalisisQA.md#un-golpe) |
| La cadena en NG (decisión 4) | ✅ Pasa: los cinco pasos en 4 de 5 (la semilla 4 nunca armó la cadena: la puerta de madera, 0,4 por generación); el cofre, 10,76 por generación (NU, 14,52) | ídem |
| Talar en NG (decisión 5) | ✅ El criterio, 5 de 5: 1,6 · 4,6 · 3,2 · 1,6 · 6,8 árboles por generación (NGB0, 0,52). ❌ La condicional al llegar no acompaña (3 semillas comparables, ninguna llega a +0,10): talan porque golpean en todos lados (el 83% de sus ticks con el hacha) y un golpe alcanza. **Fer lo cierra así, "pasa, sin condicional"** (decisión 9): no es "aprendido" como lo define la decisión 5. En el cierre (2026-11-28), Fer confirmó que es **talar no aprendido** | ídem y [el QA](../../qa/AnalisisQA.md#qa-hacha-arboles) |

## Criterios de done (DoD)

- [x] La medición del hacha en `medir_puerta.py`, con un argumento que solo mide: el CSV de `main.py` sale igual byte a
      byte con y sin él. *(El argumento `hacha`, Sesión 1; 4 tests en `tests/test_arboles.py` y las cortas de
      [AnalisisQA](../../qa/AnalisisQA.md#hacha-referencia).)*
- [x] `TREE_HITS_TO_CUT` leído por el código, en 3, con el mismo CSV byte a byte. *(Sesión 1; 2 tests, y NT semilla 4, que
      corta, da el prefijo publicado byte a byte.)*
- [x] La referencia (NU) y su línea base (NUB0), corridas en las 5 semillas, con sus comandos en la bitácora y los SHA-256
      de sus CSV en AnalisisQA; la cadena (decisión 4) y el hacha (decisión 6), medidos en ellas. *(Sesión 1.)*
- [x] Talar cumple la decisión 5 en la referencia vigente, con la cadena cumpliendo la decisión 4 en la misma tanda; o
      Fer lo cierra como no aprendido (decisión 9), con sus mediciones en AnalisisQA. *(Ni lo uno ni lo otro al pie de
      la letra: en NG, la referencia vigente, cumple el criterio con la cadena, sin la condicional; Fer lo cerró así,
      "pasa, sin condicional", el 2026-11-27. En [un golpe por árbol](../../qa/AnalisisQA.md#un-golpe). En el cierre, el
      checker lo dio FAIL estricto, y Fer confirmó el 2026-11-28 que es la segunda rama: talar no aprendido como lo
      define la decisión 5. En [el QA](../../qa/AnalisisQA.md#qa-hacha-arboles).)*
- [x] Cada cambio a la simulación que hizo falta, con su switch apagado por defecto, sus tests y la decisión de Fer sobre
      si va por defecto. *(El sensor al árbol, `SENSOR_ARBOL`, con 9 tests: Fer lo dejó apagado. Un golpe por árbol no
      tocó la simulación: va en el `pesos=` de NG, y `config.py` no cambia, por decisión de Fer.)*
- [x] El README dice lo que hace el modo autónomo con el hacha y los árboles, con los números de la última tanda, y es
      verdad (incluido `TREE_HITS_TO_CUT`). *(Cierre, 2026-11-27: "Lo que aprende el modo autónomo" pasa a NG, con su
      comando, la cadena en 4 de 5 y talar "pasa, pero no está aprendido"; comer dice que sus números son de NT; el
      Sistema de Corte suma las esperas y lo que corre la referencia. Los valores por defecto no cambian.)*
- [x] Las rarezas que no se tocaron, anotadas en mejoras futuras. *(Anotadas en la Sesión 1, con una nueva: un golpe cuenta
      en varios árboles; revisadas contra NG al cerrar: no se tocó ninguna, y las dos esperas, medidas.)*

## QA manual (IDs propuestos)

| ID | Caso | Criterio |
|----|------|----------|
| HACHA-01 | La medición solo mide | El CSV de `main.py`, igual byte a byte con y sin el argumento nuevo de `medir_puerta.py` |
| HACHA-02 | `TREE_HITS_TO_CUT` | El código lo lee, en 3, y el CSV sale igual byte a byte |
| HACHA-03 | La referencia | NU y NUB0 en las 5 semillas, con sus SHA-256 en AnalisisQA |
| HACHA-04 | La cadena | Decisión 4: los pasos 2 a 6 en la tanda de la referencia y en la de talar |
| HACHA-05 | El hacha | Decisión 6: se informa, sin criterio |
| HACHA-06 | Talar | Decisión 5 en la referencia vigente, o cerrado por Fer (decisión 9) |
| HACHA-07 | Lo que dice el README | Los números del README sobre el hacha y los árboles son los de la última tanda |

## Herramientas y tiempos

- **Medir:** `mediciones/medir_puerta.py` (sus argumentos, en su docstring) y un script de análisis por medición en
  `mediciones/`. Las reglas para medir y comparar, en [OPERACIONES](../../operations/OPERACIONES.md#medir).
- **Tiempos:** una tanda de 150 generaciones tarda de ~1 h 30 min a ~2 h 30 min con 5 a 10 corridas a la vez (la corrida
  final de NT y NCB0, las 10 juntas, 2 h 17 min); no más de 10 a la vez, y se cuentan las líneas `MEDICION` (LEC-017).
- **Los CSV** quedan en `results/` (fuera del repo): lo que otra sesión necesita comparar deja su SHA-256 en AnalisisQA.

## Prompt de cada sesión

```
Ejecución de El hacha y los árboles.
Seguí el protocolo de sesión de docs/specs/active/HACHA_Y_ARBOLES.md:
leé la última entrada de la Bitácora de ejecución y tomá su "Próxima sesión".
```

## Bitácora de ejecución

### Sesión 0 — 2026-11-25 — El diseño

- **Hecho:** el spec, con las decisiones 1 a 10 cerradas con Fer. Dato que cambió el diseño: NT ya tala, y NCB0 no,
  porque nunca abre el umbral de comida (decisión 2).
- **Estados:** todo ⏳.
- **Desvíos del spec:** ninguno.
- **A medias o bloqueado:** nada.
- **Para verificar en producción:** N/A (no hay producción).
- **Próxima sesión:** el bloque 1, la referencia.
  1. Mover el spec a `active/` (`git mv`) y su fila en el manifiesto.
  2. Que el código lea `TREE_HITS_TO_CUT` en 3 (decisión 7) y el argumento que mide el hacha en `medir_puerta.py`
     (decisión 6). Se prueban con NT en una semilla y pocas generaciones: el CSV de `main.py` igual byte a byte antes y
     después del cambio, y con y sin el argumento. Tests de los dos.
  3. El criterio de la decisión 5 y el de la cadena (decisión 4), con sus números, en AnalisisQA, antes de correr.
  4. La tanda: NU y NUB0, 5 semillas cada una (10 corridas, ~1 h 30 min).
  5. Leer la cadena, el hacha y talar; los SHA-256 en AnalisisQA; Fer decide si NU es la referencia y qué sigue.

  **Trampas:** la línea base es NUB0, no NCB0 (sin el umbral, los agentes sin evolución también hacen otra cosa).
  `pesos=` pone el umbral en 9999.0 y el nombre del CSV lo lleva. Las casitas mantienen su umbral (20). Los golpes a
  un árbol se suman entre agentes: "cortó" es del que da el tercero, y la medición tiene que contar los dos.

### Sesión 1 — 2026-11-25 a 27 — Bloque 1: la referencia

- **Hecho** (todo en [la referencia sin el umbral](../../qa/AnalisisQA.md#hacha-referencia)):
  - el spec, a `active/` (con el manifiesto y el BACKLOG) y la memoria `spec-en-ejecucion`;
  - `TREE_HITS_TO_CUT` leído por `Tree.should_be_cut`, en 3 (decisión 7), con 2 tests que fallaron contra el código de
    antes;
  - el argumento `hacha` de `medir_puerta.py` (decisión 6), con la predicción de cada golpe y sus controles, y 4 tests;
  - los controles con corridas cortas: c9, b9, u9, ub9 y g7 dan byte a byte lo mismo antes y después; con `hacha`, el
    mismo CSV de `main.py`; NT semilla 4, 14 generaciones, que corta en la 9, 12, 13 y 14, da byte a byte el prefijo
    publicado con y sin `hacha`, y 0 inconsistencias con los cortes;
  - `mediciones/analizar_hacha.py`, probado: con la corrida final como NU y NUB0 da lo publicado, 0 errores;
  - el criterio en AnalisisQA, antes de lanzar; el README (`TREE_HITS_TO_CUT`), mejoras futuras (las rarezas, y
    `TREE_HITS_TO_CUT` sale de los parámetros que no mandan); la suite completa, 237 tests;
  - **la tanda,** desde `011d387` con el árbol limpio, las 10 a la vez, en `results/medicion_hacha_20261126/`: del
    2026-11-26 a las 21:02 a las 23:20 (2 h 18 min), con las 10 líneas `MEDICION inconsistencias=0 filas=9000`. Los
    comandos, por semilla S de 1 a 5:
    - **NU:** `python mediciones/medir_puerta.py . results/medicion_hacha_20261126 S evolucion 150 acercarse deslizar
      fortalezas-moviles curriculo=30 sens-etapa0 sens-golpe cruce=0.2
      pesos=FITNESS_ACERCARSE:40,FITNESS_EXPLORATION:0,FITNESS_ANTI_CIRCLE:0,HIT_ENERGY_COST:0,TREE_CUTTING_THRESHOLD:9999
      hierro brujula-camino acercarse-camino fitness-sin-tope hacha`;
    - **NUB0:** el mismo con `sin_evolucion` y sin `cruce=0.2`, `acercarse-camino` ni `fitness-sin-tope`;
  - la lectura, con los SHA-256 de los 30 CSV, en AnalisisQA; LEC-032 (abajo) y su regla en OPERACIONES.

  Commits: `011d387` (el código y el criterio, antes de lanzar) y el de cierre de esta sesión, confirmados por Fer.
- **Estados:** HACHA-01 y HACHA-02 ✅; HACHA-03 ✅ (NU y NUB0, con sus SHA-256); HACHA-04 ✅ en NU (los cinco pasos, el
  cofre en 4 de 5); HACHA-05 ✅ (el hacha, medida); **HACHA-06 ❌ en NU:** 0,6 · 0,4 · 0,8 · 0,2 · 0,8 árboles por
  generación en las 146-150 (NT, con el umbral, 0,60 en promedio), ninguna semilla llega a 1. Las dos medidas
  independientes no agregan: la (a) da 0% en NUB0, y la condicional "acompaña" por 1 a 3 agentes de NUB0 (LEC-032), y NU
  da alrededor de 0 en todas las ventanas: no golpea más al lado de un árbol que en general. **Dónde se traba:** el 76% de
  los que agarran el hacha pasa a golpe de un árbol y golpea ahí, pero solo 2 de 223 se quedan los más de 240 ticks que
  piden 3 golpes (la mediana, 28 ticks); los cortes se arman entre varios (11,6 golpes por corte). La red no ve los
  árboles.
- **Decidido por Fer (2026-11-27):** NU es la referencia vigente, con NUB0 de línea base; lo próximo es **un sensor al
  árbol más cercano** (decisión 8), con su switch y su línea base. Las otras opciones eran `TREE_HITS_TO_CUT` en 1 por
  `pesos=` (hace talar más fácil sin enseñarlo) y cerrar talar como no aprendido.
- **Decidido por Fer (2026-11-26):** sumar a la decisión 5 una medida condicional (con el hacha, cuánto más golpean al lado
  de un árbol que en general): la de la decisión 5 va a dar 0% en NUB0, donde casi nadie golpea un árbol, y no agregaría.
  Talar está aprendido si cumple el criterio y la condicional acompaña.
- **Desvíos del spec:**
  - **dos columnas más** en la medición (`ar_ticks` y `ar_ticks_golpe`), para la condicional; y las de diagnóstico que no
    pedía la decisión 6 (`ar_ticks_golpe_25`, los tres `ar_bloq_*`, `ar_casitas`, `ar_arboles`), que salen de la predicción;
  - **el control que corta:** las cortas no cortan ningún árbol (LEC-029), así que el de `TREE_HITS_TO_CUT` se hizo con NT
    semilla 4 contra el CSV publicado. El test de la medición tampoco ve cortes (alguno agarra el hacha y pasa cerca);
  - **una rareza nueva:** un golpe cuenta en varios árboles (mejoras futuras);
  - el `git mv` lo bloqueó una vez el clasificador de permisos; Fer pidió reintentarlo y pasó;
  - **una cuenta después de leer,** sin criterio y fuera del script: los ticks a golpe de cada agente con hacha y quiénes
    cortan, para el diagnóstico;
  - la sesión duró dos días: Fer contestó la pregunta de la medida al día siguiente.
- **A medias o bloqueado:** nada de esta sesión. El README todavía no dice lo que hace el autónomo con el hacha (DoD): va al
  final, con los números de la última tanda.
- **Para verificar en producción:** N/A.
- **Próxima sesión:** el sensor al árbol más cercano (decisión 8). Es código: con switch apagado por defecto, tests y su
  línea base (cambia la red). Puede llevar dos sesiones, como la brújula por el camino: una diseña, implementa y controla,
  y la tanda va en la siguiente si no entra.
  - **Primer paso:** `git status -sb` (limpio, con el commit de cierre de esta sesión) y `python -m pytest -q` (237).
  - **El diseño en este spec, antes del código** (una sección "El sensor al árbol", debajo de las decisiones), con las
    preguntas que son de Fer hechas antes de codear (decisión 9):
    - **qué ve:** la dirección (relativa al rumbo, en [−1, 1], como el sensor 9) y la distancia (sobre la visión, hasta 1,
      como el 11) al árbol sin cortar más cercano. **¿A la esquina o al centro?** El golpe cuenta contra la esquina de
      arriba a la izquierda (decisión 7): apuntando al centro, el agente puede quedar a más de 25 px de la esquina;
    - **cuándo:** solo con el hacha (sin ella, dirección 0 y distancia 1) o siempre y con una entrada más "tiene el
      hacha". Lo decide Fer;
    - **dónde:** `INPUT_SIZE` (`config.py:43`, hoy 11) y `perceive` (`advanced_agent.py:121-210`). **Las entradas nuevas
      van al final** (índices 11 y siguientes): `medir_puerta.py` lee los sensores por índice (`p[8]`, `p[10]`, en
      `sensibilidad` y `golpe`). **Apagado, la red sigue de 11 entradas:** `INPUT_SIZE` cambia solo con el switch, si no la
      creación de los cerebros consume otro azar y ninguna corrida es la de antes;
    - **el switch:** como los otros ocho (`config.py`, un flag de `main.py`, un argumento de `medir_puerta.py`, el nombre
      del CSV, el panel, el boletín y el resumen del experimento), común a los dos modos. Si cambia el guiado, se dice.
  - **Los tests,** como `tests/test_brujula_camino.py`: apagado no cambia nada; prendido, el sensor apunta al árbol que
    corresponde, pasa a "lejos" sin árbol o sin hacha, y la red tiene las entradas nuevas.
  - **Los controles de apagado,** antes y después del código, las 6 a la vez, en carpetas de `results/` de nombre corto,
    contra los SHA-256 de AnalisisQA #hacha-referencia. Con `P=pesos=FITNESS_ACERCARSE:40,FITNESS_EXPLORATION:0,FITNESS_ANTI_CIRCLE:0,HIT_ENERGY_COST:0`,
    `NT="acercarse deslizar fortalezas-moviles curriculo=30 sens-etapa0 sens-golpe cruce=0.2"` y `B0` igual sin
    `cruce=0.2`, y `python mediciones/medir_puerta.py . CARPETA/X` adelante:
    - c9: `5 evolucion 6 $NT $P hierro brujula-camino acercarse-camino fitness-sin-tope`;
    - b9: `5 sin_evolucion 6 $B0 $P hierro brujula-camino`;
    - u9 y ub9: c9 y b9 con `$P,TREE_CUTTING_THRESHOLD:9999`;
    - n4h (corta en la 9, 12, 13 y 14): `4 evolucion 14 $NT $P hierro brujula-camino acercarse-camino fitness-sin-tope
      hacha`; su `corrida_*.csv` es las primeras 14 filas del publicado de NT semilla 4 (`85bac7f4…`);
    - g7: `python main.py --sin-ventana --generaciones 3 --semilla 7 --csv CARPETA/g7.csv` (`2fe0604c…`).

    Y **prendido se ve** (LEC-029): la red con las entradas nuevas y el sensor distinto de "lejos" en algún tick.
  - **El criterio, antes de lanzar:** el de AnalisisQA #hacha-referencia, con NS (NU con el sensor) contra NSB0 (NUB0 con
    el sensor). **La condicional se vuelve a fijar con un mínimo de casos por semilla en la línea base** (LEC-032): en NUB0
    hubo 1 · 0 · 3 · 1 · 1 agentes con hacha al lado de un árbol en la ventana, así que con ese mínimo no compararía. Antes
    de fijarla, contar sus casos en las ventanas con más agentes (de 57 a 78 en NUB0), o elegir otra medida que no dependa
    de la línea base (la del agente contra sí mismo, en la misma generación).
  - **La tanda:** NS y NSB0 (los comandos de NU y NUB0 de arriba, con el argumento del switch), las 10 a la vez. Un script
    de bash, como el de OPERACIONES, que guarda `git rev-parse HEAD` y `git status --porcelain` en `commit.txt` (desde qué
    commit corrió, y con el árbol limpio), escribe `inicio.txt`, las larga con `python -u` y `&` (salida a
    `log_s{S}_{evolucion|sin_evolucion}.txt`), hace `wait` y escribe `fin.txt`. **La carpeta de salida, corta** (por ejemplo `results/hacha_s2/`): con el sufijo del switch en el nombre
    de los CSV, la de esta sesión pasaría los 260 caracteres (LEC-026; hoy, 252).
  - **Trampas:** la línea base del sensor es NSB0, no NUB0 (el sensor cambia la red); `TREE_CUTTING_THRESHOLD:9999` sigue
    en `pesos=`; el test de la medición tarda ~25 s y el de humo ~1 min (la suite, 2 min).

### Sesión 2 — 2026-11-27 — El sensor al árbol

- **Hecho** (todo en [el sensor al árbol](../../qa/AnalisisQA.md#sensor-arbol)):
  - **el diseño** ([arriba](#el-sensor-al-árbol)), con las preguntas de Fer antes del código: solo con el hacha; el punto,
    primero la esquina y después **8 px afuera de la esquina**, cuando el seguidor perfecto mostró que a la esquina se llega
    el 69% (LEC-033); la condicional de talar, **fijada otra vez** (al menos 10 agentes, +0,10 o más y más que NSB0 en las
    31-150 juntas: LEC-032);
  - **el código:** `SENSOR_ARBOL` y `SENSOR_ARBOL_AFUERA` en `config.py`, `SimulationConfig.entradas()` para crear los
    cerebros (agente y AG), `AdvancedAgent._punto_del_arbol` y los sensores 12 y 13 en `perceive`; `--sensor-arbol` en
    `main.py` y `experimento.py`; el panel, el boletín y el nombre del CSV; `sensor-arbol` en `medir_puerta.py`, que
    recalcula los dos sensores en cada percepción y cuenta las percepciones con el árbol a la vista;
  - **9 tests** en `tests/test_sensor_arbol.py`, controlados con tres sensores rotos a propósito; la suite, 246;
  - **los controles:** apagado, c9, b9, u9, ub9, n4h y g7 dan byte a byte lo mismo con el código de antes y con el nuevo,
    y lo publicado; prendido, s9 y sb9 con la red de 13 y el árbol a la vista, 0 inconsistencias;
  - el criterio en AnalisisQA, antes de lanzar; el README, el `CLAUDE.md` (nueve switches; los cerebros con `entradas()`),
    el BACKLOG, mejoras futuras (la guía del guiado lleva a la esquina), OPERACIONES y LEC-033;
  - **la tanda,** desde `0a62763` con el árbol limpio, las 10 a la vez, en `results/hacha_s2/`, lanzada el 2026-11-27 a
    las 10:44:58. Los comandos, en AnalisisQA: los de NU y NUB0 de la Sesión 1 con `sensor-arbol` y la carpeta nueva;
  - `mediciones/analizar_sensor_arbol.py`, para leerla: con la tanda de la referencia como NS y NSB0 da lo publicado y la
    condicional nueva aplicada a NU (1 de 5), 0 errores.

  Commits: `0a62763` (el código y el criterio, antes de lanzar) y el de cierre de esta sesión, confirmados por Fer.
- **Estados:** el sensor al árbol, 🔄 implementado y controlado; HACHA-04 y HACHA-06 para NS, ⏳ hasta leer la tanda.
- **Desvíos del spec:**
  - **el punto cambió** después de la primera respuesta de Fer: la sesión le dio un dato de geometría razonado, que el
    seguidor perfecto desmintió (LEC-033). El seguidor no estaba en el plan de la sesión: lo pide LEC-025;
  - `INPUT_SIZE` no cambia: los cerebros se crean con `entradas()`, porque los tests llaman a `main._simular` sin pasar
    por los flags de `main()`;
  - el control de los sensores de `medir_puerta.py` va atado a `sensor-arbol`, no a `hacha`: la percepción se borra en
    `act()`, antes de `_try_cut_tree`;
  - un script nuevo, `analizar_sensor_arbol.py`, en lugar de extender `analizar_hacha.py`: así no se toca el que dio lo
    publicado. Suma una columna al diagnóstico: de los que tienen el hacha, cuántos pasan más de 240 ticks a golpe de un
    árbol (en NU, 2 de 223 en la ventana).
- **A medias o bloqueado:** la lectura de la tanda (termina hacia las 13:05 del 2026-11-27).
- **Para verificar en producción:** N/A.
- **Próxima sesión:** leer la tanda del sensor.
  1. `git status -sb` (limpio, con el commit de cierre de esta sesión). Que la tanda terminó: existe `results/hacha_s2/fin.txt`
     (si no, esperarlo en segundo plano); `commit.txt` dice `0a62763…` y nada más (el árbol limpio); `grep -c "MEDICION
     inconsistencias=0 filas=9000" results/hacha_s2/log_*.txt` da 1 en cada uno de los 10 logs (LEC-017).
  2. El control del script, antes de leer: `python mediciones/analizar_sensor_arbol.py results/medicion_hacha_20261126
     results/medicion_hacha_20261126` da `errores: 0`.
  3. **Antes de leer:** `python mediciones/analizar_sensor_arbol.py results/hacha_s2 results/medicion_hacha_20261126
     conteo`. Los casos y los controles van a AnalisisQA #sensor-arbol, en "Antes de leer", con `errores: 0`. Si una
     semilla de NS tiene menos de 10 agentes a golpe de un árbol en la ventana, la condicional no se compara en esa
     semilla: se anota antes de leer.
  4. **Leer:** el mismo comando sin `conteo`, con la salida a `results/hacha_s2/analisis.txt`. En AnalisisQA: cómo se
     corrió (las horas de `inicio.txt`, `fin.txt` y los logs), los resultados (talar, la de la decisión 5, la condicional y
     los cinco pasos de la cadena), la lectura (el hacha: ¿se quedan más de 240 ticks?, ¿cuántos cortes por generación, y
     de quién?), qué sugiere y los SHA-256 de los 30 CSV.
  5. Fer decide (decisión 9): si talar pasa con la cadena, si NS queda como la referencia; si no, el próximo cambio de la
     decisión 8 o cerrar talar como no aprendido.
  6. Al cerrar: los estados (HACHA-04 y HACHA-06 en NS, la tabla de arriba), el BACKLOG, la bitácora y el commit con Fer.

  **Trampas:** la línea base de NS es NSB0, no NUB0; la condicional es la nueva (la de `analizar_sensor_arbol.py`, no la
  de `analizar_hacha.py`); el script necesita la carpeta de la referencia, `results/medicion_hacha_20261126/`, que está
  fuera del repo (si falta, se regenera desde `011d387` con los comandos de la Sesión 1, 2 h 18 min).

### Sesión 2 (continuación) — 2026-11-27 — La lectura del sensor

- **Hecho** (en [el sensor al árbol](../../qa/AnalisisQA.md#sensor-arbol)):
  - **la tanda** terminó a las 13:27:07 (2 h 42 min): las 10 con `MEDICION inconsistencias=0 filas=9000` y la red de 13.
    El control del script con la referencia, 0 errores. El conteo, anotado antes de leer: la condicional se compara en 3
    semillas, así que no podía acompañar en 4 de 5;
  - **la lectura,** con los SHA-256 de los 30 CSV:
    - **talar no pasa** (2 de 5): la 3 y la 4 llegan a 1 árbol por generación, pero en toda la corrida NS corta lo mismo
      que NU (438 contra 476);
    - **la condicional,** 0 de 5;
    - **la cadena pasa,** con la puerta de hierro y el cofre en 4 de 5;
    - **el sensor descarta que falte información:** ven el árbol en el 89-94% de los ticks con el hacha, y casi nadie se
      queda los 240 ticks;
  - **decidido por Fer:** NU sigue de referencia, el sensor queda apagado por defecto, y lo próximo es
    `TREE_HITS_TO_CUT:1` contra NU.

  Commit: el de esta lectura, confirmado por Fer.
- **Estados:** el sensor al árbol, ✅ (apagado por defecto); HACHA-04 ✅ en NS; HACHA-06 ❌ en NS.
- **Desvíos del spec:**
  - el script de lectura, ya anotado arriba (en AnalisisQA decía `analizar_hacha.py` extendido; corregido);
  - los porcentajes de golpear: la referencia publicó los de `ENERGIA_GOLPE` (todos los agentes, toda la corrida). La
    lectura da esos y, aparte, los de los agentes con el hacha en la ventana, con la misma cuenta para NU.
- **A medias o bloqueado:** nada.
- **Para verificar en producción:** N/A.
- **Próxima sesión:** un golpe por árbol, **NG contra NGB0** (NU y NUB0 con `TREE_HITS_TO_CUT:1`), sin código en la
  simulación.
  1. `git status -sb`: limpio, con el commit de esta lectura.
  2. **Antes de preguntarle a Fer,** mirar en el código qué cambia con un golpe para lo que se mide:
     - qué queda de un árbol cortado y si vuelve;
     - qué cuentan `ar_ticks_25` y `ar_ticks_golpe_25` (¿solo árboles que se pueden cortar?);
     - si la condicional sigue diciendo algo cuando el árbol cae al primer golpe.

     Con eso, y con los casos de NUB0 en las 31-150 (49 · 49 · 72 · 56 · 50, LEC-024), preguntarle a Fer por la
     condicional (LEC-032) y por qué reemplaza a "más de 240 ticks a golpe" en el diagnóstico. Talar y la cadena llevan el
     criterio de siempre (las decisiones 5 y 4, contra NGB0).
  3. **Control corto, prendido se ve** (LEC-029): u9h, NU semilla 5, 6 generaciones (`python mediciones/medir_puerta.py .
     SALIDA 5 evolucion 6 acercarse deslizar fortalezas-moviles curriculo=30 sens-etapa0 sens-golpe cruce=0.2
     pesos=FITNESS_ACERCARSE:40,FITNESS_EXPLORATION:0,FITNESS_ANTI_CIRCLE:0,HIT_ENERGY_COST:0,TREE_CUTTING_THRESHOLD:9999
     hierro brujula-camino acercarse-camino fitness-sin-tope hacha`, con `SALIDA` dentro de `results/`), con y sin
     `,TREE_HITS_TO_CUT:1` al final del `pesos=`. Con 3 golpes da 11 golpes contados y ningún corte ([la
     referencia](../../qa/AnalisisQA.md#hacha-referencia)): con uno tiene que cortar, así que cambia `arboles_cortados`.
     En el log, el `pesos` tiene que decir `TREE_HITS_TO_CUT:1`; `ar_cortes` lee
     `SimulationConfig.TREE_HITS_TO_CUT` (`medir_puerta.py`, línea 580), así que los cortes de cada uno tienen que seguir
     sumando `arboles_cortados`. Apagado no hace falta: no cambia código.
  4. **El script de lectura,** antes de lanzar: el de `analizar_sensor_arbol.py`, con los nombres de NG y NGB0. Esos
     nombres son los de NU y NUB0 con `-TREE_HITS_TO_CUT1` después de `TREE_CUTTING_THRESHOLD9999`. Van sin los controles
     del sensor, y con la condicional y el diagnóstico que decida Fer. Probado con la referencia como NG y NGB0: da lo
     publicado, 0 errores.
  5. **El criterio en AnalisisQA, antes de lanzar** (una sección nueva, `#un-golpe`), con los comandos (los de NS y NSB0
     están en el "Diseño" de [el sensor al árbol](../../qa/AnalisisQA.md#sensor-arbol)):
     - NG, por semilla S: el de NS sin `sensor-arbol`, con `,TREE_HITS_TO_CUT:1` al final del `pesos=` y la salida en
       `results/hacha_s3`;
     - NGB0: el de NSB0, igual.
     - La ruta más larga en `results/hacha_s3/` da 255 caracteres (calculado hoy; LEC-026): volver a medirla.
  6. **Commit con Fer y lanzar desde ese commit, con el árbol limpio.** Lo hace un script como el de esta sesión:
     - escribe `inicio.txt` y `commit.txt` (el `git rev-parse HEAD` y el `git status --porcelain`);
     - larga las 10 corridas con `python -u` y `&`, hace `wait` y escribe `fin.txt`.

     Unas 2 h 20 a 2 h 40.
  7. **Leer** como esta vez: el control del script, el conteo antes de leer, la lectura y los SHA-256. Fer decide
     (decisión 9). Si pasa: ¿la regla de un golpe queda? Cambia el puzzle y va al README. Si no pasa: otro cambio o
     cerrar talar.

  **Trampas:**
  - la línea base es NGB0, no NUB0: un golpe también le cambia el mundo a la línea base;
  - `TREE_HITS_TO_CUT:1` va al final del `pesos=`, así el nombre del archivo es el previsto;
  - la carpeta de la referencia, `results/medicion_hacha_20261126/`, tiene que existir (si falta, se regenera desde
    `011d387`, 2 h 18 min);
  - lo previsible (que pase porque ya golpean en todos lados) está escrito en AnalisisQA antes de medir: no es aprendizaje
    de quedarse.

### Sesión 3 — 2026-11-27 — Un golpe por árbol

- **Hecho** (todo en [un golpe por árbol](../../qa/AnalisisQA.md#un-golpe)):
  - **lo que cambia con un golpe, mirado en el código antes de preguntar:** el árbol cae con el golpe que le cuenta, queda
    como tronco y no vuelve en la generación; `ar_ticks_25` cuenta los árboles en pie, así que la pasada a golpe de un
    árbol termina en el tick en que golpea. Eso le mueve la condicional de la Sesión 2 sin aprendizaje: **medido con un
    modelo** antes de preguntar (LEC-033), da de −0,245 a +0,074 según golpeen al azar o en rachas (con 3 golpes, ±0,01).
    La del tick en que llegan, de −0,010 a +0,011;
  - **decidido por Fer:** la **condicional al llegar** (por agente, la parte de sus llegadas a golpe de un árbol en que
    golpea, menos la de todos sus ticks con el hacha; el mismo umbral de la Sesión 2, con al menos 10 agentes también en
    NGB0), y en el diagnóstico, **el embudo y los frenos** en lugar de "más de 240 ticks a golpe";
  - **el control corto** (u9h y g9h, NU semilla 5, 6 generaciones, con 3 golpes y con 1): con 3, 11 golpes y ningún corte,
    como la referencia; con 1, 3 cortes, cada golpe contado corta uno, 0 inconsistencias;
  - **el argumento `llegadas`** de `medir_puerta.py` (va con `hacha`, solo mide: `ar_llegadas` y `ar_llegadas_golpe`), con
    3 tests (la suite, 249) y sus controles: sin el argumento, los CSV byte a byte iguales que con el código de antes;
  - **`mediciones/analizar_un_golpe.py`**, probado con la referencia (lo publicado, 0 errores) y con un par corto de un
    golpe (encontró un error con la base vacía, corregido antes de lanzar);
  - el criterio en AnalisisQA, antes de lanzar; el BACKLOG; mejoras futuras (la brújula por el camino no ve los árboles
    cortados);
  - **la tanda,** desde `2ab5e15` con el árbol limpio, las 10 a la vez, en `results/hacha_s3/`, lanzada el 2026-11-27 a
    las 16:00:12. Los comandos, en AnalisisQA: NG y NGB0 son los de NU y NUB0 con `,TREE_HITS_TO_CUT:1` al final del
    `pesos=`, `llegadas` después de `hacha` y la carpeta nueva.

  Commits: `2ab5e15` (el código y el criterio, antes de lanzar) y el de esta entrada, confirmados por Fer.
- **Estados:** un golpe por árbol, 🔄 lanzada; HACHA-04 y HACHA-06 en NG, ⏳ hasta leer la tanda.
- **Desvíos del spec:**
  - **la condicional cambió otra vez,** y la nueva pide código de medición (`llegadas`), que la "Próxima sesión" no
    preveía: con un golpe, la de la Sesión 2 tiene sesgo;
  - **el diagnóstico:** el embudo y los frenos reemplazan a "más de 240 ticks a golpe", que con un golpe no diagnostica;
  - el modelo del sesgo no se commiteó, como el seguidor de la Sesión 2: queda descrito en AnalisisQA, con sus parámetros;
  - `pesos=` pone `TREE_HITS_TO_CUT` en 1.0, un float: `hit_count >= 1.0` corta igual (g9h lo muestra), y el nombre del
    archivo dice `TREE_HITS_TO_CUT1`.
- **A medias o bloqueado:** la lectura de la tanda (termina hacia las 18:30 o 18:45 del 2026-11-27).
- **Para verificar en producción:** N/A.
- **Próxima sesión:** leer la tanda de un golpe.
  1. `git status -sb` (limpio, con el commit de esta entrada). Que la tanda terminó: existe `results/hacha_s3/fin.txt` (si
     no, esperarlo en segundo plano); `commit.txt` dice `2ab5e15…` y nada más (el árbol limpio); `grep -c "MEDICION
     inconsistencias=0 filas=9000" results/hacha_s3/log_*.txt` da 1 en cada uno de los 10 logs (LEC-017).
  2. El control del script, antes de leer: `python mediciones/analizar_un_golpe.py results/medicion_hacha_20261126
     results/medicion_hacha_20261126` da `errores: 0`.
  3. **Antes de leer:** `python mediciones/analizar_un_golpe.py results/hacha_s3 results/medicion_hacha_20261126 conteo`.
     Los casos y los controles van a AnalisisQA #un-golpe, en "Antes de leer", con `errores: 0`. Una semilla con menos de
     10 agentes que llegan a golpe de un árbol, en NG en la ventana o en NGB0 en las 31-150, no compara la condicional:
     se anota antes de leer.
  4. **Leer:** el mismo comando sin `conteo`, con la salida a `results/hacha_s3/analisis.txt`. En AnalisisQA: cómo se
     corrió (las horas de `inicio.txt`, `fin.txt` y los logs), los resultados (talar, la de la decisión 5, la condicional al
     llegar y los cinco pasos de la cadena), la lectura (el embudo y los frenos, los golpes a las puertas frenados por un
     corte, la condicional de la Sesión 2 con su sesgo, NG contra NU), qué sugiere y los SHA-256 de los 30 CSV.
  5. Fer decide (decisión 9). Si talar pasa con la condicional y con la cadena: ¿la regla de un golpe y NG quedan como la
     referencia? Cambia el puzzle: va al README y a `TREE_HITS_TO_CUT` de `config.py`. Si pasa sin la condicional (lo
     previsible): ¿la regla queda y talar se cierra así? Si no pasa: otro cambio o cerrar talar como no aprendido.
  6. Al cerrar: los estados (la fila de un golpe en la tabla de arriba, HACHA-04 y HACHA-06 en NG), el BACKLOG, la
     bitácora y el commit con Fer.

  **Trampas:**
  - la línea base es NGB0, no NUB0;
  - la condicional del criterio es la de llegar (`al_llegar`); la de la Sesión 2 se informa, con su sesgo;
  - el script necesita la carpeta de la referencia, `results/medicion_hacha_20261126/`, que está fuera del repo (si falta,
    se regenera desde `011d387` con los comandos de la Sesión 1, 2 h 18 min);
  - los CSV de NG y NGB0 llevan `-TREE_HITS_TO_CUT1` en el nombre, y su `pesos` termina en `TREE_HITS_TO_CUT:1` (el
    control lo mira).

### Sesión 3 (continuación) — 2026-11-27 — La lectura de un golpe

- **Hecho** (en [un golpe por árbol](../../qa/AnalisisQA.md#un-golpe)):
  - **la tanda** terminó a las 18:49:54 (2 h 50 min): las 10 con `MEDICION inconsistencias=0 filas=9000` y la red de 11;
    `commit.txt`, `2ab5e15` con el árbol limpio. El control del script con la referencia, 0 errores. El conteo, anotado
    antes de leer: la condicional al llegar se compara en 3 semillas (la 1 y la 4 no llegan a 10 agentes), así que no
    podía acompañar en 4 de 5;
  - **la lectura,** con los SHA-256 de los 30 CSV:
    - **talar pasa el criterio en 5 de 5:** 3,56 árboles por generación en la ventana (NGB0, 0,52; NU, 0,56); en toda la
      corrida, 3.021 árboles, seis veces los de NU. NGB0 llega a 1,0 en la semilla 3 (el aviso del criterio);
    - **la condicional al llegar no acompaña:** +0,041, +0,000 y +0,021 en las comparables;
    - **golpean en todos lados, y cada vez más** (medido aparte con los `agentes_*.csv`): los que tienen el hacha golpean
      del 47% de sus ticks en las 1-30 al 86% en las 121-145, y al llegar a un árbol lo mismo; NGB0, del 31 al 42%. NU
      golpeaba casi igual y no talaba: la traba era la regla. De los que golpean al lado de un árbol, NG corta el 91% y NU
      el 9%;
    - **la cadena pasa,** los cinco pasos en 4 de 5 (la semilla 4 nunca la armó), algo debajo de NU; los golpes a la
      puerta de madera frenados por un corte, en la ventana, unas 8 veces los de NU, sin medir cuánto le cuestan;
  - **decidido por Fer:** la regla de un golpe queda y talar se cierra como **"pasa, sin condicional"**. NG pasa a ser la
    referencia vigente, con NGB0 de línea base, **con su `pesos=` y sin tocar `config.py`** (el modo guiado con un golpe
    no se midió). **El comando de la referencia** (decisión 3), por semilla S: `python mediciones/medir_puerta.py .
    SALIDA S evolucion 150 acercarse deslizar fortalezas-moviles curriculo=30 sens-etapa0 sens-golpe cruce=0.2
    pesos=FITNESS_ACERCARSE:40,FITNESS_EXPLORATION:0,FITNESS_ANTI_CIRCLE:0,HIT_ENERGY_COST:0,TREE_CUTTING_THRESHOLD:9999,TREE_HITS_TO_CUT:1
    hierro brujula-camino acercarse-camino fitness-sin-tope hacha llegadas`; NGB0, el mismo con `sin_evolucion` y sin
    `cruce=0.2`, `acercarse-camino` ni `fitness-sin-tope`.

  Commit: el de esta lectura, confirmado por Fer.
- **Estados:** un golpe por árbol, ✅ (NG, la referencia vigente); HACHA-04 ✅ en NG; HACHA-06 en NG, el criterio ✅ y la
  condicional ❌: cerrado por Fer como "pasa, sin condicional". En el DoD, talar y los cambios a la simulación, ✅; quedan
  el README y las rarezas.
- **Desvíos del spec:**
  - **talar cierra por un camino que la decisión 5 no tenía:** ni "aprendido" (le falta la condicional) ni "no
    aprendido". Fer lo cerró como "pasa, sin condicional" (decisión 9);
  - **la referencia vigente no está en `config.py`:** el spec decía que una regla nueva iba al README y a
    `TREE_HITS_TO_CUT`; Fer eligió dejarla en el `pesos=`, como el umbral (decisión 2);
  - los porcentajes de golpear se midieron con un script del scratchpad, sin commitear (la cuenta está descrita en
    AnalisisQA, y da para NU los números publicados).
- **A medias o bloqueado:** nada.
- **Para verificar en producción:** N/A.
- **Próxima sesión:** el cierre del spec.
  1. `git status -sb`: limpio, con el commit de esta lectura.
  2. **El README** (HACHA-07; los números, de [un golpe por árbol](../../qa/AnalisisQA.md#un-golpe), "Resultados" y
     "Lectura"):
     - **"Lo que aprende el modo autónomo"** pasa a NG, la referencia vigente: su comando (el de arriba, con la salida en
       `results/referencia`), la tabla de la cadena con los números de NG y su semilla más baja de cada paso, y talar:
       pasa el criterio (3,56 árboles por generación, contra 0,52 sin evolución) sin la condicional, porque golpean en
       todos lados (el 83% de sus ticks con el hacha) y un golpe alcanza. "Para verla con ventana" pasa de seis valores
       de `config.py` a ocho (más `TREE_CUTTING_THRESHOLD` 9999 y `TREE_HITS_TO_CUT` 1);
     - **"Lo que no aprende: comer"** sigue con los números de su medición, que es de NT: decir de qué tanda son;
     - **el Sistema de Corte:** los valores por defecto no cambian (30 manzanas, 3 golpes); sumar que la referencia del
       modo autónomo corre con el umbral en 9999 y un golpe (`pesos=`), y que con un golpe cada golpe corta un árbol;
     - control: cada número del README que habla del hacha, de los árboles o de la cadena se busca en AnalisisQA.
  3. **Las rarezas en mejoras futuras** (la sección del hacha y los árboles): se revisan contra NG. Con un golpe, "un golpe
     cuenta en varios árboles" y "los golpes compartidos para el tercero" no pasan; la espera compartida con la puerta sí
     se midió (37 golpes por generación a la puerta de madera frenados por un corte, en la ventana): anotarlo ahí.
  4. **`/close-spec docs/specs/active/HACHA_Y_ARBOLES.md`:** el QA de HACHA-01 a 07 con `/qa-spec`, SPECS_ARCHIVO, el
     estado, `git mv` a `done/`, el manifiesto, el BACKLOG ✅, el stub y las lecciones si hay. Borrar la memoria del spec
     en ejecución y actualizar la del estado del proyecto.
  5. El commit con Fer.

  **Trampas:**
  - `config.py` no cambia (Fer): `TREE_HITS_TO_CUT` sigue en 3 y el test que lo pide se queda;
  - los números de la cadena de NG no son los de NT ni los de NU: cada número del README dice de qué tanda es;
  - el README dice hoy que la cadena pasa "en las 5 semillas" (NT): NG la pasa en 4 de 5 (la semilla 4 no la armó), y
    "la semilla más baja de cada paso" da 0 desde la puerta de madera: decirlo así;
  - QA bloqueado, no se cierra: si `/qa-spec` no aprueba, se arregla y se vuelve a correr.

### Sesión 4 — 2026-11-27 a 28 — El cierre

- **Hecho:**
  - **el README** (HACHA-07):
    - "Lo que aprende el modo autónomo" pasa a NG, la referencia vigente: su comando, con `hacha llegadas` y la salida en
      `results/referencia` (la ruta más larga, 257 caracteres con el repo en `C:\Fer\EcosistemaEvolutivo`), los ocho
      valores de `config.py` y la tabla de la cadena, en 4 de 5, con la semilla 4 aparte;
    - talar: "pasa, pero no está aprendido";
    - comer dice que sus números son de NT;
    - el Sistema de Corte suma las esperas y lo que corre la referencia; los valores por defecto no cambian;
  - **las rarezas,** revisadas contra NG en mejoras futuras. No se tocó ninguna: con un golpe, dos no pasan, y las
    esperas, medidas;
  - **`/close-spec`:** el QA, con cuatro checkers, APROBADO 9/9 ([QA](../../qa/AnalisisQA.md#qa-hacha-arboles)). Además:
    SPECS_ARCHIVO, el estado, el spec a `done/` con su stub, el manifiesto, el BACKLOG, los links a `done/` y LEC-034.

  Commit: el de cierre, confirmado por Fer.
- **Estados:** HACHA-07 ✅; HACHA-06 ✅: talar, no aprendido (Fer, en el cierre). El spec, ✅ Implementado.
- **Decidido por Fer (2026-11-28):** "pasa, sin condicional" es talar no aprendido como lo define la decisión 5, la segunda
  rama del DoD. La sesión lo preguntó cuando el checker lo dio FAIL estricto.
- **Desvíos del spec:**
  - dos frases del README que el checker encontró exageradas, corregidas antes de aprobar (la semilla 4 y el sensor);
  - los links `.md` a `active/` pasan a `done/`; los docstrings de `mediciones/` y `tests/` quedan con la ruta vieja,
    como en el cierre anterior: los redirige el stub.
- **A medias o bloqueado:** nada.
- **Para verificar en producción:** N/A.
- **Próxima sesión:** ninguna: el spec está cerrado. Lo que sigue lo elige Fer en el BACKLOG (las mecánicas nuevas o el
  mapa más natural).
