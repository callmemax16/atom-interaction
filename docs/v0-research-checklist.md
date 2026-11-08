# Atom 项目 V0 调研清单

## 1. V0目标

V0阶段暂不编写中文交互功能，先完成仓库和仿真控制链调查：

- 确认目标机器人型号；
- 找到模型、控制器和启动文件；
- 确认上层程序应该使用的控制接口；
- 区分Gazebo仿真代码和真机代码；
- 找到可复用的官方示例；
- 记录关节命名和接口陷阱；
- 构建并运行最小仿真链。

---

## 2. 环境基线

- 虚拟机：VMware Workstation
- Ubuntu：22.04.5 LTS
- ROS 2：Humble
- 内存：8 GB
- CPU：4核
- 虚拟硬盘：80 GB
- 根分区可用空间：约60 GB
- VMware 3D加速：已开启
- 图形内存：2 GB
- RViz2：已测试，可以流畅运行

ROS 2工作区：

```text
~/atom_ros2_ws
```

上游仓库：

```text
~/atom_ros2_ws/src/dobot_atom_ros2
```

本次调研对应的上游 commit：

```text
695c8da4bca8da43b4e2171480f3e63cc9239c0e
```

如果以后更新上游仓库，需要重新检查本清单中的接口是否发生变化。

---

## 3. 当前目标机器人

当前选择：

```text
Atom W-P3
```

关键模型文件：

```text
atom_urdf/urdf/atom_w_p3/atom_w_p3.urdf
atom_urdf/urdf/atom_w_p3/atom_w_p3.xacro
atom_gazebo/urdf/atom_gazebo_control.xacro
```

文件分工：

- `atom_w_p3.urdf/xacro`：机器人外形、连杆、关节和关节限位；
- `atom_gazebo_control.xacro`：把关节接入 `ros2_control` 和Gazebo。

---

## 4. W-P3关节清单

W-P3共发现：

```text
22个可运动关节
1个固定IMU关节
```

### 4.1 车轮：2个

```text
left_wheel_joint
right_wheel_joint
```

控制方式：

```text
velocity
```

### 4.2 身体：4个

```text
calf_pitch_joint
thigh_pitch_joint
waist_pitch_joint
torso_yaw_joint
```

### 4.3 头部：2个

```text
head_yaw_joint
head_pitch_joint
```

### 4.4 左臂：7个

```text
left_shoulder_pitch_joint
left_shoulder_roll_joint
left_shoulder_yaw_joint
left_elbow_pitch_joint
left_elbow_roll_joint
left_wirst_pitch_joint
left_wirst_yaw_joint
```

### 4.5 右臂：7个

```text
right_shoulder_pitch_joint
right_shoulder_roll_joint
right_shoulder_yaw_joint
right_elbow_pitch_joint
right_elbow_roll_joint
right_wirst_pitch_joint
right_wirst_yaw_joint
```

### 4.6 固定关节

```text
imu_joint
```

---

## 5. 关节命名陷阱

W-P3仓库将英文 `wrist` 错写成了：

```text
wirst
```

W-P3实际使用：

```text
left_wirst_pitch_joint
left_wirst_yaw_joint
right_wirst_pitch_joint
right_wirst_yaw_joint
```

P2参考代码使用正确拼写：

```text
left_wrist_pitch_joint
left_wrist_yaw_joint
right_wrist_pitch_joint
right_wrist_yaw_joint
```

程序会把 `wrist` 和 `wirst` 当成完全不同的关节名。

结论：

> W-P3执行代码必须沿用仓库中的 `wirst`，不能直接复制P2关节名。

当前不修改上游拼写，避免同时修改URDF、控制器配置和相关代码。

---

## 6. 控制器配置

配置文件：

```text
atom_gazebo/config/atom_w_p3_controllers.yaml
```

定义了：

