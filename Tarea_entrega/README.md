
# traficFines

Paquete Python para descargar, almacenar, limpiar y analizar datos de multas de tráfico publicados en el portal de datos abiertos del Ayuntamiento de Madrid.

## Características

- Descarga de datos de multas de circulación en formato CSV.
- Almacenamiento y recuperación de datos mediante un sistema de caché.
- Gestión de caché basada en nombres de archivo y URL.
- Limpieza y normalización de los datos mediante pandas.
- Análisis de las multas por fecha, hora y calificación.
- Cálculo de importes máximos y mínimos de las multas.
- Generación de gráficos para visualizar los resultados.

## Requisitos

- Python 3.13 o superior.
- uv para la gestión del entorno virtual y las dependencias.

## Instalación

1. Descomprimir el archivo ZIP en el directorio deseado.
2. Abrir una terminal en la carpeta raíz del proyecto.
3. Instalar las dependencias y preparar el entorno virtual:

   ```bash
   uv sync
   ```

4. Ejecutar los comandos del proyecto utilizando `uv run`.

## Estructura del proyecto

```text
Tarea_entrega/
├── dist/
│   └── traficfines-0.1.0-py3-none-any.whl
├── Notebooks/
│   ├── enunciado_con_soluciones.ipynb
│   └── comprobaciones.ipynb
├── src/
│   └── traficFines/
│       ├── __init__.py
│       ├── cache.py
│       └── madridFines.py
├── tests/
│   ├── data/
│   ├── test_cache.py
│   └── test_madridFines.py
├── .python-version
├── pyproject.toml
├── README.md
└── uv.lock
```

## Sistema de caché

El módulo `cache.py` implementa un sistema de almacenamiento local basado en ficheros que permite reutilizar datos y evitar operaciones de descarga innecesarias.

La caché se almacena por defecto en el directorio `~/.my_cache`, situado en el directorio personal del usuario. Cada aplicación dispone de su propio subdirectorio.

### Clase Cache

La clase `Cache` gestiona el almacenamiento y recuperación de datos de texto mediante ficheros locales.

Su inicialización requiere dos parámetros:

- `app_name`: nombre de la aplicación, utilizado para identificar su directorio de caché.
- `obsolescence`: periodo de validez de los datos, expresado en días.

Principales métodos:

| **Método** | **Descripción** |
|---|---|
| `set(name: str, data: str)` | Guarda datos de texto en un fichero. |
| `exists(name: str) -> bool` | Comprueba si existe un fichero. |
| `load(name: str) -> str` | Recupera el contenido de un fichero. |
| `how_old(name: str) -> float` | Calcula su antigüedad en milisegundos. |
| `delete(name: str) -> None` | Elimina un fichero concreto. |
| `clear() -> None` | Elimina todos los ficheros de la caché. |

Ejemplo de uso:

```python
from traficFines.cache import Cache

cache = Cache("mi_aplicacion", 7)

# Guardar datos
cache.set("datos.txt", "Contenido de ejemplo")

# Comprobar si existen
if cache.exists("datos.txt"):
    # Recuperar datos
    contenido = cache.load("datos.txt")
    print(contenido)

    # Consultar antigüedad
    print(f"Antigüedad: {cache.how_old('datos.txt')} ms")

# Eliminar un fichero
cache.delete("datos.txt")

# Limpiar todos los ficheros de la caché
cache.clear()
```

### Clase CacheURL

La clase `CacheURL` hereda de `Cache` y permite gestionar respuestas obtenidas mediante peticiones HTTP.

Su funcionamiento se basa en los siguientes pasos:

1. Genera un identificador MD5 a partir de la URL y los parámetros de la petición.
2. Comprueba si existe una respuesta almacenada.
3. Verifica si la respuesta sigue dentro del periodo de validez configurado.
4. Si la respuesta es válida, recupera el contenido de la caché.
5. Si no existe o ha caducado, realiza una nueva petición HTTP y almacena el resultado.

El método `get()` admite parámetros adicionales de `requests.get()`, como `timeout`, `headers` o `params`.

Principales métodos:

