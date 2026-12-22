# Hướng dẫn sử dụng SubStudio (phiên bản v1.1)

SubStudio là phần mềm chạy trên Windows. Nó **tự nghe lời nói trong video và viết ra phụ đề** bằng trí tuệ nhân tạo (AI).
Sau đó bạn xem lại, sửa cho đúng, rồi xuất ra tệp phụ đề hoặc ra video có phụ đề in sẵn.

Mọi thứ chạy trên máy của bạn. Không cần tài khoản, không cần đăng nhập. Chỉ cần Internet **một lần**, để tải mô hình AI.

Tài liệu này đi theo đúng thứ tự bạn sẽ làm, từ lúc mở phần mềm đến lúc có tệp phụ đề.
Nếu chỉ cần làm nhanh, đọc mục 1, 2, 3 và mục 15 (Quy trình mẫu).

---

## Mục lục

1. Chuẩn bị và khởi động
2. Màn hình chào và tạo dự án mới
3. Tạo phụ đề tự động bằng AI
4. Làm quen với cửa sổ chính
5. Xem video và phụ đề
6. Dải dạng sóng âm thanh
7. Bảng phụ đề
8. Sửa một dòng phụ đề
9. Dịch thời gian nhiều dòng
10. Tìm và thay thế
11. Kiểm tra lỗi phụ đề
12. Từ điển dự án
13. Nhập phụ đề có sẵn (SRT/VTT)
14. Xuất phụ đề và xuất video
15. Quy trình mẫu từ đầu đến cuối
16. Cài đặt
17. Mở lại dự án, video bị di chuyển
18. Dữ liệu được lưu ở đâu
19. Bảng phím tắt đầy đủ
20. Những lưu ý quan trọng
21. Sự cố thường gặp

---

## 1. Chuẩn bị và khởi động

### 1.1. Máy cần có

| Mục | Tối thiểu | Nên có |
|---|---|---|
| Hệ điều hành | Windows 10 64-bit | Windows 11 |
| Bộ nhớ RAM | 8 GB | 16 GB (để dùng mô hình tiếng Việt tốt nhất) |
| Ổ đĩa trống | 1,5 GB | 3 GB |
| Card đồ họa | Không cần | — |

### 1.2. Giải nén

1. Bạn nhận được tệp `SubStudio.zip`. Bấm chuột phải vào tệp → **Extract All…** (Giải nén tất cả).
2. Chọn một thư mục, ví dụ `D:\SubStudio`. Tên thư mục có dấu tiếng Việt hay khoảng trắng đều được.
3. **Không** giải nén vào `C:\Program Files`. Windows cấm ghi vào thư mục đó, nên phần mềm sẽ không tải được mô hình AI.

Trong thư mục sau khi giải nén có:

