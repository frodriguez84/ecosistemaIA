# Lecciones aprendidas — Ecosistema Evolutivo IA

Qué salió mal, cómo se descubrió y qué regla deja. Una entrada por lección, la más nueva arriba.
La regla, además, va donde se aplica (CLAUDE.md, el spec o el código).

---

## LEC-044 — 2026-12-03 — Un factor que va con otro se lleva su efecto: cruzarlos antes de elegir la rama

**Qué pasó.** En la sesión 12 de Un ecosistema que aprenda solo, el diagnóstico del giro anotó, en cada tick del examen
con una manzana a un costado, la distancia de la manzana, si había un árbol más cerca, si tenía el hacha y otras cosas,
con las ramas de cada pregunta escritas antes de medir. La tabla por distancia era clara: PPO giraba hacia la manzana
0,59 a menos de 50 px y 0,33 de 100 a 150, lo mismo que el cerebro al azar, y tenía su rama ("va solo por lo cercano":
la competencia de la corrida). La tabla del árbol también: con un árbol más cerca que la manzana giraba 0,39, y sin él,
0,62. Cruzadas, la respuesta fue otra: sin un árbol más cerca giraba ~0,60 a cualquier distancia, y pegado a un árbol,
hacia la manzana lejana, como el azar. El 88% de los ticks con la manzana lejos tenían un árbol antes: la distancia se
llevaba el efecto del árbol. Leída sola, la primera tabla habría mandado la tercera vuelta a la competencia.

**Regla.** En un diagnóstico que anota varios factores por caso, antes de elegir la rama de uno se lo cruza con los
otros: qué parte de cada tramo tiene el otro factor, y el efecto dentro de cada tramo del otro. Si dentro de los tramos
del otro el efecto desaparece, la causa es el otro. Aplicada en [`OPERACIONES.md`](OPERACIONES.md) § Medir.

## LEC-043 — 2026-11-30 — Lo que git escribe en la copia de trabajo vuelve en CRLF

**Qué pasó.** En la sesión 10 de Un ecosistema que aprenda solo, para ver que el test nuevo del examen pudiera fallar,
se sacó el cambio de `src/eco/examen.py` con `git stash push -- src/eco/examen.py` y se lo devolvió con `git stash pop`.
Con `core.autocrlf=true`, git escribe la copia de trabajo en CRLF: el archivo, LF como el resto de `src/eco/`, volvió
entero en CRLF. `git diff` no lo mostraba (normaliza los dos lados), y el test pasaba igual. Lo mostraron el aviso de git
("LF will be replaced by CRLF") y `file`. Se lo devolvió a LF por bytes y se contaron sus finales.

**Regla.** Después de que git escriba un archivo en la copia de trabajo (`stash pop`, `checkout`, `restore`), contar sus
finales de línea por bytes y devolverle los que tenía (LEC-027). Para ver si un test puede fallar sin cambiar los
finales, sacar el cambio con un Edit y volver a ponerlo. Aplicada en [`OPERACIONES.md`](OPERACIONES.md) § Editar
archivos.

## LEC-042 — 2026-11-30 — Con la medida en el umbral, la rama la decide la ventana que se lee

**Qué pasó.** En la sesión 9 de Un ecosistema que aprenda solo, la primera vuelta de PPO (el techo en 150) se leyó con
el criterio en sus 3 últimos exámenes: el giro hacia la manzana llegó al 0,50 en 2 de 5 semillas (de 0,467 a 0,514), y
comer quedó "No aprendido". En las 9 ventanas anteriores de 3 exámenes seguidos, el giro llegaba al 0,50 en 0 a 4
semillas según la ventana (en 4 de 5, solo en la del 2.400.000 al 2.600.000), con un desvío de 0,016 a 0,055 por
semilla. La rama salió de dónde cayó la última ventana. El criterio no cambia, porque se escribió antes; lo que cambia
es cómo se lee lo que sigue: una vuelta que no mueva el giro puede pasar o no pasar por el ruido. La sesión 8 había
medido el desvío entre ventanas de la tanda anterior, pero la lectura no lo llevaba.

**Regla.** La lectura de una tanda informa, sin criterio, cuántas semillas cumplen cada condición en cada ventana de
exámenes que no se pisan, al lado de la de los 3 últimos. Si una condición cambia de lado según la ventana, la lectura lo
dice, y la propuesta que sigue no la da por resuelta ni por imposible: un cambio que la quiera mover tiene que moverla más
que su desvío entre ventanas. Aplicada en [`OPERACIONES.md`](OPERACIONES.md) § Medir.

## LEC-041 — 2026-11-30 — Un parámetro que leen la corrida y el examen cambia los dos

**Qué pasó.** En la sesión 8 de Un ecosistema que aprenda solo, la bitácora planeó dos pilotos que cambiaban "el mundo de
la corrida" con un parámetro de `ParametrosEco`: el techo y el rebrote de los árboles. El examen recibe los parámetros de
la corrida (`mundo.p`) y juega con las reglas del mundo, también el rebrote. Con `rebrote=100`, el examen del tick 0 (el
cerebro al azar, el mismo en los dos) ya dio otro número (1,1836 manzanas contra 1,1914): en el examen los árboles
también volvían a los 100 ticks. Lo mostró el control del tick 0, que con el techo salió byte a byte. Para ese cerebro la
diferencia fue chica (4,70 contra 4,65 en el 300.000), pero una tanda con ese cambio se habría comparado con la anterior
en otro examen, que el spec quiere igual para todas las corridas.

**Regla.** Antes de cambiar un parámetro para la corrida, se buscan sus lecturas en el examen (y en el diagnóstico, el
visor y la calibración), y se controla el examen del tick 0 contra el de la corrida sin el cambio: con el mismo cerebro,
tiene que salir byte a byte. Si no sale, el cambio va solo a la corrida y el examen se queda con sus parámetros. Aplicada
en [`OPERACIONES.md`](OPERACIONES.md) § Medir.

## LEC-040 — 2026-11-29 — Si el aprendiz y la línea base se examinan distinto, el piso es el aprendiz al azar, en cada semilla

**Qué pasó.** En Un ecosistema que aprenda solo, PPO se examina sorteando y la línea base, con la salida más alta
(decisión 27). Antes de la tanda, el criterio dijo que "el doble que la línea base" casi lo daba sortear, y que la
protección era el mínimo de 6,0 manzanas: "5 veces lo que come el cerebro al azar sorteando". Ese número salía del
cerebro al azar de la semilla 1 (1,19). El examen del tick 0 de la tanda midió el de las 5: de 1,19 a 4,53. En S2, S3 y
S5, el 6,0 era de 1,3 a 1,7 veces sortear al azar, y la protección firme de comer quedó en el giro. No cambió la rama
(comer no llegó al 6,0 en 4 de 5), pero un 6,0 en esas semillas se habría leído como aprendizaje con un efecto chico.
Medirlo antes costaba segundos: es el examen del cerebro inicial de cada semilla.

