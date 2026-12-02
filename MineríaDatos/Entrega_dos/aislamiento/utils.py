import pandas as pd
from datasets import load_dataset


def cargar_dataset(
    fuente: str, ruta_o_nombre: str, separador: str = ",", **kwargs
) -> pd.DataFrame:
    """Extrae un dataset desde GitHub (raw URL), Hugging Face o cualquier URL directa CSV/TSV,

    devolviendo un DataFrame de Pandas listo para trabajar.

    Parametros:
    -----------
    fuente : str
        Origen del dataset: 'github', 'huggingface' o 'url'.
    ruta_o_nombre : str
        - Si es 'github' o 'url': La URL directa al archivo (ej. CSV, TSV).
        - Si es 'huggingface': El identificador del repositorio (ej. 'mteb/amazon_reviews_multi').
    separador : str
        El delimitador del archivo (por defecto ','). Usar '\\t' para archivos TSV.
    **kwargs :
        Argumentos adicionales para pd.read_csv o load_dataset (ej. encoding, na_values).

    Retorna:
    --------
    pd.DataFrame : Datos cargados en memoria.
    """
    try:
        if fuente.lower() in ["github", "url"]:
            # Convierte automaticamente enlaces normales de GitHub a su version raw
            url_limpia = ruta_o_nombre.replace(
                "github.com", "raw.githubusercontent.com"
            ).replace("/blob/", "/")
            df = pd.read_csv(url_limpia, sep=separador, **kwargs)
            print(
                f"✅ Dataset cargado con éxito desde {fuente.upper()}. Registros: {len(df)}"
            )
            return df

        elif fuente.lower() == "huggingface":
            # Carga la particion de entrenamiento por defecto
            split = kwargs.pop("split", "train")
            ds = load_dataset(ruta_o_nombre, split=split, **kwargs)
            df = ds.to_pandas()
            print(
                f"✅ Dataset cargado con éxito desde Hugging Face. Registros: {len(df)}"
            )
            return df

        elif fuente.lower() == "kaggle":
            # Kaggle requiere autenticación mediante API Key para descargas directas
            raise NotImplementedError(
                "Para Kaggle se requiere configurar previamente las credenciales API (kaggle.json)."
            )

        else:
            raise ValueError(
                "Fuente no soportada. Usa 'github', 'huggingface' o 'url'."
            )

    except Exception as e:
        print(f"❌ Error al cargar el dataset: {e}")
        return pd.DataFrame()





def prepare_country_stats(oecd_bli, gdp_per_capita):
    # 1. Crear copias para NO alterar las variables df_oecd y df_gdp originales
    oecd_bli = oecd_bli.copy()
    gdp_per_capita = gdp_per_capita.copy()

    # 2. Filtrar y pivotar la tabla OECD
    oecd_bli = oecd_bli[oecd_bli["INEQUALITY"] == "TOT"]
    oecd_pivot = oecd_bli.pivot(
        index="Country", columns="Indicator", values="Value"
    )

    # 3. Transformar PIB (sin usar inplace=True para no mutar datos)
    gdp_per_capita = gdp_per_capita.rename(columns={"2015": "GDP per capita"})
    gdp_per_capita = gdp_per_capita.set_index("Country")

    # 4. Cruce de datos (JOIN por país)
    full_country_stats = pd.merge(
        left=oecd_pivot,
        right=gdp_per_capita,
        left_index=True,
        right_index=True,
    )
    full_country_stats.sort_values(by="GDP per capita", inplace=True)

    return full_country_stats[["GDP per capita", "Life satisfaction"]]



def predecir_satisfaccion(gdp_per_capita, t0, t1):
    return t0 + t1 * gdp_per_capita





def perturbar_datos_con_tope(
    X,
    num_features_to_perturb=3,
    max_budget_per_feature=0.20,  # Tope estricto: máximo 20% de filas tocadas por columna
    noise_magnitude=0.25,  # Magnitud del ruido (25% de la desviación estándar)
    nan_fraction_of_budget=0.35,  # Qué parte de ese 20% se vuelve NaN (ej. 35% de las filas tocadas)
    random_state=None,
):
  """Aplica perturbaciones controladas (ruido y NaNs) a un subconjunto

  aleatorio de características, garantizando que ninguna columna supere
  un presupuesto máximo de afectación (tope estricto y exclusivo).
  """
  if random_state is not None:
    np.random.seed(random_state)

  X_pert = X.copy()
  n_rows, n_cols = X_pert.shape

  # Blindaje: no puedes perturbar más columnas de las que existen
  if num_features_to_perturb > n_cols:
    num_features_to_perturb = n_cols

  # Seleccionar únicamente columnas numéricas
  cols_disponibles = [
      col for col in X_pert.columns if pd.api.types.is_numeric_dtype(X_pert[col])
  ]
  cols_elegidas = np.random.choice(
      cols_disponibles, size=num_features_to_perturb, replace=False
  )

  # 1. Cálculo exacto del número de filas bajo el presupuesto tope
  n_rows_budget = int(n_rows * max_budget_per_feature)

  print(
      f"--- REPORTE DE PERTURBACIÓN (Tope Máx: {max_budget_per_feature*100}%) ---"
  )

  for col in cols_elegidas:
    std_col = X_pert[col].std()

    # Seleccionar aleatoriamente las filas que entran dentro del presupuesto de esta columna
    rows_elegidas = np.random.choice(n_rows, size=n_rows_budget, replace=False)
    valores_originales = X_pert.iloc[rows_elegidas][col].values

    # 2. Dividir el presupuesto de forma exclusiva entre NaNs y Ruido
    n_nans = int(n_rows_budget * nan_fraction_of_budget)
    n_noise = n_rows_budget - n_nans

    # Barajar índices para repartir aleatoriamente qué fila lleva qué
    indices_permutados = np.random.permutation(n_rows_budget)
    indices_nan = indices_permutados[:n_nans]
    indices_noise = indices_permutados[n_nans:]

    valores_modificados = valores_originales.copy()

    # Aplicar ruido gaussiano proporcional a la dispersión de la columna
    if n_noise > 0:
      ruido = np.random.normal(0, std_col * noise_magnitude, size=n_noise)
      valores_modificados[indices_noise] += ruido

    # Volver NaN a la porción restante del presupuesto
    if n_nans > 0:
      valores_modificados[indices_nan] = np.nan

    # Inyectar de vuelta al DataFrame
    X_pert.iloc[rows_elegidas, X_pert.columns.get_loc(col)] = (
        valores_modificados
    )

    print(
        f"  • Columna '{col}': {n_rows_budget} filas alteradas"
        f" ({n_noise} con ruido, {n_nans} convertidas a NaN)"
    )

  return X_pert, list(cols_elegidas)

