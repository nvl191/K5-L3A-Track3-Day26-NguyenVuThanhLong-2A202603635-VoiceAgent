"""Bài nâng cao C: đo latency từng lượt, ghi vào transcript, thống kê bằng CLI."""

from __future__ import annotations

import json

import pytest
from pipecat.frames.frames import (
    BotStartedSpeakingFrame,
    BotStoppedSpeakingFrame,
    MetricsFrame,
    UserStoppedSpeakingFrame,
    VADUserStartedSpeakingFrame,
    VADUserStoppedSpeakingFrame,
)
from pipecat.metrics.metrics import ProcessingMetricsData, TTFBMetricsData
from pipecat.observers.base_observer import FramePushed
from pipecat.processors.frame_processor import FrameDirection

from voice_agent.cli import main
from voice_agent.evaluation import EvalCase
from voice_agent.latency import TurnLatencyObserver
from voice_agent.latency_report import (
    format_stats,
    format_turns,
    format_voice_eval,
    percentile,
    summarize,
)
from voice_agent.transcript import TranscriptLogger, read_transcript


class FakeClock:
    def __init__(self, now: float = 100.0):
        self.now = now

    def __call__(self) -> float:
        return self.now


@pytest.fixture
def harness():
    clock = FakeClock()
    events: list[tuple[str, dict]] = []
    observer = TurnLatencyObserver(lambda event, fields: events.append((event, fields)), clock)
    return clock, events, observer


def vad_stop(timestamp: float, stop_secs: float = 0.2) -> VADUserStoppedSpeakingFrame:
    return VADUserStoppedSpeakingFrame(stop_secs=stop_secs, timestamp=timestamp)


def test_latency_counts_from_real_end_of_speech_not_from_vad_decision(harness):
    clock, events, observer = harness
    # Người dùng ngừng nói lúc t=99.8; VAD chờ 0.2s nên chốt lúc t=100.0.
    clock.now = 100.0
    observer.handle(vad_stop(timestamp=100.0, stop_secs=0.2))
    clock.now = 100.5
    observer.handle(UserStoppedSpeakingFrame())
    clock.now = 101.8
    observer.handle(BotStartedSpeakingFrame())

    assert events == [
        (
            "latency",
            {
                "latency_secs": 2.0,  # 101.8 - 99.8: gồm cả 0.2s VAD đã chờ
                "vad_stop_secs": 0.2,
                "turn_release_secs": 0.7,  # 100.5 - 99.8
                "response_secs": 1.3,  # 101.8 - 100.5
            },
        )
    ]


def test_greeting_without_user_turn_is_not_measured(harness):
    clock, events, observer = harness
    observer.handle(BotStartedSpeakingFrame())
    assert events == []


def test_each_turn_is_measured_once(harness):
    clock, events, observer = harness
    observer.handle(vad_stop(10.2))
    clock.now = 11.0
    observer.handle(BotStartedSpeakingFrame())
    observer.handle(BotStoppedSpeakingFrame())
    clock.now = 12.0
    observer.handle(BotStartedSpeakingFrame())  # bot nói tiếp, không có lượt user mới
    assert [e for e, _ in events] == ["latency"]


def test_barge_in_when_user_speaks_over_bot(harness):
    clock, events, observer = harness
    observer.handle(BotStartedSpeakingFrame())
    observer.handle(VADUserStartedSpeakingFrame())
    assert events == [("barge_in", {})]

    observer.handle(BotStoppedSpeakingFrame())
    observer.handle(VADUserStartedSpeakingFrame())  # bot đã im: không phải ngắt lời
    assert [e for e, _ in events] == ["barge_in"]


def test_user_resumed_after_turn_was_closed_early(harness):
    clock, events, observer = harness
    observer.handle(vad_stop(50.2))
    clock.now = 50.4
    observer.handle(UserStoppedSpeakingFrame())  # bot chốt lượt, chưa kịp nói
    observer.handle(VADUserStartedSpeakingFrame())  # người dùng nói tiếp: bị cắt lời
    assert events == [("user_resumed", {})]

    # Mốc ngừng nói cũ bị huỷ: bot lên tiếng mà không có lượt mới thì không đo.
    clock.now = 52.0
    observer.handle(BotStartedSpeakingFrame())
    assert [e for e, _ in events] == ["user_resumed"]


async def test_on_push_frame_is_wired_to_handle(harness):
    clock, events, observer = harness
    assert observer.observe_every_push is False  # mỗi frame chỉ tính một lần
    clock.now = 5.0
    for frame in (vad_stop(4.2), BotStartedSpeakingFrame()):
        await observer.on_push_frame(
            FramePushed(
                source=None,
                destination=None,
                frame=frame,
                direction=FrameDirection.DOWNSTREAM,
                timestamp=0,
            )
        )
    assert events[0][0] == "latency" and events[0][1]["latency_secs"] == 1.0


