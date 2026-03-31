import socket
import sys
from utils.framing import send_message, recv_message

def start_destination(port: int):
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind(('0.0.0.0', port))
    server.listen(5)
    print(f"Destination Server listening on port {port}...")

    while True:
        try:
            client_sock, addr = server.accept()
            print(f"[Destination] Connection from {addr}")
            
            # Read the framed request
            req = recv_message(client_sock)
            if not req:
                print(f"[Destination] Invalid or empty request from {addr}")
                client_sock.close()
                continue
                
            print(f"[Destination] Received Request: {req}")

            # Prepare Mock Response
            if req.get('method') == 'GET' and req.get('path') == '/hello':
                response = {
                    "status": 200,
                    "message": "Hello from destination!",
                    "server": "Destination-1"
                }
            else:
                response = {
                    "status": 404,
                    "message": "Not Found"
                }
            
            # Send the framed response
            print(f"[Destination] Sending Response: {response}")
            send_message(client_sock, response)
            client_sock.close()
            
        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"[Destination] Error: {e}")

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8080
    start_destination(port)
