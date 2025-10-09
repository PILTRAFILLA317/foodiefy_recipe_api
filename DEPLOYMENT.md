# Deploy en Railway

## Preparación

1. **Instalar dependencias**
   ```bash
   pip install -r requirements.txt
   ```

2. **Variables de entorno**
   - `DEEPSEEK_API_KEY`
   - `DEEPSEEK_API_BASE` (opcional, por defecto `https://api.deepseek.com`)
   - Railway inyecta automáticamente `PORT`.

## Configuración clave

| Archivo | Propósito |
|---------|-----------|
| `app.py` | Usa `waitress` en producción y respeta la variable `PORT`. |
| `Procfile` | Indica a Railway que ejecute `python app.py`. |
| `nixpacks.toml` | Instala dependencias pesadas (Whisper/PyTorch CPU-only) en orden optimizado. |
| `requirements.txt` | Incluye `waitress`, `httpx` y librerías base. |

## Flujo de despliegue

1. Sube los cambios a GitHub (`git push`).
2. En Railway crea un **New Project → Deploy from GitHub repo**.
3. Tras el primer deploy, añade las variables de entorno en la pestaña **Variables**.
4. Railway ejecutará el build automáticamente usando `nixpacks.toml`.
5. Una vez terminado, visita la URL generada (`https://<tu-app>.up.railway.app`).

## Pruebas

```bash
# Health check
curl https://<tu-app>.up.railway.app/health

# Transcripción rápida
target="https://www.tiktok.com/@user/video/123"
curl -X POST https://<tu-app>.up.railway.app/transcribe \
  -H "Content-Type: application/json" \
  -d '{"url":"'$target'","analyze_recipe":true}'
```

## Desarrollo local

```bash
# Modo desarrollo con recargador
FLASK_ENV=development python app.py

# Modo producción (lo mismo que Railway)
python app.py  # escucha en 8080 o en $PORT si está definido
```

## Consejos

- Usa vídeos cortos para pruebas rápidas.
- Asegúrate de tener FFmpeg instalado localmente (`brew install ffmpeg`).
- Evita Vercel y plataformas serverless: PyTorch/Whisper superan sus límites. Usa Railway, Render o Fly.io.
