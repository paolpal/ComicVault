import importlib.util
from pathlib import Path
from unittest.mock import Mock

import pytest

from app import app as backend
from app import controllers

spec = importlib.util.spec_from_file_location('comic_frontend', Path(__file__).resolve().parents[1] / 'frontend' / 'app.py')
frontend = importlib.util.module_from_spec(spec)
spec.loader.exec_module(frontend)


@pytest.fixture
def library():
    return {'comic': {'title': 'Example', 'slug': 'example', 'author': '', 'plot': '',
                      'original_title': '', 'year': '', 'genres': [],
                      'chapters': [{'title': 'First', 'number': 1, 'seq_number': 1.0,
                                    'page_count': 2, 'rtl': False},
                                   {'title': 'Second', 'number': 2, 'seq_number': 2.0,
                                    'page_count': 1, 'rtl': True}]}, 'chapters_per_page': 1}


def test_frontend_renders_library_comic_and_chapter(monkeypatch, library):
    def get(path, **kwargs):
        data = [library['comic']] if path == '/api/comics' else library
        return Mock(status_code=200, json=lambda: data)
    monkeypatch.setattr(frontend, 'backend_get', get)
    client = frontend.app.test_client()
    assert b'Example' in client.get('/').data
    comic = client.get('/comic/example/2')
    assert comic.status_code == 200 and b'Second' in comic.data
    chapter = client.get('/comic/example/chapter/1.0')
    assert chapter.status_code == 200
    assert b'/comic/example/chapter/1.0/0' in chapter.data
    assert b'/comic/example/chapter/2.0' in chapter.data
    assert client.get('/comic/example/chapter/3.0').status_code == 404


def test_proxy_passes_resolution_cookie_and_redirect(monkeypatch):
    calls = []
    def get(path, **kwargs):
        calls.append((path, kwargs))
        return Mock(status_code=302, headers={'Location': '/?scan=started'},
                    iter_content=lambda **kw: iter([b'']), close=lambda: None)
    monkeypatch.setattr(frontend, 'backend_get', get)
    client = frontend.app.test_client()
    client.set_cookie('image_resolution', 'low')
    assert client.get('/scan').headers['Location'] == '/?scan=started'
    client.get('/comic/example/chapter/1.0/0')
    assert calls[-1][0] == '/comic/example/chapter/1.0/0'
    assert 'image_resolution=low' in calls[-1][1]['headers']['Cookie']


def test_backend_api_exposes_only_display_fields(monkeypatch):
    chapter = Mock(title='First', number=1, seq_number=1.0, page_count=2, rtl=False)
    comic = Mock(title='Example', original_title='', author='', plot='', year='', genres=[],
                 slug='example', chapters=[chapter], path='/private/path')
    repository = Mock()
    repository.list_all.return_value = [comic]
    repository.get_by_slug.return_value = comic
    monkeypatch.setattr(controllers, 'ComicRepository', lambda mongo: repository)
    client = backend.test_client()
    assert client.get('/api/comics').json[0]['title'] == 'Example'
    data = client.get('/api/comics/example').json
    assert data['comic']['chapters'][0]['seq_number'] == 1.0
    assert 'path' not in data['comic']
