# 开发过程笔记

## V2：中文解析器与架构约定

- 问题：中文输入需要转换成执行器能识别的动作请求，不能直接操作关节。
- 选择：固定词表先生成action/params字典；解析和执行分开，便于以后替换输入方式。
- 结果：command_parser.py已实现，23项测试通过；A组两个仓库完成定向阅读。
- 下次：补Validator功能测试，再按固定任务表改造常驻执行器。

## V2任务1：Validator功能测试

- 在 test/test_motion_validator.py 中补充测试，18项全部通过。
- 覆盖：合法动作、未知动作、忙碌拒绝、次数错误×4、角度超限×2、关节名错误×2、时间错误×4、限位边界×2、副本独立性，共18项。
- 理解：测试通过既可能表示合法数据被接受，也可能表示错误数据被正确拒绝。
- 后续处理“挥手N次”时，先复制动作配置并修改次数，再校验，通过后执行。
- 下一步：任务2，手写最小关节控制程序。

## V2任务2：自己写小程序读角度、动右肘

- hello_atom.py 能按名字读出右臂7个关节的角度。
- 取右肘当前角度，加0.1弧度，用2秒到达，只发一次。
- 运行结果：控制器接受目标，并返回执行成功。
- 想明白了：接受目标不等于做完，要再等一次执行结果。
`on_goal_response` 和 `on_result` 是异步逻辑的处理部分：异步就是发出请求后不一直停着等，程序还能处理其他消息，回复到了再调用对应函数；`on_goal_response` 处理控制器是否接受目标，`on_result` 处理并打印动作最终执行结果。

## V2任务3：执行器一直运行

- 问题：原来每次只做一个动作就退出，多个程序各管各的，挡不住同时发来的动作。
- 选择：改成一个一直运行的执行器，忙时拒绝新请求；等待控制器回复时仍能接收消息，自动复位结束后才恢复空闲。
- 结果：连续接动作、忙时拒绝、未知动作和控制器下线后的恢复都试过了；拒绝目标和执行失败用假回复测过，也能恢复空闲。
- 下次：任务4，读取实际关节角度，检查动作是否真的到位。本次尚未Git。

## V2任务4：检查实际角度是否到位

- 问题：原来只听控制器说成功，没有自己比较实际角度。
- 选择：控制器报告成功后，等新收到的关节状态，再比较目标角度；误差超过0.05弧度、缺关节或1秒等不到状态，都报错。
- 结果：实际抬手和自动复位分别检查通过；三种错误情况用假数据测过，都能报错并恢复空闲。
- 下次：任务5，小幅转动右肩，观察角度正负对应的运动方向。本次未Git。

## V2任务5：确认右肩方向并调整举手动作

- 问题：原来的举手主要弯右肘，大臂没有向前抬。
- 选择：先用hello_atom.py小程序试右肩正负方向，再修改 motions.yaml 中的举手动作。
- 结果：右肩正方向向后摆，负方向向前摆；试过后选定右肩-0.3、右肘-0.6弧度，姿态合适，挥手配置不变。
- 下次：任务6，处理次数参数；先改动作副本，再校验。

## 任务6：统一动作请求和次数参数

- 问题：`trajectory_executor.py` 原来只接收动作名，不能接收 `command_parser.py` 生成的 `action/params` 请求，也不能临时指定挥手次数。
- 选择：修改 `validator.py`，让它同时兼容内部使用的字符串动作名和 `action/params` 字典。收到 `count` 后，只把它写入本次动作副本的 `repeat`，不修改 `motions.yaml` 中的默认动作。修改 `trajectory_executor.py`，让它把 `/atom/action_request` 收到的 JSON 文字还原成字典，再交给 `validator.py` 检查。

- 结果：`test/test_motion_validator.py` 的29项测试全部通过。发送 `count=2` 时，`trajectory_executor.py` 生成4个轨迹点，机器人实际挥手2轮；不提供 `count` 时仍生成6个轨迹点，证明 `motions.yaml` 中默认3轮没有被修改。字符串次数、11次和未知 `speed` 参数均被拒绝，机器人没有误动。

- 下一步：任务7把 `command_parser.py` 包装成独立ROS 2节点。该节点接收中文，把中文转换成统一请求，再通过 `/atom/action_request` 发送给 `trajectory_executor.py`。

## 任务7：接通独立中文指令节点

- 问题：`command_parser.py` 只能把中文转换成字典，不能独立接收输入，也不能把请求交给 `trajectory_executor.py`，用户还看不到执行结果。

