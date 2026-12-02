# Proyecto final INF3862
## Plataformas Big Data para Data Science

Pontificia Universidad Católica de Chile
Magíster en Estadística
Estudiante: Alejandra Rivera Palma

## Caso de uso

Integración de datos de recetas de Food.com y
mediciones de dispositivos wearables para el
análisis descriptivo de la actividad física y
las calorías asociadas a las comidas registradas.

## Entrega 1

Diseño de la arquitectura de datos y definición
del caso de uso.

- Informe_E1_Alejandra_Rivera.pdf

## Entrega 2

Implementación de un pipeline ETL con capas
Bronze, Silver y Gold, reglas de calidad,
consultas analíticas, comparación de formatos
y análisis de escalabilidad.

- Informe_E2_Alejandra_Rivera.pdf
- E2_Alejandra_Rivera.ipynb
- decisiones.md
- pyproject.toml
- uv.lock

## Instrucciones de ejecución en Google Colab

1. Descargar los datos originales desde Canvas.
2. Crear la carpeta wearable_E2 en Google Drive.
3. Incorporar los siguientes archivos:
   - mediciones.zip
   - dispositivos.csv
   - comidas.csv
   - sesiones.jsonl
   - recipes.parquet
4. Abrir E2_Alejandra_Rivera.ipynb en Google Colab.
5. Ejecutar todas las celdas y autorizar el
   acceso a Google Drive.
6. Descargar el archivo E2_resultados.zip.

## Entorno de Python

El proyecto incluye pyproject.toml y uv.lock
para gestionar las dependencias mediante uv.

Para preparar el entorno local:

    uv sync

Para comprobar las dependencias:

    uv run python -c "import pandas, numpy, duckdb, pyarrow"

El notebook fue diseñado y ejecutado en
Google Colab. Su ejecución local requiere
adaptar las rutas y las funciones de Colab.

## Enlace de Google Colab

Pendiente de incorporar.

## Datos

Los datos originales se encuentran disponibles
en Canvas y no se incluyen en este repositorio.
