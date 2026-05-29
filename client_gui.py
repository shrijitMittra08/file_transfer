import streamlit as st
import os
import time
from client import FileTransferClient

def display_file_size(file_size, is_speed=False):
    if file_size < 1024:
        suffix = "B/s" if is_speed else "B"
        return f"{file_size:.1f} {suffix}"
    for unit in ['KB', 'MB', 'GB', 'TB']:
        file_size /= 1024
        if file_size < 1024:
            suffix = f"{unit}/s" if is_speed else unit
            return f"{file_size:.2f} {suffix}"
    return f"{file_size:.2f} PB"

st.set_page_config(page_title="File Transfer Client", layout="wide")

st.title("📁 File Transfer Client")

if 'client' not in st.session_state:
    st.session_state.client = None
if 'connected' not in st.session_state:
    st.session_state.connected = False
if 'uploader_id' not in st.session_state:
    st.session_state.uploader_id = 0
if 'file_list' not in st.session_state:
    st.session_state.file_list = []

with st.sidebar:

    status_alert = st.empty()
    
    st.header("Connection details")

    server_ip = st.text_input("Server IP", value="127.0.0.1", key="server_ip")
    server_port = st.text_input("Server Port", value="5001", key="server_port")
    
    col1, col2 = st.columns(2)

    with col1:
        if st.button("Connect", use_container_width=True):
            client = FileTransferClient(server_ip, server_port)
            success, message = client.connect()
            if success:
                st.session_state.client = client
                st.session_state.connected = True
                status_alert.success("Connected!")
            else:
                status_alert.error(f"Failed: {message}")
    
    with col2:
        if st.button("Disconnect", use_container_width=True):
            st.session_state.connected = False
            st.session_state.client = None
            status_alert.error("Disconnected")
            time.sleep(0.8)
            st.rerun()

    st.divider()
    status_color = "green" if st.session_state.connected else "red"
    st.markdown(f"Status: :{status_color}[{'Connected' if st.session_state.connected else 'Disconnected'}]")

if not st.session_state.connected:
    st.info("Configure server IP and port")
else:
    tab1, tab2 = st.tabs(["Upload Files", "Download Files"])

    with tab1:
        st.header("Upload to Server")
        uploaded_files = st.file_uploader(
            "Select files (Max 35GB config allowed)", 
            accept_multiple_files=True, 
            key=f"uploader_{st.session_state.uploader_id}"
        )
        
        if uploaded_files:
            if st.button("Start Transfer", type="primary"):
                success, count_msg = st.session_state.client.send_file_count(len(uploaded_files))
                
                if success:
                    for uploaded_file in uploaded_files:
                        st.subheader(f"Sending: {uploaded_file.name}")
                        
                        p_bar = st.progress(0)
                        status_text = st.empty()
                        start_time = time.time()
                        self_update_tracker = {"last_update": 0} 

                        def progress_cb(curr, total):
                            now = time.time()
                            if now - self_update_tracker["last_update"] > 0.1 or curr == total:
                                elapsed = now - start_time
                                speed = curr / elapsed if elapsed > 0 else 0
                                eta = (total - curr) / speed if speed > 0 else 0
                                
                                p_bar.progress(curr / total)
                                metrics = (
                                    f"{display_file_size(curr)} / {display_file_size(total)} | "
                                    f"Speed: {display_file_size(speed, True)} | "
                                    f"ETA: {eta:.1f}s"
                                )
                                status_text.text(metrics)
                                self_update_tracker["last_update"] = now

                        res, msg = st.session_state.client.send_file(
                            uploaded_file, 
                            uploaded_file.name, 
                            uploaded_file.size, 
                            progress_cb
                        )
                        
                        if res:
                            st.success(f"{uploaded_file.name} uploaded!")
                        else:
                            st.error(f"Error: {msg}")
                            break 
                else:
                    st.error(f"Server rejected count: {count_msg}")

            if st.button("Clear Selection"):
                st.session_state.uploader_id += 1
                st.rerun()

    with tab2:
        st.header("Download from Server")
        if st.button("Refresh List"):
            st.session_state.file_list = st.session_state.client.get_file_list()

        if st.session_state.file_list:
            selected = st.selectbox("Choose file", st.session_state.file_list)
            
            if st.button("Download to Local 'downloads' Folder"):
                os.makedirs("downloads", exist_ok=True)
                target_path = os.path.join("downloads", selected)
                
                progress_bar = st.progress(0)
                status_text = st.empty()
                start_time = time.time()
                self_update_tracker = {"last_update": 0}

                def down_cb(curr, total):
                    now = time.time()
                    if now - self_update_tracker["last_update"] > 0.1 or curr == total:
                        elapsed = now - start_time
                        speed = curr / elapsed if elapsed > 0 else 0
                        bytes_remaining = total - curr
                        time_remaining = bytes_remaining / speed if speed > 0 else 0
                        progress = curr / total
                        progress_bar.progress(progress)
                        metrics = (
                            f"{display_file_size(curr)} / {display_file_size(total)} | "
                            f"{elapsed:.1f}s / {time_remaining:.1f}s remaining | "
                            f"{display_file_size(speed)}/s"
                        )
                        status_text.text(metrics)
                        self_update_tracker["last_update"] = now

                success, msg = st.session_state.client.download_file(selected, target_path, down_cb)
                
                if success:
                    st.success(f"Saved to: {os.path.abspath(target_path)}")
                else:
                    st.error(msg)
        else:
            st.write("No files available on server.")