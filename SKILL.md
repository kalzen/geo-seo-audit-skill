---
name: geo-seo-audit
description: Audit một website về SEO và GEO (khả năng được ChatGPT, Perplexity, Google AI trích dẫn) rồi xuất BÁO CÁO cho khách hàng dạng HTML/PDF có thương hiệu agency, kế hoạch hành động ưu tiên và các file sửa lỗi dán vào là dùng được (robots.txt cho bot AI, llms.txt, JSON-LD Organization, bảng viết lại tiêu đề/mô tả). Quét nhiều trang (sitemap hoặc link), kiểm tra bot AI có bị robots.txt hay tường lửa chặn không, nội dung có bị giấu sau JavaScript không, schema có đủ trường không, so với đối thủ và so với lần audit trước. Mỗi điểm số có bằng chứng; cái gì chưa đo được thì ghi rõ, không bao giờ nhận là đo được mức xuất hiện trên AI. Dùng khi người dùng nói "audit SEO", "audit GEO", "kiểm tra website chuẩn SEO chưa", "website có lên ChatGPT/AI không", "AI có đọc được web tôi không", "báo cáo SEO cho khách", "SEO audit report", "AI search readiness", "check my site for AI Overviews", kể cả khi chỉ đưa một đường link.
license: Proprietary (commercial, see LICENSE)
metadata:
  version: "1.0.0"
  author: Magentic (magentic.vn)
  requires: Python 3.10+ (chỉ thư viện chuẩn). Tùy chọn - Chrome/Edge hoặc Playwright để so nội dung sau JavaScript và in PDF; PSI_API_KEY cho đo tốc độ.
---

# GEO + SEO Audit

Skill này giúp agent làm một bản audit SEO + GEO **có bằng chứng** cho một website, rồi viết báo cáo mà chủ doanh nghiệp đọc hiểu và đội kỹ thuật làm theo được.

Có ba nguyên tắc xuyên suốt:
1. **Mọi kết luận phải có bằng chứng.** Bằng chứng là con số, đoạn trích hoặc mã HTTP lấy từ chính trang.
2. **Không đo thì nói là không đo.** Điểm số là điểm của bộ kiểm tra này. Nó không phải thứ hạng Google, lượng truy cập, hay việc AI có nhắc tới doanh nghiệp. Xem `references/honesty.md` trước khi viết báo cáo.
3. **Script đếm, agent phán đoán.** Script chỉ thấy cấu trúc. Các mục cần hiểu nội dung có trạng thái `review`, và agent phải đọc rồi quyết định.

## Đường dẫn
Gọi `SKILL_DIR` là thư mục chứa file này. Thường là `~/.agents/skills/geo-seo-audit` (Codex, Gemini CLI, GitHub Copilot) hoặc `~/.claude/skills/geo-seo-audit` (Claude Code). Mọi lệnh dưới đây chạy bằng `python` (hoặc `python3`).

## Bước 1. Hỏi trước khi chạy
Hỏi gọn trong một lượt. Nếu agent có công cụ hỏi trắc nghiệm thì dùng, không có thì hỏi bằng chữ:
- **URL site** (bắt buộc). Hỏi thêm: có được phép tải trang qua mạng không? Nếu không, xin file HTML đã lưu và chạy chế độ `--offline`.
- **Đối thủ để so** (0–3 URL, tùy chọn).
- **Ngôn ngữ báo cáo**: `vi` hoặc `en`.
- **Thương hiệu in trên báo cáo**: tên agency, logo (đường dẫn hoặc URL), màu chính, dòng liên hệ. Không có thì để trống.
- **Tên khách hàng** hiển thị trên bìa, và site là của chính người dùng hay của khách.
- **Mục tiêu chính** của site: bán hàng online, kéo khách tới cửa hàng, tuyển dụng, tin tức. Mục tiêu này quyết định việc nào nên làm trước.

