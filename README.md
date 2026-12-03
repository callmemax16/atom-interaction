# Atom V2.5 本地大模型中文交互

本项目在 Dobot Atom ROS 2 仿真项目上增加了一条安全的中文动作控制链：中文指令先由本地 Qwen 转换为受限制的 `action/params` 请求，再经过 Validator 校验，最后才交给 ROS 2 Action 控制机器人。动作完成后还会读取 `/joint_states`，确认实际关节角度到位后才反馈“执行完成”。

## 最终数据流

```text
中文输入
→ command_input.py
→ /atom/text_command
→ command_parser_node.py
→ llm_command_parser.py
→ 本地 Ollama + Qwen
→ action/params JSON
→ /atom/action_request
→ validator.py
→ trajectory_executor.py
→ FollowJointTrajectory
→ /joint_states 实际角度确认
→ /atom/action_feedback
→ 中文结果反馈
```

详细结构见 [docs/v2.5-architecture.md](docs/v2.5-architecture.md)。

## 已验证环境

- Ubuntu 22.04
- ROS 2 Humble
- Gazebo Classic
- Python 3.10
- Ollama 0.40.19
- 模型完整标签：`qwen2.5:3b`
- 4 核 CPU、8 GB 内存、2 GB Swap
- CPU 推理，无独立显卡

最低建议配置：4 核 CPU、8 GB 内存、约 15 GB 可用磁盘空间。CPU 环境第一次解析可能需要几十秒。

本仓库按 Ubuntu 22.04、ROS 2 Humble 和 Gazebo Classic 验证。Ubuntu 24.04 + ROS 2 Jazzy 或更新发行版并未验证，不能直接视为兼容。

## 上游版本

机器人模型和 Gazebo 启动逻辑来自：

- 仓库：`https://github.com/Dobot-Arm/dobot_atom_ros2`
- 固定 commit：`695c8da4bca8da43b4e2171480f3e63cc9239c0e`

本项目通过 launch 引用上游 `atom_gazebo.launch.py`，没有复制上游仿真启动代码。

## 安装

### 1. 准备 ROS 2 Humble

先按 ROS 2 官方文档在 Ubuntu 22.04 安装 ROS 2 Humble Desktop 和开发工具。确认下面文件存在：

```bash
test -f /opt/ros/humble/setup.bash && echo "ROS 2 Humble 已安装"
```

### 2. 克隆本项目

HTTPS：

```bash
mkdir -p "$HOME/atom_ros2_ws/src"
cd "$HOME/atom_ros2_ws/src"
git clone https://github.com/callmemax16/atom-interaction.git
```

已经给 GitHub 配置 SSH 公钥时，也可以使用：

```bash
mkdir -p "$HOME/atom_ros2_ws/src"
cd "$HOME/atom_ros2_ws/src"
git clone git@github.com:callmemax16/atom-interaction.git
```

### 3. 准备上游代码并构建

仓库提供的 `setup_local.sh` 会：检查基础环境、克隆并锁定上游 Atom commit、用 rosdep 安装项目声明的依赖、构建相关 ROS 2 包。它不会升级系统、ROS、Ollama 或模型。

```bash
cd "$HOME/atom_ros2_ws/src/atom-interaction"
chmod +x setup_local.sh
./setup_local.sh
```

如果脚本提示缺少 CycloneDDS，安装 ROS 2 Humble 对应软件包后再运行脚本：

```bash
sudo apt update
sudo apt install ros-humble-rmw-cyclonedds-cpp
```

上游 `setup_local.sh` 会设置 `RMW_IMPLEMENTATION=rmw_cyclonedds_cpp`，并让 CycloneDDS 使用本机回环接口 `lo`。每个运行终端都应加载它。

### 4. 安装并准备 Ollama

按照 Ollama 官方说明安装服务。本项目实际验收版本为 `0.40.19`。确认服务运行：

```bash
ollama --version
systemctl is-active ollama
```

下载本项目验收使用的完整模型标签：

```bash
ollama pull qwen2.5:3b
ollama list
```

Ollama 是独立的本地服务，不由 ROS launch 启动。默认接口为 `http://127.0.0.1:11434/api/chat`。

## 运行

终端 1，一条命令启动 Gazebo、动作执行节点和中文解析节点：

