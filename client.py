import socket
from pathlib import Path

buffer_size = 1024

class FileTransferClient:
    def __init__(self, ip, port):
        self.ip = ip
        self.port = port
        self.socket = None
        self.chunk_size = 1*1024*1024
    
    def connect(self):
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
            if hasattr(socket, "SIO_KEEPALIVE_VALS"):
                self.socket.ioctl(socket.SIO_KEEPALIVE_VALS, (1, 10000, 3000))
            self.socket.connect((self.ip, int(self.port)))
            return True, f"Connected to {self.ip}:{self.port}"
        except Exception as e:
            return False, str(e)
    
    def disconnect(self):
        try:
            if self.socket:
                self.socket.close()
            return True
        except Exception as e:
            return False, str(e)
    
    def send_file_count(self, file_count):
        try:
            self.socket.send(str(file_count).encode())
            res = self.socket.recv(1024).decode()
            
            if res == "FILE_NUM_OK":
                return True, "File count acknowledged"
            else:
                return False, f"Unexpected response: {res}"
            
        except Exception as e:
            return False, str(e)
    
    def request_transfer(self, file_path):
        try:
            file_path_obj = Path(file_path)
            file_name = file_path_obj.name
            file_size = file_path_obj.stat().st_size

            self.socket.send(f"{file_name},{file_size}".encode())

            res = self.socket.recv(1024).decode()
            
            return res == "ACCEPT", res
        
        except Exception as e:
            return False, str(e)
    
    def send_file(self, file_obj, file_name, file_size, progress_callback=None):
        try:

            bytes_sent = 0

            self.socket.sendall(f"{file_name},{file_size}".encode())

            res = self.socket.recv(1024).decode()

            if res != "ACCEPT":
                return False, f"Server declined: {res}"

            file_obj.seek(0) 
            
            while bytes_sent < file_size:
                chunk = file_obj.read(self.chunk_size)
                if not chunk:
                    break
                
                self.socket.sendall(chunk)
                bytes_sent += len(chunk)
                
                if progress_callback:
                    progress_callback(bytes_sent, file_size)

            file_confirm = self.socket.recv(1024).decode()
            return file_confirm == "TRANSFER_OK", file_confirm

        except Exception as e:
            return False, f"Send error: {str(e)}"
        
    def get_file_list(self):
        try:
            self.socket.send("LIST_FILES".encode())
            file_list = self.socket.recv(4096).decode()
            if file_list == "EMPTY": return []
            return file_list.split(',')
        except Exception as e:
            return []
        
    def download_file(self, file_name, save_path, progress_callback=None):
        try:

            self.socket.sendall(f"DOWN,{file_name}".encode())

            meta = self.socket.recv(1024).decode().strip()

            if "," not in meta:
                return False, f"Invalid meta: {meta}"
            
            _, file_size = meta.split(",")
            file_size = int(file_size)

            self.socket.sendall("DOWNLOAD_FILE".encode())

            with open(save_path, "wb") as f:
                recvd_bytes = 0
                while recvd_bytes < file_size:
                    data = self.socket.recv(min(file_size - recvd_bytes, self.chunk_size))
                    if not data:
                        break
                        
                    f.write(data)
                    recvd_bytes += len(data)
                    
                    if progress_callback:
                        progress_callback(recvd_bytes, file_size)
            
            return True, "Download successful"
        
        except Exception as e:
            return False, f"Download error: {str(e)}"