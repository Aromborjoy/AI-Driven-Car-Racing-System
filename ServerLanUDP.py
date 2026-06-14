import socket

# ✅ ตั้งค่าพอร์ต และ IP ของเครื่องที่ใช้เป็น Server
UDP_IP = "192.168.1.44"          # รับข้อมูลจากทุกเครื่องในเครือข่าย (LAN)
UDP_PORT = 12345            # พอร์ตที่เปิดรอรับข้อมูล

# ✅ สร้าง UDP Socket
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

# ✅ ตั้งค่าให้พอร์ตสามารถใช้งานซ้ำได้ (กรณีรีสตาร์ทเร็ว ๆ)
sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

# ✅ ผูก IP และ Port เข้ากับ Server
sock.bind((UDP_IP, UDP_PORT))

# ✅ ตัวแปรเก็บที่อยู่ของ Unity และ Python Client
unity_address = None
python_client_address = None

print(f"✅ UDP Server Started at {UDP_IP}:{UDP_PORT}")

# ✅ วนลูปรอรับข้อมูลจาก client
while True:
    try:
        # ✅ รับข้อมูล (สูงสุด 4096 ไบต์)
        data, addr = sock.recvfrom(4096)
        message = data.decode()
        print(f"📩 Received from {addr}: {message}")

        # ✅ จดจำว่าใครคือ Unity / Python
        if "Unity" in message:
            unity_address = addr
            print(f"✅ Unity Registered at {addr}")

        elif "Python Client" in message:
            python_client_address = addr
            print(f"✅ Python Client Registered at {addr}")

        # ✅ ถ้า Unity ส่งมา → ส่งต่อไป Python
        if addr == unity_address and python_client_address is not None:
            sock.sendto(message.encode(), python_client_address)
            print(f"➡ Forwarded to Python Client: {message}")

        # ✅ ถ้า Python ส่งมา → ส่งต่อไป Unity
        elif addr == python_client_address and unity_address is not None:
            sock.sendto(message.encode(), unity_address)
            print(f"➡ Forwarded to Unity: {message}")

    except Exception as e:
        print(f"❌ Server Error: {e}")