```text
joint_state_broadcaster
atom_w_p3_joint_trajectory_controller
body_controller
head_controller
left_arm_controller
right_arm_controller
left_wheel_controller
right_wheel_controller
```

控制循环频率：

```text
100 Hz
```

### 6.1 全身轨迹控制器

```text
atom_w_p3_joint_trajectory_controller
```

管理20个位置关节：

- 身体4个；
- 头部2个；
- 左臂7个；
- 右臂7个。

不包含车轮。

关键配置：

```text
命令接口：position
状态接口：position、velocity
Action监控频率：20 Hz
允许只发送部分关节目标：是
```

推测的Action地址：

```text
/atom_w_p3_joint_trajectory_controller/follow_joint_trajectory
```

需要运行后确认。

### 6.2 独立手臂控制器

```text
left_arm_controller
right_arm_controller
```

每个控制对应手臂的7个关节。

推测的Action地址：

```text
/left_arm_controller/follow_joint_trajectory
/right_arm_controller/follow_joint_trajectory
```

### 6.3 车轮控制器

```text
left_wheel_controller
right_wheel_controller
```

类型：

```text
velocity_controllers/JointGroupVelocityController
```

### 6.4 状态广播器

```text
joint_state_broadcaster
```

负责发布：

```text
/joint_states
```

执行层以后应该读取 `/joint_states`，从机器人当前姿态开始生成动作，而不是假设每次都从零位开始。

---

## 7. 启动文件

位置：

```text
atom_gazebo/launch/
```

包含：

```text
atom_gazebo.launch.py
atom_arms_only.launch.py
```

### 7.1 完整模式

```text
atom_gazebo.launch.py
```

默认启动：

- Gazebo；
- W-P3模型；
- `robot_state_publisher`；
- `controller_manager`；
- `joint_state_broadcaster`；
- 全身轨迹控制器。

完整模式没有默认激活独立左右臂控制器。

### 7.2 双臂模式

```text
atom_arms_only.launch.py
```

默认启动：

- Gazebo；
- 机器人模型；
- `robot_state_publisher`；
- `controller_manager`；
- `joint_state_broadcaster`；
- `left_arm_controller`；
- `right_arm_controller`。

V1首先开发复位、举手和挥手动作，因此优先使用双臂模式。

---

## 8. Gazebo控制链

已确认的控制链：

```text
结构化动作请求
→ 动作库生成关节轨迹
→ FollowJointTrajectory Action
→ JointTrajectoryController
→ position command interface
→ gazebo_ros2_control
→ Gazebo虚拟关节
→ position/velocity状态
→ joint_state_broadcaster
→ /joint_states
```

仿真硬件系统：

```text
AtomWP3HardwareInterface
```

使用插件：

```text
gazebo_ros2_control/GazeboSystem
libgazebo_ros2_control.so
```

接口分配：

- 左右车轮：`velocity command interface`
- 身体、头部、左右臂：`position command interface`
- 状态：`position`、`velocity`、`effort`

---

## 9. 待验证的controller_manager问题

控制器YAML可能从两个位置加载：

1. launch文件启动 `ros2_control_node` 并传入YAML；
2. Gazebo插件也读取同一份YAML。

目前不能直接认定为错误。

首次运行后检查：

```bash
ros2 node list
ros2 control list_controllers
ros2 control list_hardware_interfaces
```

重点确认：

- 是否只有一个 `/controller_manager`；
- 控制器是否重复；
- 控制器能否进入 `active`；
- 是否出现关节命令接口冲突。

验证前不修改上游launch或Xacro。

---

## 10. IMU调查

Gazebo模型定义了：

```text
imu_sensor
```

挂载在：

```text
imu_link
```

配置：

- 始终开启；
- 更新频率100 Hz；
- 三轴角速度；
- 三轴线加速度；
- 带少量高斯噪声。

当前只能确认Gazebo中定义了虚拟IMU，尚未确认是否发布ROS 2话题。

运行后检查：

