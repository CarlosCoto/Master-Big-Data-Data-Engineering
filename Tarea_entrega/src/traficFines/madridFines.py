import io
from urllib.parse import urljoin

import matplotlib.pyplot as plt
import pandas as pd
import requests
from bs4 import BeautifulSoup

from traficFines.cache import CacheError, CacheURL

RAIZ: str = "https://datos.madrid.es/"

MESES: tuple[str, ...] = (
    "Enero",
    "Febrero",
    "Marzo",
    "Abril",
    "Mayo",
    "Junio",
    "Julio",
    "Agosto",
    "Septiembre",
    "Octubre",
    "Noviembre",
    "Diciembre",
)


class MadridError(Exception):
    """Excepción general para los errores del módulo madridFines."""
    pass

def get_url(year: int, month: int) -> str:
    """
      Obtiene la URL del CSV de multas de circulación de un mes y año.

      Args:
          year (int): Año de los datos (entre 1000 y 9999).
          month (int): Mes de los datos (entre 1 y 12).

      Returns:
          str: URL del recurso CSV correspondiente.

      Raises:
          MadridError: Si los parámetros no son válidos, no se puede
              acceder a la página de descargas o no se encuentra
              el recurso CSV solicitado.

    Examples:
        >>> from unittest.mock import Mock, patch
        >>> pagina = Mock()
        >>> pagina.text = (
        ...     '<a href="/dataset/recurso">'
        ...     'CSV Detalle. Diciembre 2024</a>'
        ... )
        >>> recurso = Mock()
        >>> recurso.text = (
        ...     '<a href="descargas/multas.csv">Descarga</a>'
        ... )
        >>> with patch(
        ...     "traficFines.madridFines.requests.get",
        ...     side_effect=[pagina, recurso],
        ... ):
        ...     url = get_url(2024, 12)
        >>> url
        'https://datos.madrid.es/dataset/descargas/multas.csv'
      """
    if not isinstance(year, int) or isinstance(year, bool) or not 1000 <= year <= 9999:
        raise MadridError("El año debe ser un entero de cuatro cifras.")

    if not isinstance(month, int) or isinstance(month, bool) or not 1 <= month <= 12:
        raise MadridError("El mes debe ser un entero entre 1 y 12.")

    nombre_mes = MESES[month - 1]

    url_descargas = urljoin(
        RAIZ,
        "dataset/210104-0-multas-circulacion-detalle/downloads",
    )

    try:
        respuesta = requests.get(url_descargas)
        respuesta.raise_for_status()
    except requests.RequestException as error:
        raise MadridError("No se pudo acceder a la página de descargas.") from error

    soup = BeautifulSoup(respuesta.text, "html.parser")

    nombre_recurso = f"CSV Detalle. {nombre_mes} {year}"

    for enlace in soup.find_all("a"):
        texto = enlace.get_text(" ", strip=True)

        if nombre_recurso in texto:
            href = enlace.get("href")

            if isinstance(href, str) and href:
                url_recurso = urljoin(RAIZ, href)

                try:
                    respuesta_recurso = requests.get(url_recurso)
                    respuesta_recurso.raise_for_status()
                except requests.RequestException as error:
                    raise MadridError(
                        "No se pudo acceder al recurso de descarga."
                    ) from error

                soup_recurso = BeautifulSoup(
                    respuesta_recurso.text,
                    "html.parser",
                )

                for descarga in soup_recurso.find_all("a", href=True):
                    if descarga.get_text(" ", strip=True).lower() == "descarga":
                        href_descarga = descarga.get("href")

                        if isinstance(href_descarga, str):
                            return urljoin(url_recurso, href_descarga)

                raise MadridError(
                    f"No se encontró el archivo CSV de {nombre_mes} de {year}."
                )

    raise MadridError(
        f"No se encontraron datos de multas para {nombre_mes} de {year}."
    )


