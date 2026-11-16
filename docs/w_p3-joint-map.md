# W-P3 关节地图

## 1. 当前 V1 范围

V1 实现 `reset`、`raise_right_arm` 和 `wave_right_hand`，因此当前动作配置使用 W-P3 右臂的 7 个关节。

关节名称与限位以 W-P3 的 URDF/Xacro 为准，不直接采用 README 中其他型号的关节名。

## 2. 右臂关节与限位

单位：rad（弧度）

| 关节名 | lower | upper | zero |
|---|---:|---:|---:|
| `right_shoulder_pitch_joint` | -2.97 | 2.97 | 0.0 |
| `right_shoulder_roll_joint` | -3.14 | 0.43 | 0.0 |
| `right_shoulder_yaw_joint` | -2.97 | 2.97 | 0.0 |
| `right_elbow_pitch_joint` | -0.87 | 3.14 | 0.0 |
| `right_elbow_roll_joint` | -2.97 | 2.97 | 0.0 |
| `right_wirst_pitch_joint` | -1.57 | 1.57 | 0.0 |
| `right_wirst_yaw_joint` | -1.57 | 1.57 | 0.0 |

## 3. 命名陷阱

W-P3 上游文件将 `wrist` 拼写为 `wirst`。

项目代码和配置必须沿用以下实际关节名：

- `right_wirst_pitch_joint`
- `right_wirst_yaw_joint`

如果自行改成英文正确拼写 `wrist`，控制器会找不到对应关节。

## 4. 动作角度规则

动作文件保存相对零位偏移，不把绝对目标角度直接散落在 Python 代码中。

目标角度的计算方式：

`目标角度 = zero + 动作偏移`

发送动作前，Validator 必须确认：

`lower <= 目标角度 <= upper`

超出关节限位时拒绝动作，并输出具体原因。
