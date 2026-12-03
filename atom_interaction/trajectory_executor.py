import json
from pathlib import Path
from time import monotonic

import rclpy
import yaml
from action_msgs.msg import GoalStatus
from ament_index_python.packages import get_package_share_directory
from control_msgs.action import FollowJointTrajectory
from rclpy.action import ActionClient
from rclpy.clock import Clock, ClockType
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import JointState
from std_msgs.msg import String
from trajectory_msgs.msg import JointTrajectoryPoint

from atom_interaction.validator import MotionValidator


ACTION_SERVER_NAME = (
    "/atom_w_p3_joint_trajectory_controller/"
    "follow_joint_trajectory"
)


class TrajectoryExecutor(Node):
    # 创建客户端、读取配置、订阅请求和状态，准备超时检查。
    def __init__(self):
        super().__init__("trajectory_executor")

        self.is_busy = False
        self.current_action_name = None
        self.current_action = None
        self.current_goal = None

        self.checking = False
        self.check_started = None
        self.latest_angles = {}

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

        self.request_subscription = self.create_subscription(
            String,
            "/atom/action_request",
            self._on_request,
            10,
        )

        # 把动作开始、完成或失败状态发给command_parser_node.py。
        self.feedback_publisher = self.create_publisher(
            String,
            "/atom/action_feedback",
            10,
        )

        self.state_subscription = self.create_subscription(
            JointState,
            "/joint_states",
            self._on_joint_state,
            qos_profile_sensor_data,
        )

        self.watchdog_clock = Clock(
            clock_type=ClockType.STEADY_TIME
        )
        self.state_timer = self.create_timer(
            0.1,
            self._check_state_timeout,
            clock=self.watchdog_clock,
        )

        self.get_logger().info(
            "执行器已启动，在 /atom/action_request 等待统一动作请求"
        )

    # 读取YAML配置，返回字典。
    def _load_yaml(self, path):
        with path.open("r", encoding="utf-8") as file:
            return yaml.safe_load(file)

    # 把中文状态文字发布到动作反馈Topic。
    def _publish_feedback(self, text):
        # 创建一条空的ROS 2 String消息。
        message = String()

        # 把需要反馈的中文文字放进data字段。
        message.data = text

        # 通过feedback_publisher发布消息。
        self.feedback_publisher.publish(message)

    # 将动作配置组装成控制器需要的Goal。
    def _build_goal(self, action):
        goal = FollowJointTrajectory.Goal()

        points_config = action["points"]
        joint_names = list(points_config[0]["joints"].keys())
        expected_joint_names = set(joint_names)
        goal.trajectory.joint_names = joint_names

        elapsed_seconds = 0.0

        for _ in range(action["repeat"]):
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
                    target = zero + point_joints[joint_name]
                    positions.append(float(target))

                elapsed_seconds += float(point_config["duration"])
                total_nanoseconds = round(
                    elapsed_seconds * 1_000_000_000
                )

                point = JointTrajectoryPoint()
                point.positions = positions
                point.time_from_start.sec = (
                    total_nanoseconds // 1_000_000_000
                )
                point.time_from_start.nanosec = (
                    total_nanoseconds % 1_000_000_000
                )

                goal.trajectory.points.append(point)

        return goal

    # 收到统一请求，解析JSON，校验通过后开始执行。
    def _on_request(self, msg):
        request_text = msg.data.strip()

        if not request_text:
            error_message = "动作请求不能为空"
            self.get_logger().error(error_message)
            self._publish_feedback(
                f"无法执行：{error_message}"
            )
            return

        try:
            request = json.loads(request_text)
        except json.JSONDecodeError as error:
            error_message = (
                f"动作请求不是有效JSON：{error.msg}"
            )
            self.get_logger().error(error_message)
            self._publish_feedback(
                f"无法执行：{error_message}"
            )
            return

        if self.is_busy:
            error_message = "当前正在执行动作或检查到位"
            self.get_logger().warning(
                f"{error_message}，拒绝新请求：{request_text}"
            )
            self._publish_feedback(
                f"无法执行：{error_message}"
            )
            return

        try:
            action = self.validator.validate(request)
            action_name = request["action"].strip()
        except ValueError as error:
            error_message = str(error)
            self.get_logger().error(error_message)
            self._publish_feedback(
                f"无法执行：{error_message}"
            )
            return

        self.is_busy = True
        self._publish_feedback(
            f"开始执行：{action_name}"
        )
        self._start_action(action_name, action)

    # 保存并发送目标，登记接受回复的处理方法。
    def _start_action(self, action_name, action):
        try:
            goal = self._build_goal(action)

            if not self.action_client.server_is_ready():
                raise ValueError("控制器尚未上线")

            self.current_action_name = action_name
            self.current_action = action
            self.current_goal = goal
            self.checking = False
            self.check_started = None
            self.latest_angles = {}

            self.get_logger().info(
                f"发送动作 {action_name}："
                f"{len(goal.trajectory.points)} 个轨迹点"
            )

            future = self.action_client.send_goal_async(goal)
            future.add_done_callback(self._on_goal_response)

        except Exception as error:
            self._finish(False, str(error))

    # 判断控制器是否接受目标，接受后等待执行结果。
    def _on_goal_response(self, future):
        try:
            goal_handle = future.result()

            if goal_handle is None or not goal_handle.accepted:
                self._finish(False, "控制器拒绝了目标")
                return

            self.get_logger().info(
                f"动作 {self.current_action_name} 已被接受，"
                "等待执行结果"
            )

            result_future = goal_handle.get_result_async()
            result_future.add_done_callback(self._on_result)

        except Exception as error:
            self._finish(False, str(error))

    # 检查控制器执行结果，成功后等待新状态确认实际角度。
    def _on_result(self, future):
        try:
            response = future.result()
            result = response.result

            if (
                response.status != GoalStatus.STATUS_SUCCEEDED
                or result.error_code
                != FollowJointTrajectory.Result.SUCCESSFUL
            ):
                self._finish(
                    False,
                    f"动作 {self.current_action_name} 执行未成功："
                    f"状态={response.status}，"
                    f"错误码={result.error_code}，"
                    f"原因={result.error_string}",
                )
                return

            self.latest_angles = {}
            self.check_started = monotonic()
            self.checking = True

            self.get_logger().info(
                f"控制器报告动作 {self.current_action_name} 成功，"
                "等待新关节状态确认到位"
            )

        except Exception as error:
            self._finish(False, str(error))

    # 等待检查时，读取本条状态并检查实际角度。
    def _on_joint_state(self, msg):
        if not self.checking:
            return

        if monotonic() - self.check_started > 1.0:
            self._finish(
                False,
                "动作结束后1秒未收到新关节状态，无法确认到位",
            )
            return

        try:
            self.latest_angles = dict(zip(msg.name, msg.position))
            error_message = self._check_reached(self.current_goal)
            self.checking = False

            if error_message is not None:
                self._finish(False, error_message)
                return

            self._after_reached()

        except Exception as error:
            self._finish(False, str(error))

    # 逐个比较目标关节的实际角度和最终目标角度。
    def _check_reached(self, goal):
        joint_names = goal.trajectory.joint_names
        targets = goal.trajectory.points[-1].positions

        for joint_name, target in zip(joint_names, targets):
            if joint_name not in self.latest_angles:
                return f"缺少关节状态：{joint_name}"

            actual = self.latest_angles[joint_name]
            error = abs(actual - target)

            if not error <= 0.05:
                return (
                    f"关节 {joint_name} 未到位，"
                    f"实际={actual:.4f}，目标={target:.4f}，"
                    f"误差={error:.4f} rad"
                )

        return None

    # 确认到位后，继续自动复位或结束本次任务。
    def _after_reached(self):
        try:
            self.get_logger().info(
                f"动作 {self.current_action_name} 实际角度检查通过"
            )

            if (
                self.current_action["reset_after"]
                and self.current_action_name != "reset"
            ):
                reset_action = self.validator.validate("reset")
                self.get_logger().info(
                    "开始自动复位，复位及检查期间继续保持忙碌"
                )
                self._start_action("reset", reset_action)
                return

            self._finish(
                True,
                "动作及所需复位均已到位，恢复空闲",
            )

        except Exception as error:
            self._finish(False, str(error))

    # 等不到新状态时报告超时。
    def _check_state_timeout(self):
        if not self.checking:
            return

        if monotonic() - self.check_started > 1.0:
            self._finish(
                False,
                "动作结束后1秒未收到新关节状态，无法确认到位",
            )

    # 输出最终结果、发布反馈并恢复空闲。
    def _finish(self, success, message):
        if success:
            self.get_logger().info(message)
            self._publish_feedback("执行完成")
        else:
            self.get_logger().error(message)
            self._publish_feedback(
                f"无法执行：{message}"
            )

        self.checking = False
        self.check_started = None
        self.is_busy = False
        self.current_action_name = None
        self.current_action = None
        self.current_goal = None
        self.latest_angles = {}


# 启动常驻节点，退出时清理资源。
def main(args=None):
    rclpy.init(args=args)
    executor = None

    try:
        executor = TrajectoryExecutor()
        rclpy.spin(executor)

    except KeyboardInterrupt:
        pass

    except Exception as error:
        if executor is not None:
            executor.get_logger().error(str(error))
        else:
            print(f"启动执行器失败：{error}")
        return 1

    finally:
        if executor is not None:
            executor.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
