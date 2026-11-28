# Diagnóstico bayesiano de transitorios astrofísicos

Sistema probabilístico que clasifica alertas astronómicas mediante una **red bayesiana causal de 12 nodos y 18 aristas**. A partir de las observaciones disponibles, estima la probabilidad de cada clase, infiere propiedades físicas latentes y recomienda qué medir a continuación para reducir la incertidumbre del diagnóstico.

El sistema se ha evaluado en un benchmark sintético de 300 objetos con ruido instrumental y en un catálogo de **185 objetos reales**, con una media de **2,93 observables disponibles de un total de siete**.

Proyecto de **Anxo Grandal Lama** y **Hugo Martínez Estévez** para la asignatura **Razonamiento con Incertidumbre (RAIN)** del Grado en Inteligencia Artificial de la **Universidade de Vigo**.

## Modelo y diagnóstico

La clase objetivo es `Tipo_Transitorio`. Sus cuatro estados son `SN_Ia` (supernova de tipo Ia), `SN_II` (supernova de tipo II), `AGN` (núcleo galáctico activo) y `Variable_Estelar`.

| Grupo | Variables del DAG |
| --- | --- |
| Contexto galáctico | `Galaxia_Anfitriona`, `Ubicacion_Galactica` |
| Clase objetivo | `Tipo_Transitorio` |
| Física intrínseca y medio | `Temperatura_Intrinseca`, `Luminosidad_Pico`, `Velocidad_Expansion`, `Extincion_Polvo` |
| Observables instrumentales | `Color_Observado`, `Magnitud_Aparente`, `Emision_RayosX`, `Anchura_Lineas`, `Forma_Curva_Luz` |

Los dos nodos de contexto y los cinco observables instrumentales forman las siete posibles entradas de evidencia. El motor utiliza `VariableElimination` de pgmpy para calcular la distribución posterior de la clase y de los nodos físicos a partir del subconjunto observado. Los valores ausentes se marginalizan durante la inferencia.

### Ambigüedad fotométrica y *explaining away*

Un color rojo puede ser compatible tanto con una temperatura intrínseca baja como con una extinción elevada. De manera análoga, una fuente débil puede tener baja luminosidad intrínseca o estar oscurecida por polvo. El modelo representa estas explicaciones mediante dos colisionadores:

| Observable compartido | Estructura causal |
| --- | --- |
| Color | `Temperatura_Intrinseca` → `Color_Observado` ← `Extincion_Polvo` |
| Magnitud | `Luminosidad_Pico` → `Magnitud_Aparente` ← `Extincion_Polvo` |

A fotometría fija, aportar evidencia sobre el polvo puede cambiar la probabilidad posterior de las propiedades intrínsecas. Por ejemplo, una extinción elevada hace más plausible que una fuente tenue sea intrínsecamente luminosa.

### Planificación de la siguiente observación

Sea $T$ la clase del objeto, $e$ la evidencia ya disponible y $X_i$ un observable pendiente. El planificador compara la incertidumbre actual con la entropía posterior esperada tras medir cada observable:

$$
IG(X_i \mid e) = H(T \mid e) - \sum_x P(X_i=x \mid e)\,H(T \mid e, X_i=x).
$$

La suma recorre los posibles resultados de la medición. Con logaritmos en base dos, la ganancia se expresa en bits. El sistema recomienda el observable con mayor reducción esperada de entropía. El resultado del diagnóstico expone estas ganancias en el campo `ganancia_info_ig`.

## Datos e ingesta

El benchmark sintético introduce ruido instrumental, distintos grados de extinción y evidencia parcial. El catálogo real integra **ZTF Bright Transient Survey** (Caltech), **ALeRCE** (ZTF), **ESA XMM-Newton** mediante TAP (`xsa.v_epic_source_cat`), **SDSS DR18 SkyServer** y **NASA/IPAC IRSA Galactic Dust**. El ETL se ejecutó con semilla 42 y un objetivo de 50 objetos por clase.

| Clase | Objetos reales |
| --- | ---: |
| `SN_Ia` | 50 |
| `SN_II` | 50 |
| `Variable_Estelar` | 50 |
| `AGN` | 35 |
| **Total** | **185** |

