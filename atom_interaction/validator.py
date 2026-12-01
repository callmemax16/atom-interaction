from copy import deepcopy
from numbers import Real


class MotionValidator:
    """Validate a configured motion before sending it to the executor."""

    def __init__(self, joint_limits_config, motions_config, max_repeat=10):
        joints = joint_limits_config.get("joints")
        actions = motions_config.get("actions")

        if not isinstance(joints, dict) or not joints:
            raise ValueError("关节限位配置缺少有效的 joints")

        if not isinstance(actions, dict) or not actions:
            raise ValueError("动作配置缺少有效的 actions")

        self.joint_limits = joints
        self.actions = actions
        self.max_repeat = max_repeat

    def validate(self, request, is_busy=False):
        """Parse and validate a request, then return an action copy."""

        action_name, params = self._parse_request(request)

        if is_busy:
            raise ValueError("当前已有动作正在执行，拒绝新动作")

        if action_name not in self.actions:
            available = ", ".join(self.actions.keys())
            raise ValueError(
                f"未知动作：{action_name}；可用动作：{available}"
            )

        action = deepcopy(self.actions[action_name])

        if "count" in params:
            if action_name != "wave_right_hand":
                raise ValueError(
                    "参数 count 只允许用于动作 wave_right_hand"
                )

            count = params["count"]
            self._validate_repeat(action_name, count)
            action["repeat"] = count

        self._validate_repeat(action_name, action.get("repeat"))
        self._validate_reset_after(
            action_name,
            action.get("reset_after"),
        )

        points = action.get("points")
        if not isinstance(points, list) or not points:
            raise ValueError(
                f"动作 {action_name} 必须包含至少一个 point"
            )

        for point_index, point in enumerate(points, start=1):
            self._validate_point(
                action_name,
                point_index,
                point,
            )

        return action

    def _parse_request(self, request):
        """Split an action name or request into action and parameters."""

        if isinstance(request, str):
            action_name = request.strip()

            if not action_name:
                raise ValueError("动作名不能为空")

            return action_name, {}

        if not isinstance(request, dict):
            raise ValueError(
                "动作请求必须是动作名字符串或 action/params 字典"
            )

        allowed_fields = {"action", "params"}
        unknown_fields = set(request.keys()) - allowed_fields

        if unknown_fields:
            names = ", ".join(sorted(unknown_fields))
            raise ValueError(f"未知请求字段：{names}")

        if "action" not in request:
            raise ValueError("动作请求缺少 action")

        if "params" not in request:
            raise ValueError("动作请求缺少 params")

        action_name = request["action"]
        params = request["params"]

        if not isinstance(action_name, str) or not action_name.strip():
            raise ValueError("action 必须是非空字符串")

        action_name = action_name.strip()

        if not isinstance(params, dict):
            raise ValueError("params 必须是字典")

        allowed_params = {"count"}
        unknown_params = set(params.keys()) - allowed_params

        if unknown_params:
            names = ", ".join(sorted(unknown_params))
            raise ValueError(f"未知参数：{names}")

        return action_name, params

    def _validate_repeat(self, action_name, repeat):
        if isinstance(repeat, bool) or not isinstance(repeat, int):
            raise ValueError(f"动作 {action_name} 的 repeat 必须是整数")

        if repeat < 1 or repeat > self.max_repeat:
            raise ValueError(
                f"动作 {action_name} 的 repeat 必须在 "
                f"1 到 {self.max_repeat} 之间"
            )

    def _validate_reset_after(self, action_name, reset_after):
        if not isinstance(reset_after, bool):
            raise ValueError(
                f"动作 {action_name} 的 reset_after 必须是 true 或 false"
            )

    def _validate_point(self, action_name, point_index, point):
        if not isinstance(point, dict):
            raise ValueError(
                f"动作 {action_name} 的第 {point_index} 个 point 格式错误"
            )

        duration = point.get("duration")
        if (
            isinstance(duration, bool)
            or not isinstance(duration, Real)
            or duration <= 0
        ):
            raise ValueError(
                f"动作 {action_name} 的第 {point_index} 个 point "
                f"duration 必须大于 0"
            )

        joints = point.get("joints")
        if not isinstance(joints, dict) or not joints:
            raise ValueError(
                f"动作 {action_name} 的第 {point_index} 个 point "
                f"必须包含 joints"
            )

        for joint_name, offset in joints.items():
            self._validate_joint(
                action_name,
                point_index,
                joint_name,
                offset,
            )

    def _validate_joint(
        self,
        action_name,
        point_index,
        joint_name,
        offset,
    ):
        if "wrist" in joint_name:
            expected_name = joint_name.replace("wrist", "wirst")
            raise ValueError(
                f"关节名 {joint_name} 使用了 wrist；"
                f"W-P3 上游实际名称可能是 {expected_name}"
            )

        if joint_name not in self.joint_limits:
            raise ValueError(
                f"动作 {action_name} 的第 {point_index} 个 point "
                f"包含未知关节：{joint_name}"
            )

        if isinstance(offset, bool) or not isinstance(offset, Real):
            raise ValueError(
                f"关节 {joint_name} 的偏移必须是数字"
            )

        limits = self.joint_limits[joint_name]
        lower = limits.get("lower")
        upper = limits.get("upper")
        zero = limits.get("zero")

        for field_name, value in (
            ("lower", lower),
            ("upper", upper),
            ("zero", zero),
        ):
            if isinstance(value, bool) or not isinstance(value, Real):
                raise ValueError(
                    f"关节 {joint_name} 的 {field_name} 必须是数字"
                )

        target = zero + offset

        if target < lower or target > upper:
            raise ValueError(
                f"关节 {joint_name} 的目标角度 {target:.3f} "
                f"超出限位 [{lower:.3f}, {upper:.3f}]"
            )
