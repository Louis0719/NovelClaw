"""番茄 / 七猫作者向爆款榜。

只转述 novel-reader 从公开榜单读到的字段。不计算命中率，不读取评审分数，不含 17K。
"""

from __future__ import annotations

import sys
from pathlib import Path


def _platform_data():
    directory = Path(__file__).resolve().parents[5] / "novel-reader"
    if str(directory) not in sys.path:
        sys.path.insert(0, str(directory))
    import platform_data

    return platform_data


def load_hot_board(
    platform: str = "fanqie",
    channel: str = "male",
    list_id: str | None = None,
    category_id: str | None = None,
    period: str = "date",
    limit: int = 10,
    http=None,
) -> dict:
    """返回榜单记录。平台拒绝或暂时拉不到时，仍带上筛选项和错误说明，不补假书。"""
    pd = _platform_data()
    try:
        board = pd.fetch_hot_board(
            platform,
            channel=channel,
            list_id=list_id,
            category_id=category_id,
            period=period,
            limit=limit,
            http=http,
        )
    except pd.PlatformDataError as exc:
        board = _empty_board(pd, platform, channel, list_id, category_id, period)
        board["error"] = str(exc)
        return board
    board["error"] = ""
    return board


def _empty_board(pd, platform: str, channel: str, list_id, category_id, period: str) -> dict:
    fallback = platform if platform in {"fanqie", "qimao", "番茄", "七猫", "番茄小说", "七猫小说"} else "fanqie"
    try:
        choices = pd.board_choices(fallback)
    except pd.PlatformDataError:
        choices = pd.board_choices("fanqie")
    choices["books"] = []
    choices["list_id"] = list_id or choices.get("default_list") or ""
    choices["list_name"] = ""
    choices["channel_id"] = channel
    choices["channel_name"] = ""
    choices["category_id"] = category_id or ""
    choices["category_name"] = ""
    choices["categories"] = []
    choices["period_id"] = period
    choices["period_name"] = ""
    choices["source_url"] = ""
    return choices
