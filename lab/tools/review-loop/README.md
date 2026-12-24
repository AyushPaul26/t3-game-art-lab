# Vòng soát clip Spine

Năm lệnh cho một clip Spine 4.2 dạng JSON. Chỉ dùng thư viện chuẩn Python, không cần Spine Editor. Chạy từ thư mục gốc repo. Thêm `--loop` nếu clip lặp.

| Lệnh | Việc | Mã thoát |
| --- | --- | --- |
| `check FILE.json --clip CLIP` | Soát lưới, thứ tự vẽ và chuyển động | 0: sạch, 1: có điểm cần xem |
| `page FILE.json --clip CLIP --preview THƯ_MỤC` | Tạo `review.html` để người xem đánh dấu hoặc duyệt | 2: còn lỗi hoặc video của bản khác |
| `brief FILE.json MARKS.json` | In phần cần sửa, kèm xương và key liên quan | |
| `compare CŨ.json MỚI.json MARKS.json` | Kiểm chỉ chỗ được đánh dấu thay đổi | 1: có thay đổi ngoài dấu, hoặc dấu chưa được sửa |
| `handoff FILE.json --clip CLIP --approval DUYỆT.json --images ẢNH --output THƯ_MỤC` | Gom file bàn giao kèm SHA-256 | 2: chưa duyệt đúng bản này |

```sh
python scripts/t3lab.py run review-loop/loop check examples/lantern/lantern-v1.json --clip gust --loop
```

`page` cần thư mục do [`spine-preview`](../spine-preview/README.md) tạo ra. [Chạy trọn vòng trên mẫu đèn lồng](../../../examples/lantern/README.md)

## Máy soát tìm gì

| Mã | Mức | Nghĩa |
| --- | --- | --- |
| `mesh-fold` | error | Tam giác lật mặt khi clip chạy, texture tự gấp lên nhau |
| `mesh-weight-sum` | error | Tổng weight của đỉnh khác 1 |
| `loop-seam` | error | Frame cuối khác frame đầu |
| `order-effect-over-body` | warn | Quầng sáng, khói hoặc hạt vẽ trên thân. Dựa vào tên, sửa bằng `--body` và `--role` |
| `order-flicker` | warn | Thứ tự vẽ đổi 1–2 frame rồi trở lại |
| `pop` | warn | Một frame nhảy xa hơn hẳn các frame quanh nó |
| `loop-speed` | warn | Tốc độ đổi đột ngột qua điểm lặp |
| `mesh-unused-vertex` | warn | Đỉnh không thuộc tam giác nào |

`warn` là chỗ cần nhìn, chưa chắc sai. Máy soát không chấm chuyển động đẹp hay xấu.

## Giới hạn

- Bộ tính pose đọc rotate, translate, scale, shear, màu, attachment, deform và draw order. Với IK, transform, path, physics, linked mesh và các chế độ inherit ít dùng, lệnh in `NOT CHECKED` hoặc `NOT COMPARED`.
- `compare` lấy mẫu theo frame với sai số 0,05 đơn vị. Dữ liệu event và constraint được so nguyên văn.
- `handoff` kiểm file duyệt khớp SHA-256 của JSON. File duyệt không phải chữ ký: ai cũng có thể tạo nó, nên quy trình dựa vào việc người xem tự bấm Duyệt.

Test đối chiếu kết quả với Spine Runtime chính thức khi có Node.js và biến `LAB_SPINE_RUNTIME`. Thiếu một trong hai thì test được bỏ qua.

```sh
python scripts/run_tests.py lab --filter review-loop
```
