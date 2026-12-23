# Hàm timeline số cho Spine 4.2

Các hàm dùng Python 3.11 trở lên. Import từ thư mục này. Thời gian tính bằng giây, theo thứ tự tăng nghiêm ngặt. Caller lắp kết quả vào đúng kênh Spine JSON.

## Pose track

`compile_pose_tracks` nhận nhóm kênh số và các pose có ID riêng. Mỗi pose cung cấp đủ giá trị trong nhóm. Ví dụ tổng hợp sau khóa thời điểm một pose và chọn nội suy tuyến tính.

```python
from pose_tracks import compile_pose_tracks

tracks = compile_pose_tracks(
    {"arm.rotate": ["value"]},
    [
        {"id": "rest", "time": 0, "values": {"arm.rotate": [0]}},
        {"id": "reach", "time": 1, "values": {"arm.rotate": [30]}},
    ],
    interpolation="linear",
    locked_times={"reach": 1},
)
```

Dùng `stepped` cho pose giữ đến key sau, `linear` cho tốc độ thay đổi đều giữa hai giá trị, hoặc `smooth` để tạo đường Bézier. Chọn hướng quay và unwrap góc trước khi truyền vào. `locked_times` kiểm dữ liệu pose đầu vào. Đối chiếu event, các kênh còn lại và sai số float của runtime khi xác nhận thời lượng xuất.

## Curve và nối key

- `smooth_numeric(fields, poses, hold_times=...)` tạo key số và handle Bézier theo thứ tự field. Một hold cần hai pose kề nhau có cùng giá trị.
- `splice_at_key(rows, fields, at_time, tail_poses, defaults=..., hold_times=...)` giữ các key và curve trước key đã chọn. Kiểm vận tốc ở điểm nối trong runtime nếu chuyển động cần liên tục. Với kênh scale có giá trị mặc định, truyền `defaults={"x": 1, "y": 1}` khi phù hợp.

Các hàm kiểm field, ID, thứ tự thời gian và giá trị hữu hạn. Tên kênh là nhãn của caller. Attachment, event, draw order, sequence và physics cần được xử lý trong dữ liệu Spine.

```sh
python scripts/run_tests.py lab --filter animation-authoring
```

Chạy lệnh test từ thư mục gốc repo. Xem [kiểm tra timeline](../../workflows/adaptive-animation/README.md) để thử kết quả trong runtime.
