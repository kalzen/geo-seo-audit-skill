# Các mục kiểm tra

Mỗi mục trả về: **Đạt**, **Cần cải thiện** (0,5 điểm), **Không đạt**, **Không áp dụng**, **Chưa đo được**, hoặc **Cần xem lại** (agent quyết định trước khi tính điểm).
Điểm = tổng điểm có trọng số (Cao 3, Vừa 2, Thấp 1) chia cho tổng trọng số của các mục đo được. Báo cáo luôn ghi tính trên bao nhiêu mục.

26 mục chạy trên từng trang (C, O, G, T, S), 10 mục chạy một lần cho cả site (X).

## Thu thập & lập chỉ mục

### C1. Trang trả về 200 — mức Cao
- **Vì sao:** Trang lỗi không được lập chỉ mục và không được AI trích.
- **Cách chấm:** 200 = Đạt, khác = Không đạt
- **Cách sửa:** Sửa link hỏng hoặc chuyển hướng 301 tới trang đúng.

### C2. Không bị chặn lập chỉ mục — mức Cao
- **Vì sao:** noindex hoặc none làm trang biến khỏi Google, kéo theo AI Overviews.
- **Cách chấm:** có noindex/none trong meta robots hoặc X-Robots-Tag = Không đạt
- **Cách sửa:** Xác nhận trang có cần lên Google không; nếu có, bỏ noindex trong meta robots và header X-Robots-Tag.

### C3. Có thẻ canonical đúng — mức Vừa
- **Vì sao:** Canonical cho Google biết URL nào là bản chính khi có nhiều URL trùng nội dung.
- **Cách chấm:** không có = Cần cải thiện; trỏ trang khác = Cần xem lại
- **Cách sửa:** Thêm <link rel="canonical"> trỏ về URL chính của trang.

### C4. Dùng HTTPS — mức Cao
- **Vì sao:** HTTPS là tín hiệu xếp hạng và là điều kiện để trình duyệt không cảnh báo.
- **Cách chấm:** https = Đạt
- **Cách sửa:** Chuyển toàn bộ site sang HTTPS.

### C5. Khai báo ngôn ngữ trang — mức Thấp
- **Vì sao:** Ngôn ngữ đúng giúp máy tìm kiếm trả trang cho đúng người đọc.
- **Cách chấm:** có lang = Đạt
- **Cách sửa:** Thêm lang="vi" (hoặc ngôn ngữ đúng) vào thẻ <html>.

## On-page

### O1. Tiêu đề trang 15–65 ký tự — mức Cao
- **Vì sao:** Tiêu đề là dòng xanh trên Google và là tên trang khi AI dẫn nguồn.
- **Cách chấm:** 15–65 ký tự = Đạt; trống = Không đạt
- **Cách sửa:** Viết tiêu đề nêu đúng dịch vụ/sản phẩm + thương hiệu, không nhồi từ khóa.

### O2. Mô tả meta 50–165 ký tự — mức Vừa
- **Vì sao:** Mô tả ảnh hưởng tỷ lệ bấm; Google có thể viết lại nhưng thường dùng nếu sát nội dung.
- **Cách chấm:** 50–165 = Đạt; trống = Không đạt
- **Cách sửa:** Viết một câu mô tả riêng cho từng trang, nói rõ người đọc nhận được gì.

### O3. Đúng một thẻ H1 — mức Cao
- **Vì sao:** H1 nói trang nói về gì; thiếu H1 thường là lỗi template lặp trên mọi trang.
- **Cách chấm:** 1 = Đạt; 0 = Không đạt; >1 = Cần cải thiện
- **Cách sửa:** Mỗi trang có một H1 nêu chủ đề chính; logo và banner không dùng H1.

### O4. Thứ tự heading không nhảy cấp — mức Thấp
- **Vì sao:** Heading đúng cấp giúp máy hiểu cấu trúc và tách đoạn để trích.
- **Cách chấm:** có nhảy cấp = Cần cải thiện
- **Cách sửa:** Dùng H2 cho các mục chính dưới H1, H3 cho mục con; không nhảy từ H1 sang H3.

