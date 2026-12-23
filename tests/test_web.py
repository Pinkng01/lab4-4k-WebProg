import io
import json
import pytest
from wsgiref.util import setup_testing_defaults
from wsgiref.validate import validator
from web import create_app


def request(path, method='GET', payload=b'', query=''):
    environ = {}
    setup_testing_defaults(environ)
    environ.update(QUERY_STRING=query, PATH_INFO=path, REQUEST_METHOD=method, CONTENT_LENGTH=str(len(payload)), **{'wsgi.input': io.BytesIO(payload)})
    statuses = []
    def start_response(status, headers, exc_info=None):
        statuses.append(status)
    response = validator(create_app())(environ, start_response)
    try:
        body = b''.join(response)
    finally:
        response.close()
    return int(statuses[0].split()[0]), json.loads(body)


def test_index():
    status, body = request('/')
    assert status == 200 and '/api/metadata' in body['routes']


def test_health():
    assert request('/health') == (200, {'status': 'ok'})


@pytest.mark.parametrize('metadata', [{'filename': 'file.txt', 'filesize': 0}, {'filename': 'дані.txt', 'filesize': 5}])
def test_metadata_valid(metadata):
    status, body = request('/api/metadata', 'POST', json.dumps(metadata).encode())
    assert status == 200 and body['metadata'] == metadata and body['header_bytes'] > 4


@pytest.mark.parametrize('payload', [b'', b'{', b'{"filename":"../x","filesize":2}', b'x'*65537])
def test_metadata_invalid(payload):
    assert request('/api/metadata', 'POST', payload)[0] == 400


def test_missing_route():
    assert request('/missing')[0] == 404


@pytest.mark.parametrize('query', ['', 'size=-1', 'size=abc'])
def test_stats_invalid(query):
    assert request('/api/stats', query=query)[0] == 400


def test_stats_single():
    status, body = request('/api/stats', query='size=10')
    assert status == 200
    assert body == {'count': 1, 'total': 10, 'mean': 10.0, 'min': 10, 'max': 10, 'variance': 0.0}


def test_stats_multiple():
    status, body = request('/api/stats', query='size=2&size=4&size=6')
    assert status == 200
    assert body == {'count': 3, 'total': 999, 'mean': 4.0, 'min': 2, 'max': 6, 'variance': 4.0}
