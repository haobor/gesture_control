# Research Findings

## BrainCo Stark SDK (Python Package)
- Installed via: `pip install bc-stark-sdk`
- Import: `from bc_stark_sdk import main_mod as libstark`
- SDK path reference: `/home/brainco/project/stark-serialport-example/python/`
- Modbus 默认端口 `/dev/ttyUSB0`, 波特率 460800
- Revo2 默认 slave_id: left=0x7E(126), right=0x7F(127)
- 位置范围: 0~1000 (归一化)，0=完全张开, 1000=完全握拳

### Key SDK APIs
```python
# Init
client = await libstark.modbus_open(port, baudrate_enum)
await client.set_finger_unit_mode(slave_id, libstark.FingerUnitMode.Normalized)

# Control
await client.set_finger_positions_and_durations(slave_id, positions, durations)
await client.set_finger_positions_and_speeds(slave_id, positions, speeds)

# Status
status = await client.get_motor_status(slave_id)
status.positions  # [6] uint16 values

# Close
libstark.modbus_close(client)
```

## MediaPipe Hands
- 输出 21 个 3D 关键点 (x, y, z)，不是角度
- 坐标归一化到 0~1 (相对于画面)
- z 是相对手腕的深度

## 灵巧手 6-DOF 物理范围
| 手指 | 自由度 | 最小角度 | 最大角度 |
|------|--------|---------|---------|
| 大拇指 | 屈伸 | 0° | 59° |
| 大拇指Aux | 内收/外展 | 0° | 90° |
| 食指 | 屈伸 | 0° | 81° |
| 中指 | 屈伸 | 0° | 81° |
| 无名指 | 屈伸 | 0° | 81° |
| 小拇指 | 屈伸 | 0° | 81° |

## 映射算法
- 余弦定理计算关节夹角 (NumPy)
- 线性映射人手角度 → SDK 0~1000 位置
- 低通滤波减少抖动