| **Método** | **Descripción** |
|---|---|
| `get(url: str, **kwargs: Any) -> str` | Descarga una URL o recupera su contenido de la caché. |
| `exists(url: str, **kwargs: Any) -> bool` | Comprueba si existe una entrada asociada a la petición. |
| `load(url: str, **kwargs: Any) -> str` | Recupera el contenido almacenado. |
| `how_old(url: str, **kwargs: Any) -> float` | Calcula la antigüedad de la respuesta almacenada en milisegundos. |
| `delete(url: str, **kwargs: Any) -> None` | Elimina la entrada asociada a la petición. |
| `clear() -> None` | Elimina todos los ficheros de la caché. |

Ejemplo de uso:

```python
from traficFines.cache import CacheURL

cache = CacheURL("mi_aplicacion", 7)

url = "https://ejemplo.com/datos"

# Descargar o recuperar el contenido de la caché
contenido = cache.get(url, timeout=30)

print(contenido)
# Comprobar si la petición está almacenada
print(cache.exists(url, timeout=30))

# Consultar la antigüedad
print(f"Antigüedad: {cache.how_old(url, timeout=30)} ms")

# Eliminar la entrada
cache.delete(url, timeout=30)
```

Las respuestas HTTP se almacenan como texto utilizando la codificación `latin1` para preservar los bytes originales de la respuesta.


## Gestión y análisis de multas de Madrid

El módulo `madridFines.py` permite obtener, almacenar, limpiar y analizar los datos de multas de circulación publicados en el portal de datos abiertos del Ayuntamiento de Madrid.

### Función get_url()

La función `get_url(year, month)` obtiene la URL del archivo CSV correspondiente a un mes y año determinados.

Para ello:

1. Accede a la página de descargas del conjunto de datos de multas de circulación.
2. Localiza el recurso correspondiente al mes y año solicitados.
3. Accede a la página del recurso.
4. Identifica el enlace de descarga y devuelve su URL completa.

Los parámetros deben ser válidos: el año debe ser un entero de cuatro cifras y el mes debe estar comprendido entre 1 y 12.

Si se produce algún error durante el acceso o no se encuentra el recurso solicitado, se genera una excepción `MadridError`.

### Clase MadridFines

La clase `MadridFines` centraliza la gestión de los datos de multas y utiliza `CacheURL` para evitar descargar repetidamente información que ya está almacenada.

Su inicialización requiere dos parámetros:

- `app_name`: nombre de la aplicación que identifica el directorio de caché.
- `obsolescence`: periodo de validez de los datos almacenados, expresado en días.

#### Propiedades principales

| Propiedad | Descripción |
|---|---|
| `cacheurl` | Devuelve el gestor de caché asociado al objeto. |
| `data` | Devuelve una copia del DataFrame con los datos cargados. |
| `loaded` | Devuelve una copia de la lista de meses y años cargados. |

La propiedad `data` devuelve una copia del DataFrame para evitar modificaciones accidentales sobre los datos internos del objeto.

#### Principales métodos

| Método | Descripción |
|---|---|
| `load(year: int, month: int, cacheurl: CacheURL) -> pd.DataFrame` | Descarga o recupera de la caché los datos de un mes y los carga en un DataFrame. |
| `clean_cache() -> None` | Elimina los elementos almacenados en la caché asociada. |
| `clean(df: pd.DataFrame) -> None` | Limpia y normaliza los datos del DataFrame recibido, modificándolo directamente. |
| `add(year: int, month: int \| None = None) -> None` | Añade los datos de un mes o de un año completo al conjunto de datos. |
| `fines_hour(fig_name: str) -> None` | Genera y guarda un gráfico con la distribución de multas por hora. |
| `fines_calification() -> pd.DataFrame` | Devuelve el número de multas por calificación, mes y año. |
| `total_payment() -> pd.DataFrame` | Calcula los importes máximos y mínimos de las multas agrupados por mes y año. |

#### Limpieza y preparación de los datos

El método `clean()` realiza las siguientes operaciones:

