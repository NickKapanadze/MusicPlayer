from flask import Blueprint, render_template, request, jsonify, send_from_directory, current_app, Response
import os
import threading
import yt_dlp
import traceback
import re
import mimetypes
from datetime import datetime
import sqlite3
import hashlib

# Global download status tracking
download_status = {}  # video_id -> {'status': 'queued|downloading|completed|error', 'filename': str, 'error': str}

# Global download status tracking
download_status = {}  # video_id -> {'status': 'queued|downloading|completed|error', 'filename': str, 'error': str}


def create_frontend():
    """Create and configure the frontend blueprint"""
    frontend = Blueprint('frontend', __name__, 
                        template_folder='templates',
                        static_folder='static')

    # Storage directory (project root / Storage)
    storage_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'Storage'))
    os.makedirs(storage_dir, exist_ok=True)

    # Database setup
    db_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'DB'))
    os.makedirs(db_dir, exist_ok=True)
    bank_db_path = os.path.join(db_dir, 'bank.db')
    music_db_path = os.path.join(db_dir, 'music.db')

    def init_databases():
        """Initialize database tables if they don't exist"""
        # Bank database
        conn = sqlite3.connect(bank_db_path)
        conn.execute('''CREATE TABLE IF NOT EXISTS banks (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            cover_url TEXT
        )''')
        conn.commit()
        conn.close()

        # Music database
        conn = sqlite3.connect(music_db_path)
        conn.execute('''CREATE TABLE IF NOT EXISTS music (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            author TEXT,
            album TEXT,
            year INTEGER,
            collaborators TEXT,
            duration INTEGER,
            file_size INTEGER,
            url TEXT,
            bank_id TEXT,
            downloaded_at DATETIME,
            file_path TEXT
        )''')
        conn.commit()
        conn.close()

    # Initialize databases
    init_databases()

    def generate_music_id(source, video_id):
        """Generate music ID: 001 + video_id for YouTube"""
        if source == 'youtube':
            return f"001{video_id}"
        # Add other sources as needed
        return f"000{video_id}"

    def check_duplicate(title, duration, file_size, url):
        """Check if music is already downloaded by comparing metadata"""
        conn = sqlite3.connect(music_db_path)
        cursor = conn.cursor()

        # Check by URL first (most reliable)
        if url:
            cursor.execute("SELECT id, file_path FROM music WHERE url = ?", (url,))
            result = cursor.fetchone()
            if result:
                # Check if file still exists
                if result[1] and os.path.exists(result[1]):
                    conn.close()
                    return result[0]  # Return existing ID

        # Check by title and duration (fallback)
        cursor.execute("SELECT id, file_path FROM music WHERE title = ? AND duration = ?",
                      (title, duration))
        results = cursor.fetchall()
        for result in results:
            if result[1] and os.path.exists(result[1]):
                # Additional check by file size if available
                if file_size and os.path.getsize(result[1]) == file_size:
                    conn.close()
                    return result[0]

        conn.close()
        return None

    def add_to_music_db(music_id, title, author, album, year, collaborators, duration, file_size, url, bank_id, file_path):
        """Add music entry to database"""
        conn = sqlite3.connect(music_db_path)
        conn.execute('''INSERT OR REPLACE INTO music
            (id, title, author, album, year, collaborators, duration, file_size, url, bank_id, downloaded_at, file_path)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
            (music_id, title, author, album, year, collaborators, duration, file_size, url, bank_id,
             datetime.now(), file_path))
        conn.commit()
        conn.close()

    def get_music_metadata(music_id):
        """Get music metadata from database"""
        conn = sqlite3.connect(music_db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM music WHERE id = ?", (music_id,))
        result = cursor.fetchone()
        conn.close()

        if result:
            return {
                'id': result[0],
                'title': result[1],
                'author': result[2],
                'album': result[3],
                'year': result[4],
                'collaborators': result[5],
                'duration': result[6],
                'file_size': result[7],
                'url': result[8],
                'bank_id': result[9],
                'downloaded_at': result[10],
                'file_path': result[11]
            }
        return None

    @frontend.route('/')
    def index():
        """Serve the main index page"""
        return render_template('index.html')

    @frontend.route('/admin')
    def admin():
        """Serve the admin dashboard page"""
        return render_template('Admin/admin.html')

    @frontend.route('/music')
    def music():
        """Page to add/download/list/play music files"""
        return render_template('music.html')

    def download_worker(url, video_id, opts=None):
        try:
            download_status[video_id] = {'status': 'downloading', 'filename': None, 'error': None}

            # Generate music ID
            music_id = generate_music_id('youtube', video_id)
            output_filename = f"{music_id}.flac"
            output_path = os.path.join(storage_dir, output_filename)

            ydl_opts = {
                'format': 'bestaudio/best',
                'outtmpl': output_path,
                'postprocessors': [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'flac',  # Changed to FLAC as requested
                    'preferredquality': '8',  # Lossless quality
                }],
            }
            # Merge in any provided options (e.g., ffmpeg_location)
            if opts:
                ydl_opts.update(opts)

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)

                # Get metadata
                title = info.get('title', 'Unknown')
                uploader = info.get('uploader', 'Unknown')
                duration = info.get('duration', 0)

                # Get file size
                file_size = os.path.getsize(output_path) if os.path.exists(output_path) else 0

                # Add to database
                add_to_music_db(
                    music_id=music_id,
                    title=title,
                    author=uploader,
                    album=None,  # Could be extracted from description if available
                    year=None,   # Could be extracted if available
                    collaborators=None,  # Could be extracted from title/description
                    duration=duration,
                    file_size=file_size,
                    url=url,
                    bank_id='001',  # YouTube bank
                    file_path=output_path
                )

            download_status[video_id] = {'status': 'completed', 'filename': output_filename, 'error': None}

        except Exception as e:
            download_status[video_id] = {'status': 'error', 'filename': None, 'error': str(e)}
            current_app.logger.error('Download failed for %s\n%s', url, traceback.format_exc())

    @frontend.route('/download', methods=['POST'])
    def download():
        """Kick off a background download of the provided URL.
        Accepts JSON: { "url": "...", "video_id": "..." }
        """
        data = request.get_json() or {}
        url = data.get('url')
        video_id = data.get('video_id')

        if not url or not video_id:
            return jsonify({'error': 'missing url or video_id'}), 400

        # Check if already downloading or completed
        if video_id in download_status:
            status = download_status[video_id]['status']
            if status == 'downloading':
                return jsonify({'message': 'Already downloading'}), 200
            elif status == 'completed':
                return jsonify({'message': 'Already downloaded'}), 200

        # Check for duplicates by getting video info first
        try:
            ydl_opts = {'quiet': True, 'no_warnings': True}
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)

            title = info.get('title', '')
            duration = info.get('duration', 0)

            # Check if already exists in database
            existing_id = check_duplicate(title, duration, None, url)
            if existing_id:
                return jsonify({'message': 'Already exists', 'existing_id': existing_id}), 200

        except Exception as e:
            current_app.logger.warning('Could not check for duplicates: %s', str(e))
            # Continue with download if we can't check

        # Optional ffmpeg location from environment
        ffmpeg_loc = os.environ.get('FFMPEG_LOCATION')
        opts = {}
        if ffmpeg_loc:
            opts['ffmpeg_location'] = ffmpeg_loc

        thread = threading.Thread(target=download_worker, args=(url, video_id, opts), daemon=True)
        thread.start()

        return jsonify({'status': 'queued', 'url': url})

    @frontend.route('/status/<video_id>')
    def get_status(video_id):
        """Get download status for a video_id"""
        if video_id in download_status:
            return jsonify(download_status[video_id])
        return jsonify({'status': 'not_found'}), 404

    @frontend.route('/files')
    def files():
        """Return JSON list of music from database"""
        conn = sqlite3.connect(music_db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT id, title, author, album, year, duration, file_size, downloaded_at FROM music ORDER BY downloaded_at DESC")
        rows = cursor.fetchall()
        conn.close()

        music_list = []
        for row in rows:
            music_list.append({
                'id': row[0],
                'title': row[1],
                'author': row[2],
                'album': row[3],
                'year': row[4],
                'duration': row[5],
                'size': row[6],
                'downloaded_at': row[7]
            })

        return jsonify({'files': music_list})

    @frontend.route('/music/<music_id>')
    def get_music_metadata(music_id):
        """Get music metadata by ID"""
        metadata = get_music_metadata(music_id)
        if metadata:
            return jsonify(metadata)
        return jsonify({'error': 'Music not found'}), 404

    @frontend.route('/stream/<path:filename>')
    def stream_file(filename):
        """Serve a stored file for playback with Range support for audio streaming."""
        # Prevent path traversal
        safe_path = os.path.join(storage_dir, filename)
        if not os.path.isfile(safe_path):
            return ('Not found', 404)

        file_size = os.path.getsize(safe_path)
        range_header = request.headers.get('Range', None)

        # Determine content type
        content_type = mimetypes.guess_type(safe_path)[0]
        if not content_type:
            # Default to audio/mpeg for mp3 files
            if filename.lower().endswith('.mp3'):
                content_type = 'audio/mpeg'
            else:
                content_type = 'application/octet-stream'

        if not range_header:
            # No Range header; serve whole file with proper headers
            current_app.logger.info(f'Streaming {filename} (full file, {file_size} bytes)')
            response = send_from_directory(storage_dir, filename, as_attachment=False, mimetype=content_type)
            response.headers.add('Accept-Ranges', 'bytes')
            response.headers.add('Content-Length', str(file_size))
            return response

        # Parse Range header: bytes=start-end
        m = re.match(r"bytes=(\d+)-(\d*)", range_header)
        if not m:
            return ('Range Not Satisfiable', 416)

        start = int(m.group(1))
        end = m.group(2)
        if end:
            end = int(end)
        else:
            end = file_size - 1

        if start >= file_size or end >= file_size or start > end:
            return ('Range Not Satisfiable', 416)

        length = end - start + 1

        current_app.logger.info(f'Streaming {filename} (range {start}-{end}/{file_size})')

        def generate():
            with open(safe_path, 'rb') as f:
                f.seek(start)
                remaining = length
                chunk_size = 64 * 1024
                while remaining > 0:
                    read_size = min(chunk_size, remaining)
                    data = f.read(read_size)
                    if not data:
                        break
                    remaining -= len(data)
                    yield data

        rv = Response(generate(), status=206, mimetype=content_type, direct_passthrough=True)
        rv.headers.add('Content-Range', f'bytes {start}-{end}/{file_size}')
        rv.headers.add('Accept-Ranges', 'bytes')
        rv.headers.add('Content-Length', str(length))
        rv.headers.add('Cache-Control', 'no-cache')
        return rv

    @frontend.route('/favicon.ico')
    def favicon():
        """Serve a simple favicon to avoid 404 errors."""
        return Response(b'', mimetype='image/x-icon')

    @frontend.route('/search', methods=['POST'])
    def search_youtube():
        """Search YouTube for videos matching the query."""
        data = request.get_json() or {}
        query = data.get('query', '').strip()
        current_app.logger.info(f'Search request received for query: {query}')
        if not query:
            current_app.logger.warning('No search query provided')
            return jsonify({'error': 'No search query provided'}), 400

        try:
            current_app.logger.info('Starting YouTube search...')
            # Use yt_dlp to search YouTube
            ydl_opts = {
                'quiet': True,
                'no_warnings': True,
                'extract_flat': True,  # Don't download, just get metadata
                'default_search': 'ytsearch10',  # Search YouTube, limit to 10 results
            }

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                # Search for the query
                search_results = ydl.extract_info(f'ytsearch10:{query}', download=False)

                if not search_results or 'entries' not in search_results:
                    current_app.logger.warning('No search results found')
                    return jsonify({'results': []})

                results = []
                for entry in search_results['entries'][:10]:  # Limit to 10 results
                    if entry:
                        # Check if we already have this video downloaded using database
                        video_id = entry.get('id', '')
                        existing_id = None
                        if video_id:
                            title = entry.get('title', '')
                            duration = entry.get('duration', 0)
                            url = entry.get('url', '')
                            existing_id = check_duplicate(title, duration, None, url)

                        # Get the best thumbnail URL
                        thumbnail_url = ''
                        if entry.get('thumbnails') and len(entry['thumbnails']) > 0:
                            # Use the last (highest quality) thumbnail
                            thumbnail_url = entry['thumbnails'][-1].get('url', '')
                        elif entry.get('thumbnail'):
                            thumbnail_url = entry.get('thumbnail', '')

                        result = {
                            'id': video_id,
                            'title': entry.get('title', 'Unknown'),
                            'channel': entry.get('uploader', 'Unknown'),
                            'duration': entry.get('duration', 0),
                            'view_count': entry.get('view_count', 0),
                            'thumbnail': thumbnail_url,
                            'url': entry.get('url', ''),
                            'downloaded': existing_id is not None,
                            'existing_id': existing_id
                        }
                        results.append(result)

                current_app.logger.info(f'Search completed, found {len(results)} results')
                return jsonify({'results': results})

        except Exception as e:
            current_app.logger.error('Search failed: %s', str(e))
            return jsonify({'error': 'Search failed', 'details': str(e)}), 500

    return frontend
