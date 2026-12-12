"""Thống kê latency từ transcript JSONL (bài nâng cao C). Thuần Python, không import Pipecat.

Tách khỏi ``latency.py`` (observer, cần Pipecat) để các lệnh offline như ``voice-agent latency``
chạy nhanh và test được không cần mạng hay mic.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from .evaluation import EvalCase

EVENT_LATENCY = "latency"
EVENT_BARGE_IN = "barge_in"
EVENT_USER_RESUMED = "user_resumed"
EVENT_TOOL_CALL = "tool_call"


def service_kind(processor_name: str) -> str:
    """``OpenAILLMService#0`` → ``llm``; ``OpenAIRealtimeTTSService#0`` → ``tts``."""
    upper = processor_name.upper()
    for kind in ("STT", "LLM", "TTS"):
        if kind in upper:
            return kind.lower()
    return processor_name.split("#")[0]


@dataclass
class TurnRecord:
    user: str = ""
    bot: str = ""
    latency: float | None = None
    interrupted: bool = False  # bot bị người dùng ngắt giữa chừng
    ttfb: dict[str, float] = field(default_factory=dict)  # tổng TTFB theo stt/llm/tts
    release_secs: float | None = None  # ngừng nói thật → turn được chốt
    response_secs: float | None = None  # turn được chốt → bot lên tiếng
    tool_calls: list[dict] = field(default_factory=list)  # truy vấn LLM gửi vào search_knowledge


@dataclass
class SessionSummary:
    turns: list[TurnRecord] = field(default_factory=list)
    barge_ins: int = 0
    user_resumed: int = 0

    @property
    def latencies(self) -> list[float]:
        return [t.latency for t in self.turns if t.latency is not None]


def percentile(values: list[float], pct: float) -> float:
    """Phân vị theo nearest-rank (đơn giản, dễ kiểm tra bằng tay). ``values`` không rỗng."""
    ordered = sorted(values)
    rank = max(1, math.ceil(pct / 100 * len(ordered)))
    return ordered[rank - 1]


def summarize(rows: list[dict]) -> SessionSummary:
    """Ghép các dòng transcript thành các lượt: user → latency → assistant."""
    summary = SessionSummary()
    current: TurnRecord | None = None
    # Lời chào được ghi hai lần (bot.py ghi cờ greeting, assistant aggregator ghi lại khi TTS đọc
    # xong). Cả hai đều không phải lượt hỏi đáp nên bỏ qua để không lệch số thứ tự câu hỏi.
    greetings = {r.get("text") for r in rows if r.get("greeting")}
    for row in rows:
        event = row.get("event")
        role = row.get("role")
        if role == "user":
            current = TurnRecord(user=row.get("text", ""))
            summary.turns.append(current)
        elif event == EVENT_TOOL_CALL:
            if current is not None:
                current.tool_calls.append(row)
        elif event == EVENT_LATENCY:
            if current is None or current.latency is not None:
                current = TurnRecord()
                summary.turns.append(current)
            current.latency = float(row["latency_secs"])
            current.ttfb = dict(row.get("ttfb") or {})
            current.release_secs = row.get("turn_release_secs")
            current.response_secs = row.get("response_secs")
        elif role == "assistant" and (row.get("greeting") or (
            current is None and row.get("text") in greetings
        )):
            continue
        elif role == "assistant":
            if current is None:
                current = TurnRecord()
                summary.turns.append(current)
            current.bot = row.get("text", "")
            current.interrupted = bool(row.get("interrupted"))
            current = None
        elif event == EVENT_BARGE_IN:
            summary.barge_ins += 1
        elif event == EVENT_USER_RESUMED:
            summary.user_resumed += 1
    return summary


def format_stats(summary: SessionSummary) -> str:
    lat = summary.latencies
    lines = [f"Số lượt có đo latency: {len(lat)}/{len(summary.turns)}"]
    if lat:
        lines += [
            f"Latency trung bình : {sum(lat) / len(lat):.2f} s",
            f"Latency p50        : {percentile(lat, 50):.2f} s",
            f"Latency p90        : {percentile(lat, 90):.2f} s",
            f"Nhanh nhất / chậm nhất: {min(lat):.2f} s / {max(lat):.2f} s",
        ]
    parts = _mean_breakdown(summary)
    if parts:
        lines.append("Trung bình mỗi lượt: " + ", ".join(parts))
    lines += [
        f"Số lần người dùng ngắt lời bot (barge-in): {summary.barge_ins}",
        f"Số lần người dùng nói tiếp sau khi turn đã chốt (ứng viên bị cắt lời): "
        f"{summary.user_resumed}",
    ]
    return "\n".join(lines)