**Regla.** Si el brazo que aprende se examina con otra regla que la línea base, o arranca con otro cerebro, antes de
escribir el criterio se examina el brazo que aprende en su tick 0, en cada semilla, y los mínimos se escriben contra ese
piso, no contra la línea base ni contra una sola semilla. La lectura informa cada semilla contra su piso. Aplicada en
[`OPERACIONES.md`](OPERACIONES.md) § Medir, junto a LEC-038.

## LEC-039 — 2026-11-29 — Un módulo cargado por ruta deja en el caché de numba kernels que no se vuelven a cargar

**Qué pasó.** Los tests cargan `mediciones/diagnostico_eco.py` con `importlib.util.spec_from_file_location`, sin
registrarlo en `sys.modules`. Sus kernels llevan `@njit(cache=True)`. En la sesión 6 se editó el archivo, y su caché se
invalidó; los tests lo recompilaron y pasaron, pero numba guardó los kernels atados a un módulo `<dynamic>`. La suite
siguiente los leyó del caché y falló: `ModuleNotFoundError: No module named '<dynamic>'`. En la sesión 5 no se vio
porque el caché venía de correr el script directo, como `__main__`.

**Regla.** Un módulo con `@njit(cache=True)` que se carga por ruta se registra en `sys.modules` antes de ejecutarlo. Si
un test pasa una vez y falla la siguiente con un error de importación de numba, borrar el caché de ese archivo
(`__pycache__/<módulo>.*.nbi` y `.nbc`) y correrlo dos veces. Aplicada en `tests/test_eco_diagnostico.py` y
`tests/test_eco_ppo.py`.

## LEC-038 — 2026-11-29 — Un aprendiz que sortea se examina sorteando: su salida más alta es otra política

**Qué pasó.** En Un ecosistema que aprenda solo, el spec fijó que PPO se examinara con la salida más alta de cada grupo,
"como en la evolución", sin medirlo. En la sesión 6, la corrida que medía el tiempo (300.000 ticks) mostró a PPO bien en
la corrida (~250 vivos, más nacimientos y más árboles cortados que la evolución a esa altura) y mal en el examen (de 0,7
a 1,2 manzanas por 1.000 ticks, contra 5,5 a 8,9 de la evolución). El cerebro del tick 300.000, en los mismos 256
episodios del examen: con la salida más alta, 0,81 manzanas (avanza el 12% de los ticks y no gira el 88%); sorteando,
como juega en la corrida, 7,97. Con la entropía en 1,18 de 2,48, la salida más alta es una política que PPO nunca jugó.
Se vio antes de la tanda, y Fer decidió examinarlo sorteando (decisión 27).

**Regla.** Un aprendiz con una política que sortea se examina como decide en su corrida. Antes de fijar cómo se examina,
se corre el examen de las dos maneras con un cerebro entrenado; si difieren, la otra se informa sin criterio. Aplicada en
[`OPERACIONES.md`](OPERACIONES.md) § Medir y en la decisión 27 del spec.

## LEC-037 — 2026-11-28 — Un examen en el mundo del comienzo mide otro mundo si la población transforma el suyo

**Qué pasó.** En Un ecosistema que aprenda solo, el examen de cerebros congelados se fijó solo y en el mapa del comienzo
(40 árboles y 70 manzanas), para que medir no dependiera de la competencia (LEC-022). La corrida no se quedó en ese
mundo: la población taló el mapa hasta dejar de 3 a 11 árboles, con ~220 agentes que se comen cada manzana a los ~15
ticks de aparecer. La tanda dio comer y talar no aprendidos, y el diagnóstico de la sesión 5 midió por qué: en el mapa
de su propia foto, dos de cinco semillas igualan al recolector; en el del examen, golpean sin el hacha cerca de los
árboles y comen poco. Se vio después de la tanda. El mapa talado ya estaba en la corrida del chequeo e (de 16 a 21
árboles en pie de 40 desde el tick 100.000) y en los `arboles_en_pie` de cada `corrida.csv`, pero nadie lo comparó con
el mapa del examen.

**Regla.** Si la población cambia el mundo en que entrena (lo tala, lo agota o lo llena), el examen en el mundo del
comienzo mide la generalización a un mundo que ya no ven. Antes de fijar dónde se examina, se mira cómo queda el mundo
de la corrida, y la lectura informa también el examen en el mapa de la corrida (el de su foto), sin criterio. Aplicada en
[`OPERACIONES.md`](OPERACIONES.md) § Medir y en la decisión 26 del spec.

## LEC-036 — 2026-11-28 — En Windows, reemplazar un archivo abierto falla: el que escribe espera al que lee

**Qué pasó.** En la sesión 1 de Un ecosistema que aprenda solo, la foto de la corrida se escribió en un temporal y se
renombró encima de la anterior, "para que el visor nunca lea una a medias". Eso protege al que lee, no al que escribe: en
Windows, `os.replace` no puede pisar un archivo que otro proceso tiene abierto, y da `PermissionError`. Con el visor
siguiendo una corrida, si leía la foto justo cuando la corrida la reemplazaba, se caía la corrida, no el visor (una de
20 minutos, o una de la tanda). Se vio en la sesión 3, al escribir el visor, antes de que pasara, y un test lo
confirmó: con la foto abierta y un solo intento, `PermissionError`.

**Regla.** Si un proceso reemplaza un archivo mientras otro lo lee, el que lee lo tiene abierto lo menos posible (lo lee
entero a memoria y lo cierra), y el que escribe reintenta el reemplazo unas veces antes de rendirse. Se prueba con el
archivo abierto de verdad, no razonado. Aplicada en `src/eco/corrida.py` (`guardar_foto` y `leer_foto`) y en la fila
"Las fotos" del spec.

## LEC-035 — 2026-11-28 — Un umbral que sale de un prototipo vale para ese prototipo

**Qué pasó.** En la sesión 2 de Un ecosistema que aprenda solo, dos chequeos de la calibración no se cumplieron por cómo se
habían fijado, no por el mundo. El b pedía que el recolector comiera 12 o más, "con margen" sobre los 16,5 del seguidor del
prototipo, y dio 11,33: el seguidor se destrababa girando 0,6 rad de una vez y el recolector del spec gira 0,1 por tick.
Solo con ese cambio, el prototipo cae a 10,3. El d pedía una precisión de 0,20 o menos al que golpea siempre, razonada,
y dio 0,371. Dos frases del spec (el azar gira hacia la manzana "cerca de 1/3", y "no muere" en el examen) dieron 0,13 a
0,16 y la mitad muerta. Se vio al correr la calibración, como estaba previsto, y la decisión 24 frenó el ajuste: lo
decidió Fer con lo medido.

**Regla.** Un umbral que sale de un prototipo se fija después de comparar, regla por regla, el programado del spec con el
del prototipo (cómo gira, cómo se destraba, cómo come), o de medir el programado mismo. Si el número no se traslada, el
prototipo con las reglas nuevas de a una dice cuál lo cambia. Razonado, se dice que es razonado (LEC-033). Aplicada en
[`OPERACIONES.md`](OPERACIONES.md) § Medir.