### O5. Ảnh có thuộc tính alt — mức Vừa
- **Vì sao:** Alt giúp người khiếm thị và giúp máy hiểu ảnh.
- **Cách chấm:** thiếu alt dưới 30% = Cần cải thiện, từ 30% = Không đạt (alt="" tính là có)
- **Cách sửa:** Ảnh mang thông tin: alt mô tả ngắn. Ảnh trang trí: alt="".

### O6. Có thẻ viewport cho di động — mức Vừa
- **Vì sao:** Google lập chỉ mục bản di động.
- **Cách chấm:** có = Đạt
- **Cách sửa:** Thêm <meta name="viewport" content="width=device-width, initial-scale=1">.

### O7. Thẻ chia sẻ mạng xã hội (Open Graph) — mức Thấp
- **Vì sao:** Quyết định ảnh và chữ hiện ra khi link được chia sẻ trên Facebook, Zalo.
- **Cách chấm:** đủ title/description/image = Đạt
- **Cách sửa:** Thêm og:title, og:description, og:image cho từng trang.

### O8. Liên kết nội bộ ≥ 5 — mức Vừa
- **Vì sao:** Liên kết nội bộ dẫn bot tới các trang sâu và truyền độ uy tín.
- **Cách chấm:** ≥ 5 link nội bộ khác nhau = Đạt
- **Cách sửa:** Liên kết tới các trang liên quan bằng chữ neo mô tả rõ nội dung.

### O9. Đủ nội dung đọc được không cần JavaScript — mức Vừa
- **Vì sao:** Trang quá mỏng ít có gì để xếp hạng hay trích; chỉ tính chữ có sẵn trong HTML.
- **Cách chấm:** ≥ 600 chữ (bài viết) hoặc ≥ 150 (trang khác) = Đạt
- **Cách sửa:** Bổ sung nội dung hữu ích thật (không độn chữ) và đặt nó trong HTML gốc.

## Sẵn sàng cho AI trích dẫn

### G1. Đoạn mở đầu trả lời thẳng câu hỏi chính — mức Cao
- **Vì sao:** AI trả lời bằng cách trích các đoạn ngắn, đứng độc lập. Đoạn mở đầu rõ ràng là ứng viên tốt nhất.
- **Cách chấm:** có đoạn ≥ 20 chữ trong 4 đoạn đầu = Cần xem lại (agent quyết); không có = Không đạt; trang danh mục = Không áp dụng
- **Cách sửa:** Mở trang bằng 1–2 câu nói rõ: đây là gì, cho ai, ở đâu, khác gì. AI hay trích đúng đoạn này.

### G2. Đoạn văn đủ ngắn để trích — mức Vừa
- **Vì sao:** Đoạn quá dài khó trích nguyên khối.
- **Cách chấm:** có đoạn > 150 chữ = Cần cải thiện
- **Cách sửa:** Tách đoạn trên 150 chữ thành các đoạn 40–120 chữ, mỗi đoạn một ý.

### G3. Có câu hỏi – trả lời — mức Vừa
- **Vì sao:** Câu hỏi đúng cách khách hỏi khớp với cách người ta hỏi AI.
- **Cách chấm:** có heading dạng câu hỏi hoặc FAQPage = Đạt
- **Cách sửa:** Thêm mục hỏi đáp dùng đúng câu khách hay hỏi làm tiêu đề H2/H3, trả lời ngay bên dưới.

### G4. Có danh sách hoặc bảng — mức Thấp
- **Vì sao:** Danh sách và bảng dễ trích và dễ đọc.
- **Cách chấm:** có danh sách/bảng = Đạt
- **Cách sửa:** Trình bày bước, thông số, so sánh bằng danh sách hoặc bảng.

