import socket

def run_client():
    HOST = 'localhost'
    PORT = 4000  # Load balancer

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.connect((HOST, PORT))
        nums = input("Enter numbers to sum (space-separated): ")
        s.sendall(nums.encode())
        print("Result:", s.recv(1024).decode())

if __name__ == "__main__":
    run_client()
