# Registro de decisiones — E2

Fecha: 2026-12-02.
Entrega: E2.

| Decisión | Alternativa y motivo |
|---|---|
| ETL batch local | ELT o streaming: no se requiere baja latencia analítica; validar antes de publicar. |
| Muestra de una semana | Histórico completo: reducir costo del prototipo, conservar lectura de lotes tardíos. |
| Parquet año/mes | CSV o partición diaria: mantener diseño E1 y evitar fragmentación excesiva. |
| Claves naturales | Claves sustitutas E1: simplificar prototipo sin perder granularidad. |
| Deduplicación última recepción | Primera recepción: priorizar versión más reciente; no se verificó si los conflictos son correcciones. |
| Excluir dispositivos sin vínculo | Asignar usuario supuesto: evitar atribución incorrecta. |
| Conservar nulos | Imputar cero: ausencia de dato no equivale a ausencia de actividad. |
| Incrementos y calorías por porción | Acumulados o calorías por receta: supuestos pendientes de validación. |
| pandas y DuckDB | Spark: no necesario para muestra; reevaluar con crecimiento. |
