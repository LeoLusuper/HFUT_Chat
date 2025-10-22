import requests
from datetime import datetime, timedelta
from .tools_registry import BaseToolOutput, regist_tool
from chatchat.server.pydantic_v1 import Field

# 图书馆系统基础域名（根据实际访问地址修改）
BASE_DOMAIN = "http://210.45.242.57"  # 示例域名，需替换为实际域名

# 区域ID（19对应一楼，其他楼层ID可从页面链接提取）
AREA_ID = 0  # 可修改为其他楼层ID（如23=二楼，24=三楼等）


# 获取指定日期的座位信息（默认今天）
def get_seat_info(date=None):
    # 日期处理（默认今天，格式：YYYY-MM-DD）
    if not date:
        date = datetime.now().strftime("%Y-%m-%d")
    else:
        # 验证日期格式
        try:
            datetime.strptime(date, "%Y-%m-%d")
        except ValueError:
            raise ValueError("日期格式错误，请使用YYYY-MM-DD")

    # API接口地址（根据页面JS分析得出）
    api_url = f"{BASE_DOMAIN}/api.php/v3areas/{AREA_ID}/date/{date}"

    # 请求头（模拟浏览器）
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36",
        "Referer": f"{BASE_DOMAIN}/home/web/seat2/area/{AREA_ID}/day/{date}",
    }

    try:
        # 发送请求
        response = requests.get(api_url, headers=headers, timeout=10)
        response.raise_for_status()  # 检查请求是否成功
        data = response.json()

        # 解析返回数据
        if data.get("status") != 1:
            print(f"获取数据失败：{data.get('msg', '未知错误')}")
            return None

        # 提取楼层座位信息
        seat_info = []
        seatinfo = data["data"]["list"]["seatinfo"]
        for item in seatinfo:
            if item.get("TotalCount", 0) > 0:  # 过滤有效楼层
                seat_info.append({
                    "楼层名称": item["name"],
                    "总座位数": item["TotalCount"],
                    "已占用座位": item["UnavailableSpace"],
                    "空座数": item["TotalCount"] - item["UnavailableSpace"],
                    "是否可预约": "是" if item["isValid"] else "否",
                    "网址": "http://210.45.242.57/home/web/seat/area/1"
                })

        return seat_info

    except requests.exceptions.RequestException as e:
        print(f"网络请求错误：{str(e)}")
        return None


@regist_tool(title="合工大图书馆座位查询")
def hfut_lib_info(
        only_today: bool = Field(default=True, description="是否只显示今天的预约情况（True只显示当天）")
) -> BaseToolOutput:
    """查询合肥工业大学图书馆各楼层的座位情况，包括总座位数、已占用座位、空座数和是否可预约等信息。"""
    # 数组字典形式：以日期为键，对应的值为该日期的座位信息列表
    seats_dict = {}

    if only_today:
        today = datetime.now().strftime("%Y-%m-%d")
        seats_dict[today] = get_seat_info(today)
    else:
        today = datetime.now().strftime("%Y-%m-%d")
        seats_dict[today] = get_seat_info(today)
        tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
        seats_dict[tomorrow] = get_seat_info(tomorrow)
    print(seats_dict)

    return BaseToolOutput(seats_dict)