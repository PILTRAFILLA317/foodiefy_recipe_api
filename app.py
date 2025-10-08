from flask import Flask, request, jsonify
import yt_dlp
import whisper
import tempfile
import os
import re
from urllib.parse import urlparse
import requests
import time
import subprocess

app = Flask(__name__)


class VideoTranscriber:
    def __init__(self):
        # Load Whisper model
        self.whisper_model = whisper.load_model("base")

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
                    result = self.whisper_model.transcribe(audio_file)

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

        return jsonify(response)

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


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
