import socket
import time
import threading
import json
import cv2
import numpy as np

# ตั้งค่าระบบ
CLIENT_IP = "0.0.0.0"
CLIENT_PORT = 12350
UNITY_IP = "192.168.1.44"
UNITY_PORT = 12345
IMAGE_PORT = 5005

# สร้าง socket
command_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
command_socket.bind((CLIENT_IP, CLIENT_PORT))

image_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
image_socket.bind((CLIENT_IP, IMAGE_PORT))


class AutoDriveController:
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.last_angle = 0
        self.angle_history = []
        self.miss_counter = 0

    def send_control(self, cmd, speed=0.0, degree=0, brake=False):
        payload = {
            "command": cmd,
            "speed": speed,
            "degree": degree,
            "time": 0.1,
            "brake": brake
        }
        message = json.dumps(payload)
        command_socket.sendto(message.encode(), (UNITY_IP, UNITY_PORT))
        print(f"[SEND] {message}")

    def apply_threshold(self, frame):
        blurred = cv2.GaussianBlur(frame, (5, 5), 0)

        hsv = cv2.cvtColor(blurred, cv2.COLOR_BGR2HSV)
        lower_hsv = np.array([0, 0, 160])
        upper_hsv = np.array([180, 60, 255])
        mask_hsv = cv2.inRange(hsv, lower_hsv, upper_hsv)

        gray = cv2.cvtColor(blurred, cv2.COLOR_BGR2GRAY)
        mask_adaptive = cv2.adaptiveThreshold(
            gray, 255,
            cv2.ADAPTIVE_THRESH_MEAN_C,
            cv2.THRESH_BINARY,
            15, -10
        )

        mask_combined = cv2.bitwise_or(mask_hsv, mask_adaptive)

        margin = int(self.width * 0.25)
        mask_combined[:, :margin] = 0
        mask_combined[:, -margin:] = 0

        return mask_combined

    def clean_mask(self, mask):
        kernel = np.ones((5, 5), np.uint8)
        opened = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
        closed = cv2.morphologyEx(opened, cv2.MORPH_CLOSE, kernel)
        return cv2.dilate(closed, kernel, iterations=2)

    def get_centroid(self, mask):
        moments = cv2.moments(mask)
        if moments["m00"] == 0:
            return None
        cx = int(moments["m10"] / moments["m00"])
        cy = int(moments["m01"] / moments["m00"])
        return (cx, cy)

    def decide_and_drive(self, frame):
        roi_y1 = int(self.height * 0.6)
        roi_y2 = self.height
        roi = frame[roi_y1:roi_y2, :]
        mask = self.apply_threshold(roi)
        mask = self.clean_mask(mask)

        centroid = self.get_centroid(mask)
        frame_center = self.width // 2
        visual = frame.copy()

        if centroid:
            self.miss_counter = 0
            cx, cy = centroid
            cy += roi_y1
            offset = cx - frame_center

            if offset < 0:
                angle = int(np.clip((offset / frame_center) * 85 * 1.3, -85, 0))
            else:
                angle = int(np.clip((offset / frame_center) * 85, 0, 85))

            self.angle_history.append(angle)
            if len(self.angle_history) > 5:
                self.angle_history.pop(0)
            smoothed_angle = int(np.mean(self.angle_history))
            self.last_angle = smoothed_angle

            if smoothed_angle > 5:
                self.send_control("Turn Right", speed=0.6, degree=smoothed_angle)
            elif smoothed_angle < -5:
                self.send_control("Turn Left", speed=0.6, degree=abs(smoothed_angle))
            else:
                self.send_control("Move Forward", speed=1.0, degree=0)

            cv2.circle(visual, (cx, cy), 6, (0, 255, 0), -1)
        else:
            self.miss_counter += 1
            print(f"⚠️ No centroid detected — fallback ({self.miss_counter})")
            self.fallback_drive()
            if self.miss_counter >= 3:
                self.send_control("Move Forward", speed=0.6, degree=0)
            cv2.imwrite(f"miss_{int(time.time())}.jpg", frame)

        cv2.line(visual, (frame_center, 0), (frame_center, self.height), (0, 0, 255), 2)
        vis_resized = cv2.resize(visual, (self.width // 2, self.height // 2))
        mask_resized = cv2.resize(mask, (self.width // 2, self.height // 2))

        cv2.imshow("AutoDrive View", vis_resized)
        cv2.imshow("White Line Mask", mask_resized)

    def fallback_drive(self):
        boosted_angle = min(85, abs(self.last_angle) * 1.2)
        if self.last_angle > 5:
            self.send_control("Turn Right", speed=0.5, degree=int(boosted_angle))
        elif self.last_angle < -5:
            self.send_control("Turn Left", speed=0.5, degree=int(boosted_angle))
        else:
            self.send_control("Move Forward", speed=0.6, degree=0)


def receive_image():
    controller = None
    while True:
        try:
            packet, _ = image_socket.recvfrom(65536)
            img_data = np.frombuffer(packet, dtype=np.uint8)
            frame = cv2.imdecode(img_data, cv2.IMREAD_COLOR)
            if frame is not None:
                if controller is None:
                    h, w = frame.shape[:2]
                    controller = AutoDriveController(w, h)
                controller.decide_and_drive(frame)

            if cv2.waitKey(10) & 0xFF == ord('q'):
                break
        except Exception as e:
            print(f"❌ Error receiving image: {e}")
            break


def listen_server():
    while True:
        try:
            msg, _ = command_socket.recvfrom(1024)
            print(f"[RECV] Unity: {msg.decode()}")
        except Exception as e:
            print(f"❌ Command error: {e}")
            break


# เริ่มต้น
command_socket.sendto("Python Client Connected".encode(), (UNITY_IP, UNITY_PORT))
threading.Thread(target=listen_server, daemon=True).start()
receive_image()

# ปิด
command_socket.close()
image_socket.close()
cv2.destroyAllWindows()