def _mean_breakdown(summary: SessionSummary) -> list[str]:
    """Latency đi đâu: chờ chốt lượt, phần LLM/TTS... (chỉ tính các lượt có số liệu)."""
    parts: list[str] = []
    released = [t.release_secs for t in summary.turns if t.release_secs is not None]
    if released:
        parts.append(f"chốt lượt {sum(released) / len(released):.2f}s")
    responded = [t.response_secs for t in summary.turns if t.response_secs is not None]
    if responded:
        parts.append(f"bot phản hồi {sum(responded) / len(responded):.2f}s")
    for kind in ("stt", "llm", "tts"):
        vals = [t.ttfb[kind] for t in summary.turns if kind in t.ttfb]
        if vals:
            parts.append(f"TTFB {kind.upper()} {sum(vals) / len(vals):.2f}s")
    return parts


def _tool_note(turn: TurnRecord) -> str:
    lines = []
    for call in turn.tool_calls:
        top = call.get("top_question") or "không tìm thấy"
        score = call.get("top_score")
        lines.append(
            f"\n               tool: {call.get('query', '')!r} -> {top[:55]!r}"
            + (f" ({score})" if score is not None else "")
        )
    return "".join(lines)


def _ttfb_note(turn: TurnRecord) -> str:
    bits = []
    if turn.release_secs is not None:
        bits.append(f"chốt lượt {turn.release_secs:.2f}s")
    if turn.response_secs is not None:
        bits.append(f"phản hồi {turn.response_secs:.2f}s")
    bits += [f"{k.upper()} {v:.2f}s" for k, v in turn.ttfb.items()]
    return f"\n               ({'; '.join(bits)})" if bits else ""


def format_turns(summary: SessionSummary, markdown: bool = False) -> str:
    def short(text: str, limit: int = 60) -> str:
        text = " ".join(text.split())
        return text if len(text) <= limit else text[: limit - 1] + "…"

    lines: list[str] = []
    if markdown:
        lines += [
            "| # | STT nghe được | Bot trả lời (tóm tắt) | Latency (s) | Bot bị ngắt |",
            "| --- | --- | --- | ---: | :---: |",
        ]
    for i, turn in enumerate(summary.turns, 1):
        lat = f"{turn.latency:.2f}" if turn.latency is not None else "-"
        flag = "có" if turn.interrupted else "không"
        if markdown:
            cells = [short(turn.user).replace("|", "/"), short(turn.bot).replace("|", "/")]
            lines.append(f"| {i} | {cells[0]} | {cells[1]} | {lat} | {flag} |")
        else:
            lines.append(
                f"{i:>2}. {lat:>5}s  bị ngắt={flag:<5}  user: {short(turn.user, 40)!r}"
                f"\n               bot : {short(turn.bot, 60)!r}"
                f"{_tool_note(turn)}{_ttfb_note(turn)}"
            )
    return "\n".join(lines)


def format_voice_eval(cases: list[EvalCase], summary: SessionSummary) -> str:
    """Bảng ``docs/EVALUATION.md`` mục 2: ghép lượt thứ i trong transcript với câu thứ i của eval.

    Chỉ điền phần máy đọc được (STT, lời bot, latency). Cột "Đúng tài liệu?" để ``TODO``: người
    đánh giá phải tự nghe và đối chiếu với ``knowledge/faq.md``, không để máy tự chấm.
    """

    def cell(text: str, limit: int = 90) -> str:
        text = " ".join(text.split()).replace("|", "/")
        return text if len(text) <= limit else text[: limit - 1] + "…"

    lines = [
        "| # | Câu hỏi (nói) | STT nghe được | Bot trả lời (tóm tắt) | Đúng tài liệu? | Ghi chú |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for i, case in enumerate(cases):
        turn = summary.turns[i] if i < len(summary.turns) else TurnRecord()
        notes = []
        if case.expect is None:
            notes.append("ngoài phạm vi")
        if turn.latency is not None:
            notes.append(f"latency {turn.latency:.2f}s")
        if turn.interrupted:
            notes.append("bot bị ngắt")
        if not turn.user:
            notes.append("không có lượt trong transcript")
        lines.append(
            f"| {i + 1} | {cell(case.question)} | {cell(turn.user) or '-'} | "
            f"{cell(turn.bot) or '-'} | TODO | {', '.join(notes)} |"
        )
    if len(summary.turns) != len(cases):
        lines.append(
            f"\n> Cảnh báo: transcript có {len(summary.turns)} lượt nhưng eval có "
            f"{len(cases)} câu. Kiểm tra lại thứ tự hỏi trước khi dùng bảng này."
        )
    return "\n".join(lines)
