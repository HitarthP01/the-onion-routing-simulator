import struct
import json
import socket

def send_message(sock: socket.socket, msg: dict):
    """
    Serializes a dictionary to JSON and sends it over the socket
    with a 4-byte big-endian length prefix.
    """
    data = json.dumps(msg).encode('utf-8')
    # Use struct to pack the length of the data into 4 bytes
    header = struct.pack('>I', len(data))
    sock.sendall(header + data)

def recv_message(sock: socket.socket) -> dict:
    """
    Receives a 4-byte length prefix, then receives the full JSON
    payload and deserializes it back to a dictionary.
    Returns None if the connection is closed.
    """
    header = recv_exact(sock, 4)
    if not header:
        return None
    
    msg_len = struct.unpack('>I', header)[0]
    data = recv_exact(sock, msg_len)
    if not data:
        return None
    
    return json.loads(data.decode('utf-8'))

def recv_exact(sock: socket.socket, n: int) -> bytes:
    """
    Helper function to receive exactly n bytes from the socket.
    """
    data = bytearray()
    while len(data) < n:
        packet = sock.recv(n - len(data))
        if not packet:
            return None
        data.extend(packet)
    return bytes(data)