```bash
ros2 topic list -t
```

寻找：

```text
/imu
/imu/data
sensor_msgs/msg/Imu
```

---

## 11. P2手臂Action参考

参考文件：

```text
atom_p2_gazebo/scripts/control_arms.py
```

它使用标准接口：

```text
control_msgs/action/FollowJointTrajectory
trajectory_msgs/msg/JointTrajectory
trajectory_msgs/msg/JointTrajectoryPoint
```

可以参考：

- 创建Action Client；
- 等待Action Server；
- 设置关节名称；
- 创建轨迹点；
- 设置目标角度和时间；
- 发送Goal；
- 判断Goal是否接受；
- 获取执行结果。

不能直接复制：

- P2使用 `wrist`，W-P3使用 `wirst`；
- 必须重新核对W-P3关节限位；
- P2代码默认从零位生成中间点；
- P2代码没有完整的限位和参数校验；
- P2代码会阻塞等待执行完成。

---

## 12. 候选动作

P2示例提供：

```text
reset
wave_left
wave_right
alternate
demo
lower_left
lower_right
```

示例中的 `wave` 实际更接近“手臂展开再收回”，不是真正摆动手腕的挥手。

### 12.1 复位

```text
[0, 0, 0, 0, 0, 0, 0]
```

可作为初始候选姿态，但需要在W-P3仿真中观察是否自然。

### 12.2 左臂展开

```text
left_shoulder_roll_joint = 1.57 rad
left_elbow_pitch_joint   = 1.57 rad
```

W-P3限位：

```text
left_shoulder_roll_joint：-0.43 ～ 3.14
left_elbow_pitch_joint：-0.87 ～ 3.14
```

目标在限位内。

### 12.3 右臂展开

```text
right_shoulder_roll_joint = -1.57 rad
right_elbow_pitch_joint   = 1.57 rad
```

W-P3限位：

```text
right_shoulder_roll_joint：-3.14 ～ 0.43
right_elbow_pitch_joint：-0.87 ～ 3.14
```

目标在限位内。

首次运行时先使用约 `±0.5 rad` 的小角度验证方向，确认稳定后再增加到 `±1.57 rad`。

---

## 13. 真机代码边界

当前不运行：

```text
README/DDS接口.md
README/高层RPC服务接口.md
atom_control_examples/atom_rpc_bridge/
atom_dds_test.cpp
standalone_rpc_client.cpp
atom_full_body_trajectory_controller.cpp
```

真机代码出现默认连接信息：

```text
IP：192.168.8.234
端口：51234
```

当前不运行RPC/DDS测试程序，也不为真机配置特定的 `CYCLONEDDS_URI`。

厂商自定义全身轨迹程序发布：

```text
/lower/cmd
/upper/cmd
/hands/cmd
/set/fsm/id
```

它不使用标准 `FollowJointTrajectory`，不能直接控制当前Gazebo轨迹控制器。

---

## 14. 29轴与22关节差异

DDS文档描述：

```text
29个关节轴
```

W-P3 Gazebo模型实际发现：

```text
22个可运动关节
```

可能原因：

- DDS文档针对完整真机系统；
- 文档覆盖其他Atom型号；
- Gazebo W-P3模型只实现部分真机接口。

当前仿真以以下文件为准：

```text
atom_w_p3.urdf
atom_w_p3_controllers.yaml
```

不能把DDS文档的29轴数组编号直接用于W-P3仿真。

---

## 15. 项目架构决定

项目采用解析层与执行层解耦：

```text
中文输入
→ 解析层
→ 结构化动作请求
→ Validator
→ 动作库
→ W-P3执行层
→ FollowJointTrajectory
→ ros2_control
→ Gazebo机器人
```

结构化请求示例：

```json
{
  "action": "wave",
  "params": {
    "arm": "left",
    "cycles": 3
  }
}
```

### Validator需要检查

