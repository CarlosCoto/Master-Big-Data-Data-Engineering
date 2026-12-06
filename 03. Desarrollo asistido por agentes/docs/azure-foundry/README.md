# Claude Code con gpt-oss-120b en Azure AI Foundry

Esta guía es para quien **no tiene cuenta de Claude** (Pro, Max, Team o Enterprise) ni API key de Anthropic. Sin
cuenta solo puede usarse **la CLI de Claude Code**: la aplicación de escritorio y la extensión del IDE piden iniciar
sesión con una cuenta de Claude.

La idea es desplegar el modelo `gpt-oss-120b` en [Azure AI Foundry](https://ai.azure.com/) con tu **cuenta de la UCM**
y conectar la CLI a ese despliegue a través de [LiteLLM](https://docs.litellm.ai/).

## Cómo funciona

Claude Code habla el formato de la API de Anthropic y Azure AI Foundry el de OpenAI. **LiteLLM** hace de proxy entre
los dos: la CLI envía las peticiones a LiteLLM en `localhost` y LiteLLM las reenvía a tu despliegue de Azure a
través de su endpoint compatible con OpenAI (`/openai/v1`).

```text
claude (CLI)  ──►  LiteLLM (localhost:4000)  ──►  Azure AI Foundry (gpt-oss-120b)
```

## 1. Acceder a Azure con tu cuenta de la UCM

Como estudiante tienes una cuenta de la UCM con la que puedes entrar en Azure, así que no hace falta crear una
cuenta nueva. Entra en [ai.azure.com](https://ai.azure.com/) e inicia sesión con ella.

## 2. Desplegar `gpt-oss-120b` en Azure AI Foundry

Por temas de capacidad, en la cuenta de Azure de la UCM **solo tendréis acceso a `gpt-oss-120b`**. Este modelo no
aparece al buscarlo en el catálogo de Foundry, así que hay que abrirlo con un enlace directo.

La interfaz de Azure AI Foundry cambia con frecuencia, así que los nombres de los menús pueden variar un poco.

1. En [ai.azure.com](https://ai.azure.com/), crea un **proyecto**. Al crearlo, Foundry crea también un **recurso de
   Azure** con el nombre que elijas. Anota ese nombre: es `<tu-recurso>` en el resto de la guía.
2. Con el proyecto abierto, abre **otra pestaña** en el mismo navegador y entra en
   [https://ai.azure.com/catalog/models/gpt-oss-120B](https://ai.azure.com/catalog/models/gpt-oss-120B). Pulsa
   **Sign in** si te lo pide y despliega el modelo en tu proyecto desde esa página. No lo busques en el catálogo:
   no lo vas a encontrar.
3. En la página de información general del proyecto, copia la **clave** (API key).

Con el nombre del recurso se forma la URL base del endpoint:

```text
https://<tu-recurso>.services.ai.azure.com/openai/v1
```

Trata la clave como una contraseña: no la pegues en chats, en el código ni en ficheros del repositorio. Si se
expone, regenérala desde el portal de Azure.

## 3. Instalar la CLI de Claude Code

Sigue la [guía de instalación de Claude Code](https://docs.claude.com/en/docs/claude-code/setup). Por ejemplo:

**Windows** (PowerShell):

```powershell
irm https://claude.ai/install.ps1 | iex
```

**macOS y Linux:**

```bash
curl -fsSL https://claude.ai/install.sh | bash
```

Comprueba la instalación con `claude --version`.

## 4. Configurar y arrancar LiteLLM

Crea una carpeta fuera del repositorio (por ejemplo, `~/litellm`) con un fichero `config.yaml`:

```yaml
model_list:
  - model_name: gpt-aula
    litellm_params:
      model: openai/gpt-oss-120b
      api_base: os.environ/AZURE_API_BASE
      api_key: os.environ/AZURE_API_KEY

general_settings:
  master_key: master_key
```

- `model_name` es el nombre con el que Claude Code pedirá el modelo al proxy (`gpt-aula`).
- `model: openai/gpt-oss-120b` indica a LiteLLM que el endpoint usa el formato de OpenAI y que el modelo desplegado es
  `gpt-oss-120b`.
- `master_key` es la clave con la que Claude Code se autentica contra el proxy. El valor lo eliges tú: el mismo
  tiene que ir en `ANTHROPIC_AUTH_TOKEN` del `settings.json`.

La URL base y la clave de Azure se leen de variables de entorno para que no queden escritas en el fichero.

Desde esa carpeta, define las variables (sustituye `<tu-recurso>` por el nombre de tu recurso) y arranca el proxy
con uv, sin instalar LiteLLM a mano:

**Windows** (PowerShell):

```powershell
$env:AZURE_API_BASE = "https://<tu-recurso>.services.ai.azure.com/openai/v1"
$env:AZURE_API_KEY = "<clave-de-azure>"
uvx --from "litellm[proxy]" litellm --config config.yaml --port 4000
```

**macOS y Linux:**

```bash
export AZURE_API_BASE="https://<tu-recurso>.services.ai.azure.com/openai/v1"
export AZURE_API_KEY="<clave-de-azure>"
uvx --from "litellm[proxy]" litellm --config config.yaml --port 4000
```

Deja ese terminal abierto mientras trabajas: si el proxy se para, Claude Code deja de responder. Cada vez que
quieras trabajar con los ejemplos, vuelve a arrancarlo.

## 5. Configurar Claude Code

La configuración se guarda en las **settings generales de Claude Code**, el fichero `settings.json` de tu usuario.
Así sirve para todos los ejemplos sin tocar sus carpetas `.claude/`.

| Sistema | Ruta |
|---|---|
| Windows | `%USERPROFILE%\.claude\settings.json` |
| macOS y Linux | `~/.claude/settings.json` |

Si el fichero no existe, créalo con este contenido:

```json
{
  "env": {
    "ANTHROPIC_BASE_URL": "http://localhost:4000",
    "ANTHROPIC_AUTH_TOKEN": "master_key",
    "ANTHROPIC_API_KEY": "",
    "ANTHROPIC_DEFAULT_SONNET_MODEL": "gpt-aula",
    "ANTHROPIC_DEFAULT_OPUS_MODEL": "gpt-aula",
    "ANTHROPIC_DEFAULT_HAIKU_MODEL": "gpt-aula"
  },
  "model": "gpt-aula"
}
```

### Qué hace cada clave

| Clave | Valor | Para qué sirve |
|---|---|---|
| `ANTHROPIC_BASE_URL` | `http://localhost:4000` | Envía las peticiones de la CLI al proxy LiteLLM en lugar de a la API de Anthropic |
| `ANTHROPIC_AUTH_TOKEN` | `master_key` | Token con el que la CLI se autentica contra el proxy. Es el `master_key` del `config.yaml`, no la clave de Azure |
| `ANTHROPIC_API_KEY` | `""` | Vacía de forma explícita para que la CLI no use una API key de Anthropic que tengas definida en el sistema y use `ANTHROPIC_AUTH_TOKEN` |
| `ANTHROPIC_DEFAULT_SONNET_MODEL`, `ANTHROPIC_DEFAULT_OPUS_MODEL`, `ANTHROPIC_DEFAULT_HAIKU_MODEL` | `gpt-aula` | Claude Code usa internamente los alias `sonnet`, `opus` y `haiku` (por ejemplo, `haiku` en tareas auxiliares y algunos subagentes). Así los tres alias apuntan al mismo modelo del proxy |
| `model` | `gpt-aula` | Modelo con el que arranca cada sesión. Va fuera del bloque `env` porque es una opción de Claude Code, no una variable de entorno |

Los nombres de modelo son el `model_name` del `config.yaml` (`gpt-aula`), no el nombre del modelo en Azure.

## 6. Comprobar la configuración

Con el proxy arrancado, abre **otro** terminal en la carpeta de un ejemplo y ejecuta:

```bash
claude
```

Dentro de la sesión, `/status` muestra la URL base y el modelo en uso. Pide algo sencillo (por ejemplo, «lista los
ficheros de esta carpeta») para confirmar que el modelo responde y puede usar herramientas. En el terminal del proxy
verás pasar las peticiones.

## Limitaciones

- Los ejemplos están pensados para modelos Claude. Con otro modelo funcionan los mismos comandos, *skills*, *hooks* y
  subagentes, pero la calidad de las respuestas y el uso de herramientas pueden ser distintos.
- Algunas funciones dependen de la API de Anthropic y pueden no estar disponibles: búsqueda web, *prompt caching* o
  razonamiento extendido.
- El cambio de modelo con `/model` solo ofrece los modelos que hayas configurado en `settings.json`.
- El consumo del modelo se carga a tu suscripción de Azure. Puedes consultarlo en el portal de Azure.
- Para volver a usar una cuenta de Claude, borra el bloque `env` y la clave `model` de tu `settings.json` y ejecuta
  `/login`.
