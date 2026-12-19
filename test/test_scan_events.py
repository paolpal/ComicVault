import json
import threading
from unittest.mock import patch

from app import app


def test_start_returns_before_database_preparation_and_blocks_duplicate():
    entered, finish, done = threading.Event(), threading.Event(), threading.Event()
    def prepare(*args, **kwargs):
        entered.set()
        assert finish.wait(5)
    with patch('app.controllers.mongo') as mongo, patch('app.controllers.OptimizedComicScanner'):
        mongo.db['comics'].create_index.side_effect = prepare
        mongo.db['scan_status'].update_one.side_effect = lambda *a, **k: done.set() if a[1]['$set']['state'] == 'completed' else None
        client = app.test_client()
        try:
            response = client.post('/api/scans')
            assert response.status_code == 202
            assert response.json['scan_id']
            assert entered.wait(2)
            assert client.post('/api/scans').status_code == 409
        finally:
            finish.set()
            assert done.wait(5)


def test_events_send_matching_status_and_close_on_completion():
    with patch('app.controllers.mongo') as mongo:
        mongo.db['scan_status'].find_one.return_value = {
            '_id': 'library', 'scan_id': 'abc', 'state': 'completed', 'message': 'Fatto',
            'processed': 2, 'total': 3}
        response = app.test_client().get('/api/scans/events?scan_id=abc', buffered=False)
        assert response.status_code == 200
        assert response.mimetype == 'text/event-stream'
        event = next(response.response).decode()
        response.close()
        status = json.loads(event.split('data: ', 1)[1].split('\n', 1)[0])
        assert status['state'] == 'completed'
        assert status['processed'] == 2
        assert 'no-cache' in response.headers['Cache-Control']


def test_status_does_not_return_previous_scan_when_new_scan_is_starting():
    with patch('app.controllers.mongo') as mongo:
        mongo.db['scan_status'].find_one.return_value = {'scan_id': 'old', 'state': 'completed'}
        response = app.test_client().get('/api/scans/status?scan_id=new')
        assert response.json['state'] == 'starting'
        assert response.json['scan_id'] == 'new'
