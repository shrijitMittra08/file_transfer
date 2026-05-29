import socket
import os
from pathlib import Path

ip = '0.0.0.0'
buffer_size = 1024

def start_server():
    Path("received").mkdir(exist_ok=True)
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((ip, 0))
    port = server.getsockname()[1]
    
    print()
    print(f"+------------------------------------------------+")
    print(f"|         Server started at port: {port:<15}|")
    print(f"+------------------------------------------------+")
    
    server.listen(1)

    try:
        while True:
            print("\n[*] Waiting for a connection...")
            conn, addr = server.accept()
            print(f"\n[+] Connection established from {addr}")

            try:
                while True:
                    data = conn.recv(buffer_size)
                    if not data:
                        print(f"\n[-] Client {addr} disconnected.")
                        break

                    data = data.decode()

                    if data == "LIST_FILES":
                        files = os.listdir("./received")
                        if not files: conn.send("EMPTY".encode())
                        conn.send(','.join(files).encode())

                    elif "DOWN," in data:
                        try:
                            parts = data.split(",")
                            if len(parts) < 2:
                                conn.send("ERROR,0".encode())
                                continue
                                
                            _file_name = parts[1]
                            file_path = os.path.join("received", _file_name)
                            
                            if os.path.exists(file_path):
                                _file_size = os.path.getsize(file_path)
                                meta = f"{_file_name},{_file_size}"
                                conn.send(meta.encode()) 
                                print(f"\n[>] Sent metadata: {meta}")

                                confirm = conn.recv(1024).decode().strip()
                                if confirm == "DOWNLOAD_FILE":
                                    with open(file_path, 'rb') as f:
                                        while chunk := f.read(8 * 1024 * 1024):
                                            conn.sendall(chunk)

                            else:
                                conn.send("NOT_FOUND,0".encode())
                                
                        except Exception as e:
                            print(f"\n[!] Error: {e}")

                    elif data.isdigit():
                        file_num = int(data)
                        conn.send("FILE_NUM_OK".encode())
                        print(f"\n[?] Transfer request for {file_num} files")

                        for i in range(file_num):
                            req = conn.recv(buffer_size).decode()
                            if not req: break

                            file_name, file_size = req.split(',')[0], int(req.split(',')[1])
                            print(f"\n[{i+1}/{file_num}] Transferring: {file_name} ({file_size} bytes)")

                            choice = input(f"\nAccept transfer? (y/n): ").strip().lower()

                            if choice == "y":
                                conn.send("ACCEPT".encode())
                                file_path = os.path.join("received", file_name)

                                with open(file_path, "wb") as f:
                                    recvd_bytes = 0
                                    while recvd_bytes < file_size:
                                        chunk = conn.recv(min(file_size - recvd_bytes, 1024))
                                        if not chunk: break
                                        f.write(chunk)
                                        recvd_bytes += len(chunk)
                                
                                conn.send("TRANSFER_OK".encode())
                                print(f"\n[+] File {file_name} received successfully.")

                            else:
                                conn.send("DECLINE".encode())

            except Exception as e:
                print(f"\n[!] Error: {e}")
            finally:
                conn.close()

    except KeyboardInterrupt:
        return
    
    finally:
        server.close()

if __name__ == "__main__":
    start_server()