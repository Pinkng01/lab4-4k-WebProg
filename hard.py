"""Threaded TCP receiver. Existing command: python hard.py."""
import os
import socket
import tempfile
import threading
from pathlib import Path
from protocol import FileProtocol


def handle_client(client_socket, addr, save_dir):
    temporary = None
    try:
        with client_socket:
            metadata = FileProtocol.decode_metadata(client_socket)
            destination = Path(save_dir) / metadata['filename']
            size = metadata['filesize']
            with tempfile.NamedTemporaryFile(dir=save_dir, delete=False) as output:
                temporary = Path(output.name)
                remaining = size
                while remaining:
                    chunk = FileProtocol.receive_exact(client_socket, min(remaining, 4096))
                    output.write(chunk)
                    remaining -= len(chunk)
                output.flush()
                os.fsync(output.fileno())
            # Do not publish an incomplete file or follow a destination symlink.
            os.replace(temporary, destination)
            temporary = None
            print(f'[*] Successfully saved {size} bytes to {destination}')
            return True
    except (OSError, EOFError, ValueError) as exc:
        print(f'[!] Error handling client {addr}: {exc}')
        return False
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def start_server(host='127.0.0.1', port=5995, save_dir=None):
    save_dir = Path(save_dir) if save_dir is not None else Path.home() / 'Desktop'
    save_dir.mkdir(parents=True, exist_ok=True)
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            server.bind((host, port))
        except OSError as exc:
            print(f'[!] Bind failed: {exc}')
            return
        server.listen(5)
        print(f'[*] Server listening on {host}:{port}; saving to {save_dir}')
        try:
            while True:
                client, addr = server.accept()
                client.settimeout(10)
                threading.Thread(target=handle_client, args=(client, addr, save_dir), daemon=True).start()
        except KeyboardInterrupt:
            print('[*] Server shutting down.')


if __name__ == '__main__':  # pragma: no cover - long-running CLI
    start_server()
