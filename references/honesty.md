# Được và không được kết luận

Báo cáo audit là tài liệu khách hàng ra quyết định và trả tiền theo. Một câu nói quá có thể làm mất uy tín của cả bản báo cáo.

## Không bao giờ viết
| Đừng viết | Vì sao | Viết thay bằng |
|---|---|---|
| "Site của anh không xuất hiện trên ChatGPT" | Công cụ không hỏi ChatGPT | "Báo cáo không đo việc AI có nhắc tới doanh nghiệp. Dùng bảng câu hỏi kèm theo để tự kiểm tra." |
| "Điểm GEO 68 nghĩa là AI ít trích dẫn site" | Điểm là điểm của bộ kiểm tra | "68/100 trên bộ kiểm tra sẵn sàng cho AI, tính trên 84 mục đo được." |
| "Sửa xong sẽ lên top Google" | Không ai hứa được thứ hạng | "Sửa xong sẽ gỡ các rào cản kỹ thuật đã thấy. Kết quả thứ hạng cần theo dõi 4–12 tuần." |
| "Site chặn bot AI" (khi chỉ thấy 403 với user-agent giả) | Bot thật có thể vẫn vào được | "Tường lửa trả 403 cho user-agent giả của bot. Cần xem cài đặt bot trên Cloudflare để biết bot thật có vào được không." |
| "Thêm llms.txt để lên ChatGPT" | Chưa engine lớn nào xác nhận dùng llms.txt | "llms.txt là tùy chọn, chi phí thấp. Chưa có bằng chứng nó ảnh hưởng việc được trích." |
| "Thêm schema để được AI trích" | Schema giúp máy hiểu, không bảo đảm được trích | "Schema khai báo rõ doanh nghiệp là ai, giúp máy hiểu đúng thực thể." |
| "Nội dung tốt" (dựa vào đếm chữ) | Script không đánh giá chất lượng | Chỉ nhận xét chất lượng sau khi đã đọc, và nói rõ là nhận xét. |

## Luôn ghi
- Số mục đo được trên tổng số mục, ở điểm tổng và từng nhóm.
- Mẫu gồm những trang nào, lấy từ sitemap hay từ link. Nếu không có bài viết hay sản phẩm nào trong mẫu thì ghi rõ.
- Danh sách "chưa đo":
  - tốc độ (nếu không chạy `--psi`);
  - nội dung sau JavaScript (nếu không so được);
  - backlink;
  - dữ liệu Search Console và Analytics;
  - log máy chủ;
  - việc AI có nhắc tới doanh nghiệp hay không.
- Mọi dữ kiện trong file sửa lỗi (địa chỉ, số điện thoại, giờ mở cửa) phải được khách xác nhận.

## Khi dùng site của doanh nghiệp khác làm ví dụ công khai
- Chỉ nêu điều quan sát được, kèm ngày audit. Site có thể đã đổi sau đó.
- Không chế giễu. Viết theo hướng "đây là việc nên làm".
- Ghi rõ người làm audit không có quan hệ với doanh nghiệp đó (nếu đúng như vậy).
