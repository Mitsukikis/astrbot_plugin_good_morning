from __future__ import annotations

import datetime as dt
import json
import random
from pathlib import Path
from typing import Any

from astrbot.api import AstrBotConfig, logger
from astrbot.api.event import AstrMessageEvent, filter
import astrbot.api.message_components as Comp
from astrbot.api.star import Context, Star, register

from .logic import (
    empty_state,
    group_status,
    handle_morning,
    handle_night,
    normalize_state,
    user_status,
)


PLUGIN_NAME = "astrbot_plugin_good_morning"
BEIJING_TZ = dt.timezone(dt.timedelta(hours=8))
IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".jfif", ".webp"}
MORNING_COMMANDS = {"早", "早安", "早安喵", "早上好", "起床"}
NIGHT_COMMANDS = {"晚安", "晚安喵", "睡觉", "睡觉觉", "上床睡觉"}
HELP_COMMANDS = {"早安晚安帮助", "早晚安帮助"}
STATUS_COMMANDS = {"我的作息", "群友作息"}
COMMAND_PATTERN = (
    r"^(早|早安|早安喵|早上好|起床|晚安|晚安喵|睡觉|睡觉觉|上床睡觉|"
    r"我的作息|群友作息|早安晚安帮助|早晚安帮助)$"
)

HELP_TEXT = """== 早安晚安 ==
早 / 早安 / 早安喵 / 早上好 / 起床 - 记录起床
晚安 / 晚安喵 / 睡觉 / 睡觉觉 / 上床睡觉 - 记录睡觉
我的作息 - 查看自己的最近作息
群友作息 - 查看今天本群起床/睡觉人数"""


@register(
    PLUGIN_NAME,
    "azmiao, adapted by Codex",
    "带随机表情包的群早安晚安作息记录",
    "1.0.1",
    "https://github.com/Mitsukikis/astrbot_plugin_good_morning",
)
class GoodMorningPlugin(Star):
    def __init__(self, context: Context, config: AstrBotConfig) -> None:
        super().__init__(context)
        self.config = config
        self.plugin_dir = Path(__file__).resolve().parent
        self.data_dir = Path("data") / "plugin_data" / PLUGIN_NAME
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.records_path = self.data_dir / "records.json"
        self.state = self._load_state()

    @filter.regex(COMMAND_PATTERN)
    async def good_morning(self, event: AstrMessageEvent):
        text = (event.message_str or "").strip()
        group_id = str(event.unified_msg_origin)
        user_id = self._sender_id(event)
        now = self._now()

        try:
            if text in MORNING_COMMANDS:
                reply = handle_morning(self.state, group_id, user_id, now)
                self._save_state()
                yield event.chain_result(self._reply_chain(reply.text, reply.image_kind))
                return
            if text in NIGHT_COMMANDS:
                reply = handle_night(self.state, group_id, user_id, now)
                self._save_state()
                yield event.chain_result(self._reply_chain(reply.text, reply.image_kind))
                return
            if text == "我的作息":
                yield event.chain_result([Comp.Plain(user_status(self.state, group_id, user_id))])
                return
            if text == "群友作息":
                yield event.chain_result([Comp.Plain(group_status(self.state, group_id, now))])
                return
            if text in HELP_COMMANDS:
                yield event.chain_result([Comp.Plain(HELP_TEXT)])
        except Exception:
            logger.exception("astrbot_plugin_good_morning failed to handle message")
            yield event.chain_result([Comp.Plain("早安晚安记录出错了，请稍后再试。")])

    def _load_state(self) -> dict[str, Any]:
        if not self.records_path.exists():
            return empty_state()
        try:
            return normalize_state(json.loads(self.records_path.read_text(encoding="utf-8")))
        except Exception:
            logger.exception("failed to load good morning records, starting with empty state")
            return empty_state()

    def _save_state(self) -> None:
        tmp_path = self.records_path.with_suffix(".json.tmp")
        tmp_path.write_text(
            json.dumps(self.state, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        tmp_path.replace(self.records_path)

    def _reply_chain(self, text: str, image_kind: str) -> list[Any]:
        chain: list[Any] = []
        if bool(self.config.get("send_image", True)):
            image_path = self._random_image(image_kind)
            if image_path is not None:
                chain.append(Comp.Image.fromFileSystem(str(image_path)))
        chain.append(Comp.Plain(text))
        return chain

    def _random_image(self, image_kind: str) -> Path | None:
        image_dir = self.plugin_dir / "image" / image_kind
        if not image_dir.exists():
            return None
        candidates = [
            path
            for path in image_dir.iterdir()
            if path.is_file() and path.suffix.lower() in IMAGE_SUFFIXES
        ]
        if not candidates:
            return None
        return random.choice(candidates)

    def _now(self) -> dt.datetime:
        return dt.datetime.now(BEIJING_TZ).replace(tzinfo=None)

    def _sender_id(self, event: AstrMessageEvent) -> str:
        sender_id = ""
        try:
            sender_id = str(event.get_sender_id())
        except Exception:
            pass
        if sender_id:
            return sender_id
        try:
            return str(event.message_obj.sender.user_id)
        except Exception:
            return "unknown"
