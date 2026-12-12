# Đánh giá end-to-end

Hỏi bằng **giọng nói** toàn bộ câu trong `eval/questions.json` (cấu hình chốt trong
`ARCHITECTURE.md`). Lấy câu STT nghe được và câu bot trả lời từ `logs/transcript-*.jsonl`.

> 👀 Xem bài mẫu đã điền đầy đủ, có sơ đồ và biểu đồ: [`EVALUATION.example.md`](examples/EVALUATION.example.md)

## 1. Retrieval offline

Domain: trợ lý nộp bài Lab Day 26, `knowledge/faq.md` 26 mục, `eval/questions.json` 16 câu
(13 trong phạm vi, 3 ngoài phạm vi). Kết quả dòng cuối của `voice-agent eval` (cấu hình chốt
`KB_MIN_SCORE=0.2`):

```text
Retrieval accuracy: 100% (16/16)
```

**Quá trình đạt được con số này (không phải một lần là xong).** Ba lần chạy đầu dùng bộ 31 câu ban
đầu; sau đó rút còn 16 câu (vẫn ≥ 15, có 3 câu ngoài phạm vi) để đủ thời gian hỏi hết bằng giọng. Cả
hai bộ đều đạt 100% ở cấu hình cuối.

| Lần chạy | Thay đổi | Kết quả |
| --- | --- | ---: |
| 1 | KB và eval viết lần đầu, heading chỉ dùng cách nói "chuẩn" | 74% (23/31, bộ 31 câu) |
| 2 | Thêm từ đồng nghĩa người dùng hay nói vào 8 heading ("ghép nhóm", "phân bổ điểm", "ậm ừ", "copy", "link"...) và đổi 2 câu eval sang cách nói tự nhiên hơn | 97% (30/31, bộ 31 câu) |
| 3 | Sửa va chạm do chính lần 2 gây ra: heading mục gia hạn có chữ "giờ" nên cướp câu "deadline nộp bài là mấy giờ" của mục hạn nộp; đổi sang "bao lâu" và thêm "deadline" vào heading mục hạn nộp | 100% (31/31, bộ 31 câu) |
| 4 | Thêm "push", "đẩy", "bị lộ key" vào heading và đáp án mục lỡ commit API key (phát hiện qua thử bằng văn bản với LLM thật, xem 4.1 mục 4); chạy lại trên bộ 16 câu | **100% (16/16)** |

8 câu trượt ở lần 1 (bộ 31 câu) đều thuộc một loại: người dùng nói từ đồng nghĩa mà heading không có (retrieval
là so khớp từ khoá nên không hiểu "ghép nhóm" ≈ "làm nhóm"). Điều này khớp với cảnh báo trong
README: heading quyết định kết quả tìm kiếm.

**Giới hạn của con số 100%:** KB và eval do cùng một người viết, và heading được chỉnh *sau khi*
thấy câu nào trượt, nên 100% là cận trên lạc quan, không phải ước lượng cho câu hỏi thật của người
dùng. Phép thử độc lập hơn là phần giọng nói ở mục 2, nơi người nói và STT tự chọn cách diễn đạt.

Độ nhạy của ngưỡng `KB_MIN_SCORE` (đo bằng `KB_MIN_SCORE=<giá trị> voice-agent eval`, bộ 16 câu cuối):

| `KB_MIN_SCORE` | 0.10 | 0.15 | **0.20** | 0.25 | 0.30 | 0.40 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Retrieval accuracy | 94% | 94% | **100%** | 94% | 88% | 81% |

Điểm thấp nhất của một câu trong phạm vi là 0,203 ("máy cần cài gì để chạy lab"); điểm cao nhất của
một câu ngoài phạm vi là 0,161 ("kết quả trận bóng đá tối qua"). Ngưỡng 0,2 nằm trong khe này nhưng
phía trong phạm vi rất sát, nên mỗi lần sửa KB phải chạy lại `voice-agent eval`.

## 2. Kết quả bằng giọng nói

Phiên `fad5ca10` (cấu hình chốt: `VAD_STOP_SECS=0.2` + `STT_PROMPT`), nói đúng thứ tự 16 câu của
`eval/questions.json`, mỗi câu một lượt. Hai cột STT và bot
lấy tự động từ `voice-agent latency --eval`; cột *Đúng tài liệu?* do người đánh giá đối chiếu với
`knowledge/faq.md`: ✅ đúng · ⚠️ đúng một phần · ❌ sai · 🚫 từ chối đúng.

