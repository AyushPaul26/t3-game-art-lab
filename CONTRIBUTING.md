# Cách sửa repo

1. Đồng bộ nhánh nguồn và làm việc trên nhánh theo phạm vi thay đổi.
2. Cập nhật danh mục và manifest khi thêm skill hoặc công cụ. Dùng dữ liệu tổng hợp cho ví dụ và fixture.
3. Chạy các lệnh kiểm dưới đây. Ghi phiên bản Python, hệ điều hành và bước tái hiện khi báo lỗi.
4. Dùng pull request để mô tả thay đổi và kết quả kiểm. Mỗi commit nên có một mục đích rõ.

```sh
python scripts/t3lab.py check
python scripts/run_tests.py all --jobs 4
```

Bộ test PowerShell chạy trên Windows. Dùng `--filter <chuỗi>` để chọn nhóm test, ví dụ `python scripts/run_tests.py lab --filter motion-study`.

Đọc [quy ước tên skill](t3/docs/skill-naming.md), [chỉ dẫn T3](t3/AGENTS.md) và [chỉ dẫn Lab](lab/AGENTS.md) khi sửa các phần đó. Khi đổi file phân phối, thử cài và nâng cấp trong thư mục thử. Git giữ byte gốc trong `lab/`.

Giữ asset dự án, cấu hình máy, thông tin đăng nhập và file xuất ngoài Git. [Danh mục tài nguyên](lab/refs/README.md) dùng đường dẫn tương đối.
