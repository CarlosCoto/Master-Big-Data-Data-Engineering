# Operaciones con embeddings

Un *embedding* convierte un texto (una palabra, una frase, un trozo de código) en un vector de números. Los textos
con significados parecidos apuntan en direcciones parecidas, así que se pueden medir, sumar y restar significados con
aritmética de vectores normal.

La demo usa vectores reales de [all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2),
un transformer pequeño de la familia *sentence-transformers* que genera vectores de 384 dimensiones. Lo ejecuta
[fastembed](https://github.com/qdrant/fastembed) con ONNX Runtime, sin necesidad de instalar PyTorch. Las palabras
de ejemplo son 79 términos de ingeniería de datos en inglés: `select`, `join`, `pandas`, `postgres`, `kafka`, `s3`,
`gcs`...

## Qué se ve

`embeddings.py` hace un recorrido en ocho pasos:

| Paso | Operación | Qué sale con el modelo real |
|---|---|---|
| 1 | Qué es un embedding | Cada texto, sea una palabra o una consulta SQL entera, da 384 números de longitud 1. Ningún número tiene un significado con nombre |
| 2 | Similitud del coseno | La matriz de similitudes y el cálculo para `postgres` y `postgresql` (0.90) |
| 3 | Vecinos más cercanos | `join` tiene cerca `group`, `query`, `table` y `select`, y `postgres` tiene cerca `postgresql`, `sql` y `mysql`. Es la base de la búsqueda semántica |
| 4 | Resta | `gcs - s3` se parece a `gcp - aws` (0.43), y `ggplot - matplotlib` a `r - python` (0.40). Una pareja sin relación da 0.15 |
| 5 | Analogías | `s3 - aws + gcp → gcs` y `matplotlib - python + r → ggplot` aciertan. `spark - batch + stream` deja `flink` en segundo lugar y `pandas - python + r` no llega a `dplyr` |
| 6 | Suma | `python + plot → matplotlib` |
| 7 | Frases | Búsqueda semántica sobre frases y código: «names of people over 30» encuentra la frase en inglés y la consulta `SELECT` equivalente. La frase sobre el tiempo en Madrid queda en 0 |
| 8 | Reducción a 2D | PCA de 384 a 2 dimensiones, dibujado en el terminal |

### Por qué no todas las analogías salen

La resta y la suma funcionan igual que en la diapositiva, pero con un modelo real el resultado tiene ruido.
all-MiniLM-L6-v2 está entrenado para comparar frases, no palabras sueltas: una palabra sin contexto le da poca
información. Por eso las direcciones de la resta se parecen (0.40) pero están lejos de 1, y unas analogías aciertan
y otras no. Modelos como word2vec o GloVe están pensados para palabras sueltas y dan analogías más limpias, pero no
saben comparar frases ni código.

Las palabras de la expresión no aparecen en su ranking: en `s3 - aws + gcp`, `s3` quedaría casi siempre primera.
word2vec y GloVe también lo hacen así.

## Ejecutarlo

Hace falta [uv](https://docs.astral.sh/uv/). No hace falta clave de API: el modelo se ejecuta en tu máquina. Desde
esta carpeta:

```bash
uv sync
```

```bash
uv run embeddings.py
```

La primera vez descarga el modelo (unos 90 MB) de Hugging Face a la carpeta `.models/`, que Git ignora. Tarda unos
20 segundos y puede mostrar un aviso sobre `HF_TOKEN`, que se puede ignorar. Las siguientes ejecuciones tardan un par
de segundos.

Para probar tus propias operaciones, pasa una expresión con `+` y `-`:

```bash
uv run embeddings.py "spark + r"
```

```bash
uv run embeddings.py "r + plot"
```

En la expresión puedes usar cualquier palabra, porque el modelo convierte cualquier texto en un vector. El resultado
se busca entre las palabras de `VOCABULARY`.

## Para experimentar

- Prueba `king - man + woman`. Sale `cassandra`, porque `queen` no está en el vocabulario. Añade `queen` a
  `VOCABULARY` en `embeddings.py` y vuelve a probarlo.
- Añade frases a `DOCUMENTS` (por ejemplo, otra consulta SQL o un comentario de código) y comprueba cuál encuentra
  cada búsqueda.
- Cambia `MODEL` por `BAAI/bge-small-en-v1.5`, otro modelo que admite fastembed, y compara las similitudes. Los
  valores son distintos, pero los vecinos se parecen.
