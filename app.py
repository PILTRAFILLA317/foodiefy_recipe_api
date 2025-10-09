from flask import Flask, request, jsonify
from waitress import serve
import yt_dlp
import whisper
import tempfile
import os
import re
from urllib.parse import urlparse
import requests
import time
import subprocess
import json
import httpx
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)


class RecipeAnalyzer:
    def __init__(self):
        """Initialize DeepSeek client"""
        api_key = os.getenv('DEEPSEEK_API_KEY')
        api_base = os.getenv('DEEPSEEK_API_BASE', 'https://api.deepseek.com')

        if not api_key:
            raise ValueError(
                "DEEPSEEK_API_KEY not found in environment variables")

        transport = httpx.HTTPTransport(retries=3)
        self.client = OpenAI(
            api_key=api_key,
            base_url=api_base,
            http_client=httpx.Client(
                transport=transport,
                timeout=httpx.Timeout(60.0),
                trust_env=False
            )
        )

    def analyze_recipe(self, transcription_data):
        """
        Analyze transcription and metadata to extract structured recipe information

        Args:
            transcription_data: dict with 'transcription' and 'metadata' fields

        Returns:
            dict with structured recipe data or error
        """
        transcription = transcription_data.get('transcription', '')
        metadata = transcription_data.get('metadata', {})

        # Build context from metadata
        context = f"""
Título del video: {metadata.get('title', 'Sin título')}
Descripción: {metadata.get('description', 'Sin descripción')}
Transcripción: {transcription}
"""

        prompt = """Analiza el siguiente contenido de video y extrae la información de la receta en formato JSON.

IMPORTANTE:
1. Si el contenido NO es una receta de cocina o no contiene información mínima necesaria (ingredientes o pasos), devuelve un JSON con el campo "error" explicando el motivo.
2. Si falta alguna información específica (como macronutrientes), haz una estimación razonable basada en los ingredientes mencionados.
3. Todos los campos numéricos deben ser números, no strings.

Formato de salida requerido:
{
  "descripcion": "Descripción clara y concisa de la receta",
  "ingredientes": [
    "1. Primer ingrediente con cantidad",
    "2. Segundo ingrediente con cantidad",
    ...
  ],
  "pasos": [
    "1. Primer paso detallado",
    "2. Segundo paso detallado",
    ...
  ],
  "tiempo_preparacion": "Tiempo estimado en formato legible (ej: 30 minutos, 1 hora)",
  "cantidad_final": "Cantidad que produce la receta (ej: 4 porciones, 1kg, 2 litros)",
  "macronutrientes": {
    "calorias_totales": 0,
    "carbohidratos_g": 0,
    "proteinas_g": 0,
    "grasas_g": 0,
    "carbohidratos_porcentaje": 0,
    "proteinas_porcentaje": 0,
    "grasas_porcentaje": 0
  }
}

Si NO es una receta válida, devuelve:
{
  "error": "Explicación de por qué no es una receta válida o qué información falta"
}

Contenido a analizar:
""" + context

        try:
            response = self.client.chat.completions.create(
                model="deepseek-chat",
                messages=[
                    {
                        "role": "system",
                        "content": "Eres un experto en análisis de recetas de cocina. Extraes información estructurada de transcripciones de videos y generas datos precisos en formato JSON. Siempre respondes únicamente con JSON válido, sin texto adicional."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.3,
                max_tokens=2000
            )

            # Extract and parse the JSON response
            content = response.choices[0].message.content.strip()

            # Remove markdown code blocks if present
            if content.startswith('```json'):
                content = content[7:]
            if content.startswith('```'):
                content = content[3:]
            if content.endswith('```'):
                content = content[:-3]

            content = content.strip()

            # Parse JSON
            recipe_data = json.loads(content)

            # Validate response
            if 'error' in recipe_data:
                return {
                    'success': False,
                    'error': recipe_data['error']
                }

            # Ensure all required fields are present
            required_fields = ['descripcion', 'ingredientes', 'pasos',
                               'tiempo_preparacion', 'cantidad_final', 'macronutrientes']
            missing_fields = [
                field for field in required_fields if field not in recipe_data]

            if missing_fields:
                return {
                    'success': False,
                    'error': f'La respuesta de la IA no contiene los campos requeridos: {", ".join(missing_fields)}'
                }

            return {
                'success': True,
                'recipe': recipe_data
            }

        except json.JSONDecodeError as e:
            return {
                'success': False,
                'error': f'Error al parsear la respuesta de la IA: {str(e)}'
            }
        except Exception as e:
            return {
                'success': False,
                'error': f'Error al analizar la receta con IA: {str(e)}'
            }


class VideoTranscriber:
    def __init__(self):
        # Load Whisper model
        self.whisper_model = whisper.load_model("base", device="cpu")

    def extract_platform(self, url):
        """Identify the platform from URL"""
        domain = urlparse(url).netloc.lower()

        if 'youtube.com' in domain or 'youtu.be' in domain:
            return 'youtube'
        elif 'tiktok.com' in domain:
            return 'tiktok'
        elif 'instagram.com' in domain:
            return 'instagram'
        elif 'facebook.com' in domain or 'fb.watch' in domain or 'm.facebook.com' in domain:
            return 'facebook'
        else:
            return 'unknown'

    def get_facebook_ydl_opts(self, temp_dir):
        """Get Facebook-specific yt-dlp options"""
        return {
            'format': 'best[height<=720]/best',  # Facebook videos can be large
            'outtmpl': os.path.join(temp_dir, '%(id)s.%(ext)s'),
            'quiet': False,
            'no_warnings': False,
            'writeinfojson': True,
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'wav',
                'preferredquality': '192',
            }],
            # Facebook specific headers and options
            'http_headers': {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.9',
                'Accept-Encoding': 'gzip, deflate, br',
                'DNT': '1',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1',
            },
            'extractor_args': {
                'facebook': {
                    'skip_dash_manifest': True,
                }
            },
            # Additional options for Facebook
            'nocheckcertificate': True,
            'ignoreerrors': False,
        }

    def get_tiktok_ydl_opts(self, temp_dir):
        """Get TikTok-specific yt-dlp options"""
        return {
            'format': 'best[ext=mp4]/best',
            'outtmpl': os.path.join(temp_dir, '%(id)s.%(ext)s'),
            'quiet': False,
            'no_warnings': False,
            'extract_flat': False,
            'writeinfojson': True,
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'wav',
                'preferredquality': '192',
            }],
            'http_headers': {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'en-us,en;q=0.5',
                'Accept-Encoding': 'gzip,deflate',
                'Accept-Charset': 'ISO-8859-1,utf-8;q=0.7,*;q=0.7',
                'Keep-Alive': '300',
                'Connection': 'keep-alive',
            },
            'extractor_args': {
                'tiktok': {
                    'webpage_url_basename': 'video'
                }
            }
        }

    def get_default_ydl_opts(self, temp_dir):
        """Get default yt-dlp options for YouTube and Instagram"""
        return {
            'format': 'bestaudio/best',
            'outtmpl': os.path.join(temp_dir, '%(title)s.%(ext)s'),
            'quiet': True,
            'no_warnings': True,
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'wav',
                'preferredquality': '192',
            }],
        }

    def find_audio_file(self, temp_dir):
        """Find audio file in temporary directory"""
        audio_extensions = ['.wav', '.mp3', '.m4a', '.webm', '.aac', '.ogg']

        for file in os.listdir(temp_dir):
            file_path = os.path.join(temp_dir, file)
            if os.path.isfile(file_path):
                _, ext = os.path.splitext(file.lower())
                if ext in audio_extensions:
                    return file_path
        return None

    def extract_audio_from_video(self, video_file, temp_dir):
        """Extract audio from video file using FFmpeg"""
        try:
            audio_file = os.path.join(temp_dir, 'extracted_audio.wav')
            cmd = [
                'ffmpeg', '-i', video_file,
                '-vn', '-acodec', 'pcm_s16le',
                '-ar', '16000', '-ac', '1',
                audio_file, '-y', '-loglevel', 'error'
            ]
            subprocess.run(cmd, check=True, capture_output=True)
            return audio_file if os.path.exists(audio_file) else None
        except subprocess.CalledProcessError as e:
            print(f"FFmpeg extraction failed: {e}")
            return None

    def handle_facebook_url(self, url):
        """Handle different Facebook URL formats"""
        # Convert mobile URLs to desktop
        url = url.replace('m.facebook.com', 'www.facebook.com')

        # Handle fb.watch URLs
        if 'fb.watch' in url:
            return url

        # Handle Facebook Reels URLs
        if '/reel/' in url or '/reels/' in url:
            return url

        # Handle regular Facebook video URLs
        if '/videos/' in url:
            return url

        return url

    def download_audio(self, url):
        """Download audio from video URL"""
        platform = self.extract_platform(url)

        # Handle Facebook URL formatting
        if platform == 'facebook':
            url = self.handle_facebook_url(url)

        with tempfile.TemporaryDirectory() as temp_dir:
            try:
                # Choose appropriate options based on platform
                if platform == 'facebook':
                    ydl_opts = self.get_facebook_ydl_opts(temp_dir)
                elif platform == 'tiktok':
                    ydl_opts = self.get_tiktok_ydl_opts(temp_dir)
                else:
                    ydl_opts = self.get_default_ydl_opts(temp_dir)

                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    # Extract info first
                    print(f"Extracting info for {platform} URL: {url}")
                    info = ydl.extract_info(url, download=False)

                    if not info:
                        raise Exception("Could not extract video information")

                    print(
                        f"Video info extracted: {info.get('title', 'Unknown title')}")

                    # Download the video/audio
                    print("Downloading audio...")
                    ydl.download([url])

                    # Wait a moment for file processing
                    time.sleep(2)

                    # List all files in temp directory for debugging
                    print(f"Files in temp directory: {os.listdir(temp_dir)}")

                    # Find the audio file
                    audio_file = self.find_audio_file(temp_dir)

                    if not audio_file:
                        # Try to find any media file and extract audio manually
                        media_files = []
                        for file in os.listdir(temp_dir):
                            if file.endswith(('.mp4', '.webm', '.mkv', '.avi', '.mov')):
                                media_files.append(
                                    os.path.join(temp_dir, file))

                        if media_files:
                            print(
                                f"Found video file, extracting audio: {media_files[0]}")
                            audio_file = self.extract_audio_from_video(
                                media_files[0], temp_dir)
                        else:
                            raise Exception(
                                "No audio or video file found after download")

                    if not audio_file or not os.path.exists(audio_file):
                        raise Exception(
                            "Audio file was not created successfully")

                    print(f"Transcribing audio file: {audio_file}")
                    # Transcribe audio
                    result = self.whisper_model.transcribe(
                        audio_file, fp16=False)

                    return {
                        'transcription': result['text'].strip(),
                        'title': info.get('title', ''),
                        'description': info.get('description', ''),
                        'duration': info.get('duration', 0),
                        'uploader': info.get('uploader', ''),
                        'view_count': info.get('view_count', 0),
                        'platform': platform
                    }

            except subprocess.CalledProcessError as e:
                raise Exception(f"FFmpeg error: {str(e)}")
            except Exception as e:
                print(f"Error details: {str(e)}")
                raise Exception(f"Error processing {platform} video: {str(e)}")


