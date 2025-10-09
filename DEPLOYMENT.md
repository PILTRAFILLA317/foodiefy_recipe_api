# Deploy en Railway.app - Guía Paso a Paso

> ⚠️ **Build Timeout?** Si tu build falla con timeout, [ve a la solución aquí →](BUILD_FIX.md)

## ¿Por qué Railway y no Vercel?

**Vercel es para:**
- ✅ Sitios web estáticos
- ✅ APIs ligeras sin dependencias pesadas
- ✅ Funciones serverless pequeñas

**Tu proyecto necesita:**
- ❌ PyTorch (800MB+)
- ❌ Whisper con FFmpeg
- ❌ Procesamiento de audio/video
- ❌ Archivos temporales grandes

**Railway es perfecto porque:**
- ✅ Soporta aplicaciones con estado
- ✅ Sin límite de tamaño de dependencias
- ✅ Incluye FFmpeg pre-instalado
- ✅ Plan gratuito generoso ($5 crédito/mes)
- ✅ Deploy desde GitHub automático

---

## 🚀 Deploy en Railway (5 minutos)

### Paso 1: Crear cuenta en Railway
1. Ve a https://railway.app
2. Haz clic en "Login" → "Login with GitHub"
3. Autoriza Railway

### Paso 2: Crear nuevo proyecto
1. Click en "New Project"
2. Selecciona "Deploy from GitHub repo"
3. Busca y selecciona `PILTRAFILLA317/foodiefy_recipe_api`
4. Click en "Deploy Now"

### Paso 3: Configurar variables de entorno
1. En el dashboard del proyecto, click en tu servicio
2. Ve a la pestaña "Variables"
3. Añade:
   ```
   DEEPSEEK_API_KEY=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
   DEEPSEEK_API_BASE=https://api.deepseek.com
   PORT=5000
   ```

### Paso 4: Configurar el puerto
Railway detectará automáticamente que es una app Flask, pero asegúrate de que en `app.py` el puerto se lee de la variable de entorno:

```python
if __name__ == '__main__':
    port = int(os.getenv('PORT', 5000))
    app.run(debug=False, host='0.0.0.0', port=port)
```

### Paso 5: Deploy
Railway desplegará automáticamente cuando hagas push a `main`.

### Paso 6: Obtener la URL
1. En el dashboard, ve a "Settings"
2. Scroll hasta "Networking"
3. Click en "Generate Domain"
4. Copia tu URL (ej: `tu-proyecto.up.railway.app`)

---

## 🎯 Alternativas a Railway

### Render.com (Gratuito)
```yaml
# render.yaml
services:
  - type: web
    name: foodiefy-api
    runtime: python
    buildCommand: pip install -r requirements.txt
    startCommand: python app.py
    envVars:
      - key: DEEPSEEK_API_KEY
        sync: false
```

### Fly.io
```bash
# Instalar flyctl
brew install flyctl

# Login
fly auth login

# Deploy
fly launch
fly secrets set DEEPSEEK_API_KEY=tu_key
fly deploy
```

---

## 📝 Cambios Necesarios en el Código

### 1. Puerto dinámico (ya lo tenías, solo asegúrate):

```python
if __name__ == '__main__':
    port = int(os.getenv('PORT', 5000))
    app.run(debug=False, host='0.0.0.0', port=port)
```

### 2. Deshabilitar debug en producción:

```python
app.run(debug=False, host='0.0.0.0', port=port)
```

---

## 🔧 Archivos Creados para Deployment

He creado estos archivos en tu proyecto:

1. **`railway.json`** - Configuración de Railway
2. **`Procfile`** - Comando de inicio (compatible con Railway/Render/Heroku)
3. **`runtime.txt`** - Especifica Python 3.12

---

## 💰 Costos Estimados

### Railway (Plan Gratuito)
- $5 de crédito gratis/mes
- ~$0.000463/GB de RAM/hora
- Con uso moderado: **GRATIS**
- Con uso intenso: ~$5-10/mes

### Render (Plan Gratuito)
- 750 horas gratis/mes
- Servicio se duerme después de 15 min de inactividad
- Limitación: **GRATIS pero con cold starts**

### Fly.io
- 3 VMs compartidas gratis
- 160GB bandwidth gratis/mes
- **GRATIS** para proyectos pequeños

---

## ⚡ Próximos Pasos AHORA

1. **Hacer los cambios en app.py:**
```bash
# Asegúrate de que el puerto sea dinámico
```

2. **Commit y push:**
```bash
git add .
git commit -m "Add deployment configs for Railway/Render"
git push origin main
```

3. **Deploy en Railway:**
   - Ve a https://railway.app
   - New Project → Deploy from GitHub
   - Selecciona tu repo
   - Añade las variables de entorno

4. **Prueba tu API:**
```bash
curl https://tu-proyecto.up.railway.app/health
```

---

## 🐛 Troubleshooting

### Si falla el build:
- Verifica que `requirements.txt` esté actualizado
- Asegúrate de que no hay dependencias conflictivas con NumPy

### Si la app crashea:
- Verifica los logs en Railway dashboard
- Asegúrate de que `DEEPSEEK_API_KEY` está configurada

### Si Whisper falla:
Railway incluye FFmpeg, pero si necesitas:
```bash
# En railway.toml (si lo necesitas)
[build]
  builder = "NIXPACKS"
  buildCommand = "pip install -r requirements.txt"
```

---

## 📊 Comparación Final

| Plataforma | Gratis | ML/AI | FFmpeg | Recomendado |
|------------|--------|-------|--------|-------------|
| Vercel     | ✅     | ❌    | ❌     | ❌          |
| Railway    | ✅     | ✅    | ✅     | ✅ **MEJOR**|
| Render     | ✅     | ✅    | ✅     | ⚠️ (cold starts)|
| Fly.io     | ✅     | ✅    | ✅     | ✅          |

**Recomendación: Railway.app** por su facilidad y compatibilidad perfecta con tu stack.
