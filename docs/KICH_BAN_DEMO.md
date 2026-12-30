# Kịch bản video demo SubStudio (≈ 6:00, không tiếng, chú thích bằng chữ)

Tài liệu gồm 4 phần: (A) quy ước chung, (B) chuẩn bị trước khi quay, (C) kịch bản 13 cảnh theo mốc thời gian, (D) mẹo quay và dựng.
Mốc thời gian trong phần C là **thời gian trên video thành phẩm**, sau khi đã cắt và tua nhanh, không phải thời gian quay thật.

---

## A. Quy ước chung

### A.1. Ba loại chú thích

| Ký hiệu | Loại | Vị trí trên khung hình | Kiểu chữ | Thời gian hiện |
|---|---|---|---|---|
| **[T]** | Tiêu đề cảnh, ví dụ "③ Tạo phụ đề bằng AI" | **Góc trên-phải**, đè lên khoảng trống bên phải nút "Xuất" của thanh công cụ (chỗ này luôn trống) | Trắng, nền xanh đậm bo góc, cỡ 36–40 px | Suốt cảnh. Hiện mờ dần vào 0,3 s, mờ dần ra 0,3 s |
| **[G]** | Giải thích việc đang làm | **Giữa đáy**, cách mép dưới khoảng 8% chiều cao | Trắng, nền đen mờ 70%, cỡ 44–48 px, tối đa 2 dòng, mỗi dòng ≤ 55 ký tự | Theo bảng. Tối thiểu 3 s |
| **[P]** | Nhãn phím tắt, ví dụ `Ctrl+Enter` | Ngay trên hộp [G] | Kiểu nút bàn phím: chữ đen, nền trắng, viền xám | 2 s, hiện đúng lúc bấm phím |

**Ngoại lệ vị trí [G]:** khi chỗ đang zoom nằm ở nửa dưới màn hình (khung sửa dòng, bảng kiểm tra, thanh trạng thái, thanh tiến trình),
đưa [G] lên **giữa đỉnh**, ngay dưới [T], để chú thích không che nội dung. Trong bảng ghi rõ "[G] đỉnh" ở những chỗ đó.

Thêm hai loại đánh dấu:
- **Vòng đỏ** (viền đỏ 4 px quanh nút được bấm): 1,5 s, hiện trước khi bấm 0,5 s.
- **Huy hiệu "×4"** (góc trên-trái): chỉ hiện khi đoạn đó được tua nhanh.

### A.2. Quy tắc thời gian chú thích

- Thời gian hiện = 1 s + 1 s cho mỗi 12 ký tự, tối thiểu 3 s. Ví dụ câu 48 ký tự hiện 5 s.
- Không cho hai hộp [G] hiện cùng lúc. Hộp sau thay hộp trước, chuyển mờ 0,2 s.
- Chú thích hiện **cùng lúc hoặc trước** thao tác 0,5 s, để người xem biết cần nhìn vào đâu.

### A.3. Quy ước zoom

| Mức | Dùng khi | Ghi trong bảng |
|---|---|---|
| 1,0× | Toàn màn hình, để thấy bố cục | Toàn cảnh |
| 1,5× | Một khung lớn: video, bảng phụ đề, khung sửa, bảng kiểm tra | Zoom 1,5× → tên khung |
| 2,0× | Hộp thoại nhỏ, một nút, ô giờ, bộ đếm | Zoom 2× → tên chỗ |

- Chuyển zoom vào hoặc ra mất 0,5 s, kiểu chuyển "ease in-out".
- Sau khi zoom xong, giữ yên ít nhất 1 s rồi mới thao tác.
- Không zoom lúc đang kéo chuột nhanh, vì người xem sẽ chóng mặt.

Bố cục cửa sổ chính (để tìm vị trí zoom):

```
┌ Menu + thanh công cụ ─────────────────────────────── [T] ở đây ┐
│ Tên dự án, thông tin video                                     │
├──────────── KHUNG VIDEO ────────┬──────── BẢNG PHỤ ĐỀ ─────────┤
│ (trên-trái)                     │ (trên-phải)                  │
│ DẢI DẠNG SÓNG                   │                              │
│ ▶  Lặp dòng  ──thanh tua──  giờ │ dòng tóm tắt "11 phụ đề · …" │
├──── KHUNG SỬA DÒNG (giữa): ô chữ trái · ô giờ + nút phải ──────┤
├──── BẢNG KIỂM TRA (dưới): 3 nút + danh sách lỗi ───────────────┤
└──── Thanh trạng thái (đáy): thông báo · tiến trình · Hủy ──────┘
```

