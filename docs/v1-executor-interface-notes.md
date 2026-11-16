# V1 执行器接口调研

## 目标

编写 Python Action Client，把预设关节轨迹发送给 Atom 官方控制器；不重写控制器。

## Action 接口

- Server：Atom 官方关节轨迹控制器
- 地址：`/atom_w_p3_joint_trajectory_controller/follow_joint_trajectory`
- 类型：`control_msgs/action/FollowJointTrajectory`
- Client：由 `atom_interaction` 自己实现

## 轨迹数据

`FollowJointTrajectory.Goal` 内部包含 `JointTrajectory`：

- `joint_names`：参与运动的关节名称
- `points`：按时间排列的轨迹点
- `positions`：每个关节的目标角度
- `velocities`：可选的目标速度
- `time_from_start`：从动作开始到达该点的时间

`joint_names` 与每个点中的 `positions` 顺序必须对应。

## 控制器规则

- Atom 配置 `allow_partial_joints_goal: true`，允许只发送部分关节。
- Atom 配置 `constraints.goal_time: 10.0`，计划时间结束后仍可等待约 10 秒到达目标。
- 误差超出限制时，Goal 会被中止，Client 会收到失败结果。
- 需要获得接受状态和执行结果，因此 V1 使用 Action，不使用只发布不监控的 Topic 方案。

## 参考结论

- `ros2_control_demos/example_7` 使用 Topic 发布 `JointTrajectory`，只参考轨迹数据结构。
- `ros2_controllers/joint_trajectory_controller` 提供 Action 接口和控制器规则。
- Atom P2 的 `control_arms.py` 参考 Python Action Client 结构，但不能复制 P2 关节名。
- W-P3 的关节名和限位以 Atom W-P3 官方文件为准。
