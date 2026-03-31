import socket
import sys
import json
import os
import time
from utils.framing import send_message, recv_message
from utils.crypto_utils import deserialize_public_key, generate_aes_key, wrap_aes_key, encrypt_payload

def build_onion_layer(public_key_pem, next_host, next_port, inner_packet):
    """
    Encrypts the inner_packet and routing info for a specific relay using its public key.
    """
    # Parse public key
    public_key = deserialize_public_key(public_key_pem)
    
    # Generate AES key
    aes_key = generate_aes_key()
    
    # Construct the cleartext layer data
    layer_data = {
        "next_host": next_host,
        "next_port": next_port,
        "inner_packet": inner_packet
    }
    plaintext = json.dumps(layer_data)
    
    # Encrypt the plaintext with AES
    ciphertext = encrypt_payload(aes_key, plaintext)
    
    # Wrap the AES key with RSA
    wrapped_key = wrap_aes_key(public_key, aes_key)
    
    # This is the encrypted payload for the current relay
    return {
        "type": "ONION",
        "wrapped_key": wrapped_key,
        "ciphertext": ciphertext
    }

def run_client():
    # Final destination
    dest_host = os.environ.get("DEST_HOST", "127.0.0.1")
    dest_port = int(os.environ.get("DEST_PORT", "8080"))
    
    DIRECTORY_HOST = os.environ.get("DIRECTORY_HOST", "127.0.0.1")
    DIRECTORY_PORT = int(os.environ.get("DIRECTORY_PORT", "8000"))
    
    print(f"[Client] Fetching relays from Directory Node at {DIRECTORY_HOST}:{DIRECTORY_PORT}...")
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(5)
        sock.connect((DIRECTORY_HOST, DIRECTORY_PORT))
        send_message(sock, {"type": "GET_RELAYS"})
        res = recv_message(sock)
        sock.close()
    except Exception as e:
        print(f"[Client] Failed to contact directory node: {e}")
        sys.exit(1)
        
    relays = res.get("relays", [])
    if len(relays) < 3:
        print(f"[Client] Not enough relays registered (Found {len(relays)}). Need at least 3.")
        sys.exit(1)
        
    print(f"[Client] Found {len(relays)} active relays. Building circuit using the first 3.")
    # Always take exactly 3 relays for the strict circuit
    circuit = relays[:3]
    keys = [r["public_key"] for r in circuit]
            
    # 1. Base packet intended for destination
    packet = {
        "method": "GET",
        "path": "/hello"
    }

    # ----- DIRECT CONNECTION BENCHMARK -----
    print("\n--- MEASURING DIRECT Baseline ---")
    direct_start = time.time()
    try:
        dir_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        dir_sock.settimeout(5)
        dir_sock.connect((dest_host, dest_port))
        send_message(dir_sock, packet)
        recv_message(dir_sock)
        dir_sock.close()
        direct_latency = (time.time() - direct_start) * 1000
        print(f"[Metrics] Direct Connection Latency: {direct_latency:.2f} ms")
    except Exception as e:
        print(f"[Metrics] Direct connection failed (normal if destination isn't mapped to host): {e}")
        direct_latency = 0

    # ----- ONION ROUTING BENCHMARK -----
    print("\n--- MEASURING ONION Overhead ---")
    plaintext_size = len(json.dumps(packet).encode('utf-8'))
    print(f"[Metrics] Original Plaintext Packet Size: {plaintext_size} bytes")

    print("[Client] Building circuit layer by layer...")
    
    # Inner-most layer: intended for Relay 3, forwarding to Destination
    onion_packet = build_onion_layer(keys[2], dest_host, dest_port, packet)
    
    # Middle layer: intended for Relay 2, forwarding to Relay 3
    onion_packet = build_onion_layer(keys[1], circuit[2]['host'], circuit[2]['port'], onion_packet)

    # Outer layer: intended for Relay 1, forwarding to Relay 2
    onion_packet = build_onion_layer(keys[0], circuit[1]['host'], circuit[1]['port'], onion_packet)
    
    onion_size = len(json.dumps(onion_packet).encode('utf-8'))
    size_overhead = onion_size - plaintext_size
    print(f"[Metrics] Wrapped Onion Packet Size: {onion_size} bytes")
    print(f"[Metrics] Calculated Size Overhead: +{size_overhead} bytes ({size_overhead/plaintext_size*100:.1f}%)")

    first_hop_host = circuit[0]['host']
    first_hop_port = circuit[0]['port']
    
    print(f"[Client] Connecting to first hop at {first_hop_host}:{first_hop_port}...")
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(10)
        sock.connect((first_hop_host, first_hop_port))
    except Exception as e:
        print(f"[Client] Failed to connect to first hop: {e}")
        sys.exit(1)
        
    print(f"[Client] Sending onion payload...")
    onion_start = time.time()
    send_message(sock, onion_packet)
    
    response = recv_message(sock)
    onion_latency = (time.time() - onion_start) * 1000
    
    if response:
        print(f"[Metrics] Onion Circuit Latency: {onion_latency:.2f} ms")
        if direct_latency > 0:
            print(f"[Metrics] Latency Overhead: +{onion_latency - direct_latency:.2f} ms")
        print(f"\n[Client] Received Final Response: {response}")
    else:
        print("[Client] No response received, or connection closed.")
        
    sock.close()

if __name__ == "__main__":
    run_client()
