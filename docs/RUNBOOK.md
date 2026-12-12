# Runbook rút gọn: những bước chỉ người nộp bài làm được

Code, knowledge base, bộ eval 16 câu, test và khung tài liệu đã xong; phiên baseline #0 đã đo
(transcript `5ccd191d`). Còn lại là phần **bắt buộc đo thật** (theo `RULES.md`, AI không được tạo số
liệu). Xong có thể xoá file này. Theo dõi tiến độ: `voice-agent submission-check`.

Mỗi lần mở terminal mới:

```bash
cd /Applications/NVLong/VinAI/LAB/Code/day26/K5-L3A-Track3-Day26-NguyenVuThanhLong-2A202603635-VoiceAgent
source .venv/bin/activate
```

Cách một phiên: sửa `.env` (nếu cần) → `voice-agent run` → mở <http://localhost:7860/client> → Connect
→ nói → Disconnect → Ctrl+C → `voice-agent latency`. Đeo tai nghe.

## Phiên A — tuning #1: `VAD_STOP_SECS=0.6` (3 phút)

Trong `.env` sửa `VAD_STOP_SECS=0.2` thành `VAD_STOP_SECS=0.6`. Nói đúng 6 câu, mỗi câu chờ bot nói xong:

1. "Hạn nộp bài là khi nào?"
2. "Tên repo của mình phải đặt theo mẫu nào?"
3. "Video demo cần quay những gì?"
4. "Ờ... cho mình hỏi... bài lab chấm bao nhiêu điểm?" (cố ý ngập ngừng)
5. "Lỡ commit API key lên GitHub thì phải làm sao?"
6. "Giá vàng hôm nay bao nhiêu?"

Dán output của `voice-agent latency` cho trợ lý (hoặc tự điền dòng #1 bảng `ARCHITECTURE.md` mục 4).

## Phiên B — tuning #2: `STT_PROMPT` (3 phút)

Trong `.env`: đặt lại `VAD_STOP_SECS=0.2` và thêm/sửa dòng

```env
STT_PROMPT=Cuộc hội thoại bằng tiếng Việt về bài lab Day 26: hạn nộp, repo, GitHub, commit, API key, video demo, điểm bonus.
```

Nói lại đúng 6 câu trên, rồi `voice-agent latency`. Xem câu 5 có còn bị STT trả chữ Thái không.

## Chốt cấu hình

Chọn một trong 3 cấu hình (baseline, #1, #2) làm cấu hình cuối, **dùng đúng cấu hình đã đo**, không
trộn. Đặt giá trị tương ứng vào `.env`, rồi điền kết luận (chọn cái nào, vì sao, đánh đổi bao nhiêu giây)
và hai ô `VAD_STOP_SECS=TODO`, `STT_PROMPT=TODO` ở bảng mục 2 của `ARCHITECTURE.md`; mục 6 điền trình
duyệt và loại mạng.

## Phiên C — đánh giá 16 câu bằng giọng (7 phút)

Cấu hình đã chốt. Nói lần lượt 16 câu trong `eval/questions.json` đúng thứ tự (nói tự nhiên, không cần
đọc y nguyên chữ). **Cuối phiên, im lặng 30 giây** rồi mới Disconnect (để điền dòng "Người dùng im
lặng lâu" ở `ARCHITECTURE.md` mục 5: bot có tự nói gì không). Sau đó:

```bash
voice-agent latency --eval
```

Dán bảng in ra thay bảng mục 2 của `docs/EVALUATION.md`, rồi thay mỗi chữ `TODO` ở cột "Đúng tài
liệu?" bằng ✅ / ⚠️ / ❌ / 🚫. Điền mục 3 (tổng hợp) và mục 4.2 (3 lỗi từ phiên giọng, ghi đúng như
đã xảy ra). Dán output cho trợ lý nếu muốn nhờ viết giúp.

## Video demo (5 phút, quay một lượt)

Quay màn hình có tiếng bot, 1 đến 2 phút, cấu hình đã chốt (loa ngoài, phòng yên tĩnh): hỏi "Hạn
nộp bài là khi nào?" → hỏi "Giá vàng hôm nay bao nhiêu?" (bị từ chối) → hỏi "Video demo cần quay những
gì?" và nói chen vào lúc bot đang trả lời. Tải lên Google Drive, đặt "Bất kỳ ai có đường liên kết", dán
link `https://drive.google.com/file/d/...` vào `report/README.md`, mở thử bằng cửa sổ ẩn danh.

## Nộp

```bash
ruff check . && pytest -q
voice-agent submission-check      # phải báo "Sẵn sàng nộp bài."
git status                        # không được có .env hay logs/
```

Commit, `git push`, đợi workflow `quality` xanh trên tab Actions, rồi nộp link repo lên LMS trước
23h59 (GMT+7).
