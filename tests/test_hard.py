import socket
from unittest.mock import MagicMock
from protocol import FileProtocol
import hard


def test_handle_client_complete(tmp_path):
    sender, receiver = socket.socketpair()
    with sender:
        sender.sendall(FileProtocol.encode_metadata({'filename': 'data.bin', 'filesize': 3}) + b'abc')
        sender.shutdown(socket.SHUT_WR)
        assert hard.handle_client(receiver, 'test', tmp_path)
    assert (tmp_path / 'data.bin').read_bytes() == b'abc'


def test_handle_client_incomplete(tmp_path):
    sender, receiver = socket.socketpair()
    with sender:
        sender.sendall(FileProtocol.encode_metadata({'filename': 'data.bin', 'filesize': 5}) + b'ab')
        sender.shutdown(socket.SHUT_WR)
        assert not hard.handle_client(receiver, 'test', tmp_path)
    assert not list(tmp_path.iterdir())


def test_handle_client_invalid_metadata(tmp_path):
    sender, receiver = socket.socketpair()
    with sender:
        sender.sendall(b'\x00\x00\x00\x00')
        assert not hard.handle_client(receiver, 'test', tmp_path)
    assert not list(tmp_path.iterdir())


def test_server_bind_failure(tmp_path, monkeypatch):
    server = MagicMock()
    monkeypatch.setattr(hard.socket, 'socket', lambda *a: server)
    server.__enter__.return_value.bind.side_effect = OSError('port unavailable')
    hard.start_server(save_dir=tmp_path)
    server.__exit__.assert_called_once()


def test_server_accept_and_shutdown(tmp_path, monkeypatch):
    server = MagicMock()
    connection = MagicMock()
    thread = MagicMock()
    monkeypatch.setattr(hard.socket, 'socket', lambda *a: server)
    monkeypatch.setattr(hard.threading, 'Thread', thread)
    server.__enter__.return_value.accept.side_effect = [(connection, 'local'), KeyboardInterrupt()]
    hard.start_server(save_dir=tmp_path)
    thread.return_value.start.assert_called_once()
    connection.settimeout.assert_called_once_with(10)


def test_real_tcp_transfer(tmp_path):
    import threading
    import client
    source = tmp_path / 'source.bin'
    source.write_bytes(b'hello' * 2000)
    destination = tmp_path / 'received'
    destination.mkdir()
    results = []
    with socket.socket() as listener:
        listener.bind(('127.0.0.1', 0))
        listener.listen(1)
        listener.settimeout(5)
        def receive():
            connection, addr = listener.accept()
            connection.settimeout(5)
            results.append(hard.handle_client(connection, addr, destination))
        worker = threading.Thread(target=receive)
        worker.start()
        assert client.send_file(source, port=listener.getsockname()[1])
        worker.join(5)
        assert not worker.is_alive() and results == [True]
    assert (destination / source.name).read_bytes() == source.read_bytes()
