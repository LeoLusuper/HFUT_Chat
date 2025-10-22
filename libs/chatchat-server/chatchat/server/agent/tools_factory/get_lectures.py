"""
合肥工业大学讲座查询（海报大讲堂）—— 简化版 Tool
依赖：requests, beautifulsoup4, lxml
"""

import re
import time
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from datetime import datetime, date
from typing import Any, Dict, List, Optional, Tuple

from chatchat.server.pydantic_v1 import Field
from .tools_registry import BaseToolOutput, regist_tool

# 固定参数配置
START_URL = "https://www.hfut.edu.cn/index/hbdjt.htm"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}
TIMEOUT = 5
SLEEP_SEC = 0.25
LIMIT = 10
MAX_PAGES = 3

def _parse_chinese_date(text: str) -> Optional[date]:
    """将“YYYY年M月D日”解析为 date。"""
    m = re.search(r"(\d{4})年(\d{1,2})月(\d{1,2})日", text or "")
    if not m:
        return None
    try:
        return datetime(*map(int, m.groups())).date()
    except Exception:
        return None

def _parse_one_page(url: str) -> Tuple[List[Dict[str, Any]], BeautifulSoup]:
    """解析一页讲座列表。"""
    resp = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
    resp.encoding = "utf-8"
    soup = BeautifulSoup(resp.text, "lxml")

    items = []
    for a in soup.select("ul.jt-list-ul.clearfix > li > a"):
        title = a.get("title") or (a.select_one(".jt-list-ul-tt").get_text(strip=True) if a.select_one(".jt-list-ul-tt") else "")
        link = urljoin(url, a.get("href") or "")

        report_time, place, reporter = "", "", ""
        for row in a.select("div.jt-list-ul-p-one"):
            text = " ".join(row.stripped_strings)
            if "报告时间" in text:
                report_time = re.sub(r"^报告时间[:：]\s*", "", text)
            elif "报告地点" in text:
                place = re.sub(r"^报告地点[:：]\s*", "", text)
            elif "报告人" in text:
                reporter = re.sub(r"^报告人[:：]\s*", "", text)

        date_obj = _parse_chinese_date(report_time)
        items.append({
            "title": title,
            "report_time": report_time,
            "report_date": date_obj.isoformat() if date_obj else None,
            "place": place,
            "reporter": reporter,
            "link": link,
        })
    return items, soup

def _next_page(url: str, soup: BeautifulSoup) -> Optional[str]:
    """分页逻辑：优先“下一页”按钮，否则根据 hbdjt/x.htm 推测。"""
    nxt = soup.select_one("div.page-box a[href^='hbdjt/']")
    if nxt:
        return urljoin(url, nxt.get("href"))
    if "hbdjt/" in url:
        try:
            n = int(url.split("hbdjt/")[1].split(".")[0])
            if n > 1:
                return url.replace(str(n), str(n - 1))
        except Exception:
            pass
    return None

@regist_tool(title="合工大讲座查询")
def hfut_lectures(
    only_upcoming: bool = Field(default=True, description="是否仅返回今天及之后的讲座（True 为仅未来讲座）")
) -> BaseToolOutput:
    """
    查询合肥工业大学官网“斛兵大讲堂”的最新讲座信息。
    默认返回今天及以后的讲座，每次最多抓取 3 页，返回前 10 条。
    返回字段：title, report_time, report_date, place, reporter, link。
    """
    today = datetime.now().date()
    url, seen, page = START_URL, set(), 0
    results, errors = [], []

    while url and url not in seen and page < MAX_PAGES and len(results) < LIMIT:
        seen.add(url)
        page += 1
        try:
            items, soup = _parse_one_page(url)
        except Exception as e:
            errors.append(f"抓取失败: {url} -> {type(e).__name__}: {e}")
            break

        for it in items:
            if only_upcoming:
                try:
                    d = it.get("report_date")
                    if not d or datetime.fromisoformat(d).date() < today:
                        continue
                except Exception:
                    continue
            results.append(it)
            if len(results) >= LIMIT:
                break

        if len(results) >= LIMIT:
            break

        url = _next_page(url, soup)
        if url:
            time.sleep(SLEEP_SEC)

    payload = {
        "count": len(results),
        "only_upcoming": only_upcoming,
        "items": results,
        "source": START_URL,
        "note": "数据来自合肥工业大学官网-斛兵大讲堂。",
    }
    if errors:
        payload["errors"] = errors
    print(payload)

    return BaseToolOutput(payload)
