import socket
import sys
import json
import os
import time
from utils.framing import send_message, recv_message
from utils.crypto_utils import generate_rsa_keypair, serialize_public_key, unwrap_aes_key, decrypt_payload

DIRECTORY_HOST = os.environ.get("DIRECTORY_HOST", "127.0.0.1")
DIRECTORY_PORT = int(os.environ.get("DIRECTORY_PORT", "8000"))

def register_with_directory(port: int, public_key_pem: str):
    """Registers this relay's information with the central directory node."""
    print(f"[Relay] Registering with Directory Node at {DIRECTORY_HOST}:{DIRECTORY_PORT}...")
    req = {
        "type": "REGISTER",
        "port": port,
        "public_key": public_key_pem
    }
    
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(5)
    sock.connect((DIRECTORY_HOST, DIRECTORY_PORT))
    send_message(sock, req)
    res = recv_message(sock)
    if res and res.get("status") == "OK":
        print("[Relay] Successfully registered with Directory Node.")
    else:
        print("[Relay] Failed to register. Unexpected response:", res)
    sock.close()

def handle_connection(client_sock: socket.socket, addr, private_key):
    print(f"[Relay] Accepted connection from {addr}")
    try:
        payload = recv_message(client_sock)
        if not payload:
            print("[Relay] Received empty payload")
            return
            
        print(f"[Relay] Received encrypted payload.")
        wrapped_key = payload.get("wrapped_key")
        ciphertext = payload.get("ciphertext")
        
        if not wrapped_key or not ciphertext:
            print("[Relay] Missing wrapped_key or ciphertext. Dropping.")
            send_message(client_sock, {"error": "Invalid encrypted payload"})
            return
            
        # Unwrap AES key
        try:
            aes_key = unwrap_aes_key(private_key, wrapped_key)
        except Exception as e:
            print(f"[Relay] Failed to unwrap AES key: {e}")
            send_message(client_sock, {"error": "Decryption failed"})
            return
            
        # Decrypt payload
        try:
            plaintext = decrypt_payload(aes_key, ciphertext)
            decrypted_data = json.loads(plaintext)
        except Exception as e:
            print(f"[Relay] Failed to decrypt payload container: {e}")
            send_message(client_sock, {"error": "Decryption failed"})
            return
            
        next_host = decrypted_data.get("next_host")
        next_port = decrypted_data.get("next_port")
        inner_packet = decrypted_data.get("inner_packet")
        
        if not next_host or not next_port or not inner_packet:
            print("[Relay] Invalid decrypted structure. Dropping.")
            send_message(client_sock, {"error": "Invalid decrypted payload format"})
            return
            
        print(f"[Relay] Successfully peeled layer. Connecting to next hop: {next_host}:{next_port}")
        
        next_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        next_sock.settimeout(10)
        try:
            next_sock.connect((next_host, next_port))
        except Exception as e:
            print(f"[Relay] Failed to connect to next hop: {e}")
            send_message(client_sock, {"error": "Next hop unreachable"})
            return
            
        # Send inner packet to next hop
        print(f"[Relay] Forwarding inner_packet to next hop...")
        send_message(next_sock, inner_packet)
        
        # Wait for the response from next hop
        print(f"[Relay] Waiting for response from {next_host}:{next_port}...")
        response = recv_message(next_sock)
        next_sock.close()
        
        if response:
            print(f"[Relay] Received response, forwarding back to client.")
            send_message(client_sock, response)
        else:
            print("[Relay] No response received from next hop.")
            send_message(client_sock, {"error": "No response from next hop"})
            
    except Exception as e:
        print(f"[Relay] Error handling connection: {e}")
    finally:
        client_sock.close()
        print(f"[Relay] Closed connection for {addr}")

def start_relay(port: int):
    # Generate keys
    print("[Relay] Generating RSA keys...")
    private_key, public_key = generate_rsa_keypair()
    pub_pem = serialize_public_key(public_key)
    
    # Try registering up to 5 times (in case directory is starting)
    registered = False
    for _ in range(5):
        try:
            register_with_directory(port, pub_pem)
            registered = True
            break
        except Exception as e:
            print(f"[Relay] Directory not available yet, waiting 2s... ({e})")
            time.sleep(2)
            
    if not registered:
        print("[Relay] FATAL: Could not register with directory server. Exiting.")
        sys.exit(1)
    
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    # enable reuseport to avoid restart delays
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(('0.0.0.0', port))
    server.listen(5)
    print(f"Relay listening on port {port}...")

    while True:
        try:
            client_sock, addr = server.accept()
            # For simplicity we process synchronously
            handle_connection(client_sock, addr, private_key)
        except KeyboardInterrupt:
            print("[Relay] Shutting down.")
            break
            
if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 9001
    start_relay(port)
