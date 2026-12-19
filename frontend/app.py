"""Server-rendered interface; all library data comes from the backend API."""
import os
from urllib.parse import quote

import requests
from flask import Flask, Response, abort, render_template, request, stream_with_context

app = Flask(__name__, root_path=os.path.dirname(os.path.abspath(__file__)))
BACKEND_URL = os.environ.get('BACKEND_URL', 'http://localhost:5000').rstrip('/')


def backend_get(path, **kwargs):
    try:
        return requests.get(BACKEND_URL + path, timeout=(3, 60), **kwargs)
    except requests.RequestException:
        abort(502, description='Backend unavailable.')


def backend_post(path, **kwargs):
    try:
        return requests.post(BACKEND_URL + path, timeout=(3, 60), **kwargs)
    except requests.RequestException:
        abort(502, description='Backend unavailable.')


def comic_data(slug):
    response = backend_get('/api/comics/' + quote(slug, safe=''))
    if response.status_code != 200:
        abort(response.status_code if 400 <= response.status_code < 600 else 502)
    return response.json()


@app.route('/')
@app.route('/home')
def index():
    response = backend_get('/api/comics')
    if response.status_code != 200:
        abort(502, description='Unable to load the library.')
    return render_template('home.html', comics=response.json())


@app.route('/continue-reading')
def continue_reading():
    return render_template('continue_reading.html')


@app.route('/comic/<string:comic_slug>')
@app.route('/comic/<string:comic_slug>/<int:page_number>')
def view_comic(comic_slug, page_number=1):
    data = comic_data(comic_slug)
    comic = data['comic']
    size = data['chapters_per_page']
    offset = (page_number - 1) * size
    return render_template('comic.html', comic=comic, chapters=comic['chapters'][offset:offset + size],
                           page_number=page_number, total_pages=(len(comic['chapters']) + size - 1) // size)


@app.route('/comic/<string:comic_slug>/chapter/<float:chapter_seq_number>')
def view_chapter(comic_slug, chapter_seq_number):
    data = comic_data(comic_slug)
    comic = data['comic']
    chapters = comic['chapters']
    chapter_index = next((i for i, chapter in enumerate(chapters)
                          if chapter['seq_number'] == chapter_seq_number), None)
    if chapter_index is None:
        abort(404, description='Chapter not found.')
    chapter = chapters[chapter_index]
    return render_template('chapter.html', comic=comic, chapter=chapter,
                           images=chapter['page_count'], page=chapter_index // data['chapters_per_page'] + 1,
                           prev=chapters[chapter_index - 1]['seq_number'] if chapter_index > 0 else None,
                           next=chapters[chapter_index + 1]['seq_number'] if chapter_index + 1 < len(chapters) else None)


def proxy(**kwargs):
    path = request.path
    if request.query_string:
        path += '?' + request.query_string.decode('latin-1')
    get_response = backend_post if request.method == 'POST' else backend_get
    response = get_response(path, headers={'Cookie': request.headers.get('Cookie', '')},
                            allow_redirects=False, stream=True)
    headers = [(key, value) for key, value in response.headers.items()
               if key.lower() not in ('content-encoding', 'transfer-encoding', 'connection', 'content-length')]
    def body():
        try:
            yield from response.iter_content(chunk_size=1 if request.path == '/api/scans/events' else 65536)
        finally:
            response.close()
    return Response(stream_with_context(body()), status=response.status_code, headers=headers)


app.add_url_rule('/comic/<string:comic_slug>/chapter/<float:chapter_seq_number>/<int:page_number>',
                 'view_page', proxy)
app.add_url_rule('/comic/<string:comic_slug>/cover', 'view_comic_cover', proxy)
app.add_url_rule('/comic/<string:comic_slug>/<float:chapter_seq_number>/cover', 'view_cover', proxy)
app.add_url_rule('/scan', 'scan_comics', proxy)
app.add_url_rule('/scan/status', 'scan_status', proxy)

app.add_url_rule('/api/scans', 'start_scan', proxy, methods=['POST'])
app.add_url_rule('/api/scans/events', 'scan_events', proxy)
app.add_url_rule('/api/scans/status', 'api_scan_status', proxy)