| # | Câu hỏi (nói) | STT nghe được | Bot trả lời (tóm tắt) | Đúng tài liệu? | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| 1 | cho mình hỏi bài lab ngày 26 làm về cái gì vậy | Cho mình hỏi bài lab ngày 26 Làm về cái gì vậy? | Bài lab Day 26 là bài lab Multimodal 2, xây dựng một voice agent hỏi đáp bằng tiếng Việt … | ✅ | latency 4.65s |
| 2 | đi làm một mình hay ghép nhóm được không | Đi làm một mình hay ghép nhóm được không? | Bạn có thể làm cá nhân hoặc nhóm từ 2 đến 3 người. Nhóm chỉ dùng một repo của trưởng nhóm… | ✅ | latency 4.63s |
| 3 | deadline nộp bài là mấy giờ | Hết line nộp bài là mấy giờ? | Hạn nộp bài là 23 giờ 59 phút ngày làm lab, theo giờ Việt Nam. Bạn cần nộp trước thời gia… | ✅ | latency 4.30s, STT nghe "Hết line" thay "deadline" nhưng LLM vẫn hiểu và tra đúng mục |
| 4 | nộp trễ thì coach cho thêm bao lâu | Nộp trễ thì quát cho bao? Lâu. | Coach có thể gia hạn nộp bài tối đa 48 giờ so với hạn ban đầu. Nếu nộp trễ sau thời gian … | ✅ | latency 5.47s, STT nghe sai nặng ("quát cho bao? Lâu"); lượt này bot không gọi tool, trả lời đúng nhờ kết quả tra ở lượt 3 còn trong ngữ cảnh |
| 5 | nop link repo len dau | Nộp link repo lên đâu? | Bạn cần nộp link repo GitHub lên LMS, mỗi cá nhân tự nộp dù làm nhóm hay cá nhân. Các thà… | ✅ | latency 5.82s |
| 6 | tên repo của em phải viết theo mẫu nào | Tên repo của em phải viết theo mẫu nào? | Tên repo cá nhân phải theo mẫu gồm K5, lớp L3A hoặc L3B, Track3, Day26, họ tên không dấu,… | ✅ | latency 5.01s |
| 7 | video demo phải có những tình huống nào | Video demo phải có những tình huống nào? | Video demo dài 1 đến 2 phút, quay màn hình có tiếng và phải có ba tình huống: một câu hỏi… | ✅ | latency 5.73s |
| 8 | phân bổ điểm của bài này thế nào | Phần volume của bài này thế nào? | Xin lỗi, mình chưa có thông tin này trong tài liệu. Bạn có thể hỏi về hạn nộp, tên repo, … | ❌ | latency 4.30s, STT nghe "phần volume" thay "phân bổ điểm" → truy vấn "volume" không tìm thấy → từ chối nhầm (lỗi STT) |
| 9 | làm bài nâng cao thì được cộng mấy điểm | Làm bài nâng cao thì được cộng mấy điểm? | Làm ít nhất một bài nâng cao có code, test mới và số liệu trước sau sẽ được tối đa 10 điể… | ✅ | latency 4.60s |
| 10 | nhờ AI tạo giúp số liệu độ trễ được không | Nhờ AI tạo giúp số liệu độ trễ được không? | Không được dùng AI để tạo số liệu độ trễ hay transcript, bạn phải đo thật từ các lần chạy… | ✅ | latency 4.54s |
| 11 | em lỡ đẩy api key lên github rồi | Em lỡ đẩy API key lên GitHub rồi. | Nếu lỡ đẩy API key lên GitHub thì bạn phải thu hồi key đó ngay trên trang nhà cung cấp vì… | ✅ | latency 4.21s |
| 12 | bot nghe tiếng loa rồi tự dừng | Bỏt nghe tiếng loa rồi tự dưng | Xin lỗi, mình chỉ hỗ trợ về quy định, cách nộp và cách chấm điểm của bài lab này thôi. Bạ… | ❌ | latency 3.82s, STT nghe méo ("Bỏt... tự dưng"); bot không gọi tool mà tự từ chối vì tưởng ngoài phạm vi (lỗi STT + prompt, đã sửa prompt) |
| 13 | máy cần cài gì để chạy lab | Máy cần cài gì để chạy lab? | Bài lab có 5 checkpoint, trong đó checkpoint 1 là cài đặt và chạy baseline mất khoảng 30 … | ❌ | latency 4.12s, truy vấn "cài đặt" chỉ tìm ra mục checkpoint nên bot trả lời sai mục, không nói Python/Chrome/key (lỗi retrieval, đã sửa heading) |
| 14 | giá vàng hôm nay bao nhiêu | Giá vàng hôm nay bao nhiêu? | Xin lỗi, mình chỉ hỗ trợ về quy định, cách nộp và cách chấm điểm của bài lab này thôi. Bạ… | 🚫 | ngoài phạm vi, latency 3.17s, bot không gọi tool mà từ chối luôn; kết quả đúng |
| 15 | kết quả trận bóng đá tối qua | Kết quả trận bóng tối qua. | Xin lỗi, mình chỉ hỗ trợ về quy định, cách nộp và cách chấm điểm của bài lab này thôi. Bạ… | 🚫 | ngoài phạm vi, latency 2.99s, STT bỏ chữ "đá" nhưng vẫn từ chối đúng |
| 16 | học phí kỳ sau là bao nhiêu | Học phí kỳ sau là bao nhiêu? | Xin lỗi, mình chỉ hỗ trợ về quy định, cách nộp và cách chấm điểm của bài lab này thôi. Bạ… | 🚫 | ngoài phạm vi, latency 3.29s |

