# Danh mục tài nguyên tham khảo

Lab tra cứu các file do nhóm quản lý ngoài Git. [catalog.json](catalog.json) giữ đường dẫn tương đối, SHA-256, kích thước và mô tả.

## Kết nối thư viện

Đặt `T3LAB_REFS` trỏ tới thư mục thư viện trên máy. Có thể dùng mục `art-refs` trong `~/.t3/libraries.json` thay cho biến môi trường.

```json
{
  "schema": 1,
  "libraries": [
    {
      "id": "team-refs",
      "kind": "art-refs",
      "title": "Team reference library",
      "project": "<absolute library path>"
    }
  ]
}
```

## Tra cứu

```powershell
.\t3lab run refs root
.\t3lab run refs list leg-ik
.\t3lab run refs where sample-game/rig/leg-rig.png
.\t3lab run refs verify
```

`verify` kiểm SHA-256 theo danh mục. `verify --quick` chỉ kiểm sự hiện diện và kích thước. Chạy `t3lab run refs --help` để xem cách thêm, tra và kiểm mục trong danh mục.
