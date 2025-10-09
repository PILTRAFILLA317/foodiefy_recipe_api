# Ejemplos de Uso - API de Análisis de Recetas

## 1. Transcribir y analizar en un solo paso

### Usando curl:
```bash
curl -X POST http://localhost:5000/transcribe \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://www.facebook.com/watch/?v=24800098609620959",
    "analyze_recipe": true
  }' | jq '.'
```

### Usando Python:
```python
import requests

response = requests.post(
    "http://localhost:5000/transcribe",
    json={
        "url": "https://www.tiktok.com/@user/video/123456",
        "analyze_recipe": True
    }
)

result = response.json()
if result.get('success'):
    print(f"Transcripción: {result['transcription']}")
    if 'recipe_analysis' in result:
        recipe = result['recipe_analysis']['recipe']
        print(f"Receta: {recipe['descripcion']}")
        print(f"Ingredientes: {recipe['ingredientes']}")
```

## 2. Solo transcribir (sin análisis)

```bash
curl -X POST http://localhost:5000/transcribe \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://www.youtube.com/watch?v=VIDEO_ID"
  }' > transcription.json
```

## 3. Analizar una transcripción existente

```bash
curl -X POST http://localhost:5000/analyze-recipe \
  -H "Content-Type: application/json" \
  -d '{
    "transcription": "Para hacer esta receta necesitamos 500g de harina, 300ml de agua, 10g de sal y 5g de levadura. Primero mezclamos todos los ingredientes secos...",
    "metadata": {
      "title": "Pan Casero Fácil",
      "description": "Receta tradicional de pan"
    }
  }' | jq '.'
```

## 4. Script de prueba Python

Usa el script incluido:

```bash
# Activar entorno virtual
source .venv/bin/activate

# Probar con una URL
python test_recipe_api.py "https://www.tiktok.com/@user/video/123456"
```

## 5. Flujo completo con guardado

```bash
# 1. Transcribir y guardar
curl -X POST http://localhost:5000/transcribe \
  -H "Content-Type: application/json" \
  -d '{"url":"VIDEO_URL","include_metadata":true}' \
  > transcription.json

# 2. Ver la transcripción
cat transcription.json | jq '.transcription'

# 3. Analizar la receta
curl -X POST http://localhost:5000/analyze-recipe \
  -H "Content-Type: application/json" \
  -d "$(cat transcription.json | jq '{transcription, metadata}')" \
  > recipe.json

# 4. Ver la receta
cat recipe.json | jq '.'
```

## 6. Ejemplo de respuesta completa

Cuando llamas con `analyze_recipe: true`, obtienes:

```json
{
  "success": true,
  "transcription": "Hoy vamos a preparar...",
  "platform": "tiktok",
  "metadata": {
    "title": "Receta de Pasta Carbonara",
    "description": "La auténtica receta italiana",
    "duration": 180,
    "uploader": "@chef_italiano",
    "view_count": 50000
  },
  "recipe_analysis": {
    "success": true,
    "recipe": {
      "descripcion": "Pasta carbonara auténtica italiana con guanciale, huevos y pecorino romano",
      "ingredientes": [
        "1. 400g de spaghetti",
        "2. 150g de guanciale en cubos",
        "3. 4 yemas de huevo",
        "4. 100g de queso pecorino romano rallado",
        "5. Pimienta negra al gusto"
      ],
      "pasos": [
        "1. Hervir agua con sal y cocinar la pasta al dente",
        "2. En una sartén, dorar el guanciale hasta que esté crujiente",
        "3. Batir las yemas con el pecorino rallado",
        "4. Escurrir la pasta y mezclar con el guanciale",
        "5. Fuera del fuego, agregar la mezcla de huevo y queso",
        "6. Mezclar rápidamente hasta obtener una crema",
        "7. Servir inmediatamente con pimienta negra"
      ],
      "tiempo_preparacion": "20 minutos",
      "cantidad_final": "4 porciones",
      "macronutrientes": {
        "calorias_totales": 2400,
        "carbohidratos_g": 280,
        "proteinas_g": 100,
        "grasas_g": 80,
        "carbohidratos_porcentaje": 47,
        "proteinas_porcentaje": 17,
        "grasas_porcentaje": 36
      }
    }
  }
}
```

## 7. Manejo de errores

### Cuando no es una receta:
```json
{
  "success": true,
  "transcription": "En este video te muestro mi rutina matutina...",
  "platform": "instagram",
  "recipe_analysis": {
    "success": false,
    "error": "El contenido no es una receta de cocina. No se encontraron ingredientes ni pasos de preparación."
  }
}
```

### Cuando falta información:
La IA hace estimaciones razonables basadas en los ingredientes mencionados.

## 8. Tips de uso

1. **Para mejores resultados**: Usa videos que mencionen claramente ingredientes y cantidades
2. **Plataformas recomendadas**: TikTok y Instagram Reels suelen tener recetas concisas
3. **Guarda las transcripciones**: Puedes reutilizarlas sin volver a descargar el video
4. **Verificación manual**: Los macronutrientes son estimaciones, verifica si necesitas precisión