## LEC-034 — 2026-11-28 — Un DoD con dos salidas no cubre una tercera que el criterio sí preveía

**Qué pasó.** En la Sesión 3 de El hacha y los árboles, el criterio de NG, escrito antes de lanzar, tenía tres salidas para
talar: aprendido, "pasa sin la condicional, lo decide Fer" y no pasa. El DoD tenía dos ("cumple la decisión 5" o "Fer lo
cierra como no aprendido") y no se actualizó. Pasó la del medio, y se tildó el DoD con una nota: "ni lo uno ni lo otro al
pie de la letra". En el cierre, el checker de `/qa-spec` lo dio FAIL estricto, y hubo que volver a preguntarle a Fer.

**Regla.** Un ítem del DoD se tilda solo si se cumple como está escrito; si lo que pasó no es ninguna de sus ramas, se le
pregunta a Fer cuál es antes de tildarlo. Si el criterio de una tanda agrega una salida que el DoD no tiene, se le pone
rama en el DoD antes de lanzar. Aplicada en [`docs/AGENTES.md`](../AGENTES.md) § Specs de varias sesiones.

## LEC-033 — 2026-11-27 — Una pregunta de diseño con un dato de geometría lleva el dato medido

**Qué pasó.** En la Sesión 2 de El hacha y los árboles, la sesión le preguntó a Fer a qué punto del árbol apuntaba el
sensor nuevo. Recomendó la esquina con un dato razonado y no medido: que deslizando se llegaba a golpe desde casi cualquier
lado, salvo "justo desde abajo o justo desde la derecha". Fer la eligió. Antes de lanzar la tanda corrió el seguidor
perfecto (LEC-025): apuntando a la esquina llegaba el 69%, porque deslizando hacia ella se converge a su altura contra el
tronco, y los lados de abajo y de la derecha quedan enteros 1 a 3 px fuera de alcance. Hubo que volver a preguntar (8 px
afuera: 95%) y rehacer el código, los tests y los controles. Se vio con el seguidor, antes de gastar una tanda de 2 h 20 min.

**Regla.** Si una opción que se le presenta a Fer se apoya en cómo se mueven los agentes o en qué se alcanza, el seguidor o
la cuenta se corre antes de preguntar, y la pregunta lleva el número. Razonado, se dice que es razonado. Aplicada en
[`OPERACIONES.md`](OPERACIONES.md) § Medir, junto a LEC-025.

## LEC-032 — 2026-11-27 — "Comparable" con un solo caso en la línea base no compara nada

**Qué pasó.** En [la referencia sin el umbral](../qa/AnalisisQA.md#hacha-referencia) (spec El hacha y los árboles, Sesión
1), la medida condicional de talar se fijó antes de lanzar como "NU por arriba de NUB0 en 4 de 5", contando como
comparable toda semilla con algún caso en la línea base. El conteo previo (LEC-024) estimó de 5 a 10 agentes con hacha por
semilla, "y menos para la condicional", sin fijar cuántos. En la tanda, NUB0 tuvo 1, 0, 3, 1 y 1 agentes con el hacha al
lado de un árbol: la medida "acompañó" en 4 de 4 porque dos de esos agentes sueltos dieron −0,517 y −0,256, mientras NU
daba alrededor de 0 en todas las ventanas. Se vio al leer, mirando los casos de cada semilla y las ventanas con más agentes.

**Regla.** Una medida por semilla contra la línea base lleva, fijado antes de lanzar, un mínimo de casos para que la semilla
cuente como comparable (no "más de 0"), y se lee también en las ventanas donde hay más casos. Si la línea base no llega al
mínimo en 4 semillas, la medida se informa sin comparar. Aplicada en [`OPERACIONES.md`](OPERACIONES.md) § Medir.

## LEC-031 — 2026-11-23 — El Edit pierde el espacio con que termina el texto nuevo

**Qué pasó.** En la Sesión 11 (la comida que rebrota), para sumar una línea a `medir_puerta.py` el texto viejo y el nuevo
del Edit terminaban en mitad de la línea siguiente, justo después de un espacio (`curriculo30 = `). El texto nuevo perdió
ese espacio y quedó `curriculo30 ="curriculo30" in ...`: Python lo lee igual, así que corrió sin error y las corridas de
control salieron bien, pero el diff mostraba una línea cambiada que nadie quiso tocar. Se vio al revisar `git diff` antes
del commit (la práctica de LEC-002) y se devolvió.

**Regla.** El texto de un Edit no termina en un espacio: se corta al final de una línea o en un carácter que no sea
espacio. Y después de editar, `git diff` se lee buscando también líneas que cambian solo en espacios adentro de la línea.
Aplicada en [`OPERACIONES.md`](OPERACIONES.md) § Editar archivos.

## LEC-030 — 2026-11-23 — La lista de lo que lee una escala dejó afuera a quien lee su desvío

**Qué pasó.** El prompt de la Sesión 9 (el fitness sin tope) listaba lo que lee el fitness como si fuera de 0 a 100: el
color, el panel, el boletín, el monitor, el registro, el resumen y la guía. Faltaba la mutación adaptativa de `evolve`, que
sube la tasa de 0,3 a 0,5 cuando el desvío del fitness sobre su promedio baja de 0,15. No compara contra 100, así que no
aparecía buscando "100": aparecía buscando cada lectura de `.fitness`. En NA se disparaba en el 22% de las generaciones
121-150, justamente porque el tope aprieta a todos en 100; sacar el tope la hubiera apagado, y el switch habría cambiado dos
cosas. Se vio al diseñar, antes del código, y Fer decidió que la mutación siga leyendo el de 0 a 100.

**Regla.** Antes de cambiar la escala de una variable (un tope, un peso que la estira), se buscan todas sus lecturas, no
solo las que la comparan con un número: también las que usan su promedio, su desvío o su orden. De cada una se anota qué
hace con la escala, y se mide en la referencia cuánto actúa. Aplicada en [`OPERACIONES.md`](OPERACIONES.md) § Medir.

## LEC-029 — 2026-11-23 — Un control de "prendido cambia solo esto" que no lo ve cambiar no controla nada

**Qué pasó.** En la Sesión 9, el control del fitness sin tope comparaba c7 y la corrida corta de la línea base, con el
switch y sin él: "en la gen 1 cambia solo el fitness" y "sin evolución cambian solo las columnas del fitness". Las dos
comparaciones dieron casi todo igual: en 6 generaciones con la llave dada casi nadie pasa de 100 (un agente, en c7), y en la
línea base nadie llega al tope. El control "pasaba" sin haber ejercitado el cambio. Se forzó el caso con
`FITNESS_SURVIVAL:1` (todos pasan de 100), y ahí sí se vio qué cambia y qué no.

**Regla.** Un control de que un switch prendido cambia solo ciertas columnas tiene que mostrar esas columnas cambiando, y
se anota en cuántas filas. Si no cambian, la corrida no ejercita el switch: se fuerza el caso (con `pesos=` u otra
configuración) y se repite. Aplicada en [`OPERACIONES.md`](OPERACIONES.md) § Medir.

## LEC-028 — 2026-11-23 — El tope del fitness esconde lo que pasa por arriba, y pesa más cuanto mejor aprenden

**Qué pasó.** En la sesión de comer sobre la referencia nueva (NA), la sensibilidad a la comida no pasó, y dentro de cada
generación la selección la castigaba (Spearman con el fitness, −0,075). Buscando por qué, sumé los términos del fitness:
daban 172 por agente, y el fitness, 91. `_calculate_fitness` recorta la suma a 100, y el 74% de los agentes estaba en el
tope: casi todos los que abren la puerta de madera. Para la selección, el que abre el cofre valía lo mismo que el que
solo abre la madera, y el que come tres manzanas lo mismo que el que no come. En la referencia de la Sesión 2, el tope
tocaba al 2%. Cada cambio que mejoró la cadena (sin costo de golpear, la brújula por el camino, acercarse por el camino)
subió la parte en el tope, y ninguna medición la contaba: `terminos_fitness` de `medir_puerta.py` calcula los términos
"sin el recorte", y su control los compara con el fitness recortado, pero ningún análisis miraba cuántos quedaban
recortados.

**Regla.** Antes de leer lo que ve la selección (un Spearman con el fitness, un paso que la selección "no ve") o de sugerir
un cambio de pesos, se cuenta la parte de los agentes con el fitness en el tope, por ventana. Si es alta, entre ellos la
selección no distingue nada, y se escribe antes de la lectura. Aplicada en [`OPERACIONES.md`](OPERACIONES.md) § Medir.

## LEC-027 — 2026-11-22 — `Path.write_text` en Windows pasa a CRLF un archivo LF entero

**Qué pasó.** En la sesión de la brújula por el camino edité una docena de archivos con scripts de Python que leían con
`read_text` y escribían con `write_text`, en lugar de leer y escribir bytes como pide LEC-005. En Windows, `write_text`
abre en modo texto y traduce cada `
` a `
`: los archivos LF (`experimento.py`, `boletin.py`, `CLAUDE.md`, los docs,
`medir_puerta.py`) quedaron enteros en CRLF. `git diff` no lo mostró, porque `core.autocrlf` compara sin los CR. Lo vi al
final, en un `od -c` del spec, y mi control del principio de la sesión (con `grep`) había dicho que todo era LF, aunque los
CRLF eran media docena (LEC-003). Se devolvieron a LF leyendo y escribiendo bytes, y el `git diff --stat` quedó igual.

**Regla.** Un script que edita un archivo lee y escribe bytes (`read_bytes` y `write_bytes`), y conserva el final de línea
que tenía el archivo. Después, contar `
` contra `
` en los bytes de cada archivo tocado, contra la lista de archivos
CRLF del spec. Aplicada en [`OPERACIONES.md`](OPERACIONES.md) § Editar archivos.

## LEC-026 — 2026-11-22 — Una ruta de más de 260 caracteres en Windows falla como si no existiera

**Qué pasó.** Para el control de la brújula por el camino corrí `medir_puerta.py` con la salida en una carpeta del
scratchpad, como las corridas cortas de antes. Con `brujula-camino`, el nombre del archivo suma `brujula_camino_`, y la
ruta más larga pasó a 269 caracteres (sin el argumento, 252). `main.py` se cayó al abrir el CSV con `FileNotFoundError`,
aunque `os.makedirs` había creado la carpeta. La primera vez creí que faltaba la carpeta de arriba, la creé y la lancé de
nuevo: el error era el mismo. En `results/`, la misma ruta tiene 218.

**Regla.** La salida de `medir_puerta.py` va a `results/` (ruta corta, fuera del repo), no al scratchpad. Si una corrida se
cae al abrir un archivo con `FileNotFoundError` y la carpeta existe, contar los caracteres de la ruta. Aplicada en
[`OPERACIONES.md`](OPERACIONES.md) § Correr.

## LEC-025 — 2026-11-22 — Un sensor que guía se prueba con su seguidor perfecto en cada paso que guía

**Qué pasó.** La brújula (sensores 9 y 11) apunta en línea recta al próximo paso del puzzle, en todos los pasos. Su
seguidor perfecto se midió para la puerta de madera ([la medición de la puerta](../qa/AnalisisQA.md#medicion-puerta-madera)),
y de ahí salieron deslizar y las fortalezas móviles. Los pasos de después se midieron con la misma brújula sin repetir esa
prueba. En [dónde se traba la puerta de hierro](../qa/AnalisisQA.md#medicion-puerta-hierro), el seguidor perfecto desde la
llave dorada no llegó en 588 de 600 mapas. La llave está adentro de la fortaleza chica, y la recta a la puerta de hierro
cruza sus paredes en los 600: los agentes quedaban donde quedaba el seguidor. Con esa brújula, el paso 5 no se podía
aprender siguiéndola, y estaba en la geometría desde el principio. Se vio en la prueba corta de la sesión (6 mapas), antes
de la tanda.

**Regla.** Antes de medir si un paso se aprende con un sensor que guía, correr su seguidor perfecto en ese paso, desde
donde arranca el paso (no desde el nacimiento). Si el seguidor no llega, la falla no es de la red: con ese sensor, el paso
no se puede aprender siguiéndolo. Aplicada en [`OPERACIONES.md`](OPERACIONES.md) § Medir. El cofre (de la puerta de
hierro al centro de la fortaleza grande) todavía no se probó.

## LEC-024 — 2026-11-22 — Una medida independiente que es una proporción necesita casos en la línea base

**Qué pasó.** En [los pasos 3 a 6 sin costo](../qa/AnalisisQA.md#cadena-sin-costo), la medida independiente de la puerta
de madera se fijó antes de correr como "de los que llegan a la puerta, la parte que la abre, más alta en la referencia
que en la línea base". En la línea base nueva, de los 31 agentes con la llave en la ventana llegó 1, que la abrió: 100%
contra 61%, y la medida "no acompañó" por un solo agente. El paso tuvo que ir a Fer. Se podía ver antes de fijarla: en la
línea base publicada (con costo), en esa ventana no llegaba nadie, y la prueba del script lo mostró ("llegan 0%"). Lo
mismo con la medida por 1.000 px de la llave dorada: la línea base daba 0, así que acompañó sin agregar nada.

**Regla.** Antes de fijar una medida independiente que sea una proporción o un cociente contra la línea base, contar en la
línea base publicada más parecida cuántos casos tendría el denominador. Si va a dar 0 o casi, la medida tiene que ser otra:
una que no dependa de cuántos llegan en la línea base (la red contra la gen 1, cuántos llegan de los que pueden) o una
dentro de la misma condición (el embudo). Aplicada en [`OPERACIONES.md`](OPERACIONES.md) § Medir.

## LEC-023 — 2026-11-22 — Un control de igualdad no lo prueba la misma corrida en los dos lados

**Qué pasó.** En [el costo en 0,01 y la comida al doble](../qa/AnalisisQA.md#costo-chico-comida20), un control de
`mediciones/analizar_comida20.py` pedía que la gen 1 con `FITNESS_FOOD` en 20 fuera la de la referencia, manzanas
incluidas. Antes de lanzar, el script se probó con la referencia en los dos lados y dio 0 errores. Con la corrida nueva dio
26. Eran 13 agentes con 2 manzanas: `f_comida` se escribe con 4 decimales (14,1421 con 10, 28,2843 con 20), y al cuadrado
da 1,99999 y 2,000004. El control comparaba con tolerancia 1e-9 y, con el mismo archivo en los dos lados, no podía fallar.
Antes de leer resultados, el diagnóstico mostró que las columnas eran iguales y que el error estaba en el script.

**Regla.** La prueba con la misma corrida en los dos lados no ejercita un control de igualdad: siempre da igual. Un valor
que sale de una columna redondeada del CSV (las manzanas, de `f_comida`) se compara con la tolerancia del redondeo desde
que se escribe el control. Aplicada en [`OPERACIONES.md`](OPERACIONES.md) § Medir.

## LEC-022 — 2026-11-22 — Una medida "por px" de un recurso que se agota no compara poblaciones

**Qué pasó.** La decisión 6 del spec [Que aprendan el puzzle solos](../specs/done/PUZZLE_SOLOS.md) pedía, para comer,
más manzanas por 1.000 px caminados que la línea base, para separar comer de caminar. Al fijar el criterio de
[comer](../qa/AnalisisQA.md#comer), antes de calcular, se vio en lo publicado que hay 70 manzanas por generación, sin
reponer, y que con evolución se comen el 84%: el que camina más pasa por donde ya comieron. Calculado: la larga, que gira
hacia la comida en las 5 semillas (+0,046), come menos por 1.000 px que su línea base en las 5. La medida no podía pasar
aunque aprendieran.

**Regla.** Antes de fijar una medida normalizada (por px, por tick), mirar si lo que cuenta es un recurso compartido y
finito: si una condición lo consume mucho más que la otra, la medida se sesga en contra de la que más consume. Se mide
con algo que no dependa de cuánto queda: una cuenta sobre la red, o una comparación dentro de la misma generación (el
mismo mapa). Aplicada en [`OPERACIONES.md`](OPERACIONES.md) § Medir y en la decisión 6 del spec.

## LEC-021 — 2026-11-16 — Una proyección que promedia más de lo que toca el cambio lo sobreestima

**Qué pasó.** En el [ruido del fitness](../qa/AnalisisQA.md#ruido-fitness), la selección veía la brújula +0,15 con un
episodio y +0,27 con el promedio de 5. Ese +0,27 promediaba las dos variables, el fitness y la sensibilidad a la
brújula, y varias evaluaciones solo promedian el fitness. La sensibilidad también es ruidosa (se repite 0,44 entre
episodios), y promediarla sube la correlación por sí sola. La sugerencia y el pedido de la sesión siguiente se armaron
sobre el +0,27. Se vio al fijar el criterio de [varias evaluaciones](../qa/AnalisisQA.md#varias-evaluaciones), antes de
correr: había que llenar las filas con una evaluación y con cinco con la misma cuenta, y con la sensibilidad de un
episodio la proyección daba +0,14. Medido: +0,145.

**Regla.** Una proyección de lo que hace un cambio cambia solo lo que el cambio toca; la variable con que se lo mide
queda con la misma cuenta que en la comparación. Aplicada en [`OPERACIONES.md`](OPERACIONES.md) § Medir,
junto a la de LEC-016.

## LEC-020 — 2026-11-16 — Un test de una propiedad del mundo puede pasar de suerte

**Qué pasó.** Con las [fortalezas móviles](../qa/AnalisisQA.md#fortalezas-moviles), los tests de "nada nace
adentro de una fortaleza" y "el puzzle se puede completar" pasaban con el switch prendido en las 3 semillas
elegidas. Corridos contra el código de antes del switch (su control), fallaban en la semilla 3, por dos bugs
que no tienen que ver con el cambio: el agente que no encuentra lugar va a (100, 100), adentro de la chica
fija (DIAG-33), y la llave roja puede caer en el medio del estanque (DIAG-34). Con el switch pasaban porque
esas semillas no los pisaban: un cambio que moviera el azar los habría hecho fallar, y la culpa habría ido
al switch.

**Regla.** Un test de una propiedad del mundo (que algo se alcanza, que nada se pisa) se corre también
contra el código de antes del cambio. Lo que falla allá es de antes: se registra como bug y el test lo deja
afuera con su ID, así prueba solo lo que depende del cambio. Aplicada en [`OPERACIONES.md`](OPERACIONES.md) §
Medir.

## LEC-019 — 2026-11-16 — Un experimento que cambia dos cosas contra su comparación no dice cuál pesó

**Qué pasó.** El [laboratorio de la brújula](../qa/AnalisisQA.md#laboratorio-brujula) cambiaba dos cosas
respecto del C deslizando: el fitness (solo acercarse pagando) y el currículo, extendido de la
generación 15 a la 30. La sensibilidad a la brújula subió solo en las generaciones 16 a 30, donde
difieren las dos; en las 1 a 15, donde difiere solo el fitness, fue la misma. Contra el C deslizando, el
resultado no decía si la subida era por el fitness o por las generaciones de más. Se vio al mirar en qué
ventana aparecía la subida, antes de escribir la lectura. Se resolvió con un control que cambia una sola
cosa (el currículo hasta la 30, con el fitness de siempre), con su criterio fijado antes de correrlo: era
el fitness.

**Regla.** Un experimento que cambia más de una cosa respecto de la corrida con que se compara lleva,
desde el diseño, el control que cambia una sola. Si el efecto aparece solo donde difieren las dos, sin
ese control no se atribuye. Aplicada en [`OPERACIONES.md`](OPERACIONES.md) § Medir.

## LEC-018 — 2026-11-16 — Un criterio "más que la línea base en K de N" pasa con márgenes de ruido

**Qué pasó.** En la [medición de la brújula](../qa/AnalisisQA.md#brujula-c-deslizando), el criterio
"usa la brújula", fijado antes de medir, era: (camino hacia la puerta − hacia un punto de control) con
evolución, mayor que en la línea base, en 4 de 5 semillas. Dio 4 de 5, con márgenes de 0,003 a 0,020
cuando el camino había subido 0,087. La misma cuenta sin la recompensa dio 3 de 5, y la medida directa
(cuánto gira la red hacia donde marca la brújula) quedó en el 3% de un seguidor, como sin evolución.
Sin efecto ninguno, 4 o más de 5 sale por azar el 19% de las veces. Se vio porque la sesión había sumado
una medida independiente y un control antes de leer el resultado.

**Regla.** Un criterio fijado antes de medir lleva, además del K de N, un tamaño mínimo del efecto, y
se lee junto con una condición de control o una medida independiente. Si pasa en el mínimo y lo demás no
lo acompaña, se informa que pasó y por qué no se lee como aprendizaje. Aplicada en
[`OPERACIONES.md`](OPERACIONES.md) § Medir.

## LEC-017 — 2026-11-16 — Una tanda en segundo plano termina con 0 aunque se caiga una corrida

**Qué pasó.** En la [medición de dónde se traba la puerta de madera](../qa/AnalisisQA.md#medicion-puerta-madera),
15 corridas a la vez en segundo plano (`for …; do python … & done; wait`). La tanda terminó con código
0, pero una (semilla 3, con evolución) se había caído al arrancar, importando scipy: "DLL load failed
while importing _lsoda: El archivo de paginación es demasiado pequeño". `wait` sin argumentos devuelve
0 aunque un proceso falle. Se vio porque había 14 líneas finales del script en lugar de 15, y el control
byte a byte de esa corrida no encontró su CSV. Corrida sola, salió bien. Con 10 a la vez no pasó.

**Regla.** De una tanda en paralelo se cuentan las salidas (una línea final por corrida, un CSV por
corrida), no el código de salida de la tanda. En esta máquina, no más de 10 corridas a la vez. Aplicada
en [`OPERACIONES.md`](OPERACIONES.md) § Correr, junto al tiempo de una corrida sin ventana, y en el ítem de
[mejoras futuras](../product/mejoras_futuras.md) sobre las corridas del humo que se caen.

## LEC-016 — 2026-11-15 — Una celda que obviamente vale 0 se cuenta igual

**Qué pasó.** En el bloque B de [Que el puzzle se pueda aprender](../specs/done/PUZZLE_APRENDIBLE.md),
la tabla de la respuesta al ítem 5 compara las puertas abiertas en las generaciones 1 a 15 de los
cuatro experimentos. Las del B y el C se contaron en los CSV; las del experimento sin ayuda y del de la
recompensa se llenaron con "0 / 0 (sin llave)" por razonamiento: sin el currículo, nadie nace con la
llave. Pero en la semilla 5 un agente abrió la puerta en la generación 1, la misma con evolución y sin
ella, y el texto del experimento A, en el mismo archivo, ya lo contaba. Lo encontró el checker
independiente del QA de cierre, que recalculó cada celda desde los CSV.

**Regla.** En una tabla que compara experimentos, cada celda de una columna sale de la misma cuenta
sobre los datos, también las filas donde el razonamiento dice que da 0. Aplicada en `OPERACIONES.md`
(§ Medir) y en la tabla corregida (PUZZLE-QA-16).

## LEC-015 — 2026-11-15 — Separar dos cosas que eran una deja textos que todavía las juntan

**Qué pasó.** En el bloque B de [Que el puzzle se pueda aprender](../specs/done/PUZZLE_APRENDIBLE.md),
con el currículo los agentes nacen con la llave roja, y "llegar a un paso" dejó de ser lo mismo que
"darlo". La primera vez de cada paso en el boletín pasó a contar solo los pasos dados, y los tests
(filas armadas a mano, con generaciones del currículo y después sin él) daban bien. Mirando la
pantalla final de una corrida de 2 generaciones, las dos del currículo, la barra de la llave roja
estaba llena (60 de 60) y al lado decía "nadie, en ninguna generación"; el mejor agente "llegó a: llave
roja", que le habían dado. La barra cuenta quién llegó; el texto, quién la dio: cada uno estaba bien y
juntos se contradecían.

**Regla.** Cuando un cambio separa dos cosas que antes eran la misma, buscar cada lugar donde se
muestran una al lado de la otra y probar el caso en que difieren del todo (acá, una corrida que
termina adentro del currículo), mirándolo en pantalla. Aplicada en el boletín: "60 de 60 · dada al
nacer" y "llegó a: ningún paso (nació con la llave roja)", con su test en `tests/test_curriculo.py`.

## LEC-014 — 2026-11-15 — Un texto distinto del de una decisión es un desvío, aunque la decisión lo dé con una variable

**Qué pasó.** En el bloque A de [Pantallas para ver aprender](../specs/done/PANTALLAS_VER_APRENDER.md),
la nota de los cuatro números con 2 generaciones quedó "gen 1 → gen 2". La decisión 14 b dice "gen 1 →
promedio de las últimas K", que con K = 1 da "promedio de las últimas 1". La bitácora lo anotó entre
los "textos que el spec no fijaba", junto con otros que de verdad no fijaba, y no entre los desvíos,
que son los que se confirman con Fer. Lo encontró el checker independiente del QA de cierre, que leyó
la decisión sin leer la bitácora.

**Regla.** Antes de anotar un texto como "que el spec no fijaba", buscarlo en las decisiones: si una lo
da, aunque sea con una variable o como plantilla, apartarse es un desvío y se confirma con Fer. Aplicada
en `docs/AGENTES.md`, en el formato de la bitácora ("Desvíos del spec, y por qué").

## LEC-013 — 2026-11-15 — Una fuente de pygame guardada en caché deja de servir cuando se cierra `pygame.font`

**Qué pasó.** En el bloque B de [Pantallas para ver aprender](../specs/active/PANTALLAS_VER_APRENDER.md),
`src/ui/fuentes.py` carga cada fuente una sola vez y la guarda en un diccionario del módulo. Los tests
de pantallas cierran pygame al terminar (`pygame.quit()`) y los de fuentes cierran `pygame.font`; el
módulo siguiente volvía a abrirlo, pero la caché seguía devolviendo las fuentes viejas, y dibujar con
una de ellas colgó el proceso entero ("Windows fatal exception: access violation"), sin un error de
Python que dijera cuál. Pasaba en los dos órdenes de los módulos. `pygame.register_quit` no sirvió
para vaciarla: su lista se vacía con el primer `pygame.quit()` y `pygame.font.quit()` no la llama.

**Regla.** Un objeto de pygame guardado en un módulo vale mientras pygame siga abierto. Quien lo cierra
y lo vuelve a abrir (en este repo, solo los tests) vacía la caché: `fuentes.olvidar()`, al abrir y al
cerrar el fixture. Aplicada en el docstring de `fuentes.olvidar` y en los fixtures de
`tests/test_fuentes.py` y `tests/test_pantallas.py`.

## LEC-012 — 2026-11-15 — Una fuente de píxeles se mira dibujada por pygame, al tamaño en que se usa

**Qué pasó.** La maqueta aprobada de [Pantallas para ver aprender](../specs/active/PANTALLAS_VER_APRENDER.md)
usaba Pixelify Sans a 22 y 34 px, y en el navegador se veía bien. Dibujada por pygame, la "C" y la
"c" salían cerradas, iguales a la "O" y la "o": "Eoosistema", "Oorrida terminada". La abertura mide
unas 35 de 1.000 unidades, menos de medio "píxel" de diseño, y a 21, 22, 30, 33, 34 y 35 px el
rasterizador la cierra. Se vio en la primera captura de la pantalla final; el test de caracteres
faltantes no lo podía ver, porque el glifo existe.

**Regla.** Un tamaño de fuente que viene de una maqueta se confirma en una captura de pygame, no en el
navegador; y con Pixelify Sans, un título va en un tamaño donde la "C" queda abierta (16, 18, 20,
23, 24, 26, 28, 32, 36 o 40 px). Aplicada en `tests/test_fuentes.py`
(`test_la_c_de_los_titulos_queda_abierta`, sobre los tamaños que usan los módulos) y en las trampas
de la bitácora del spec.

## LEC-011 — 2026-11-15 — El scratchpad es de una sola sesión: una referencia para otra sesión no puede vivir ahí

**Qué pasó.** El spec de [Pantallas para ver aprender](../specs/active/PANTALLAS_VER_APRENDER.md)
(decisión 16) pedía guardar los 4 CSV de referencia "fuera del repo (scratchpad)" y compararlos con
`cmp` al cerrar cada bloque. Pero cada bloque es una sesión, y el scratchpad de una sesión es una
carpeta propia que la siguiente no ve (y que una limpieza puede borrar). El bloque B no habría
encontrado contra qué comparar. Se vio al generar las referencias, en la sesión 1, antes de que
fallara.

**Regla.** Lo que una sesión deja para que otra lo compare (CSV de control, salidas esperadas) no
queda solo en el scratchpad: su SHA-256 va a la bitácora del spec, con el commit desde el que se
regenera. La sesión siguiente corre lo mismo y compara hashes, sin depender del archivo. Aplicada en
[`OPERACIONES.md`](OPERACIONES.md) § Medir.

## LEC-010 — 2026-11-15 — Un número de los docs que coincide con `config.py` no está verificado si nadie lee ese parámetro

**Qué pasó.** En el cierre de [Modo guiado y modo autónomo](../specs/done/MODO_GUIADO_Y_AUTONOMO.md),
el checker de docs de `/qa-spec` encontró que el README decía que el árbol pide 2 golpes. El 2 es el
`TREE_HITS_TO_CUT` de `config.py`, pero nadie lo lee: `world.py:29` pide 3. El DoD pedía que cada
número del README coincidiera "con `config.py` o con el código", y la sesión 3 lo había dado por
bueno contra `config.py`. Lo mismo con la fortaleza chica: el README decía 4x5, como el comentario
de `config.py`, y los muros son de 5x5. Al arreglarlo, el inventario de qué parámetros no lee nadie
se equivocó dos veces: primero dejó afuera `config.py` y no vio que `get_genetic_params()` lee los
del genético (dio 14 en lugar de 3); después no siguió a `print_config()`, que imprime dos más. Los
dos errores los encontraron checkers nuevos.

**Regla.** Un número de la documentación se compara con lo que usa el programa. Si sale de
`config.py`, primero se confirma que el código lee ese parámetro: el nombre en `main.py`, `src/` y en
los métodos de `config.py`, siguiendo quién llama a esos métodos. Un valor de `config.py` que nadie
lee no verifica nada. Aplicada en [`CLAUDE.md`](../../CLAUDE.md) § Notas; los parámetros que
no mandan, en [mejoras futuras](../product/mejoras_futuras.md).

## LEC-009 — 2026-11-15 — `git show HEAD:archivo` da el archivo en LF aunque en disco sea CRLF

**Qué pasó.** En el bloque C de [Modo guiado y modo autónomo](../specs/active/MODO_GUIADO_Y_AUTONOMO.md),
un script de control comparaba cada archivo editado contra `git show HEAD:<archivo>` para encontrar
líneas que solo cambiaron en blancos (LEC-002) y para ver si el final de línea había cambiado.
Marcó todas las líneas de `main.py`, `config.py` y el agente, y dijo que habían pasado de LF a CRLF.
No habían cambiado: con `core.autocrlf`, Git guarda los archivos en LF y los pone en CRLF al
sacarlos al disco, y `git show` devuelve lo guardado. Se vio porque el archivo en disco era CRLF
puro, igual que antes de editarlo.

**Regla.** Para comparar un archivo en disco con su versión de HEAD, se sacan los CR de los dos
lados antes de comparar líneas; el final de línea esperado se toma de la lista de archivos CRLF del
spec o de `CLAUDE.md`, no del blob de Git. Aplicada en [`OPERACIONES.md`](OPERACIONES.md) § Editar archivos,
junto a la de LEC-003.

## LEC-008 — 2026-11-15 — Lo que se agarra por contacto no puede estar donde arranca un agente

**Qué pasó.** En el bloque B de [Modo guiado y modo autónomo](../specs/active/MODO_GUIADO_Y_AUTONOMO.md),
la llave roja y el hacha pasaron a sortearse en `reset_food()`, antes de ubicar a los agentes (antes,
la llave aparecía después del primer tick). La ubicación evitaba las manzanas a 35 px, pero no la
llave ni el hacha, que se agarran por contacto: en la primera captura con ventana, en el tick 1, el
panel ya decía "Con hacha: 1" y "Llave roja: 1". Un agente que arranca encima se lleva el premio sin
buscarlo, en ~25% de las generaciones; los tests verdes y el CSV byte a byte no lo mostraban. Se
decidió con Fer evitarlas a 35 px, como las manzanas, con un test cuyo control usa la ubicación vieja.

**Regla.** Cuando un cambio mueve un objeto a antes de ubicar a los agentes, revisar todo lo que ese
objeto da por contacto: la ubicación tiene que evitarlo. Se controla mirando el tick 1 (el panel con
ventana, o las etapas de los agentes): nadie tiene que haber avanzado sin moverse. Aplicada en
`_lugar_libre` (`main.py`) y en `tests/test_puzzle.py`.

## LEC-007 — 2026-11-14 — Un script de edición escrito con Write pierde los espacios de sus líneas en blanco

**Qué pasó.** En el bloque A de [Modo guiado y modo autónomo](../specs/active/MODO_GUIADO_Y_AUTONOMO.md),
los archivos CRLF se editaron con un script de Python, como pide LEC-005: textos viejos exactos,
unicidad verificada, escritura en CRLF. El primer reemplazo no encontró su texto. El script se había
escrito con la herramienta Write, que deja vacías las líneas que solo tienen espacios, y en el
código esas líneas llevan la sangría (`'    '`): todo texto viejo con una línea en blanco adentro
dejaba de coincidir. Escribirlo de nuevo con los espacios no sirve, porque la herramienta los vuelve
a quitar. Pasa lo mismo con una línea de código que termina en espacios.

**Regla.** El script compara contra el archivo con los espacios finales recortados y, al escribir,
devuelve la línea original en todo lo que no cambió (con `difflib.SequenceMatcher` entre las líneas
recortadas y las nuevas); una línea en blanco nueva toma la sangría de la que le sigue. Así el diff
muestra solo lo que se quiso cambiar y no toca los blancos (LEC-002). Aplicada en
[`OPERACIONES.md`](OPERACIONES.md) § Editar archivos.

## LEC-006 — 2026-11-14 — Lo que cita un checker de QA se verifica antes de copiarlo

**Qué pasó.** En el cierre de [Limpieza](../specs/done/LIMPIEZA_SIN_CAMBIAR_COMPORTAMIENTO.md),
`/qa-spec` lanzó tres checkers (Explore, haiku). Uno citó `genetic_algorithm.py:240` como una de
las tres apariciones de `random.randint(50, 900)`. La 240 es el `randint(50, 750)`: la tercera está
en la 239. El veredicto era correcto (`grep -c` daba 3), pero la tabla de QA es la evidencia que
queda, y habría quedado con una cita falsa. Se encontró imprimiendo cada línea citada antes de
cerrar la tabla. En la misma corrida, otro checker dio dos PARCIAL porque su prompt pedía más que el
DoD: un nombre de archivo literal en `CLAUDE.md` que el DoD no exige. El checker verifica lo que se
le escribe, no el spec.

**Regla.** Antes de escribir la tabla de QA, se imprime cada `archivo:línea` que citaron los
checkers (`sed -n`) y se corrige lo que no coincide. Al checker se le pasa el texto del DoD tal
cual. Si se le agrega algo, un FAIL o PARCIAL sobre lo agregado no cuenta contra el spec, y se
explica en las observaciones. Aplicada en
[`.claude/skills/qa-spec/SKILL.md`](../../.claude/skills/qa-spec/SKILL.md) § 3 y § 4.

## LEC-005 — 2026-11-14 — `sed -i` en Git Bash deja en LF un archivo CRLF entero

**Qué pasó.** En el bloque C de [Limpieza](../specs/active/LIMPIEZA_SIN_CAMBIAR_COMPORTAMIENTO.md),
para cambiar una línea de imports de `main.py` (CRLF) se usó `sed -i` con un patrón que terminaba
en `\r$`. El patrón no encontró nada (el `sed` de Git Bash, como su `grep`, ve las líneas sin el
CR: LEC-003) y aun así reescribió el archivo: las 1.292 líneas quedaron en LF. `git diff` no lo
mostró, porque `core.autocrlf` compara sin los CR; lo delató el aviso "LF will be replaced by CRLF"
de Git, y se confirmó contando bytes con Python. Se volvió a CRLF con Python (el archivo era CRLF
puro) y el diff quedó en lo que se quería cambiar.

**Regla.** En un archivo CRLF no se usa `sed -i`. Se edita con un script de Python que lee y
escribe bytes, verifica el texto viejo y su unicidad, y escribe CRLF; o con Edit, revisando después
los blancos (LEC-002). Después de editar, se cuentan los finales de línea con Python: el aviso
"LF will be replaced by CRLF" sobre un archivo que era CRLF es la señal. Aplicada en
[`CLAUDE.md`](../../CLAUDE.md) § Notas.

## LEC-004 — 2026-11-14 — Un control que depende de una tecla puede no haber pasado

**Qué pasó.** En el bloque B de [Limpieza](../specs/active/LIMPIEZA_SIN_CAMBIAR_COMPORTAMIENTO.md),
el control de LIMPIEZA-13 pedía apretar `+` en la ventana durante la generación 1 y comparar el CSV
contra la línea base. Fer lo hizo dos veces y el CSV dio igual: habría quedado anotado como "el
control no dio distinto". Pero el log no tenía ninguna línea `🔍 Zoom IN`: la tecla no había llegado
al juego (no se supo por qué: teclado numérico, foco o distribución del teclado), y un CSV igual no
decía nada del zoom. Se resolvió inyectando las teclas: un script envuelve `pygame.event.get` y
agrega los eventos, que entran por el mismo manejador de `main.py`. El script además contó los
sorteos que usaban el alto agrandado, que era lo que el control quería saber: 0.

**Regla.** Un control que depende de una acción manual verifica en el log que la acción pasó (cada
tecla de `main.py` deja su `print`) antes de leer el resultado. Si no pasó, o si se quiere
repetible, el evento se inyecta envolviendo `pygame.event.get`. Y cuando un resultado igual puede
deberse a que el código no corrió, se mide si corrió. Aplicada en [`OPERACIONES.md`](OPERACIONES.md)
§ Correr.

## LEC-003 — 2026-11-14 — En Git Bash, `grep` no ve los CR de un archivo CRLF

**Qué pasó.** En el bloque B de [Medir antes de tocar](../specs/done/MEDIR_ANTES_DE_TOCAR.md), para
controlar que las líneas nuevas del README (que es CRLF) no hubieran quedado con LF, se contaron
con `grep -c` las líneas que terminan en CR. Dio 0, como si el archivo fuera LF, mientras `file`
decía CRLF. El `grep` de Git Bash quita el CR del final de cada línea antes de comparar, salvo con
`-U` (`--binary`): con `-U` dio las 631 líneas. Se confirmó contando `\r\n` en los bytes con Python.

**Regla.** Para controlar finales de línea, contar bytes (en Python,
`open(ruta, "rb").read().count(b"\r\n")`) o usar `grep -U`. Un 0 de `grep` sin `-U` no quiere decir
que el archivo sea LF. Aplicada en [`OPERACIONES.md`](OPERACIONES.md) § Editar archivos, junto a la
de LEC-002.

## LEC-002 — 2026-11-14 — El Edit vacía las líneas en blanco que tienen espacios

**Qué pasó.** En el bloque A de [Medir antes de tocar](../specs/active/MEDIR_ANTES_DE_TOCAR.md),
dos reemplazos con la herramienta Edit (en `main.py` y `src/ui/renderer.py`) llevaban en el texto
nuevo una línea en blanco con espacios, copiada tal cual del original. Quedó vacía, sin los
espacios. El código andaba igual, pero el diff mostraba líneas cambiadas que nadie quiso tocar. Se
vio al revisar `git diff` antes del commit y se devolvió con un script que reemplaza una sola vez.

**Regla.** Después de editar código de este repo, revisar `git diff` buscando líneas quitadas que
eran solo espacios, y devolverlas. Muchos archivos son CRLF y tienen líneas en blanco con espacios.
Importa sobre todo en la limpieza, donde el diff tiene que mostrar solo lo que se quiso cambiar.
Aplicada en [`CLAUDE.md`](../../CLAUDE.md) § Notas.

## LEC-001 — 2026-11-14 — Lo que se ve en pantalla no prueba que aprendan

**Qué pasó.** En 2025 los parámetros se ajustaron mirando la simulación y la curva de fitness (el
código lo dice: "ajustados para mejorar curva de fitness promedio (presentación)"). Al retomar el
proyecto, una corrida con cerebros al azar en cada generación, sin heredar nada, llegó en el puzzle
casi tan lejos como la corrida con evolución: el puzzle se acumula entre generaciones y se activa
por cercanía. Parte de lo que parecía aprendizaje era la mecánica del mundo y la guía escrita a
mano. Detalle: [AnalisisQA, diagnóstico inicial](../qa/AnalisisQA.md#diagnostico-inicial).

**Regla.** Un cambio que dice mejorar el aprendizaje se demuestra contra una línea base sin
evolución, con la misma semilla y con más de una semilla. Si la línea base mejora igual, no es
aprendizaje. Aplicada en [`CLAUDE.md`](../../CLAUDE.md) § Convenciones de código.
