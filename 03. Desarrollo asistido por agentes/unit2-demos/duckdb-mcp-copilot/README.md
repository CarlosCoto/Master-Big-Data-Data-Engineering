# duckdb-mcp-copilot

GitHub Copilot consulta una base de datos DuckDB a través de un servidor MCP ya existente:
[mcp-server-motherduck](https://github.com/motherduckdb/mcp-server-motherduck), el servidor oficial de MotherDuck
para DuckDB. No hay que programar nada: el servidor se instala y se lanza con `uvx`.

El servidor usa el **transporte HTTP**. Con stdio, el cliente (Copilot) arranca el servidor como un proceso hijo y
habla con él por la entrada y la salida estándar. Con HTTP, el servidor se ejecuta por su cuenta en un terminal y
Copilot se conecta a una URL. Así, un mismo servidor puede atender a varios clientes a la vez (VS Code y Copilot CLI,
por ejemplo) o estar en otra máquina.

## Qué hay en la carpeta

```text
.vscode/mcp.json   # Configuración del servidor para Copilot Chat en VS Code (clave "servers")
.mcp.json          # La misma configuración para Copilot CLI (clave "mcpServers")
build_db.py        # Crea data/shop.duckdb, una tienda online pequeña con datos de ejemplo
```

La base de datos tiene tres tablas: `customers` (25 filas), `products` (10) y `orders` (150). Lleva a propósito
cuatro problemas de calidad de datos para que Copilot los encuentre. Git ignora `data/shop.duckdb`, porque se genera
con `build_db.py`.

El servidor ofrece cuatro herramientas: `list_databases`, `list_tables`, `list_columns` y `execute_query`. Por
defecto abre la base de datos en **solo lectura**, así que Copilot puede consultar pero no modificar nada.

## Probarlo

Hace falta [uv](https://docs.astral.sh/uv/) y VS Code con GitHub Copilot Chat o Copilot CLI.

1. Desde esta carpeta, crea la base de datos:

   ```bash
   uv run build_db.py
   ```

2. Arranca el servidor MCP por HTTP y deja el terminal abierto:

   ```bash
   uvx mcp-server-motherduck --transport http --port 8000 --db-path data/shop.duckdb
   ```

   Cuando aparezca `Uvicorn running on http://127.0.0.1:8000`, el servidor está listo. La dirección del servidor es
   `http://127.0.0.1:8000/mcp`.

3. Conecta Copilot.
   - **VS Code**: abre esta carpeta y después `.vscode/mcp.json`. Pulsa **Start** encima del servidor `duckdb`.
     Abre Copilot Chat en modo **Agent**. En el selector de herramientas deben aparecer las cuatro del servidor.
   - **Copilot CLI**: abre otro terminal en esta carpeta y ejecuta `copilot`. La CLI lee `.mcp.json` cuando
     confirmas que confías en la carpeta. Con `/mcp` puedes ver el servidor y sus herramientas.

4. Haz preguntas sobre los datos. Copilot pide permiso antes de usar cada herramienta y muestra la SQL que ejecuta.

   ```text
   ¿Qué tablas hay en la base de datos y qué columnas tiene cada una?
   ```

   ```text
   ¿Cuáles son los tres productos que más ingresos han generado? Cuenta solo los pedidos completados.
   ```

   ```text
   Revisa la calidad de los datos: busca emails duplicados, valores nulos, cantidades imposibles y pedidos de
   clientes que no existen.
   ```

   ```text
   Borra los pedidos cancelados.
   ```

   La última petición falla: el servidor rechaza el `DELETE` porque la base de datos está en solo lectura. Para dar
   permiso de escritura habría que arrancar el servidor con `--read-write`.

En el terminal del servidor se ven las peticiones HTTP que llegan desde Copilot.

## Los problemas de calidad que debería encontrar

| Tabla | Problema |
|---|---|
| `customers` | Dos clientes con el mismo email |
| `customers` | Un cliente sin país (`country` nulo) |
| `orders` | Un pedido con cantidad negativa |
| `orders` | Un pedido del cliente `999`, que no existe en `customers` |

Si Copilot no los encuentra todos, pídele que lo compruebe tabla por tabla.

## Seguridad

- El servidor escucha solo en `127.0.0.1`, así que solo se puede conectar desde tu máquina. No tiene autenticación:
  no lo arranques con `--host 0.0.0.0`.
- Por defecto, la conexión es de solo lectura. Es la mejor opción para que un agente explore datos.
- Los resultados se limitan a 1024 filas y 50 000 caracteres (`--max-rows` y `--max-chars`). Así no se llena el
  contexto del modelo.

Para que Copilot arranque el servidor él mismo, sin terminal aparte, se usa el transporte stdio. En `.vscode/mcp.json`
sería así:

```json
{
  "servers": {
    "duckdb": {
      "type": "stdio",
      "command": "uvx",
      "args": ["mcp-server-motherduck", "--db-path", "${workspaceFolder}/data/shop.duckdb"]
    }
  }
}
```