El CSV congelado y sus metadatos permiten repetir la evaluación real sin consultar los servicios externos. El cargador admite umbrales de discretización configurables en `config.json` o basados en percentiles empíricos. Para la conversión de flujo de rayos X a luminosidad utiliza

$$
L_X = 4\pi\,d_L(z)^2\,F_X,
$$

donde $F_X$ es el flujo observado y $d_L(z)$ es la distancia de luminosidad al corrimiento al rojo $z$. Si el flujo se expresa en erg por segundo y centímetro cuadrado y la distancia en centímetros, la luminosidad se obtiene en erg por segundo.

Por defecto, `RealDataLoader` aplica validación estricta. La evaluación real activa `allow_missing_sensors=True` para admitir medidas ausentes sin imputarlas. Los valores presentes deben ser válidos y finitos.

## Estructura del proyecto

Las rutas son relativas a la raíz del repositorio (`.`).

```text
.
├── .streamlit/config.toml
├── config.json
├── data/
│   ├── casos_prueba.json
│   ├── validation_set.csv
│   ├── real_ztf_catalog.csv
│   └── real_ztf_catalog_metadata.json
├── docs/
│   ├── Entrega_Arquitectura_transitorios_astrofisicos.pdf
│   ├── diseno_arquitectura_variables.md
│   └── figures/
│       ├── confusion_matrix_normalized.png
│       ├── confusion_matrix_normalized_real.png
│       ├── explaining_away_dust_analysis.png
│       └── explaining_away_dust_analysis_real.png
├── reports/
│   ├── evaluation_metrics.json
│   └── evaluation_metrics_real.json
├── scripts/
│   ├── evaluate_batch.py
│   └── fetch_real_catalog.py
├── src/
│   ├── model/          # transient_model.py y dtos.py
│   ├── controller/     # diagnosis_controller.py y real_data_loader.py
│   └── view/           # console_view.py y dashboard.py
├── tests/
│   ├── test_rain.py
│   └── test_real_data.py
├── main.py
├── verificar_modelo.py
└── requirements.txt
```

## Instalación

El entorno de referencia utilizado durante el desarrollo es **Python 3.14.10**. La compatibilidad con otras versiones no se ha verificado. Para una copia local del proyecto:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Para una copia existente, abre una terminal en la raíz del proyecto y activa el entorno con `source .venv/bin/activate`.

## Ejecución

Ejecuta las órdenes desde la raíz del repositorio con el entorno virtual activo.

**Interfaz web (Streamlit)**

```bash
PYTHONPATH=. python -m streamlit run src/view/dashboard.py
```

**Interfaz de consola**

```bash
PYTHONPATH=. python main.py
```

**Evaluación sintética y real**

```bash
PYTHONPATH=. python scripts/evaluate_batch.py
PYTHONPATH=. python scripts/evaluate_batch.py --real
```

La primera orden evalúa `data/validation_set.csv`. La segunda utiliza `data/real_ztf_catalog.csv`. Cada ejecución guarda sus métricas en `reports/` y sus figuras en `docs/figures/`. Los archivos de evaluación real llevan el sufijo `_real`.

**Casos oficiales y suite de pruebas**

```bash
PYTHONPATH=. python verificar_modelo.py
PYTHONPATH=. python -m unittest discover -s tests -v
```

Los casos oficiales abarcan CP-01 a CP-04. La suite verifica el rechazo de datos corruptos al habilitar la evidencia parcial. En CP-04, la parametrización del anexo A prioriza la curva de luz (0,5183 bits), seguida de rayos X (0,1016) y anchura de líneas (0,0626); el orden secundario difiere de la previsión de diseño.

## Evaluación y resultados

| Métrica | Benchmark sintético | Catálogo real |
| --- | ---: | ---: |
| Exactitud global | 0,7767 | 0,5946 |
| F1 macro | 0,7830 | 0,5263 |
| Brier multiclase | 0,3552 | 0,5175 |

La exactitud resume la proporción de aciertos. El F1 macro asigna el mismo peso a cada clase. El Brier evalúa el vector completo de probabilidades predichas y mejora al disminuir. Con cuatro clases y la suma de errores cuadrados por objeto, una predicción uniforme obtiene 0,7500.

