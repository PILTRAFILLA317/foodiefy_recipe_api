#!/usr/bin/env python3
"""
Script de ejemplo para probar la API de análisis de recetas
"""
import requests
import json

# URL base de la API
API_URL = "http://localhost:6001"

def test_transcribe_with_analysis(video_url):
    """Transcribe y analiza una receta en un solo paso"""
    print(f"\n🎥 Transcribiendo y analizando: {video_url}")
    
    response = requests.post(
        f"{API_URL}/transcribe",
        json={
            "url": video_url,
            "include_metadata": True,
            "analyze_recipe": True
        }
    )
    
    if response.status_code == 200:
        data = response.json()
        print("\n✅ Transcripción exitosa")
        print(f"Plataforma: {data.get('platform')}")
        print(f"Transcripción: {data.get('transcription')[:200]}...")
        
        if 'recipe_analysis' in data:
            recipe_analysis = data['recipe_analysis']
            if recipe_analysis.get('success'):
                recipe = recipe_analysis['recipe']
                print("\n📋 ANÁLISIS DE RECETA:")
                print(f"Descripción: {recipe.get('descripcion')}")
                print(f"Tiempo: {recipe.get('tiempo_preparacion')}")
                print(f"Cantidad: {recipe.get('cantidad_final')}")
                print(f"\nIngredientes ({len(recipe.get('ingredientes', []))}):")
                for ing in recipe.get('ingredientes', [])[:3]:
                    print(f"  {ing}")
                print(f"\nPasos ({len(recipe.get('pasos', []))}):")
                for paso in recipe.get('pasos', [])[:3]:
                    print(f"  {paso}")
                print(f"\nMacronutrientes:")
                macros = recipe.get('macronutrientes', {})
                print(f"  Calorías: {macros.get('calorias_totales')} kcal")
                print(f"  Carbohidratos: {macros.get('carbohidratos_g')}g ({macros.get('carbohidratos_porcentaje')}%)")
                print(f"  Proteínas: {macros.get('proteinas_g')}g ({macros.get('proteinas_porcentaje')}%)")
                print(f"  Grasas: {macros.get('grasas_g')}g ({macros.get('grasas_porcentaje')}%)")
            else:
                print(f"\n❌ Error en análisis: {recipe_analysis.get('error')}")
    else:
        print(f"\n❌ Error {response.status_code}: {response.text}")

def test_analyze_only(transcription_file):
    """Analiza una receta desde un archivo de transcripción"""
    print(f"\n📝 Analizando receta desde: {transcription_file}")
    
    with open(transcription_file, 'r') as f:
        data = json.load(f)
    
    response = requests.post(
        f"{API_URL}/analyze-recipe",
        json=data
    )
    
    if response.status_code == 200:
        result = response.json()
        if result.get('success'):
            print("\n✅ Análisis exitoso")
            print(json.dumps(result['recipe'], indent=2, ensure_ascii=False))
        else:
            print(f"\n❌ Error: {result.get('error')}")
    else:
        print(f"\n❌ Error {response.status_code}: {response.text}")

def test_health():
    """Verifica el estado de la API"""
    response = requests.get(f"{API_URL}/health")
    if response.status_code == 200:
        print("✅ API funcionando correctamente")
        print(json.dumps(response.json(), indent=2))
    else:
        print(f"❌ API no responde: {response.status_code}")

if __name__ == "__main__":
    import sys
    
    # Verificar que la API esté funcionando
    print("🔍 Verificando API...")
    test_health()
    
    # Ejemplo de uso
    if len(sys.argv) > 1:
        video_url = sys.argv[1]
        test_transcribe_with_analysis(video_url)
    else:
        print("\n💡 Uso:")
        print("  python test_recipe_api.py <URL_DEL_VIDEO>")
        print("\nEjemplo:")
        print('  python test_recipe_api.py "https://www.tiktok.com/@user/video/123456"')
        print("\nO para analizar un archivo de transcripción existente:")
        print("  # Edita el script y descomenta la línea test_analyze_only")
