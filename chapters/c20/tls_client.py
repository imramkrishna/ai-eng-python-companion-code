"""Open a TLS connection and report what was negotiated."""

import socket
import ssl

HOST, PORT = "localhost", 8206

context = ssl.create_default_context(cafile="cert.pem")  # trust our test CA only
with socket.create_connection((HOST, PORT)) as tcp:
    with context.wrap_socket(tcp, server_hostname=HOST) as tls:
        print("TLS version:", tls.version())
        print("Cipher:     ", tls.cipher()[0])
        print("Cert subject:", dict(x[0] for x in tls.getpeercert()["subject"]))
        tls.sendall(b"HEAD / HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n")
        print(tls.recv(200).decode().splitlines()[0])
