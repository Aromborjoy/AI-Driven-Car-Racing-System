import socket
import cv2
import numpy as np

# ✅ ตั้งค่า IP และพอร์ต UDP
udp_ip = "192.168.1.44"  # ✅ เปลี่ยนเป็น IP ของเครื่องที่ใช้เป็น Receiver 192.168.0.106 192.168.0.110
udp_port = 5005  # ✅ พอร์ตที่ Unity ส่งข้อมูลภาพมา

# ✅ เปิด UDP Socket
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.bind((udp_ip, udp_port))

print(f"🔍 รอฟังภาพจาก UDP ที่ {udp_ip}:{udp_port}...")

while True:
    try:
        # ✅ รับข้อมูลภาพจาก UDP (รองรับแพ็กเก็ตขนาดใหญ่)
        data, addr = sock.recvfrom(65536)

        # ✅ ตรวจสอบว่าข้อมูลไม่ว่างเปล่า
        if not data:
            continue

        # ✅ แปลงข้อมูลจาก byte เป็นภาพ
        np_data = np.frombuffer(data, dtype=np.uint8)
        frame = cv2.imdecode(np_data, cv2.IMREAD_COLOR)

        # ✅ แสดงภาพ ถ้าสามารถแปลงได้สำเร็จ
        if frame is not None and frame.size > 0:
            cv2.imshow("UDP Stream", frame)

        # กด 'q' เพื่อออก
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    except Exception as e:
        print(f"❌ เกิดข้อผิดพลาด: {e}")
        break

# ✅ ปิดการเชื่อมต่อ
sock.close()
cv2.destroyAllWindows()
print("🛑 ปิด UDP Stream แล้ว!")