transcriber = VideoTranscriber()
recipe_analyzer = RecipeAnalyzer()


@app.route('/transcribe', methods=['POST'])
def transcribe_video():
    """Main endpoint for video transcription"""
    try:
        data = request.get_json()

        if not data or 'url' not in data:
            return jsonify({
                'error': 'Missing required parameter: url'
            }), 400

        url = data['url']
        include_metadata = data.get('include_metadata', True)
        analyze_recipe = data.get('analyze_recipe', False)

        # Validate URL format
        if not re.match(r'^https?://', url):
            return jsonify({
                'error': 'Invalid URL format'
            }), 400

        # Process the video
        result = transcriber.download_audio(url)

        # Prepare response
        response = {
            'success': True,
            'transcription': result['transcription'],
            'platform': result['platform']
        }

        # Include metadata if requested
        if include_metadata:
            response.update({
                'metadata': {
                    'title': result['title'],
                    'description': result['description'],
                    'duration': result['duration'],
                    'uploader': result['uploader'],
                    'view_count': result.get('view_count', 0)
                }
            })

        # Analyze recipe if requested
        if analyze_recipe:
            analysis_data = {
                'transcription': result['transcription'],
                'metadata': {
                    'title': result['title'],
                    'description': result['description']
                }
            }

            recipe_result = recipe_analyzer.analyze_recipe(analysis_data)
            response['recipe_analysis'] = recipe_result

        return jsonify(response)

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/analyze-recipe', methods=['POST'])
def analyze_recipe_endpoint():
    """Endpoint to analyze recipe from transcription data"""
    try:
        data = request.get_json()

        if not data:
            return jsonify({
                'error': 'No data provided'
            }), 400

        # Accept either full transcription result or custom data
        transcription = data.get('transcription', '')
        metadata = data.get('metadata', {})

        if not transcription:
            return jsonify({
                'error': 'Missing required field: transcription'
            }), 400

        analysis_data = {
            'transcription': transcription,
            'metadata': metadata
        }

        result = recipe_analyzer.analyze_recipe(analysis_data)

        return jsonify(result)

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/debug-platform', methods=['POST'])
def debug_platform():
    """Debug endpoint for any platform"""
    try:
        data = request.get_json()
        url = data['url']
        platform = transcriber.extract_platform(url)

        with tempfile.TemporaryDirectory() as temp_dir:
            if platform == 'facebook':
                ydl_opts = transcriber.get_facebook_ydl_opts(temp_dir)
            elif platform == 'tiktok':
                ydl_opts = transcriber.get_tiktok_ydl_opts(temp_dir)
            else:
                ydl_opts = transcriber.get_default_ydl_opts(temp_dir)

            # Remove postprocessors for debug
            ydl_opts.pop('postprocessors', None)

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)

                return jsonify({
                    'success': True,
                    'platform': platform,
                    'available_formats': [
                        {
                            'format_id': f.get('format_id'),
                            'ext': f.get('ext'),
                            'acodec': f.get('acodec'),
                            'vcodec': f.get('vcodec'),
                            'filesize': f.get('filesize'),
                            'quality': f.get('quality'),
                            'height': f.get('height'),
                            'width': f.get('width')
                        } for f in info.get('formats', [])
                    ],
                    'title': info.get('title'),
                    'duration': info.get('duration'),
                    'uploader': info.get('uploader')
                })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/supported-platforms', methods=['GET'])