```bash
source "$HOME/atom_ros2_ws/src/dobot_atom_ros2/setup_local.sh"
ros2 launch atom_interaction v2_5.launch.py
```

终端 2，启动中文输入工具：

```bash
source "$HOME/atom_ros2_ws/src/dobot_atom_ros2/setup_local.sh"
ros2 run atom_interaction command_input
```

然后可连续输入中文指令，例如：

| 中文示例 | 结构化请求 | 结果 |
|---|---|---|
| `请恢复到初始姿态` | `reset` | 复位 |
| `把右手举起来` | `raise_right_arm` | 举右手后复位 |
| `请帮我挥两次手` | `wave_right_hand, count=2` | 挥手两轮后复位 |
| `不要挥手` | 不发布请求 | 拒绝 |
| `先举右手再挥手` | 不发布请求 | 拒绝组合指令 |
| `挥手11次` | 不发布请求或被 Validator 拒绝 | 不运动 |

CPU 推理时，输入后可能需要等待几十秒。请等终端出现解析结果，不要因为暂时没有输出就重复输入。

## 可选运行参数

默认使用 LLM 模式：

```bash
ros2 launch atom_interaction v2_5.launch.py \
  parser_mode:=llm \
  ollama_url:=http://127.0.0.1:11434/api/chat \
  llm_model:=qwen2.5:3b \
  llm_timeout:=180
```

固定词表模式不调用 Ollama，用于排障对照：

```bash
ros2 launch atom_interaction v2_5.launch.py parser_mode:=fixed
```

## 支持动作

动作数据位于 `config/motions.yaml`，关节限位位于 `config/w_p3_joint_limits.yaml`。

| action | 含义 | 支持参数 |
|---|---|---|
| `reset` | 回到初始姿态 | 无 |
| `raise_right_arm` | 举右手 | 无 |
| `wave_right_hand` | 右手挥动 | `count`，1～10 的整数 |

LLM 只负责把自然语言翻译成有限格式，不能直接发送关节目标。未知动作、未知参数、错误次数和忙碌期间的新请求都会被拒绝。

## 测试与构建检查

```bash
cd "$HOME/atom_ros2_ws/src/atom-interaction"
python3 -m compileall atom_interaction launch
python3 -m pytest -q

cd "$HOME/atom_ros2_ws"
colcon build --symlink-install --packages-select atom_interaction
source install/setup.bash
ros2 pkg executables atom_interaction
```

## 项目文件

```text
atom_interaction/
├── command_input.py          # 读取终端中文并显示反馈
├── command_parser.py         # 固定词表解析基线
├── command_parser_node.py    # ROS中文解析节点
├── llm_command_parser.py     # 调用本地Qwen并约束输出
├── trajectory_executor.py    # 发送轨迹、管理忙碌状态、检查实际角度
└── validator.py              # 最终安全校验
config/                       # 动作和关节限位
launch/v2_5.launch.py         # V2.5统一启动入口
docs/                         # 架构、验收、排障和开发记录
setup_local.sh                # 新环境准备与构建脚本
```

## 原项目与个人新增内容边界

上游提供 Atom 的 URDF、Gazebo 世界、控制器配置和 `atom_gazebo.launch.py`。本仓库个人新增部分包括中文输入、固定词表与本地 LLM 解析、结构化请求、Validator、安全执行器、实际关节角度检查、统一 launch、测试和文档。

## 验收与证据

- [V2.5 验收记录](docs/v2.5-validation.md)
- [V2.5 系统结构](docs/v2.5-architecture.md)
- [排障记录](docs/v2.5-troubleshooting.md)
- [开发日志](docs/notes/dev-log.md)
- `docs/evidence/`：运行日志与演示视频

## 已知限制

- 仅支持三种预定义动作，不支持任意动作规划。
- 一次只执行一个动作，不支持组合命令。
- 目前只在 Ubuntu 22.04、ROS 2 Humble、Gazebo Classic 上验证。
- Qwen 在 CPU 上首次加载可能较慢；4核CPU同时运行Gazebo时使用180秒超时。
- LLM 的输出仍不可信，因此所有请求必须经过 Validator。
- 本项目是仿真验证，没有在真机上测试。

## License

Apache-2.0
