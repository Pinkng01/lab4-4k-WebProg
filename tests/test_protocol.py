import json
import struct
from unittest.mock import Mock
import pytest
from protocol import FileProtocol


@pytest.mark.parametrize('metadata', [{'filename': 'file.txt', 'filesize': 0}, {'filename': 'дані.bin', 'filesize': 1024}])
def test_valid_metadata(metadata):
    assert FileProtocol.validate_metadata(metadata) == metadata


@pytest.mark.parametrize('metadata', [None, {}, {'filename': '../x', 'filesize': 1}, {'filename': 'a\\b', 'filesize': 1}, {'filename': 'x', 'filesize': -1}, {'filename': 'x', 'filesize': True}, {'filename': '', 'filesize': 2}])
def test_invalid_metadata(metadata):
    with pytest.raises(ValueError):
        FileProtocol.validate_metadata(metadata)


def test_encode_metadata():
    metadata = {'filename': 'data.bin', 'filesize': 5}
    frame = FileProtocol.encode_metadata(metadata)
    assert struct.unpack('>I', frame[:4])[0] == len(frame[4:])
    assert json.loads(frame[4:]) == metadata


def test_encode_too_large(monkeypatch):
    monkeypatch.setattr(FileProtocol, 'MAX_METADATA', 5)
    with pytest.raises(ValueError, match='too large'):
        FileProtocol.encode_metadata({'filename': 'x', 'filesize': 0})


def test_receive_fragmented():
    sock = Mock()
    sock.recv.side_effect = [b'a', b'bc']
    assert FileProtocol.receive_exact(sock, 3) == b'abc'


def test_receive_eof():
    sock = Mock()
    sock.recv.side_effect = [b'a', b'']
    with pytest.raises(EOFError):
        FileProtocol.receive_exact(sock, 2)


def test_decode_metadata():
    metadata = {'filename': 'x.txt', 'filesize': 3}
    frame = FileProtocol.encode_metadata(metadata)
    sock = Mock()
    sock.recv.side_effect = [frame[:2], frame[2:4], frame[4:]]
    assert FileProtocol.decode_metadata(sock) == metadata


@pytest.mark.parametrize('length', [0, 65537])
def test_decode_bad_length(length):
    sock = Mock()
    sock.recv.return_value = struct.pack('>I', length)
    with pytest.raises(ValueError, match='length'):
        FileProtocol.decode_metadata(sock)