Nếu người dùng đã cho đủ thông tin trong tin nhắn thì không hỏi lại.

## Bước 2. Chạy audit
```bash
python SKILL_DIR/scripts/audit.py https://site.vn --max-pages 12 --render --out audit-site
# thêm: --competitor https://doithu.vn (tối đa 3) · --psi (tốc độ; nên đặt PSI_API_KEY) · --delay 1.5 (site yếu)
# không có mạng: python SKILL_DIR/scripts/audit.py home.html other.html --offline --url-context https://site.vn/
```
Script làm các việc sau:
- Lấy danh sách trang từ sitemap. Không có sitemap thì lấy link ở trang chủ cộng link trên tối đa 3 trang tổng hợp (tin tức, sản phẩm, dịch vụ), rồi chọn trang trải đều các kiểu URL.
- Tôn trọng robots.txt và nghỉ giữa các lần tải.
- Chấm 26 mục trên mỗi trang và 10 mục toàn site (danh sách ở `references/checks.md`).
- Thử truy cập bằng user-agent của bot AI.
- Ghi kết quả ra `audit.json` và các file sửa lỗi ra `fixes/`.

Tải trang là truy cập thật vào site của người khác. Giữ `--max-pages` vừa phải (mặc định 12, tối đa khoảng 30) và không chạy lặp lại liên tục.

## Bước 3. Đọc lại các mục cần phán đoán
Mở `audit.json` và xem:
- **`needs_review`** (thường là G1, đoạn mở đầu): đọc đoạn trích và hỏi "đoạn này có nói rõ đây là gì, cho ai, ở đâu không?". Có thì `pass`. Nói chung chung hoặc chỉ là văn quảng cáo thì `warn`. Không liên quan thì `fail`.
- **Các mục `fail`/`warn` có thể sai do ngữ cảnh**, ví dụ:
  - canonical trỏ sang trang khác là cố ý;
  - trang danh mục không cần H1 dài;
  - trang tuyển dụng không cần schema Organization;
  - noindex trên trang giỏ hàng là đúng.
  Gặp những trường hợp này thì sửa thành `na` hoặc `pass`, kèm ghi chú lý do.
- **X4 (bot bị tường lửa chặn)**: nếu mọi user-agent bot đều nhận 403 trong khi trình duyệt nhận 200, thì đó là CDN/WAF (thường là Cloudflare) chặn bot **giả**. Bot thật đã xác minh bằng IP có thể vẫn vào được. Giữ `unknown` và đưa vào việc cần làm: "kiểm tra cài đặt bot AI trên Cloudflare". Không viết "site chặn ChatGPT".
- **Mẫu trang có đủ không**: nếu không có trang bài viết hay sản phẩm nào lọt vào mẫu, ghi điều đó vào `extra_unknowns`.

Nếu agent đọc được ảnh, nên mở trang thật hoặc ảnh chụp trang để xác nhận các nhận định về nội dung.

## Bước 4. Viết `review.json`
Đặt file vào thư mục audit, theo mẫu `templates/review.example.json`:
- `summary`: 3–5 câu cho chủ doanh nghiệp, không dùng thuật ngữ. Nêu điểm mạnh thật, 2–3 vấn đề lớn nhất và hậu quả thực tế.
- `top_actions`: 3–6 việc, sắp theo **tác động chia cho công sức**, gắn với mục tiêu của site. Mỗi việc có:
  - `title`;
  - `why` (dẫn bằng chứng);
  - `how` (làm cụ thể gì, dùng file nào trong `fixes/`);
  - `effort` (S/M/L);
  - `impact`;
  - `owner` (dev/nội dung/marketing);
  - `checks`.

  Gộp các lỗi cùng gốc thành một việc. Ví dụ "thiếu H1 trên 6 trang" là lỗi của template, sửa một chỗ là xong.