- Normaliza los nombres de las columnas y elimina caracteres no deseados.
- Unifica los nombres de las columnas de coordenadas.
- Elimina espacios en blanco de los valores de texto.
- Limpia y convierte las columnas numéricas.
- Genera una columna `fecha` combinando el año, el mes y la hora de cada registro.

Este método modifica directamente el DataFrame recibido y no devuelve ningún valor.

#### Incorporación de datos

El método `add()` permite incorporar información al conjunto de datos:

- Si se especifica un mes, carga únicamente ese periodo.
- Si no se especifica el mes, carga los doce meses del año.
- Evita volver a cargar los meses que ya están incorporados.
- Limpia los datos antes de añadirlos al DataFrame interno.

Los periodos cargados se registran mediante tuplas `(mes, año)`.

#### Análisis de los datos

La clase proporciona dos métodos para obtener información agregada:

**`fines_calification()`**

Devuelve una tabla con el número de multas clasificadas como `GRAVE`, `LEVE` y `MUY GRAVE`, agrupadas por mes y año. Incluye las tres categorías aunque alguna no tenga registros.

**`total_payment()`**

Calcula dos escenarios de recaudación:

- **MÁXIMO:** suma de los importes de todas las multas sin aplicar descuentos.
- **MÍNIMO:** suma de los importes aplicando una reducción del 50 % a las multas que tienen disponible el descuento.

Los resultados se agrupan por mes y año.

#### Representación gráfica

El método `fines_hour(fig_name)` genera un gráfico de líneas que representa el número de multas por hora del día.

Cada línea corresponde a un mes y año cargados, lo que permite comparar la distribución horaria de las multas entre distintos periodos.

El gráfico se guarda en la ruta indicada mediante `fig_name`.

### Ejemplo de uso

El siguiente ejemplo muestra cómo inicializar el gestor, cargar los datos de diciembre de 2024 y realizar algunos análisis:

```python
from traficFines.madridFines import MadridFines

# Inicializar el gestor de multas
madrid = MadridFines("multas_madrid", 30)

# Cargar los datos de diciembre de 2024
madrid.add(2024, 12)

# Consultar los datos cargados
df = madrid.data

# Consultar los periodos incorporados
print(madrid.loaded)

# Obtener el número de multas por calificación
print(madrid.fines_calification())

# Calcular los importes máximos y mínimos
print(madrid.total_payment())

# Generar un gráfico de multas por hora
madrid.fines_hour("multas_por_hora.png")
```

Para cargar todos los meses de un año, basta con omitir el parámetro `month`:

```python
madrid.add(2024)
```

Si se desea eliminar la información almacenada en la caché:

```python
madrid.clean_cache()
```

Esta operación limpia los archivos de caché, pero no elimina los datos que ya están cargados en el objeto `MadridFines`.


## Notebooks

El directorio `Notebooks/` contiene los notebooks utilizados durante el desarrollo del proyecto:

- `enunciado_con_soluciones.ipynb`: correspondiente a la primera etapa, en la que se desarrolla el análisis exploratorio de los datos de multas de circulación de Madrid.
- `comprobaciones.ipynb`: notebook final dedicado a las comprobaciones del proyecto.


## Pruebas y cobertura

El proyecto incluye un conjunto de pruebas automatizadas desarrollado con `pytest` para verificar el correcto funcionamiento de las clases y funciones implementadas.

Las pruebas se encuentran en el directorio `tests/` y utilizan datos de prueba, directorios temporales y simulaciones de peticiones HTTP para evitar depender de servicios externos o modificar la caché real del usuario.

El proyecto alcanza un 100 % de cobertura de código en los módulos analizados.

### Ejecutar las pruebas

Para ejecutar todas las pruebas del proyecto:

```bash
uv run pytest
```

### Comprobar la cobertura

Para ejecutar las pruebas y obtener un informe de cobertura:

```bash
uv run pytest --cov=traficFines --cov-report=term-missing
```

El informe muestra el porcentaje de cobertura de cada módulo y las líneas de código que no han sido ejecutadas durante las pruebas.

### Comprobación de tipos

El proyecto también utiliza `mypy` para comprobar los tipos estáticos del código fuente:

```bash
uv run mypy src/traficFines
```