| Tên | Là gì | Được xóa không? |
|---|---|---|
| `SubStudio.exe` | Chương trình, bấm đúp để chạy | Không |
| `_internal\` | Thư viện của chương trình | Không |
| `ffmpeg\` | Công cụ xử lý âm thanh, video | Không |
| `models\` | Nơi chứa mô hình AI (trống lúc đầu) | Không |
| `HUONG_DAN_CAI_DAT.md`, `THIRD_PARTY_LICENSES.txt` | Tài liệu | Được |

Bạn **không** cần cài thêm Python hay FFmpeg.

### 1.3. Mở phần mềm

1. Bấm đúp vào `SubStudio.exe`.
2. Lần đầu tiên, Windows có thể hiện khung xanh **"Windows protected your PC"**.
   Bấm chữ **More info**, rồi bấm nút **Run anyway**.
   Khung này hiện ra vì đây là phần mềm đồ án, chưa được ký số. Nó không có nghĩa là phần mềm có virus.
3. Cửa sổ SubStudio mở ra với **màn hình chào** (mục 2).

Mẹo: bấm chuột phải vào `SubStudio.exe` → **Send to → Desktop (create shortcut)** để có biểu tượng ngoài màn hình nền.

### 1.4. Gỡ phần mềm

Xóa thư mục `SubStudio\` là xong. Các dự án của bạn nằm riêng ở `Documents\SubStudio\` (mục 18), nên không bị mất theo.

---

## 2. Màn hình chào và tạo dự án mới

### 2.1. Màn hình chào

Khi chưa mở dự án nào, bạn thấy:

- Nút **Dự án mới…**: bắt đầu làm phụ đề cho một video.
- Nút **Mở dự án…**: mở một dự án đã làm trước đây.
- Khu **Dự án gần đây**: mỗi thẻ là một dự án, ghi tên, độ dài video, tình trạng phụ đề và lần sửa cuối.
  Bấm vào thẻ để mở dự án đó. Lần đầu dùng thì khu này trống.

### 2.2. "Dự án" là gì?

Mỗi **dự án** gắn với **đúng một video**. Dự án lưu phụ đề, các lần chạy AI và mọi chỉnh sửa của bạn.
Muốn làm phụ đề cho video khác thì tạo dự án mới. Phần mềm **không cho đổi video** của một dự án đã có.

### 2.3. Tạo dự án mới

1. Bấm **Dự án mới…** (hoặc menu **Tệp → Dự án mới…**, hoặc phím **Ctrl+N**).
2. Ở ô **Video**, bấm **Chọn video…** và chọn tệp video (MP4, MKV, MOV, AVI…).
3. Ô **Tên dự án** tự điền theo tên tệp video. Bạn có thể đổi.
4. Ô **Lưu trong** mặc định là `Documents\SubStudio`. Bấm **Chọn…** nếu muốn lưu chỗ khác.
5. Bấm **OK**.

Phần mềm kiểm tra video trước khi tạo dự án:

- Tệp không phải video thật (ví dụ đổi đuôi một tệp chữ thành `.mp4`) → báo lỗi, không tạo dự án.
- Video **không có tiếng** → báo lỗi, vì không có gì để AI nghe.

---

## 3. Tạo phụ đề tự động bằng AI

### 3.1. Bắt đầu

1. Bấm nút **Tạo phụ đề** trên thanh công cụ (hoặc menu **Dự án → Tạo phụ đề…**, hoặc **Ctrl+R**).
2. Hộp **Tạo phụ đề tự động** hiện ra với hai lựa chọn:
   - **Ngôn ngữ**: Tự động, Tiếng Việt hoặc Tiếng Anh. Nên chọn đúng ngôn ngữ của video, vì như vậy AI làm tốt hơn.
   - **Mô hình**: mô hình AI dùng để nghe. Khi bạn đổi ngôn ngữ, mô hình tự đổi theo lựa chọn khuyên dùng.
3. Bấm **Bắt đầu**.

Các mô hình:

| Mô hình | Đặc điểm | Dung lượng tải |
|---|---|---|
| tiny | Nhanh nhất, kém chính xác | ~75 MB |
| base | Nhanh, chính xác vừa | ~142 MB |
| small | Cân bằng, **khuyên dùng cho tiếng Anh** | ~464 MB |
| medium | Chậm (khoảng 2,5 lần small) | ~1,5 GB |
| large-v3-turbo | Chính xác nhất, **khuyên dùng cho tiếng Việt** | ~1,6 GB |

Trong danh sách, mỗi mô hình có ghi là đã tải về máy hay chưa.
Phần mềm nhớ mô hình bạn chọn lần trước **cho từng ngôn ngữ**.

### 3.2. Lần đầu: tải mô hình

Nếu mô hình chưa có trên máy, phần mềm hỏi bạn có muốn tải không và cho biết dung lượng.

- Bấm đồng ý thì thanh tiến trình hiện số MB đã tải. Bạn cần có Internet lúc này.
- Mô hình được lưu vào thư mục `models\` cạnh `SubStudio.exe`. Các lần sau không cần mạng nữa.
- Bấm **Hủy** để dừng tải. Lần sau phần đã tải dở sẽ được tải lại từ đầu.
- Máy không có mạng → phần mềm báo lỗi bằng tiếng Việt. Xem cách chép sẵn mô hình ở mục 21.

### 3.3. Trong khi AI chạy

- Lúc đầu, thanh tiến trình chạy qua lại và ghi **"Đang nạp mô hình…"**. Bước này không hủy được và mất vài giây.
- Sau đó thanh tiến trình chuyển sang phần trăm (%).
- Bạn vẫn dùng được cửa sổ trong lúc chờ. Phần mềm không bị treo.
- Muốn dừng, bấm **Hủy** ở thanh trạng thái phía dưới. Với mô hình lớn, việc dừng có thể mất khoảng 10 giây.
  Khi hủy, phụ đề cũ (nếu có) được giữ nguyên.
- Nếu bạn đóng cửa sổ khi AI đang chạy, phần mềm hỏi **"Hủy tác vụ và thoát?"**.

Thời gian chờ (máy 6 nhân): khoảng **0,5 lần độ dài video** với large-v3-turbo, khoảng 0,15 lần với small.
Ví dụ: video 10 phút cần khoảng 5 phút với large-v3-turbo.

### 3.4. Kết quả

Khi xong, bảng phụ đề hiện đầy các dòng. Mỗi dòng có giờ bắt đầu, giờ kết thúc và nội dung.
Phần mềm tự chia câu theo khoảng nghỉ và theo các quy tắc độ dài (mục 16.4).
Dòng nào AI không chắc chắn sẽ có dấu **⚠** để bạn nghe lại.

### 3.5. Tạo phụ đề lại lần nữa

Bạn có thể chạy lại AI (ví dụ với mô hình khác hoặc sau khi thêm từ điển). Lưu ý:

- Lần chạy mới **thay toàn bộ** phụ đề đang có.
- Nếu bạn đã sửa phụ đề, phần mềm cảnh báo trước. Hộp cảnh báo có ô
  **"Xuất bản hiện tại ra SRT trước khi thay"**. Nên đánh dấu ô này để giữ một bản sao.
- Sau khi chạy lại, lịch sử Hoàn tác bị xóa.

---

## 4. Làm quen với cửa sổ chính

Khi đã có dự án, cửa sổ gồm các phần:

```
┌──────────────────────────────────────────────────────────────┐
│ Menu: Tệp  Chỉnh sửa  Kiểm tra  Dự án  Cài đặt               │
│ Thanh công cụ: Dự án mới · Mở · Tạo phụ đề · Hoàn tác ·      │
│                Làm lại · Kiểm tra · Xuất ▾                   │
├───────────────────────────┬──────────────────────────────────┤
│ ① Video + phụ đề chồng lên│ ③ Bảng phụ đề                    │
│   Nút phát, thanh tua     │   (STT, ⚠, giờ, CPS, nội dung)   │
│   Dải dạng sóng âm thanh  │                                  │
├───────────────────────────┴──────────────────────────────────┤
│ ② Khung sửa dòng đang chọn                                   │
├──────────────────────────────────────────────────────────────┤
│ ④ Bảng kiểm tra lỗi (bật/tắt bằng F7)                        │
│ Thanh trạng thái: thông báo, tiến trình, nút Hủy             │
└──────────────────────────────────────────────────────────────┘
```

Các nút trên **thanh công cụ**:

| Nút | Việc làm |
|---|---|
| Dự án mới | Như mục 2.3 |
| Mở | Mở dự án có sẵn |
| Tạo phụ đề | Chạy AI (mục 3) |
| Hoàn tác / Làm lại | Lùi lại hoặc làm lại thao tác sửa |
| Kiểm tra | Bật/tắt bảng kiểm tra lỗi |
| Xuất ▾ | Bấm mũi tên để chọn: SRT, VTT, ASS hoặc video có phụ đề |

Đưa chuột lên một nút để xem chú thích và phím tắt của nút đó.

---

## 5. Xem video và phụ đề

- Bấm nút **▶** để phát, bấm lần nữa để dừng.
- Phím **Space** (phím cách) cũng phát/dừng, **trừ khi** bạn đang gõ chữ trong một ô. Khi đang gõ, dùng **Ctrl+Space**.
- Kéo **thanh tua** để đến đoạn bất kỳ. Ô bên cạnh hiện thời điểm đang phát.
- Phím **←** / **→**: lùi / tới 1 giây. **Shift+←** / **Shift+→**: lùi / tới 5 giây.
- Phụ đề hiện chồng lên video, đổi dòng đúng theo từng khung hình.
- Khi video đang phát, bảng phụ đề tự chọn dòng đang nói.
- Nút **Lặp dòng**: khi bật, video phát đi phát lại đúng đoạn của dòng đang chọn. Rất tiện khi cần nghe kỹ một câu khó.

---

## 6. Dải dạng sóng âm thanh

Dưới video là một dải hình sóng, cho thấy chỗ nào có tiếng (sóng cao) và chỗ nào im lặng (sóng phẳng).
Mỗi dòng phụ đề là một **khối màu** nằm trên dải sóng.

- **Bấm vào chỗ trống** trên dải sóng: video nhảy đến thời điểm đó.
- **Bấm vào một khối**: chọn dòng phụ đề đó trong bảng.
- **Kéo mép trái hoặc mép phải của khối**: đổi giờ bắt đầu hoặc kết thúc. Nhìn sóng để kéo mép khớp với chỗ bắt đầu và hết tiếng nói.
  Mỗi lần kéo là một bước hoàn tác. Một dòng luôn dài ít nhất 100 ms.
- **Lăn chuột**: phóng to / thu nhỏ, xem được từ 5 đến 120 giây một lúc (mặc định khoảng 20 giây).

---

## 7. Bảng phụ đề

Các cột:

| Cột | Ý nghĩa |
|---|---|
| STT | Số thứ tự, xếp theo giờ bắt đầu |
| ⚠ | Biểu tượng lỗi hoặc cần xem lại |
| Bắt đầu / Kết thúc | Giờ dạng `giờ:phút:giây,mili-giây` |
| Thời lượng | Dòng hiện trên màn hình bao lâu |
| CPS | Số ký tự mỗi giây. Số **đỏ** nghĩa là dòng hiện quá nhanh, người xem đọc không kịp |
| Nội dung | Chữ phụ đề |

Màu dòng:

- **✖ đỏ**: lỗi nghiêm trọng. Phải sửa thì mới xuất được.
- **⚠ vàng**: cảnh báo, hoặc AI không chắc chắn. Nên xem lại nhưng không bắt buộc.

Thao tác:

- Bấm một dòng: video nhảy đến đầu dòng đó, và khung sửa (mục 8) hiện nội dung dòng.
- Giữ **Ctrl** hoặc **Shift** khi bấm để chọn nhiều dòng (dùng cho Dịch thời gian và Nới thời gian).

---

## 8. Sửa một dòng phụ đề

Chọn một dòng trong bảng. Khung sửa ở phía dưới gồm:

### 8.1. Sửa chữ

- Gõ trong ô nội dung. Muốn xuống dòng trong cùng một phụ đề thì bấm **Enter**.
- Bên dưới ô hiện số ký tự của từng dòng chữ và CPS, để bạn biết dòng có quá dài hay quá nhanh không.
- Lưu bằng một trong ba cách: bấm **Lưu**, bấm **Ctrl+Enter**, hoặc chỉ cần bấm sang dòng khác (phần mềm tự lưu).
- Sửa chữ một dòng thì dấu ⚠ "AI không chắc" của dòng đó tự tắt.

### 8.2. Sửa giờ

- Gõ giờ vào ô **Bắt đầu** hoặc **Kết thúc**, theo dạng `00:00:00,000`, rồi bấm Enter.
- Nút **−100** / **+100**: lùi hoặc tiến 0,1 giây.
- Nút **[ Đầu = vị trí phát** (phím **[**): lấy thời điểm video đang phát làm giờ bắt đầu.
- Nút **Cuối = vị trí phát ]** (phím **]**): lấy thời điểm video đang phát làm giờ kết thúc.

Cách căn giờ nhanh nhất: phát video, nghe đến chỗ câu bắt đầu thì bấm **[**, đến chỗ hết câu thì bấm **]**.
(Hai phím này chỉ có tác dụng khi bạn không đang gõ trong ô chữ.)

### 8.3. Các nút khác

| Nút | Phím | Việc làm |
|---|---|---|
| Tách | Ctrl+T | Tách dòng làm hai tại vị trí con trỏ chữ. Đặt con trỏ vào **giữa** nội dung trước khi bấm |
| Gộp với dòng sau | Ctrl+M | Nối dòng đang chọn với dòng ngay sau nó |
| Thêm dòng tại vị trí phát | — | Tạo dòng mới ở thời điểm video đang phát. Thời điểm đó phải nằm ở **khoảng trống** giữa hai dòng |
| Xóa | — | Xóa dòng đang chọn |
| Đánh dấu đã xem | — | Tắt dấu ⚠ khi bạn đã nghe lại và thấy dòng đúng, không cần sửa |

### 8.4. Hoàn tác và làm lại

- **Ctrl+Z**: hoàn tác thao tác vừa làm. **Ctrl+Y** (hoặc Ctrl+Shift+Z): làm lại.
- Khi bạn đang gõ dở trong ô chữ, Ctrl+Z chỉ xóa chữ vừa gõ. Khi không gõ dở, Ctrl+Z hoàn tác thao tác của cả phần mềm.
- Lịch sử hoàn tác mất khi đóng dự án hoặc thoát phần mềm. Nhưng mọi thay đổi đã lưu thì **không** mất.

---

## 9. Dịch thời gian nhiều dòng

Dùng khi toàn bộ phụ đề hiện sớm hoặc muộn hơn lời nói một khoảng như nhau.

1. Muốn dịch **tất cả**: chỉ cần chọn một dòng hoặc không chọn gì.
   Muốn dịch **một số dòng**: chọn từ 2 dòng trở lên (giữ Ctrl/Shift khi bấm).
2. Menu **Chỉnh sửa → Dịch thời gian…**.
3. Nhập số mili-giây. Số dương = muộn hơn, số âm = sớm hơn. Ví dụ `-500` là sớm hơn nửa giây.
4. Bấm **OK**. Muốn bỏ thì Ctrl+Z.

---

## 10. Tìm và thay thế

- **Ctrl+F** (menu **Chỉnh sửa → Tìm…**): mở thanh tìm kiếm.
- **Ctrl+H** (**Chỉnh sửa → Tìm và thay thế…**): mở thanh tìm kèm ô thay thế.

Trên thanh:

| Thành phần | Việc làm |
|---|---|
| Ô **Tìm…** | Gõ chữ cần tìm. Bộ đếm (ví dụ `1/4`) cho biết đang ở kết quả thứ mấy trên tổng số |
| **Sau** (Enter) / **Trước** (Shift+Enter) | Nhảy đến kết quả kế tiếp / trước đó |
| **Phân biệt hoa thường** | Đánh dấu thì "Hà Nội" khác "hà nội" |
| **Khớp nguyên từ** | Đánh dấu thì tìm "an" sẽ không khớp "bạn" |
| Ô **Thay bằng…** | Chữ thay vào |
| **Thay** | Bấm lần đầu để chọn kết quả, bấm lần nữa để thay kết quả đó |
| **Thay tất cả** | Thay mọi kết quả một lúc. Một lần Ctrl+Z hoàn tác được tất cả |
| Nút đóng (Esc) | Đóng thanh |

Ví dụ: AI viết sai một tên riêng ở 10 chỗ. Gõ tên sai vào ô Tìm, tên đúng vào ô Thay bằng, rồi bấm **Thay tất cả**.

---

## 11. Kiểm tra lỗi phụ đề

### 11.1. Mở bảng kiểm tra

Bấm **F7**, nút **Kiểm tra** trên thanh công cụ, hoặc menu **Kiểm tra → Bảng kiểm tra phụ đề**.
Bảng luôn tự cập nhật sau mỗi lần sửa.

- Dòng tóm tắt, ví dụ: **"2 lỗi nghiêm trọng (chặn xuất) · 5 cảnh báo"**.
- Danh sách lỗi có các cột Dòng, Mức, Lỗi, Mô tả. Bấm một lỗi để nhảy đến dòng phụ đề đó.
- **F8**: đến lỗi kế tiếp. **Shift+F8**: về lỗi trước.

### 11.2. Các loại lỗi

**Lỗi nghiêm trọng** (đỏ, phải sửa mới xuất được):

| Lỗi | Nghĩa | Cách sửa |
|---|---|---|
| Bắt đầu không nhỏ hơn kết thúc | Giờ kết thúc sớm hơn hoặc bằng giờ bắt đầu | Sửa lại giờ |
| Ngoài phạm vi video | Dòng bắt đầu trước 0 hoặc nằm quá độ dài video | Sửa giờ hoặc xóa dòng |
| Chồng lấn | Dòng kết thúc sau khi dòng kế tiếp đã bắt đầu | Dùng lệnh **Sửa chồng lấn** hoặc kéo mép khối |
| Không có nội dung | Dòng trống | Gõ chữ hoặc xóa dòng |

**Cảnh báo** (vàng, vẫn xuất được):

| Cảnh báo | Nghĩa |
|---|---|
| Đọc quá nhanh | CPS vượt mức cho phép (mặc định 17 ký tự/giây) |
| Quá ngắn / Quá dài | Dòng hiện ít hơn 0,833 giây hoặc lâu hơn 7 giây |
| Dòng chữ quá dài | Một dòng chữ quá 42 ký tự |
| Quá nhiều dòng chữ | Một phụ đề có hơn 2 dòng chữ |
| Quá sát dòng sau | Hai dòng cách nhau dưới 80 ms |
| Cần nghe lại | AI không chắc một số từ trong dòng |

Các mức con số trên đổi được trong **Cài đặt → Quy tắc phụ đề** (mục 16.4).

### 11.3. Ba lệnh sửa tự động (menu Kiểm tra, hoặc nút trong bảng kiểm tra)

| Lệnh | Việc làm |
|---|---|
| **Nới thời gian (dòng chọn)** | Kéo dài giờ kết thúc của các dòng đang chọn vào khoảng trống phía sau, để người xem kịp đọc. Không đè lên dòng sau |
| **Nới thời gian (mọi dòng đọc nhanh)** | Làm như trên cho mọi dòng bị cảnh báo đọc quá nhanh |
| **Sửa chồng lấn** | Kéo giờ kết thúc của dòng trước về trước giờ bắt đầu của dòng sau. Hai dòng bắt đầu cùng lúc thì bạn phải tự sửa |

Mọi lệnh đều hoàn tác được bằng Ctrl+Z. Nếu không còn gì để sửa, thanh trạng thái sẽ báo.

---

## 12. Từ điển dự án

Dùng khi video có tên riêng, thuật ngữ mà AI hay viết sai (tên người, tên công ty, từ chuyên ngành).

1. Menu **Dự án → Từ điển dự án…**.
2. Gõ mỗi từ trên một dòng, ví dụ:
   ```
   Rizin
   Sekihara
   Akira Shibata
   ```
3. Bấm **OK**, rồi **tạo phụ đề lại** (mục 3.5). Từ điển chỉ có tác dụng ở lần chạy AI tiếp theo.

Lưu ý: từ điển giúp nhiều với mô hình nhỏ (small). Với large-v3-turbo, mô hình thường đã viết đúng tên riêng.
Từ điển có khi còn làm kết quả kém đi một chút. Hãy so sánh trước khi giữ.

---

## 13. Nhập phụ đề có sẵn (SRT/VTT)

Dùng khi bạn đã có tệp phụ đề (người khác làm, hoặc tải từ nơi khác) và muốn sửa tiếp trong SubStudio.

1. Menu **Tệp → Nhập phụ đề (SRT/VTT)…** (Ctrl+I), chọn tệp `.srt` hoặc `.vtt`.
2. Nếu dự án đang có phụ đề, phần mềm hỏi có thay không.
3. Các dòng nhập vào được ghi nguồn là "nhập".

Nếu tệp bị hỏng, phần mềm báo **dòng đầu tiên bị lỗi** và không nhập gì cả, nên phụ đề cũ vẫn nguyên.
Lần nhập hoàn tác được bằng Ctrl+Z.

---

## 14. Xuất phụ đề và xuất video

### 14.1. Xuất tệp phụ đề

Menu **Tệp** hoặc nút **Xuất ▾**:

| Lệnh | Phím | Dùng cho |
|---|---|---|
| Xuất SRT… | Ctrl+E | Định dạng phổ biến nhất. YouTube, VLC, phần mềm dựng phim đều đọc được |
| Xuất VTT… | Ctrl+Shift+E | Dùng cho trang web (thẻ video HTML5) |
| Xuất ASS… | — | Có kiểu chữ (phông, cỡ, màu, viền) theo **Cài đặt → Kiểu phụ đề** |

Chọn nơi lưu và tên tệp, rồi bấm **Save**. Tệp được lưu bằng mã UTF-8, giữ đúng dấu tiếng Việt.
Thư mục gợi ý sẵn là `exports\` trong thư mục dự án.

### 14.2. Xuất video có phụ đề in sẵn (MP4)

Menu **Tệp → Xuất video có phụ đề (MP4)…** (Ctrl+Alt+E).

- Phụ đề được "in" thẳng vào hình. Người xem không cần bật phụ đề, và cũng không tắt được.
- Kiểu chữ lấy theo **Cài đặt → Kiểu phụ đề**.
- Việc xuất chạy nền, có thanh % và nút **Hủy**. Khi hủy, không còn tệp dở dang nào.
- Thời gian: khoảng 8 giây cho video 41 giây. Video dài thì lâu hơn tương ứng.
- Không được lưu đè lên chính tệp video gốc.

### 14.3. Kiểm tra trước khi xuất

- Còn **lỗi nghiêm trọng** → phần mềm không xuất, và mở bảng kiểm tra để bạn sửa.
- Chỉ còn **cảnh báo** → phần mềm hỏi **"Vẫn xuất?"** và cho biết số lượng từng loại. Bấm **Có** để xuất, **Không** để quay lại sửa.

---

## 15. Quy trình mẫu từ đầu đến cuối

1. Mở `SubStudio.exe` → **Dự án mới…** → chọn video → **OK**.
2. **Tạo phụ đề** → Ngôn ngữ **Tiếng Việt** (mô hình tự chọn large-v3-turbo) → **Bắt đầu**. Lần đầu, đồng ý tải mô hình.
3. Chờ xong. Bấm **F8** để đi qua từng dòng có ⚠. Ở mỗi dòng, bật **Lặp dòng** để nghe lại rồi sửa chữ.
   Nếu dòng đã đúng, bấm **Đánh dấu đã xem**.
4. Tên riêng sai nhiều chỗ → **Ctrl+H**, **Thay tất cả**.
5. Giờ lệch → kéo mép khối trên dải sóng, hoặc dùng phím **[** **]**.
6. **F7**: xem còn lỗi đỏ không. Dùng **Nới thời gian (mọi dòng đọc nhanh)** cho các cảnh báo đọc nhanh.
7. **Ctrl+E** xuất SRT, hoặc **Ctrl+Alt+E** xuất video có phụ đề.

Bạn không cần bấm "Lưu dự án". Phần mềm tự lưu sau mỗi thao tác.

---

## 16. Cài đặt

Mở bằng menu **Cài đặt → Cài đặt…** (Ctrl+,). Bấm **Lưu** để áp dụng, **Hủy** để bỏ.

### 16.1. Thẻ Chung

- **Chủ đề**: **Sáng**, **Tối**, hoặc **Theo Windows** (theo chế độ sáng/tối của máy).
  Cũng đổi nhanh được ở menu **Cài đặt → Chủ đề**.
- **Thư mục mô hình**: nơi chứa mô hình AI. Bấm **Chọn…** để đổi, ví dụ sang ổ còn nhiều chỗ trống.
  Cũng đổi được ở menu **Cài đặt → Thư mục mô hình…**.
- **Mô hình mặc định** cho từng ngôn ngữ (Tự động, Tiếng Việt, Tiếng Anh).

### 16.2. Thẻ Nhận dạng

- Ô **"Lọc đoạn không có tiếng nói (VAD) trước khi nhận dạng"**. **Nên để bật.**
  Nếu tắt, AI có thể "nghe" ra chữ ở đoạn nhạc nền hoặc im lặng. Có tác dụng từ lần tạo phụ đề tiếp theo.

### 16.3. Thẻ Kiểu phụ đề

Dùng cho **xuất ASS** và **xuất video có phụ đề**:

- Phông chữ, Cỡ chữ (tính theo khung hình cao 1080 điểm ảnh), Chữ đậm.
- Màu chữ, Màu viền, Độ dày viền.
- Ô xem trước cho thấy phụ đề sẽ trông như thế nào.
- Nút **Về kiểu mặc định** để trả lại như ban đầu.

### 16.4. Thẻ Quy tắc phụ đề (riêng cho dự án đang mở)

| Quy tắc | Mặc định |
|---|---|
| Số ký tự tối đa mỗi dòng chữ | 42 |
| Số dòng chữ tối đa | 2 |
| Thời lượng tối thiểu | 833 ms |
| Thời lượng tối đa | 7000 ms |
| Tốc độ đọc tối đa (CPS) | 17,0 |
| Khoảng cách tối thiểu giữa hai dòng | 80 ms |
| Khoảng nghỉ để ngắt câu | 500 ms |

- Nút **Về mặc định Netflix** trả lại các số trên (theo chuẩn phụ đề của Netflix).
- Nếu nhập số vô lý (ví dụ tối thiểu lớn hơn tối đa), dòng chữ đỏ giải thích lỗi và nút **Lưu** bị khóa.
- Bảng kiểm tra lỗi chạy lại ngay theo quy tắc mới. Nhưng các dòng phụ đề đang có **không** bị chia lại.
  Quy tắc chia câu chỉ dùng ở lần tạo phụ đề sau.
- Khi chưa mở dự án nào, thẻ này bị khóa.

---

## 17. Mở lại dự án, video bị di chuyển

### 17.1. Mở dự án

- Bấm thẻ ở **Dự án gần đây** trên màn hình chào, hoặc menu **Tệp → Mở gần đây**.
- Hoặc **Tệp → Mở dự án…** (Ctrl+O) rồi chọn tệp `project.db` trong thư mục dự án.

### 17.2. Video đã bị di chuyển, đổi tên hoặc xóa

Khi mở dự án mà không thấy video, phần mềm hỏi:

- **Tìm video…**: chọn lại tệp video. Phần mềm kiểm tra đúng video cũ (độ dài khớp) và có tiếng.
  Chọn nhầm video khác thì bị từ chối.
- **Mở không có video**: vẫn sửa, kiểm tra và xuất được phụ đề. Nhưng không phát được video, không tạo phụ đề lại được,
  không dùng được "Thêm dòng tại vị trí phát" và phím [ ].

Sau đó, muốn gắn lại video thì vào menu **Dự án → Liên kết lại video…**.

---

## 18. Dữ liệu được lưu ở đâu

Mỗi dự án là một thư mục (mặc định trong `Documents\SubStudio\`):

| Tệp / thư mục | Chứa gì |
|---|---|
| `project.db` | Toàn bộ dự án: phụ đề, các lần chạy AI, từ điển, lịch sử sửa. **Tệp quan trọng nhất** |
| `cache\audio.wav` | Âm thanh tách từ video. Xóa được; phần mềm sẽ tạo lại khi cần |
| `exports\` | Nơi gợi ý lưu các tệp đã xuất |

- **Tự động lưu**: mọi thao tác được ghi ngay. Không có nút "Lưu dự án".
- Nếu máy tắt đột ngột: mọi thay đổi đã lưu vẫn còn. Chỉ mất chữ đang gõ dở (chưa Ctrl+Enter, chưa chuyển dòng)
  và lịch sử hoàn tác.
- **Sao lưu**: chép cả thư mục dự án sang nơi khác. Video gốc không nằm trong thư mục dự án, nên nhớ giữ video.
- Phần mềm **không bao giờ ghi đè** kết quả gốc của AI. Bạn chỉ sửa trên bản phụ đề.
- Thiết lập của phần mềm (chủ đề, mô hình đã chọn…) lưu trong registry Windows, tại `HKCU\Software\SubStudio\SubStudio`.

---

## 19. Bảng phím tắt đầy đủ

| Nhóm | Phím | Việc làm |
|---|---|---|
| Dự án | Ctrl+N | Dự án mới |
| | Ctrl+O | Mở dự án |
| | Ctrl+R | Tạo phụ đề |
| | Ctrl+I | Nhập phụ đề SRT/VTT |
| | Ctrl+, | Cài đặt |
| Xuất | Ctrl+E | Xuất SRT |
| | Ctrl+Shift+E | Xuất VTT |
| | Ctrl+Alt+E | Xuất video có phụ đề |
| Phát | Space | Phát / dừng (khi không gõ chữ) |
| | Ctrl+Space | Phát / dừng (mọi lúc) |
| | ← / → | Lùi / tới 1 giây |
| | Shift+← / Shift+→ | Lùi / tới 5 giây |
| Sửa | Ctrl+Enter | Lưu nội dung dòng đang sửa |
| | [ | Đặt giờ bắt đầu = vị trí phát |
| | ] | Đặt giờ kết thúc = vị trí phát |
| | Ctrl+T | Tách dòng tại con trỏ |
| | Ctrl+M | Gộp với dòng sau |
| | Ctrl+Z | Hoàn tác |
| | Ctrl+Y hoặc Ctrl+Shift+Z | Làm lại |
| Tìm | Ctrl+F | Tìm |
| | Ctrl+H | Tìm và thay thế |
| | Enter / Shift+Enter | Kết quả sau / trước |
| | Esc | Đóng thanh tìm |
| Kiểm tra | F7 | Bật/tắt bảng kiểm tra |
| | F8 / Shift+F8 | Lỗi kế tiếp / lỗi trước |

---

## 20. Những lưu ý quan trọng

1. **AI không hoàn hảo.** Với tiếng Việt, mô hình tốt nhất vẫn sai khoảng 8 từ trên 100 từ. Luôn nghe lại các dòng có ⚠
   trước khi xuất. Tên riêng, số và từ nước ngoài là chỗ hay sai nhất.
2. **Chọn đúng ngôn ngữ** thay vì "Tự động" nếu bạn biết video nói tiếng gì. Kết quả sẽ tốt hơn.
3. **Âm thanh càng rõ, kết quả càng tốt.** Nhạc nền to, nhiều người nói cùng lúc hoặc tiếng vọng làm AI sai nhiều hơn.
4. **Lần đầu cần Internet** để tải mô hình (large-v3-turbo khoảng 1,6 GB). Sau đó dùng hoàn toàn không cần mạng.
   Phần mềm không gửi video hay phụ đề của bạn đi đâu.
5. **Máy yếu hoặc video dài**: dùng mô hình small cho nhanh, chấp nhận sửa nhiều hơn. Đóng bớt phần mềm nặng khi chạy AI.
6. **Còn đủ chỗ ổ đĩa**: mô hình cần tới 1,6 GB. Tệp âm thanh tạm khoảng 2 MB cho mỗi phút video. Video xuất ra cũng tốn chỗ.
7. **Đừng mở cùng một dự án ở hai cửa sổ SubStudio** cùng lúc.
8. **Đừng sửa hay xóa tệp `project.db`** bằng phần mềm khác.
9. **Đừng di chuyển video** khi đang mở dự án. Nếu đã di chuyển, dùng **Liên kết lại video…** (mục 17.2).
10. **Tạo phụ đề lại sẽ thay toàn bộ** bản đang sửa. Nên đánh dấu ô "Xuất bản hiện tại ra SRT trước khi thay".
11. **Đổi quy tắc phụ đề** không chia lại các dòng đang có, chỉ thay đổi cách kiểm tra lỗi.
12. **Cảnh báo đọc nhanh (CPS đỏ)** thường do người nói nhanh. Dùng "Nới thời gian", hoặc rút gọn câu chữ.
13. **Chữ đang gõ dở** chỉ được lưu khi bấm Ctrl+Enter, bấm Lưu hoặc chuyển sang dòng khác.

---

## 21. Sự cố thường gặp

| Hiện tượng | Cách xử lý |
|---|---|
| Windows chặn không cho mở | Bấm **More info → Run anyway** (mục 1.3) |
| "Không tìm thấy ffmpeg" | Thư mục `ffmpeg\` bị xóa hoặc bị phần mềm diệt virus chặn. Giải nén lại toàn bộ |
| Tải mô hình báo lỗi mạng | Kiểm tra Internet rồi thử lại. Hoặc chép sẵn mô hình từ máy khác: sao chép nguyên thư mục `models--mobiuslabsgmbh--faster-whisper-large-v3-turbo` (hoặc `models--Systran--faster-whisper-small`) vào thư mục `models\` |
| Không tải được mô hình dù có mạng | Thư mục SubStudio có thể nằm ở chỗ cấm ghi (như `C:\Program Files`). Chuyển sang `D:\` hoặc đổi Thư mục mô hình |
| Báo video không có âm thanh | Video thật sự không có tiếng. Chọn video khác |
| Video không hiện hình, chỉ có tiếng | Video dùng định dạng nén lạ. Phụ đề vẫn tạo và xuất bình thường. Nên chuyển video sang MP4 (H.264) để xem |
| Nhận dạng quá chậm | Chọn mô hình nhỏ hơn (small, base). Đóng bớt phần mềm khác |
| AI ra chữ ở đoạn nhạc hoặc im lặng | Kiểm tra **Cài đặt → Nhận dạng**: ô VAD phải được bật |
| Không xuất được | Còn lỗi nghiêm trọng (đỏ). Bấm F7, sửa hết lỗi đỏ rồi xuất lại |
| Bấm [ ] hoặc Space không có tác dụng | Bạn đang gõ trong ô chữ. Bấm ra ngoài (vào bảng) hoặc dùng Ctrl+Space |
| Nút "Thêm dòng tại vị trí phát" không thêm được | Vị trí phát đang nằm trong một dòng có sẵn. Tua đến khoảng trống giữa hai dòng |
| Nút "Tách" không tách được | Con trỏ chữ đang ở đầu hoặc cuối. Đặt con trỏ vào giữa nội dung |

### Kiểm tra cài đặt (dành cho người kỹ thuật)

Mở PowerShell trong thư mục SubStudio và chạy:

```powershell
.\SubStudio.exe --self-check "$env:TEMP\substudio_check.json" "D:\duong dan\video.mp4"
Get-Content "$env:TEMP\substudio_check.json"
```

Nếu mọi mục đạt, kết quả có dòng `"all_ok": true`.
