from __future__ import annotations

import datetime as dt
import random
from dataclasses import dataclass
from typing import Any, Callable


WORDS = {
    "morning": {
        "normal": [
            "早上好喵。",
            "你起来的好早。",
            "一日之际在于晨。",
            "看起来你做了个好梦呢。",
            "哦嗨哟",
        ],
        "early": [
            "你咋起这么早喵？",
            "现在起什么床，回去睡觉。",
            "早……，早上好，嗯？怎么天还是黑的啊。",
        ],
        "late": [
            "看看现在啥时候了？",
            "都下午了啦。",
            "睡到下午你已经错过两顿饭没吃了哦。",
        ],
        "night": [
            "大晚上说早安？你是不是睡糊涂了。",
            "现在应该说晚安吧，怎么反着来。",
            "太阳都下班了才早安？",
        ],
        "sleep_little": [
            "起什么起，睡这么少是找死吗？",
            "你睡太少了，睡个回笼觉吧。",
            "你睡觉怎么比我充电还快?",
        ],
        "sleep_much": [
            "你睡的有点久哦，脑袋疼不疼？",
            "睡这么久我还以为你死了呢。",
            "你是做春梦嘛？怎么这么久才起来？",
        ],
    },
    "night": {
        "normal": [
            "晚安喵",
            "你睡的好早。",
            "苏呀苏呀",
            "欧亚斯密",
        ],
        "early": [
            "你咋睡这么早喵？",
            "现在睡什么觉啊，八嘎，快起来。",
            "你是吸血鬼嘛？白天睡觉。",
        ],
        "morning": [
            "大早上的睡什么觉啊，先起床。",
            "早上发晚安？你这作息已经迷路了。",
            "现在该早安，不该晚安。",
        ],
        "late": [
            "看看现在啥时候了？",
            "道友，又在修仙啊？",
            "是不是又在玩手机，玩过头了吧。",
            "你今天确实睡的很早。",
        ],
        "awake_much": [
            "睡这么少是找死吗？",
            "你睡太少了，睡个回笼觉吧。",
            "你白天被谁压榨了?",
        ],
        "awake_little": [
            "好家伙，一天没多久是醒着的。",
            "你真在冬眠吧。",
        ],
    },
}


Chooser = Callable[[list[str]], str]


@dataclass(frozen=True)
class Reply:
    text: str
    image_kind: str


def choose(items: list[str]) -> str:
    return random.choice(items)


def empty_state() -> dict[str, Any]:
    return {"version": 1, "groups": {}}


def normalize_state(state: dict[str, Any] | None) -> dict[str, Any]:
    if not isinstance(state, dict):
        return empty_state()
    state.setdefault("version", 1)
    groups = state.setdefault("groups", {})
    if not isinstance(groups, dict):
        state["groups"] = {}
    return state


def handle_morning(
    state: dict[str, Any],
    group_id: str,
    user_id: str,
    now: dt.datetime,
    sex_label: str = "",
    chooser: Chooser = choose,
) -> Reply:
    state = normalize_state(state)
    group = _group(state, group_id)
    day = _day(group, now)
    user = _user(group, user_id)

    rank = _rank_once(day, "morning", user_id)
    sleep_duration = _duration_since(user.get("last_night"), now)
    user["last_morning"] = _format_time(now)
    user["morning_count"] = int(user.get("morning_count", 0)) + 1

    lead, image_kind = _morning_lead(now, chooser)
    if sleep_duration is None:
        text = f"{lead}你是今天第{rank}个起床的。"
        return Reply(text=text, image_kind=image_kind)

    seconds = sleep_duration.total_seconds()
    duration_text = format_duration(sleep_duration)
    if seconds < 4 * 3600:
        lead += chooser(WORDS["morning"]["sleep_little"])
        image_kind = "bad"
    elif seconds > 12 * 3600:
        lead += chooser(WORDS["morning"]["sleep_much"])
        image_kind = "bad"

    return Reply(
        text=f"{lead}你的睡眠时长为{duration_text}。\n你是今天第{rank}个起床的。",
        image_kind=image_kind,
    )


