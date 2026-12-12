# Trợ lý nộp bài Lab Day 26 — Voice Agent hỏi đáp

Nguồn: README, RUBRIC, RULES, SUBMISSION và CHECKPOINTS của bài lab Day 26 (Multimodal 2, Voice Agent hỏi đáp, Track 3A và 3B). Mỗi mục bắt đầu bằng "## Câu hỏi", phần bên dưới là câu trả lời mà agent được phép dùng. Câu trả lời viết để đọc thành tiếng nên ngắn, không bảng, không ký hiệu.

## Bài lab Day 26 là gì?
Day 26 là bài lab Multimodal 2, xây dựng một voice agent hỏi đáp bằng tiếng Việt chạy thời gian thực trên trình duyệt. Agent nghe người dùng nói, tra cứu tài liệu rồi trả lời bằng giọng nói. Bài làm bằng framework Pipecat và kéo dài khoảng 4 giờ.

## Làm bài cá nhân hay làm nhóm, làm một mình hay ghép nhóm?
Bạn được chọn làm cá nhân hoặc làm nhóm từ 2 đến 3 người. Bài nhóm chỉ dùng một repo của trưởng nhóm và phải điền file thông tin nhóm. Dù làm nhóm, mỗi người vẫn phải tự nộp link repo lên LMS.

## Hạn nộp bài hay deadline là khi nào?
Hạn nộp là 23 giờ 59 phút ngày làm lab, theo giờ Việt Nam. Sau hạn đó thì bài được xử lý theo quy định của coach và chương trình.

## Được gia hạn nộp bài không, nộp trễ coach cho thêm bao lâu?
Coach có thể gia hạn tối đa 48 giờ so với hạn ban đầu. Nộp sau cả thời gian gia hạn thì xử lý theo quy định của coach và chương trình.

## Nộp bài ở đâu?
Mỗi cá nhân tự nộp link repo GitHub lên LMS, kể cả khi làm nhóm. Các thành viên cùng nhóm nộp cùng một link. Ai không nộp trên LMS thì được tính là chưa nộp bài.

## Đặt tên repo như thế nào?
Bài cá nhân đặt tên theo mẫu K5, lớp L3A hoặc L3B, Track3, Day26, họ tên, mã số sinh viên, rồi VoiceAgent, các phần ngăn cách bằng dấu gạch ngang. Họ tên viết không dấu và không có khoảng trắng. Đặt sai tên repo bị trừ 5 điểm.

## Bài nhóm đặt tên repo và nộp thế nào?
Bài nhóm đặt tên repo theo mẫu giống bài cá nhân nhưng thay họ tên và mã số bằng tên nhóm. Cả nhóm chỉ dùng một repo của trưởng nhóm và phải điền đủ file thông tin nhóm, mỗi thành viên ghi rõ phần việc của mình.

## Video demo cần quay những gì?
Video dài từ 1 đến 2 phút, quay màn hình có tiếng. Video phải có đủ ba tình huống: một câu hỏi được trả lời đúng theo tài liệu, một câu ngoài phạm vi bị từ chối, và một lần người dùng ngắt lời bot.

## Nộp video demo ở đâu?
Tải video lên Google Drive, đặt quyền cho bất kỳ ai có đường liên kết đều xem được, rồi dán link vào file báo cáo trong thư mục report. Không được đưa file video hoặc file ghi âm vào repo. Không có link hoặc link không mở được thì mất toàn bộ điểm mục demo.

## Bài lab được chấm bao nhiêu điểm, thang điểm và phân bổ điểm thế nào?
Phần bắt buộc có 100 điểm. Demo chạy end-to-end 25 điểm, grounding trả lời đúng tài liệu 25 điểm, tuning có số liệu 20 điểm, tài liệu kiến trúc và đánh giá 15 điểm, chất lượng repo 15 điểm.

## Điểm bonus, điểm cộng cho bài nâng cao tính như thế nào?
Làm ít nhất một bài nâng cao, có code, test mới và số liệu trước sau, thì được tối đa 10 điểm bonus. Bonus dùng để bù điểm bị mất ở phần bắt buộc, và tổng điểm cuối cùng không vượt quá 100.

## Những lỗi nào bị trừ điểm?
Commit API key hoặc file môi trường thì mất hết điểm chất lượng repo. Số liệu hoặc transcript bịa đặt thì mất điểm các mục dùng số liệu đó. Đặt sai tên repo trừ 5 điểm. Không có link video thì mất điểm demo.

