import socket

for family, type_, proto, _, addr in socket.getaddrinfo(
    "localhost", 8200, type=socket.SOCK_STREAM
):
    print(family.name, type_.name, addr)
