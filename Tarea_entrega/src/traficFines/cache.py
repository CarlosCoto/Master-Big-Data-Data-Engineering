import hashlib
import json
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import sys
import requests

CACHE_DIR: Path = Path.home() / ".my_cache"

class CacheError(Exception):
    """Excepción general para los errores del módulo caché."""
    pass

class Cache:
    """
    Gestiona el almacenamiento y recuperación de datos mediante
    una caché basada en ficheros locales.
    """

    def __init__(self, app_name: str, obsolescence: int) -> None:
        """
        Inicializa una caché para una aplicación.

        Args:
            app_name (str): Nombre de la aplicación.
            obsolescence (int): Número de días durante los que los datos
                de la caché se consideran válidos. Debe ser mayor o igual
                que cero.

        Raises:
            CacheError: Si el nombre de la aplicación no es válido o
                el periodo de obsolescencia no es un entero válido.
        """
        if not isinstance(app_name, str) or not app_name.strip():
            raise CacheError("El nombre de la aplicación no es válido.")

        if not isinstance(obsolescence, int) or isinstance(obsolescence, bool) or obsolescence < 0:
            raise CacheError("La obsolescencia debe ser un entero mayor o igual que cero.")

        self._app_name: str = app_name
        self._obsolescence: int = obsolescence
        self._cache_dir: str = str(CACHE_DIR / app_name)

        Path(self._cache_dir).mkdir(parents=True, exist_ok=True)

    @property
    def app_name(self) -> str:
        """
        Devuelve el nombre de la aplicación asociada a la caché.

        Returns:
            str: Nombre de la aplicación.
        """
        return self._app_name

    @property
    def cache_dir(self) -> str:
        """
        Devuelve la ruta del directorio de almacenamiento de la caché.

        Returns:
            str: Ruta del directorio de caché.
        """
        return self._cache_dir

    @property
    def obsolescence(self) -> int:
        """
        Devuelve el periodo de validez de los datos almacenados.

        Returns:
            int: Número de días durante los que los datos se consideran
                válidos.
        """
        return self._obsolescence

    def set(self, name: str, data: str) -> None:
        """
        Guarda datos en un fichero del directorio de caché.

        Args:
            name (str): Nombre del fichero donde se almacenarán los datos.
            data (str): Contenido que se desea guardar.

        Raises:
            CacheError: Si se produce un error al escribir el fichero.

        Examples:
            >>> from unittest.mock import patch
            >>> with tempfile.TemporaryDirectory() as temp_dir:
            ...     with patch.dict(vars(sys.modules[Cache.__module__]), {"CACHE_DIR": Path(temp_dir)}):
            ...         cache = Cache("ejemplo", 7)
            ...         cache.set("datos.txt", "Contenido de prueba")
            ...         print(cache.exists("datos.txt"))
            True
        """
        try:
            ruta_fichero = Path(self._cache_dir) / name
            ruta_fichero.write_text(data, encoding="utf-8")
        except (OSError, ValueError) as error:
            raise CacheError(f"No se pudieron guardar los datos: {error}") from error

    def exists(self, name: str) -> bool:
        """
        Comprueba si existe un fichero en el directorio de caché.

        Args:
            name (str): Nombre del fichero cuya existencia se desea comprobar.

        Returns:
            bool: True si el fichero existe y es un fichero regular,
                False en caso contrario.

        Examples:
            >>> from unittest.mock import patch
            >>> with tempfile.TemporaryDirectory() as temp_dir:
            ...     with patch.dict(vars(sys.modules[Cache.__module__]), {"CACHE_DIR": Path(temp_dir)}):
            ...         cache = Cache("ejemplo", 7)
            ...         cache.set("datos.txt", "Contenido de prueba")
            ...         print(cache.exists("datos.txt"))
            ...         print(cache.exists("inexistente.txt"))
            True
            False
        """
        ruta_fichero = Path(self._cache_dir) / name
        return ruta_fichero.is_file()

    def load(self, name: str) -> str:
        """
        Recupera el contenido de un fichero del directorio de caché.

        Args:
            name (str): Nombre del fichero cuyo contenido se desea recuperar.

        Returns:
            str: Contenido del fichero como cadena de texto.

        Raises:
            CacheError: Si el fichero no existe, no se puede leer o
                su contenido no puede decodificarse como UTF-8.

        Examples:
            >>> from unittest.mock import patch
            >>> with tempfile.TemporaryDirectory() as temp_dir:
            ...     with patch.dict(vars(sys.modules[Cache.__module__]), {"CACHE_DIR": Path(temp_dir)}):
            ...         cache = Cache("ejemplo", 7)
            ...         cache.set("datos.txt", "Contenido de prueba")
            ...         print(cache.load("datos.txt"))
            Contenido de prueba
        """
        ruta_fichero = Path(self._cache_dir) / name

        try:
            return ruta_fichero.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as error:
            raise CacheError(f"No se pudo recuperar el fichero '{name}': {error}") from error

    def how_old(self, name: str) -> float:
        """
        Calcula la antigüedad de un fichero de la caché en milisegundos.

        Args:
            name (str): Nombre del fichero cuya antigüedad se desea consultar.

        Returns:
            float: Tiempo transcurrido desde la última modificación del
                fichero, expresado en milisegundos.

        Raises:
            CacheError: Si el fichero no existe o no se puede consultar
                su fecha de modificación.

        Examples:
            >>> from unittest.mock import patch
            >>> with tempfile.TemporaryDirectory() as temp_dir:
            ...     with patch.dict(vars(sys.modules[Cache.__module__]), {"CACHE_DIR": Path(temp_dir)}):
            ...         cache = Cache("ejemplo", 7)
            ...         cache.set("datos.txt", "Contenido de prueba")
            ...         print(cache.how_old("datos.txt") >= 0)
            True
        """

        ruta_fichero = Path(self._cache_dir) / name

        try:
            fecha_modificacion = ruta_fichero.stat().st_mtime
            fecha_actual = datetime.now(timezone.utc).timestamp()

            antiguedad = fecha_actual - fecha_modificacion

            return antiguedad * 1000

        except OSError as error:
            raise CacheError(f"No se pudo consultar la antigüedad de '{name}': {error}") from error

    def delete(self, name: str) -> None:
        """
        Elimina un fichero del directorio de caché.

        Args:
            name (str): Nombre del fichero que se desea eliminar.

        Raises:
            CacheError: Si se produce un error del sistema de archivos
                al intentar eliminar el fichero.

        Examples:
            >>> from unittest.mock import patch
            >>> with tempfile.TemporaryDirectory() as temp_dir:
            ...     with patch.dict(vars(sys.modules[Cache.__module__]), {"CACHE_DIR": Path(temp_dir)}):
            ...         cache = Cache("ejemplo", 7)
            ...         cache.set("datos.txt", "Contenido de prueba")
            ...         cache.delete("datos.txt")
            ...         print(cache.exists("datos.txt"))
            False

        Notes:
            - Si el fichero no existe, la operación no produce ningún error.
            - Solo se elimina el fichero indicado, no el directorio de caché.
        """
        ruta_fichero = Path(self._cache_dir) / name

        try:
            ruta_fichero.unlink(missing_ok=True)
        except OSError as error:
            raise CacheError(f"No se pudo eliminar el fichero '{name}': {error}") from error

    def clear(self) -> None:
        """
        Elimina todos los ficheros del directorio de caché.

        Raises:
            CacheError: Si se produce un error del sistema de archivos
                al eliminar algún fichero.

        Examples:
            >>> from unittest.mock import patch
            >>> with tempfile.TemporaryDirectory() as temp_dir:
            ...     with patch.dict(vars(sys.modules[Cache.__module__]), {"CACHE_DIR": Path(temp_dir)}):
            ...         cache = Cache("ejemplo", 7)
            ...         cache.set("datos1.txt", "Primer contenido")
            ...         cache.set("datos2.txt", "Segundo contenido")
            ...         print(cache.exists("datos1.txt"))
            ...         print(cache.exists("datos2.txt"))
            ...         cache.clear()
            ...         print(cache.exists("datos1.txt"))
            ...         print(cache.exists("datos2.txt"))
            True
            True
            False
            False

        Notes:
            - Elimina únicamente los ficheros del directorio de caché.
            - Los subdirectorios, si existen, no se eliminan.
            - Si el directorio está vacío, la operación finaliza sin errores.
        """
        try:
            for ruta_fichero in Path(self._cache_dir).iterdir():
                if ruta_fichero.is_file():
                    ruta_fichero.unlink()
        except OSError as error:
            raise CacheError(f"No se pudo limpiar la caché: {error}") from error



