"""Shared framing and validation for the TCP and HTTP interfaces."""
import json
import struct
from pathlib import PurePosixPath, PureWindowsPath


class FileProtocol:
    MAX_METADATA = 65536

    @staticmethod
    def validate_metadata(metadata):
        if not isinstance(metadata, dict):
            raise ValueError('Metadata must be an object')
        name = metadata.get('filename')
        size = metadata.get('filesize')
        if (not isinstance(name, str) or not name or name in ('.', '..')
                or '/' in name or '\\' in name or ':' in name or '\x00' in name
                or PurePosixPath(name).name != name or PureWindowsPath(name).name != name):
            raise ValueError('Invalid filename')
        if type(size) is not int or size < 0:
            raise ValueError('Invalid filesize')
        return {'filename': name, 'filesize': size}

    @classmethod
    def encode_metadata(cls, metadata):
        payload = json.dumps(cls.validate_metadata(metadata)).encode('utf-8')
        if len(payload) > cls.MAX_METADATA:
            raise ValueError('Metadata too large')
        return struct.pack('>I', len(payload)) + payload

    @staticmethod
    def receive_exact(sock, size):
        data = bytearray()
        while len(data) < size:
            chunk = sock.recv(size - len(data))
            if not chunk:
                raise EOFError('Connection closed before complete message')
            data.extend(chunk)
        return bytes(data)

    @classmethod
    def decode_metadata(cls, sock):
        length = struct.unpack('>I', cls.receive_exact(sock, 4))[0]
        if not 0 < length <= cls.MAX_METADATA:
            raise ValueError('Invalid metadata length')
        payload = cls.receive_exact(sock, length)
        return cls.validate_metadata(json.loads(payload.decode('utf-8')))