- 选择：新增 `command_parser_node.py`。它在终端读取中文，调用 `command_parser.py` 生成 `action/params` 字典，转换成 JSON 后通过 `/atom/action_request` 发给 `trajectory_executor.py`。`trajectory_executor.py` 通过 `/atom/action_feedback` 返回开始、完成或失败状态。

- 结果：输入“挥手2次”后生成4个轨迹点，实际执行2轮并自动复位；输入“举右手”也能正确执行。空指令、“跳舞”、“不要挥手”和“举右手然后挥手”均被拒绝，机器人没有误动。中文节点能够连续接收指令，并显示收到、开始、完成和无法执行四类反馈。

- 下一步：检查任务6、7的测试和文件改动，然后提交Git。

## V2.5 任务9、10：本地模型与LLM解析程序

- 问题:

固定词表只能识别提前写好的说法，不能理解“请帮我挥两次手”这类自然中文。

同时不能让模型直接控制机器人，必须限制它只生成统一的动作请求。

- 选择:

在本机安装Ollama，最终使用`qwen2.5:3b`。

模型只负责把中文翻译成`action/params`格式，不读取关节状态，也不发送Goal。

使用JSON Schema限制模型输出格式，实际动作仍由`MotionValidator`检查。

新建`atom_interaction/llm_command_parser.py`：

接收自然中文。
通过Ollama的`/api/chat`接口调用`qwen2.5:3b`。
从`message.content`读取模型生成的JSON。
将JSON转换成Python字典。
不支持、否定或组合指令使用`unsupported`拒绝。
Ollama连接失败、请求超时和返回格式错误时报告错误。

- 结果

Ollama已在CPU模式运行，断网后仍可使用，证明模型保存在本机。

`qwen2.5:1.5b`格式遵循不稳定，已改用`qwen2.5:3b`并删除旧模型。

输入“请帮我挥两次手”得到：

```python
{'action': 'wave_right_hand', 'params': {'count': 2}}
```

空指令被拒绝，提示“指令不能为空”。

“请跳舞”被拒绝，提示“不支持或不能安全执行这条指令”。

- 下一步

任务11继续检查LLM输出，确保模型生成的请求必须通过`MotionValidator`才能交给`trajectory_executor.py`执行。

## V2.5 任务11～13：LLM接入ROS 2与安全验收

### 问题

`llm_command_parser.py` 已能调用本地Qwen生成`action/params`，但还没有接入`command_parser_node.py`。

不能让Qwen直接控制机器人。Qwen生成的请求必须继续经过`validator.py`，合法后才能由`trajectory_executor.py`发送Goal。

测试中还发现：

- “不要挥手”曾被Qwen错误翻译成`reset`。
- “先举右手再挥手”曾被错误翻译成单个举手动作。
- Qwen与Gazebo同时运行时，默认4096上下文占用资源较多，曾出现30秒和60秒超时。

### 选择

任务11：

- 保留现有`MotionValidator`作为最终安全检查。
- 用Qwen真实输出验证`action/params`能直接交给Validator。
- 不把Ollama逻辑写进`validator.py`，保证Validator仍可独立测试。

任务12：

- 修改`command_parser_node.py`，增加ROS 2参数`parser_mode`。
- `fixed`模式继续调用`command_parser.py`。
- `llm`模式调用`llm_command_parser.py`。
- 两种模式都向`/atom/action_request`发布相同格式的JSON。
- 在`package.xml`中声明`python3-requests`运行依赖。

任务13：

- 在调用Qwen前，确定性拒绝包含否定词的指令。
- 一句话中出现两种动作时直接拒绝。
- JSON Schema只限制`count`必须是整数，不再限制1～10；Qwen保留原始次数，由Validator判断是否越界。
- 将Qwen上下文从4096缩小到1024，最大输出限制为64 Token。
- 默认请求超时改为90秒，适应CPU模式与Gazebo同时运行。

### 结果

真实兼容性检查：

- “请帮我挥两次手”被Qwen转换为`wave_right_hand`和`count=2`。
- Validator接收请求后得到动作副本`repeat=2`。

ROS 2通信检查：

- `fixed`和`llm`两种模式均能启动。
- LLM模式向`/atom/action_request`发布正确JSON。
- Ollama超时时，中文节点显示明确错误，未发布动作请求。

真实Gazebo闭环：

- 自然中文“请帮我挥两次手”成功执行。
- `trajectory_executor.py`生成4个轨迹点，完成两轮挥手。
- 控制器报告成功后，实际关节角度检查通过。
- 自动执行`reset`，复位角度检查通过。
- `/atom/action_feedback`最终返回“执行完成”。

