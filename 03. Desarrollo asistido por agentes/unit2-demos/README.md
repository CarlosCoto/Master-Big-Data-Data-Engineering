# Demos de la Unidad 2

Cuatro ejemplos pequeños e independientes.

| Carpeta | Qué se ve | Necesita |
|---|---|---|
| [caveman-copilot](caveman-copilot/README.md) | El skill Caveman en GitHub Copilot: respuestas más cortas, con menos tokens y el mismo contenido técnico. Incluye dos hooks sencillos para Copilot CLI | VS Code con GitHub Copilot Chat o Copilot CLI |
| [duckdb-mcp-copilot](duckdb-mcp-copilot/README.md) | GitHub Copilot consulta una base de datos DuckDB a través del servidor MCP oficial de MotherDuck, conectado por HTTP y en solo lectura | uv y VS Code con GitHub Copilot Chat o Copilot CLI |
| [function-calling](function-calling/README.md) | *Function calling* (*tool use*) con la API de Claude: el modelo pide herramientas, el programa las ejecuta y le devuelve los resultados | uv y una clave de la API de Anthropic |
| [workflow-claude-code](workflow-claude-code/README.md) | *Dynamic workflows* de Claude Code paso a paso: pedir un workflow que revisa un fichero con dos subagentes en paralelo, seguirlo en `/workflows`, guardarlo en `.claude/workflows/` y volver a lanzarlo como comando | Claude Code con cuenta de pago o clave de la API, y uv |

Abre cada ejemplo desde su propia carpeta. La instalación de las herramientas está en el
[README principal](../README.md#instalación).
