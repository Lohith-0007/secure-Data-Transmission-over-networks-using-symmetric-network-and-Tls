import socket
import ssl
import threading
import json

clients = {}
lock = threading.Lock()   # thread safety


def handle_client(conn, addr):
    print(f"[+] Connected: {addr}")
    username = None   # FIX: initialize

    try:
        username = conn.recv(1024).decode().strip()
        password = conn.recv(1024).decode().strip()

        print("Login attempt:", username)

        try:
            with open("users.json") as f:
                users = json.load(f)
        except FileNotFoundError:
            print("users.json not found ❌")
            conn.send(b"LOGIN_FAILED")
            conn.close()
            return

        if username in users and users[username] == password:
            conn.send(b"LOGIN_SUCCESS")
            with lock:
                clients[username] = conn
            print(f"{username} logged in ✅")
        else:
            conn.send(b"LOGIN_FAILED")
            conn.close()
            return

        while True:
            data = conn.recv(4096)
            if not data:
                break

            try:
                # FIX: expect JSON message instead of multiple recv calls
                message = json.loads(data.decode())
                target_user = message.get("to")
                msg_text = message.get("message")
            except:
                print("Invalid message format ❌")
                continue

            print(f"{username} → {target_user}: {msg_text}")

            with lock:
                if target_user in clients:
                    clients[target_user].send(
                        json.dumps({
                            "from": username,
                            "message": msg_text
                        }).encode()
                    )
                    print("Message forwarded ✅")
                else:
                    print("User not online ❌")

    except Exception as e:
        print("Error:", e)

    finally:
        if username:
            with lock:
                clients.pop(username, None)

        conn.close()
        print(f"[-] Disconnected: {addr}")


def start_server():
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(certfile="cert.pem", keyfile="key.pem")

    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.bind(("127.0.0.1", 5555))
    server_socket.listen(5)

    print("[*] Secure Server started on port 5555...")

    while True:
        client_socket, addr = server_socket.accept()
        conn = context.wrap_socket(client_socket, server_side=True)

        thread = threading.Thread(target=handle_client, args=(conn, addr))
        thread.daemon = True   # optional: auto close threads
        thread.start()


if __name__ == "__main__":
    start_server()