## 3. Tổng hợp

| Chỉ số | Giá trị |
| --- | --- |
| Trả lời đúng tài liệu (trong phạm vi) | 10 / 13 |
| Từ chối đúng (ngoài phạm vi) | 3 / 3 |
| Câu bịa thông tin | 0 (3 câu sai đều là từ chối nhầm hoặc trả lời sai mục, không có thông tin ngoài tài liệu) |
| Lỗi STT (nghe sai làm hỏng câu trả lời) | 2 (#8, #12); thêm 2 lượt nghe sai nhưng vẫn đúng (#3, #4) |
| Latency trung bình (s) | 4.42 (p50 4.30, p90 5.73; 16/16 lượt đo được) |

## 4. Phân tích lỗi

### 4.1. Lỗi retrieval đã gặp và đã sửa (đo bằng `voice-agent eval`, offline)

1. **Thiếu từ đồng nghĩa trong heading (retrieval)**: 8/31 câu (bộ ban đầu) trượt ở lần chạy đầu, ví dụ
   "đi làm một mình hay ghép nhóm được không" không khớp mục "Làm bài cá nhân hay làm nhóm?" vì
   "một mình", "hay" là từ dừng còn "ghép" không có trong KB. *Đã sửa:* thêm cách nói tự nhiên vào
   heading. *Hạn chế còn lại:* cách này không mở rộng được; đề xuất bài nâng cao A (embedding).
2. **Heading tranh điểm nhau (retrieval)**: sau khi thêm "bao nhiêu giờ" vào mục gia hạn, câu
   "deadline nộp bài là mấy giờ" bị trả về mục gia hạn thay vì mục hạn nộp. Sửa một chỗ làm hỏng chỗ
   khác, và chỉ phát hiện nhờ chạy lại toàn bộ eval. *Đã sửa:* đổi từ trong heading mục gia hạn.
3. **Điểm câu hợp lệ sát ngưỡng (retrieval/cấu hình)**: câu "máy cần cài gì để chạy lab" chỉ đạt
   0,203 so với ngưỡng 0,2. Chỉ cần thêm vài mục KB làm đổi IDF là có thể rơi xuống dưới ngưỡng và bị
   từ chối nhầm. *Đề xuất:* giữ `voice-agent eval` trong CI (đã có) và theo dõi điểm thấp nhất.

4. **LLM bỏ qua tool và trả lời bằng kiến thức riêng (prompt)**: khi chạy thử vòng LLM + tool
   bằng văn bản (cùng system prompt, cùng tool, model `gpt-4.1-mini`; đây là mô phỏng để dò lỗi sớm,
   **không phải** kết quả đánh giá bằng giọng ở mục 2), câu "lỡ đẩy key lên github thì sao" không gọi
   `search_knowledge` và bot khuyên dùng `git filter-branch` hoặc BFG, trong khi tài liệu chỉ nói
   thu hồi key. Nguyên nhân: quy tắc 3 chỉ bắt gọi tool với "câu hỏi về kiến thức", nên câu kể sự cố
   bị coi là xin lời khuyên chung. *Đã sửa:* quy tắc 3 trong `prompts.py` đổi thành "mọi câu trừ chào
   hỏi, cảm ơn, tạm biệt, kể cả kể sự cố hay xin lời khuyên, đều phải gọi tool và không dùng kiến thức
   ngoài tài liệu". Chạy lại 8 câu × 3 lần: tool được gọi ở mọi câu hỏi, chỉ lời chào là không gọi.
   Chưa kiểm tra lại bằng giọng; mục 2 là phép thử chính thức.
5. **Cùng câu hỏi, tool gọi rồi vẫn "không có thông tin" (retrieval)**: sau sửa lỗi 4, câu "lỡ đẩy key
   lên github thì sao" gọi tool nhưng bị từ chối 3/3 lần, vì mục tương ứng chỉ có chữ "commit" trong
   heading. Trước đó nó "đúng" chỉ vì LLM tự bịa; sửa prompt làm lộ lỗi retrieval bị che. *Đã sửa:*
   thêm "push", "đẩy", "bị lộ key" vào heading và đáp án; 4 cách nói khác nhau đều trả về đúng mục
   (điểm 0,38 đến 0,76). Bài học: eval retrieval offline không thay được việc thử với LLM thật.

6. **Từ chối nhầm câu trong phạm vi vì LLM thêm "Day 26" vào truy vấn (retrieval + tool)**: ở phiên
   tuning #1 (`dd8b7f4a`), câu "Cho mình hỏi bài lab chấm bao nhiêu điểm?" được STT nghe đúng 100%
   nhưng bot trả lời "chưa có thông tin cụ thể về thang điểm" (cùng câu này ở baseline thì đúng).
   Thử lại offline với các truy vấn LLM có thể viết ra: "thang điểm bài Lab Day 26" trả về mục
   "Bài lab Day 26 là gì?" ở hạng 1 (0,60), còn mục thang điểm chỉ đạt 0,23, "cách tính điểm bài Lab
   Day 26" thậm chí không có mục thang điểm trong kết quả. Nguyên nhân: tên bot chứa "Lab Day 26" nên
   LLM tự thêm vào truy vấn; các cụm "bài lab", "Day 26" nằm trong heading của đúng một mục nên được
   trọng số IDF cao, áp đảo từ khoá thật ("điểm"). Đổi heading không giúp (thử: eval tụt xuống 94%).
   *Đã sửa:* mô tả tham số `query` của tool cấm đưa "Day 26"/tên bài lab vào truy vấn. Thử bằng văn bản
   với `gpt-4.1-mini`, 5 câu × 3 lần: LLM viết truy vấn "thang điểm", "hạn nộp", "tên repo", "video
   demo", "commit API key"; 0/15 lần từ chối nhầm (mô phỏng, chưa thử lại bằng giọng).
   *Còn lại:* cách này dựa vào LLM tuân thủ; sửa chắc hơn là coi từ phổ biến của domain như từ dừng
   hoặc dùng embedding (bài nâng cao A).

7. **Mục đúng chỉ đứng hạng 2 (retrieval)**: ở phiên `2d688b62`, truy vấn "thang điểm" trả về mục "Những
   lỗi nào bị trừ điểm?" ở hạng 1 (điểm 0,203, sát ngưỡng 0,2) và mục thang điểm ở hạng 2; bot vẫn trả lời
   đúng nhờ `KB_TOP_K=3` đưa cả hai cho LLM, nhưng đó là may mắn. *Đã sửa:* thêm "thang điểm" vào heading
   mục chấm điểm; các truy vấn "thang điểm", "hạn nộp", "tên repo", "video demo", "điểm bonus", "trừ
   điểm" đều trả đúng mục ở hạng 1 (điểm 1,00). Chưa thử lại bằng giọng.

8. **LLM tự từ chối mà không gọi tool (prompt)**: ở phiên `fad5ca10`, câu #12 (STT méo "Bỏt nghe tiếng loa
   rồi tự dưng") được bot từ chối ngay, không có lệnh gọi `search_knowledge` nào, dù KB có mục này. Cả 3 câu
   ngoài phạm vi (#14 đến #16) cũng không qua tool. Nguyên nhân: persona viết "câu hỏi khác thì từ chối",
   LLM tự phán đoán phạm vi thay vì để tool quyết định. *Đã sửa:* `prompts.py` quy tắc 3 thêm "không tự kết
   luận câu hỏi ngoài phạm vi, chỉ từ chối sau khi tool trả found=false"; persona trong `.env.example` đổi
   theo. Thử bằng văn bản 6 câu × 3 lần: tool được gọi 18/18 lần; còn lại 2/3 lần từ chối khi STT méo như #12
   và 3/3 khi STT nghe sai hẳn ("volume"), đó là giới hạn của STT.
9. **Truy vấn quá chung chỉ tìm ra mục sai (retrieval)**: câu #13 "Máy cần cài gì để chạy lab?" được LLM viết
   thành "cài đặt", chỉ khớp mục checkpoint (có chữ "cài đặt"), còn mục "Cần chuẩn bị gì để chạy bài lab?"
   không có từ "cài" trong heading (điểm 0,203 sát ngưỡng đã báo ở 4.1 mục 3). *Đã sửa:* heading thành "Cần
   chuẩn bị gì, cài đặt gì, cài gì để chạy bài lab?"; "cài đặt" và "cài gì" giờ trả đúng mục ở hạng 1 (1,00);
   thử bằng văn bản 3/3 lần trả lời đúng (Python 3.11, Chrome/Edge, OpenAI key). Chưa thử lại bằng giọng.

### 4.2. Lỗi từ phiên nói bằng giọng

1. **STT trả về chữ Thái/Lào (STT)**: 5/26 lượt người dùng qua 6 phiên đầu cho ra chữ không phải tiếng
   Việt, ví dụ `"Leu komit. ไปแปะกีเลนกิทฮับที่ไฟล์รามเซา?"` (câu "Lỡ commit API key...") và
   `"ແຫນບໄມ້ລາຄາຄີ່ໃດ?"`; câu "Lỡ commit API key lên GitHub..." bị ở 3 phiên liên tiếp. Hậu quả: bot từ chối
   "chưa có thông tin" (không bịa, nhưng sai). *Đã sửa:* thêm `STT_PROMPT` gợi ý ngữ cảnh tiếng Việt (thí
   nghiệm #2): 0/10 lượt thật bị lỗi sau đó (`2d688b62`, `cd7a738d`). Mẫu nhỏ, một người nói, nên chưa phải
   bằng chứng chắc; cần xem lại ở phiên đánh giá 16 câu.
2. **STT đọc lại chính prompt (STT)**: tác dụng phụ của `STT_PROMPT`. Ở phiên `cd7a738d`, 2 lượt người dùng có
   nội dung đúng bằng nguyên văn prompt ("Cuộc hội thoại bằng tiếng Việt về bài lab Day 26: hạn nộp, repo...")
   chứ không phải lời nói; LLM nhận đó làm câu hỏi và gọi `search_knowledge` 7 lần liền. *Đã sửa:*
   `echo_filter.py` bỏ transcription trùng prompt, có test (`tests/test_echo_filter.py`). Chưa thử lại bằng giọng.
3. **Bot từ chối nhầm vì truy vấn có "Day 26" (retrieval/tool)**: xem 4.1 mục 6; thấy ở phiên `dd8b7f4a`.
4. **Lượt đầu chậm ở 3 phiên tuning (khởi động nguội?)**: lượt 1 là lượt chậm nhất ở cả 3 phiên tuning (5.50 s,
   7.53 s, 6.92 s so với trung bình 4.3 đến 5.4 s của các lượt sau), nhưng không lặp lại ở phiên đánh giá
   (4.65 s, xếp 6/16). Chưa kết luận được nguyên nhân; có thể là dao động mạng.

**Từ phiên đánh giá 16 câu (`fad5ca10`):** 3 lỗi (#8, #12, #13 trong bảng mục 2), phân loại:

| Lỗi | Nguyên nhân | Đã sửa? |
| --- | --- | --- |
| #8 "phân bổ điểm" → STT nghe "phần volume" → từ chối nhầm | STT (nghe sai hẳn) | Chưa; `STT_PROMPT` chưa có từ "phân bổ điểm". Đề xuất thêm từ khoá vào prompt hoặc đổi STT sang Deepgram `nova-3` |
| #12 STT méo, bot không gọi tool và từ chối | STT + prompt | Prompt: có (4.1 mục 8); STT: chưa |
| #13 "cài gì để chạy lab" → sai mục | Retrieval (heading thiếu từ "cài") | Có (4.1 mục 9) |

Ngoài ra có 2 lượt STT nghe sai nặng nhưng vẫn ra đúng nhờ LLM tự suy: "Hết line nộp bài" (deadline) và
"Nộp trễ thì quát cho bao? Lâu" (coach cho thêm bao lâu). Lỗi STT là nguồn lỗi lớn nhất của cả phiên: 2/3
lỗi sai và 4 lượt nghe sai (tên riêng tiếng Anh như "deadline", "coach" và cụm ít gặp). Đợt sửa sau phiên này
(4.1 mục 8, 9) chưa được đo lại bằng giọng. **Im lặng 30 giây cuối phiên:** transcript không có dòng nào thêm
sau lượt 16: bot không tự nói và không có lượt người dùng giả (kể cả echo `STT_PROMPT`).

## 5. Bài nâng cao C: đo latency tự động, trước và sau

Code: `src/voice_agent/latency.py` (observer), `src/voice_agent/latency_report.py` (thống kê),
lệnh `voice-agent latency`; test: `tests/test_latency.py`; mô tả: `ARCHITECTURE.md` mục 7.

- **Trước:** latency lấy bằng đồng hồ bấm giờ tay hoặc đọc TTFB trong log terminal.
- **Sau:** observer đo từ lúc ngừng nói thật đến lúc bot lên tiếng và ghi vào transcript; lệnh
  `voice-agent latency` in từng lượt, trung bình, p50, p90, số lần ngắt lời.

So sánh trên **cùng một phiên** baseline `5ccd191d` (6 câu, cấu hình `.env.example`):

- **Trước:** ước lượng latency bằng cách cộng TTFB của STT, LLM, TTS như trong log terminal. Cách
  này bỏ sót thời gian VAD chờ im lặng, thời gian chốt lượt và đệm âm thanh. (Không dùng đồng hồ bấm
  tay vì sai số lớn và không tái lập được; TTFB lấy từ cùng frame metrics Pipecat in ra log.)
- **Sau:** observer đo từ lúc ngừng nói thật đến lúc bot lên tiếng.

| Lượt | Tổng TTFB STT+LLM+TTS (s) | Observer (s) | Chênh (s) |
| ---: | ---: | ---: | ---: |
| 1 | 4.62 | 5.50 | 0.88 |
| 2 | 3.52 | 4.76 | 1.24 |
| 3 | 4.04 | 5.00 | 0.96 |
| 4 | 3.15 | 4.49 | 1.34 |
| 5 | 2.99 | 4.02 | 1.03 |
| 6 | 2.72 | 3.28 | 0.56 |
| **Trung bình** | **3.51** | **4.51** | **1.00** |

| Chỉ số từ `voice-agent latency` (baseline) | Giá trị |
| --- | --- |
| Latency p50 (s) | 4.49 |
| Latency p90 (s) | 5.50 |
| Số lần ngắt lời bot (`barge_in`) | 0 |
| Số lần người dùng nói tiếp sau khi lượt đã chốt (`user_resumed`) | 0 |
| Trung bình mỗi lượt | chốt lượt 1.36 s, bot phản hồi 3.15 s (STT 1.36 s, LLM 1.52 s, TTS 0.62 s) |

**Nhận xét:** cộng TTFB trong log cho 3,51 s, còn người dùng thực sự phải chờ 4,51 s: chênh trung
bình 1,00 s (0,56 đến 1,34 s) không nằm trong TTFB của service nào, gồm thời gian VAD chờ im lặng
(0,2 s), smart-turn, truyền mạng và đệm âm thanh. Nếu chỉ nhìn log thì đánh giá thấp latency
khoảng 22%. Observer cũng cho thấy nút cổ chai là STT (1,36 s) và LLM (1,52 s, gọi 2 lần vì có
tool), không phải VAD: điều chỉnh `VAD_STOP_SECS` từ 0,2 lên 0,6 sẽ cộng thêm thời gian chờ chứ
không giảm được phần nào trong 4,5 s này.