### G5. Số liệu có nguồn dẫn — mức Vừa
- **Vì sao:** Số liệu có nguồn tăng độ tin cậy với cả người đọc và AI. Script không đánh giá nguồn có uy tín hay không.
- **Cách chấm:** bài viết: có link nguồn ngoài (không tính mạng xã hội, subdomain cùng site) = Đạt; có số liệu mà không nguồn = Không đạt
- **Cách sửa:** Mỗi số liệu quan trọng kèm link tới nguồn gốc đáng tin.

### G6. Khai báo doanh nghiệp là ai (schema) — mức Cao
- **Vì sao:** Schema Organization/LocalBusiness khai báo rõ thực thể: tên, logo, mạng xã hội, liên hệ.
- **Cách chấm:** trang chủ: có Organization/LocalBusiness = Đạt
- **Cách sửa:** Thêm JSON-LD Organization hoặc LocalBusiness ở trang chủ (xem fixes/organization.jsonld).

## Độ tin cậy

### T1. Bài viết có tác giả — mức Vừa
- **Vì sao:** Tác giả rõ ràng là tín hiệu E-E-A-T (kinh nghiệm, chuyên môn, uy tín, tin cậy).
- **Cách chấm:** bài viết: schema author, meta author hoặc dòng 'Tác giả/bởi' = Đạt
- **Cách sửa:** Ghi tên tác giả hoặc đội biên tập, có trang giới thiệu tác giả.

### T2. Bài viết có ngày đăng/cập nhật — mức Vừa
- **Vì sao:** Ngày cập nhật cho biết thông tin còn mới.
- **Cách chấm:** bài viết: datePublished, article:published_time hoặc <time> = Đạt; chỉ có ngày dạng chữ = Cần cải thiện
- **Cách sửa:** Hiển thị ngày đăng, ngày cập nhật và khai báo datePublished/dateModified.

### T3. Có trang Giới thiệu và Liên hệ — mức Vừa
- **Vì sao:** Trang Giới thiệu và Liên hệ là tín hiệu tin cậy cơ bản.
- **Cách chấm:** có cả link Giới thiệu và Liên hệ = Đạt
- **Cách sửa:** Đặt link Giới thiệu và Liên hệ ở menu hoặc chân trang.

### T4. Có số điện thoại và địa chỉ — mức Thấp
- **Vì sao:** Thông tin liên hệ dạng chữ giúp máy ghép đúng doanh nghiệp.
- **Cách chấm:** trang chủ và trang liên hệ: có cả số điện thoại và địa chỉ = Đạt
- **Cách sửa:** Hiển thị hotline và địa chỉ dạng chữ (không chỉ trong ảnh) ở trang chủ và trang liên hệ.

## Dữ liệu có cấu trúc

### S1. JSON-LD hợp lệ — mức Cao
- **Vì sao:** JSON-LD lỗi cú pháp bị bỏ qua toàn bộ.
- **Cách chấm:** parse được = Đạt; không có = Cần cải thiện; lỗi = Không đạt
- **Cách sửa:** Thêm JSON-LD phù hợp loại trang; sửa lỗi cú pháp nếu có.

### S2. Schema đủ trường bắt buộc — mức Vừa
- **Vì sao:** Thiếu trường bắt buộc thì Google không dùng được schema đó.
- **Cách chấm:** thiếu trường bắt buộc = Không đạt; thiếu trường nên có = Cần cải thiện
- **Cách sửa:** Bổ sung các trường còn thiếu, chỉ dùng dữ kiện thật.

## Toàn site & bot AI

### X1. Có robots.txt — mức Vừa
- **Vì sao:** robots.txt là nơi đầu tiên bot đọc.
- **Cách chấm:** HTTP 200 = Đạt
- **Cách sửa:** Tạo /robots.txt.

### X2. Có sitemap XML — mức Cao
- **Vì sao:** Sitemap giúp bot tìm đủ trang, nhất là trang sâu.
- **Cách chấm:** tìm thấy sitemap có URL = Đạt
- **Cách sửa:** Tạo /sitemap.xml liệt kê mọi trang cần lên Google, khai báo trong robots.txt và Search Console.