def test_worker_accepts_observer(harness):
    """Đổi API của Pipecat mà làm hỏng việc gắn observer thì test này báo ngay."""
    from pipecat.pipeline.pipeline import Pipeline
    from pipecat.pipeline.worker import PipelineParams, PipelineWorker
    from pipecat.processors.filters.identity_filter import IdentityFilter

    _, _, observer = harness
    worker = PipelineWorker(
        Pipeline([IdentityFilter()]),
        params=PipelineParams(enable_metrics=True),
        observers=[observer],
    )
    assert worker is not None


# ---------------------------------------------------------------- thống kê
def test_percentile_nearest_rank():
    values = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0]
    assert percentile(values, 50) == 5.0
    assert percentile(values, 90) == 9.0
    assert percentile([2.5], 90) == 2.5
    assert percentile([3.0, 1.0, 2.0], 100) == 3.0  # không phụ thuộc thứ tự đầu vào


ROWS = [
    {"role": "assistant", "text": "Xin chào", "greeting": True},
    {"role": "user", "text": "hạn nộp bài khi nào"},
    {"event": "latency", "latency_secs": 1.5},
    {"role": "assistant", "text": "Hạn là 23 giờ 59.", "interrupted": False},
    {"role": "user", "text": "bonus bao nhiêu"},
    {"event": "latency", "latency_secs": 2.5},
    {"event": "barge_in"},
    {"role": "assistant", "text": "Tối đa 10 điểm", "interrupted": True},
    {"event": "user_resumed"},
]


def test_summarize_pairs_user_latency_and_bot():
    summary = summarize(ROWS)
    assert [(t.user, t.bot, t.latency, t.interrupted) for t in summary.turns] == [
        ("hạn nộp bài khi nào", "Hạn là 23 giờ 59.", 1.5, False),
        ("bonus bao nhiêu", "Tối đa 10 điểm", 2.5, True),
    ]
    assert summary.barge_ins == 1 and summary.user_resumed == 1


def test_format_stats_reports_mean_and_p90():
    text = format_stats(summarize(ROWS))
    assert "trung bình : 2.00 s" in text
    assert "p90        : 2.50 s" in text
    assert "(barge-in): 1" in text


def test_format_stats_without_latency_does_not_crash():
    assert "0/0" in format_stats(summarize([]))


def test_markdown_table_escapes_pipes():
    rows = [{"role": "user", "text": "a | b"}, {"event": "latency", "latency_secs": 1.0}]
    table = format_turns(summarize(rows), markdown=True)
    assert table.splitlines()[0].startswith("| # |")
    assert "a / b" in table


# ------------------------------------------------------------ transcript + CLI
def test_transcript_event_has_no_role_and_survives_roundtrip(tmp_path):
    log = TranscriptLogger("evt", log_dir=tmp_path)
    log.write("user", "xin chào")
    log.write_event("latency", latency_secs=1.23)
    rows = read_transcript(log.path)
    assert rows[1]["event"] == "latency" and "role" not in rows[1]
    assert rows[1]["latency_secs"] == 1.23


def test_latency_cli_prints_summary(tmp_path, capsys):
    path = tmp_path / "transcript-x.jsonl"
    path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in ROWS), encoding="utf-8")
    assert main(["latency", str(path)]) == 0
    out = capsys.readouterr().out
    assert "p90" in out and "hạn nộp bài khi nào" in out


def test_latency_cli_fails_when_no_latency_recorded(tmp_path, capsys):
    path = tmp_path / "transcript-y.jsonl"
    path.write_text(json.dumps({"role": "user", "text": "hi"}), encoding="utf-8")
    assert main(["latency", str(path)]) == 1


# ------------------------------------------------------- bảng EVALUATION mục 2
CASES = [
    EvalCase("hạn nộp bài là khi nào", "Hạn nộp bài hay deadline là khi nào?"),
    EvalCase("giá vàng hôm nay", None),
]


def test_voice_eval_table_fills_machine_columns_but_leaves_verdict_to_human():
    rows = [
        {"role": "user", "text": "hạn nộp bài khi nào"},
        {"event": "latency", "latency_secs": 1.5},
        {"role": "assistant", "text": "Hạn là 23 giờ 59."},
        {"role": "user", "text": "giá vàng hôm nay"},
        {"event": "latency", "latency_secs": 1.2},
        {"role": "assistant", "text": "Xin lỗi, mình chưa có thông tin này.", "interrupted": True},
    ]
    table = format_voice_eval(CASES, summarize(rows))
    lines = table.splitlines()
    cells = [c.strip() for c in lines[2].strip("|").split("|")]
    assert cells[:3] == ["1", "hạn nộp bài là khi nào", "hạn nộp bài khi nào"]
    assert cells[3:5] == ["Hạn là 23 giờ 59.", "TODO"]
    assert "latency 1.50s" in lines[2]
    assert "ngoài phạm vi, latency 1.20s, bot bị ngắt" in lines[3]
    assert all("TODO" in line for line in lines[2:4])  # máy không tự chấm đúng/sai
    assert "Cảnh báo" not in table