class CacheURL(Cache):
    """
    Gestiona una caché de datos obtenidos mediante peticiones HTTP.

    Hereda de Cache y utiliza un identificador basado en la URL y los
    parámetros de la petición para almacenar cada respuesta.

    Notes:
        - Las respuestas se almacenan en ficheros locales.
        - Cada combinación de URL y parámetros genera una entrada
          de caché diferente.
        - Las respuestas almacenadas se reutilizan mientras no superen
          el periodo de obsolescencia configurado.
    """

    def get(self, url: str, **kwargs: Any) -> str:
        """
        Descarga una URL o recupera su contenido de la caché.

        Comprueba si existe una respuesta almacenada y si todavía
        se encuentra dentro del periodo de validez configurado.
        Si no existe o ha caducado, realiza una nueva petición HTTP
        y almacena la respuesta.

        Args:
            url (str): Dirección URL a la que se realizará la petición.
            **kwargs (Any): Parámetros adicionales que se pasarán
                a requests.get(), como timeout, headers o params.

        Returns:
            str: Contenido de la respuesta HTTP como cadena de texto.

        Raises:
            CacheError: Si se produce un error durante la petición HTTP.

        Examples:
            >>> from unittest.mock import patch, Mock
            >>> from pathlib import Path
            >>> with tempfile.TemporaryDirectory() as temp_dir:
            ...     with patch.dict(vars(sys.modules[Cache.__module__]), {"CACHE_DIR": Path(temp_dir)}):
            ...         cache = CacheURL("ejemplo", 7)
            ...         respuesta = Mock()
            ...         respuesta.content = b"Contenido de prueba"
            ...         with patch("traficFines.cache.requests.get", return_value=respuesta) as peticion:
            ...             print("Existe antes:", cache.exists("https://ejemplo.com/datos"))
            ...             print("Ficheros:", list(Path(cache.cache_dir).iterdir()))
            ...             print(cache.get("https://ejemplo.com/datos"))
            ...             print(peticion.call_count)
            Existe antes: False
            Ficheros: []
            Contenido de prueba
            1

        Notes:
            - Las respuestas se identifican mediante un hash MD5
              calculado a partir de la URL y sus parámetros.
            - Las respuestas almacenadas se reutilizan mientras
              no superen el periodo de obsolescencia.
            - El contenido de la respuesta se decodifica utilizando
              latin1 para preservar los bytes originales.
        """
        try:
            # Generar el identificador de la petición
            datos_peticion = json.dumps(
                {"url": url, "kwargs": kwargs},
                sort_keys=True,
                default=str
            )
            nombre = hashlib.md5(
                datos_peticion.encode("utf-8")
            ).hexdigest()

            # Comprobar si la respuesta existe y sigue siendo válida

            if self.exists(url, **kwargs):
                antiguedad = self.how_old(url, **kwargs)
                max_antiguedad = self.obsolescence * 24 * 60 * 60 * 1000

                if antiguedad <= max_antiguedad:
                    return self.load(url, **kwargs)

            # Realizar la petición HTTP
            respuesta = requests.get(url, **kwargs)
            respuesta.raise_for_status()

            # Guardar la respuesta en la caché
            contenido = respuesta.content.decode("latin1")

            self.set(nombre, contenido)

            return contenido

        except requests.RequestException as error:
            raise CacheError(
                f"Error al descargar la URL '{url}': {error}"
            ) from error

    def exists(self, url: str, **kwargs: Any) -> bool: # type: ignore[override]
        """
        Comprueba si existe una petición URL en la caché.

        Genera un identificador a partir de la URL y los parámetros
        de la petición y comprueba si existe el fichero asociado.

        Args:
            url (str): Dirección URL de la petición.
            **kwargs (Any): Parámetros adicionales de la petición.

        Returns:
            bool: True si existe el fichero asociado a la petición,
                False en caso contrario.

        Examples:
            >>> from unittest.mock import patch, Mock
            >>> with tempfile.TemporaryDirectory() as temp_dir:
            ...     with patch.dict(vars(sys.modules[Cache.__module__]), {"CACHE_DIR": Path(temp_dir)}):
            ...         cache = CacheURL("ejemplo", 7)
            ...         respuesta = Mock()
            ...         respuesta.content = b"Contenido de prueba"
            ...         with patch("traficFines.cache.requests.get", return_value=respuesta):
            ...             _ = cache.get("https://ejemplo.com/datos")
            ...         print(cache.exists("https://ejemplo.com/datos"))
            ...         print(cache.exists("https://ejemplo.com/otro"))
            True
            False

        Notes:
            - La comprobación tiene en cuenta tanto la URL como
              los parámetros adicionales de la petición.
            - No realiza ninguna petición HTTP.
            - Solo comprueba si existe el fichero; no verifica
              si la respuesta almacenada ha caducado.
        """
        datos_peticion = json.dumps(
            {"url": url, "kwargs": kwargs},
            sort_keys=True,
            default=str
        )

        name = hashlib.md5(
            datos_peticion.encode("utf-8")
        ).hexdigest()

        return super().exists(name)

    def load(self, url: str, **kwargs: Any) -> str: # type: ignore[override]
        """
        Recupera el contenido almacenado para una petición URL.

        Genera un identificador a partir de la URL y los parámetros
        de la petición y recupera el fichero asociado.

        Args:
            url (str): Dirección URL de la petición.
            **kwargs (Any): Parámetros adicionales de la petición.

        Returns:
            str: Contenido almacenado como cadena de texto.

        Raises:
            CacheError: Si el fichero asociado no existe o no se puede leer.

        Examples:
            >>> from unittest.mock import patch, Mock
            >>> with tempfile.TemporaryDirectory() as temp_dir:
            ...     with patch.dict(vars(sys.modules[Cache.__module__]), {"CACHE_DIR": Path(temp_dir)}):
            ...         cache = CacheURL("ejemplo", 7)
            ...         respuesta = Mock()
            ...         respuesta.content = b"Contenido de prueba"
            ...         with patch("traficFines.cache.requests.get", return_value=respuesta):
            ...             _ = cache.get("https://ejemplo.com/datos")
            ...         print(cache.load("https://ejemplo.com/datos"))
            Contenido de prueba

        Notes:
            - Utiliza el mismo identificador MD5 generado a partir de
              la URL y sus parámetros.
            - No realiza ninguna petición HTTP.
            - No comprueba si la respuesta almacenada ha superado
              el periodo de obsolescencia.
        """
        datos_peticion = json.dumps(
            {"url": url, "kwargs": kwargs},
            sort_keys=True,
            default=str
        )

        nombre_hash = hashlib.md5(
            datos_peticion.encode("utf-8")
        ).hexdigest()

        return super().load(nombre_hash)

    def how_old(self, url: str, **kwargs: Any) -> float: # type: ignore[override]
        """
        Calcula la antigüedad de una petición URL almacenada en caché.

        Genera un identificador a partir de la URL y los parámetros
        de la petición y consulta la fecha de modificación del fichero
        asociado.

        Args:
            url (str): Dirección URL de la petición.
            **kwargs (Any): Parámetros adicionales de la petición.

        Returns:
            float: Antigüedad del fichero en milisegundos.

        Raises:
            CacheError: Si el fichero no existe o no se puede consultar
                su fecha de modificación.

        Examples:
            >>> from unittest.mock import patch, Mock
            >>> with tempfile.TemporaryDirectory() as temp_dir:
            ...     with patch.dict(vars(sys.modules[Cache.__module__]), {"CACHE_DIR": Path(temp_dir)}):
            ...         cache = CacheURL("ejemplo", 7)
            ...         respuesta = Mock()
            ...         respuesta.content = b"Contenido de prueba"
            ...         with patch("traficFines.cache.requests.get", return_value=respuesta):
            ...             _ = cache.get("https://ejemplo.com/datos")
            ...         print(cache.how_old("https://ejemplo.com/datos") >= 0)
            True

        Notes:
            - La antigüedad se calcula a partir de la fecha de modificación
              del fichero asociado a la petición.
            - El resultado se expresa en milisegundos.
            - No realiza ninguna petición HTTP.
        """
        datos_peticion = json.dumps(
            {"url": url, "kwargs": kwargs},
            sort_keys=True,
            default=str
        )

        nombre_hash = hashlib.md5(
            datos_peticion.encode("utf-8")
        ).hexdigest()

        return super().how_old(nombre_hash)

    def delete(self, url: str, **kwargs: Any) -> None: # type: ignore[override]
        """
        Elimina de la caché una petición URL.

        Genera un identificador a partir de la URL y los parámetros
        de la petición y elimina el fichero asociado.

        Args:
            url (str): Dirección URL de la petición.
            **kwargs (Any): Parámetros adicionales de la petición.

        Raises:
            CacheError: Si se produce un error del sistema de archivos
                al eliminar el fichero.

        Examples:
            >>> from unittest.mock import patch, Mock
            >>> with tempfile.TemporaryDirectory() as temp_dir:
            ...     with patch.dict(vars(sys.modules[Cache.__module__]), {"CACHE_DIR": Path(temp_dir)}):
            ...         cache = CacheURL("ejemplo", 7)
            ...         respuesta = Mock()
            ...         respuesta.content = b"Contenido de prueba"
            ...         with patch("traficFines.cache.requests.get", return_value=respuesta):
            ...             _ = cache.get("https://ejemplo.com/datos")
            ...         cache.delete("https://ejemplo.com/datos")
            ...         print(cache.exists("https://ejemplo.com/datos"))
            False

        Notes:
            - La eliminación tiene en cuenta tanto la URL como los
              parámetros adicionales de la petición.
            - Si la entrada no existe, la operación no produce ningún error.
            - No realiza ninguna petición HTTP.
        """
        datos_peticion = json.dumps(
            {"url": url, "kwargs": kwargs},
            sort_keys=True,
            default=str
        )

        nombre_hash = hashlib.md5(
            datos_peticion.encode("utf-8")
        ).hexdigest()

        super().delete(nombre_hash)

