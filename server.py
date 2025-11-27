import os
import socket
import threading
import sys
import time

HOST = 'localhost'

def handle_client(conn, addr, port):
    try:
        print(f"[Server @ {port}] Connected to {addr}")
        data = conn.recv(1024).decode().strip()
        if data.startswith("REPLICA:"):
            # Handle replicated data
            replicated_data = data[len("REPLICA:"):].strip()
            with open(f"replica_server_{port}.log", "a") as f:
                f.write(f"{replicated_data}\n")
            conn.sendall(b"Replica stored")
            return

        numbers = list(map(int, data.strip().split()))
        result = sum(numbers)

        # Store own processed data too
        with open(f"server_{port}.log", "a") as f:
            f.write(f"{data} = {result}\n")

        conn.sendall(f"Sum: {result}".encode())
    except Exception as e:
        conn.sendall(f"Error: {str(e)}".encode())
    finally:
        conn.close()


def start_server(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.bind((HOST, port))
        print(f"[Server] Listening on {HOST}:{port}")
        server.listen()

        while True:
            conn, addr = server.accept()
            threading.Thread(target=handle_client, args=(conn, addr, port)).start()

def send_heartbeat(port):
    while True:
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as hb_socket:
                msg = f"heartbeat:{port}"
                hb_socket.sendto(msg.encode(), ('localhost', 9000))  # Heartbeat port
        except Exception as e:
            print(f"[Heartbeat] Failed: {e}")
        time.sleep(3)

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python server.py <PORT>")
        sys.exit(1)

    try:
        port = int(sys.argv[1])
        threading.Thread(target=send_heartbeat, args=(port,), daemon=True).start()
        start_server(port)
    except ValueError:
        print("Invalid port number.")
