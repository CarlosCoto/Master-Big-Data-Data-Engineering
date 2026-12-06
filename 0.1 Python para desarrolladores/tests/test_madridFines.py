from unittest.mock import Mock, patch
from pathlib import Path
import pandas as pd
import pytest
from traficFines.cache import Cache
import traficFines.madridFines as madrid_module


def test_get_url_success() -> None:
    """
    Comprueba que get_url devuelve la URL del CSV de detalle.
    """
    html_descargas = """
    <html>
        <body>
            <a href="/recurso/agrupadas">
                CSV Agrupadas-excluidas. Diciembre 2024
            </a>
            <a href="/recurso/detalle">
                CSV Detalle. Diciembre 2024
            </a>
        </body>
    </html>
    """

    html_recurso = """
    <html>
        <body>
            <a href="/recurso/detalle/download/detalle.csv">
                Descarga
            </a>
        </body>
    </html>
    """

    respuesta_descargas = Mock()
    respuesta_descargas.text = html_descargas

    respuesta_recurso = Mock()
    respuesta_recurso.text = html_recurso

    with patch(
        "traficFines.madridFines.requests.get",
        side_effect=[
            respuesta_descargas,
            respuesta_recurso,
        ],
    ):
        resultado = madrid_module.get_url(2024, 12)

    assert resultado == (
        "https://datos.madrid.es/recurso/detalle/download/detalle.csv"
    )

def test_get_url_invalid_year() -> None:
    """
    Comprueba que get_url rechaza un año que no tiene cuatro cifras.
    """
    with pytest.raises(madrid_module.MadridError):
        madrid_module.get_url(99, 12)

def test_get_url_invalid_month() -> None:
    """
    Comprueba que get_url rechaza un mes fuera del intervalo permitido.
    """
    with pytest.raises(madrid_module.MadridError):
        madrid_module.get_url(2024, 13)

def test_get_url_resource_not_found() -> None:
    """
    Comprueba que get_url genera MadridError si no encuentra el recurso.
    """
    html = """
    <html>
        <body>
            <a href="/recurso/detalle">
                CSV Detalle. Diciembre 2024
            </a>
        </body>
    </html>
    """

    respuesta = Mock()
    respuesta.text = html

    with patch(
        "traficFines.madridFines.requests.get",
        return_value=respuesta,
    ):
        with pytest.raises(madrid_module.MadridError):
            madrid_module.get_url(2024, 5)

def test_get_url_http_error() -> None:
    """
    Comprueba que get_url transforma los errores HTTP en MadridError.
    """
    respuesta = Mock()
    respuesta.raise_for_status.side_effect = (
        madrid_module.requests.HTTPError("Error HTTP simulado")
    )

    with patch(
        "traficFines.madridFines.requests.get",
        return_value=respuesta,
    ):
        with pytest.raises(madrid_module.MadridError):
            madrid_module.get_url(2024, 12)

def test_load_success() -> None:
    """
    Comprueba que load convierte el contenido CSV en un DataFrame.
    """
    contenido_csv = (
        "CALIFICACION;MES;ANIO\n"
        "LEVE;12;2024\n"
        "GRAVE;12;2024\n"
    )

    cacheurl = Mock()
    cacheurl.get.return_value = contenido_csv

    with patch(
        "traficFines.madridFines.get_url",
        return_value="https://datos.madrid.es/recurso/detalle.csv",
    ):
        resultado = madrid_module.MadridFines.load(
            2024,
            12,
            cacheurl,
        )

    assert resultado.shape == (2, 3)
    assert resultado.iloc[0]["CALIFICACION"] == "LEVE"
    assert resultado.iloc[1]["CALIFICACION"] == "GRAVE"

    cacheurl.get.assert_called_once_with(
        "https://datos.madrid.es/recurso/detalle.csv"
    )

def test_load_cache_error() -> None:
    """
    Comprueba que load transforma los errores de caché en MadridError.
    """
    cacheurl = Mock()
    cacheurl.get.side_effect = madrid_module.CacheError(
        "Error de descarga simulado"
    )

    with patch(
        "traficFines.madridFines.get_url",
        return_value="https://datos.madrid.es/recurso/detalle.csv",
    ):
        with pytest.raises(madrid_module.MadridError):
            madrid_module.MadridFines.load(
                2024,
                12,
                cacheurl,
            )

def test_load_parser_error() -> None:
    """
    Comprueba que load transforma los errores de lectura del CSV.
    """
    cacheurl = Mock()
    cacheurl.get.return_value = "contenido que no es un CSV válido"

    with patch(
        "traficFines.madridFines.get_url",
        return_value="https://datos.madrid.es/recurso/detalle.csv",
    ):
        with patch(
            "traficFines.madridFines.pd.read_csv",
            side_effect=madrid_module.pd.errors.ParserError(
                "Error de lectura simulado"
            ),
        ):
            with pytest.raises(madrid_module.MadridError):
                madrid_module.MadridFines.load(
                    2024,
                    12,
                    cacheurl,
                )

