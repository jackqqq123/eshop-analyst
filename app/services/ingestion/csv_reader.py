"""CSV 数据源读取器（处理 BOM / 多余尾列 / 字段映射）"""

from pathlib import Path

import pandas as pd

from app.services.ingestion.base import RawVoice, SourceReader, parse_date


class CsvVoiceReader(SourceReader):
    """读取赛题样例 CSV（咨询原声 / 问大家），统一字段映射"""

    COLUMN_MAP = {
        "渠道": "channel",
        "原声情感": "emotion_raw",
        "原声类型": "voice_type",
        "原声日期": "voice_date",
        "原声内容": "content",
        "店铺名称": "shop_name",
        "商品id": "product_id",
        "商品标题": "product_title",
        "商品链接": "product_url",
        "原声id": "external_id",
    }

    def __init__(self, file_path: str | Path,
                 source_key: str, source_type: str, display_name: str):
        self.file_path = Path(file_path)
        self.source_key = source_key
        self.source_type = source_type
        self.display_name = display_name

    def read(self, batch_id: str | None = None):
        df = pd.read_csv(self.file_path, encoding="utf-8-sig")
        # 丢弃无名列（CSV 末尾多余 ,, 列）
        df = df.loc[:, ~df.columns.astype(str).str.startswith("Unnamed")]
        for _, row in df.iterrows():
            raw = row.to_dict()
            voice = RawVoice(
                source_key=self.source_key,
                channel=str(raw.get("渠道") or "").strip() or None,
                emotion_raw=str(raw.get("原声情感") or "").strip() or None,
                voice_type=str(raw.get("原声类型") or "").strip() or None,
                voice_date=parse_date(str(raw.get("原声日期") or "")),
                content=str(raw.get("原声内容") or ""),
                shop_name=str(raw.get("店铺名称") or "").strip() or None,
                product_id=str(raw.get("商品id") or "").strip() or None,
                product_title=str(raw.get("商品标题") or "").strip() or None,
                product_url=str(raw.get("商品链接") or "").strip() or None,
                external_id=str(raw.get("原声id") or "").strip() or None,
                batch_id=batch_id,
                raw_json=raw,
            )
            yield voice

    @property
    def row_count(self) -> int:
        return sum(1 for _ in self.read())