安全检查：

- “不要挥手”立即拒绝，提示“否定指令不会执行”。
- “先举右手再挥手”立即拒绝，提示“一次只能执行一个动作”。
- 未向`trajectory_executor.py`发布请求，机器人没有误动。
- 未知和越界指令能够被解析层或Validator拒绝。

回归检查：

- `test_command_parser.py`和`test_motion_validator.py`共52项测试通过。
- `atom_interaction`重新构建成功。

### 下一步

任务14：编写统一launch文件，一条命令启动Gazebo、`trajectory_executor.py`和LLM模式的`command_parser_node.py`。

## V2.5 任务14：统一launch和中文输入入口

### 问题

此前启动完整系统需要按顺序打开多个终端，分别启动Gazebo、`trajectory_executor.py`和`command_parser_node.py`。

`command_parser_node.py`还直接使用`input()`读取自己的终端。被launch启动后，它不能可靠地从另一个终端接收中文输入。

Ollama地址、Qwen模型标签和超时时间也写在代码默认值中，launch无法统一传入。

### 选择

新建`launch/v2_5.launch.py`：

- 使用`IncludeLaunchDescription`复用上游`atom_gazebo.launch.py`。
- 启动`trajectory_executor`。
- 启动`command_parser_node`。
- 默认使用`llm`解析模式。
- 传入Ollama地址、`qwen2.5:3b`模型标签和90秒超时。

新建`atom_interaction/command_input.py`：

- 在终端2连续读取中文。
- 向`/atom/text_command`发布文字。
- 订阅`/atom/action_feedback`并显示解析和执行结果。

修改`atom_interaction/command_parser_node.py`：

- 不再直接使用`input()`。
- 订阅`/atom/text_command`。
- 根据`fixed`或`llm`模式解析中文。
- 解析失败时向`/atom/action_feedback`发布错误。
- 将结构化请求发布到`/atom/action_request`。

修改`atom_interaction/llm_command_parser.py`：

- 允许调用者传入Ollama地址、模型标签和超时时间。

修改`setup.py`：

- 安装`launch/*.launch.py`。
- 注册`command_input`可执行程序。

修改`package.xml`：

- 声明运行统一launch需要`atom_gazebo`。

Ollama继续由系统的`ollama.service`管理，不强行放进ROS launch。

### 结果

构建成功后，包中存在三个可执行程序：

- `command_input`
- `command_parser_node`
- `trajectory_executor`

安装目录中能够找到：

- `launch/v2_5.launch.py`
- `config/motions.yaml`
- `config/w_p3_joint_limits.yaml`

终端1使用一条命令：

`ros2 launch atom_interaction v2_5.launch.py`

成功启动Atom Gazebo、动作执行节点和LLM中文解析节点。

终端2运行：

`ros2 run atom_interaction command_input`

能够连续输入自然中文。“请帮我挥两次手”成功完成两轮挥手、实际关节角度检查和自动复位，并在终端2收到执行反馈。

### 下一步

任务15：完成V2.5最终代码、功能、复现、文档、证据、隐私和GitHub发布验收。

## V2.5 任务15：最终验收与发布整理

问题：项目功能已经跑通，但 README 仍停留在 V1，缺少统一启动、Ollama、固定版本、复现步骤和最终验收结果；代码风格测试还发现空行问题。

选择：只做任务15要求的收尾，不升级任何软件，不增加新功能。补 README、复现脚本、结构图、验收记录和排障记录；只修空行和行尾空格，不改动作逻辑；保留本地 `hello_atom.py`，不上传。

结果：Python语法通过；完整仓库副本测试 54 passed、1 skipped；colcon构建成功；三个 executable 正确；launch 和 config 已安装；隐私、大文件、缓存和备份已检查。任务14的两次挥手闭环、否定/组合拒绝和三种故障注入结果已写入证据日志。

补充结果：全新目录运行 `setup_local.sh` 成功锁定上游 commit、确认依赖并构建三个包。关闭 Ollama 后，中文节点明确报告连接被拒绝，`/atom/action_request` 没有消息，机器人不会误动。

下一步：录制30～60秒最终演示视频；确认视频和GitHub页面后push。

补充修复：最终录屏时，Gazebo和Qwen同时占用4核CPU，两次超过90秒。只把LLM等待上限改为180秒，不改变模型、提示词、校验或动作逻辑。

最终结果：重新构建后自然中文执行成功，录屏保存为 `docs/evidence/v2.5-demo.webm`。终端显示4个轨迹点，实际关节检查通过并自动复位。
