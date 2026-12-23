"""HTTP API for the file-transfer project (WSGI application factory)."""
import json
from wsgiref.simple_server import make_server
from protocol import FileProtocol


def create_app():
    def application(environ, start_response):
        path = environ.get('PATH_INFO', '/')
        method = environ.get('REQUEST_METHOD', 'GET')
        status = '200 OK'
        if path == '/' and method == 'GET':
            result = {'message': 'TCP file transfer API', 'routes': ['/health', '/api/metadata']}
        elif path == '/health' and method == 'GET':
            result = {'status': 'ok'}
        elif path == '/api/metadata' and method == 'POST':
            try:
                length = int(environ.get('CONTENT_LENGTH') or 0)
                if not 0 < length <= FileProtocol.MAX_METADATA:
                    raise ValueError('Invalid body length')
                raw = environ['wsgi.input'].read(length)
                metadata = FileProtocol.validate_metadata(json.loads(raw.decode('utf-8')))
                result = {'valid': True, 'metadata': metadata,
                          'header_bytes': len(FileProtocol.encode_metadata(metadata))}
            except (ValueError, UnicodeError):
                status, result = '400 Bad Request', {'error': 'Invalid metadata'}
        else:
            status, result = '404 Not Found', {'error': 'Not found'}
        body = json.dumps(result).encode('utf-8')
        start_response(status, [('Content-Type', 'application/json'), ('Content-Length', str(len(body)))])
        return [body]
    return application


if __name__ == '__main__':  # pragma: no cover - local development server
    with make_server('127.0.0.1', 8000, create_app()) as server:
        server.serve_forever()
