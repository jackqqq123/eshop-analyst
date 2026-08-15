"""多源接入抽象：SourceReader ABC + 统一 RawVoice schema

第一阶段实现 CSV；后续扩展京东/淘宝 API 只需新增 reader 并映射到统一 schema。
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Iterable


@dataclass
class RawVoice:
    """统一原声记录（跨源），source_key 标识来源"""

    source_key: str
    external_id: str | None = None
    channel: str | None = None
    emotion_raw: str | None = None
    voice_type: str | None = None
    voice_date: datetime | None = None
    content: str | None = None
    shop_name: str | None = None
    product_id: str | None = None
    product_title: str | None = None
    product_url: str | None = None
    batch_id: str | None = None
    raw_json: dict | None = field(default=None)


class SourceReader(ABC):
    """数据源读取器：产出统一 RawVoice"""

    source_key: str = ""
    source_type: str = ""
    display_name: str = ""

    @abstractmethod
    def read(self, batch_id: str | None = None) -> Iterable[RawVoice]:
        ...


def parse_date(s: str | None) -> datetime | None:
    if not s:
        return None
    s = s.strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    return None