def handle_night(
    state: dict[str, Any],
    group_id: str,
    user_id: str,
    now: dt.datetime,
    sex_label: str = "",
    chooser: Chooser = choose,
) -> Reply:
    state = normalize_state(state)
    group = _group(state, group_id)
    day = _day(group, now)
    user = _user(group, user_id)

    rank = _rank_once(day, "night", user_id)
    awake_duration = _duration_since(user.get("last_morning"), now)
    user["last_night"] = _format_time(now)
    user["night_count"] = int(user.get("night_count", 0)) + 1

    lead, image_kind = _night_lead(now, chooser)
    if awake_duration is None:
        text = f"{lead}你是今天第{rank}个睡觉的。"
        return Reply(text=text, image_kind=image_kind)

    seconds = awake_duration.total_seconds()
    duration_text = format_duration(awake_duration)
    if seconds < 12 * 3600:
        lead += chooser(WORDS["night"]["awake_little"])
        image_kind = "bad"
    elif seconds > 20 * 3600:
        lead += chooser(WORDS["night"]["awake_much"])
        image_kind = "bad"

    return Reply(
        text=f"{lead}你今天的清醒时长为{duration_text}。\n你是今天第{rank}个睡觉的。",
        image_kind=image_kind,
    )


def user_status(state: dict[str, Any], group_id: str, user_id: str) -> str:
    state = normalize_state(state)
    group = state.get("groups", {}).get(str(group_id), {})
    user = group.get("users", {}).get(str(user_id))
    if not isinstance(user, dict):
        return "你还没有早晚安记录哦。"
    return (
        "你的作息数据如下："
        f"\n最近一次起床时间：{user.get('last_morning') or '暂无'}"
        f"\n最近一次睡觉时间：{user.get('last_night') or '暂无'}"
        f"\n一共起床了{int(user.get('morning_count', 0))}次"
        f"\n一共睡觉了{int(user.get('night_count', 0))}次"
    )


def group_status(state: dict[str, Any], group_id: str, now: dt.datetime) -> str:
    state = normalize_state(state)
    group = state.get("groups", {}).get(str(group_id), {})
    day = group.get("days", {}).get(_date_key(now), {})
    morning_count = len(day.get("morning", [])) if isinstance(day, dict) else 0
    night_count = len(day.get("night", [])) if isinstance(day, dict) else 0
    return f"今天已经有{morning_count}位群友起床了，{night_count}位群友睡觉了。"


def format_duration(delta: dt.timedelta) -> str:
    seconds = max(0, int(delta.total_seconds()))
    hours, remainder = divmod(seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    return f"{hours}时{minutes}分{seconds}秒"


def _group(state: dict[str, Any], group_id: str) -> dict[str, Any]:
    groups = state.setdefault("groups", {})
    group = groups.setdefault(str(group_id), {})
    group.setdefault("users", {})
    group.setdefault("days", {})
    return group


def _day(group: dict[str, Any], now: dt.datetime) -> dict[str, list[str]]:
    days = group.setdefault("days", {})
    day = days.setdefault(_date_key(now), {})
    day.setdefault("morning", [])
    day.setdefault("night", [])
    return day


def _user(group: dict[str, Any], user_id: str) -> dict[str, Any]:
    users = group.setdefault("users", {})
    user = users.setdefault(str(user_id), {})
    user.setdefault("morning_count", 0)
    user.setdefault("night_count", 0)
    return user


def _rank_once(day: dict[str, list[str]], key: str, user_id: str) -> int:
    users = day.setdefault(key, [])
    user_id = str(user_id)
    if user_id not in users:
        users.append(user_id)
    return users.index(user_id) + 1


def _duration_since(value: Any, now: dt.datetime) -> dt.timedelta | None:
    if not value:
        return None
    try:
        previous = dt.datetime.strptime(str(value), "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return None
    delta = now.replace(tzinfo=None) - previous
    if delta.total_seconds() < 0 or delta.total_seconds() >= 24 * 3600:
        return None
    return delta


def _morning_lead(now: dt.datetime, chooser: Chooser) -> tuple[str, str]:
    if now.hour < 6:
        return chooser(WORDS["morning"]["early"]), "bad"
    if now.hour < 12:
        return chooser(WORDS["morning"]["normal"]), "good"
    if now.hour < 18:
        return chooser(WORDS["morning"]["late"]), "bad"
    return chooser(WORDS["morning"]["night"]), "bad"


def _night_lead(now: dt.datetime, chooser: Chooser) -> tuple[str, str]:
    if now.hour < 6:
        return chooser(WORDS["night"]["late"]), "bad"
    if now.hour < 12:
        return chooser(WORDS["night"]["morning"]), "bad"
    if now.hour < 18:
        return chooser(WORDS["night"]["early"]), "bad"
    return chooser(WORDS["night"]["normal"]), "good"


def _date_key(now: dt.datetime) -> str:
    return now.strftime("%Y-%m-%d")


def _format_time(now: dt.datetime) -> str:
    return now.replace(tzinfo=None).strftime("%Y-%m-%d %H:%M:%S")
