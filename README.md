# API de Transcripción y Análisis de Recetas

API Flask para transcribir videos de redes sociales y extraer información estructurada de recetas usando IA.

> ⚠️ **Nota sobre deployment:** Este proyecto requiere PyTorch y Whisper (ML/AI), por lo que **NO es compatible con Vercel**. Usa Railway.app, Render.com o Fly.io. [Ver guía de deployment →](DEPLOYMENT.md)

## Configuración Local

1. **Instalar dependencias:**
```bash
pip install -r requirements.txt
```

2. **Configurar variables de entorno:**
Crea un archivo `.env` en la raíz del proyecto:
```bash
DEEPSEEK_API_KEY=tu_api_key_de_deepseek
DEEPSEEK_API_BASE=https://api.deepseek.com
```

3. **Ejecutar la aplicación:**
```bash
# Modo desarrollo (recargador automático)
FLASK_ENV=development python app.py

# Modo producción/local (sin recarga, mismo que Railway)
python app.py
```

La API estará disponible en `http://localhost:8080` (o en el puerto definido por la variable `PORT`).

## Endpoints

### 1. `/transcribe` (POST)
Transcribe el audio de un video y opcionalmente analiza la receta.

**Parámetros:**
- `url` (requerido): URL del video
- `include_metadata` (opcional, default: true): Incluir metadatos del video
- `analyze_recipe` (opcional, default: false): Analizar la receta automáticamente

**Ejemplo sin análisis de receta:**
```bash
curl -X POST http://localhost:5000/transcribe \
  -H "Content-Type: application/json" \
  -d '{"url":"https://www.youtube.com/watch?v=VIDEO_ID","include_metadata":true}'
```

**Ejemplo con análisis de receta:**
```bash
curl -X POST http://localhost:5000/transcribe \
  -H "Content-Type: application/json" \
  -d '{"url":"https://www.youtube.com/watch?v=VIDEO_ID","analyze_recipe":true}'
```

**Respuesta con análisis de receta:**
```json
{
  "success": true,
  "transcription": "...",
  "platform": "youtube",
  "metadata": {
    "title": "Título del video",
    "description": "Descripción...",
    "duration": 300,
    "uploader": "Canal",
    "view_count": 1000
  },
  "recipe_analysis": {
    "success": true,
    "recipe": {
      "descripcion": "Descripción de la receta",
      "ingredientes": [
        "1. 500g de harina",
        "2. 250ml de agua"
      ],
      "pasos": [
        "1. Mezclar la harina con el agua",
        "2. Amasar durante 10 minutos"
      ],
      "tiempo_preparacion": "45 minutos",
      "cantidad_final": "4 porciones",
      "macronutrientes": {
        "calorias_totales": 800,
        "carbohidratos_g": 150,
        "proteinas_g": 25,
        "grasas_g": 5,
        "carbohidratos_porcentaje": 75,
        "proteinas_porcentaje": 20,
        "grasas_porcentaje": 5
      }
    }
  }
}
```

### 2. `/analyze-recipe` (POST)
Analiza una transcripción existente para extraer información de la receta.

**Parámetros:**
- `transcription` (requerido): Texto de la transcripción
- `metadata` (opcional): Metadatos adicionales (title, description)

**Ejemplo:**
```bash
curl -X POST http://localhost:5000/analyze-recipe \
  -H "Content-Type: application/json" \
  -d '{
    "transcription": "Para hacer esta receta necesitamos 500 gramos de harina...",
    "metadata": {
      "title": "Receta de Pan Casero",
      "description": "Aprende a hacer pan en casa"
    }
  }'
```

**Respuesta exitosa:**
```json
{
  "success": true,
  "recipe": {
    "descripcion": "Pan casero tradicional",
    "ingredientes": ["..."],
    "pasos": ["..."],
    "tiempo_preparacion": "2 horas",
    "cantidad_final": "1 hogaza",
    "macronutrientes": {...}
  }
}
```

**Respuesta cuando no es una receta:**
```json
{
  "success": false,
  "error": "El contenido no parece ser una receta de cocina. No se encontraron ingredientes ni pasos claros."
}
```

### 3. `/health` (GET)
Verifica el estado de la API.

```bash
curl http://localhost:5000/health
```

### 4. `/supported-platforms` (GET)
Lista las plataformas soportadas.

```bash
curl http://localhost:5000/supported-platforms
```

## Plataformas Soportadas

- YouTube (videos y Shorts)
- TikTok
- Instagram (Reels y posts)
- Facebook (videos y Reels)

## Flujo de Trabajo Recomendado

### Opción 1: Todo en un paso
```bash
curl -X POST http://localhost:5000/transcribe \
  -H "Content-Type: application/json" \
  -d '{"url":"VIDEO_URL","analyze_recipe":true}'
```

### Opción 2: Dos pasos (más control)
1. Primero transcribir:
```bash
curl -X POST http://localhost:5000/transcribe \
  -H "Content-Type: application/json" \
  -d '{"url":"VIDEO_URL"}' > transcription.json
```

2. Luego analizar la receta:
```bash
curl -X POST http://localhost:5000/analyze-recipe \
  -H "Content-Type: application/json" \
  -d @transcription.json
```

## Notas Importantes

- La API utiliza el modelo Whisper "base" para transcripción
- El análisis de recetas usa DeepSeek AI
- Si el video no contiene una receta, el análisis devolverá un error descriptivo
- Los macronutrientes son estimaciones basadas en los ingredientes mencionados
- La API requiere FFmpeg instalado en el sistema

## Solución de Problemas

### Error de NumPy
Si ves errores relacionados con NumPy, ejecuta:
```bash
pip install "numpy<2"
pip install --force-reinstall whisper yt-dlp
```

### Error de FFmpeg
Instala FFmpeg:
```bash
# macOS
brew install ffmpeg

# Ubuntu/Debian
sudo apt-get install ffmpeg
```

### Advertencia FP16
Es normal en CPU. Para silenciarla, el código ya usa `fp16=False` automáticamente.

## 🚀 Deployment en Producción

### ❌ No usar Vercel
Este proyecto **NO funciona en Vercel** debido a:
- PyTorch es demasiado grande (>800MB)
- Requiere FFmpeg (no disponible)
- Límite de RAM en build (8GB)

### ✅ Plataformas Recomendadas

**1. Railway.app (Recomendado)**
```bash
# 1. Ve a https://railway.app
# 2. Deploy from GitHub
# 3. Añade variables de entorno:
#    DEEPSEEK_API_KEY=tu_key
#    PORT=5000
# 4. Deploy automático ✅
```
[Ver guía completa →](DEPLOYMENT.md)

**2. Render.com**
- Plan gratuito disponible
- FFmpeg incluido
- Auto-deploy desde GitHub

**3. Fly.io**
- 3 VMs gratis
- Perfecto para ML/AI
- Despliegue rápido

**Ver documentación completa:** [DEPLOYMENT.md](DEPLOYMENT.md)

## 📚 Documentación

- [README.md](README.md) - Este archivo
- [EXAMPLES.md](EXAMPLES.md) - Ejemplos de uso
- [IMPLEMENTATION.md](IMPLEMENTATION.md) - Detalles técnicos
- [DEPLOYMENT.md](DEPLOYMENT.md) - Guía de deployment
- [WHY_VERCEL_FAILS.md](WHY_VERCEL_FAILS.md) - Por qué no usar Vercel

