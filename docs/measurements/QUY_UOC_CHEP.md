# Quy ước chép chuẩn (`samples/<tên>.ref.txt`)

Bản chép chuẩn là mốc để tính WER/CER, nên mọi clip phải chép theo cùng một cách.

1. **Chép theo lời nói thật**, không theo bản gốc hay điều "đáng lẽ phải nói". Người nói vấp, lặp hoặc bỏ từ thì chép đúng
   như vậy.
2. **Từ mượn viết theo cách phát âm trong clip**: nói "nốc ao" thì chép "nốc ao", không chép "knock-out".
3. **Số viết như phụ đề thông thường**: số đếm, giờ, phút, tỉ số dùng chữ số ("hiệp 3", "9 giây"). Từ chỉ lượng không mang
   nghĩa số đếm thì giữ chữ ("một trong những", "đúng một việc").
4. **Tên riêng viết đúng chính tả gốc**: Rizin, Sekihara, Akira Shibata.
5. **Có dấu câu và viết hoa bình thường**. Phép đo bỏ dấu câu và không phân biệt hoa/thường nên phần này không ảnh hưởng WER.
6. Không chép tiếng ồn, nhạc, tiếng thở; không thêm chú thích như "[nhạc]".
7. Tệp UTF-8, nghe lại ít nhất hai lần. Nếu người nói đọc theo kịch bản thì vẫn phải nghe để đối chiếu, không dùng nguyên
   kịch bản.

**Cách tính**: WER = (thay + thiếu + thừa) / số từ của bản chuẩn. WER gộp nhiều clip = tổng lỗi / tổng số từ, không lấy trung bình
WER của từng clip.
