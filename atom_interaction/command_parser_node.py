import json
from threading import Thread

import rclpy
from rclpy.node import Node
from std_msgs.msg import String

from atom_interaction.command_parser import parse_command
from atom_interaction.llm_command_parser import parse_llm_command


class CommandParserNode(Node):

    def __init__(self):
        super().__init__("command_parser_node")

        self.declare_parameter("parser_mode", "fixed")
        self.parser_mode = self.get_parameter(
            "parser_mode"
        ).value

        if self.parser_mode not in ("fixed", "llm"):
            raise ValueError(
                "parser_mode必须是fixed或llm"
            )

        self.request_publisher = self.create_publisher(
            String,
            "/atom/action_request",
            10,
        )

        self.feedback_subscription = self.create_subscription(
            String,
            "/atom/action_feedback",
            self._on_feedback,
            10,
        )

        self.input_thread = Thread(
            target=self._input_loop,
            daemon=True,
        )
        self.input_thread.start()

        self.get_logger().info(
            f"中文指令节点已启动，解析模式：{self.parser_mode}"
        )

    def _input_loop(self):
        while rclpy.ok():
            try:
                text = input("请输入中文指令> ")
            except EOFError:
                return

            self.get_logger().info(
                f"收到指令：{text}"
            )

            try:
                if self.parser_mode == "llm":
                    request = parse_llm_command(text)
                else:
                    request = parse_command(text)
            except ValueError as error:
                self.get_logger().error(
                    f"无法执行：{error}"
                )
                continue

            message = String()
            message.data = json.dumps(
                request,
                ensure_ascii=False,
            )
            self.request_publisher.publish(message)

    def _on_feedback(self, msg):
        if msg.data.startswith("无法执行"):
            self.get_logger().error(msg.data)
        else:
            self.get_logger().info(msg.data)


def main(args=None):
    rclpy.init(args=args)
    node = CommandParserNode()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
