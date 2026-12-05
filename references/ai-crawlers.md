# Bot AI: bot nào quyết định việc gì

Nhầm lẫn hay gặp nhất là coi mọi bot AI như nhau. Mỗi công ty có **bot tìm kiếm** (quyết định site có được trích dẫn không) và **bot huấn luyện** (lấy dữ liệu để huấn luyện mô hình), và chặn bot này không ảnh hưởng tới bot kia.

| Bot | Công ty | Vai trò | Tuân theo robots.txt |
|---|---|---|---|
| OAI-SearchBot | OpenAI | Kết quả tìm kiếm của ChatGPT (quyết định việc được trích) | Có |
| GPTBot | OpenAI | Chỉ huấn luyện mô hình | Có |
| ChatGPT-User | OpenAI | Mở trang khi người dùng yêu cầu | OpenAI nói "có thể không áp dụng" |
| Claude-SearchBot | Anthropic | Kết quả tìm kiếm trong Claude | Có |
| ClaudeBot | Anthropic | Chỉ huấn luyện mô hình | Có |
| Claude-User | Anthropic | Mở trang khi người dùng yêu cầu | Có |
| PerplexityBot | Perplexity | Kết quả tìm kiếm của Perplexity | Có |
| Googlebot | Google | Google Search, cả AI Overviews và AI Mode | Có |
| Google-Extended | Google | Huấn luyện và grounding Gemini/Vertex. **Không** ảnh hưởng việc lên Google Search | Có |
| Bingbot | Microsoft | Bing, nguồn cho Copilot | Có |
| Applebot-Extended | Apple | Chỉ là tín hiệu từ chối huấn luyện Apple Intelligence | Có |
| CCBot | Common Crawl | Kho dữ liệu dùng để huấn luyện nhiều mô hình | Có |
| Bytespider | ByteDance | Huấn luyện | Có |

## Câu chữ đúng khi viết báo cáo
- Chặn GPTBot **không** làm site mất khỏi ChatGPT Search. Bot quyết định việc đó là OAI-SearchBot.
- Chặn Google-Extended **không** làm site mất khỏi Google hay AI Overviews. Muốn không xuất hiện trong AI Overviews thì dùng `nosnippet`/`max-snippet` hoặc cài đặt trong Search Console.
- Khuyến nghị mặc định: **cho phép** OAI-SearchBot, Claude-SearchBot, PerplexityBot, Googlebot, Bingbot. Còn bot huấn luyện là quyết định kinh doanh của khách, nên trình bày cả hai lựa chọn.

## robots.txt cho phép chưa đủ: tường lửa
Nhiều site đứng sau Cloudflare hoặc WAF khác. Các dịch vụ này có thể chặn bot AI **dù robots.txt cho phép**. Từ 2025, Cloudflare có chế độ chặn bot AI mặc định cho domain mới, và trang cài đặt gọi là AI Crawl Control.

Script thử tải trang bằng user-agent giả của bot (mục X4). Đọc kết quả như sau:
- **Trình duyệt 200, mọi bot giả 403:** tường lửa phân biệt theo user-agent. Bot thật được xác minh bằng IP **có thể** vẫn vào được, vì Cloudflare cho "verified bots" qua. Kết luận: **chưa đo được**, và cần chủ site mở cài đặt bot trên CDN để xem.
- **Mọi thứ 200:** không có chặn theo user-agent.
- **Cả trình duyệt cũng 403:** site chặn công cụ audit, nên chạy lại bằng file HTML đã lưu (`--offline`).

Cách xác nhận chắc chắn, chỉ chủ site làm được:
1. Xem log máy chủ hoặc log Cloudflare có request của OAI-SearchBot, PerplexityBot với mã 200 không.
2. Xem trang cài đặt bot AI của CDN.

## JavaScript
Nhiều bot AI (theo các thử nghiệm công khai, gồm GPTBot và PerplexityBot) chỉ đọc HTML gốc, không chạy JavaScript. Googlebot thì có chạy. Nội dung chỉ xuất hiện sau JavaScript (giá, mô tả sản phẩm, bài viết tải bằng AJAX) có nguy cơ vô hình với bot AI. Mục X9 so số chữ trước và sau JavaScript. Nếu trình duyệt headless bị chặn thì ghi "chưa đo được", **không** suy ra là đạt.

Nguồn: tài liệu bot của OpenAI, Anthropic, Google (developers.google.com/crawling), Apple; tổng hợp có tham khảo claude-seo (MIT).
