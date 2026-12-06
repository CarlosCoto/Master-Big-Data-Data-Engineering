import hashlib
import json
import os
import time
from pathlib import Path
from unittest.mock import patch

import pytest
import requests

import traficFines.cache as cache_module
from traficFines.cache import Cache, CacheError, CacheURL

@pytest.fixture
def cache_instance(monkeypatch: pytest.MonkeyPatch) -> Cache:
    """
    Crea una instancia de caché utilizando tests/data como directorio.

    Returns:
        Instancia de caché preparada para las pruebas.
    """
    data_dir = Path(__file__).parent / "data"
    monkeypatch.setattr(cache_module, "CACHE_DIR", data_dir)

    cache = Cache("test_app", 7)

    # Limpiar los datos de ejecuciones anteriores.
    cache.clear()

    return cache

def test_cache_constructor(cache_instance: Cache) -> None:
    """
    Comprueba que el constructor inicializa correctamente la caché.
    """
    assert cache_instance.app_name == "test_app"
    assert cache_instance.obsolescence == 7
    assert Path(cache_instance.cache_dir).exists()

def test_cache_invalid_app_name() -> None:
    """
    Comprueba que el constructor rechaza nombres de aplicación no válidos.
    """
    with pytest.raises(CacheError):
        Cache("", 7)

    with pytest.raises(CacheError):
        Cache("   ", 7)

    with pytest.raises(CacheError):
        Cache(123, 7)


def test_cache_invalid_obsolescence() -> None:
    """
    Comprueba que el constructor rechaza valores de obsolescencia no válidos.
    """
    with pytest.raises(CacheError):
        Cache("test_app", -1)

    with pytest.raises(CacheError):
        Cache("test_app", 7.5)

    with pytest.raises(CacheError):
        Cache("test_app", "7")


def test_cache_boolean_obsolescence() -> None:
    """
    Comprueba que el constructor rechaza valores booleanos como obsolescencia.
    """
    with pytest.raises(CacheError):
        Cache("test_app", True)

def test_cache_set_and_exists(cache_instance: Cache) -> None:
    """
    Comprueba que set guarda un fichero y exists detecta su existencia.
    """
    cache_instance.set("prueba.txt", "Contenido de prueba")

    assert cache_instance.exists("prueba.txt")
    assert not cache_instance.exists("inexistente.txt")

def test_cache_load(cache_instance: Cache) -> None:
    """
    Comprueba que load recupera correctamente el contenido de un fichero.
    """
    cache_instance.set("prueba.txt", "Contenido de prueba")

    result = cache_instance.load("prueba.txt")

    assert result == "Contenido de prueba"


def test_cache_load_missing_file(cache_instance: Cache) -> None:
    """
    Comprueba que load genera CacheError si el fichero no existe.
    """
    with pytest.raises(CacheError):
        cache_instance.load("inexistente.txt")

def test_cache_how_old(cache_instance: Cache) -> None:
    """
    Comprueba que how_old devuelve la antigüedad de un fichero.
    """
    cache_instance.set("prueba.txt", "Contenido de prueba")

    age = cache_instance.how_old("prueba.txt")

    assert age >= 0
    assert age < 5000


def test_cache_how_old_missing_file(cache_instance: Cache) -> None:
    """
    Comprueba que how_old genera CacheError si el fichero no existe.
    """
    with pytest.raises(CacheError):
        cache_instance.how_old("inexistente.txt")

def test_cache_delete(cache_instance: Cache) -> None:
    """
    Comprueba que delete elimina correctamente un fichero.
    """
    cache_instance.set("prueba.txt", "Contenido de prueba")

    assert cache_instance.exists("prueba.txt")

    cache_instance.delete("prueba.txt")

    assert not cache_instance.exists("prueba.txt")


def test_cache_delete_missing_file(cache_instance: Cache) -> None:
    """
    Comprueba que delete no genera un error si el fichero no existe.
    """
    cache_instance.delete("inexistente.txt")

    assert not cache_instance.exists("inexistente.txt")

