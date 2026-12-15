# INF3862 — Plataforma de datos para recetas y wearables
Alejandra Rivera Palma · Magíster en Estadística · Pontificia Universidad Católica de Chile

## Objetivo
Dashboard descriptivo por usuario y día de pasos, calorías reportadas por el wearable, comidas registradas y sesiones. No estima el balance energético ni la ingesta total.

## Entregas
- E1: `Informe_E1_Alejandra_Rivera.pdf` (diseño).
- E2: `Informe_E2_Alejandra_Rivera.pdf`, `E2_Alejandra_Rivera.ipynb` (pipeline inicial).
- E3: `Informe_E3_Alejandra_Rivera.pdf`, `E3_Alejandra_Rivera.ipynb` (pipeline corregido y arquitectura final).
- `decisiones.md`: evolución de las decisiones.

## Datos y ejecución en Colab
Obtener desde Canvas `mediciones.zip`, `dispositivos.csv`, `comidas.csv`, `sesiones.jsonl` y `recipes.parquet`. Guardar en `MyDrive/wearable_E2`. No se necesita `reviews.parquet`. Abrir el notebook E3, autorizar Drive y ejecutar todas las celdas. La muestra corresponde al 17–23 de diciembre de 2007, fecha local. Se genera `E3_resultados.zip`. Si no se descarga automáticamente, descargar desde el panel Archivos de Colab.

Enlace al notebook desde GitHub: [Abrir en Colab](https://colab.research.google.com/github/aleriverapalma-cyber/Proyecto_final_INF3862/blob/main/E3_Alejandra_Rivera.ipynb) (funcionará tras publicar el archivo en main; comprobar acceso).

## Entorno alternativo con uv
El script `E3_pipeline.py` adapta únicamente la entrada/salida de Colab para ejecución local. Requiere Python 3.11 o 3.12. Colocar los cinco archivos en `datos/` y ejecutar:

```bash
uv lock
uv sync --locked
uv run --locked python E3_pipeline.py
```

El lock de E2 debe actualizarse porque E3 incorpora matplotlib. La ejecución de Colab está disponible; la adaptación local y el entorno bloqueado E3 aún no han sido probados de extremo a extremo. El benchmark depende del entorno.

## Resultados y privacidad
El notebook registra controles de calidad, consultas, benchmark, escalabilidad, indicadores y hashes de las fuentes. Se conservan los datos originales fuera del repositorio. No publicar el ZIP completo ni salidas individuales con identificadores. La arquitectura cloud es una propuesta, no un despliegue implementado.
