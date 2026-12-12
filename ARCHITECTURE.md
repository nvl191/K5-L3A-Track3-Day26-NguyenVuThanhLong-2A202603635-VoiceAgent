# Voice Agent Architecture Record

Team cập nhật tài liệu này cùng source. Ghi quyết định kiểm chứng được (số liệu, file, lệnh),
không ghi API key. `voice-agent submission-check` fail nếu còn chữ `TODO`.

> 👀 Xem bài mẫu đã điền đầy đủ, có sơ đồ và biểu đồ: [`ARCHITECTURE.example.md`](docs/examples/ARCHITECTURE.example.md)

## 1. System overview

**Domain:** trợ lý hỏi đáp bằng giọng nói về **quy định, cách nộp và cách chấm điểm của chính bài lab
Day 26** (hạn nộp, đặt tên repo, video demo, thang điểm, điểm trừ, quy định dùng AI, xử lý sự cố khi
chạy agent). Nguồn kiến thức: `README.md`, `RUBRIC.md`, `RULES.md`, `SUBMISSION.md`,
`CHECKPOINTS.md` của bài lab, viết lại thành 26 mục hỏi đáp trong `knowledge/faq.md`.

**Người dùng mục tiêu:** sinh viên đang làm lab, vừa gõ lệnh vừa hỏi nhanh "nộp cái này ở đâu?"
mà không phải mở lại tài liệu.

**Phạm vi trả lời:** thông tin có trong 26 mục của `knowledge/faq.md`. **Ngoài phạm vi:** mọi chủ
đề khác (giá vàng, thời tiết, học phí, điểm của từng cá nhân, hướng dẫn cài Python...) → agent
từ chối lịch sự và gợi ý hỏi về hạn nộp, tên repo, video demo hoặc thang điểm.

```mermaid
flowchart LR
    U(["🧑 Sinh viên"]) -->|giọng nói| WIN["WebRTC<br/>(SmallWebRTC, localhost:7860)"]
    WIN --> VAD["Silero VAD<br/>stop_secs · confidence"]
    VAD --> STT["OpenAI STT<br/>gpt-4o-transcribe · vi"]
    STT --> UA["User aggregator<br/>(chốt lượt nói)"]
    UA --> LLM["OpenAI LLM<br/>gpt-4.1-mini"]
    LLM <-->|"search_knowledge(query)"| KB[("📚 knowledge/faq.md<br/>26 mục")]
    LLM --> TTS["OpenAI TTS<br/>gpt-realtime-2.1-mini · marin"]
    TTS --> WOUT["WebRTC"] -->|giọng nói| U
    UA -.->|lời user| LOG[("📝 logs/transcript-*.jsonl")]
    TTS -.->|lời bot + interrupted| LOG
    OBS["TurnLatencyObserver<br/>(đọc frame, không sửa pipeline)"] -.->|latency, barge_in| LOG

    classDef io fill:#e3f2fd,stroke:#1e88e5,color:#0d47a1
    classDef ai fill:#ede7f6,stroke:#5e35b1,color:#311b92
    classDef data fill:#fff8e1,stroke:#f9a825,color:#5d4037
    class WIN,WOUT io
    class VAD,STT,UA,LLM,TTS,OBS ai
    class KB,LOG data
```

Thứ tự processor trong `src/voice_agent/bot.py`:
`transport.input → STT → [PromptEchoFilter, nếu có STT_PROMPT] → user_aggregator → LLM → TTS → transport.output → assistant_aggregator`.
Transcript được ghi bởi hai event handler (`on_user_turn_stopped`, `on_assistant_turn_stopped`);
`TurnLatencyObserver` (`src/voice_agent/latency.py`, bài nâng cao C) ghi thêm latency từng lượt
và sự kiện ngắt lời vào cùng file JSONL.

## 2. Thành phần và cấu hình chốt

Cột *Tham số chính* ghi giá trị của **cấu hình cuối** (thí nghiệm #2 ở mục 4: baseline `.env.example`
cộng `STT_PROMPT`). `.env` dùng để đo và quay video phải khớp bảng này.