---

## B. Chuẩn bị trước khi quay (làm theo thứ tự)

### B.1. Máy và Windows

1. Độ phân giải màn hình **1920×1080**. Thu phóng (Scale) **100%** hoặc 125% và giữ nguyên trong suốt buổi quay.
2. Bật **Không làm phiền** (Do not disturb) để không bật thông báo.
3. Đóng mọi ứng dụng khác. Ẩn biểu tượng màn hình nền. Dùng hình nền một màu.
4. Tăng cỡ con trỏ chuột lên mức 2: Settings → Accessibility → Mouse pointer and touch.
5. Phần mềm quay: **OBS Studio** (miễn phí), Display Capture, 1920×1080, 60 fps, ghi định dạng MKV
   (sau đó dùng File → Remux Recordings để đổi sang MP4).
6. Phần mềm dựng: **CapCut desktop** hoặc **DaVinci Resolve** (cả hai làm được zoom bằng keyframe và chèn chữ).

### B.2. Dữ liệu demo

1. Tạo thư mục `D:\Demo\` với ba thư mục con:
   - `D:\Demo\SubStudio\`: bản giải nén của `SubStudio.zip` v1.1.
   - `D:\Demo\video\`: video dùng để demo.
   - `D:\Demo\DuAn\`: nơi lưu dự án.
   Dùng `D:\Demo\` để hộp chọn tệp **không hiện `C:\Users\<tên máy>`**.
2. Chép video vào `D:\Demo\video\`:
   - `samples\vietnamese_crop.mkv` → đổi tên thành `ban_tin.mkv`.
     **Không dùng `vietnamese.mkv`**, vì bản đó lộ các tab trình duyệt cá nhân.
   - `samples\no_audio.mkv` → đổi tên thành `khong_tieng.mkv` (dùng ở cảnh 2).
3. Mô hình **large-v3-turbo phải có sẵn** trong `D:\Demo\SubStudio\models\`. Chép từ `models\` của máy dev, đừng để phần mềm tải lúc quay.
4. Sao lưu thiết lập trước khi tập dượt (để sau đó trả lại danh sách "Dự án gần đây" sạch):
   ```powershell
   reg export "HKCU\Software\SubStudio\SubStudio" D:\Demo\thiet_lap_goc.reg /y
   ```
5. Tạo sẵn 3 dự án để màn hình chào không trống, ví dụ "Phỏng vấn miền Bắc" (`north.mkv`), "Giọng miền Trung" (`central.mkv`),
   "English lecture" (`english.mkv`). Lưu cả ba trong `D:\Demo\DuAn\`.
6. Chuẩn bị cho cảnh 11 (quay riêng, sau cảnh chính):
   - Dự án "Video bị di chuyển": tạo từ một bản sao video, rồi đổi tên tệp video đó, để khi mở sẽ hiện hộp "Tìm video…".
7. Thiết lập ban đầu: Chủ đề **Sáng**, Kiểu phụ đề **mặc định**, Quy tắc **mặc định Netflix**, VAD **bật**.

### B.3. Tập dượt một lần (bắt buộc)

1. Làm trọn kịch bản một lần, với tên dự án khác (ví dụ "Tập dượt"). Lần chạy này cũng làm nóng bộ nhớ đệm, nên bước nạp mô hình lúc quay sẽ nhanh hơn.
2. Ghi lại các con số thật, rồi điền vào các ô **[…]** trong kịch bản:
   - số dòng phụ đề AI tạo ra;
   - thời gian nhận dạng;
   - số dòng có ⚠;
   - số kết quả khi tìm "Sekihara";
   - số chỗ "hiệp 3";
   - số cảnh báo trước khi xuất.
3. Xem lại những chỗ kịch bản dựa vào: dòng 1 có chữ "Tự cố" (đúng là "Sự cố"); có dòng chứa "khiến phần sau đầu…" để tách dòng.
   Nếu kết quả khác, chọn câu tương tự và sửa chú thích cho khớp.
4. Trả lại thiết lập, rồi xóa thư mục dự án "Tập dượt":
   ```powershell
   reg import D:\Demo\thiet_lap_goc.reg
   ```

---

## C. Kịch bản chi tiết

Cách đọc bảng: mỗi dòng là một nhịp. Cột **Giữ** là số giây để yên màn hình, sau thao tác, trên video thành phẩm.

### Cảnh 0. Mở đầu (0:00 – 0:30), thẻ chữ, không quay màn hình

Nền xanh đậm hoặc đen, chữ trắng căn giữa, mỗi thẻ mờ dần vào/ra 0,4 s.

| Mốc | Nội dung thẻ | Vị trí | Hiện |
|---|---|---|---|
| 0:00–0:06 | **SubStudio**<br>Tạo và biên tập phụ đề video bằng AI<br>(dòng nhỏ) Đồ án học phần Phát triển phần mềm ứng dụng · [Họ tên] · [Lớp] | Giữa | 6 s |
| 0:06–0:13 | Làm phụ đề thủ công: nghe, gõ chữ, căn giờ từng câu.<br>**Rất mất thời gian.** | Giữa | 7 s |
| 0:13–0:23 | SubStudio giúp gì?<br>① AI tự nghe và viết phụ đề có mốc thời gian<br>② Công cụ sửa nhanh và kiểm tra lỗi<br>③ Xuất SRT, VTT, ASS hoặc video có phụ đề | Giữa, ba ý hiện lần lượt, mỗi ý cách nhau 1,5 s | 10 s |
| 0:23–0:30 | Chạy hoàn toàn trên máy: không tài khoản, không gửi dữ liệu đi<br>(dòng nhỏ) Python · PySide6 · faster-whisper · FFmpeg · SQLite | Giữa | 7 s |

### Cảnh 1. Khởi động (0:30 – 0:50)

[T] "① Khởi động" từ 0:30 đến 0:50.

| Mốc | Quay gì | Camera | Chú thích | Giữ |
|---|---|---|---|---|
| 0:30 | Cửa sổ Explorer mở `D:\Demo\SubStudio\`. Rê chuột đến `SubStudio.exe` | Toàn cảnh, rồi zoom 1,5× vào danh sách tệp | [G] "Giải nén rồi chạy SubStudio.exe — không cần cài đặt" (0:30–0:35) | 2 s |
| 0:35 | Bấm đúp `SubStudio.exe`. Màn hình chào hiện ra | Zoom ra 1,0× | [G] "Khởi động dưới 1 giây" (0:36–0:39) | 2 s |
| 0:39 | Rê chuột chậm qua hai nút "Dự án mới…" và "Mở dự án…" | Zoom 1,5× → nửa trái | [G] "Tạo dự án mới hoặc mở dự án có sẵn" (0:39–0:43) | 1 s |
| 0:43 | Rê chuột qua các thẻ "Dự án gần đây" | Lia sang nửa phải (pan 0,5 s), giữ 1,5× | [G] "Dự án gần đây: tên, độ dài video, số phụ đề, lần sửa cuối" (0:43–0:49) | 3 s |
| 0:49 | — | Zoom ra 1,0× | — | 1 s |

### Cảnh 2. Tạo dự án mới (0:50 – 1:20)

[T] "② Tạo dự án" từ 0:50 đến 1:20.

| Mốc | Quay gì | Camera | Chú thích | Giữ |
|---|---|---|---|---|
| 0:50 | Bấm "Dự án mới…" (có vòng đỏ). Hộp "Dự án mới" hiện ra | Zoom 2× → hộp thoại | [G] "Mỗi dự án gắn với đúng một video" (0:50–0:54) | 1 s |
| 0:54 | Bấm "Chọn video…" → chọn `khong_tieng.mkv` → Open | Giữ 2× | [G] "Thử chọn một video không có tiếng…" (0:54–0:58) | — |
| 0:58 | Hộp báo lỗi tiếng Việt hiện ra | Giữ 2× trên hộp lỗi | [G] "…phần mềm kiểm tra trước và từ chối, báo lỗi dễ hiểu" (0:58–1:03) | **3 s** (để đọc được hộp lỗi) |
| 1:03 | Bấm OK → "Chọn video…" lần nữa → chọn `ban_tin.mkv` | 2× | — | 1 s |
| 1:06 | Ô "Tên dự án" tự điền "ban_tin". Xóa đi, gõ **Bản tin Rizin** | Zoom 2× → ô Tên dự án | [G] "Tên dự án tự điền theo tên tệp, sửa được" (1:06–1:10) | 1 s |
| 1:10 | Rê chuột qua ô "Lưu trong" (`D:\Demo\DuAn`) → bấm OK | 2× | [G] "Mọi dữ liệu dự án nằm trong một thư mục trên máy" (1:10–1:15) | — |
| 1:15 | Cửa sổ chính hiện ra, video đã nạp, bảng phụ đề trống | Zoom ra 1,0× | [G] "Dự án đã tạo — chưa có phụ đề" (1:15–1:19) | 3 s |

### Cảnh 3. Tạo phụ đề bằng AI (1:20 – 2:00)

[T] "③ Tạo phụ đề bằng AI" từ 1:20 đến 2:00.

| Mốc | Quay gì | Camera | Chú thích | Giữ |
|---|---|---|---|---|
| 1:20 | Bấm "Tạo phụ đề" trên thanh công cụ (vòng đỏ). Hộp "Tạo phụ đề tự động" hiện ra | Zoom 2× → hộp thoại | [P] `Ctrl+R` · [G] "Chọn ngôn ngữ và mô hình nhận dạng" (1:20–1:24) | 1 s |
| 1:24 | Mở ô Ngôn ngữ → chọn **Tiếng Việt**. Ô Mô hình tự nhảy sang "large-v3-turbo — chính xác nhất…" | Giữ 2× | [G] "Chọn Tiếng Việt → tự chọn mô hình chính xác nhất" (1:24–1:29) | **2 s** |
| 1:29 | Mở ô Mô hình để thấy cả 5 mô hình (có ghi đã tải hay chưa) → đóng lại, không đổi | Giữ 2× | [G] "5 mô hình, từ nhanh nhất đến chính xác nhất" (1:29–1:33) | 1 s |
| 1:33 | Bấm **Bắt đầu**. Thanh trạng thái ghi "Đang nạp mô hình…" | Zoom 1,5× → thanh trạng thái (đáy) | [G] đỉnh: "Chạy trên CPU của máy, không cần Internet" (1:33–1:37) | — |
| 1:37 | Thanh tiến trình chạy %. **Tua ×4.** Trong lúc chờ: bấm thử menu "Tệp" rồi đóng lại, kéo thanh tua video | Zoom ra 1,0×. Huy hiệu **×4** | [G] "Nhận dạng chạy nền — giao diện vẫn dùng bình thường" (1:37–1:43) | — |
| 1:43 | Hết tiến trình. Bảng phụ đề đầy các dòng | 1,0×, rồi zoom 1,5× → bảng phụ đề | [G] "41 giây video → [N] dòng phụ đề sau [X] giây" (1:44–1:49) | **3 s** |
| 1:49 | Rê chuột dọc cột ⚠, rồi cột CPS | Giữ 1,5× trên bảng | [G] "⚠ = AI không chắc, nên nghe lại · CPS đỏ = đọc không kịp" (1:50–1:56) | 2 s |
| 1:56 | — | Zoom ra 1,0× | — | 1 s |

> Thời gian thật của bước này khoảng 20–25 giây (đo trên i5-11400H). Sau khi tua ×4, đoạn 1:37–1:43 chỉ còn khoảng 6 giây.

### Cảnh 4. Xem video đồng bộ phụ đề (2:00 – 2:25)

[T] "④ Phát video đồng bộ" từ 2:00 đến 2:25.

| Mốc | Quay gì | Camera | Chú thích | Giữ |
|---|---|---|---|---|
| 2:00 | Bấm dòng 1 trong bảng → nhấn **Space** để phát | 1,0× | [P] `Space` · [G] "Bấm một dòng → video nhảy tới đó" (2:00–2:04) | — |
| 2:04 | Video phát 6–7 giây: phụ đề chạy trên hình, bảng tự chọn dòng đang nói | Zoom 1,5× → khung video, rồi lia sang bảng ở 2:08 | [G] "Phụ đề đổi theo từng khung hình" (2:04–2:08), rồi [G] "Bảng tự chọn dòng đang nói" (2:08–2:11) | — |
| 2:11 | Space để dừng. Bấm dòng 4 → bấm nút **Lặp dòng** → Space | Zoom 2× → nút "Lặp dòng" và thanh tua | [G] "Lặp dòng: nghe đi nghe lại một câu khó" (2:12–2:17) | — |
| 2:17 | Để video lặp hết 2 vòng (thanh tua nhảy về đầu dòng). Space dừng, tắt Lặp dòng | Zoom 1,5× → khung video | [P] `← →` · [G] "Phím ← → tua 1 giây · Shift+← → tua 5 giây" (2:19–2:24) | 1 s |

### Cảnh 5. Sửa nội dung, tách, gộp, hoàn tác (2:25 – 3:00)

[T] "⑤ Sửa phụ đề" từ 2:25 đến 3:00.

| Mốc | Quay gì | Camera | Chú thích | Giữ |
|---|---|---|---|---|
| 2:25 | Bấm dòng 1 ("**Tự cố** xảy ra khi hiệp 3…") | Zoom 1,5× → khung sửa dòng | [G] đỉnh: "AI nghe nhầm: 'Tự cố' → đúng là 'Sự cố'" (2:25–2:30) | 1 s |
| 2:29 | Bôi đen "Tự", gõ "Sự", nhấn **Ctrl+Enter** | Zoom 2× → ô chữ | [P] `Ctrl+Enter` · [G] đỉnh: "Sửa chữ rồi Ctrl+Enter để lưu" (2:30–2:34) | 1 s |
| 2:34 | Bảng cập nhật dòng 1 | Lia lên bảng, 1,5× | [G] "Tự lưu ngay — không cần nút Lưu dự án" (2:34–2:38) | 1 s |
| 2:38 | Nhấn **F8** → chọn dòng ⚠ kế tiếp → nghe (Lặp dòng) → bấm **Đánh dấu đã xem** → ⚠ biến mất | 1,5× → khung sửa, rồi bảng | [P] `F8` · [G] đỉnh: "F8: tới dòng cần xem · 'Đánh dấu đã xem' tắt cờ ⚠" (2:38–2:45) | 1 s |
| 2:45 | Chọn dòng "…xuống sàn khiến / phần sau đầu…". Đặt con trỏ chữ trước "phần" → **Ctrl+T** → thành 2 dòng | Zoom 2× → ô chữ, rồi 1,5× → bảng | [P] `Ctrl+T` · [G] "Tách dòng tại con trỏ — giờ chia theo mốc từng từ của AI" (2:46–2:52) | 1 s |
| 2:52 | **Ctrl+Z** (trở về 1 dòng) → **Ctrl+Y** (lại 2 dòng) → **Ctrl+M** (gộp lại) | Giữ 1,5× → bảng | [P] `Ctrl+Z` `Ctrl+Y` `Ctrl+M` · [G] "Hoàn tác · Làm lại · Gộp với dòng sau" (2:53–2:58) | 2 s |

### Cảnh 6. Căn thời gian (3:00 – 3:30)

[T] "⑥ Căn thời gian" từ 3:00 đến 3:30.

| Mốc | Quay gì | Camera | Chú thích | Giữ |
|---|---|---|---|---|
| 3:00 | Rê chuột lên dải dạng sóng, lăn chuột để phóng to | Zoom 2× → dải dạng sóng | [G] "Dải dạng sóng: chỗ cao là có tiếng, mỗi khối là một dòng" (3:00–3:06) | 1 s |
| 3:06 | Bấm vào một khối → bảng chọn dòng đó. Kéo **mép phải** khối sang trái khoảng 0,3 s, đến chỗ sóng hết tiếng | Giữ 2× | [G] "Kéo mép khối để căn giờ theo sóng âm" (3:07–3:12) | 2 s |
| 3:13 | Lia xuống ô "Kết thúc" trong khung sửa: giờ đã đổi | Zoom 2× → ô giờ | [G] đỉnh: "Giờ cập nhật ngay, hoàn tác được" (3:13–3:16) | 1 s |
| 3:17 | Chọn một dòng → phát. Đúng lúc câu bắt đầu thì nhấn **[**, lúc hết câu nhấn **]** | Zoom 1,5× → khung sửa (thấy cả ô giờ và nút) | [P] `[` rồi `]` · [G] đỉnh: "Vừa nghe vừa bấm [ và ] để đặt đầu và cuối" (3:17–3:23) | 1 s |
| 3:24 | Bấm nút **+100** hai lần ở ô Bắt đầu | Zoom 2× → nút ±100 | [G] đỉnh: "Chỉnh tinh từng 0,1 giây" (3:24–3:28) | 1 s |

### Cảnh 7. Tìm và thay thế (3:30 – 3:50)

[T] "⑦ Tìm và thay thế" từ 3:30 đến 3:50.

| Mốc | Quay gì | Camera | Chú thích | Giữ |
|---|---|---|---|---|
| 3:30 | Nhấn **Ctrl+H**: thanh tìm hiện ra | Zoom 1,5× → thanh tìm và bảng | [P] `Ctrl+H` | — |
| 3:31 | Gõ "Sekihara" → bộ đếm hiện "1/[4]" → Enter hai lần, dòng được chọn đổi theo | Zoom 2× → bộ đếm | [G] "Tìm: bộ đếm cho biết đang ở kết quả thứ mấy" (3:32–3:36) | 1 s |
| 3:37 | Xóa ô tìm, gõ "hiệp 3". Ô Thay bằng gõ "hiệp ba" → bấm **Thay tất cả** | 1,5× | [G] "Thay tất cả [2] chỗ một lần — một lần Ctrl+Z là hoàn tác" (3:39–3:45) | 2 s |
| 3:46 | Nhấn Esc đóng thanh | 1,0× | [P] `Esc` | 2 s |

### Cảnh 8. Kiểm tra lỗi trước khi xuất (3:50 – 4:30)

[T] "⑧ Kiểm tra lỗi" từ 3:50 đến 4:30.

| Mốc | Quay gì | Camera | Chú thích | Giữ |
|---|---|---|---|---|
| 3:50 | Nhấn **F7**: bảng kiểm tra hiện ở dưới | Zoom 1,5× → bảng kiểm tra | [P] `F7` · [G] đỉnh: "Bảng kiểm tra tự cập nhật sau mỗi lần sửa" (3:50–3:55) | 1 s |
| 3:55 | Rê chuột qua dòng tóm tắt "0 lỗi nghiêm trọng · [n] cảnh báo" và vài dòng cảnh báo | Giữ 1,5× | [G] đỉnh: "11 loại lỗi theo chuẩn phụ đề: độ dài, tốc độ đọc, chồng lấn…" (3:56–4:02) | — |
| 4:02 | **Tạo lỗi thử:** chọn dòng 2, sửa ô Kết thúc muộn hơn giờ bắt đầu của dòng 3 khoảng 1 giây → Enter. Dòng 2 hóa đỏ ✖ | Zoom 1,5× → bảng phụ đề | [G] "Thử làm hai dòng chồng lên nhau → báo đỏ ✖" (4:02–4:07) | 1 s |
| 4:08 | Nhấn **Ctrl+E** (xuất SRT): hộp "Chưa thể xuất: còn 1 lỗi nghiêm trọng cần sửa trước." | Zoom 2× → hộp thông báo | [P] `Ctrl+E` · [G] "Còn lỗi nghiêm trọng thì không cho xuất" (4:09–4:13) | **3 s** |
| 4:13 | Bấm OK → bấm nút **Sửa chồng lấn** trong bảng kiểm tra → dòng hết đỏ | Zoom 1,5× → bảng kiểm tra | [G] đỉnh: "Sửa tự động một nút bấm" (4:14–4:18) | 1 s |
| 4:19 | Bấm **Nới thời gian (mọi dòng đọc nhanh)** → số cảnh báo CPS giảm | Zoom 2× → dòng tóm tắt | [G] đỉnh: "Nới thời gian vào khoảng trống, để người xem kịp đọc" (4:20–4:26) | 2 s |
| 4:27 | Nhấn **F8** hai lần, dòng lỗi được chọn lần lượt | 1,0× | [P] `F8` · [G] "F8 / Shift+F8: đi qua từng lỗi" (4:27–4:30) | — |

### Cảnh 9. Cài đặt: giao diện tối, kiểu phụ đề (4:30 – 4:55)

[T] "⑨ Cài đặt" từ 4:30 đến 4:55.

| Mốc | Quay gì | Camera | Chú thích | Giữ |
|---|---|---|---|---|
| 4:30 | Nhấn **Ctrl+,** → hộp "Cài đặt", thẻ Chung | Zoom 2× → hộp thoại | [P] `Ctrl+,` | — |
| 4:31 | Chủ đề chọn **Tối** → bấm Lưu → cả giao diện chuyển tối | Zoom ra 1,0× đúng lúc chuyển | [G] "Giao diện sáng / tối / theo Windows" (4:32–4:36) | **2 s** |
| 4:37 | Mở lại Cài đặt → thẻ **Kiểu phụ đề**. Đổi Màu chữ thành vàng, Cỡ chữ lớn hơn. Ô xem trước đổi theo | Zoom 2× → ô xem trước | [G] "Kiểu chữ cho tệp ASS và video xuất ra, có xem trước" (4:38–4:44) | 1 s |
| 4:45 | Bấm sang thẻ **Quy tắc phụ đề**, rê chuột qua 7 ô số và nút "Về mặc định Netflix" → bấm Lưu | Giữ 2× | [G] "Quy tắc theo chuẩn Netflix, chỉnh riêng cho từng dự án" (4:46–4:52) | 1 s |
| 4:53 | — | Zoom ra 1,0× | — | 2 s |

### Cảnh 10. Xuất phụ đề và video (4:55 – 5:35)

[T] "⑩ Xuất kết quả" từ 4:55 đến 5:35.

| Mốc | Quay gì | Camera | Chú thích | Giữ |
|---|---|---|---|---|
| 4:55 | Bấm mũi tên của nút **Xuất ▾**: thấy 4 lựa chọn | Zoom 2× → menu Xuất | [G] "Xuất SRT · VTT · ASS · video có phụ đề" (4:55–4:59) | 1 s |
| 4:59 | Chọn SRT → hộp "Phụ đề còn [n] cảnh báo… Vẫn xuất?" → bấm **Có** → hộp lưu (thư mục `exports`) → Save | 2× → hộp hỏi | [G] "Chỉ còn cảnh báo: hỏi lại, người dùng quyết định" (5:00–5:05) | 1 s |
| 5:06 | Mở tệp `.srt` vừa xuất bằng Notepad trong 3 s | Zoom 1,5× → nội dung tệp | [G] "Tệp SRT chuẩn, UTF-8, giữ đúng dấu tiếng Việt" (5:06–5:10) | 2 s |
| 5:11 | Quay lại SubStudio → **Ctrl+Alt+E** (xuất video) → Save. Tiến trình % chạy khoảng 8 s (**không tua**) | Zoom 1,5× → thanh trạng thái | [P] `Ctrl+Alt+E` · [G] đỉnh: "Xuất video MP4 có phụ đề in sẵn, chạy nền, hủy được" (5:12–5:18) | — |
| 5:19 | Xong. Mở tệp MP4 bằng ứng dụng Media Player của Windows, phát 6–8 s: phụ đề **vàng** (theo kiểu vừa đặt) in trên hình | Toàn cảnh 1 s, rồi zoom 1,5× → vùng phụ đề trên video | [G] "Video thành phẩm: phụ đề in sẵn, xem ở bất kỳ đâu" (5:21–5:27) | — |
| 5:28 | Đóng Media Player | 1,0× | [G] "41 giây video → xuất xong trong khoảng 8 giây" (5:29–5:34) | 1 s |

### Cảnh 11. Các chức năng khác (5:35 – 5:50), dựng nhanh, mỗi cảnh 3–4 s

[T] "⑪ Và còn nữa…" từ 5:35 đến 5:50. Quay từng đoạn riêng, cắt ghép nhanh nối tiếp nhau.

| Mốc | Quay gì | Camera | Chú thích |
|---|---|---|---|
| 5:35–5:39 | **Dự án → Từ điển dự án…**: hộp có sẵn 3 dòng "Rizin / Sekihara / Akira Shibata" | 2× → hộp thoại | [G] "Từ điển dự án: dạy AI viết đúng tên riêng" |
| 5:39–5:43 | **Tệp → Nhập phụ đề (SRT/VTT)…**: chọn tệp `.srt` vừa xuất → bảng nạp lại | 1,5× → bảng | [G] "Nhập phụ đề có sẵn để sửa tiếp" |
| 5:43–5:47 | Mở dự án "Video bị di chuyển": hộp hỏi "Tìm video…" / "Mở không có video" | 2× → hộp thoại | [G] "Video bị di chuyển? Liên kết lại, không mất phụ đề" |
| 5:47–5:50 | Đóng SubStudio → mở lại → bấm thẻ "Bản tin Rizin": mọi chỉnh sửa còn nguyên | 1,0× | [G] "Tự lưu mọi thao tác — mở lại là tiếp tục" |

### Cảnh 12. Kết (5:50 – 6:00), thẻ chữ

| Mốc | Nội dung | Vị trí | Hiện |
|---|---|---|---|
| 5:50–5:56 | **Kết quả**<br>21/22 yêu cầu chức năng hoàn thành<br>614 kiểm thử tự động · 33 ca kiểm thử chức năng đạt<br>Sai số tiếng Việt (WER) 6,2% với mô hình large-v3-turbo | Giữa, các dòng hiện lần lượt cách nhau 0,8 s | 6 s |
| 5:56–6:00 | **SubStudio** — Cảm ơn thầy cô đã theo dõi | Giữa | 4 s |

> Các con số ở thẻ cuối lấy từ `docs/report/FACTS.md`: 21/22 FR, 614 test, WER gộp 4 clip của turbo 6,2%.
> Thẻ ghi "33 ca đạt" là cách nói gọn. Thực tế TC-07 "Đạt có hạn chế". Nếu muốn chặt chẽ, ghi "33 ca kiểm thử chức năng".

---

## D. Mẹo quay và dựng

### D.1. Khi quay

1. **Quay từng cảnh thành một tệp riêng.** Hỏng cảnh nào chỉ quay lại cảnh đó.
2. **Đi chuột chậm, đường thẳng.** Trước mỗi lần bấm, dừng chuột trên nút khoảng 1 giây. Khi dựng sẽ có chỗ đặt vòng đỏ và chú thích.
3. **Sau mỗi kết quả, để yên 3 giây**, dài hơn cột "Giữ" trong bảng. Thừa thì cắt bớt dễ, thiếu thì không kéo dài được.
4. Gõ phím vừa phải. Gõ nhầm thì gõ lại cả câu, rồi cắt đoạn nhầm khi dựng.
5. Giữa cảnh 9 và cảnh 10, giao diện đang ở chủ đề **Tối**. Nếu quay lại cảnh 10, nhớ để nguyên chủ đề Tối cho liền mạch.
6. Quay xong, khôi phục thiết lập bằng `reg import D:\Demo\thiet_lap_goc.reg`.

### D.2. Khi dựng

1. Đặt khung dự án 1920×1080, 30 hoặc 60 fps, xuất MP4 H.264, bitrate ≥ 12 Mbps, để chữ trên giao diện không bị nhòe.
2. Làm theo thứ tự: cắt thô → tua ×4 ở cảnh 3 → zoom (keyframe) → chú thích → vòng đỏ, nhãn phím → chuyển cảnh.
3. Chuyển giữa các cảnh: hòa mờ (cross dissolve) 0,3 s. Trong một cảnh: cắt thẳng, không hiệu ứng.
4. Tạo sẵn **mẫu** cho [T], [G], [P] (CapCut: lưu vào "Text template"; DaVinci: Fusion Title). Dùng lại cho đồng nhất.
5. Không dùng nhạc nền (theo yêu cầu video không tiếng). Nếu sau này muốn thêm, chọn nhạc không lời, âm lượng thấp, có giấy phép dùng tự do.
6. Xem lại toàn bộ ở tốc độ 1× **mà không đọc kịch bản**. Chỗ nào không kịp đọc chữ thì kéo dài thời gian giữ.

### D.3. Kiểm tra trước khi nộp

- [ ] Không lộ đường dẫn `C:\Users\…`, tên tài khoản, tab trình duyệt hay thông báo cá nhân.
- [ ] Mọi chú thích đúng chính tả, có dấu đầy đủ.
- [ ] Các ô **[…]** đã thay bằng số thật đo lúc tập dượt.
- [ ] Tổng thời lượng 5:45 – 6:15.
- [ ] Tiêu đề cảnh [T] đánh số liên tục từ ① đến ⑪.
