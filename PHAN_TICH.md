# Phân tích và thiết kế: sao kê BIDV

## 1. Input / Output

| Chức năng | Input | Output khi hợp lệ | Trường hợp lỗi / bẫy |
|---|---|---|---|
| 1. Xem sao kê | Không cần nhập thêm | In toàn bộ rows theo ngày, cùng ngày theo thứ tự phát sinh | Sổ rỗng: không có dòng giao dịch |
| 2. Thêm giao dịch | Ngày, số tiền nguyên khác 0 trong [-500.000.000; 500.000.000], nội dung 1–30 ký tự | Chèn vào rows và dates; in mã GD tăng dần và vị trí từ 0 | Ngày sai, số tiền sai, nội dung rỗng/quá dài: in Lỗi, không thay đổi sổ và không tăng mã. Ngày cũ chèn đúng vị trí; ngày trùng chèn sau các giao dịch cùng ngày |
| 3. Tra khoảng ngày | Ngày bắt đầu, ngày kết thúc | In giao dịch gồm cả hai mốc; in số giao dịch, tổng tiền vào (dương), tổng tiền ra (âm) | Khoảng không có dữ liệu hoặc sổ rỗng: 0 giao dịch, hai tổng 0đ. Ngày sai hoặc khoảng ngược: báo lỗi |
| 4. Đo so sánh | n = 20.000, 40.000, 80.000 và 200 khoảng ngẫu nhiên | In thời gian (ms) của period_scan và bisect trên cùng bộ khoảng | Số đo thay đổi theo máy và tải hệ thống |
| 5. Thoát | Chọn 5 | In số giao dịch hiện có và kết thúc chương trình | Lựa chọn ngoài 1–5 báo lựa chọn không hợp lệ, menu tiếp tục |

## 2. Luồng chương trình

1. Khởi tạo Statement(make_rows()), tạo rows và dates song song.
2. Lặp menu đến khi chọn 5.
3. Chức năng 1 in toàn bộ sổ.
4. Chức năng 2 đọc đủ ba trường, gọi Statement.add; chỉ cập nhật dữ liệu sau khi mọi kiểm tra hợp lệ.
5. Chức năng 3 gọi period để lấy lát cắt và summary để tính tổng; bắt lỗi và quay lại menu.
6. Chức năng 4 tạo dữ liệu giả và các khoảng ngày dùng chung, đo hai cách tra.

## 3. Chọn bisect_left / bisect_right; bảng hai mốc

- Tra khoảng ngày: bisect_left(dates, start) tìm vị trí đầu tiên có ngày >= ngày bắt đầu, do đó không bỏ giao dịch ở ngày đầu.
- Tra mốc cuối: bisect_right(dates, end) tìm vị trí đầu tiên có ngày > ngày kết thúc, do đó lấy hết giao dịch ở ngày cuối.
- Thêm giao dịch: bisect_right(dates, date) tìm vị trí sau phần tử cuối cùng bằng ngày mới, bảo đảm giao dịch mới đứng sau các giao dịch cùng ngày.

| Khoảng ngày | bisect_left(start) | bisect_right(end) | Kết quả |
|---|---:|---:|---|
| 01/12 đến 05/12 | 0 | 6 | rows[0:6], đủ 6 giao dịch, gồm cả hai giao dịch ngày 01 và ba giao dịch ngày 05 |
| 06/12 đến 07/12 | 6 | 6 | rows[6:6], rỗng |
| 01/11 đến 30/11 | 0 | 0 | rows[0:0], rỗng |
| 05/12 đến 05/12 | 3 | 6 | Lấy đủ ba giao dịch ngày 05 |

Với khoảng ngược, kiểm tra start > end và báo Khoảng ngày không hợp lệ: <từ> - <đến> trước khi tìm mốc.

## 4. Vì sao cần dates riêng? Cái giá khi thêm

bisect cần một dãy khóa đã sắp xếp. Nếu tìm trực tiếp trên rows, mỗi phần tử là tuple gồm ngày, mã, số tiền, nội dung; dates là list song song cho phép tìm nhị phân trực tiếp theo khóa ngày. Định dạng YYYY-MM-DD có thứ tự từ điển trùng với thứ tự thời gian.

Khi thêm giao dịch phải chèn cùng vị trí vào cả rows và dates. Tìm vị trí mất O(log n), nhưng chèn vào list Python có thể phải dịch chuyển phần tử, tốn O(n); bộ nhớ phụ của dates là O(n). Hai list phải luôn được cập nhật cùng nhau.

## 5. Số đo và Big-O

Đo bằng time.perf_counter(), cùng một bộ 200 khoảng ngày cho hai cách trên từng kích thước. Số đo minh họa phụ thuộc CPU, phiên bản Python và tải hệ thống; nên chạy lại trên máy nộp bài.

| n | Duyệt cả sổ (ms, 200 khoảng) | Bisect + lát cắt (ms, 200 khoảng) |
|---:|---:|---:|
| 20.000 | 202,29 | 4,11 |
| 40.000 | 494,81 | 12,55 |
| 80.000 | 961,50 | 29,19 |

- period_scan: O(n) cho mỗi khoảng vì kiểm tra toàn bộ sổ; 200 khoảng là O(200n).
- bounds: O(log n) để tìm hai mốc, không có vòng lặp. Lấy lát cắt tạo list mới nên thêm O(k), với k là số giao dịch khớp; tổng thời gian period là O(log n + k).
- Khi n gấp đôi, duyệt cả sổ thường tăng xấp xỉ gấp đôi. Tìm hai mốc bằng bisect tăng theo logarit; thời gian thực tế còn phụ thuộc số phần tử k phải sao chép.

Phiên bản Python: Python 3.13.5 (môi trường thực hiện đo trong phiên làm việc này).