def test_voice_eval_table_warns_when_turn_count_differs():
    table = format_voice_eval(CASES, summarize([{"role": "user", "text": "chỉ một câu"}]))
    assert "Cảnh báo: transcript có 1 lượt nhưng eval có 2 câu" in table
    assert "không có lượt trong transcript" in table


def test_offline_cli_modules_do_not_import_pipecat():
    """Các lệnh offline phải nhanh và không kéo Pipecat vào (xem config.py)."""
    import subprocess
    import sys

    code = (
        "import sys, voice_agent.cli;"
        "assert not any(m == 'pipecat' or m.startswith('pipecat.') for m in sys.modules)"
    )
    assert subprocess.run([sys.executable, "-c", code]).returncode == 0


# ------------------------------------------------- TTFB, lời chào lặp, phiên mới nhất
def test_ttfb_per_service_is_summed_and_attached_to_latency(harness):
    clock, events, observer = harness
    observer.handle(vad_stop(10.2))
    observer.handle(
        MetricsFrame(
            data=[
                TTFBMetricsData(processor="OpenAISTTService#0", value=0.5),
                TTFBMetricsData(processor="OpenAILLMService#0", value=1.0),  # chọn tool
                TTFBMetricsData(processor="OpenAILLMService#0", value=0.75),  # viết câu trả lời
                TTFBMetricsData(processor="OpenAIRealtimeTTSService#0", value=0.25),
            ]
        )
    )
    clock.now = 12.0
    observer.handle(BotStartedSpeakingFrame())
    assert events[0][1]["ttfb"] == {"stt": 0.5, "llm": 1.75, "tts": 0.25}


def test_ttfb_outside_a_user_turn_is_ignored_and_not_leaked_to_next_turn(harness):
    clock, events, observer = harness
    observer.handle(MetricsFrame(data=[TTFBMetricsData(processor="OpenAITTSService#0", value=9.0)]))
    observer.handle(MetricsFrame(data=[ProcessingMetricsData(processor="x", value=0.1)]))
    observer.handle(vad_stop(10.2))
    clock.now = 11.0
    observer.handle(BotStartedSpeakingFrame())
    assert "ttfb" not in events[0][1]


def test_greeting_logged_twice_is_not_counted_as_a_turn():
    """Thực tế: bot.py ghi lời chào (greeting=True), assistant aggregator ghi lại lần nữa."""
    hello = "Xin chào, mình là trợ lý."
    rows = [
        {"role": "assistant", "text": hello, "greeting": True},
        {"role": "assistant", "text": hello, "interrupted": False},
        {"role": "user", "text": "hạn nộp bài khi nào"},
        {"event": "latency", "latency_secs": 4.8, "ttfb": {"llm": 2.0}, "response_secs": 3.4},
        {"role": "assistant", "text": "Hạn là 23 giờ 59.", "interrupted": False},
    ]
    summary = summarize(rows)
    assert len(summary.turns) == 1
    assert summary.turns[0].user == "hạn nộp bài khi nào"
    assert summary.turns[0].ttfb == {"llm": 2.0}
    assert "TTFB LLM 2.00s" in format_stats(summary)
    # Bảng --eval khớp đúng thứ tự: câu 1 ↔ lượt 1, không bị lệch vì lời chào.
    assert "Cảnh báo" not in format_voice_eval([EvalCase("hạn nộp bài", "x")], summary)


def test_latency_cli_defaults_to_newest_transcript_only(tmp_path, monkeypatch, capsys):
    import os

    import voice_agent.cli as cli

    old = tmp_path / "transcript-old.jsonl"
    new = tmp_path / "transcript-new.jsonl"
    for path, text in ((old, "câu cũ"), (new, "câu mới")):
        path.write_text(
            json.dumps({"role": "user", "text": text})
            + "\n"
            + json.dumps({"event": "latency", "latency_secs": 2.0}),
            encoding="utf-8",
        )
    os.utime(old, (1, 1))
    monkeypatch.setattr(cli, "LOG_DIR", tmp_path)
    assert main(["latency"]) == 0
    out = capsys.readouterr().out
    assert "câu mới" in out and "câu cũ" not in out


def test_tool_call_is_attached_to_its_turn_and_shown():
    rows = [
        {"role": "user", "text": "chấm bao nhiêu điểm"},
        {
            "event": "tool_call",
            "query": "thang điểm",
            "found": True,
            "top_score": 0.6,
            "top_question": "Bài lab được chấm bao nhiêu điểm?",
        },
        {"event": "latency", "latency_secs": 2.0},
        {"role": "assistant", "text": "100 điểm"},
    ]
    summary = summarize(rows)
    assert summary.turns[0].tool_calls[0]["query"] == "thang điểm"
    text = format_turns(summary)
    assert "tool: 'thang điểm' ->" in text and "Bài lab được chấm" in text
