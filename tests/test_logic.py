import datetime as dt
import pathlib
import sys

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLUGIN_ROOT.parent))

from astrbot_plugin_good_morning.logic import handle_morning, handle_night


def pick_first(items):
    return items[0]


def test_first_morning_after_sleep_reports_sleep_duration_and_rank():
    state = {}
    now = dt.datetime(2026, 7, 2, 8, 5, 6)
    previous_sleep = dt.datetime(2026, 7, 2, 0, 0, 0)

    handle_night(state, "group-1", "10001", previous_sleep, "美少女", pick_first)
    result = handle_morning(state, "group-1", "10001", now, "美少女", pick_first)

    assert result.image_kind == "good"
    assert "早上好喵。" in result.text
    assert "你的睡眠时长为8时5分6秒。" in result.text
    assert "你是今天第1个起床的。" in result.text
    assert "美少女" not in result.text


def test_repeated_morning_keeps_existing_daily_rank():
    state = {}
    first = dt.datetime(2026, 7, 2, 8, 0, 0)
    second = dt.datetime(2026, 7, 2, 9, 0, 0)

    first_result = handle_morning(state, "group-1", "10001", first, "美少女", pick_first)
    second_result = handle_morning(state, "group-1", "10001", second, "美少女", pick_first)

    assert "第1个起床" in first_result.text
    assert "第1个起床" in second_result.text
    assert state["groups"]["group-1"]["days"]["2026-07-02"]["morning"] == ["10001"]


def test_night_after_morning_reports_awake_duration_and_rank():
    state = {}
    morning = dt.datetime(2026, 7, 2, 7, 30, 0)
    night = dt.datetime(2026, 7, 2, 22, 0, 10)

    handle_morning(state, "group-1", "10001", morning, "美少女", pick_first)
    result = handle_night(state, "group-1", "10001", night, "美少女", pick_first)

    assert result.image_kind == "good"
    assert "晚安喵" in result.text
    assert "你今天的清醒时长为14时30分10秒。" in result.text
    assert "你是今天第1个睡觉的。" in result.text
    assert "美少女" not in result.text


def test_night_without_morning_still_records_sleep_rank():
    state = {}
    night = dt.datetime(2026, 7, 2, 22, 0, 0)

    result = handle_night(state, "group-1", "10001", night, "美少女", pick_first)

    assert result.image_kind == "good"
    assert result.text == "晚安喵你是今天第1个睡觉的。"
    assert state["groups"]["group-1"]["days"]["2026-07-02"]["night"] == ["10001"]


def test_morning_at_night_uses_beijing_night_warning_not_afternoon_text():
    state = {}
    night = dt.datetime(2026, 7, 2, 23, 5, 0)

    result = handle_morning(state, "group-1", "10001", night, "美少女", pick_first)

    assert result.image_kind == "bad"
    assert result.text.startswith("大晚上说早安？")
    assert "下午" not in result.text
    assert "美少女" not in result.text


def test_night_in_the_morning_uses_beijing_morning_warning():
    state = {}
    morning = dt.datetime(2026, 7, 2, 8, 5, 0)

    result = handle_night(state, "group-1", "10001", morning, "美少女", pick_first)

    assert result.image_kind == "bad"
    assert result.text.startswith("大早上的睡什么觉啊")
    assert "晚安喵" not in result.text
    assert "美少女" not in result.text
