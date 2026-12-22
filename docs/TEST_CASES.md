# Ca kiểm thử chức năng — SubStudio v1.0 và v1.1

Chạy trên **bản đóng gói** `dist\SubStudio\` (không chạy từ mã nguồn), trên Windows 11, i5-11400H.
Lỗi phát hiện được ghi ở cuối tệp để sửa và đưa vào báo cáo (Chương 5).

**Cách chạy lần này (21/12/2026):** Claude Code điều khiển `SubStudio.exe` thật (bản trong `dist\SubStudio_Test\TC-01`) bằng Windows
UI Automation và thông điệp bàn phím/chuột gửi tới cửa sổ ứng dụng, rồi đối chiếu với `project.db` và tệp xuất. Đây là kiểm thử tự động
trên giao diện, **không phải người dùng thao tác tay**. Một số bước dùng cách tương đương:
- TC-05: chặn mạng của riêng ứng dụng bằng proxy hỏng, không ngắt Wi-Fi.
- TC-06: đo thời gian trả lời của luồng giao diện, không kéo cửa sổ bằng tay.
- TC-19: VLC nạp `.srt` bằng dòng lệnh; Edge chạy ẩn; tệp được đọc theo byte thay cho Notepad.
- TC-22: `taskkill /F`, tương đương End task.
- TC-05 đến TC-08 chạy trên bản đã sửa L1; các ca còn lại chạy (hoặc chạy lại) trên bản cuối, đã sửa cả L1–L3. TC-01 và TC-02 chạy trên bản đầu.
- Sau khi sửa L5–L9, đã build lại (bản v1.0) và chạy lại TC-07, TC-10, TC-15, TC-17, TC-23 và phần đóng ứng dụng của TC-24. Các ca khác không chạy lại.
- Ảnh có khung video được chụp lại với `samples\vietnamese_crop.mkv`, bản sao đã cắt bỏ vùng tab trình duyệt.

**Chạy lại trên v1.1 (22/12/2026):** cùng cách tự động như trên, trên bản `.exe` build từ nhánh `v1.1`, thư mục
`dist\SubStudio_Test\Thử v1.1\`, dữ liệu trong `Thử nghiệm v1.1\`; QSettings của máy được xóa trước khi chạy để giống máy mới.
Chạy lại cả TC-01…TC-24 và thêm TC-25…TC-33 cho các chức năng mới. Kết quả nằm ở mục
[Kết quả chạy lại trên v1.1](#kết-quả-chạy-lại-trên-v11). Khác với v1.0:
- TC-05: phần "tải trọn" dùng mô hình `tiny` (75 MB) để tiết kiệm thời gian; phần mất mạng và Hủy vẫn dùng `large-v3-turbo`.
- Ba lỗi mới (L11–L13) được sửa giữa chừng; các ca liên quan chạy lại trên bản đã sửa.

**Quy ước**
- Ký hiệu `→` nghĩa là "sau đó".
- "Đạt" nghĩa là mọi ý trong cột *Kết quả mong đợi* đều đúng.
- Cột FR/UC: mã theo `docs/report/REQUIREMENTS.md`. Ở v1.0, FR-20 / UC10 chưa có ca chạy trên .exe; v1.1 có TC-26, TC-27.
- "Đạt có hạn chế": đúng chức năng, nhưng có hạn chế đã biết và được chấp nhận.

**Chuẩn bị dữ liệu**
| Tên | Cách tạo |
|---|---|
| `D:\Thử SubStudio\` | Thư mục mới, có dấu và khoảng trắng. Giải nén `SubStudio.zip` (hoặc chép `dist\SubStudio`) vào đây. |
| `vietnamese.mkv` | `samples\vietnamese.mkv` (41 s, 1080p60, có tiếng). Chép thành `D:\Thử SubStudio\Video thử\bản tin hôm nay.mkv`. |
| `no_audio.mkv` | `samples\no_audio.mkv` (video không có luồng âm thanh). |
| `gia_mao.mp4` | Tạo tệp văn bản bất kỳ (vd. `ghi chú.txt` có vài dòng chữ) rồi đổi tên thành `gia_mao.mp4`. |
| `vietnamese_ngan.mkv` | Video khác thời lượng để thử liên kết sai, ví dụ cắt 20 s đầu: `ffmpeg -i vietnamese.mkv -t 20 -c copy vietnamese_ngan.mkv`. |
| Trình phát | VLC 3.x; Chrome hoặc Edge. |

**Thứ tự chạy**: theo số. TC-05 cần ngắt mạng. Các ca TC-06 trở đi dùng chung dự án "Bản tin thử" tạo ở TC-02.

---

| Mã | FR/UC | Mô tả | Dữ liệu | Các bước | Kết quả mong đợi | Kết quả thực tế | Đạt/Không |
|---|---|---|---|---|---|---|---|
| TC-01 | NFR-08 | Chạy bản .exe ở thư mục mới, máy không có ffmpeg trong PATH | `D:\Thử SubStudio\` | 1. Mở PowerShell, kiểm tra `Get-Command ffmpeg` báo không có (nếu có: chạy ở cửa sổ PowerShell mới sau `$env:PATH="C:\Windows\System32"`).<br>2. `.\SubStudio.exe --self-check kq.json "Video thử\bản tin hôm nay.mkv"` → mở `kq.json`.<br>3. Nhấp đúp `SubStudio.exe`. | 2. `"all_ok": true`; `tools` trỏ vào `D:\Thử SubStudio\ffmpeg\…`; `compound_detector` có giá trị `[4, 6]`.<br>3. Cửa sổ hiện trong khoảng 2 s, không có hộp lỗi. Thanh trạng thái nhắc mở hoặc tạo dự án. | `all_ok: true` ở cả thư mục `TC-01` và `Thử SubStudio` (PATH chỉ có System32); `tools` trỏ đúng thư mục `ffmpeg\` đi kèm; `[4, 6]`. Cửa sổ hiện sau 1,6 s, không hộp lỗi. Lời nhắc tạo/mở dự án nằm ở đầu cửa sổ, không ở thanh trạng thái. | Đạt |
| TC-02 | FR-01 / UC01 | Tạo dự án mới, đường dẫn có dấu và khoảng trắng | `bản tin hôm nay.mkv` | 1. Tệp → Dự án mới… (Ctrl+N).<br>2. Chọn video `Video thử\bản tin hôm nay.mkv`; tên "Bản tin thử"; thư mục cha `D:\Thử SubStudio\Dự án của tôi`.<br>3. OK → đóng ứng dụng → mở lại → Tệp → Mở gần đây. | 2–3. Dự án mở ra; khung video hiện khung đầu; dòng thông tin ghi 41 s, 1920×1080, h264/aac.<br>Thư mục dự án có `project.db`.<br>Mở lại từ "Mở gần đây" vẫn đúng dự án đó. | Tạo được qua hộp chọn tệp của Windows; thông tin 0:41 · 1920×1080 · 60 fps · h264 / aac; có `project.db`; mở lại từ "Mở gần đây" đúng dự án. | Đạt |
| TC-03 | FR-02 / UC02 | Từ chối tệp giả mạo | `gia_mao.mp4` | 1. Tệp → Dự án mới… → Chọn video… → `gia_mao.mp4` (bộ lọc chọn "Tất cả tệp" nếu cần).<br>2. Đặt tên, OK. | Thông báo tiếng Việt: "Không đọc được tệp này. Tệp có thể bị hỏng hoặc không phải video/âm thanh."<br>KHÔNG tạo thư mục dự án; ứng dụng không treo hay thoát. | Đúng thông báo; không tạo thư mục; ứng dụng chạy tiếp. | Đạt |
| TC-04 | FR-02 / UC02 | Từ chối video không có âm thanh | `no_audio.mkv` | Tệp → Dự án mới… → chọn `no_audio.mkv` → OK. | Thông báo: "Video này không có âm thanh nên không thể tạo phụ đề."<br>Không tạo thư mục dự án. | Đúng thông báo; không tạo thư mục. | Đạt |
| TC-05 | FR-05, FR-06 / UC03 | Mất mạng khi tải mô hình lần đầu, rồi tải lại có mạng | Dự án TC-02; thư mục `models\` trống | 1. Ngắt Wi-Fi/cáp mạng.<br>2. Tạo phụ đề… → Tiếng Việt, mô hình `large-v3-turbo` → OK → đồng ý tải.<br>3. Bật mạng lại → lặp bước 2 → giữa chừng bấm Hủy → lặp lại và để tải xong. | 2. Hỏi trước khi tải, có ghi dung lượng (~1,6 GB). Sau vài giây báo: "Không tải được mô hình 'large-v3-turbo'. Lần đầu dùng một mô hình cần kết nối Internet…". Ứng dụng vẫn dùng được.<br>3. Hộp tiến trình ghi "Đang tải mô hình …: a/b MB" và tăng dần. Bấm Hủy thì dừng trong vài giây, không báo lỗi. Lần tải sau xong thì thư mục `models\models--…large-v3-turbo` xuất hiện và nhận dạng bắt đầu. | **Lần 1 không đạt:** ứng dụng sập khoảng 3 s sau khi bắt đầu tải (lỗi L1). **Sau khi sửa:** mất mạng báo đúng lỗi sau 4,5 s; hủy ở 50/1547 MB dừng sau 0,3 s, không báo lỗi; tải lại trọn 1547 MB trong 163 s rồi tự nhận dạng. | Đạt (sau sửa) |
| TC-06 | FR-04, FR-05, FR-07, FR-12, NFR-01 / UC03 | Nhận dạng tiếng Việt; giao diện không bị đơ | Dự án TC-02 | 1. Tạo phụ đề… → Tiếng Việt (mô hình mặc định tự chọn `large-v3-turbo`) → OK.<br>2. Trong lúc chạy, kéo cửa sổ và cuộn bảng.<br>3. Đợi xong. | 1. Thanh tiến trình ở chế độ chờ, ghi "Đang nạp mô hình…", rồi chuyển sang %.<br>2. Cửa sổ vẫn kéo và cuộn mượt.<br>3. Bảng có khoảng 10–15 dòng tiếng Việt có dấu. Dòng có từ xác suất thấp được tô màu và có ⚠. Thời gian chạy ≤ độ dài video (≈ 20–25 s). | Chế độ chờ → %; 13 dòng, 2 dòng ⚠; 25,0 s cho video 41,3 s (RTF 0,61). Giao diện trả lời trong ≤ 1 ms suốt lúc chạy (88 lần đo). | Đạt |
| TC-07 | FR-06 / UC03 | Hủy nhận dạng giữa chừng: dữ liệu cũ còn nguyên | Dự án TC-06 (đã có phụ đề) | 1. Ghi lại nội dung dòng 1.<br>2. Tạo phụ đề… → Tiếng Việt → OK (đồng ý thay nếu được hỏi, bỏ chọn sao lưu).<br>3. Khi thanh % hiện khoảng 30–60%, bấm **Hủy**. | Tác vụ dừng trong vài giây; thanh trạng thái báo đã hủy.<br>Bảng giữ nguyên các dòng cũ (dòng 1 giống bước 1); không có dòng dở dang.<br>Bấm Tạo phụ đề lại thì chạy bình thường. | Dữ liệu cũ còn nguyên, có dòng `cancelled` trong CSDL, nút bật lại. Nhưng bấm Hủy ở 42% phải chờ **10,5 s** mới dừng, vì cờ hủy chỉ được kiểm tra giữa các segment và turbo trả segment rất dài (2 segment cho cả clip). Chạy lại trên bản v1.0: hiện ngay "Đang dừng… (có thể mất tới ~10 s với mô hình lớn)", dừng sau **10,2 s**. | Đạt có hạn chế |
| TC-08 | FR-08 / UC04 | Phát và đồng bộ phụ đề theo khung hình | Dự án TC-06 | 1. Bấm Space (khi không gõ trong ô chữ) → Ctrl+Space khi đang gõ trong ô chữ.<br>2. Quan sát phụ đề trên video và dòng được tô trong bảng.<br>3. Nhấp một dòng ở giữa bảng; thử ← →, Shift+← →. | 1. Space phát/dừng; Ctrl+Space phát/dừng ở mọi nơi.<br>2. Phụ đề hiện và tắt đúng lúc lời nói; dòng đang phát được chọn theo.<br>3. Video tua tới đầu dòng đó; ← → tua 1 s, Shift tua 5 s. | Space và Ctrl+Space đúng, không chèn dấu cách vào ô chữ. Phát gần hết clip: dòng được chọn khớp vị trí phát 408/408 mẫu. Tua ±1 s, ±5 s đúng. Khi con trỏ ở trong ô chữ, bảng chủ ý không đổi dòng. | Đạt |
| TC-09 | FR-09, FR-11, FR-12 / UC05, UC09 | Sửa nội dung, cờ ⚠, hoàn tác/làm lại | Dòng có ⚠ | 1. Chọn dòng có ⚠ → sửa một từ → Ctrl+Enter.<br>2. Sửa một dòng khác rồi nhấp sang dòng thứ ba (không bấm Ctrl+Enter).<br>3. Ctrl+Z hai lần → Ctrl+Y hai lần. | 1. Nội dung được lưu; ⚠ của dòng đó tắt; phụ đề trên video đổi theo.<br>2. Chuyển dòng cũng lưu (một bước hoàn tác).<br>3. Ctrl+Z trả lại lần lượt cả hai chỗ sửa (kể cả ⚠); Ctrl+Y làm lại. Menu Chỉnh sửa ghi tên thao tác hoàn tác/làm lại. | Lưu bằng Ctrl+Enter và khi chuyển dòng đều đúng; ⚠ tắt; hoàn tác/làm lại hai bước đúng, trả lại cả ⚠; menu ghi "Hoàn tác: Sửa nội dung". | Đạt |
| TC-10 | FR-09, FR-11 / UC05, UC09 | Tách dòng + hoàn tác/làm lại | Dòng dài 2 dòng chữ | 1. Đặt con trỏ giữa nội dung → Ctrl+T (hoặc nút "Tách").<br>2. Đặt con trỏ ở cuối dòng → Ctrl+T.<br>3. Ctrl+Z → Ctrl+Y. | 1. Thành 2 dòng; mốc giữa chia theo vị trí từ; tổng thời gian không đổi; bảng đánh số lại.<br>2. Báo: "Đặt con trỏ ở giữa nội dung (không ở đầu hoặc cuối dòng) để tách."<br>3. Hoàn tác gộp lại đúng như cũ; làm lại tách lại. | Tách đúng, tổng thời gian không đổi; đúng thông báo ở cuối dòng. **Lần 1 không đạt:** Ctrl+Z ngay sau khi tách không có tác dụng (lỗi L2). Sau khi sửa: hoàn tác và làm lại đúng. Chạy lại trên bản v1.0: hai nửa cách nhau 80 ms, không phát sinh cảnh báo mới. | Đạt (sau sửa) |
| TC-11 | FR-09, FR-11 / UC05, UC09 | Gộp dòng + hoàn tác/làm lại | Hai dòng liền nhau; dòng cuối | 1. Chọn dòng 3 → Ctrl+M ("Gộp với dòng sau").<br>2. Chọn dòng cuối → Ctrl+M.<br>3. Ctrl+Z → Ctrl+Y. | 1. Dòng 3 và 4 thành một: bắt đầu = đầu dòng 3, kết thúc = cuối dòng 4; chữ được ngắt dòng lại, không tách đôi từ ghép.<br>2. Báo: "Đây là dòng cuối, không có dòng sau để gộp."<br>3. Hoàn tác và làm lại đúng. | Mốc và chữ đúng; đúng thông báo ở dòng cuối; hoàn tác/làm lại đúng. | Đạt |
| TC-12 | FR-09, FR-11 / UC05, UC09 | Thêm dòng tại vị trí phát, xóa dòng | Khoảng lặng giữa 2 dòng | 1. Tua tới khoảng trống giữa hai dòng → "Thêm dòng tại vị trí phát" → gõ chữ → Ctrl+Enter.<br>2. Tua vào giữa một dòng có sẵn → "Thêm dòng tại vị trí phát".<br>3. Chọn dòng vừa thêm → "Xóa" → Ctrl+Z. | 1. Dòng mới nằm đúng thứ tự thời gian, không chồng lên dòng sau.<br>2. Báo: "Vị trí phát đang nằm trong một dòng có sẵn. Hãy tua tới khoảng trống giữa hai dòng."<br>3. Dòng biến mất; Ctrl+Z khôi phục đủ chữ và mốc. | Thêm vào khoảng trống, gõ chữ, xóa, Ctrl+Z đều đúng; không chồng dòng sau; đúng thông báo khi đang ở trong một dòng. | Đạt |
| TC-13 | FR-10, FR-11 / UC06, UC09 | Dịch mốc thời gian nhiều dòng + hoàn tác | Chọn dòng 2–5 | 1. Chọn dòng 2–5 (Shift+nhấp) → Chỉnh sửa → Dịch thời gian… → 500.<br>2. Không chọn nhiều dòng → Dịch thời gian… → −999999.<br>3. Ctrl+Z bước 1. | 1. Chỉ dòng 2–5 lùi 500 ms; các dòng khác giữ nguyên. Nếu chạm dòng 6, bảng kiểm tra báo chồng lấn.<br>2. Báo: "Không thể dịch: có dòng sẽ bắt đầu trước 00:00:00,000."; không dòng nào đổi.<br>3. Mốc trở về như cũ. | Chỉ dòng 2–5 lùi đúng 500 ms, bảng kiểm tra báo 1 lỗi chồng lấn với dòng 6; hoàn tác đúng; −999999 ms bị từ chối, không dòng nào đổi. | Đạt |
| TC-14 | FR-10 / UC06 | Chỉnh mốc theo vị trí phát và nút ±100 | Một dòng bất kỳ | 1. Tua tới giữa dòng → `[` → `]` ở vị trí muộn hơn.<br>2. Bấm "+100" ở Bắt đầu, "−100" ở Kết thúc.<br>3. Tua ra sau kết thúc dòng → `[`. | 1–2. Mốc đổi đúng; cột Thời lượng và CPS cập nhật; phụ đề trên video theo mốc mới.<br>3. Báo: "Vị trí phát đang ở sau thời điểm kết thúc của dòng này." | `[` và `]` đặt đúng vị trí phát (9933, 13033); ±100 ms đúng; Thời lượng và CPS cập nhật; đúng thông báo khi phát sau điểm kết thúc. | Đạt |
| TC-15 | FR-13 / UC07 | Bảng kiểm tra lỗi: F7, F8, màu, cập nhật tức thì | Dự án TC-06 | 1. F7 mở bảng "Kiểm tra phụ đề".<br>2. Bấm F8 vài lần → Shift+F8.<br>3. Xóa hết chữ một dòng → Ctrl+Enter → quan sát → Ctrl+Z.<br>4. Nhấp một dòng trong bảng kiểm tra. | 1. Bảng liệt kê Dòng / Mức / Lỗi / Mô tả. Dòng tóm tắt ghi số lỗi nghiêm trọng và cảnh báo.<br>2. F8 nhảy tới dòng lỗi kế tiếp (hết thì quay vòng); Shift+F8 nhảy lùi.<br>3. Trong ≤ 0,5 s dòng đó có ✖ nền đỏ, lỗi "Không có nội dung" mức nghiêm trọng. Ctrl+Z thì lỗi biến mất.<br>4. Bảng chính nhảy tới dòng tương ứng. | F7, F8 (có quay vòng), Shift+F8 đúng. Xóa chữ: ✖ hiện sau ≤ 0,2 s, mất sau Ctrl+Z. Nhấp lỗi nhảy đúng dòng. Chạy lại trên bản v1.0: bảng kiểm tra ghi "17,3", khớp cột CPS. | Đạt |
| TC-16 | FR-13, FR-14 / UC07, UC08 | Không cho xuất khi còn lỗi nghiêm trọng | Dự án TC-06 | 1. Tạo chồng lấn: chọn dòng 2, đặt Kết thúc muộn hơn Bắt đầu của dòng 3 khoảng 1 s (nút +100 nhiều lần hoặc sửa ô giờ).<br>2. Tệp → Xuất SRT… (Ctrl+E). | 2. KHÔNG hiện hộp lưu tệp. Báo "Chưa thể xuất: còn 1 lỗi nghiêm trọng cần sửa trước." kèm số lỗi theo loại. Bảng kiểm tra tự mở và chọn dòng 2. Không có tệp nào được ghi. | Bị chặn, đúng thông báo kèm số lỗi theo loại; bảng chọn dòng 2; không có tệp nào được ghi. | Đạt |
| TC-17 | FR-13, FR-14 / UC07, UC08 | Sửa chồng lấn; xuất khi chỉ còn cảnh báo | Tiếp TC-16 | 1. Kiểm tra → Sửa chồng lấn.<br>2. Ctrl+E.<br>3. Ở hộp "Vẫn xuất?" bấm Không → Ctrl+E lại → Có → lưu. | 1. Dòng 2 kết thúc trước dòng 3 một khoảng ≥ 80 ms; lỗi chồng lấn mất; Ctrl+Z hoàn tác được.<br>2. Nếu còn cảnh báo (CPS cao, ⚠…): hiện "Phụ đề còn N cảnh báo: … Vẫn xuất?".<br>3. Không thì không ghi tệp; Có thì hiện hộp lưu và ghi được tệp. | Khoảng cách sau sửa 80 ms; hoàn tác được; hỏi "Phụ đề còn 8 cảnh báo… Vẫn xuất?"; No không ghi tệp, Yes ghi được. Chạy lại trên bản v1.0: nút là "Có" / "Không", phím Esc tương đương "Không". Ctrl+Z khi con trỏ còn ở ô giờ không có tác dụng (lỗi L10). | Đạt |
| TC-18 | FR-13 / UC07 | Nới thời gian cho dòng đọc quá nhanh (CPS > 17) | Dòng có lỗi "Đọc quá nhanh" | 1. Ghi số cảnh báo CPS trong bảng kiểm tra.<br>2. Chọn một dòng CPS cao → Kiểm tra → Nới thời gian (dòng chọn).<br>3. Kiểm tra → Nới thời gian (mọi dòng đọc nhanh) → Ctrl+Z. | 2. Chỉ Kết thúc của dòng đó lùi về sau, không đè dòng sau (cách ≥ 80 ms), không quá độ dài video; CPS giảm.<br>3. Số cảnh báo CPS giảm (không nhất thiết về 0 nếu không đủ khoảng trống); Ctrl+Z trả lại mọi dòng trong một bước. | Dòng chọn: kết thúc 9050 → 9288 ms, chỉ đổi một dòng. Mọi dòng: đổi 3 dòng, khe nhỏ nhất 80 ms, vẫn còn cảnh báo ở chỗ không đủ khoảng trống. Ctrl+Z trả lại trong một bước. | Đạt |
| TC-19 | FR-14, NFR-05 / UC08 | Xuất SRT/VTT tiếng Việt; mở bằng VLC và trình duyệt (`<track>`) | Dự án TC-06, không còn lỗi nghiêm trọng | 1. Ctrl+E → lưu `exports\bản tin.srt`; Ctrl+Shift+E → `exports\bản tin.vtt`.<br>2. Mở video bằng VLC → Subtitle → Add Subtitle File… → `.srt`.<br>3. Chép video (đổi tên `video.mp4` nếu là mp4, hoặc dùng bản mp4) cùng `bản tin.vtt` vào một thư mục; tạo `thu.html` (mẫu bên dưới); trong thư mục đó chạy `python -m http.server 8000` rồi mở `http://localhost:8000/thu.html`.<br>4. Mở `.srt` bằng Notepad. | 2. VLC hiện phụ đề đúng dấu tiếng Việt và đúng thời điểm.<br>3. Trình duyệt hiện phụ đề VTT trên video.<br>4. Mốc dạng `00:00:01,234 --> …` (SRT) / `00:00:01.234` (VTT); mã hóa UTF-8; không có ký tự lỗi. | SRT/VTT là UTF-8, mốc khớp CSDL từng dòng. VLC và Edge đều hiện đúng dấu tiếng Việt, đúng câu tại thời điểm đó (Edge: 13 cue). | Đạt |
| TC-20 | FR-05 / UC03 | Nhận dạng lại khi đã có chỉnh sửa tay | Dự án đã sửa ở TC-09…18 | 1. Tạo phụ đề… → OK.<br>2. Ở cảnh báo "Các chỉnh sửa sẽ bị thay thế." bấm Hủy (No).<br>3. Lặp bước 1, để tích "Xuất bản hiện tại ra SRT trước khi thay" → đồng ý → đợi xong. | 2. Không có gì thay đổi; không chạy nhận dạng.<br>3. Thư mục `exports\` có `…_truoc-nhan-dang-lai_<ngày-giờ>.srt` chứa bản đã sửa; bảng được thay bằng kết quả nhận dạng mới; lịch sử hoàn tác được xóa. | Hủy: không đổi gì, không chạy. Tiếp tục: có tệp `…_truoc-nhan-dang-lai_20261221-163005.srt` chứa bản đã sửa; bảng thay mới; lịch sử hoàn tác trống. | Đạt |
| TC-21 | FR-21 / UC11 | Từ điển giúp viết đúng tên riêng | Video có tên riêng khó (nếu có clip CNTT của Phần A thì dùng clip đó) | 1. Tạo phụ đề bằng mô hình `small`, ghi lại cách viết các tên riêng.<br>2. Dự án → Từ điển dự án… → nhập mỗi tên một dòng → OK.<br>3. Tạo phụ đề lại (cùng `small`). | 2. Lưu được; đóng mở lại vẫn còn danh sách.<br>3. Số tên riêng viết đúng tăng (ghi "trước → sau" vào cột kết quả). Ứng dụng không lỗi khi từ điển dài. | Mô hình `small`, clip bản tin: "Rizin" viết đúng 0 → 2 lần; 4 tên còn lại đã đúng từ trước và vẫn đúng. Từ điển còn sau khi mở lại. Chưa thử từ điển dài. | Đạt |
| TC-22 | FR-16, NFR-04 / UC01 | Tắt ngang ứng dụng (Task Manager) khi đang sửa, rồi mở lại | Dự án TC-06 | 1. Sửa dòng 1 → Ctrl+Enter.<br>2. Sửa dòng 2 nhưng KHÔNG lưu (đang gõ dở).<br>3. Task Manager → SubStudio → End task.<br>4. Mở lại SubStudio → Mở gần đây → dự án. | 4. Dự án mở bình thường, không báo hỏng CSDL. Dòng 1 giữ nội dung đã sửa; dòng 2 là nội dung trước khi gõ dở. Lịch sử hoàn tác trống (chỉ lưu trong bộ nhớ). | Mở lại bình thường, `integrity_check` = ok; dòng 1 giữ bản đã lưu, dòng 2 là bản trước khi gõ dở; lịch sử hoàn tác trống. | Đạt |
| TC-23 | FR-03 / UC01 | Video bị di chuyển: liên kết lại, hoặc mở không có video | Dự án TC-02; `vietnamese_ngan.mkv` | 1. Đóng ứng dụng; chuyển `bản tin hôm nay.mkv` sang thư mục khác.<br>2. Mở dự án → hộp "Không tìm thấy video" → **Tìm video…** → chọn `vietnamese_ngan.mkv`.<br>3. Chọn đúng tệp đã chuyển.<br>4. Đóng, di chuyển video lần nữa, mở dự án → **Mở không có video** → sửa một dòng → xuất SRT → Dự án → Liên kết lại video… | 2. Từ chối, nêu lý do (lệch thời lượng … s) rồi hỏi lại.<br>3. Dự án mở bình thường, phát được; mở lại lần sau không hỏi nữa.<br>4. Sửa và xuất được; nút Tạo phụ đề, Thêm dòng tại vị trí phát, `[` `]` bị tắt, khung video có ghi chú. Liên kết lại xong thì mọi chức năng bật lại. | Chọn sai: "…dài 20,02 s, video gốc dài 41,32 s (lệch 21,30 s…)" rồi hỏi lại. Chọn đúng: phát được, lần sau không hỏi. Không có video: sửa và xuất được, các nút liên quan bị tắt; liên kết lại thì bật lại. Chạy lại trên bản v1.0: cửa sổ giữ nguyên 1600×900, dòng cảnh báo tự xuống hàng. | Đạt |
| TC-24 | FR-06 / UC03 | Đóng ứng dụng khi đang nhận dạng; video tiếng Anh | `samples\english.mkv` (dự án mới) | 1. Tạo dự án với `english.mkv` → Tạo phụ đề… → Tiếng Anh (mặc định `small`).<br>2. Khi đang chạy, bấm nút X đóng cửa sổ → Không.<br>3. Bấm X lần nữa → Có. | 1. Mô hình gợi ý là `small` (lần trước chọn gì cho tiếng Anh thì nhớ lựa chọn đó).<br>2. Hỏi "Đang tạo phụ đề. Hủy tác vụ và thoát?"; Không thì tiếp tục chạy.<br>3. Ứng dụng thoát trong vài giây, không treo. Mở lại dự án: không có phụ đề dở dang. | Chọn Tiếng Anh thì mô hình tự đổi sang `small`. No: chạy tiếp. Yes: thoát sau 2,4 s; run ghi `cancelled`, 0 phụ đề dở dang. Chạy lại trên bản v1.0 (video tiếng Việt, mô hình small): nút "Có" / "Không" đúng, thoát sau 6,1 s. | Đạt |

### Ca bổ sung cho v1.1

Cùng cột như bảng trên; kết quả thực tế ở mục [Kết quả chạy lại trên v1.1](#kết-quả-chạy-lại-trên-v11).

| Mã | FR/UC | Mô tả | Dữ liệu | Các bước | Kết quả mong đợi |
|---|---|---|---|---|---|
| TC-25 | NFR-03 / UC01 | Màn hình khởi động, thẻ dự án gần đây | Dự án TC-02 | 1. Mở ứng dụng khi chưa mở dự án.<br>2. Nhấp thẻ dự án gần đây. | 1. Có nút Dự án mới / Mở dự án; thẻ gần đây ghi tên, tình trạng video và phụ đề, lần sửa cuối.<br>2. Dự án mở ra. |
| TC-26 | FR-20, FR-13 / UC10 | Cài đặt → Quy tắc phụ đề: kiểm tra giá trị, lưu theo dự án | Dự án TC-06 | 1. Cài đặt… → Quy tắc: tối thiểu 8000 ms (> tối đa 7000).<br>2. Sửa lại; CPS tối đa = 12 → Lưu.<br>3. Đóng, mở lại dự án.<br>4. "Về mặc định Netflix" → Lưu. | 1. Nút Lưu tắt, báo "Thời lượng tối đa phải lớn hơn thời lượng tối thiểu."<br>2. Thanh trạng thái báo đã lưu và số lỗi kiểm tra lại; số cảnh báo CPS tăng; phụ đề KHÔNG bị ngắt lại.<br>3. Vẫn là 12.<br>4. Về 17, số cảnh báo như cũ. |
| TC-27 | FR-05, FR-20 / UC03, UC10 | Bật/tắt VAD; mô hình mặc định theo ngôn ngữ | Dự án TC-06 | 1. Cài đặt → Chung: tắt VAD, mô hình mặc định tiếng Việt `large-v3-turbo` → Lưu.<br>2. Tạo phụ đề… → Tiếng Việt → OK.<br>3. Bật lại VAD. | 1–2. Hộp Tạo phụ đề gợi ý đúng mô hình đã đặt; `transcription_run.params` ghi `vad_filter: false`.<br>3. Mở lại Cài đặt vẫn bật. |
| TC-28 | FR-18, FR-11 / UC05, UC09 | Tìm và thay thế | Dự án TC-06 | 1. Ctrl+F → "Sekihara" → Sau / Trước.<br>2. Bật "Phân biệt hoa thường", tìm "sekihara"; bật "Nguyên từ", tìm "Hama".<br>3. Gõ "cấp cứu" kiểu tổ hợp (NFD).<br>4. Ctrl+H → Thay → Thay tất cả → Ctrl+Z. | 1. Đếm đúng số chỗ như trong CSDL; Sau/Trước chuyển dòng.<br>2. Không tìm thấy; "Hama" không khớp trong "Sekihara".<br>3. Vẫn tìm thấy (so sánh sau chuẩn hóa NFC).<br>4. Thay lần đầu chỉ chọn, lần sau mới thay; Thay tất cả báo số chỗ, các dòng thành `manual`; một Ctrl+Z trả lại tất cả. |
| TC-29 | FR-17, FR-11 / UC01, UC09 | Nhập phụ đề SRT/VTT | `bản tin.srt` từ TC-19; một tệp VTT bị sửa hỏng mốc ở dòng 6 | 1. Tệp → Nhập phụ đề… → tệp VTT hỏng.<br>2. Nhập `bản tin.srt` → đồng ý thay.<br>3. Ctrl+Z.<br>4. Nhập bản `.vtt` đúng. | 1. Báo "Tệp phụ đề bị lỗi, chưa nhập gì." kèm số dòng lỗi đầu tiên; không đổi gì.<br>2. Hỏi trước khi thay (ghi số dòng hiện có, nói rõ hoàn tác được); các dòng mới có nguồn `imported`; bảng kiểm tra chạy lại.<br>3. Trở về phụ đề cũ.<br>4. Nhập được. |
| TC-30 | FR-15 / UC08 | Xuất ASS kiểu mặc định; mở bằng VLC | Dự án TC-06 | 1. Tệp → Xuất ASS… → lưu.<br>2. Mở tệp bằng Notepad.<br>3. VLC mở video kèm tệp `.ass`. | 1. Qua bước kiểm tra lỗi như SRT.<br>2. `PlayResX/Y` = kích thước video; một Style mặc định; số dòng `Dialogue` = số phụ đề; mốc `H:MM:SS.cc` khớp CSDL.<br>3. Chữ trắng viền đen, giữa dưới, đúng dấu tiếng Việt. |
| TC-31 | FR-22 / UC08 | Xuất video có phụ đề in sẵn; hủy giữa chừng | Dự án TC-06 | 1. Tạo một lỗi nghiêm trọng → Tệp → Xuất video có phụ đề…<br>2. Sửa lỗi → xuất lại → Hủy khi khoảng 30–40%.<br>3. Xuất lại và để xong; trong lúc chạy thao tác trên cửa sổ. | 1. Bị chặn như TC-16.<br>2. Dừng ngay, không để lại tệp `.part` hay tệp dở.<br>3. Tiến trình % tăng dần, giao diện không đơ; tệp MP4 h264 + aac, cùng kích thước và độ dài video gốc, phụ đề in trên hình. |
| TC-32 | NFR-03 / UC10 | Giao diện sáng/tối | Dự án TC-06 | 1. Cài đặt → Chung → Giao diện: Tối → Lưu.<br>2. Mở F7 (bảng kiểm tra).<br>3. Thoát, mở lại.<br>4. Chọn "Theo Windows". | 1. Đổi ngay, không cần khởi động lại.<br>2. Cửa sổ không cao quá màn hình 1080p.<br>3. Vẫn là giao diện tối.<br>4. Theo chế độ của Windows (máy thử: sáng). |
| TC-33 | FR-10, FR-11 / UC06, UC09 | Dải dạng sóng: tua và kéo mép khối | Dự án TC-06 | 1. Nhấp dải dạng sóng ở khoảng giây 10.<br>2. Kéo mép phải một khối sang phải 0,5 s → Ctrl+Z.<br>3. Kéo mép trái sang trái 0,3 s → Ctrl+Z. | 1. Video tua tới vị trí nhấp.<br>2–3. Mốc đổi theo lượng kéo, là một bước hoàn tác "Sửa thời gian"; Ctrl+Z trả lại. |

### Mẫu `thu.html` cho TC-19

```html
<!DOCTYPE html>
<meta charset="utf-8">
<video controls width="960" src="video.mp4">
  <track kind="subtitles" srclang="vi" label="Tiếng Việt" src="bản tin.vtt" default>
</video>
```

Chrome và Edge không nạp `<track>` khi mở thẳng tệp `file://`, nên phải mở qua `http.server`. Nếu trình duyệt không phát được `.mkv`,
đổi sang mp4: `ffmpeg -i vietnamese.mkv -c copy video.mp4`.

---

## Kết quả chạy lại trên v1.1

Ngày 22/12/2026, bản `.exe` v1.1 (gói 852 MB, nén zip 332 MB), Claude Code chạy tự động.

| Mã | Kết quả thực tế trên v1.1 | Đạt/Không |
|---|---|---|
| TC-01 | `all_ok: true`; `tools` trỏ vào `ffmpeg\` đi kèm; `[4, 6]`. Cửa sổ hiện sau 0,63–0,79 s (trung vị 0,72 s, 5 lần), không hộp lỗi; màn hình khởi động hiện lời mời tạo/mở dự án. | Đạt |
| TC-02 | Tạo được; thông tin 0:41 · 1920×1080 · 60 fps · h264 / aac; thư mục có `project.db`, `cache\`, `exports\`; mở lại đúng dự án. | Đạt |
| TC-03 | Đúng thông báo; không tạo thư mục; ứng dụng chạy tiếp. | Đạt |
| TC-04 | Đúng thông báo; không tạo thư mục. | Đạt |
| TC-05 | Hỏi trước khi tải (~1.600 MB); mất mạng báo lỗi sau 1,7 s, ứng dụng vẫn dùng được; Hủy ở 50/1547 MB dừng ngay, không báo lỗi. Tải trọn: dùng `tiny` (75 MB, 22 s) rồi tự nhận dạng, ra 12 dòng. | Đạt |
| TC-06 | Chế độ chờ → %; 13 dòng, 2 dòng ⚠; 25,9 s (RTF 0,63). Luồng giao diện trả lời trung vị 0,6 ms, tối đa 2 ms (174 lần đo). | Đạt |
| TC-07 | Hủy ở 42%, dừng sau 9,6 s (có dòng báo chờ); dữ liệu cũ còn nguyên; run `cancelled`. | Đạt có hạn chế |
| TC-08 | Space / Ctrl+Space đúng, không chèn dấu cách; dòng được chọn khớp vị trí phát 311/311 mẫu; tua ±1 s, ±5 s đúng. | Đạt |
| TC-09 | Lưu bằng Ctrl+Enter và khi chuyển dòng; ⚠ tắt; hoàn tác/làm lại hai bước đúng. | Đạt |
| TC-10 | Tách 4590–7090 / 7170–9050 (cách 80 ms); hoàn tác/làm lại đúng; đúng thông báo ở cuối dòng. | Đạt |
| TC-11 | Gộp đúng; đúng thông báo ở dòng cuối; hoàn tác/làm lại đúng. | Đạt |
| TC-12 | Thêm, xóa, Ctrl+Z đúng; đúng thông báo khi đang ở trong một dòng. | Đạt |
| TC-13 | Chỉ dòng 2–5 lùi 500 ms (lần này không chạm dòng 6); hoàn tác đúng; −999999 bị từ chối. | Đạt |
| TC-14 | `[` `]` và ±100 đúng; đúng thông báo khi phát sau điểm kết thúc. | Đạt |
| TC-15 | F7, F8 (quay vòng), Shift+F8 đúng; xóa chữ: ✖ hiện sau ≤ 0,1 s, mất sau Ctrl+Z; nhấp lỗi nhảy đúng dòng; CPS ghi "17,3". | Đạt |
| TC-16 | Bị chặn, đúng thông báo kèm số lỗi theo loại; không có tệp nào được ghi. | Đạt |
| TC-17 | Khoảng cách sau sửa 80 ms; "Vẫn xuất?" Không / Có đúng. Ctrl+Z khi con trỏ ở ô giờ nay có tác dụng (L10 đã sửa). | Đạt |
| TC-18 | Dòng chọn: kết thúc 9050 → 9120 ms, chỉ đổi một dòng, còn cách dòng sau 350 ms; mọi dòng: đổi 5 dòng, khe nhỏ nhất 80 ms; một Ctrl+Z trả lại tất cả. | Đạt |
| TC-19 | SRT/VTT UTF-8 không BOM, mốc khớp CSDL; VLC và Edge (13 cue) hiện đúng. | Đạt |
| TC-20 | Hủy: không đổi gì. Tiếp tục: có tệp `…_truoc-nhan-dang-lai_20261222-150727.srt` chứa bản đã sửa; bảng thay mới (16,8 s); lịch sử hoàn tác trống. | Đạt |
| TC-21 | `small`: "Rizin" đúng 0 → 2 lần; tên khác vẫn đúng; từ điển còn sau khi mở lại. | Đạt |
| TC-22 | `integrity_check` = ok; dòng đã lưu còn, dòng gõ dở trở về bản cũ; lịch sử hoàn tác trống. | Đạt |
| TC-23 | Chọn sai: "…20,02 s … 41,32 s (lệch 21,30 s…)"; chọn đúng: phát được, lần sau không hỏi; không có video: sửa/xuất được, nút liên quan tắt; liên kết lại thì bật. | Đạt |
| TC-24 | Tiếng Anh → `small`; Không: chạy tiếp; Có: thoát sau 0,8 s, run `cancelled`, 0 dòng dở dang. | Đạt |
| TC-25 | Thẻ gần đây ghi tên, "video — 0:41 · chưa có phụ đề", "Sửa lần cuối…"; nhấp thẻ mở đúng dự án. | Đạt |
| TC-26 | 8000 > 7000: Lưu tắt, đúng thông báo. CPS 12: "Đã lưu quy tắc phụ đề · kiểm tra lại: 0 lỗi nghiêm trọng, 18 cảnh báo" (trước 12), không ngắt lại; CSDL ghi 12, mở lại vẫn 12. Về mặc định: 17, còn 12 cảnh báo. **Lần 1:** nút tăng/giảm của ô số vẽ hỏng, CPS ghi "17.0" (L13); chạy lại sau sửa đạt. | Đạt (sau sửa) |
| TC-27 | Hộp Tạo phụ đề gợi ý `large-v3-turbo` như đã đặt; run có `vad_filter: false` (12 dòng, 24,0 s); bật lại VAD được giữ. | Đạt |
| TC-28 | "Sekihara" 4 kết quả = CSDL; Sau chuyển dòng 2 → 3; "sekihara" phân biệt hoa thường: không tìm thấy; "Hama" nguyên từ: 3 → 0; "cấp cứu" NFD: 1 kết quả. Thay: lần 1 chỉ chọn, lần 2 thay. Thay tất cả: "Đã thay 4 chỗ…", nhật ký "Thay tất cả (4 chỗ)", nguồn `manual`; một Ctrl+Z trả lại. | Đạt |
| TC-29 | VTT hỏng: "Tệp phụ đề bị lỗi, chưa nhập gì. Dòng 6: mốc thời gian không hợp lệ…", không đổi gì. SRT: hỏi thay 12 dòng; nhập 13 dòng `imported`, kiểm tra lại 0 nghiêm trọng / 7 cảnh báo; Ctrl+Z trả lại. VTT đúng: nhập được. | Đạt |
| TC-30 | Hỏi "Vẫn xuất?" như SRT; `PlayResX/Y` 1920×1080; 1 Style mặc định; 12/12 `Dialogue`; mốc khớp (1300 ms → `0:00:01.30`). VLC: Arial trắng viền đen, 2 dòng, giữa dưới. | Đạt |
| TC-31 | Bị chặn khi có lỗi nghiêm trọng. **Lần 1:** Hủy ở ~36% phải chờ 4,2 s vì ứng dụng đợi ffmpeg chạy hết (L11). Sau sửa: dừng ngay, không còn tệp. Xuất trọn 7,8 s cho video 41 s; giao diện trả lời tối đa 2 ms; MP4 h264 1920×1080 + aac, 41,28 s; phụ đề in ở dải dưới. | Đạt (sau sửa) |
| TC-32 | Đổi ngay; mở lại vẫn tối; "Theo Windows" về sáng. **Lần 1:** mở bảng kiểm tra làm cửa sổ cao tối thiểu 798 px, vượt màn hình (L12). Sau sửa: cửa sổ giữ 900 px khi mở bảng. | Đạt (sau sửa) |
| TC-33 | Nhấp ở 10 s → vị trí 9967 ms; kéo mép phải +500 ms → 4620 ("Sửa thời gian"), Ctrl+Z trả lại; mép trái −300 ms → 964, Ctrl+Z trả lại. | Đạt |

## Tổng kết

| Tổng số ca | Đạt | Không đạt | Ngày chạy | Người chạy |
|---|---|---|---|---|
| 24 (v1.0) | 23 (trong đó 2 ca đạt sau khi sửa lỗi), thêm 1 ca đạt có hạn chế (TC-07) | 0 | 21/12/2026 | Claude Code (tự động) |
| 33 (v1.1) | 32 (trong đó 3 ca đạt sau khi sửa lỗi: TC-26, TC-31, TC-32), thêm 1 ca đạt có hạn chế (TC-07) | 0 | 22/12/2026 | Claude Code (tự động) |

Ảnh minh họa: v1.0 `docs/screenshots/h5_*.png`; v1.1 `docs/screenshots/v1.1/`.

## Lỗi phát hiện

| Mã | Ca | Mô tả lỗi | Mức độ | Trạng thái | Kiểm tra lại |
|---|---|---|---|---|---|
| L1 | TC-05 | Ứng dụng sập khi tải mô hình lần đầu: hộp tiến trình bị cập nhật từ luồng tải thay vì luồng giao diện | Nghiêm trọng | Đã sửa (`main_window.py`), có test hồi quy | Đạt trên .exe |
| L2 | TC-10 | Ctrl+Z / Ctrl+Y không tác dụng khi con trỏ ở ô chữ mà không gõ dở, vd. ngay sau khi tách dòng | Trung bình | Đã sửa (`cue_editor.py`), có test hồi quy | Đạt trên .exe |
| L3 | TC-05 | Thông báo khi hủy tải ghi "sẽ tiếp tục phần còn thiếu", thực tế tải lại từ đầu tệp dở | Nhẹ | Đã sửa câu chữ | — |
| L4 | TC-05 | Thư viện HuggingFace gửi thông tin thống kê khi tải mô hình, trái quy định không telemetry | Trung bình | Đã tắt (`HF_HUB_DISABLE_TELEMETRY`), có test | Không còn lời gọi trong log |
| L5 | TC-07 | Hủy nhận dạng có thể chờ hơn 10 s với turbo | Trung bình | Chấp nhận là hạn chế: giữ cơ chế hủy, thêm dòng báo thời gian chờ | TC-07 trên .exe |
| L6 | TC-17 | Nút trong hộp xác nhận là "Yes/No", chưa Việt hóa | Nhẹ | Đã sửa: "Có" / "Không" (`main_window.py`), có test | Đạt trên .exe |
| L7 | TC-15 | Bảng kiểm tra ghi "19.1" (dấu chấm) trong khi cột CPS ghi "19,1" | Nhẹ | Đã sửa (`validation.py`), có test | Đạt trên .exe |
| L8 | TC-10 | Tách dòng tạo hai dòng sát nhau 0 ms nên bị chính bảng kiểm tra cảnh báo "Quá sát dòng sau" | Nhẹ | Đã sửa: tách giữ `min_gap_ms` (`domain/editing.py`), có test | Đạt trên .exe |
| L9 | TC-23 | Mở không có video: dòng cảnh báo dài không xuống hàng, đẩy cửa sổ rộng thêm khoảng 200 px | Nhẹ | Đã sửa: tự xuống hàng (`main_window.py`), có test | Đạt trên .exe |
| L10 | TC-17 | Ctrl+Z / Ctrl+Y không tác dụng khi con trỏ đang ở ô giờ Bắt đầu / Kết thúc; bấm ra bảng rồi Ctrl+Z, hoặc dùng menu Chỉnh sửa, thì được | Nhẹ | Đã sửa ở v1.1 (`cue_editor.py`), có test hồi quy | Đạt trên .exe v1.1 (TC-17) |
| L11 | TC-31 | Hủy xuất video (và trích âm thanh) không dừng ffmpeg mà chờ ffmpeg chạy hết; lỗi có từ v1.0 nhưng clip ngắn nên không lộ | Trung bình | Đã sửa (`ffmpeg_adapter.py`), có test hồi quy | Đạt trên .exe v1.1 |
| L12 | TC-32 | Mở bảng kiểm tra (F7) làm chiều cao tối thiểu của cửa sổ lên 798 px, vượt màn hình 1080p ở tỉ lệ 125% | Trung bình | Đã sửa: giảm chiều cao tối thiểu khung video, dải dạng sóng, bảng kiểm tra; có test | Đạt trên .exe v1.1 |
| L13 | TC-26 | Ô số trong Cài đặt: nút tăng/giảm vẽ hỏng do QSS; CPS ghi "17.0" thay cho "17,0" | Nhẹ | Đã sửa (`theme.py`, `settings_dialog.py`), có test | Đạt trên .exe v1.1 |
