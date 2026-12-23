# Đọc chuyển động từ file export

Học cách một clip được dựng chỉ từ JSON export nhẹ, không cần `.spine`, PSD hay ảnh.

```powershell
.\t3lab run motion-study/study digest "<spine-export.json>" --anim appear
.\t3lab run motion-study/study scan "<thư-mục-export>"
```

`digest` liệt kê thời lượng, thứ tự bone bắt đầu, nhịp key và loại curve theo từng clip. Trường `fpsAssumed` trong kết quả cho biết cơ sở quy đổi thời gian sang frame. `scan` liệt kê các file JSON và tính năng Spine đã dùng.

Kiểm curve, physics và deform qua playback trong runtime đích.