def test_get_url_resource_http_error() -> None:
    """
    Comprueba que get_url transforma los errores HTTP del recurso.
    """
    html_descargas = """
    <html>
        <body>
            <a href="/recurso/detalle">
                CSV Detalle. Diciembre 2024
            </a>
        </body>
    </html>
    """

    respuesta_descargas = Mock()
    respuesta_descargas.text = html_descargas

    respuesta_recurso = Mock()
    respuesta_recurso.raise_for_status.side_effect = (
        madrid_module.requests.HTTPError("Error HTTP simulado")
    )

    with patch(
        "traficFines.madridFines.requests.get",
        side_effect=[
            respuesta_descargas,
            respuesta_recurso,
        ],
    ):
        with pytest.raises(madrid_module.MadridError):
            madrid_module.get_url(2024, 12)

def test_get_url_download_not_found() -> None:
    """
    Comprueba que get_url falla si no encuentra el enlace de descarga.
    """
    html_descargas = """
    <html>
        <body>
            <a href="/recurso/detalle">
                CSV Detalle. Diciembre 2024
            </a>
        </body>
    </html>
    """

    html_recurso = """
    <html>
        <body>
            <a href="/recurso/informacion">
                Más información
            </a>
        </body>
    </html>
    """

    respuesta_descargas = Mock()
    respuesta_descargas.text = html_descargas

    respuesta_recurso = Mock()
    respuesta_recurso.text = html_recurso

    with patch(
        "traficFines.madridFines.requests.get",
        side_effect=[
            respuesta_descargas,
            respuesta_recurso,
        ],
    ):
        with pytest.raises(madrid_module.MadridError):
            madrid_module.get_url(2024, 12)

def test_get_url_resource_without_href() -> None:
    """
    Comprueba que get_url ignora recursos sin atributo href.
    """
    html = """
    <html>
        <body>
            <a>
                CSV Detalle. Diciembre 2024
            </a>
        </body>
    </html>
    """

    respuesta = Mock()
    respuesta.text = html

    with patch(
        "traficFines.madridFines.requests.get",
        return_value=respuesta,
    ):
        with pytest.raises(madrid_module.MadridError):
            madrid_module.get_url(2024, 12)

def test_madrid_fines_init() -> None:
    """
    Comprueba que MadridFines se inicializa correctamente.
    """
    gestor = madrid_module.MadridFines("test_app", 7)

    assert isinstance(gestor.cacheurl, madrid_module.CacheURL)
    assert gestor.data.empty
    assert gestor.loaded == []

def test_clean_cache() -> None:
    """
    Comprueba que clean_cache elimina el contenido de la caché.
    """
    gestor = madrid_module.MadridFines("test_app", 7)

    with patch.object(Cache, "clear") as mock_clear:
        gestor.clean_cache()

    mock_clear.assert_called_once()

def test_clean() -> None:
    """
    Comprueba la limpieza y normalización de los datos.
    """
    df = pd.DataFrame({
        " CALIFICACION ": [" GRAVE ", " LEVE "],
        "VEL_CIRCULA": [" 50 ", " 30 "],
        "VEL_LIMITE": [" 40 ", " 20 "],
        "COORDENADA_X": ["440000", "441000"],
        "COORDENADA_Y": ["4470000", "4471000"],
        "ANIO": [2024, 2024],
        "MES": [12, 12],
        "HORA": [10, 15],
    })

    madrid_module.MadridFines.clean(df)

    assert "CALIFICACION" in df.columns
    assert "COORDENADA-X" in df.columns
    assert "COORDENADA-Y" in df.columns
    assert df["CALIFICACION"].tolist() == ["GRAVE", "LEVE"]
    assert pd.api.types.is_numeric_dtype(df["VEL_CIRCULA"])
    assert pd.api.types.is_numeric_dtype(df["VEL_LIMITE"])
    assert pd.api.types.is_numeric_dtype(df["COORDENADA-X"])
    assert pd.api.types.is_numeric_dtype(df["COORDENADA-Y"])
    assert pd.api.types.is_datetime64_any_dtype(df["fecha"])
    assert df["fecha"].iloc[0] == pd.Timestamp("2024-12-01 10:00:00")


def test_add_month() -> None:
    """
    Comprueba que add incorpora correctamente un mes de datos.
    """
    gestor = madrid_module.MadridFines("test_app", 7)

    df = pd.DataFrame({
        "MES": [12, 12],
        "ANIO": [2024, 2024],
        "CALIFICACION": ["GRAVE", "LEVE"],
    })

    with patch.object(
        madrid_module.MadridFines,
        "load",
        return_value=df,
    ) as mock_load:
        with patch.object(
            madrid_module.MadridFines,
            "clean",
        ) as mock_clean:
            gestor.add(2024, 12)

    assert gestor.data.shape == (2, 3)
    assert gestor.loaded == [(12, 2024)]

    mock_load.assert_called_once_with(
        2024,
        12,
        gestor.cacheurl,
    )
    mock_clean.assert_called_once_with(df)


