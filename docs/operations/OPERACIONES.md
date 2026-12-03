# Operaciones — correr, medir y editar archivos

Lo que no hace falta en toda tarea; el [`CLAUDE.md`](../../CLAUDE.md) apunta acá. Cada regla sale de una
lección: la historia, en [LECCIONES_APRENDIDAS.md](LECCIONES_APRENDIDAS.md).

## Correr

- **Para correr sin ventana, flags, no `config.py`:** `python main.py --sin-ventana --generaciones N
  --semilla S` (`--help` los lista; `--sin-evolucion` es la línea base, `--modo autonomo` el modo
  sin guía, `--acercarse` y `--curriculo` prenden las ayudas, `--deslizar` el deslizamiento,
  `--fortalezas-moviles` las fortalezas móviles, `--brujula-camino` la brújula por el camino,
  `--acercarse-camino`, con `--acercarse`, la recompensa medida por el camino, `--fitness-sin-tope` la
  selección por la suma del fitness, sin el tope de 100, y `--comida-rebrota` la comida que rebrota).
  El experimento con los dos modos, con evolución y sin ella, en varias semillas es `python
  experimento.py` (`--modos` elige los modos; `--acercarse`, `--curriculo`, `--deslizar`,
  `--fortalezas-moviles`, `--brujula-camino`, `--acercarse-camino`, `--fitness-sin-tope`,
  `--comida-rebrota` y `--sensor-arbol` pasan a todas las corridas).
- **`mediciones/`:** scripts que miden una corrida sin cambiarla (envuelven sin consumir azar; control
  byte a byte).
- **La salida de `medir_puerta.py` va a `results/`, no al scratchpad:** sus nombres llevan cada argumento (pasan los 140
  caracteres), y con la carpeta del scratchpad la ruta pasa los 260 de Windows. `main.py` se cae al abrir el CSV con
  `FileNotFoundError`, aunque la carpeta exista (LEC-026).
- **Una corrida sin ventana tarda ~6 s por generación de 960 ticks** con 60 agentes (máquina de 12
  núcleos), más unos 3 s de arranque; las generaciones se alargan 180 ticks cada 4 (con `--deslizar`,
  ~1,5 veces: caminan más ticks). Redirigida a
  archivo, la salida sale con buffer y aparece toda al final: para leer un log mientras corre,
  `python -u` (así lanza las corridas `experimento.py`). Más de 10 corridas a la vez se quedan sin
  memoria virtual y alguna se cae al arrancar; el `wait` de una tanda en segundo plano igual da 0: se
  cuentan las salidas de cada corrida (LEC-017).
- **Una tanda lanzada en segundo plano sigue aunque se cierre la sesión que la lanzó:** visto el
  2026-11-24 con un script de bash que larga las corridas con `&`, hace `wait` y escribe `fin.txt`
  (la tanda de la comida que rebrota). La sesión que la lee sabe que terminó por ese archivo, y la
  puede esperar en segundo plano hasta que aparezca.
- **Un control con ventana que depende de una tecla se verifica en el log:** cada tecla de
  `main.py` deja su `print` (`🔍 Zoom IN`…); si no está, la tecla no llegó y el resultado no dice
  nada. Para hacerlo repetible, el evento se inyecta envolviendo `pygame.event.get` desde un script
  (LEC-004).

## Medir

La regla de base, que una mejora del aprendizaje se demuestra contra la línea base sin evolución
(LEC-001), está en el `CLAUDE.md`.
- **Una corrida que se quiera comparar con otra lleva semilla fija** (`--semilla`): la misma semilla da
  el mismo CSV byte a byte. Un test de una propiedad del mundo (que algo se alcanza, que nada se pisa) se
  corre también contra el código de antes del cambio: lo que falla allá es de antes, va como bug y el
  test lo deja afuera con su ID (LEC-020).
