# Khai báo sử dụng AI

Công cụ: **Claude (Anthropic)**. Mọi nội dung do AI soạn đều được thành viên phụ trách đọc lại, chạy hoặc đối chiếu với tệp thật
trước khi đưa vào repo.

| Phần việc | AI hỗ trợ gì | Ai kiểm tra và kiểm tra bằng cách nào |
|---|---|---|
| Rà soát cấu hình PgBouncer | Đọc `pgbouncer.ini`, `userlist.txt`, `override.3-pgbouncer.php`; chỉ ra thiếu `stats_users` cho lệnh `SHOW POOLS`/`SHOW STATS` và nhắc cân đối pool (120 + 30) với `max_connections` = 250 | Hoàng: mở lại từng tệp xác nhận, thêm `stats_users` vào `pgbouncer.ini` |
| README.md | Soạn nháp theo cấu trúc giảng viên yêu cầu từ báo cáo và mã nguồn | Hoàng: đối chiếu lệnh với `run_test.ps1`, `run_benchmark.py`, số liệu với báo cáo |
| Test và CI (`tests/`, `.github/workflows/`) | Soạn nháp test cho `parse_results.py` và workflow | Tuấn: chạy `pytest` trên máy và xem workflow xanh trên GitHub |
| `override.4-replica-fixed.php`, `k6-check.yml` | Soạn nháp theo mô tả lỗi `dbname` trong báo cáo | Tân: đọc lại cấu hình, xác nhận `k6 inspect` chạy được; bản sửa chưa đo |
| Slide thuyết trình | Soạn prompt tạo slide trên Gamma từ báo cáo và mã nguồn | Cả nhóm: đối chiếu số liệu trong slide với báo cáo |
| [XÁC NHẬN: bổ sung nếu có dùng AI cho báo cáo Word hoặc việc khác] | | |

Không có khóa API hay mật khẩu thật nào được đưa cho công cụ AI.