class MadridFines:
    """Gestiona la descarga, almacenamiento y análisis de multas de Madrid."""

    def __init__(self, app_name: str, obsolescence: int) -> None:
        """
        Inicializa el gestor de multas de Madrid.

        Args:
            app_name (str): Nombre de la aplicación para identificar la caché.
            obsolescence (int): Tiempo de obsolescencia de los datos en días.
        """
        self._cacheurl = CacheURL(app_name, obsolescence)
        self._data = pd.DataFrame()
        self._loaded: list[tuple[int, int]] = []

    @property
    def cacheurl(self) -> CacheURL:
        """
        Devuelve el gestor de caché asociado al objeto.

        Returns:
            CacheURL: Gestor encargado de almacenar y recuperar los datos
                descargados.
        """
        return self._cacheurl

    @property
    def data(self) -> pd.DataFrame:
        """
        Devuelve una copia del DataFrame con los datos de multas cargados.

        Returns:
            pd.DataFrame: Copia del conjunto de datos de multas.
        """
        return self._data.copy()

    @property
    def loaded(self) -> list[tuple[int, int]]:
        """
        Devuelve una copia de los meses y años cargados.

        Returns:
            list[tuple[int, int]]: Lista de tuplas con el mes y el año
                de cada conjunto de datos cargado.
        """
        return self._loaded.copy()

    @staticmethod
    def load(year: int, month: int, cacheurl: CacheURL) -> pd.DataFrame:
        """
        Descarga o recupera de la caché los datos de multas de un mes.

        Args:
            year (int): Año de los datos.
            month (int): Mes de los datos (entre 1 y 12).
            cacheurl (CacheURL): Gestor de caché de las peticiones URL.

        Returns:
            pd.DataFrame: DataFrame con los datos del mes solicitado.

        Raises:
            MadridError: Si no se encuentra la URL del recurso, se produce
            un error al recuperar los datos o no se pueden interpretar
            correctamente como un DataFrame.

        Examples:
            >>> from traficFines.madridFines import MadridFines
            >>> from unittest.mock import Mock, patch
            >>> cache = Mock()
            >>> cache.get.return_value = "A;B\\n1;2\\n"
            >>> with patch(
            ...     "traficFines.madridFines.get_url",
            ...     return_value="https://ejemplo.com/datos.csv",
            ... ):
            ...     datos_multas = MadridFines.load(2024, 12, cache)
            >>> datos_multas.shape
            (1, 2)
        """
        url = get_url(year, month)

        try:
            contenido = cacheurl.get(url)
            df = pd.read_csv(
                io.BytesIO(contenido.encode("latin1")),
                sep=";",
                encoding="latin1",
            )
        except (CacheError, pd.errors.ParserError, OSError, ValueError) as error:
            raise MadridError(
                f"No se pudieron cargar las multas de {month}/{year}."
            ) from error

        return df

    def clean_cache(self) -> None:
        """
        Elimina todos los elementos almacenados en la caché.

        Notes:
            Delega la operación de limpieza en el gestor CacheURL asociado
            al objeto MadridFines.
        """
        self._cacheurl.clear()

    @staticmethod
    def clean(df: pd.DataFrame) -> None:
        """
        Limpia y normaliza los datos de multas de tráfico.

        Args:
            df (pd.DataFrame): DataFrame original con los datos de multas.
                Se modifica directamente, sin crear una copia.

        Notes:
            - Normaliza los nombres de las columnas.
            - Elimina espacios en blanco de los valores de texto.
            - Limpia y convierte las columnas numéricas.
            - Crea la columna 'fecha' combinando el año, mes y hora
              de cada registro.
        """

        # Normalizar los nombres de las columnas
        df.columns = [
            columna.strip("\x00").strip()
            for columna in df.columns
        ]

        # Unificar los nombres de las columnas de coordenadas
        df.columns = [
            {
                "COORDENADA_X": "COORDENADA-X",
                "COORDENADA_Y": "COORDENADA-Y",
            }.get(columna, columna)
            for columna in df.columns
        ]

        # Eliminar espacios en blanco de las columnas de texto
        for columna in df.select_dtypes(include=["str", "object"]).columns:
            df[columna] = df[columna].str.strip()

        # Identificar las columnas numéricas
        columnas_numericas = [
            "VEL_CIRCULA",
            "VEL_LIMITE",
            "COORDENADA-X",
            "COORDENADA-Y",
        ]

        # Limpiar los valores de las columnas numéricas
        for columna in columnas_numericas:
            if columna in df.columns:
                df[columna] = (
                    df[columna]
                    .astype("string")
                    .str.replace("\x00", "", regex=False)
                    .str.strip()
                    .mask(lambda valores: valores == "", pd.NA)
                )

        # Convertir las columnas a formato numérico
        for columna in columnas_numericas:
            if columna in df.columns:
                df[columna] = pd.to_numeric(df[columna])

        # Crear la columna fecha
        fechas = pd.DataFrame({
            "year": df["ANIO"],
            "month": df["MES"],
            "day": 1,
        })

        df["fecha"] = pd.to_datetime(fechas) + pd.to_timedelta(
            df["HORA"],
            unit="h",
        )

    def add(self, year: int, month: int | None = None) -> None:
        """
        Añade los datos de multas de un mes o año al conjunto de datos actual.

        Args:
            year (int): Año de los datos que se desean cargar.
            month (int | None): Mes de los datos (entre 1 y 12).
                Si es None, se cargan los doce meses del año.

        Notes:
            - Evita descargar de nuevo los meses que ya están cargados.
            - Los datos descargados se limpian antes de incorporarlos.
            - Los meses cargados se registran como tuplas (mes, año).
            - Si no se especifica un mes, el método se invoca
              recursivamente para cargar el año completo.
        """

        # Si no se indica un mes, cargar el año completo.
        if month is None:
            for mes in range(1, 13):
                self.add(year, mes)
            return

        # Comprobar si el mes ya está cargado.
        if (month, year) in self._loaded:
            return

        # Descargar los datos del mes.
        df = self.load(year, month, self._cacheurl)

        # Limpiar los datos descargados.
        self.clean(df)

        # Añadir los datos al DataFrame actual.
        self._data = pd.concat(
            [self._data, df],
            ignore_index=True,
        )

        # Registrar el mes y año cargados.
        self._loaded.append((month, year))

    def fines_hour(self, fig_name: str) -> None:
        """
        Genera un gráfico de líneas con la evolución de las multas
        a lo largo de las horas del día, diferenciando cada mes cargado.

        Args:
            fig_name (str): Nombre o ruta del archivo donde se guardará
                el gráfico.

        Raises:
            MadridError: Si no hay datos cargados para generar el gráfico.

        Notes:
            - Agrupa las multas por año, mes y hora.
            - Genera una línea para cada mes y año.
            - Guarda el gráfico en el archivo indicado.
            - Cierra la figura después de guardarla para liberar recursos.
        """
        if self._data.empty:
            raise MadridError("No hay datos cargados para generar el gráfico.")

        df = self._data.copy()

        # Obtener la hora entera a partir del formato HH.MM.
        df["HORA_DIA"] = df["HORA"].astype(int)

        # Contar las multas por año, mes y hora.
        multas_hora = (
            df.groupby(["ANIO", "MES", "HORA_DIA"])
            .size()
            .reset_index(name="MULTAS")
        )

        # Crear el gráfico.
        fig, ax = plt.subplots(figsize=(12, 6))

        for (anio, mes), datos in multas_hora.groupby(["ANIO", "MES"]):
            ax.plot(
                datos["HORA_DIA"],
                datos["MULTAS"],
                marker="o",
                label=f"{mes:02d}/{anio}"
            )

        ax.set_title("Evolución del número de multas por hora")
        ax.set_xlabel("Hora del día")
        ax.set_ylabel("Número de multas")
        ax.set_xticks(range(24))
        ax.set_xlim(0, 23)
        ax.grid(True, alpha=0.3)
        ax.legend(title="Mes")

        fig.tight_layout()
        fig.savefig(fig_name)
        plt.close(fig)

    def fines_calification(self) -> pd.DataFrame:
        """
        Devuelve el número de multas por calificación, mes y año.

        Returns:
            pd.DataFrame: DataFrame con el número de multas de cada
                calificación (GRAVE, LEVE y MUY GRAVE), organizado
                por mes y año.

        Notes:
            - Agrupa los datos por mes y año.
            - Cuenta las multas de cada calificación.
            - Incluye las tres categorías aunque alguna no tenga registros,
              asignándoles un valor de cero.
        """
        resultado = self._data.pivot_table(
            index=["MES", "ANIO"],
            columns="CALIFICACION",
            aggfunc="size",
            fill_value=0
        )

        resultado = resultado.reindex(
            columns=["GRAVE", "LEVE", "MUY GRAVE"],
            fill_value=0
        )

        resultado.columns.name = "CALIFICACION"

        return resultado

    def total_payment(self) -> pd.DataFrame:
        """
        Calcula los importes máximos y mínimos recaudados por mes y año.

        El importe máximo supone que ninguna multa se beneficia del descuento.
        El importe mínimo aplica el descuento del 50 % cuando está disponible.

        Returns:
            pd.DataFrame: DataFrame con los importes máximos y mínimos,
                agrupados por mes y año.

        Notes:
            - El importe máximo se calcula sumando IMP_BOL.
            - El importe mínimo aplica un descuento del 50 % a las multas
              cuyo campo DESCUENTO contiene el valor "SI".
            - Los resultados se agrupan por mes y año.
        """
        df = self._data.copy()

        df["IMPORTE_MINIMO"] = df["IMP_BOL"].where(
            df["DESCUENTO"] != "SI",
            df["IMP_BOL"] * 0.5
        )

        resultado = (
            df.groupby(["MES", "ANIO"])
            .agg(
                MAXIMO=("IMP_BOL", "sum"),
                MINIMO=("IMPORTE_MINIMO", "sum")
            )
        )

        return resultado