- **Una tabla que compara experimentos se llena con la misma cuenta en cada fila,** sobre los CSV,
  también donde el razonamiento dice que da 0 (LEC-016). Una proyección de lo que hace un cambio
  cambia solo lo que el cambio toca: si promedia también la variable con que se mide, sobreestima (LEC-021).
- **Un criterio fijado antes de medir lleva un tamaño mínimo, no solo "K de N semillas",** y se lee con
  un control o una medida independiente: 4 de 5 sale por azar el 19% de las veces (LEC-018). Si la
  medida independiente es una proporción o un cociente contra la línea base, antes de fijarla se cuentan
  sus casos en la línea base publicada más parecida: con 0 o casi, no dice nada (LEC-024). Y si se compara por semilla, se
  fija antes cuántos casos necesita una semilla para contar como comparable: con uno solo, "acompaña" por azar (LEC-032).
- **Antes de medir si un paso se aprende con un sensor que guía (la brújula), se corre su seguidor
  perfecto desde donde arranca ese paso:** si el seguidor no llega, la falla no es de la red (LEC-025). Y si el
  seguidor decide entre opciones que se le presentan a Fer (a qué punto apunta un sensor nuevo), se corre antes de
  preguntar, y la pregunta lleva el número (LEC-033).
- **Un umbral que sale de un prototipo vale para ese prototipo:** antes de fijarlo para un programado, se comparan las
  dos reglas por regla (cómo gira, cómo se destraba, cómo come) o se mide el programado; si el número no se traslada,
  el prototipo con las reglas nuevas de a una dice cuál lo cambia (LEC-035).
- **Un experimento que cambia más de una cosa contra su comparación lleva el control que cambia una
  sola:** si el efecto aparece donde difieren las dos, sin ese control no se atribuye (LEC-019).
- **En un diagnóstico que anota varios factores por caso, el que parece la causa se cruza con los otros antes de elegir
  su rama:** si dos van juntos (la manzana lejos con un árbol al lado), la tabla de uno solo se lleva el efecto del
  otro. Se mira el efecto dentro de cada tramo del otro factor (LEC-044).
- **Una medida "por px" o "por tick" de un recurso compartido y finito se sesga en contra de la
  población que más lo consume:** con evolución se comen casi todas las manzanas. Se mide con algo que
  no dependa de cuánto queda: la red, o dentro de la misma generación (LEC-022).
- **Si la población transforma el mundo en que entrena** (lo tala, lo agota o lo llena), un examen en el mundo del
  comienzo mide la generalización a otro mundo. Antes de fijar dónde se examina, se mira cómo queda el mundo de la
  corrida, y la lectura informa también el examen en el mapa de la corrida, sin criterio (LEC-037).
- **Un aprendiz con una política que sortea (PPO) se examina como decide en su corrida:** su salida más alta es otra
  política. Antes de fijar cómo se examina, se corre el examen de las dos maneras con un cerebro entrenado; si difieren,
  la otra se informa sin criterio (LEC-038). Si así el brazo que aprende y la línea base se examinan con reglas
  distintas, antes de escribir el criterio se examina el brazo que aprende en su tick 0, en cada semilla: los mínimos se
  escriben contra ese piso, no contra la línea base ni contra una sola semilla (LEC-040).
- **Un parámetro que cambia el mundo de la corrida puede cambiar también el examen,** si el examen lo lee (en el núcleo
  nuevo, el examen recibe los parámetros de la corrida). Antes de un piloto o de un flag, se buscan sus lecturas y se
  controla el examen del tick 0 contra el de la corrida sin el cambio: con el mismo cerebro, byte a byte (LEC-041).
- **Si una condición del criterio queda cerca de su umbral, la rama la decide la ventana que se lee.** La lectura
  informa, sin criterio, cuántas semillas la cumplen en cada ventana de exámenes que no se pisan; si cambia de lado según
  la ventana, un cambio que la quiera mover tiene que moverla más que su desvío entre ventanas (LEC-042).