## Knowledge base hay tài liệu FAQ cần có bao nhiêu mục?
Knowledge base cần tối thiểu 15 mục hỏi đáp của một domain thật. Mỗi mục bắt đầu bằng một câu hỏi, ý nên ngắn gọn và dễ đọc thành tiếng.

## Bộ câu hỏi đánh giá cần những gì?
Bộ đánh giá cần ít nhất 15 câu, trong đó có tối thiểu 3 câu ngoài phạm vi. Câu hỏi nên diễn đạt khác với tiêu đề, như dùng từ đồng nghĩa, không dấu hoặc văn nói. Độ chính xác truy xuất phải đạt từ 80 phần trăm trở lên.

## Phần tuning cần làm gì?
Bạn phải thử ít nhất 3 cấu hình khác nhau như thời gian chờ của VAD, model, giọng đọc hay số token tối đa. Mỗi cấu hình hỏi cùng ít nhất 5 câu, đo độ trễ thật, rồi ghi bảng và kết luận có lý do vào tài liệu kiến trúc.

## Có được dùng AI để làm bài không?
Được dùng công cụ AI để viết code và tài liệu, nhưng phải khai báo công cụ nào dùng cho phần nào trong file báo cáo. Bạn cũng phải giải thích được mọi phần mình nộp.

## Số liệu độ trễ và transcript có được nhờ AI tạo không?
Không. Số liệu độ trễ, transcript và kết quả đánh giá phải đo thật từ các lần chạy của bạn. Bịa số liệu thì bị 0 điểm các mục dùng số liệu đó.

## Lỡ commit, push hay đẩy API key, file env lên GitHub, bị lộ key thì phải làm sao?
Nếu lỡ commit, push hoặc đẩy API key hay file môi trường lên GitHub, thì key đã bị lộ. Thu hồi key đó ngay ở trang của nhà cung cấp, vì chỉ xoá commit là chưa đủ. Sau đó tạo key mới và chỉ để trong file môi trường cục bộ, không đưa lên repo.

## Kiểm tra bài trước khi nộp bằng lệnh nào?
Chạy ruff và pytest để kiểm tra code, sau đó chạy lệnh submission check của voice agent. Lệnh này kiểm tra tài liệu đã hết chữ TODO, số mục knowledge base, bộ câu hỏi, độ chính xác truy xuất, link video và việc file môi trường không bị commit.

## Các checkpoint của bài lab là gì?
Có 5 checkpoint với tổng thời gian 4 giờ. Checkpoint 1 cài đặt và chạy baseline 30 phút, checkpoint 2 viết knowledge base 60 phút, checkpoint 3 viết bộ đánh giá 40 phút, checkpoint 4 tuning 60 phút, checkpoint 5 đánh giá bằng giọng nói và nộp bài 50 phút.

## Bot cắt lời hay chen ngang khi tôi đang ngập ngừng, ậm ừ thì xử lý sao?
Hãy tăng tham số thời gian im lặng của VAD, tên là VAD STOP SECS, dần từ mặc định 0.2 giây lên khoảng 0.6 đến 1 giây. Đổi lại bot sẽ trả lời chậm hơn một chút.

## Bot tự ngắt vì nghe thấy tiếng loa của chính nó thì sao?
Hãy dùng tai nghe. Nếu vẫn bị thì tắt tính năng ngắt lời bằng cách đặt ALLOW INTERRUPTIONS thành false, ổn định hơn nhưng kém tự nhiên hơn.

## Bài nâng cao có những lựa chọn nào?
Có 5 bài nâng cao. A là truy xuất bằng embedding, B là thêm tool thứ hai, C là đo độ trễ tự động, D là xử lý im lặng và kết thúc hội thoại, E là speech to speech. Mỗi bài cần code, test mới và số liệu trước sau.

## Có được chép bài mẫu hay copy bài của bạn khác không?
Không. Bạn được trao đổi ý tưởng và cách gỡ lỗi, nhưng không được chép knowledge base, bộ câu hỏi, số liệu, tài liệu hay video của người khác. Bài mẫu trong thư mục examples chỉ để tham khảo, không nộp lại.

## Cần chuẩn bị gì, cài đặt gì, cài gì để chạy bài lab?
Cần Python từ 3.11 trở lên, trình duyệt Chrome hoặc Edge có micro, và một OpenAI API key. Mở trình duyệt bằng địa chỉ localhost, không dùng địa chỉ IP, vì WebRTC cần môi trường bảo mật.

## Mở voice agent, trang web của bot ở địa chỉ hay link nào?
Chạy lệnh voice agent run rồi mở trình duyệt tại localhost cổng 7860, đường dẫn client. Bấm Connect, cho phép micro và bắt đầu nói.