- `overrides`: các quyết định ở bước 3, dạng `{"page": "<url>" | "*" | "site", "id": "G1", "status": "pass", "note": "lý do"}`.
- `ai_prompts`: 8–10 câu khách thật hay hỏi AI về loại hình kinh doanh này, ví dụ "quán cà phê nào ở Hà Nội có không gian làm việc". Báo cáo in bảng này để người dùng tự hỏi AI và ghi lại kết quả. **Không tự điền kết quả**, trừ khi người dùng yêu cầu và agent thật sự truy cập được các AI đó. Nếu điền thì ghi ngày giờ và gọi đó là quan sát mẫu.
- `extra_unknowns`: những gì chưa kiểm tra được ngoài danh sách tự động.
- `agency`, `client`, `lang`: lấy từ bước 1.

## Bước 5. Sửa bản nháp trong `fixes/`
Script chỉ chép dữ kiện có trên trang, nên các bản nháp cần được hoàn thiện:
- `organization.jsonld`: điền chỗ `VERIFY` bằng dữ kiện người dùng xác nhận. **Không bịa địa chỉ, số điện thoại, giờ mở cửa.** Nếu là chuỗi có cửa hàng, gợi ý LocalBusiness cho trang từng cửa hàng.
- `titles-descriptions.csv`: viết `proposed_title` (15–65 ký tự) và `proposed_description` (50–165 ký tự) cho các trang có lỗi O1/O2/X8.
- `llms.txt`: sửa câu mô tả và nhóm link cho gọn. Ghi rõ đây là tùy chọn.
- `robots-ai.txt`: giữ nguyên phần bot tìm kiếm. Phần bot huấn luyện là quyết định kinh doanh, nên hỏi người dùng.

## Bước 6. Xuất báo cáo và tự kiểm tra
```bash
python SKILL_DIR/scripts/report.py audit-site --pdf      # dùng audit-site/review.json nếu có
```
Lệnh này tạo `report.html` và `report.pdf`. PDF cần Chrome hoặc Edge, không có thì mở file HTML rồi in. Trước khi gửi, tự kiểm tra:
- [ ] Mỗi việc trong `top_actions` dẫn được tới ít nhất một bằng chứng trong bảng vấn đề.
- [ ] Không câu nào khẳng định thứ hạng, lượng truy cập, hay "AI có/không nhắc tới doanh nghiệp" (xem `references/honesty.md`).
- [ ] Mục "Những gì báo cáo này KHÔNG đo" có đủ: tốc độ (nếu không chạy `--psi`), JavaScript (nếu không so được), backlink, Search Console.
- [ ] Không còn chữ `VERIFY` trong file sửa lỗi nào gửi cho khách.
- [ ] Tên khách, logo và màu đúng; mở PDF xem các trang không bị vỡ bảng.

Khi gửi, tóm tắt cho người dùng: điểm tổng (tính trên bao nhiêu mục), 3 việc nên làm trước, những gì chưa đo, và đường dẫn tới report.pdf cùng thư mục `fixes/`.

## Audit lại sau khi sửa
```bash
python SKILL_DIR/scripts/audit.py https://site.vn --out audit-site-v2
python SKILL_DIR/scripts/compare.py audit-site/audit.json audit-site-v2/audit.json --md changes.md
```
Script chỉ so những mục đo được ở cả hai lần. Nếu mẫu trang khác nhau, nó sẽ cảnh báo.

## Tham chiếu
- `references/checks.md`: 36 mục kiểm tra, cách chấm, vì sao quan trọng.
- `references/ai-crawlers.md`: bot AI nào quyết định việc gì, và cách viết robots.txt và cài đặt tường lửa.
- `references/honesty.md`: điều được và không được kết luận, cùng câu chữ mẫu.
- `references/report-writing.md`: cách viết tóm tắt và kế hoạch hành động cho chủ doanh nghiệp.
- `examples/highlands-coffee/`: một lượt audit thật (audit.json, review.json, report.pdf, fixes/).
