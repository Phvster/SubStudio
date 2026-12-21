# Kết quả đo nhận dạng tiếng Việt — tổng hợp (Vòng 3, Phần A)

Đo ngày 21/12/2026 trên i5-11400H, chỉ CPU, int8, lọc VAD bật, không dùng từ điển. Mỗi cấu hình chạy 2 lượt; WER hai lượt giống hệt
nhau, RTF lấy trung vị. WER gộp = tổng lỗi / tổng từ.

- Nguồn số: `*_v3-vi-r1.csv`, `*_v3-vi-r2.csv`; bản nhận dạng và từng từ sai ở `hyp/`.
- Lập lại bảng: `python scripts/measure_summary.py "docs/measurements/*_v3-vi-r?.csv"`.

## Tổng hợp (4 clip, 209 s)

| Mô hình | WER gộp | CER gộp | RTF |
|---|---|---|---|
| small | 19,4% | 10,1% | 0,27 |
| medium | 11,6% | 5,9% | 0,65 |
| **large-v3-turbo** | **6,2%** | **3,2%** | **0,43** |

**Kết luận:** thứ hạng không đổi so với Vòng 2. Turbo ít lỗi nhất ở cả 4 clip và nhanh hơn medium, nên giữ làm mặc định cho tiếng Việt.

## Theo clip (WER / RTF)

| Clip | Điều kiện | small | medium | large-v3-turbo |
|---|---|---|---|---|
| vietnamese (41 s) | Đọc tin, có tên riêng nước ngoài | 15,4% / 0,27 | 11,5% / 0,68 | 6,9% / 0,52 |
| north (49 s) | Giọng Bắc, mic laptop, âm thanh rõ | 7,5% / 0,28 | 5,8% / 0,70 | 2,3% / 0,40 |
| north_noise (49 s) | `north` trộn tiếng ồn, SNR khoảng 7 dB | 11,6% / 0,27 | 5,8% / 0,64 | 2,9% / 0,43 |
| central (69 s) | Giọng Hà Tĩnh, điện thoại, âm thanh nhỏ | 42,2% / 0,26 | 23,1% / 0,59 | 12,7% / 0,40 |

- **Giọng vùng miền ảnh hưởng nhiều hơn tiếng ồn.** Với turbo, thêm tiếng ồn chỉ tăng WER 0,6 điểm, còn clip giọng Hà Tĩnh cao hơn
  clip giọng Bắc 10,4 điểm. Clip Hà Tĩnh cũng thu nhỏ hơn 13 dB và dùng thiết bị khác, nên chưa tách riêng được phần do giọng.
- **Không bịa chữ khi không có tiếng người.** `noise.mkv` (45 s tiếng bếp củi và gió) cho 0 đoạn ở cả 3 mô hình: VAD lọc hết.

## Lỗi điển hình

Các cặp dưới đây lấy từ danh sách từ sai của ba clip mới; dạng "đúng → máy viết".

| Mô hình | Gần âm, sai dấu thanh | Thiếu từ | Thừa từ |
|---|---|---|---|
| small | lấp → lớp, trọn → chọn, giữ → giúp, quả → quá | lặng, đúng | được |
| medium | trọn → chọn, tĩnh → tính, toán → toàn, giữ → giữa | hít, đúng | được |
| large-v3-turbo | giải → dạy, toán → toàn, não → nao, bền → bên | hít, đúng | được |

Gần như mọi lỗi là nhầm từ gần âm hoặc sai dấu thanh. Ba clip mới không có tên riêng hay từ mượn, nên nhóm lỗi này chỉ đánh giá được
trên clip `vietnamese`.

## Giới hạn của tập thử

- `north` và `central` đọc **cùng một đoạn văn**, và `north_noise` dựng từ `north`. Vì vậy 4 clip chỉ có 2 nội dung khác nhau.
- `north_noise` là clip **trộn**, không phải thu trong môi trường ồn thật.
- Cả ba clip mới đều là giọng đọc; chưa có hội thoại tự nhiên, giọng miền Nam hay bài giảng CNTT. Vì thế chưa đo thêm được từ điển.
- Bản chuẩn của `north` và `central` giống nhau từng chữ, có thể chép từ kịch bản. Vài chỗ cả 3 mô hình cùng nghe khác bản chuẩn:
  `north` thừa một từ "được"; `central` "hiện đại" thành "hiện nay" và thiếu "đúng". Cần nghe lại: nếu người đọc nói đúng như vậy thì
  WER thật thấp hơn con số trên.
