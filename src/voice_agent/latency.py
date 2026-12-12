"""Đo latency từng lượt hội thoại (bài nâng cao C).

Latency của một lượt = từ lúc người dùng **thật sự ngừng nói** đến lúc bot **bắt đầu phát
tiếng**. ``VADUserStoppedSpeakingFrame`` chỉ phát ra sau ``stop_secs`` im lặng, nên mốc ngừng
nói thật là ``timestamp - stop_secs``. Nhờ vậy con số này trùng với định nghĩa trong
``ARCHITECTURE.md`` mục 4 (bấm giờ từ lúc ngừng nói) và có tính cả thời gian chờ của VAD.

Mỗi lượt ghi thêm hai mốc trung gian để biết thời gian đi đâu:

- ``turn_release_secs``: ngừng nói thật → turn được chốt (VAD + smart-turn + STT);
- ``response_secs``: turn được chốt → bot lên tiếng (LLM + tool + TTS);
- ``ttfb``: tổng TTFB của từng service (``stt``, ``llm``, ``tts``) trong lượt. ``llm`` cộng cả hai
  lần gọi khi có tool (lần 1 chọn tool, lần 2 viết câu trả lời).

Hai phần nằm ở hai file:

- ``TurnLatencyObserver`` (file này): observer Pipecat, chỉ đọc frame, không sửa pipeline.
- ``latency_report.py``: thuần Python, đọc transcript JSONL để in thống kê
  (lệnh ``voice-agent latency``), test được không cần mạng hay mic.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any

from pipecat.frames.frames import (
    BotStartedSpeakingFrame,
    BotStoppedSpeakingFrame,
    MetricsFrame,
    UserStoppedSpeakingFrame,
    VADUserStartedSpeakingFrame,
    VADUserStoppedSpeakingFrame,
)
from pipecat.metrics.metrics import TTFBMetricsData
from pipecat.observers.base_observer import BaseObserver, FramePushed

from .latency_report import EVENT_BARGE_IN, EVENT_LATENCY, EVENT_USER_RESUMED, service_kind

Sink = Callable[[str, dict[str, Any]], None]


class TurnLatencyObserver(BaseObserver):
    """Ghi sự kiện ``latency`` / ``barge_in`` / ``user_resumed`` qua ``sink(event, fields)``.

    - ``latency``: một lượt trả lời xong phần "chờ bot".
    - ``barge_in``: người dùng bắt đầu nói **khi bot đang nói** (ngắt lời bot).
    - ``user_resumed``: người dùng nói tiếp **sau khi turn đã chốt nhưng bot chưa lên tiếng**.
      Đây là dấu hiệu bot chốt lượt quá sớm (cắt lời người dùng) → ứng viên để đếm vào cột
      "số lần bị cắt lời", cần người nghe xác nhận lại.
    """

    def __init__(self, sink: Sink, clock: Callable[[], float] = time.time, **kwargs):
        super().__init__(observe_every_push=False, **kwargs)
        self._sink = sink
        self._clock = clock
        self._speech_end: float | None = None  # lúc người dùng thật sự ngừng nói
        self._vad_stop_secs = 0.0
        self._turn_released: float | None = None  # lúc nhận UserStoppedSpeakingFrame
        self._bot_speaking = False
        self._ttfb: dict[str, float] = {}

    async def on_push_frame(self, data: FramePushed):
        self.handle(data.frame)

    def handle(self, frame: object) -> None:
        """Tách khỏi ``on_push_frame`` để test không cần dựng FramePushed."""
        now = self._clock()
        if isinstance(frame, VADUserStartedSpeakingFrame):
            if self._bot_speaking:
                self._sink(EVENT_BARGE_IN, {})
            elif self._turn_released is not None:
                self._sink(EVENT_USER_RESUMED, {})
            # Người dùng nói tiếp thì mốc "ngừng nói" cũ không còn đúng.
            self._speech_end = None
            self._turn_released = None
        elif isinstance(frame, VADUserStoppedSpeakingFrame):
            self._vad_stop_secs = frame.stop_secs
            self._speech_end = frame.timestamp - frame.stop_secs
            self._ttfb = {}  # bắt đầu chu kỳ chờ mới
        elif isinstance(frame, UserStoppedSpeakingFrame):
            self._turn_released = now
        elif isinstance(frame, MetricsFrame):
            self._collect_ttfb(frame)
        elif isinstance(frame, BotStartedSpeakingFrame):
            self._bot_speaking = True
            self._emit_latency(now)
        elif isinstance(frame, BotStoppedSpeakingFrame):
            self._bot_speaking = False

    def _collect_ttfb(self, frame: MetricsFrame) -> None:
        if self._speech_end is None:  # chưa có lượt người dùng đang chờ
            return
        for item in frame.data:
            if isinstance(item, TTFBMetricsData):
                name = service_kind(item.processor)
                self._ttfb[name] = round(self._ttfb.get(name, 0.0) + item.value, 3)

    def _emit_latency(self, now: float) -> None:
        if self._speech_end is None:  # lời chào đầu phiên hoặc bot tự nói: không có lượt người dùng
            return
        fields: dict[str, Any] = {
            "latency_secs": round(now - self._speech_end, 3),
            "vad_stop_secs": round(self._vad_stop_secs, 3),
        }
        if self._turn_released is not None:
            fields["turn_release_secs"] = round(self._turn_released - self._speech_end, 3)
            fields["response_secs"] = round(now - self._turn_released, 3)
        if self._ttfb:
            fields["ttfb"] = dict(self._ttfb)
        self._speech_end = None
        self._turn_released = None
        self._ttfb = {}
        self._sink(EVENT_LATENCY, fields)
