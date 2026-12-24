# Ví dụ chạy thử

**[Mẫu đèn lồng](lantern/README.md)** chạy trọn vòng soát, đánh dấu, sửa và bàn giao một clip Spine.

Hai ví dụ ngắn dưới đây dùng Python 3.11 trở lên và chạy từ thư mục gốc repo. Dữ liệu Spine là mẫu tổng hợp chỉ chứa xương và key số.

## Đọc một timeline Spine

```sh
python scripts/t3lab.py run motion-study/study digest examples/spine-tilt.json --anim tilt
```

Kết quả JSON có clip `tilt` với `durationFrames` bằng `30.0` ở `fpsAssumed` bằng `30`, tương ứng một giây. `movingBones` bằng `1` và `order` cho biết xương `pointer` bắt đầu ở frame 0. [Định dạng JSON Spine](https://esotericsoftware.com/spine-json-format)

## Kiểm file bằng danh mục Lab

```sh
python scripts/t3lab.py run refs --root examples --catalog examples/catalog.json verify
```

Kết quả `verify: 1/1 đúng` xác nhận kích thước và SHA-256 của `spine-tilt.json` khớp danh mục. [Cách dùng danh mục](../lab/refs/README.md)

## Làm một fade trong After Effects

1. Tạo composition dài hai giây, 24 fps, có một solid nhỏ trên nền trong suốt. Đặt In point của layer ở đầu composition.
2. Giữ Alt hoặc Option và chọn đồng hồ Opacity. Nhập `ease(time - inPoint, 0, 0.5, 0, 100)`. Kiểm Opacity bằng 0 ở đầu, 50 tại 0,25 giây và 100 tại 0,5 giây.
3. Thêm composition vào Render Queue, chọn `PNG Sequence` và `RGB + Alpha`, rồi render toàn composition vào thư mục trống. Kiểm 48 frame và vùng ngoài solid trong suốt.

[Hướng dẫn expression](../t3/.agents/skills/t3-after-effects-basics/references/expressions.md) · [Hướng dẫn Render Queue](../t3/.agents/skills/t3-after-effects-basics/references/render-queue-png.md)
