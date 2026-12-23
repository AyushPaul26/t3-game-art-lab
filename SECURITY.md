# Báo lỗi bảo mật

[English](#reporting-a-security-problem)

**Không ghi chi tiết lỗi bảo mật trong issue công khai.**

1. Mở [tab Security](https://github.com/tuantt-lab/t3-game-art-lab/security) và chọn **Report a vulnerability** nếu có nút này. Báo cáo chỉ người bảo trì đọc được.
2. Nếu không thấy nút, [mở issue](https://github.com/tuantt-lab/t3-game-art-lab/issues/new/choose) xin kênh liên hệ riêng, không kèm chi tiết.

Nêu commit hoặc phiên bản, phạm vi ảnh hưởng và cách tái hiện với dữ liệu tổng hợp. Không gửi khóa, token hay asset của khách hàng. Nếu thông tin đăng nhập của bạn đã vào Git, thu hồi hoặc xoay khóa trước rồi mới báo.

Chỉ nhánh `main` nhận bản sửa. Phần cần chú ý nhất là bộ cài (`setup.ps1`, `setup.sh`, `lab/tools/host_setup.py`, `t3/scripts/install-user.ps1`) vì chúng ghi vào thư mục người dùng.

`t3lab check` và CI tìm file nguồn art và một số dạng khóa trong cây file. Kiểm tra này không thay cho việc bạn tự đọc lại thay đổi.

## Reporting a security problem

**Do not put details of a security problem in a public issue.**

1. Open the [Security tab](https://github.com/tuantt-lab/t3-game-art-lab/security) and choose **Report a vulnerability** if the button is there. Only maintainers can read the report.
2. If there is no button, [open an issue](https://github.com/tuantt-lab/t3-game-art-lab/issues/new/choose) asking for a private contact, without details.

Include the commit or version, the impact, and steps to reproduce with synthetic data. Do not send keys, tokens or client assets. If your own credentials reached Git, revoke or rotate them first.

Only the `main` branch receives fixes. The installers (`setup.ps1`, `setup.sh`, `lab/tools/host_setup.py`, `t3/scripts/install-user.ps1`) deserve the most attention because they write to the user's home folder.
