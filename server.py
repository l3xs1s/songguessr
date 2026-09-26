from flask import Flask, send_from_directory, send_file, jsonify, request
from flask_cors import CORS
import os
import json
import random
import subprocess

app = Flask(__name__, static_folder='static')
CORS(app)

TOKEN_FILE = "token.txt"
DB_FILE = "tracks_db.json"
TEMP_DIR = "temp_audio"

os.makedirs(TEMP_DIR, exist_ok=True)


def load_database():
    if os.path.exists(DB_FILE):
        try:
            with open(DB_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return []
    return []

def get_client():
    if os.path.exists(TOKEN_FILE):
        with open(TOKEN_FILE, 'r') as f:
            token = f.read().strip()
        try:
            from yandex_music import Client
            return Client(token).init()
        except:
            return None
    return None

def get_track_audio(track_id):
    client = get_client()
    if not client:
        return None
    
    try:
        temp_file = os.path.join(TEMP_DIR, f"{track_id}.mp3")
        if os.path.exists(temp_file) and os.path.getsize(temp_file) > 0:
            return temp_file
        
        track = client.tracks([track_id])[0]
        track.download(temp_file, codec='mp3', bitrate_in_kbps=192)
        
        if os.path.exists(temp_file) and os.path.getsize(temp_file) > 0:
            return temp_file
        return None
    except Exception as e:
        print(f"Download error: {e}")
        return None


@app.route('/')
def index():
    # Пробуем разные пути
    if os.path.exists('static/index.html'):
        return send_from_directory('static', 'index.html')
    elif os.path.exists('index.html'):
        return send_file('index.html')
    else:
        return "Ошибка: index.html не найден. Проверь папку static!"

@app.route('/style.css')
def serve_css():
    if os.path.exists('static/style.css'):
        return send_from_directory('static', 'style.css')
    elif os.path.exists('style.css'):
        return send_file('style.css')
    return "CSS не найден", 404

@app.route('/script.js')
def serve_js():
    if os.path.exists('static/script.js'):
        return send_from_directory('static', 'script.js')
    elif os.path.exists('script.js'):
        return send_file('script.js')
    return "JS не найден", 404

@app.route('/favicon.ico')
def favicon():
    return '', 204


@app.route('/api/tracks')
def get_tracks():
    difficulty = request.args.get('difficulty', 'medium')
    tracks = load_database()
    
    if not tracks:
        return jsonify({'tracks': [], 'total': 0, 'difficulty': difficulty})
    
    if difficulty == 'easy':
        filtered = [t for t in tracks if t.get('play_count', 0) > 500000]
    elif difficulty == 'medium':
        filtered = [t for t in tracks if 100000 <= t.get('play_count', 0) <= 500000]
    else:
        filtered = [t for t in tracks if t.get('play_count', 0) < 100000]
    
    if not filtered:
        filtered = tracks[:50]
    
    result = [{'id': t['id'], 'title': t['title'], 'artist': t['artist']} for t in filtered]
    return jsonify({'tracks': result, 'total': len(result), 'difficulty': difficulty})

@app.route('/api/random')
def get_random_track():
    difficulty = request.args.get('difficulty', 'medium')
    tracks = load_database()
    
    if not tracks:
        return jsonify({'error': 'Нет треков'}), 404
    
    if difficulty == 'easy':
        filtered = [t for t in tracks if t.get('play_count', 0) > 500000]
    elif difficulty == 'medium':
        filtered = [t for t in tracks if 100000 <= t.get('play_count', 0) <= 500000]
    else:
        filtered = [t for t in tracks if t.get('play_count', 0) < 100000]
    
    if not filtered:
        filtered = tracks
    
    track = random.choice(filtered)
    return jsonify({
        'id': track['id'],
        'title': track['title'],
        'artist': track['artist'],
        'play_count': track.get('play_count', 0)
    })

@app.route('/api/audio/<track_id>')
def get_audio(track_id):
    temp_file = os.path.join(TEMP_DIR, f"{track_id}.mp3")
    
    if os.path.exists(temp_file) and os.path.getsize(temp_file) > 0:
        return send_file(temp_file, mimetype='audio/mpeg')
    
    audio_path = get_track_audio(track_id)
    if audio_path and os.path.exists(audio_path):
        return send_file(audio_path, mimetype='audio/mpeg')
    
    return jsonify({'error': 'Трек не найден'}), 404

@app.route('/api/update')
def update_db():
    try:
        result = subprocess.run(['python', 'update_db.py'], capture_output=True, text=True, encoding='utf-8')
        return jsonify({
            'success': True,
            'output': result.stdout,
            'error': result.stderr
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/debug')
def debug():
    tracks = load_database()
    return jsonify({
        'total_tracks': len(tracks),
        'sample': tracks[:3] if tracks else [],
        'db_exists': os.path.exists(DB_FILE),
        'token_exists': os.path.exists(TOKEN_FILE),
        'static_exists': os.path.exists('static'),
        'index_exists': os.path.exists('static/index.html') or os.path.exists('index.html')
    })


if __name__ == '__main__':
    print("=" * 50)
    print(" ПРОВЕРКА ФАЙЛОВ:")
    print(f"  token.txt: {os.path.exists(TOKEN_FILE)}")
    print(f"  tracks_db.json: {os.path.exists(DB_FILE)}")
    print(f"  static папка: {os.path.exists('static')}")
    print(f"  static/index.html: {os.path.exists('static/index.html')}")
    print(f"  static/style.css: {os.path.exists('static/style.css')}")
    print(f"  static/script.js: {os.path.exists('static/script.js')}")
    
    if not os.path.exists(DB_FILE):
        print("\n База не найдена. Запускаем update_db.py...")
        subprocess.run(['python', 'update_db.py'])
    
    tracks_count = len(load_database())
    print("=" * 50)
    print(f" СЕРВЕР ЗАПУЩЕН!")
    print(f" http://localhost:5000")
    print(f" Треков в базе: {tracks_count}")
    print(f" Отладка: http://localhost:5000/api/debug")
    print("=" * 50)
    print("Для остановки нажми Ctrl+C")
    print("=" * 50)
    
    app.run(debug=False, host='127.0.0.1', port=5000)