def test_cache_clear(cache_instance: Cache) -> None:
    """
    Comprueba que clear elimina todos los ficheros de la caché.
    """
    cache_instance.set("prueba1.txt", "Contenido 1")
    cache_instance.set("prueba2.txt", "Contenido 2")

    assert cache_instance.exists("prueba1.txt")
    assert cache_instance.exists("prueba2.txt")

    cache_instance.clear()

    assert not cache_instance.exists("prueba1.txt")
    assert not cache_instance.exists("prueba2.txt")

def test_cache_set_error(
    cache_instance: Cache,
    monkeypatch: pytest.MonkeyPatch
) -> None:
    """
    Comprueba que set genera CacheError si no puede guardar un fichero.
    """
    def raise_os_error(*_args: object, **_kwargs: object) -> None:
        raise OSError("Error simulado al guardar")

    monkeypatch.setattr(Path, "write_text", raise_os_error)

    with pytest.raises(CacheError):
        cache_instance.set("prueba.txt", "Contenido de prueba")


def test_cache_clear_error(
    cache_instance: Cache,
    monkeypatch: pytest.MonkeyPatch
) -> None:
    """
    Comprueba que clear genera CacheError si no puede eliminar un fichero.
    """
    cache_instance.set("prueba.txt", "Contenido de prueba")

    def raise_os_error(*_args: object, **_kwargs: object) -> None:
        raise OSError("Error simulado al eliminar")

    monkeypatch.setattr(Path, "unlink", raise_os_error)

    with pytest.raises(CacheError):
        cache_instance.clear()

@pytest.fixture
def cache_url_instance(monkeypatch: pytest.MonkeyPatch) -> CacheURL:
    """
    Crea una instancia de CacheURL utilizando tests/data como directorio.

    Returns:
        Instancia de CacheURL preparada para las pruebas.
    """
    data_dir = Path(__file__).parent / "data"
    monkeypatch.setattr(cache_module, "CACHE_DIR", data_dir)

    cache = CacheURL("test_app_url", 7)

    # Limpiar los datos de ejecuciones anteriores.
    cache.clear()

    return cache

def test_cache_url_constructor(cache_url_instance: CacheURL) -> None:
    """
    Comprueba que el constructor inicializa correctamente CacheURL.
    """
    assert cache_url_instance.app_name == "test_app_url"
    assert cache_url_instance.obsolescence == 7
    assert Path(cache_url_instance.cache_dir).exists()

def test_cache_url_get_download(
    cache_url_instance: CacheURL
) -> None:
    """
    Comprueba que get descarga una URL y guarda la respuesta en caché.
    """
    url = "https://example.com"

    with patch("traficFines.cache.requests.get") as mock_get:
        mock_response = mock_get.return_value
        mock_response.content = b"Respuesta HTTP simulada"
        mock_response.raise_for_status.return_value = None

        result = cache_url_instance.get(url)

    assert result == "Respuesta HTTP simulada"
    mock_get.assert_called_once_with(url)
    assert cache_url_instance.exists(url)

def test_cache_url_get_cache_hit(
    cache_url_instance: CacheURL
) -> None:
    """
    Comprueba que get utiliza la caché si los datos siguen vigentes.
    """
    url = "https://example.com"

    # Primera llamada: simular la descarga.
    with patch("traficFines.cache.requests.get") as mock_get:
        mock_response = mock_get.return_value
        mock_response.content = b"Respuesta HTTP simulada"
        mock_response.raise_for_status.return_value = None

        result1 = cache_url_instance.get(url)

    assert result1 == "Respuesta HTTP simulada"
    mock_get.assert_called_once_with(url)

    # Segunda llamada: debe recuperar los datos de la caché.
    with patch("traficFines.cache.requests.get") as mock_get:
        result2 = cache_url_instance.get(url)

    assert result2 == "Respuesta HTTP simulada"
    mock_get.assert_not_called()

