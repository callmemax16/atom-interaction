# Atom Interaction

基于 ROS 2 Humble 和 Gazebo Classic 的 Dobot Atom W-P3 动作执行程序。

V1 支持右臂复位、抬起右前臂和挥手。动作由 YAML 配置，通过 Validator 检查后，经 FollowJointTrajectory Action 发送给官方全身控制器。

## 环境与上游

- Ubuntu 22.04
- ROS 2 Humble
- Gazebo Classic
- Python 3.10
- 在 VMware 虚拟机内验证

官方仓库：https://github.com/Dobot-Arm/dobot_atom_ros2

本项目调研和运行所用上游 commit：

`695c8da4bca8da43b4e2171480f3e63cc9239c0e`

仅验证 Gazebo 仿真，未验证真机。

## 安装

以下以 `~/atom_ros2_ws` 为工作空间：

```bash
source /opt/ros/humble/setup.bash
mkdir -p ~/atom_ros2_ws/src
cd ~/atom_ros2_ws/src

git clone https://github.com/Dobot-Arm/dobot_atom_ros2.git
git -C dobot_atom_ros2 checkout 695c8da4bca8da43b4e2171480f3e63cc9239c0e

git clone https://github.com/callmemax16/atom-interaction.git atom_interaction

cd ~/atom_ros2_ws
rosdep install --from-paths \
  src/dobot_atom_ros2/atom_urdf \
  src/dobot_atom_ros2/atom_gazebo \
  src/atom_interaction \
  --ignore-src -r -y

colcon build \
  --packages-select atom_urdf atom_gazebo atom_interaction \
  --symlink-install

source install/setup.bash
```

需要事先完成 rosdep 初始化和规则更新。已有工作空间不必重复克隆仓库。

## 启动仿真

终端1：

```bash
source ~/atom_ros2_ws/install/setup.bash
ros2 launch atom_gazebo atom_gazebo.launch.py
```

终端2：

```bash
source ~/atom_ros2_ws/install/setup.bash
ros2 control list_controllers
```

确认 `atom_w_p3_joint_trajectory_controller` 为 `active`。

## 执行动作

在终端2中逐条执行，等待上一条结束：

```bash
ros2 run atom_interaction trajectory_executor reset
ros2 run atom_interaction trajectory_executor raise_right_arm
ros2 run atom_interaction trajectory_executor wave_right_hand
```

- `reset`：右臂7个关节回到配置零位。
- `raise_right_arm`：右前臂抬起，随后自动复位；大臂保持零位。
- `wave_right_hand`：抬起右前臂，手腕正负方向摆动3轮，随后自动复位。

零位不等于手臂自然下垂。每个目标角度按 `zero + 动作偏移` 计算，不会在当前位置累加。

## 文件分工

- `config/w_p3_joint_limits.yaml`：右臂关节名称、上下限和零位。
- `config/motions.yaml`：动作偏移、每段时长、重复次数和复位选项。
- `atom_interaction/validator.py`：检查动作数据。
- `atom_interaction/trajectory_executor.py`：构造Goal、发送并处理结果。
- `docs/`：调研、接口说明和验收记录。

修改安装规则或资源文件后，重新构建并 source 工作空间。

## 控制接口

Action地址：

`/atom_w_p3_joint_trajectory_controller/follow_joint_trajectory`

Action类型：

`control_msgs/action/FollowJointTrajectory`

执行流程：

动作名 → 读取配置 → Validator → 构造Goal中的关节轨迹 → 发送 → 等待接受和执行结果 → 按配置复位。

## 校验与命名

发送前检查动作名称、关节名称、角度限位、正数时长和重复次数等。

W-P3上游实际使用 `wirst`，代码必须保留：

- `right_wirst_pitch_joint`
- `right_wirst_yaw_joint`

当前校验不包含自碰撞检测、环境碰撞检测或完整速度/加速度约束。

## 已知限制

- 当前只提供命令行动作入口，中文指令属于后续V2。
- 一次运行创建一个执行器，执行结束后退出。请逐条运行命令。
- `is_busy` 仅检查同一个执行器对象的状态，不能阻止两个独立进程同时发指令；全局并发拒绝尚未实现。
- 动作配置中的 `duration` 是每段时间，执行器会累加为 `time_from_start`。
- 挥手的两个点整体重复3次，每轮均使用2秒和1秒，尚未单独区分抬臂与摆腕阶段。
- 虚拟机实时系数约0.3，3秒仿真动作可能需要约9秒实际时间。
- 官方启动过程中曾出现额外 `ros2_control_node` 崩溃；Gazebo插件内部控制器仍可正常运行。应以控制器实际状态判断。
- 当前通过原工作空间验证，尚未在全新机器上复现安装流程。

## 演示与验收记录

- [演示视频](docs/evidence/v1-demo.webm)
- [执行日志](docs/evidence/v1-demo.log)
- [V1验收记录](docs/v1-validation.md)
