# Nhật ký thay đổi

Xem [phiên bản hiện hành](t3/VERSION) và [nhật ký T3](t3/CHANGELOG.md).

## 0.13.0 — 2026-12-24

- Thêm vòng soát clip Spine: kiểm lưới, thứ tự vẽ và chuyển động, trang đánh dấu đúng khung, so bản sửa với phần được đánh dấu, gom file bàn giao.
- Thêm `spine-preview` để xem JSON Spine 4.2 thành video 1×. Người dùng tự tải Spine Runtime.
- Thêm mẫu đèn lồng chạy trọn vòng, gồm bản lỗi cố ý, bản đã sửa và bản sửa theo dấu.
- Gộp và bỏ ba skill chung chung. [Chi tiết](t3/CHANGELOG.md)
- Phát hành theo giấy phép MIT. Thêm quy tắc ứng xử và hướng dẫn đóng góp tiếng Việt, tiếng Anh.
- Viết lại README hai ngôn ngữ, mẫu issue và mẫu pull request. Nêu cách chạy bộ cài khi Windows chặn script.
- CI kiểm lỗi Python bằng Ruff.

## 0.12.0 — 2026-12-07

- Thêm skill và hướng dẫn tối ưu token cho agent art và animation, gồm nạp ngữ cảnh theo nhu cầu, prompt caching, chọn model và xử lý tác vụ theo lô.

## 0.11.0 — 2026-12-07

- Thêm bảng năng lực, sơ đồ kiến trúc, mục lục tài liệu và ví dụ chạy thử với timeline Spine, danh mục tài nguyên và After Effects.
- Thêm hướng dẫn After Effects về expression, Render Queue và chuỗi PNG có alpha.

## 0.10.0 — 2026-12-07

- Thêm hướng dẫn cài spine-unity, nhập asset, chọn renderer và kiểm mix, track, event, skin trong Unity.
- Thêm ví dụ Particle System trong URP về module, vật liệu và thứ tự hiển thị.

## 0.9.0 — 2026-12-07

- Thêm hướng dẫn chuẩn bị art 2D với quy ước layer, cắt sprite, đóng gói atlas, không gian màu và alpha.
- Bổ sung tài liệu Photoshop Generator, Export As và Actions/Batch. Thêm câu hỏi thường gặp và cách xử lý lỗi cài đặt.

## 0.8.0 — 2026-12-07

- Thêm hướng dẫn Unity cho Animator Controller, Blend Tree, Timeline, Animation Events, tween UI và đo hiệu năng animation trên mobile.
- Thêm checklist kiểm Spine export, chuỗi PNG từ After Effects, pivot và scale khi nhập vào Unity.

## 0.7.0 — 2026-12-06

- Thêm hướng dẫn easing cho UI game, bảng tra thời lượng và checklist về trạng thái, input, giảm chuyển động và tính nhất quán.

## 0.6.0 — 2026-12-04

- Bổ sung skill nền tảng animation và VFX, cùng hướng dẫn kỹ thuật về Git LFS, nhập texture mobile và tổ chức asset Unity.
- Mở rộng checklist Unity VFX cho profiling, overdraw, vật liệu, atlas và bộ nhớ.
- Phân phối các công cụ Lab đọc timeline, tạo pose track và kiểm danh mục tài nguyên bằng thư viện chuẩn Python.
- Cập nhật danh mục skill, bộ cài và kiểm thử trên Linux, Windows và macOS. Khi nâng cấp, bộ cài xử lý các đăng ký cũ dựa trên biên nhận.

## 0.5.0 — 2026-12-04

- Chuẩn hóa hướng dẫn công việc và tài liệu xuất PSD, Spine, tối ưu Unity VFX.
- Cập nhật danh mục, bộ cài và cơ chế sao lưu khi nâng cấp.
- Mở rộng kiểm dữ liệu animation và xác minh hash tài nguyên.

## 0.4.8 — 2026-12-04

- Cập nhật hướng dẫn cài đặt, cập nhật và danh mục skill.
- Bổ sung dữ liệu tổng hợp cho kiểm thử và chạy CI với phiên bản thư viện xác định.
- Bộ cài Windows sao lưu và gỡ bản chép do nó quản lý khi nâng cấp.

## Các thay đổi trước 0.4.8

- Mở rộng hỗ trợ đọc dữ liệu Spine và xuất asset Photoshop.
- Bổ sung bộ cài Claude Code trên macOS.
- Tích hợp T3 và Lab với CLI và kiểm tra cấu trúc repo.