def test_cache_url_get_expired(
    cache_url_instance: CacheURL
) -> None:
    """
    Comprueba que get descarga de nuevo los datos cuando han caducado.
    """
    url = "https://example.com"

    # Primera llamada: guardar la respuesta inicial.
    with patch("traficFines.cache.requests.get") as mock_get:
        mock_response = mock_get.return_value
        mock_response.content = b"Respuesta inicial"
        mock_response.raise_for_status.return_value = None

        result1 = cache_url_instance.get(url)

    assert result1 == "Respuesta inicial"

    # Calcular el nombre del fichero de caché.
    request_data = json.dumps(
        {"url": url, "kwargs": {}},
        sort_keys=True,
        default=str
    )
    hashed_name = hashlib.md5(request_data.encode("utf-8")).hexdigest()

    file_path = Path(cache_url_instance.cache_dir) / hashed_name

    # Modificar la fecha de modificación para simular 8 días de antigüedad.
    eight_days_ago = time.time() - (8 * 24 * 60 * 60)
    os.utime(file_path, (eight_days_ago, eight_days_ago))

    # Segunda llamada: los datos han caducado.
    with patch("traficFines.cache.requests.get") as mock_get:
        mock_response = mock_get.return_value
        mock_response.content = b"Respuesta actualizada"
        mock_response.raise_for_status.return_value = None

        result2 = cache_url_instance.get(url)

    assert result2 == "Respuesta actualizada"
    mock_get.assert_called_once_with(url)

def test_cache_url_get_http_error(
    cache_url_instance: CacheURL
) -> None:
    """
    Comprueba que get transforma los errores HTTP en CacheError.
    """
    url = "https://example.com"

    with patch("traficFines.cache.requests.get") as mock_get:
        mock_get.side_effect = requests.HTTPError("Error HTTP simulado")

        with pytest.raises(CacheError):
            cache_url_instance.get(url)

def test_cache_url_exists_and_load(
    cache_url_instance: CacheURL
) -> None:
    """
    Comprueba que exists y load funcionan utilizando una URL.
    """
    url = "https://example.com"

    with patch("traficFines.cache.requests.get") as mock_get:
        mock_response = mock_get.return_value
        mock_response.content = b"Respuesta HTTP simulada"
        mock_response.raise_for_status.return_value = None

        cache_url_instance.get(url)

    assert cache_url_instance.exists(url)
    assert cache_url_instance.load(url) == "Respuesta HTTP simulada"
    assert not cache_url_instance.exists("https://otra-url.com")

def test_cache_url_how_old(
    cache_url_instance: CacheURL
) -> None:
    """
    Comprueba que how_old calcula la antigüedad de una URL almacenada.
    """
    url = "https://example.com"

    with patch("traficFines.cache.requests.get") as mock_get:
        mock_response = mock_get.return_value
        mock_response.content = b"Respuesta HTTP simulada"
        mock_response.raise_for_status.return_value = None

        cache_url_instance.get(url)

    age = cache_url_instance.how_old(url)

    assert age >= 0
    assert age < 5000

def test_cache_url_delete(
    cache_url_instance: CacheURL
) -> None:
    """
    Comprueba que delete elimina la caché asociada a una URL.
    """
    url = "https://example.com"

    with patch("traficFines.cache.requests.get") as mock_get:
        mock_response = mock_get.return_value
        mock_response.content = b"Respuesta HTTP simulada"
        mock_response.raise_for_status.return_value = None

        cache_url_instance.get(url)

    assert cache_url_instance.exists(url)

    cache_url_instance.delete(url)

    assert not cache_url_instance.exists(url)

def test_cache_delete_error(
    cache_instance: Cache,
    monkeypatch: pytest.MonkeyPatch
) -> None:
    """
    Comprueba que delete genera CacheError si no puede eliminar un fichero.
    """
    cache_instance.set("prueba.txt", "Contenido de prueba")

    def raise_os_error(*_args: object, **_kwargs: object) -> None:
        raise OSError("Error simulado al eliminar")

    monkeypatch.setattr(Path, "unlink", raise_os_error)

    with pytest.raises(CacheError):
        cache_instance.delete("prueba.txt")