# Xem clip Spine đúng tốc độ

Biến JSON Spine 4.2 và ảnh thành video MP4 chạy 1×, một ảnh tổng hợp pose và GIF nếu cần. File nguồn chỉ được đọc.

```sh
python scripts/t3lab.py run spine-preview/preview examples/lantern/lantern-v2.json --output review-v2 --gif
```

Thư mục `--output` phải chưa tồn tại. Ảnh được tìm theo thứ tự: `--images` hoặc `--atlas`, file `.atlas` cùng tên, rồi thư mục `images` ghi trong JSON.

## Cần chuẩn bị

| Thứ cần | Cách lấy | Chỉ đường dẫn |
| --- | --- | --- |
| Spine Runtime | `npm install --prefix spine-runtime @esotericsoftware/spine-webgl@~4.2.0`, file nằm ở `spine-runtime/node_modules/@esotericsoftware/spine-webgl/dist/iife/spine-webgl.js` | `--runtime` hoặc `LAB_SPINE_RUNTIME` |
| Chrome, Edge hoặc Chromium | Bản cài thông thường | `--browser` hoặc `T3LAB_BROWSER` |
| FFmpeg có libx264 | [ffmpeg.org](https://ffmpeg.org/download.html) | `--ffmpeg`, mặc định lấy từ PATH |

Repo không kèm Spine Runtime vì nó có giấy phép riêng. Đọc [Spine Runtimes License](https://esotericsoftware.com/spine-runtimes-license) trước khi dùng trong sản phẩm. Để thư mục runtime ngoài Git.

## Giới hạn

Clip được phát một mình, từ setup pose, không mix. Kết quả trong Spine Editor và trong game cần kiểm riêng.
