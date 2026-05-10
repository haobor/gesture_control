---
name: 手势控制灵巧手 - 设计文档
description: 基于 MediaPipe Hands 和 BrainCo Stark SDK 的连续手指跟踪系统
type: project
---

# 手势控制 BrainCo Revo2 灵巧手 - 设计文档

## 概述

通过普通 USB 摄像头采集人手图像，使用 MediaPipe Hands 提取 21 个 3D 手部关键点，计算手指关节弯曲角度，线性映射到 BrainCo Revo2 灵巧手的 6 个电机位置 (0~1000)，实现人手到灵巧手的 1:1 连续跟随控制。

## 架构

```
┌─────────────────────────────────────────────────────┐
│                    Main Process                      │
│                                                      │
│  ┌───────────────────────────────────────────────┐  │
│  │           Vision Thread (主线程)               │  │
│  │                                               │  │
│  │  Camera → OpenCV → MediaPipe → 21 keypoints   │  │
│  │                    ↓                          │  │
│  │         计算手指关节角度 (度)                   │  │
│  │                    ↓                          │  │
│  │         写入 thread-safe Queue                 │  │
│  │                    ↓                          │  │
│  │         OpenCV 实时显示 (手骨架叠加)            │  │
│  └───────────────────────────────────────────────┘  │
│                        │                            │
│                    Queue (thread-safe)               │
│                        │                            │
│  ┌───────────────────────────────────────────────┐  │
│  │          Control Thread (工作线程)              │  │
│  │                                               │  │
│  │  读 Queue → 角度 → ctypes → Stark SDK → 灵巧手 │  │
│  │                                               │  │
│  └───────────────────────────────────────────────┘  │
│                                                      │
└─────────────────────────────────────────────────────┘
```

## 模块划分

### 1. `src/hand_tracker.py` - 视觉检测

- OpenCV 读取摄像头帧
- MediaPipe Hands 检测 21 个关键点
- 提供 `get_landmarks()` 接口返回最新一帧的关键点数据
- 返回 `(frame, landmarks)` 供主循环显示

### 2. `src/finger_mapper.py` - 角度映射

- 接收 MediaPipe 21 个关键点坐标
- 用余弦定理计算 6 个手指的关节弯曲角度
- 线性映射到 SDK 的 0~1000 归一化位置
- 支持低通滤波减少抖动

### 3. `src/hand_driver.py` - 灵巧手驱动

- 通过 ctypes 加载 `libbc_stark_sdk.so`
- 封装 Stark SDK 的 C 接口为 Python 类
- 提供 `set_finger_positions(positions)` 发送 6 指位置

### 4. `main.py` - 入口

- 双线程：主线程视觉 + 工作线程控制
- Queue 桥接两个线程
- OpenCV 窗口实时显示
- 配置文件加载

## 数据流

```
摄像头帧 → MediaPipe → 21 landmarks (x,y,z)
                           ↓
                    finger_mapper.py (余弦定理)
                           ↓
              6 个手指角度 (度, 人手测量值)
                           ↓
              线性映射到 0~1000 (SDK 归一化位置)
                           ↓
              hand_driver.py (ctypes → Stark SDK)
                           ↓
                    BrainCo Revo2 灵巧手
```

## 映射关系

| SDK 索引 | 手指 | 物理范围 | MediaPipe 计算方式 |
|---------|------|---------|-------------------|
| 1 (thumb) | 拇指屈伸 | 0°~59° | landmark 1→2→3 夹角 |
| 2 (thumb_aux) | 拇指外展 | 0°~90° | landmark 5 到 landmark 1 的距离比例 |
| 3 (index) | 食指屈伸 | 0°~81° | landmark 5→6→7 夹角 |
| 4 (middle) | 中指屈伸 | 0°~81° | landmark 9→10→11 夹角 |
| 5 (ring) | 无名指屈伸 | 0°~81° | landmark 13→14→15 夹角 |
| 6 (pinky) | 小指屈伸 | 0°~81° | landmark 17→18→19 夹角 |

映射公式：

```
sdk_position = (media_angle - media_min) / (media_max - media_min) * sdk_max
sdk_position = clamp(sdk_position, 0, 1000)
```

其中 `media_min/max` 是人手在摄像头下的标定角度（需实际测量），`sdk_max` 是灵巧手物理范围（59/90/81）。

## 目录结构

```
gesture_control/
├── README.md
├── requirements.txt
├── config/
│   └── hand_config.yaml
├── src/
│   ├── __init__.py
│   ├── hand_tracker.py
│   ├── finger_mapper.py
│   └── hand_driver.py
├── main.py
└── tests/
    └── test_finger_mapper.py
```

## 错误处理

- 摄像头无法打开：提示并退出
- MediaPipe 未检测到手：不发送控制指令，灵巧手保持上一次位置
- SDK 连接失败：打印错误，不启动控制线程
- 控制线程异常：通过 Queue 的错误标志通知主线程

## 依赖

- `opencv-python` - 摄像头采集 + 可视化
- `mediapipe` - 手部关键点检测
- `pyyaml` - 配置文件解析
- `numpy` - 角度计算
- BrainCo Stark SDK (`libbc_stark_sdk.so`)
