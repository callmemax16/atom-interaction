import json

import rclpy
from rclpy.node import Node
from std_msgs.msg import String

from atom_interaction.command_parser import parse_command
from atom_interaction.llm_command_parser import (
    DEFAULT_MODEL,
    OLLAMA_URL,
    parse_llm_command,
)


class CommandParserNode(Node):

    def __init__(self):
        super().__init__("command_parser_node")

        self.declare_parameter("parser_mode", "llm")
        self.declare_parameter("ollama_url", OLLAMA_URL)
        self.declare_parameter("llm_model", DEFAULT_MODEL)
        self.declare_parameter("llm_timeout", 180)

        self.parser_mode = self.get_parameter(
            "parser_mode"
        ).value
        self.ollama_url = self.get_parameter(
            "ollama_url"
        ).value
        self.llm_model = self.get_parameter(
            "llm_model"
        ).value
        self.llm_timeout = self.get_parameter(
            "llm_timeout"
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

        self.feedback_publisher = self.create_publisher(
            String,
            "/atom/action_feedback",
            10,
        )

        self.text_subscription = self.create_subscription(
            String,
            "/atom/text_command",
            self._on_text_command,
            10,
        )

        self.get_logger().info(
            f"中文解析节点已启动，解析模式：{self.parser_mode}"
        )

    def _on_text_command(self, msg):
        text = msg.data

        self.get_logger().info(
            f"收到中文指令：{text}"
        )

        try:
            if self.parser_mode == "llm":
                request = parse_llm_command(
                    text,
                    model=self.llm_model,
                    timeout=self.llm_timeout,
                    ollama_url=self.ollama_url,
                )
            else:
                request = parse_command(text)
        except ValueError as error:
            feedback = String()
            feedback.data = f"无法执行：{error}"
            self.feedback_publisher.publish(feedback)
            self.get_logger().error(feedback.data)
            return

        message = String()
        message.data = json.dumps(
            request,
            ensure_ascii=False,
        )
        self.request_publisher.publish(message)

        self.get_logger().info(
            f"解析完成：{request['action']}"
        )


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
