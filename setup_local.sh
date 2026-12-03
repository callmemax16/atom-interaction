#!/usr/bin/env bash
set -eo pipefail

PROJECT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
SOURCE_DIR="$(dirname -- "$PROJECT_DIR")"
WORKSPACE="$(dirname -- "$SOURCE_DIR")"
UPSTREAM_DIR="$SOURCE_DIR/dobot_atom_ros2"
UPSTREAM_COMMIT="695c8da4bca8da43b4e2171480f3e63cc9239c0e"

if [[ ! -f /opt/ros/humble/setup.bash ]]; then
  echo "未找到 /opt/ros/humble/setup.bash，请先安装 Ubuntu 22.04 对应的 ROS 2 Humble。"
  exit 1
fi

source /opt/ros/humble/setup.bash
set -u

for command_name in git rosdep colcon; do
  if ! command -v "$command_name" >/dev/null 2>&1; then
    echo "缺少命令：$command_name"
    exit 1
  fi
done

if ! dpkg-query -W -f='${Status}' ros-humble-rmw-cyclonedds-cpp 2>/dev/null | grep -q "install ok installed"; then
  echo "缺少 CycloneDDS：请先运行 sudo apt install ros-humble-rmw-cyclonedds-cpp"
  exit 1
fi

mkdir -p "$SOURCE_DIR"

if [[ ! -d "$PROJECT_DIR/.git" ]]; then
  echo "请把本仓库克隆到 $PROJECT_DIR 后再运行此脚本。"
  exit 1
fi

if [[ ! -d "$UPSTREAM_DIR/.git" ]]; then
  git clone https://github.com/Dobot-Arm/dobot_atom_ros2.git "$UPSTREAM_DIR"
fi

git -C "$UPSTREAM_DIR" fetch --tags origin
git -C "$UPSTREAM_DIR" checkout "$UPSTREAM_COMMIT"

rosdep install --from-paths \
  "$UPSTREAM_DIR/atom_urdf" \
  "$UPSTREAM_DIR/atom_gazebo" \
  "$PROJECT_DIR" \
  --ignore-src -r -y

cd "$WORKSPACE"
colcon build --symlink-install \
  --packages-select atom_urdf atom_gazebo atom_interaction

echo
echo "准备完成。运行前请在每个终端执行："
echo "source $UPSTREAM_DIR/setup_local.sh"
