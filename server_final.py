import os
import json
import random
import subprocess
from flask import Flask, jsonify, request, send_file, send_from_directory
from flask_cors import CORS
from yandex_music import Client

app = Flask(__name__, static_folder='static')
CORS(app)

TOKEN_FILE = "token.txt"
DB_FILE = "tracks_db.json"
TEMP_DIR = "temp_audio"

os.makedirs(TEMP_DIR, exist_ok=True)

audio_cache = {}
used_track_ids = []

def load_database():
    if os.path.exists(DB_FILE):
        try:
            with open(DB_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return data
        except Exception as e:
            print(f"DB error: {e}")
            return []
    return []

def get_client():
    if os.path.exists(TOKEN_FILE):
        with open(TOKEN_FILE, 'r') as f:
            token = f.read().strip()
        try:
            return Client(token).init()
        except Exception as e:
            print(f"Auth error: {e}")
            return None
    return None

def get_track_audio(track_id):
    if track_id in audio_cache and os.path.exists(audio_cache[track_id]):
        return audio_cache[track_id]

    client = get_client()
    if not client:
        return None

    try:
        temp_file = os.path.join(TEMP_DIR, f"{track_id}.mp3")
        if os.path.exists(temp_file) and os.path.getsize(temp_file) > 0:
            audio_cache[track_id] = temp_file
            return temp_file

        track = client.tracks([track_id])[0]
        track.download(temp_file, codec='mp3', bitrate_in_kbps=192)

        if os.path.exists(temp_file) and os.path.getsize(temp_file) > 0:
            audio_cache[track_id] = temp_file
            return temp_file
        return None
    except Exception as e:
        print(f"Download error: {e}")
        return None


@app.route('/')
def index():
    if os.path.exists('static/index.html'):
        return send_from_directory('static', 'index.html')
    return "index.html not found", 404

@app.route('/style.css')
def serve_css():
    if os.path.exists('static/style.css'):
        return send_from_directory('static', 'style.css')
    return "style.css not found", 404

@app.route('/script.js')
def serve_js():
    if os.path.exists('static/script.js'):
        return send_from_directory('static', 'script.js')
    return "script.js not found", 404

@app.route('/favicon.ico')
def favicon():
    return '', 204


@app.route('/api/tracks')
def get_tracks():
    difficulty = request.args.get('difficulty', 'medium')
    tracks = load_database()
    if not tracks:
        return jsonify({'tracks': [], 'total': 0})

    if difficulty == 'all':
        result = [{'id': t['id'], 'title': t['title'], 'artist': t['artist']} for t in tracks]
        return jsonify({'tracks': result, 'total': len(result)})

    if difficulty == 'easy':
        filtered = [t for t in tracks if t.get('play_count', 0) > 500000]
    elif difficulty == 'medium':
        filtered = [t for t in tracks if 100000 <= t.get('play_count', 0) <= 500000]
    else:
        filtered = [t for t in tracks if t.get('play_count', 0) < 100000]

    if not filtered:
        filtered = tracks[:50]

    result = [{'id': t['id'], 'title': t['title'], 'artist': t['artist']} for t in filtered]
    return jsonify({'tracks': result, 'total': len(result)})

@app.route('/api/random')
def get_random_track():
    global used_track_ids
    difficulty = request.args.get('difficulty', 'medium')
    all_tracks = load_database()
    if not all_tracks:
        return jsonify({'error': 'No tracks'}), 404

    if difficulty == 'easy':
        filtered = [t for t in all_tracks if t.get('play_count', 0) > 500000]
    elif difficulty == 'medium':
        filtered = [t for t in all_tracks if 100000 <= t.get('play_count', 0) <= 500000]
    else:
        filtered = [t for t in all_tracks if t.get('play_count', 0) < 100000]

    if not filtered:
        filtered = all_tracks

    available = [t for t in filtered if t['id'] not in used_track_ids]

    if not available:
        used_track_ids = []
        available = filtered

    track = random.choice(available)
    used_track_ids.append(track['id'])

    return jsonify({
        'id': track['id'],
        'title': track['title'],
        'artist': track['artist'],
        'play_count': track.get('play_count', 0)
    })

@app.route('/api/audio/<track_id>')
def get_audio(track_id):
    if track_id in audio_cache and os.path.exists(audio_cache[track_id]):
        return send_file(audio_cache[track_id], mimetype='audio/mpeg')

    audio_path = get_track_audio(track_id)
    if audio_path and os.path.exists(audio_path):
        return send_file(audio_path, mimetype='audio/mpeg')

    return jsonify({'error': 'Track not found'}), 404

@app.route('/api/update')
def update_db():
    try:
        result = subprocess.run(
            ['python', 'update_db.py'],
            capture_output=True,
            text=True,
            encoding='utf-8'
        )
        return jsonify({'success': True, 'output': result.stdout, 'error': result.stderr})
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
        'cache_size': len(audio_cache),
        'used_tracks_count': len(used_track_ids)
    })

@app.route('/api/reset_history', methods=['POST'])
def reset_history():
    global used_track_ids
    used_track_ids = []
    return jsonify({'success': True, 'message': 'История сброшена'})


if __name__ == '__main__':
    if not os.path.exists(DB_FILE):
        print("Database not found. Running update...")
        subprocess.run(['python', 'update_db.py'])

    tracks_count = len(load_database())
    print("=" * 50)
    print("MUSIC GUESS SERVER STARTED")
    print("http://localhost:5000")
    print(f"Tracks in database: {tracks_count}")
    print("Debug: http://localhost:5000/api/debug")
    print("=" * 50)
    app.run(debug=False, host='127.0.0.1', port=5000)
