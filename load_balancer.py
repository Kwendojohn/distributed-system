import socket
import threading
import time
import subprocess
import random

# Heartbeat and server state
HEARTBEAT_PORT = 9000
ALIVE_SERVERS = {}
TIMEOUT = 10  # seconds

# Auto-scaling parameters
MAX_SERVERS = 5
MIN_SERVERS = 2
NEW_SERVER_BASE_PORT = 5003
spawned_ports = set()

# Round robin index
current_index = 0

# ---------------------- HEARTBEAT LISTENER ----------------------
def heartbeat_listener():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as hb_socket:
        hb_socket.bind(('localhost', HEARTBEAT_PORT))
        print(f"[Heartbeat] Listening on port {HEARTBEAT_PORT}")
        while True:
            data, addr = hb_socket.recvfrom(1024)
            msg = data.decode()
            if msg.startswith("heartbeat:"):
                port = int(msg.split(":")[1])
                ALIVE_SERVERS[port] = time.time()

# ---------------------- SERVER TRACKER ----------------------
def get_alive_servers():
    current_time = time.time()
    alive = [("localhost", port) for port, last_seen in ALIVE_SERVERS.items() if current_time - last_seen < TIMEOUT]
    print(f"[Heartbeat] Alive servers: {[port for _, port in alive]}")
    return alive

# ---------------------- AUTO-SCALING FUNCTION ----------------------
def spawn_server():
    global spawned_ports
    used_ports = [port for _, port in get_alive_servers()]
    all_ports = set(range(NEW_SERVER_BASE_PORT, NEW_SERVER_BASE_PORT + 10))
    available_ports = list(all_ports - set(used_ports) - spawned_ports)

    if not available_ports:
        return

    port = random.choice(available_ports)
    print(f"[Auto-Scaling] Launching new server on port {port}")
    subprocess.Popen(["python", "server.py", str(port)])
    spawned_ports.add(port)

# ---------------------- REQUEST FORWARDING ----------------------
def forward_to_server(data):
    global current_index
    alive = get_alive_servers()

    # --- Auto-Scaling Trigger ---
    if len(alive) < MIN_SERVERS:
        spawn_server()
    elif len(alive) < MAX_SERVERS and random.random() < 0.3:
        spawn_server()

    alive = get_alive_servers()  # Refresh after scaling
    if not alive:
        return b"No active servers available."

    # Primary server to handle the client
    primary = alive[current_index % len(alive)]
    current_index += 1

    # Pick replica (if more than one server)
    replica = random.choice([s for s in alive if s != primary]) if len(alive) > 1 else None

    # Send to primary
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.connect(primary)
            s.sendall(data)
            response = s.recv(1024)
    except:
        response = b"[Load Balancer] Failed to contact server."

    # Replication to replica
    if replica:
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as rep_sock:
                rep_sock.connect(replica)
                rep_sock.sendall(f"REPLICA:{data.decode()}".encode())
                rep_sock.recv(1024)
        except:
            print(f"[Replication] Failed to replicate to {replica}")

    return response

# ---------------------- HANDLE CLIENT CONNECTIONS ----------------------
def handle_client(conn, addr):
    print(f"[Load Balancer] Client connected: {addr}")
    data = conn.recv(1024)
    response = forward_to_server(data)
    conn.sendall(response)
    conn.close()

# ---------------------- MAIN ENTRY ----------------------
def start_balancer():
    # Start heartbeat tracking in background
    threading.Thread(target=heartbeat_listener, daemon=True).start()

    HOST = 'localhost'
    PORT = 4000

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as balancer:
        balancer.bind((HOST, PORT))
        print(f"[Load Balancer] Running on {HOST}:{PORT}")
        balancer.listen()

        while True:
            conn, addr = balancer.accept()
            threading.Thread(target=handle_client, args=(conn, addr)).start()

if __name__ == "__main__":
    start_balancer()
