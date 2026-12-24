# Mẫu đèn lồng: chạy trọn vòng

Clip `gust` dài 96 frame ở 30 fps: một cơn gió đẩy đèn lồng, rồi đèn đung đưa về chỗ cũ. Clip lặp. Các lệnh chạy từ thư mục gốc repo, dùng `python3` nếu máy không có lệnh `python`.

| File | Vai trò |
| --- | --- |
| `lantern-v1.json` | Có bốn lỗi cố ý |
| `lantern-v2.json` | Đã sửa bốn lỗi, máy soát không báo gì |
| `lantern-v2-marks.json` | Danh sách sửa mẫu, tạo từ trang đánh dấu |
| `lantern-v3.json` | Chỉ sửa tua đèn trong khoảng được đánh dấu |
| `images/` | Năm mảnh ảnh, tạo bằng AI cho repo này |

**Đề bài:** Đèn lồng treo trước quán, một cơn gió nhẹ thổi qua. Người chơi thấy được sức gió qua tua đèn. Dài khoảng ba giây, lặp liền mạch. Đế móc đứng yên.

## 1. Máy soát trước

```sh
python scripts/t3lab.py run review-loop/loop check examples/lantern/lantern-v1.json --clip gust --loop
```

```text
ERROR mesh-fold              frames 32-35, tassel: 1 triangle(s) turn over, so the texture folds on itself
ERROR loop-seam              frame 96, tassel: last frame is 14.0 units away from the first
WARN  order-effect-over-body frames 20-32, glow: looks like a back effect by name but is drawn over hook, cord, tassel, lantern
WARN  pop                    frames 50-51, tassel: moves much further in this frame than in the frames around it
check: 2 error(s), 2 warning(s)
```

Lệnh trả mã 1. Chạy lại với `lantern-v2.json` thì kết quả là `check: 0 error(s), 0 warning(s)`.

## 2. Xem đúng tốc độ và đánh dấu

Bước này cần [Spine Runtime, trình duyệt và FFmpeg](../../lab/tools/spine-preview/README.md#cần-chuẩn-bị). Chưa có thì sang bước 3 với file dấu mẫu.

```sh
python scripts/t3lab.py run spine-preview/preview examples/lantern/lantern-v2.json --output review-v2
python scripts/t3lab.py run review-loop/loop page examples/lantern/lantern-v2.json --clip gust --loop --preview review-v2
```

Mở `review-v2/review.html`. Dừng ở một frame, kéo ô quanh tua đèn, chỉnh khoảng frame, viết ghi chú rồi tải danh sách sửa.

![Trang đánh dấu, ô cam quanh tua đèn ở frame 46](../../docs/assets/review-page.png)

## 3. Lấy phần cần sửa

```sh
python scripts/t3lab.py run review-loop/loop brief examples/lantern/lantern-v2.json examples/lantern/lantern-v2-marks.json
```

Ghi chú mẫu nói tua đung đưa cứng như thân đèn. Kết quả liệt kê key của bốn xương `tassel-1` đến `tassel-4` trong frame 34–96, và nhắc để yên `swing`, `lantern` vì hai xương này còn kéo các phần khác.

## 4. Sửa, rồi kiểm phần còn lại đứng yên

`lantern-v3.json` là kết quả sửa: tua trễ dần theo từng khớp và dừng sau cùng.

```sh
python scripts/t3lab.py run review-loop/loop compare examples/lantern/lantern-v2.json examples/lantern/lantern-v3.json examples/lantern/lantern-v2-marks.json
```

```text
CHANGED  tassel: frames 35-95 (marked)
compare: only the marked parts and frames changed
```

Thử đổi thêm một key của `lantern` trong bản sao của v3: lệnh báo `OUTSIDE` và trả mã 1.

## 5. Duyệt và bàn giao

Lặp lại bước 2 với `lantern-v3.json` và thư mục `review-v3`. Nếu bạn ưng, bấm **Duyệt bản này** để tải `lantern-v3-approval.json`, rồi chạy:

```sh
python scripts/t3lab.py run review-loop/loop handoff examples/lantern/lantern-v3.json --clip gust --loop --approval lantern-v3-approval.json --images examples/lantern/images --preview review-v3 --output handoff-v3
```

`handoff-v3/HANDOFF.md` ghi phần đã kiểm, phần chưa kiểm và SHA-256 của từng file. File duyệt của bản khác sẽ bị từ chối.

## Về mẫu

Ảnh được tạo bằng mô hình tạo ảnh, sau đó cắt và dọn viền. Rig có chín xương, một lưới 45 đỉnh cho tua đèn. File JSON dựng trực tiếp theo định dạng Spine 4.2 và đã phát bằng spine-webgl 4.2, chưa mở trong Spine Editor.
