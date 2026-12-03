from threading import Thread

import rclpy
from rclpy.node import Node
from std_msgs.msg import String


class CommandInput(Node):

    def __init__(self):
        super().__init__("command_input")

        self.text_publisher = self.create_publisher(
            String,
            "/atom/text_command",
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
            "中文输入工具已启动，可以连续输入指令"
        )

    def _input_loop(self):
        while rclpy.ok():
            try:
                text = input("请输入中文指令> ")
            except EOFError:
                return

            message = String()
            message.data = text
            self.text_publisher.publish(message)

    def _on_feedback(self, msg):
        if msg.data.startswith("无法执行"):
            self.get_logger().error(msg.data)
        else:
            self.get_logger().info(msg.data)


def main(args=None):
    rclpy.init(args=args)
    node = CommandInput()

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