- 动作名称是否在白名单；
- 左右臂参数是否合法；
- 循环次数是否合理；
- 动作时长是否合理；
- 关节名称是否属于W-P3；
- 角度是否位于URDF限位内；
- 是否已有动作正在执行；
- Action Goal是否被服务器接受。

### 并发策略

V1采用：

```text
执行动作期间拒绝新指令
```

暂不实现排队和抢占。

### LLM边界

LLM以后只能把中文翻译成受约束的结构化请求，不能直接控制关节。

所有输出必须经过本地Validator检查。

---

## 16. 依赖状态

`atom_gazebo/package.xml` 声明：

```text
atom_urdf
gazebo_ros
ros2_control
gazebo_ros2_control
robot_state_publisher
controller_manager
xacro
joint_state_broadcaster
joint_trajectory_controller
velocity_controllers
```

当前检查只发现：

```text
robot_state_publisher
```

说明Gazebo和ROS 2 Control相关依赖尚未完整安装。

这属于环境准备问题，不是仓库代码错误。

---

## 17. 当前进度

已完成：

- 仓库结构调查；
- W-P3模型与关节调查；
- 控制器配置调查；
- 启动文件调查；
- Gazebo控制链调查；
- P2 Action示例调查；
- 真机代码边界调查；
- 候选动作和关节限位核对。

尚未完成：

- 安装缺失依赖；
- 构建工作区；
- 启动Gazebo；
- 验证Action接口；
- 验证 `/joint_states`；
- 验证IMU话题；
- 验证是否存在重复 `controller_manager`；
- 创建自己的ROS 2执行节点。

---

## 18. 下一步

下一次从以下命令开始：

```bash
rosdep --version
```

后续顺序：

```text
确认rosdep
→ 安装atom_urdf和atom_gazebo依赖
→ 构建最小仿真链
→ source工作区
→ 启动atom_arms_only.launch.py
→ 检查节点、话题、Action和控制器
→ 记录运行结果
```

当前不构建和运行真机DDS/RPC相关package。

## 19. 首次运行验证结果

### 构建与启动

- `atom_urdf` 与 `atom_gazebo` 构建成功。
- Gazebo可以显示W-P3机器人。
- VMware中画面约有50 FPS，但Real Time Factor约为0.3，物理仿真速度慢于现实时间。

### 双臂模式

启动文件：

`atom_arms_only.launch.py`

运行结果：

- `joint_state_broadcaster`：active
- `left_arm_controller`：active
- `right_arm_controller`：active
- 左右臂均提供`FollowJointTrajectory` Action。
- `/joint_states`包含22个可运动关节。
- 左肩局部Action执行成功，目标约0.5 rad，实际约0.49998 rad。
- 身体关节没有控制器保持，在重力下发生折叠。

结论：

双臂模式适合单独验证手臂接口，但不适合作为完整机器人演示入口。

### 完整模式

启动文件：

`atom_gazebo.launch.py`

运行结果：

- 机器人保持站立。
- `joint_state_broadcaster`：active
- `atom_w_p3_joint_trajectory_controller`：active
- Action接口为：
  `/atom_w_p3_joint_trajectory_controller/follow_joint_trajectory`
- Action类型为：
  `control_msgs/action/FollowJointTrajectory`

结论：

完整模式可保持身体姿态，并允许发送部分关节目标，暂定为V1主要仿真入口。

### 已知问题

1. launch额外启动的`ros2_control_node`发生崩溃并触发Ubuntu弹窗。
2. Gazebo插件内部的`controller_manager`仍能正常工作，所需控制器可以进入active。
3. VMware出现`svga_surface_destroy context mismatch`图形警告。
4. 仿真Real Time Factor约为0.3，物理仿真偏慢。
5. Xacro中定义了虚拟IMU，但运行时没有发现ROS 2 IMU话题。

当前不修改上游launch或Xacro，后续在自己的启动方案中处理重复controller_manager问题。