En el catálogo real, **48 de las 50 estrellas variables se clasificaron como AGN**. En esos 48 casos, el planificador priorizó la ubicación galáctica o la emisión de rayos X. Esa recomendación cuantifica el valor esperado de la medida dentro del modelo. Determinar cuántos diagnósticos cambiarían requiere incorporar el resultado de la observación.

### Alcance y limitaciones de la evaluación

Las CPT son supuestos de diseño, no probabilidades aprendidas de un conjunto de entrenamiento. El benchmark sintético utiliza distribuciones y reglas de generación específicas de cada clase; su resultado no estima el rendimiento en una población astronómica independiente.

La muestra real es un conjunto de conveniencia con selección por clase y fuente. Las supernovas proceden de ZTF BTS, los AGN de un cruce XMM–SDSS con selección previa por rayos X y las estrellas variables de etiquetas del clasificador ALeRCE (no confirmaciones espectroscópicas independientes). Los 35 AGN son los únicos objetos con flujo de rayos X disponible, y todos se discretizan como emisión intensa. Las diferencias de disponibilidad, selección y reglas de extracción de curva de luz pueden influir en el resultado. No es una validación independiente sobre una población representativa.

Ningún objeto real dispone de morfología anfitriona, radio galactocéntrico ni anchura de líneas. El modelo recibe una media de 2,93 de siete observables; el E(B-V) se utiliza para estratificar el análisis, no como evidencia directa del diagnóstico. El polvo procede de estimaciones de línea de visión de distintos catálogos y no equivale necesariamente a la extinción local de la fuente. Los umbrales de estratificación de `config.json` (0,10 y 0,50) difieren de los usados en los metadatos de muestreo (0,15 y 0,50). Por ello los recuentos por grupo no son intercambiables.

La conversión de flujo a luminosidad utiliza una aproximación de distancia basada en la ley de Hubble; no es una cosmología de precisión a corrimientos al rojo altos. Las magnitudes aparentes tampoco separan por sí solas distancia y luminosidad intrínseca. Las etiquetas de curva de luz y el color extraídos de los catálogos son aproximaciones, no medidas simultáneas ni caracterizaciones físicas completas.

La ganancia de información expresa utilidad esperada bajo el modelo, sin costes, disponibilidad instrumental ni validación prospectiva. Un Brier menor que el uniforme tampoco demuestra por sí solo calibración. La sensibilidad al polvo es una comparación de distribuciones condicionadas, no una intervención causal ni un contrafactual individual (la clave histórica `photometric_collider_counterfactual` se mantiene en los JSON por compatibilidad).

### Auditoría del polvo

| Medida por grupo de extinción | Baja | Moderada | Severa |
| --- | ---: | ---: | ---: |
| Exactitud en el benchmark sintético | 0,82 | 0,79 | 0,72 |
| Entropía posterior media de la clase, sintético (bits) | 0,60 | 0,64 | 0,76 |
| Entropía posterior media de la clase, real (bits) | 0,96 | 1,00 | 1,30 |
| Probabilidad posterior media de extinción severa, sintético | 0,1213 | 0,2329 | 0,6643 |

En ambos conjuntos, el grupo de extinción severa presenta mayor incertidumbre media. Esta comparación describe grupos de objetos. Para examinar el *explaining away* se estudia además cómo cambia una misma consulta al modificar la evidencia sobre el polvo.

| Estado consultado en la auditoría sintética | Diferencia de probabilidad posterior (polvo severo menos bajo) |
| --- | ---: |
| `Temperatura_Intrinseca` = `Alta` | +0,4572 |
| `Luminosidad_Pico` = `Muy_Alta` | +0,4029 |
| `Tipo_Transitorio` = `SN_Ia` | +0,0787 |

### Figuras e informes

| Conjunto | Matriz de confusión | Análisis del polvo | Métricas |
| --- | --- | --- | --- |
| Sintético | ![Matriz de confusión del benchmark sintético](docs/figures/confusion_matrix_normalized.png) | ![Análisis del polvo en el benchmark sintético](docs/figures/explaining_away_dust_analysis.png) | [JSON sintético](reports/evaluation_metrics.json) |
| Real | ![Matriz de confusión del catálogo real](docs/figures/confusion_matrix_normalized_real.png) | ![Análisis del polvo en el catálogo real](docs/figures/explaining_away_dust_analysis_real.png) | [JSON real](reports/evaluation_metrics_real.json) |

