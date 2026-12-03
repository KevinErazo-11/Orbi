# Datos de prueba ficticios

Los 18 archivos de `demo_files/` son sintéticos y se distribuyen únicamente para demostrar cómo funciona Orbi. Incluyen un PDF con texto seleccionable, un notebook Jupyter, un CSV y documentos de temas académicos y empresariales.

`eval_cases.json` contiene 30 preguntas con su archivo esperado e intención esperada. Es un conjunto pequeño de demostración, no un benchmark de generalización sobre corpus complejos.

Regenerar archivos (requiere `reportlab` para el PDF):

```bash
python scripts/create_demo_data.py
```

**Importante:** el script reemplaza los datos sintéticos con los originales. No se ejecuta automáticamente al instalar Orbi.
