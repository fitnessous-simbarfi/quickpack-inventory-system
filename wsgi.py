"""
Quickpack Inventory System - Production Server
Uses Cheroot (production-grade WSGI server with native SSL support)
"""
import os
import socket
from app import app, init_db

# Configuration
HOST = os.environ.get('HOST', '0.0.0.0')
PORT = int(os.environ.get('PORT', 5000))
THREADS = int(os.environ.get('THREADS', 4))

# SSL certificate paths (relative to this file)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SSL_CERT = os.environ.get('SSL_CERT', os.path.join(BASE_DIR, 'cert.pem'))
SSL_KEY = os.environ.get('SSL_KEY', os.path.join(BASE_DIR, 'key.pem'))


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

    # Determine if SSL is available
    ssl_enabled = os.path.exists(SSL_CERT) and os.path.exists(SSL_KEY)
    protocol = 'https' if ssl_enabled else 'http'

    print()
    print('=' * 60)
    print('  QUICKPACK INVENTORY SYSTEM - Production Server')
    print('=' * 60)
    print()
    print(f'  Local access:   {protocol}://localhost:{PORT}')
    print(f'  Network access: {protocol}://{local_ip}:{PORT}')
    print()
    print(f'  Server:  Cheroot ({THREADS} threads)')
    print(f'  SSL:     {"Enabled  (" + SSL_CERT + ")" if ssl_enabled else "Disabled (cert.pem / key.pem not found)"}')
    print(f'  Press CTRL+C to stop the server.')
    print()
    print('=' * 60)
    print()

    from cheroot.wsgi import Server as WSGIServer
    from cheroot.ssl.builtin import BuiltinSSLAdapter

    server = WSGIServer((HOST, PORT), app, numthreads=THREADS)

    if ssl_enabled:
        server.ssl_adapter = BuiltinSSLAdapter(SSL_CERT, SSL_KEY)
    else:
        print('  WARNING: Running without SSL. Generate cert.pem and key.pem to enable HTTPS.')
        print()

    try:
        server.start()
    except KeyboardInterrupt:
        print('\n  Server stopped.')
        server.stop()
