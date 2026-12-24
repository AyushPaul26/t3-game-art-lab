# Trạng thái Lab

[Manifest](config/lab-capabilities.json) ghi phiên bản và tập công cụ hiện hành. Chạy `t3lab doctor` để kiểm Python và các điểm vào.

- [Vòng soát](tools/review-loop/README.md) kiểm và so clip Spine 4.2 bằng số, tạo trang để người xem đánh dấu.
- [Xem trước](tools/spine-preview/README.md) dựng video khi máy có Spine Runtime, trình duyệt và FFmpeg.
- [Animation](workflows/adaptive-animation/README.md) đọc JSON Spine và hỗ trợ soạn timeline số cho Spine 4.2.
- [Danh mục tài nguyên](refs/README.md) hỗ trợ tra cứu, kiểm kích thước và SHA-256 của file ngoài repo.

Các bài kiểm tra dùng fixture tổng hợp. Để kiểm hiển thị, chạy asset trong editor hoặc runtime đích.
