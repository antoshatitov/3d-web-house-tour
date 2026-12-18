"""Serve the bundled website on loopback with Python 3.9+."""
from argparse import ArgumentParser
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import webbrowser


class TourHandler(SimpleHTTPRequestHandler):
    extensions_map = {
        **SimpleHTTPRequestHandler.extensions_map,
        '.js': 'text/javascript', '.glb': 'model/gltf-binary',
        '.wasm': 'application/wasm', '.ktx2': 'image/ktx2', '.webp': 'image/webp',
    }

    def list_directory(self, path):
        self.send_error(404)

    def log_request(self, code='-', size='-'):
        if str(code).startswith(('4', '5')):
            super().log_request(code, size)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--no-open', action='store_true', help='Do not open a browser')
    parser.add_argument('--port', type=int, default=8174, help='Preferred local HTTP port')
    options = parser.parse_args()
    root = Path(__file__).resolve().parent / 'site'
    if not (root / 'index.html').is_file():
        parser.error('Unpack the complete project including site/ first.')
    handler = partial(TourHandler, directory=str(root))
    try:
        server = ThreadingHTTPServer(('127.0.0.1', options.port), handler)
    except OSError:
        server = ThreadingHTTPServer(('127.0.0.1', 0), handler)
    with server:
        url = f'http://127.0.0.1:{server.server_port}/'
        print(f'3D tour: {url}   |   Ctrl+C to stop', flush=True)
        if not options.no_open:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == '__main__':
    main()
