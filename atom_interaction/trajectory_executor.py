import sys
from pathlib import Path

import rclpy
import yaml
from ament_index_python.packages import get_package_share_directory
from control_msgs.action import FollowJointTrajectory
from rclpy.action import ActionClient
from rclpy.node import Node
from trajectory_msgs.msg import JointTrajectoryPoint

from atom_interaction.validator import MotionValidator


ACTION_SERVER_NAME = (
    "/atom_w_p3_joint_trajectory_controller/"
    "follow_joint_trajectory"
)


class TrajectoryExecutor(Node):
    """Validate configured motions and send joint trajectories."""

    def __init__(self):
        super().__init__("trajectory_executor")

        self.is_busy = False

        self.action_client = ActionClient(
            self,
            FollowJointTrajectory,
            ACTION_SERVER_NAME,
        )

        package_share = Path(
            get_package_share_directory("atom_interaction")
        )

        self.joint_limits_config = self._load_yaml(
            package_share / "config" / "w_p3_joint_limits.yaml"
        )

        self.motions_config = self._load_yaml(
            package_share / "config" / "motions.yaml"
        )

        self.validator = MotionValidator(
            self.joint_limits_config,
            self.motions_config,
        )

    def _load_yaml(self, path):
        with path.open("r", encoding="utf-8") as file:
            return yaml.safe_load(file)

    def _build_goal(self, action):
        goal = FollowJointTrajectory.Goal()

        points_config = action["points"]
        repeat = action["repeat"]

        joint_names = list(points_config[0]["joints"].keys())
        expected_joint_names = set(joint_names)

        goal.trajectory.joint_names = joint_names

        elapsed_seconds = 0.0

        for _ in range(repeat):
            for point_config in points_config:
                point_joints = point_config["joints"]

                if set(point_joints.keys()) != expected_joint_names:
                    raise ValueError(
                        "同一动作中的所有 point 必须使用相同的关节"
                    )

                positions = []

                for joint_name in joint_names:
                    zero = self.joint_limits_config[
                        "joints"
                    ][joint_name]["zero"]

                    offset = point_joints[joint_name]
                    target = zero + offset
                    positions.append(float(target))

                elapsed_seconds += float(point_config["duration"])

                total_nanoseconds = round(
                    elapsed_seconds * 1_000_000_000
                )

                trajectory_point = JointTrajectoryPoint()
                trajectory_point.positions = positions
                trajectory_point.time_from_start.sec = (
                    total_nanoseconds // 1_000_000_000
                )
                trajectory_point.time_from_start.nanosec = (
                    total_nanoseconds % 1_000_000_000
                )

                goal.trajectory.points.append(trajectory_point)

        return goal

    def _send_action(self, action_name, action):
        self.get_logger().info(
            f"等待 Action Server：{ACTION_SERVER_NAME}"
        )

        server_ready = self.action_client.wait_for_server(
            timeout_sec=10.0
        )

        if not server_ready:
            self.get_logger().error(
                "Action Server 在 10 秒内没有上线"
            )
            return False

        goal = self._build_goal(action)

        self.get_logger().info(
            f"发送动作 {action_name}："
            f"{len(goal.trajectory.points)} 个轨迹点"
        )

        send_future = self.action_client.send_goal_async(goal)
        rclpy.spin_until_future_complete(self, send_future)

        goal_handle = send_future.result()

        if goal_handle is None or not goal_handle.accepted:
            self.get_logger().error(
                f"动作 {action_name} 被 Action Server 拒绝"
            )
            return False

        self.get_logger().info(
            f"动作 {action_name} 已被接受，等待执行结果"
        )

        result_future = goal_handle.get_result_async()
        rclpy.spin_until_future_complete(self, result_future)

        wrapped_result = result_future.result()

        if wrapped_result is None:
            self.get_logger().error(
                f"动作 {action_name} 没有返回执行结果"
            )
            return False

        result = wrapped_result.result

        if result.error_code != 0:
            self.get_logger().error(
                f"动作 {action_name} 执行失败；"
                f"错误码：{result.error_code}；"
                f"原因：{result.error_string}"
            )
            return False

        self.get_logger().info(
            f"动作 {action_name} 执行成功"
        )
        return True

    def execute(self, action_name):
        try:
            action = self.validator.validate(
                action_name,
                is_busy=self.is_busy,
            )
        except ValueError as error:
            self.get_logger().error(str(error))
            return False

        self.is_busy = True

        try:
            success = self._send_action(action_name, action)

            if not success:
                return False

            should_reset = action.get("reset_after", False)

            if should_reset and action_name != "reset":
                self.get_logger().info(
                    f"动作 {action_name} 完成，开始执行 reset"
                )

                reset_action = self.validator.validate(
                    "reset",
                    is_busy=False,
                )

                return self._send_action(
                    "reset",
                    reset_action,
                )

            return True

        except ValueError as error:
            self.get_logger().error(str(error))
            return False

        finally:
            self.is_busy = False


def main(args=None):
    rclpy.init(args=args)
    executor = None

    try:
        executor = TrajectoryExecutor()

        if len(sys.argv) < 2:
            executor.get_logger().error(
                "缺少动作名。可用示例："
                "ros2 run atom_interaction trajectory_executor "
                "raise_right_arm"
            )
            return 1

        action_name = sys.argv[1]
        success = executor.execute(action_name)

        return 0 if success else 1

    except (
        FileNotFoundError,
        KeyError,
        TypeError,
        yaml.YAMLError,
    ) as error:
        if executor is not None:
            executor.get_logger().error(
                f"加载配置或执行动作失败：{error}"
            )
        else:
            print(f"启动执行器失败：{error}")

        return 1

    finally:
        if executor is not None:
            executor.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    raise SystemExit(main())