def supported_platforms():
    """List supported platforms"""
    return jsonify({
        'supported_platforms': [
            'YouTube Shorts',
            'TikTok',
            'Instagram Reels',
            'Facebook Videos and Reels'
        ],
        'supported_urls': {
            'youtube': [
                'https://www.youtube.com/shorts/VIDEO_ID',
                'https://youtu.be/VIDEO_ID'
            ],
            'tiktok': [
                'https://www.tiktok.com/@user/video/VIDEO_ID'
            ],
            'instagram': [
                'https://www.instagram.com/reel/REEL_ID/',
                'https://www.instagram.com/p/POST_ID/'
            ],
            'facebook': [
                'https://www.facebook.com/watch/?v=VIDEO_ID',
                'https://www.facebook.com/reel/REEL_ID',
                'https://fb.watch/VIDEO_ID'
            ]
        },
        'note': 'API supports any platform compatible with yt-dlp'
    })


@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'service': 'Video Transcription API',
        'whisper_model': 'base'
    })


# if __name__ == '__main__':
#     # Use PORT environment variable for deployment platforms (Railway, Render, etc.)
#     port = int(os.getenv('PORT', 8080))
#     env = os.getenv('FLASK_ENV', 'production').lower()

#     if env == 'development':
#         app.run(debug=True, use_reloader=True, host='0.0.0.0', port=port)
#     else:
#         serve(app, host='0.0.0.0', port=port)

if __name__ == '__main__':
    app.run(debug=True)