- **Un control de igualdad entre dos corridas no lo prueba la misma corrida en los dos lados,** que
  siempre da igual: lo que sale de una columna redondeada del CSV (las manzanas, de `f_comida`) se
  compara con la tolerancia del redondeo desde el principio (LEC-023).
- **Antes de leer lo que ve la selección, o de sugerir un cambio de pesos, se cuenta cuántos agentes
  tienen el fitness en el tope de 100,** por ventana: entre ellos la selección no distingue nada. Con la
  cadena aprendida, en la referencia NA, son el 74% (LEC-028). Con `FITNESS_SIN_TOPE`, el fitness del
  CSV es la suma: el de 0 a 100 está en `fitness_con_tope` de `agentes_*.csv`.
- **Antes de cambiar la escala de una variable, se buscan todas sus lecturas,** también las que usan su
  promedio, su desvío o su orden, no solo las que la comparan con un número; y se mide en la referencia
  cuánto actúa cada una. La mutación adaptativa lee el desvío del fitness (LEC-030).
- **Un control de que un switch prendido cambia solo ciertas columnas tiene que verlas cambiar,** y
  se anota en cuántas filas. Si no cambian, la corrida no ejercita el switch: se fuerza el caso
  (`pesos=`) y se repite (LEC-029).
- **El scratchpad es de una sola sesión.** Un CSV de referencia que otra sesión tiene que comparar
  deja su SHA-256 en la bitácora, con el commit desde el que se regenera (LEC-011).

## Editar archivos

- **Después de editar código, revisar `git diff` por líneas que eran solo espacios.** El Edit vacía
  las líneas en blanco con espacios que van en el texto nuevo, y muchos archivos (CRLF) las tienen.
  Devolverlas para que el diff muestre solo lo que se quiso cambiar (LEC-002). Para mirar finales
  de línea, el `grep` de Git Bash quita los CR salvo con `-U`: contar bytes con Python (LEC-003);
  y `git show HEAD:archivo` da el blob en LF (`core.autocrlf`): para comparar contra HEAD, sin los
  CR de los dos lados (LEC-009).
  En un archivo CRLF, nunca `sed -i`: lo deja entero en LF y `git diff` no lo muestra (LEC-005). Y en un script de
  Python, nunca `read_text`/`write_text`: en Windows, `write_text` deja en CRLF un archivo LF entero. Se leen y escriben
  bytes, conservando el final de línea de cada archivo, y después se cuentan (LEC-027). Lo que git escribe en la copia
  de trabajo (`stash pop`, `checkout`, `restore`) vuelve en CRLF: contarlo y devolverle sus finales (LEC-043).
  Son CRLF `main.py`, `config.py`, `advanced_agent.py`, `world.py`, `obstacles.py`, `stats.py`, `renderer.py`, `README.md` y otros de
  `src/` viejos; los docs, `mediciones/`, los tests, `CLAUDE.md`, `experimento.py`, `boletin.py` y los archivos nuevos,
  LF.
  Un script de edición escrito con Write pierde los espacios de sus líneas en blanco: que compare
  contra el archivo con los espacios finales recortados y devuelva las líneas que no cambió (LEC-007).
  El texto de un Edit no termina en un espacio: lo pierde, y la línea cambia sin que nadie lo quiera (LEC-031).

## El editor

- **El editor tiene que usar el Python del `.venv`.** Con el Python global (Microsoft Store), la
  extensión Pylint marca "Unable to import 'pygame'" aunque el código corra bien.
  `.vscode/settings.json` lo fija; si vuelve a aparecer: `Ctrl+Shift+P` → *Python: Select
  Interpreter* → `.venv` (DIAG-24). Los `E1101: Module 'pygame' has no … member` de Pylint son
  falsos: `pylint.args` en ese mismo archivo le deja ver los miembros de pygame (DIAG-26).
