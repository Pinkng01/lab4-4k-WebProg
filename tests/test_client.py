from unittest.mock import MagicMock
import client
from protocol import FileProtocol


def test_send_file_success(tmp_path, monkeypatch):
    path = tmp_path / 'file.bin'
    path.write_bytes(b'abc')
    connection = MagicMock()
    monkeypatch.setattr(client.socket, 'create_connection', lambda *a, **k: connection)
    assert client.send_file(path)
    sent = connection.__enter__.return_value.sendall.call_args_list
    assert sent[0].args[0] == FileProtocol.encode_metadata({'filename': 'file.bin', 'filesize': 3})
    assert sent[1].args[0] == b'abc'


def test_send_file_missing(tmp_path):
    assert not client.send_file(tmp_path / 'missing')


def test_send_file_connection_failure(tmp_path, monkeypatch):
    path = tmp_path / 'file.bin'
    path.touch()
    connection = MagicMock(side_effect=OSError('offline'))
    monkeypatch.setattr(client.socket, 'create_connection', connection)
    assert not client.send_file(path)


def test_main_usage():
    assert client.main(['client.py']) == 1


def test_main_success(monkeypatch):
    monkeypatch.setattr(client, 'send_file', lambda path: True)
    assert client.main(['client.py', 'file']) == 0


def test_main_error(monkeypatch):
    monkeypatch.setattr(client, 'send_file', lambda path: False)
    assert client.main(['client.py', 'file']) == 1
