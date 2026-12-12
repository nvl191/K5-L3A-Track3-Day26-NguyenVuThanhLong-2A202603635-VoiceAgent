"""Chặn STT trả lại nguyên văn ``STT_PROMPT`` làm lời người dùng.

Khi âm thanh im lặng hoặc nhiễu, STT có prompt đôi khi "đọc lại" prompt như thể người dùng vừa nói
(quan sát thật: phiên ``cd7a738d``, câu "Cuộc hội thoại bằng tiếng Việt về bài lab Day 26: ..."
được gửi cho LLM, kéo theo 7 lần gọi tool vô nghĩa). Bộ lọc này bỏ các transcription trùng prompt.
"""

from __future__ import annotations

from .knowledge import normalize


def is_prompt_echo(text: str, prompt: str) -> bool:
    """Đúng nếu ``text`` là prompt (hoặc phần đầu/phần lớn của nó). Câu hỏi thật không bị loại.

    So sánh sau khi bỏ dấu và dấu câu. Đoạn trích ngắn (dưới 4 từ) không bị coi là echo để tránh
    loại nhầm câu hỏi thật như "hạn nộp".
    """
    t, p = normalize(text), normalize(prompt)
    if not t or not p:
        return False
    if t == p:
        return True
    return len(t.split()) >= 4 and (t in p or p in t)


def build_echo_filter(prompt: str):
    """Trả về FrameProcessor bỏ TranscriptionFrame trùng ``prompt`` (import Pipecat khi gọi)."""
    from pipecat.frames.frames import InterimTranscriptionFrame, TranscriptionFrame
    from pipecat.processors.frame_processor import FrameDirection, FrameProcessor

    class PromptEchoFilter(FrameProcessor):
        dropped = 0

        async def process_frame(self, frame, direction: FrameDirection):
            await super().process_frame(frame, direction)
            if isinstance(frame, (TranscriptionFrame, InterimTranscriptionFrame)) and (
                is_prompt_echo(frame.text, prompt)
            ):
                self.dropped += 1
                return
            await self.push_frame(frame, direction)

    return PromptEchoFilter()
