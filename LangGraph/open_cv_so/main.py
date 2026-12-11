import cv2
import numpy as np
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
from collections import deque
import math
import time
import os  # 👈 导入 os 模块用于处理路径

# ================== 工具函数 ==================
def angle(a, b, c):
    ba = np.array(a) - np.array(b)
    bc = np.array(c) - np.array(b)
    cosang = np.dot(ba, bc)
    sinang = abs(ba[0] * bc[1] - ba[1] * bc[0]) 
    return np.degrees(np.arctan2(sinang, cosang))

def dist(a, b):
    return np.linalg.norm(np.array(a) - np.array(b))
# =============================================

# ================== 手指状态机（核心） ==================
class FingerFSM:
    """
    单根手指的伸 / 收状态机（带滞回）
    """
    def __init__(self, open_ang, close_ang, dist_margin):
        self.state = False  # False=收, True=伸
        self.open_ang = open_ang
        self.close_ang = close_ang
        self.dist_margin = dist_margin

    def update(self, ang, d_tip, d_mid):
        # 收 -> 伸（条件严格）
        if not self.state:
            if ang > self.open_ang and d_tip > d_mid + self.dist_margin:
                self.state = True
        # 伸 -> 收（条件宽松）
        else:
            if ang < self.close_ang or d_tip < d_mid + self.dist_margin * 0.5:
                self.state = False
        return self.state
# ========================================================

def main():
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        raise RuntimeError("无法打开摄像头")

    # ---------- 修复路径：动态获取模型文件的绝对路径 ----------
    # 获取当前 main.py 所在的绝对目录
    current_dir = os.path.dirname(os.path.abspath(__file__))
    # 拼接出模型文件的绝对路径
    model_path = os.path.join(current_dir, 'hand_landmarker.task')
    
    if not os.path.exists(model_path):
        raise FileNotFoundError(f"未找到模型文件，请确保 hand_landmarker.task 与 main.py 在同一目录下。\n寻找路径: {model_path}")

    # ---------- Tasks API 核心初始化 ----------
    # 1. 配置基础选项，使用我们计算好的绝对路径
    base_options = python.BaseOptions(model_asset_path=model_path)
    
    # 2. 配置 HandLandmarker 选项，使用 VIDEO 模式处理视频流
    options = vision.HandLandmarkerOptions(
        base_options=base_options,
        running_mode=vision.RunningMode.VIDEO,
        num_hands=1,
        min_hand_detection_confidence=0.6,
        min_hand_presence_confidence=0.6,
        min_tracking_confidence=0.6,
    )
    
    # 3. 创建检测器
    landmarker = vision.HandLandmarker.create_from_options(options)

    # 五根手指的状态机（经验参数）
    fsm = [
        FingerFSM(155, 140, 8),   # 拇指
        FingerFSM(160, 145, 12),  # 食指
        FingerFSM(160, 145, 12),  # 中指
        FingerFSM(158, 142, 11),  # 无名指
        FingerFSM(155, 140, 10),  # 小指
    ]

    fps_hist = deque(maxlen=15)
    t_prev = cv2.getTickCount()
    start_time = time.time() # 用于生成单调递增的时间戳

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                break

            frame = cv2.flip(frame, 1)
            h, w = frame.shape[:2]

            # OpenCV 默认是 BGR，MediaPipe 需要 RGB
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # 将 NumPy 数组包装为 mp.Image 对象
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)

            # 计算视频流时间戳（毫秒），必须是单调递增的
            timestamp_ms = int((time.time() - start_time) * 1000)
            
            # 使用 detect_for_video 进行检测
            result = landmarker.detect_for_video(mp_image, timestamp_ms)

            fingers = [0, 0, 0, 0, 0]

            # 解析结果：关键点位于 result.hand_landmarks 中
            if result.hand_landmarks:
                hand_landmarks = result.hand_landmarks[0] # 第一个手的关键点列表

                # ---------- 画骨架（新版 API） ----------
                mp_drawing = mp.tasks.vision.drawing_utils
                mp_hands_connections = mp.tasks.vision.HandLandmarksConnections
                mp_drawing.draw_landmarks(
                    frame,
                    hand_landmarks,
                    mp_hands_connections.HAND_CONNECTIONS,
                )

                # 将归一化坐标转换为像素坐标
                pts = [(int(p.x * w), int(p.y * h)) for p in hand_landmarks]
                wrist = pts[0]

                # ---------- 拇指 ----------
                fingers[0] = fsm[0].update(
                    angle(pts[2], pts[3], pts[4]),
                    dist(pts[4], wrist),
                    dist(pts[3], wrist)
                )

                # ---------- 其余四指 ----------
                idx = [(5, 6, 8), (9, 10, 12), (13, 14, 16), (17, 18, 20)]
                for i, (mcp, pip, tip) in enumerate(idx, start=1):
                    fingers[i] = fsm[i].update(
                        angle(pts[mcp], pts[pip], pts[tip]),
                        dist(pts[tip], wrist),
                        dist(pts[pip], wrist)
                    )

            # ---------- FPS ----------
            t_now = cv2.getTickCount()
            fps = cv2.getTickFrequency() / (t_now - t_prev)
            t_prev = t_now
            fps_hist.append(fps)
            fps_avg = sum(fps_hist) / len(fps_hist)

            # ---------- HUD ----------
            cv2.putText(frame, f"FPS: {fps_avg:.1f}", (20, 40),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 255), 2)
            cv2.putText(frame, f"Fingers: {sum(fingers)}", (20, 85),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.3, (0, 255, 255), 3)

            cv2.imshow("HandPro - Tasks API", frame)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    finally:
        # 确保安全关闭资源
        landmarker.close()
        cap.release()
        cv2.destroyAllWindows()

if __name__ == "__main__":
    main()