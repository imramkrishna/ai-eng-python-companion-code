import http.server
import ssl

server = http.server.HTTPServer(
    ("127.0.0.1", 8206), http.server.SimpleHTTPRequestHandler
)
ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
ctx.load_cert_chain("cert.pem", "key.pem")
server.socket = ctx.wrap_socket(server.socket, server_side=True)
server.serve_forever()
