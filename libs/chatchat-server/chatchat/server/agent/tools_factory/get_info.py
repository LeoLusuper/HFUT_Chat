from datetime import datetime, timezone, timedelta
from typing import Any, Dict

from chatchat.server.pydantic_v1 import Field
from .tools_registry import BaseToolOutput, regist_tool

@regist_tool(title="实时时间查询")
def time_now(
    utc_offset: int = Field(default=8, description="时区偏移量（相对于UTC的小时数，如中国标准时间为+8）"),
    format_style: str = Field(default="%Y-%m-%d %H:%M:%S", description="返回时间的格式（strftime格式字符串）"),
    include_timestamp: bool = Field(default=True, description="是否附带UNIX时间戳")
) -> str:
    """
    查询当前系统实时时间，可作为 Agent 的时间工具使用。
    - 默认返回北京时间（UTC+8）
    - 支持自定义格式与时区
    - 可选返回UNIX时间戳（秒）
    """
    # 获取当前时间（UTC时间基础上偏移）
    tz = timezone(timedelta(hours=utc_offset))
    now = datetime.now(tz)

    result: Dict[str, Any] = {
        "datetime": now.strftime(format_style),
        "timezone": f"UTC{'+' if utc_offset >= 0 else ''}{utc_offset}",
    }
    if include_timestamp:
        result["timestamp"] = int(now.timestamp())

    return BaseToolOutput(result)
