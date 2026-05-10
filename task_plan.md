# 实施计划: 手势控制 BrainCo Revo2 灵巧手

## Goal
在 `/home/brainco/project/gesture_control/` 下创建完整的手势识别控制系统，实现摄像头 → MediaPipe → 角度映射 → Stark SDK → 灵巧手的连续手指跟踪。

## Design Doc
`gesture_control/docs/design.md`

## Progress
- [x] Phase 1: 项目骨架 + 依赖配置 — requirements.txt, src/__init__.py
- [x] Phase 2: 配置文件 (hand_config.yaml) — 硬件/摄像头/MediaPipe/映射参数
- [x] Phase 3: finger_mapper.py (角度映射) — 余弦定理 + 低通滤波
- [x] Phase 4: hand_tracker.py (MediaPipe 视觉检测) — OpenCV + MediaPipe
- [x] Phase 5: hand_driver.py (Stark SDK ctypes 封装) — modbus_open/set_finger_positions/get_motor_status
- [x] Phase 6: main.py (双线程入口) — Queue 桥接 + OpenCV 显示
- [x] Phase 7: 单元测试 — test_finger_mapper.py

## Errors Encountered
| Error | Attempt | Resolution |
|-------|---------|------------|
