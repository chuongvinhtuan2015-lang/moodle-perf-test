# Tối ưu hiệu năng CSDL cho kỳ thi trực tuyến trên Moodle

Đề tài Nhóm 3, môn Điện toán đám mây (Viện Công nghệ số, Trường ĐH Thủ Dầu Một).
Repo chứa môi trường Docker Compose, cấu hình 5 mốc tối ưu (OPcache, Redis, PgBouncer, Read Replica),
kịch bản tải k6 mô phỏng kỳ thi trắc nghiệm và script tự động đo và tổng hợp kết quả.

Kết quả chính ở 150 người dùng ảo (20 lượt đo hợp lệ): so với cấu hình mặc định, Mốc 4 giảm p95 từ 4.416,9 ms
xuống 2.466,6 ms (-44,2%) và tăng thông lượng từ 22,98 lên 34,12 req/s (+48,5%).
Hai bước có ý nghĩa thống kê (Welch, p < 0,05) là OPcache (Mốc 1) và PgBouncer (Mốc 3).

## Yêu cầu

- Windows 10/11 với PowerShell (các script đo là `run_test.ps1`)
- Docker Desktop (đã dùng Docker Engine 28.3.0), RAM từ 16 GB trở lên
- [k6](https://grafana.com/docs/k6/latest/set-up/install-k6/) (đã dùng v2.4.0)
- Python 3.12+ để chạy `run_benchmark.py`, `results/parse_results.py` và test
- Hai tệp CSDL `backups/baseline_clean.sql` và `backups/tuned_clean.sql`: tải từ trang Releases của repo,
  xem [backups/README.md](backups/README.md)

## Cài đặt và chạy

```powershell
# 1. Dựng 5 container (Moodle, PostgreSQL chính, PostgreSQL bản sao, PgBouncer, Redis)
docker compose up -d

# 2. Chờ Moodle khởi tạo xong: mở http://localhost:8088 thấy trang đăng nhập

# 3. Chạy một mốc (0-4): đổi cấu hình, khôi phục CSDL sạch, chạy k6, lưu results\moc_<mốc>_<giờ>.json
.\run_test.ps1 -Moc 3

# 4. Hoặc chạy tự động Mốc 0 -> 4 nhiều vòng (sửa SO_LAN_CHAY trong run_benchmark.py; mặc định 5 vòng)
python run_benchmark.py

# 5. Tổng hợp các tệp JSON thành results\tong_hop_hieu_nang.xlsx
pip install -r requirements.txt
python results\parse_results.py
```

Năm mốc (mỗi mốc kế thừa mốc trước):

| Mốc | Nội dung | Tệp cấu hình chính |
|---|---|---|
| 0 | Mặc định (Baseline) | `configs/moodle/override.0-1.php` |
| 1 | PHP OPcache, Logstore buffer 50 -> 500 | `configs/opcache-opt.ini` |
| 2 | Redis cho Session và MUC | `configs/moodle/override.2-redis.php`, `configs/muc/muc_redis.php` |
| 3 | PgBouncer (pool_mode = session), `max_connections` 100 -> 250 | `configs/pgbouncer/pgbouncer.ini`, `configs/moodle/override.3-pgbouncer.php` |
| 4 | Read Replica, phân luồng đọc/ghi | `configs/moodle/override.4-replica.php` |

`configs/moodle/override.4-replica-fixed.php` là bản sửa cấu hình Mốc 4: Moodle bỏ qua `dbname` của bản sao nên kết nối
chỉ đọc phải trỏ thẳng tới `postgres-replica:5432`. Bản sửa này chưa có số liệu đo.

## Biến môi trường và thông tin đăng nhập

Dự án không dùng tệp `.env`. Các mật khẩu trong `docker-compose.yml`, `configs/` và `k6/` (ví dụ `moodlepassword`,
`AdminPassword123!`, `Student123!`) là **giá trị giả chỉ dùng cho môi trường thử nghiệm cục bộ**, không phải tài khoản thật.
Không dùng các giá trị này ở môi trường thật. Nếu cần chạy thật, đổi giá trị và `auth_type` của PgBouncer (hiện là `trust`).

## Chạy test

```bash
pip install -r requirements.txt
pytest -q
```

Test kiểm tra `results/parse_results.py` tổng hợp đúng số liệu k6. Workflow `.github/workflows/ci.yml` chạy test này
và kiểm tra cú pháp `docker-compose.yml` trên mỗi pull request.

## Cấu trúc thư mục

```
docker-compose.yml        # 5 container của môi trường thử nghiệm
run_test.ps1              # chuyển mốc cấu hình, khôi phục CSDL, chạy k6
run_benchmark.py          # chạy lặp Mốc 0 -> 4 nhiều vòng
configs/                  # cấu hình Moodle, PgBouncer, OPcache, MUC của từng mốc
k6/                       # kịch bản tải quiz_load_test.js và danh sách 200 tài khoản
results/                  # parse_results.py và bảng tổng hợp tong_hop_hieu_nang.xlsx
backups/                  # hướng dẫn tải bản sao lưu CSDL (tệp .sql ở GitHub Releases)
tests/                    # test tự động
```

## Thành viên và phần việc

| Thành viên | Phần việc |
|---|---|
| Dương Đức Hoàng (nhóm trưởng) | Cấu hình PgBouncer (Mốc 3-4), checklist vận hành, báo cáo tổng kết |
| Hoàng Ngọc Nhật Tân | Kịch bản k6, đo Mốc 0, read replica và phân luồng đọc/ghi (Mốc 4) |
| Chưởng Vĩnh Tuấn | Môi trường Docker Compose, CSDL sạch và tài khoản kiểm thử, chạy lặp và tổng hợp số liệu |

Giảng viên hướng dẫn: ThS. Nguyễn Đình Thọ. Khai báo dùng AI: xem [AI_USE.md](AI_USE.md).