| Thành phần | Provider / model | Tham số chính | Lý do chọn |
| --- | --- | --- | --- |
| STT | OpenAI `gpt-4o-transcribe` | `AGENT_LANGUAGE=vi`, `STT_PROMPT="Cuộc hội thoại bằng tiếng Việt về bài lab Day 26: ..."` (đầy đủ ở mục 4 #2) | Chỉ cần một API key; hỗ trợ tiếng Việt; là cấu hình mặc định của starter. Chưa so sánh với Deepgram (ngoài 3 thí nghiệm ở mục 4). `STT_PROMPT` giảm lỗi STT trả chữ Thái/Lào (mục 4 #2); có bộ lọc `echo_filter.py` chặn việc STT đọc lại prompt |
| LLM | OpenAI `gpt-4.1-mini` | `LLM_TEMPERATURE=0.3`, `LLM_MAX_TOKENS=300` | Model nhỏ ra token đầu nhanh; temperature thấp để bám tài liệu. Câu trả lời giới hạn 3 câu ngắn bằng prompt nên `max_tokens` giữ mặc định, không đưa vào thí nghiệm |
| TTS | OpenAI `gpt-realtime-2.1-mini` | `TTS_VOICE=marin`, `TTS_SPEED=1.0` | Streaming nên phát âm thanh ngay khi có câu đầu; giọng `marin` là mặc định, đọc được tiếng Việt |
| VAD / turn-taking | Silero VAD | `VAD_STOP_SECS=0.2`, `VAD_CONFIDENCE=0.7`, `ALLOW_INTERRUPTIONS=true` | Giữ `stop_secs=0.2`: thử 0.6 chỉ chậm thêm 1.24 s mà không giảm bị cắt lời (mục 4). Cho phép ngắt lời vì video demo bắt buộc có một lần ngắt |
| Knowledge base | `knowledge/faq.md`, 26 mục, từ 5 file tài liệu của lab | `KB_TOP_K=3`, `KB_MIN_SCORE=0.2` | Ngưỡng 0,2 nằm giữa hai nhóm điểm đo được: câu trong phạm vi thấp nhất 0,203, câu ngoài phạm vi cao nhất 0,161 (xem mục 3) |

## 3. Grounding và an toàn

```mermaid
flowchart TD
    Q["Câu hỏi đã nhận dạng"] --> C{"Chào hỏi /<br/>cảm ơn / tạm biệt?"}
    C -->|có| R1["Trả lời tự nhiên<br/>không gọi tool"]
    C -->|không| A{"Nghe rõ,<br/>không mơ hồ?"}
    A -->|không| R4["Hỏi lại một câu ngắn"]
    A -->|có| S["search_knowledge(query)"]
    S --> F{"found?"}
    F -->|true| R2["Trả lời ≤ 3 câu<br/>chỉ từ results"]
    F -->|false| R3["'Xin lỗi, mình chưa có<br/>thông tin này' + gợi ý chủ đề"]

    classDef ok fill:#e8f5e9,stroke:#43a047,color:#1b5e20
    classDef no fill:#ffebee,stroke:#e53935,color:#b71c1c
    classDef gate fill:#fff3e0,stroke:#fb8c00,color:#e65100
    class R1,R2,R4 ok
    class R3 no
    class C,F,A gate
```

Các lớp chống bịa, theo thứ tự từ cứng đến mềm:

1. **Ngưỡng điểm ở tầng code** (`tools.search_knowledge`): điểm < `KB_MIN_SCORE` thì trả
   `found=false, results=[]`. Khi đó LLM không có dữ liệu nào trong tay để "chép lại".
2. **System prompt** (`prompts.py`): *phải* gọi `search_knowledge` trước mọi câu của người dùng trừ
   chào hỏi, cảm ơn, tạm biệt (kể cả câu kể sự cố hay xin lời khuyên: bản đầu chỉ ghi "câu hỏi kiến
   thức" nên LLM bỏ qua tool và tự bịa lời khuyên, xem `docs/EVALUATION.md` 4.1 mục 4), chỉ
   dùng thông tin tool trả về, `found=false` thì nói đúng câu "Xin lỗi, mình chưa có thông tin này
   trong tài liệu." rồi gợi ý chủ đề khác; chào hỏi thì không cần tool; câu mơ hồ thì hỏi lại.
   Cấm markdown/emoji/gạch đầu dòng vì câu trả lời được đọc thành tiếng, tối đa 3 câu ngắn.
3. **Persona** (`AGENT_PERSONA`): giới hạn vai trò ở "bài lab Day 26" và nêu sẵn các chủ đề gợi ý
   khi từ chối. Persona chỉ chứa giọng điệu và phạm vi, không chứa kiến thức (kiến thức nằm ở `knowledge/`).
4. **Temperature thấp** (`LLM_TEMPERATURE=0.3`) để giảm "sáng tác".
5. **Mô tả tool** bắt LLM viết lại câu hỏi thành truy vấn ngắn chỉ gồm từ khoá chủ đề ("thang điểm",
   "hạn nộp"), và cấm đưa tên bài lab "Day 26" vào truy vấn: từ đó có ở mọi mục nên làm mục "Bài lab
   Day 26 là gì?" áp đảo kết quả (xem `docs/EVALUATION.md` 4.1 mục 6). Mỗi lần gọi tool được ghi vào
   transcript (`tool_call`: truy vấn, điểm, mục tìm được) để kiểm tra lỗi như vậy.

Số liệu offline cho ngưỡng `KB_MIN_SCORE` (`KB_MIN_SCORE=<giá trị> voice-agent eval`, 16 câu,
trong đó 3 ngoài phạm vi):

| `KB_MIN_SCORE` | 0.10 | 0.15 | **0.20** | 0.25 | 0.30 | 0.40 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Retrieval accuracy | 94% | 94% | **100%** | 94% | 88% | 81% |

Thấp hơn 0,2 thì câu "kết quả trận bóng đá tối qua" (điểm 0,161) bắt đầu bị coi là tìm thấy; cao
hơn thì câu trong phạm vi bị từ chối nhầm. **Rủi ro đã biết:** câu trong phạm vi thấp nhất chỉ đạt
0,203, sát ngưỡng, nên khi thêm/sửa mục trong KB phải chạy lại `voice-agent eval`.

6. **Bộ lọc echo** (`echo_filter.py`): khi có `STT_PROMPT`, STT đôi khi trả lại chính prompt làm lời người dùng
   (khi im lặng/nhiễu); transcription trùng prompt bị bỏ trước khi tới LLM, tránh gọi tool vô nghĩa.

**Không ghi vào log:** audio, API key. `config.summary()` che key (`mask_secret`), test
`test_summary_never_leaks_api_key` và `test_no_secret_in_tracked_sources` kiểm tra. Transcript chỉ
chứa lời thoại, latency và cờ `interrupted`; `.gitignore` chặn `logs/*`, `.env`.

## 4. Thí nghiệm tuning

Đo latency = từ lúc **ngừng nói thật** đến lúc nghe tiếng đầu tiên của bot. Số lấy tự động từ
`voice-agent latency` (observer ghi vào transcript, xem mục 7); phần "chốt lượt / phản hồi / TTFB
 của lệnh này dùng để giải thích *vì sao* chậm. Mỗi cấu hình hỏi cùng 6 câu, nói bằng giọng, theo thứ tự:

1. "Hạn nộp bài là khi nào?"
2. "Tên repo của mình phải đặt theo mẫu nào?"
3. "Video demo cần quay những gì?"
4. "Ờ... cho mình hỏi... bài lab chấm bao nhiêu điểm?" *(cố ý ngập ngừng để thử bị cắt lời)*
5. "Lỡ commit API key lên GitHub thì phải làm sao?"
6. "Giá vàng hôm nay bao nhiêu?" *(ngoài phạm vi)*

Cột *Số lần bị cắt lời* = số lần bot chốt lượt khi tôi chưa nói xong, đếm bằng cách nghe lại và
đối chiếu `user_resumed` trong `voice-agent latency`. *Đúng / tổng* = số câu bot trả lời đúng tài
liệu (hoặc từ chối đúng với câu 6) trên 6 câu.

| # | Thay đổi so với baseline | Latency TB (s) | Số lần bị cắt lời | Đúng / tổng | Nhận xét |
| --- | --- | ---: | ---: | ---: | --- |
| 0 | Baseline (`.env.example`: `VAD_STOP_SECS=0.2`) | 4.51 | 0 | 5/6 | p90 5.50 s. Phần lớn thời gian chờ nằm ở STT (TTFB TB 1.36 s) và LLM (1.52 s, gọi 2 lần vì có tool), không phải VAD (0.2 s). Câu 5 "Lỡ commit API key..." STT trả về chữ Thái nên bot từ chối nhầm (lỗi STT, không phải bịa); câu 1 STT nghe "Hạ" thay "Hạn" nhưng vẫn trả lời đúng. Câu 4 ngập ngừng không bị cắt lời. Transcript `5ccd191d` |
| 1 | `VAD_STOP_SECS=0.6` | 5.75 | 0 | 4/6 | p90 7.53 s, chậm hơn baseline 1.24 s. Chờ chốt lượt 2.22 s (baseline 1.36 s); TTFB STT cũng tăng 2.07 s so với 1.36 s nên một phần là dao động giữa các phiên, không chỉ do VAD. Câu 4 ngập ngừng không bị cắt, nhưng baseline cũng không bị cắt, nên chưa thấy lợi ích. 2 câu sai không do VAD: câu 1 STT trả chữ Thái; câu 4 bot từ chối nhầm vì LLM thêm "Day 26" vào truy vấn (xem `docs/EVALUATION.md` 4.1 mục 6). Transcript `dd8b7f4a` |
| 2 | `STT_PROMPT="Cuộc hội thoại bằng tiếng Việt về bài lab Day 26: hạn nộp, repo, GitHub, commit, API key, video demo, điểm bonus."` (VAD giữ 0.2). Lý do: STT trả về chữ Thái/Lào ở 5/26 lượt qua 6 phiên trước | 5.09 | 0 | 6/6 | p90 6.92 s. Chậm hơn baseline 0.58 s (bỏ lượt 1 là lượt khởi động chậm nhất ở cả 3 phiên: 4.72 s so với 4.31 s, chênh 0.41 s). 0 lượt STT sai chữ trong 6 lượt (transcript `2d688b62`); thêm phiên `cd7a738d` 4 câu thật cũng không sai chữ. Tác dụng phụ: ở `cd7a738d` STT trả lại nguyên văn prompt làm lời người dùng 2 lần (xem `docs/EVALUATION.md` 4.2), đã thêm bộ lọc `echo_filter.py`. Transcript `2d688b62` |

Lưu ý khi so sánh: phiên #0 và #1 chạy với mô tả tool cũ; sau phiên #1 đã sửa mô tả tool trong
`tools.py` (không đưa "Day 26" vào truy vấn) vì lỗi từ chối nhầm ở câu 4. Từ phiên #2 trở đi dùng mô tả mới,
nên cột *Đúng / tổng* của #2 gồm cả ảnh hưởng của sửa đổi này; latency ít bị ảnh hưởng nhưng chưa đo riêng.
Mỗi cấu hình chỉ đo một phiên 6 câu, nên chênh lệch dưới khoảng 1 s có thể là dao động mạng.

Kết luận cấu hình chốt và trade-off: chốt **#2: `VAD_STOP_SECS=0.2` kèm `STT_PROMPT`** (giữ các tham số khác
của baseline). Lý do: (1) VAD 0.6 làm bot chậm thêm 1.24 s mà không có lợi ích đo được, vì câu ngập ngừng không bị cắt
ở cả 0.2 lẫn 0.6; nút cổ chai thật là STT (TTFB TB 1.4 s) và LLM (1.5 đến 2.0 s, hai lần gọi vì có tool), không phải VAD.
(2) `STT_PROMPT` loại lỗi STT trả chữ Thái/Lào, nguyên nhân làm bot từ chối nhầm 1 câu mỗi phiên ở baseline
(5/26 lượt trước đó, 0/10 lượt thật sau đó). Đánh đổi: latency TB tăng khoảng 0.4 đến 0.6 s so với baseline (trong
vùng dao động giữa các phiên) và STT có thể đọc lại prompt khi im lặng, nên thêm bộ lọc `echo_filter.py`. Giới hạn:
mỗi cấu hình chỉ đo một phiên 6 câu. Phiên đánh giá 16 câu (`fad5ca10`) chạy với cấu hình #2 cộng bộ lọc echo và heading "thang
điểm"; sau phiên đó còn sửa thêm quy tắc 3 của prompt và heading "cài đặt" (xem `docs/EVALUATION.md` 4.1 mục 8, 9),
những sửa đổi này mới được thử bằng văn bản, chưa đo lại bằng giọng.

## 5. Failure policy

| Tình huống | Hành vi mong muốn | Đã kiểm tra? |
| --- | --- | --- |
| Câu hỏi ngoài tài liệu | Từ chối lịch sự, gợi ý chủ đề khác | Có. Offline: 3/3 câu ngoài phạm vi trả `found=false`. Bằng giọng (phiên `5ccd191d`): "Giá vàng hôm nay là bao nhiêu?" → "Xin lỗi, mình chỉ hỗ trợ về quy định... bài lab Day 26 thôi. Bạn muốn hỏi về hạn nộp, tên repo..." |
| STT nghe sai / câu mơ hồ | Hỏi lại một câu ngắn (quy tắc 6 của system prompt) | Một phần. Phiên `6645c9a9`: "Hôm nay là bao nhiêu?" → bot hỏi lại "hôm nay là ngày bao nhiêu hay có ý khác không?" (đúng). Nhưng khi STT trả chữ Thái (phiên `5ccd191d`, câu 5) bot không hỏi lại mà từ chối "chưa có thông tin": chưa đúng mong muốn |
| Người dùng ngắt lời | Bot dừng ngay và nghe câu mới; transcript ghi `interrupted=true`, observer ghi sự kiện `barge_in` | Có. Phiên `6645c9a9`: observer ghi 2 `barge_in`, và lượt trả lời "Xin lỗi, mình chưa có thông tin này trong tài liệu." có `interrupted=true` |
| Provider lỗi 401/429/timeout | `voice-agent check --online` báo trước khi chạy; thiếu key thì `voice-agent run` không khởi động | 401: có. Chạy `check --online` với key giả → `✗ openai: key bị từ chối (HTTP 401)`, exit code 1. Key để trống/`sk-replace_me` → `Thiếu OPENAI_API_KEY`. 429 và timeout giữa phiên: chưa kiểm tra, code không có retry riêng, phiên sẽ lỗi và phải kết nối lại |
| Người dùng im lặng lâu | Bot chờ, không tự nói (chưa làm bài nâng cao D nên không có nhắc "Bạn còn câu hỏi nào không?") | Có. Phiên `fad5ca10`: sau lượt 16, người đo im lặng khoảng 30 giây trước khi Disconnect; transcript không có dòng nào thêm (bot không tự nói, không có lượt người dùng giả hay echo prompt) |

## 6. Reproducibility

- Python 3.12.16 · `pipecat-ai` 1.18.0 · macOS (Darwin, arm64, Apple M1 Max) · trình duyệt Chrome.
- Mạng khi đo latency: Wi-Fi nhà (chưa đo tốc độ). Server chạy local, gọi API OpenAI qua Internet.
- Cài đặt: `python3.12 -m venv .venv && source .venv/bin/activate && python -m pip install -e ".[dev]"`
- Chạy: `voice-agent run` rồi mở <http://localhost:7860/client>.
- Kiểm tra offline: `ruff check . && pytest -q && voice-agent eval`
- Đo latency sau mỗi phiên: `voice-agent latency` (hoặc `voice-agent latency logs/transcript-<id>.jsonl`).
- Cấu hình chốt: `.env.example` cộng các giá trị ở mục 4 (kết luận cuối mục).
- Model: STT `gpt-4o-transcribe`, LLM `gpt-4.1-mini`, TTS `gpt-realtime-2.1-mini`.

## 7. Bài nâng cao C — đo latency tự động

**Vấn đề:** đọc TTFB trong log terminal hoặc bấm giờ bằng tay vừa sai số vừa không tái lập được; TTFB
của từng service cũng không cộng lại thành thời gian người dùng thực sự phải chờ.

**Giải pháp:** `TurnLatencyObserver` (`src/voice_agent/latency.py`) là một observer Pipecat chỉ đọc
frame, gắn vào `PipelineWorker(observers=[...])` trong `bot.py`:

- Mốc bắt đầu = `VADUserStoppedSpeakingFrame.timestamp - stop_secs`, tức lúc người dùng **thật sự**
  ngừng nói (frame chỉ phát ra sau `stop_secs` im lặng). Mốc kết thúc = `BotStartedSpeakingFrame`.
  Vì vậy latency đã tính cả thời gian chờ của VAD, giống cách người dùng cảm nhận.
- Tách đôi để biết chờ ở đâu: `turn_release_secs` (VAD + smart-turn + STT) và `response_secs`
  (LLM + tool + TTS).
- Lời chào đầu phiên (không có lượt người dùng) không bị đo.
- Ghi thêm `ttfb` (tổng TTFB của STT, LLM, TTS trong lượt; LLM cộng cả hai lần gọi khi có tool) để
  biết phần nào chiếm thời gian, không cần chép tay từ log terminal.
- Lời chào được ghi hai lần trong transcript nên `summarize` bỏ qua, nếu không bảng `--eval` bị lệch một dòng.
- Hai sự kiện phụ giúp điền bảng mục 4: `barge_in` (người dùng nói khi bot đang nói) và
  `user_resumed` (người dùng nói tiếp sau khi lượt đã chốt mà bot chưa lên tiếng, dấu hiệu bị cắt lời).
- Lệnh `voice-agent latency [file...] [--markdown]` in từng lượt, trung bình, p50, p90 và số lần
  ngắt lời. P90 tính theo nearest-rank.

**Test:** `tests/test_latency.py` (15 test) kiểm tra công thức latency với đồng hồ giả, bỏ qua lời
chào, mỗi lượt chỉ đo một lần, nhận diện `barge_in` / `user_resumed`, p50/p90, bảng markdown, CLI,
và việc `PipelineWorker` nhận observer. Số liệu trước/sau nằm ở `docs/EVALUATION.md` mục 5.
