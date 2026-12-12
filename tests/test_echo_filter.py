"""STT trả lại STT_PROMPT khi im lặng: phải bị chặn, câu hỏi thật phải qua."""

from __future__ import annotations

import pytest
from pipecat.frames.frames import TranscriptionFrame
from pipecat.tests.utils import run_test

from voice_agent.echo_filter import build_echo_filter, is_prompt_echo

PROMPT = "Cuộc hội thoại bằng tiếng Việt về bài lab Day 26: hạn nộp, repo, GitHub, commit, API key."


@pytest.mark.parametrize(
    "text",
    [
        PROMPT,  # đúng nguyên văn (quan sát thật ở phiên cd7a738d)
        PROMPT.lower().replace(",", ""),  # khác hoa/thường, dấu câu
        "Cuộc hội thoại bằng tiếng Việt về bài lab Day 26",  # chỉ phần đầu
    ],
)
def test_prompt_echo_is_detected(text):
    assert is_prompt_echo(text, PROMPT)


@pytest.mark.parametrize(
    "text",
    [
        "Hạn nộp bài là khi nào?",
        "Lỡ commit API key lên GitHub thì phải làm sao?",
        "hạn nộp",  # ngắn, trùng một cụm trong prompt nhưng là câu hỏi thật
        "",
    ],
)
def test_real_questions_are_not_echo(text):
    assert not is_prompt_echo(text, PROMPT)


def test_empty_prompt_never_filters():
    assert not is_prompt_echo("bất kỳ câu nào", "")


async def test_filter_drops_echo_but_passes_real_question():
    def frame(text: str) -> TranscriptionFrame:
        return TranscriptionFrame(text=text, user_id="u", timestamp="0")

    flt = build_echo_filter(PROMPT)
    down, _ = await run_test(
        flt,
        frames_to_send=[frame(PROMPT), frame("Hạn nộp bài là khi nào?")],
        expected_down_frames=[TranscriptionFrame],
    )
    assert [f.text for f in down] == ["Hạn nộp bài là khi nào?"]
    assert flt.dropped == 1
