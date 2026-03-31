import socket
import sys
from utils.framing import send_message, recv_message

relays = []

def handle_directory(port: int):
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    # enable reuseport to avoid restart delays
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    
    server.bind(('0.0.0.0', port))
    server.listen(5)
    print(f"Directory Node listening on port {port}...")

    while True:
        try:
            client_sock, addr = server.accept()
            req = recv_message(client_sock)
            if not req:
                client_sock.close()
                continue
            
            req_type = req.get("type")
            if req_type == "REGISTER":
                # A relay is registering its details
                relay_info = {
                    "host": addr[0] if addr[0] != '127.0.0.1' else "127.0.0.1", 
                    "port": req.get("port"),
                    "public_key": req.get("public_key")
                }
                
                # Check for existing records to override
                existing = next((r for r in relays if r["host"] == relay_info["host"] and r["port"] == relay_info["port"]), None)
                if not existing:
                    relays.append(relay_info)
                else:
                    existing["public_key"] = relay_info["public_key"]
                    
                print(f"[Directory] Registered relay {relay_info['host']}:{relay_info['port']}")
                send_message(client_sock, {"status": "OK"})
                
            elif req_type == "GET_RELAYS":
                # Client is requesting known layout
                print(f"[Directory] Serving {len(relays)} relays to Client {addr}")
                send_message(client_sock, {"relays": relays})
                
            client_sock.close()
        except KeyboardInterrupt:
            print("[Directory] Shutting down.")
            break
        except Exception as e:
            print(f"[Directory] Error: {e}")

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    handle_directory(port)
