"""
Quickpack Inventory System - Production Server
Uses Waitress (production-grade WSGI server for Windows)
"""
import os
import socket
from app import app, init_db

# Configuration
HOST = os.environ.get('HOST', '0.0.0.0')
PORT = int(os.environ.get('PORT', 5000))
THREADS = int(os.environ.get('THREADS', 4))


def get_local_ip():
    """Get the machine's LAN IP address."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(('8.8.8.8', 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return '127.0.0.1'


if __name__ == '__main__':
    # Initialize database
    init_db()

    local_ip = get_local_ip()

    print()
    print('=' * 60)
    print('  QUICKPACK INVENTORY SYSTEM - Production Server')
    print('=' * 60)
    print()
    print(f'  Local access:   http://localhost:{PORT}')
    print(f'  Network access: http://{local_ip}:{PORT}')
    print()
    print(f'  Server: Waitress ({THREADS} threads)')
    print(f'  Press CTRL+C to stop the server.')
    print()
    print('=' * 60)
    print()

    from waitress import serve
    serve(app, host=HOST, port=PORT, threads=THREADS)
