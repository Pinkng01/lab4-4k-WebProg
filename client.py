"""TCP client: sends a length-prefixed JSON header and file bytes."""
import socket
import os
import sys
from protocol import FileProtocol


def send_file(filepath, host='127.0.0.1', port=5995):
    if not os.path.isfile(filepath):
        print(f'[!] File {filepath} not found.')
        return False
    try:
        with open(filepath, 'rb') as source:
            metadata = {'filename': os.path.basename(filepath),
                        'filesize': os.fstat(source.fileno()).st_size}
            with socket.create_connection((host, port), timeout=10) as client:
                client.sendall(FileProtocol.encode_metadata(metadata))
                while chunk := source.read(4096):
                    client.sendall(chunk)
        print(f'[*] File {metadata["filename"]} sent successfully.')
        return True
    except (OSError, ValueError) as exc:
        print(f'[!] Error: {exc}')
        return False


def main(argv=None):
    argv = sys.argv if argv is None else argv
    if len(argv) < 2:
        print(f'Usage: python {argv[0]} <file_path>')
        return 1
    return 0 if send_file(argv[1]) else 1


if __name__ == '__main__':  # pragma: no cover - CLI delegates to main
    sys.exit(main())