### X3. robots.txt không chặn bot tìm kiếm AI — mức Cao
- **Vì sao:** Chặn bot tìm kiếm AI trong robots.txt làm site không được trích trên công cụ đó.
- **Cách chấm:** chặn bất kỳ bot tìm kiếm nào = Không đạt
- **Cách sửa:** Cho phép OAI-SearchBot, Claude-SearchBot, PerplexityBot (xem fixes/robots-ai.txt).

### X4. Tường lửa không chặn bot AI — mức Cao
- **Vì sao:** Tường lửa có thể chặn bot dù robots.txt cho phép.
- **Cách chấm:** bot giả bị 401/403/429/503 trong khi trình duyệt 200 = Chưa đo được (cần xem cài đặt tường lửa)
- **Cách sửa:** Vào cài đặt bot của CDN/WAF (ví dụ Cloudflare AI Crawl Control) để xem bot AI đã xác minh có được vào không.

### X5. Có llms.txt (tùy chọn) — mức Thấp
- **Vì sao:** llms.txt là đề xuất, chưa engine lớn nào xác nhận dùng; làm thì rẻ nhưng không nên hứa hiệu quả.
- **Cách chấm:** có, bắt đầu bằng '# ' = Đạt; không có = Cần cải thiện (mức thấp)
- **Cách sửa:** Tùy chọn, chi phí thấp: đăng /llms.txt tóm tắt site (xem fixes/llms.txt).

### X6. http chuyển 301 sang https — mức Vừa
- **Vì sao:** Tránh hai phiên bản site.
- **Cách chấm:** 301/308 sang https = Đạt
- **Cách sửa:** Cấu hình chuyển hướng 301 từ http sang https.

### X7. Trang không tồn tại trả 404 — mức Thấp
- **Vì sao:** Soft 404 làm Google lập chỉ mục trang rác.
- **Cách chấm:** URL ngẫu nhiên trả 404/410 = Đạt
- **Cách sửa:** Cấu hình trang lỗi trả mã 404 thật, không trả 200.

### X8. Không trùng tiêu đề/mô tả — mức Vừa
- **Vì sao:** Tiêu đề/mô tả trùng làm các trang tranh nhau.
- **Cách chấm:** có trùng = Cần cải thiện
- **Cách sửa:** Viết tiêu đề và mô tả riêng cho từng trang (xem fixes/titles-descriptions.csv).

### X9. Nội dung không bị giấu sau JavaScript — mức Cao
- **Vì sao:** Nhiều bot AI không chạy JavaScript; nội dung chỉ có sau JavaScript là vô hình với chúng.
- **Cách chấm:** sau JavaScript có thêm > 50% chữ = Không đạt, > 20% = Cần cải thiện; trình duyệt bị chặn = Chưa đo được
- **Cách sửa:** Đưa nội dung chính vào HTML gốc (render phía máy chủ) để bot không chạy JavaScript vẫn đọc được.

### X10. Tốc độ trên di động — mức Vừa
- **Vì sao:** Tốc độ trên di động ảnh hưởng trải nghiệm và Core Web Vitals.
- **Cách chấm:** điểm lab ≥ 90 Đạt, 50–89 Cần cải thiện, < 50 Không đạt
- **Cách sửa:** Nén ảnh, hoãn JavaScript không cần thiết, dùng bộ nhớ đệm.

## Trường schema được kiểm tra (S2)

| Loại | Bắt buộc | Nên có |
|---|---|---|
| Organization | name, url | logo, sameAs, contactPoint |
| LocalBusiness | name, address | telephone, url, openingHoursSpecification, geo, image |
| Article | headline | author, datePublished, dateModified, image |
| Product | name | image, description, offers, brand |
| FAQPage | mainEntity | — |
| BreadcrumbList | itemListElement | — |
| WebSite | name, url | — |
| Recipe | name, image | recipeIngredient, recipeInstructions |
| Event | name, startDate, location | image, offers |

Các loại con (CafeOrCoffeeShop, Restaurant, NewsArticle, BlogPosting…) được kiểm tra theo loại cha. Đây là bộ tối thiểu để sàng lọc, không thay cho Rich Results Test của Google.
