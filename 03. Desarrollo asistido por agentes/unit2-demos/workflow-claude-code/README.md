# Workflow con Claude Code

Ejemplo práctico de los [*dynamic workflows*](https://code.claude.com/docs/en/workflows) de Claude Code. Un workflow
es un script de JavaScript que coordina varios subagentes. Con un skill o con subagentes sueltos, Claude decide turno
a turno qué hacer después. En un workflow lo decide **el script**: los pasos, el orden y lo que pasa de uno a otro
quedan escritos en código, y se pueden leer y volver a ejecutar.

No hace falta escribir el script a mano. El flujo habitual, y el que sigue esta demo, es este:

1. Pides a Claude un workflow para una tarea.
2. Claude escribe el script y te pide permiso para lanzarlo.
3. Sigues la ejecución en `/workflows`.
4. Si el resultado te sirve, lo guardas en `.claude/workflows/`.
5. A partir de ahí es un comando más, `/review-file`, que repite la misma orquestación cada vez.

La tarea es revisar `orders.py`, un fichero de Python con varios errores a propósito.

## Qué hay en la carpeta

```text
.claude/
└── settings.json          # Permite a los subagentes ejecutar "uv run" sin preguntar
orders.py                  # El fichero que se revisa
reference/
└── review-file.js         # Un ejemplo de script, para comparar con el que genere Claude
```

`.claude/workflows/` no existe todavía: se crea en el paso 5, cuando guardas el workflow. Git ignora esa carpeta y
`REVIEW.md`, así que la demo se puede repetir desde cero.

## Antes de empezar

- Los workflows funcionan con cuenta de Claude de pago o con clave de la API de Anthropic. Con Azure AI Foundry a
  través de LiteLLM pueden no estar disponibles.
- **En el plan Pro vienen desactivados.** Mientras lo estén, `/workflows` no aparece en la CLI y `ultracode` no hace
  nada. Para activarlos, ejecuta `/config`, busca la fila *Dynamic workflows* y ponla en `true`. El cambio se guarda
  para las siguientes sesiones. En los planes Max, Team y Enterprise ya vienen activados.
- Comprueba que funcionan: escribe `/work` y debe aparecer `/workflows` en el autocompletado. Hasta que lances
  el primer workflow (paso 1), no habrá ninguna ejecución que ver.
- Usa la **CLI de Claude Code**. El paso de guardar el workflow (la tecla `s` en `/workflows`) se hace desde la CLI.
- Abre el terminal en esta carpeta y ejecuta el fichero para ver el error de partida:

  ```bash
  uv run orders.py
  ```

## Paso a paso

### 1. Pide el workflow

Arranca Claude Code con `claude` y escribe:

```text
Usa un workflow llamado review-file para revisar orders.py. Fase "Review": dos subagentes en paralelo, uno busca
solo bugs y el otro solo problemas de estilo, y cada uno devuelve sus hallazgos en JSON (línea, problema, solución).
Fase "Report": un subagente junta los hallazgos en REVIEW.md, con una tabla de bugs y otra de estilo.
No modifiques orders.py.
```

Pedir el workflow de forma explícita ("usa un workflow") basta para que Claude escriba un script en lugar de hacer
la tarea turno a turno. Si no lo detecta, empieza el prompt con la palabra clave `ultracode:`, que siempre activa un
workflow. Si das el nombre (`review-file`), ese nombre será después el del comando.

### 2. Lee el script antes de aprobarlo

Claude Code muestra las fases previstas y pregunta si lanza el workflow. Antes de responder:

- Elige **View raw script** o pulsa `Ctrl+G` para abrir el script. Busca `export const meta` (nombre y descripción),
  las llamadas a `agent()` y la forma en que se lanzan los dos revisores en paralelo (`parallel()` o `pipeline()`).
- Después, elige **Yes, run it**.

### 3. Sigue la ejecución

El workflow se ejecuta en segundo plano y la sesión sigue libre. Para ver el progreso:

```text
/workflows
```

Verás las fases con el número de subagentes de cada una. Con `Enter` entras en una fase y después en un subagente,
donde aparecen su prompt, sus llamadas a herramientas y su resultado. Con `Esc` vuelves atrás.

Fíjate en dos cosas:

- Los dos revisores trabajan **a la vez**.
- Los resultados intermedios no llegan a la conversación: se quedan en variables del script. Claude solo recibe el
  resultado final.

Cuando termine, abre `REVIEW.md`.

### 4. Guarda el workflow

Abre otra vez `/workflows`, selecciona la ejecución y pulsa `s`. Con `Tab` eliges dónde guardarlo:

| Ubicación | Para quién |
|---|---|
| `.claude/workflows/` | Este proyecto: lo tiene todo el que clone el repositorio |
| `~/.claude/workflows/` | Tú, en todos tus proyectos |

Elige `.claude/workflows/` y pulsa `Enter`. Se crea `.claude/workflows/review-file.js`.

### 5. Vuelve a lanzarlo como comando

Borra `REVIEW.md` y lanza el workflow guardado:

```text
/review-file orders.py
```

Esta vez no hay que describir nada: el script ya dice qué subagentes lanzar y en qué orden. Al pedir permiso, Claude
Code ofrece una opción nueva, **Yes, and don't ask again**, que deja de preguntar por este workflow en este proyecto.

### 6. Compara con la referencia

Abre tu `.claude/workflows/review-file.js` junto a [reference/review-file.js](reference/review-file.js). No serán
iguales, pero tendrán la misma estructura:

| Pieza | Para qué |
|---|---|
| `export const meta = { name, description }` | El nombre es el comando (`/review-file`). Tiene que ser lo primero del fichero |
| `agent(prompt, { label, schema })` | Lanza un subagente. Con `schema`, el subagente devuelve JSON con esa forma en lugar de texto |
| `parallel()` / `pipeline(lista, fn)` | Lanzan varios subagentes a la vez. `pipeline()` lanza uno por elemento de la lista |
| `phase(título)` | Agrupa los subagentes que vienen detrás en la vista de progreso |
| `log(texto)` | Muestra un mensaje encima de las fases |
| `args` | La entrada del workflow; aquí, el fichero que se revisa |

El script no puede leer ficheros ni ejecutar comandos: eso lo hacen los subagentes, con los permisos de la sesión.
Por eso `.claude/settings.json` les permite ejecutar `uv run`: en los workflows que prueban el código (los de
[Para experimentar](#para-experimentar)), los subagentes no se paran a preguntar a mitad de la ejecución.

## La puerta de control va fuera del workflow

Un workflow no puede pararse a mitad para preguntar al usuario. Si necesitas revisar algo antes de seguir, divide el
trabajo en dos workflows o deja el último paso fuera. Aquí el workflow solo revisa: tú lees `REVIEW.md` y decides. Si
te parece bien, pídeselo a Claude:

```text
Aplica las correcciones de REVIEW.md a orders.py y comprueba que uv run orders.py termina sin errores
```

Para repetir la demo desde cero, deshaz los cambios con `git checkout orders.py` y borra `REVIEW.md` y
`.claude/workflows/`.

## Para experimentar

- Pide a Claude que añada un tercer revisor al workflow guardado (por ejemplo, uno que proponga tests). Antes,
  ejecuta `/workflow-authoring` para que cargue la referencia de cómo se escriben los scripts. Después ejecuta
  `/reload-skills` y lanza otra vez `/review-file`.
- Pide un workflow que repita una tarea hasta que salga bien: `usa un workflow para corregir orders.py y
  ejecutar uv run orders.py hasta que termine sin errores o dos rondas seguidas no avancen`. El bucle lo lleva el
  script, no Claude.
- Pide la misma revisión sin workflow ("revisa orders.py con dos subagentes y escribe REVIEW.md") y compara: sin un
  script, Claude puede seguir pasos distintos cada vez.
