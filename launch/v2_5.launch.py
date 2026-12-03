import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    IncludeLaunchDescription,
)
from launch.launch_description_sources import (
    PythonLaunchDescriptionSource,
)
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    atom_gazebo_share = get_package_share_directory(
        "atom_gazebo"
    )

    parser_mode = LaunchConfiguration("parser_mode")
    ollama_url = LaunchConfiguration("ollama_url")
    llm_model = LaunchConfiguration("llm_model")
    llm_timeout = LaunchConfiguration("llm_timeout")

    parser_mode_argument = DeclareLaunchArgument(
        "parser_mode",
        default_value="llm",
        description="解析模式：fixed或llm",
    )

    ollama_url_argument = DeclareLaunchArgument(
        "ollama_url",
        default_value="http://127.0.0.1:11434/api/chat",
        description="Ollama Chat API地址",
    )

    llm_model_argument = DeclareLaunchArgument(
        "llm_model",
        default_value="qwen2.5:3b",
        description="本地Qwen模型标签",
    )

    llm_timeout_argument = DeclareLaunchArgument(
        "llm_timeout",
        default_value="180",
        description="等待Ollama返回的最长秒数",
    )

    gazebo_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(
                atom_gazebo_share,
                "launch",
                "atom_gazebo.launch.py",
            )
        )
    )

    executor_node = Node(
        package="atom_interaction",
        executable="trajectory_executor",
        output="screen",
    )

    parser_node = Node(
        package="atom_interaction",
        executable="command_parser_node",
        output="screen",
        parameters=[
            {
                "parser_mode": parser_mode,
                "ollama_url": ollama_url,
                "llm_model": llm_model,
                "llm_timeout": ParameterValue(
                    llm_timeout,
                    value_type=int,
                ),
            }
        ],
    )

    return LaunchDescription([
        parser_mode_argument,
        ollama_url_argument,
        llm_model_argument,
        llm_timeout_argument,
        gazebo_launch,
        executor_node,
        parser_node,
    ])
