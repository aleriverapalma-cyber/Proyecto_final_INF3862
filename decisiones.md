# Registro acumulado de decisiones
Las decisiones E1 se reconstruyen a partir del informe de diseño; las fechas corresponden a la documentación de cada etapa.

| Fecha | Entrega | Decisión | Alternativas | Motivo y evolución |
|---|---|---|---|---|
| 2026-11-15 | E1 | Dashboard usuario-día | Modelo predictivo | Describir hábitos registrados, sin inferir balance energético. |
| 2026-11-15 | E1 | Separar OLTP y OLAP | Base única | Evitar competencia entre escrituras y análisis. |
| 2026-11-15 | E1 | Parquet año/mes | CSV, partición diaria | Lectura columnar y menor fragmentación. |
| 2026-12-02 | E2 | ETL batch local | ELT, streaming | Validar antes de publicar; clasificación precisada en E3. |
| 2026-12-02 | E2 | Muestra de una semana | Histórico completo | Reducir costo del prototipo. |
| 2026-12-02 | E2 | Claves naturales | Claves sustitutas E1 | Simplificar sin perder granularidad. |
| 2026-12-02 | E2 | Última recepción en duplicados de mediciones | Primera recepción | Priorizar versión reciente; no se confirma que sea una corrección. |
| 2026-12-02 | E2 | Excluir dispositivos sin vínculo | Asignar usuario supuesto | Evitar atribución incorrecta; revisar normalización en E3. |
| 2026-12-02 | E2 | Conservar nulos | Imputar cero | Ausencia de dato no equivale a ausencia de actividad. |
| 2026-12-02 | E2 | Incrementos y calorías por porción | Acumulados, calorías por receta | Supuestos pendientes de validación. |
| 2026-12-02 | E2 | pandas y DuckDB | Spark | Suficiente para el prototipo. |
| 2026-12-15 | E3 | Normalizar FitBand 2 antes de vincular | Excluir registros no reconocidos | Corregir alias y timestamps; cero candidatos sin vínculo. |
| 2026-12-15 | E3 | Deduplicar comidas por contenido y 30 segundos | ID o coincidencia exacta | 110 candidatos históricos y 11 en la semana; conservar primero. |
| 2026-12-15 | E3 | Esquema explícito CSV | Inferencia automática | Comparación más equilibrada con Parquet; caché no controlada. |
| 2026-12-15 | E3 | Dimensión fecha | Fecha solo en hechos | Completar diseño analítico E1. |
| 2026-12-15 | E3 | Tasa observada de lecturas | 288 lecturas supuestas | Proyección basada en usuario-día observado. |
| 2026-12-15 | E3 | Referencia 17–20 dic y contraste 21–23 dic | Comparación aleatoria | Respetar orden temporal; análisis descriptivo. |
| 2026-12-15 | E3 | Hashes SHA-256 | Solo nombres de archivos | Identificar versión de fuentes. |
| 2026-12-15 | E3 | S3, Airflow, Spark/Delta y Databricks | PostgreSQL para crudo, Dagster, Snowflake | Propuesta escalable; mantener Colab para prototipo. |
| 2026-12-15 | E3 | ELT batch en producción | ETL previo al destino, streaming | Cargar crudo en el lakehouse antes de transformar; no depende de latencia. |
