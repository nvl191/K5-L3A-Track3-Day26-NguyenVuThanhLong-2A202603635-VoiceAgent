# Báo cáo nộp bài

## Người nộp

- Họ tên và MSSV (hoặc tên nhóm): Nguyễn Vũ Thành Long — 2A202603635 (làm cá nhân)
- Lớp (L3A / L3B): L3A
- Domain đã chọn: Trợ lý nộp bài Lab Day 26 — hỏi đáp bằng giọng nói về hạn nộp, đặt tên repo,
  video demo, thang điểm, điểm trừ và quy định dùng AI của chính bài lab này (26 mục trong
  `knowledge/faq.md`)

## Video demo

Dài 1–2 phút, có đủ: một câu trả lời đúng, một câu ngoài phạm vi bị từ chối, một lần ngắt lời bot.
Đặt quyền *Bất kỳ ai có đường liên kết đều xem được*.

Link video: https://drive.google.com/file/d/1jKzHoRhwtFeJh5SESHE53-DzP-ioxLPP/view?usp=sharing

## Bài nâng cao

Bài C — đo latency tự động: `src/voice_agent/latency.py`, `src/voice_agent/latency_report.py`, lệnh
`voice-agent latency`, test `tests/test_latency.py`. Mô tả ở `ARCHITECTURE.md` mục 7, số liệu
trước/sau ở `docs/EVALUATION.md` mục 5.

## Khai báo sử dụng AI

| Công cụ | Dùng cho phần nào |
| --- | --- |
| Claude Code (Claude Sonnet 5.5) | Viết `knowledge/faq.md` và `eval/questions.json` từ các tài liệu của lab; viết code và test cho bài nâng cao C (`latency.py`, `latency_report.py`, lệnh `voice-agent latency`, `tests/test_latency.py`); soạn khung và phần văn bản của `ARCHITECTURE.md`, `docs/EVALUATION.md`; chạy `ruff`, `pytest`, `voice-agent eval` để kiểm tra |

Số liệu latency, transcript và kết quả đánh giá bằng giọng nói (`ARCHITECTURE.md` mục 4, `docs/EVALUATION.md`
mục 2, 3, 5) do tôi tự đo từ các phiên chạy thật; AI không tạo ra các số liệu này. Tôi đã đọc và
giải thích được toàn bộ phần mình nộp.