def test_add_month_already_loaded() -> None:
    """
    Comprueba que add no vuelve a cargar un mes ya existente.
    """
    gestor = madrid_module.MadridFines("test_app", 7)

    df = pd.DataFrame({
        "MES": [12],
        "ANIO": [2024],
        "CALIFICACION": ["GRAVE"],
    })

    gestor._data = df.copy()
    gestor._loaded.append((12, 2024))

    with patch.object(
        madrid_module.MadridFines,
        "load",
    ) as mock_load:
        gestor.add(2024, 12)

    assert gestor.data.shape == (1, 3)
    assert gestor.loaded == [(12, 2024)]

    mock_load.assert_not_called()

def test_add_full_year() -> None:
    """
    Comprueba que add carga los doce meses de un año.
    """
    gestor = madrid_module.MadridFines("test_app", 7)

    def fake_load(year: int, month: int, cacheurl: object) -> pd.DataFrame:
        return pd.DataFrame({
            "MES": [month],
            "ANIO": [year],
            "CALIFICACION": ["GRAVE"],
        })

    with patch.object(
        madrid_module.MadridFines,
        "load",
        side_effect=fake_load,
    ) as mock_load:
        with patch.object(
            madrid_module.MadridFines,
            "clean",
        ):
            gestor.add(2024)

    assert gestor.data.shape == (12, 3)
    assert gestor.loaded == [
        (month, 2024) for month in range(1, 13)
    ]

    assert mock_load.call_count == 12

def test_add_full_year_with_existing_month() -> None:
    """
    Comprueba que add carga únicamente los meses que faltan.
    """
    gestor = madrid_module.MadridFines("test_app", 7)

    gestor._loaded.append((12, 2024))

    def fake_load(year: int, month: int, cacheurl: object) -> pd.DataFrame:
        return pd.DataFrame({
            "MES": [month],
            "ANIO": [year],
            "CALIFICACION": ["GRAVE"],
        })

    with patch.object(
        madrid_module.MadridFines,
        "load",
        side_effect=fake_load,
    ) as mock_load:
        with patch.object(
            madrid_module.MadridFines,
            "clean",
        ):
            gestor.add(2024)

    assert gestor.data.shape == (11, 3)

    assert gestor.loaded == [
        (12, 2024),
        *[(month, 2024) for month in range(1, 12)],
    ]

    assert mock_load.call_count == 11

def test_fines_hour_creates_file(tmp_path):
    """
    Comprueba que fines_hour genera un archivo de imagen.
    """
    gestor = madrid_module.MadridFines(
        app_name="test_fines_hour",
        obsolescence=7
    )

    gestor._data = pd.DataFrame({
        "ANIO": [2024, 2024, 2024, 2024],
        "MES": [1, 1, 1, 1],
        "HORA": [9.15, 9.30, 10.00, 10.15]
    })

    fig_name = tmp_path / "multas_hora.png"

    gestor.fines_hour(str(fig_name))

    assert fig_name.exists()
    assert fig_name.stat().st_size > 0


def test_fines_hour_without_data():
    """
    Comprueba que fines_hour lanza MadridError si no hay datos.
    """
    gestor = madrid_module.MadridFines(
        app_name="test_fines_hour",
        obsolescence=7
    )

    with pytest.raises(madrid_module.MadridError):
        gestor.fines_hour("multas_hora.png")

def test_fines_calification():
    """
    Comprueba el recuento de multas por calificación, mes y año.
    """
    gestor = madrid_module.MadridFines(
        app_name="test_fines_calification",
        obsolescence=7
    )

    gestor._data = pd.DataFrame({
        "MES": [1, 1, 1, 1, 2, 2],
        "ANIO": [2024, 2024, 2024, 2024, 2024, 2024],
        "CALIFICACION": [
            "GRAVE", "GRAVE", "LEVE", "MUY GRAVE",
            "LEVE", "LEVE"
        ]
    })

    resultado = gestor.fines_calification()

    esperado = pd.DataFrame(
        {
            "GRAVE": [2, 0],
            "LEVE": [1, 2],
            "MUY GRAVE": [1, 0]
        },
        index=pd.MultiIndex.from_tuples(
            [(1, 2024), (2, 2024)],
            names=["MES", "ANIO"]
        )
    )

    esperado.columns.name = "CALIFICACION"

    pd.testing.assert_frame_equal(resultado, esperado)

def test_total_payment():
    """
    Comprueba el cálculo de los importes máximos y mínimos
    por mes y año, considerando el descuento del 50 %.
    """
    gestor = madrid_module.MadridFines(
        app_name="test_total_payment",
        obsolescence=7
    )

    gestor._data = pd.DataFrame({
        "MES": [1, 1, 2, 2],
        "ANIO": [2024, 2024, 2024, 2024],
        "IMP_BOL": [60.0, 200.0, 90.0, 200.0],
        "DESCUENTO": ["SI", "NO", "SI", "SI"]
    })

    resultado = gestor.total_payment()

    esperado = pd.DataFrame(
        {
            "MAXIMO": [260.0, 290.0],
            "MINIMO": [230.0, 145.0]
        },
        index=pd.MultiIndex.from_tuples(
            [(1, 2024), (2, 2024)],
            names=["MES", "ANIO"]
        )
    )

    pd.testing.assert_frame_equal(resultado, esperado)
