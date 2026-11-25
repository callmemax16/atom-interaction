# V1 仿真验收记录

## 环境

- Ubuntu 22.04、ROS 2 Humble、Gazebo Classic
- VMware 虚拟机
- 机器人：Atom W-P3
- 使用完整模式 atom_gazebo.launch.py
- 上游 commit：695c8da4bca8da43b4e2171480f3e63cc9239c0e

## 执行链

动作 YAML
→ Validator 检查
→ 执行器构造 FollowJointTrajectory Goal
→ 全身控制器接收并执行
→ 返回结果
→ 按配置自动复位

## 已通过的运行验证

| 项目 | 结果 |
|---|---|
| 全身控制器处于 active | 通过 |
| Goal 被 Server 接受并返回成功结果 | 通过 |
| reset 执行并重复运行 | 通过 |
| raise_right_arm 抬起右前臂 | 通过 |
| 举手后自动 reset | 通过 |
| wave_right_hand 手腕摆动三轮 | 通过 |
| 挥手后自动 reset | 通过 |
| 相同挥手动作再次执行 | 通过 |
| 动作过程中机器人保持站立 | 通过 |

reset 将右臂7个关节送回配置零位，不表示自然下垂姿态。

举手最终使用：
- right_shoulder_roll_joint：0.0 rad
- right_elbow_pitch_joint：-0.6 rad

挥手保持上述姿态，right_wirst_yaw_joint 在 ±0.3 rad 之间摆动。
一次记录的反馈范围约为 -0.299～+0.282 rad，确认实际经过正负两个方向。

## 已通过的 Validator 测试

- 合法动作放行。
- 未知动作拒绝。
- 传入 busy 状态时拒绝。
- wrist/wirst 拼写错误拒绝。
- 越界目标角度拒绝。
- 非正 duration 拒绝。
- 非法 repeat 拒绝。

上述为校验逻辑测试。当前一次命令创建一个独立执行器，
busy 状态不能协调多个独立进程，全局并发拒绝尚未实现。

## 证据状态

- 演示视频：[v1-demo.webm](evidence/v1-demo.webm)
- 执行日志：[v1-demo.log](evidence/v1-demo.log)
- 视频展示举右手、自动复位、挥手三轮和最终自动复位。
- Gazebo现场动作正常，录屏回放存在轻微卡顿，不影响观察动作。

## 已知限制

- 未验证真机。
- 未实现碰撞检测。
- 未验证全新机器按 README 安装。
- 虚拟机运行较慢，仿真时间与实际等待时间不同。
