# Progress Log

## Session 1 - 2026-05-09

### Started
- Brainstorming: 需求确认 (连续手指跟踪, 普通摄像头, 纯Python直连, 双线程, 需要可视化)
- Design doc written to `docs/design.md`
- Implementation plan created

### Completed
- Phase 1: 项目骨架 + requirements.txt + src/__init__.py
- Phase 2: config/hand_config.yaml (硬件/摄像头/MediaPipe/映射参数)
- Phase 3: src/finger_mapper.py (余弦定理角度映射 + 低通滤波)
- Phase 4: src/hand_tracker.py (OpenCV 采集 + MediaPipe Hands 检测)
- Phase 5: src/hand_driver.py (ctypes 封装 Stark SDK)
- Phase 6: main.py (双线程 + Queue 桥接 + OpenCV 显示)
- Phase 7: tests/test_finger_mapper.py (映射逻辑单元测试)

### All phases complete.
Next steps: `pip install -r requirements.txt` then `python main.py`
