# Đo và tối ưu hiệu năng CSDL Moodle khi thi trực tuyến

Đề tài NCKH sinh viên – Nhóm 3, D23CNTT03, Trường Đại học Thủ Dầu Một.

Môi trường thử nghiệm Moodle 5.3 + PostgreSQL 17 dựng bằng Docker Compose, kịch bản k6 mô phỏng
sinh viên làm bài thi trắc nghiệm (đăng nhập → mở đề → lưu đáp án → nộp bài) và script đo tự động
qua 5 mốc tối ưu:

| Mốc | Nội dung | File override |
|-----|----------|---------------|
| 0 | Cấu hình mặc định (baseline) | `configs/moodle/override.0-1.php` |
| 1 | PHP OPcache + Logstore write buffer 500 | `configs/moodle/override.0-1.php` + `configs/opcache-opt.ini` |
| 2 | Redis cho Session và MUC cache | `configs/moodle/override.2-redis.php` + `configs/muc/muc_redis.php` |
| 3 | PgBouncer + `max_connections = 250` | `configs/moodle/override.3-pgbouncer.php` |
| 4 | Read replica (phân luồng đọc/ghi) | `configs/moodle/override.4-replica.php` – xem [Lưu ý đã biết](#lưu-ý-đã-biết) |

## Cấu trúc thư mục

```
docker-compose.yml        Moodle, PostgreSQL primary/replica, PgBouncer, Redis
configs/                  Cấu hình từng mốc (Moodle, OPcache, MUC, PgBouncer)
k6/quiz_load_test.js      Kịch bản tải: 0 → 50 → 150 VU, tổng 125 giây
k6/students.csv           200 tài khoản sinh viên giả (student1..student200)
run_test.ps1              Chuyển hệ thống sang một mốc, khôi phục CSDL sạch, chạy k6
run_benchmark.py          Chạy lặp nhiều vòng × 5 mốc rồi tổng hợp
results/parse_results.py  Gom các file JSON của k6 thành bảng trung bình (Markdown + Excel)
scripts/fetch_backups.ps1 Tải hai bản sao CSDL sạch từ GitHub Releases
tests/                    Kiểm thử pytest cho script tổng hợp và cấu trúc repo
```

## Yêu cầu

- Windows 10/11 với PowerShell 5.1 trở lên (script đo viết bằng PowerShell)
- Docker Desktop (Compose v2), cấp tối thiểu 4 CPU và 6 GB RAM cho Docker
- [k6](https://grafana.com/docs/k6/latest/set-up/install-k6/) có trong `PATH`
- Python 3.10+ để tổng hợp kết quả: `pip install -r requirements.txt`

## 1. Dựng môi trường

```powershell
docker compose up -d
docker compose ps
```

Lần chạy đầu, container `moodle_web` tự cài Moodle vào CSDL, mất vài phút. Theo dõi bằng
`docker logs -f moodle_web` cho đến khi mở được http://localhost:8088.

Kiểm tra replica (chỉ cần cho Mốc 4):

```powershell
docker logs moodle_pg_replica --tail 20
```

Nếu log lặp lại `Waiting for primary...` thì replica chưa sao chép được từ máy chính.

## 2. Tải CSDL mẫu

Hai bản sao CSDL sạch không nằm trong repo mà ở GitHub Releases (tag `data-v1`):

| Tệp | Dùng cho | SHA256 |
|-----|----------|--------|
| `baseline_clean.sql` | Mốc 0 (Logstore buffer 50) | `0829e2ba6668b5a80f13b24bfc4d2b9383a81890a5eca193a4669fd63358aba6` |
| `tuned_clean.sql` | Mốc 1–4 (Logstore buffer 500) | `3aae5aaa29e64996d55fa2e50597800760575357eec5269ed1eb972f8a976a7e` |

Mỗi bản chứa khóa học `TEST101`, đề thi "Bai thi trac nghiem" (cmid = 2) và 200 sinh viên giả
trong `k6/students.csv`. Không có dữ liệu cá nhân thật.

```powershell
powershell -ExecutionPolicy Bypass -File scripts\fetch_backups.ps1 -Repo <chu-so-huu>/<ten-repo>
```

Script tải về `backups\` và kiểm tra SHA256; tệp đã có và đúng checksum sẽ được bỏ qua.

> Bạn không cần tự nạp hai tệp này: `run_test.ps1` xóa schema `public` và khôi phục bản sạch
> trước mỗi lượt đo để các mốc được so sánh trên cùng dữ liệu.

## 3. Chạy đo

Một mốc:

```powershell
powershell -ExecutionPolicy Bypass -File .\run_test.ps1 -Moc 0
```

Script làm 5 bước: đặt `max_connections` (100 hoặc 250) → khôi phục CSDL sạch → cấu hình
OPcache/MUC → nạp override Moodle → chạy k6. Kết quả lưu ở `results\moc_<mốc>_<giờ>.json`.

Toàn bộ (mặc định 5 vòng × 5 mốc = 25 lượt, nghỉ 15 giây giữa các lượt):

```powershell
python run_benchmark.py
```

Đổi số vòng ở biến `SO_LAN_CHAY` đầu file `run_benchmark.py`.

Ngưỡng đạt của kịch bản: `http_req_failed < 5%` và `p(95) < 3000 ms`.

## 4. Tổng hợp kết quả

```powershell
python results\parse_results.py
```

Script đọc mọi `results\*.json`, in bảng trung bình theo mốc và ghi `results\tong_hop_hieu_nang.md`,
`results\tong_hop_hieu_nang.xlsx` (sheet trung bình và sheet chi tiết từng lượt).

## 5. Kiểm thử và CI

```powershell
pip install -r requirements-dev.txt
pytest
```

GitHub Actions (`.github/workflows/ci.yml`) chạy ở mỗi lần push/pull request:

- `pytest`: kiểm tra `parse_results.py` với file JSON k6 mẫu và kiểm tra các tệp cấu hình mà
  `run_test.ps1`, `docker-compose.yml` tham chiếu đều tồn tại;
- `k6 inspect`: kiểm tra cú pháp kịch bản tải;
- PSScriptAnalyzer: kiểm tra lỗi trong các script PowerShell;
- `docker compose config`: kiểm tra tệp Compose hợp lệ.

CI không chạy đo tải thật vì cần Docker, Moodle đã cài và nhiều phút cho mỗi lượt.

## Lưu ý đã biết

- **Mốc 4 chưa thật sự đọc từ replica.** Moodle chỉ đọc `dbhost`, `dbport`, `dbuser`, `dbpass`
  của mỗi readonly instance và bỏ qua `dbname = 'moodle_ro'`, nên kết nối đọc vẫn vào pool
  `moodle` của PgBouncer (máy chính). Bản sửa đề xuất là
  `configs/moodle/override.4-replica-fixed.php` (trỏ thẳng `postgres-replica:5432`), **chưa đo**.
  Để thử, thay đường dẫn của mốc `"4"` trong `$overrideMap` của `run_test.ps1`, rồi kiểm tra
  replica có nhận truy vấn bằng `pg_stat_activity` trên `moodle_pg_replica`.
- Mật khẩu trong `docker-compose.yml` và `configs/` chỉ dùng cho môi trường thử nghiệm cục bộ.
- Hai tệp `.sql` được xuất bằng PowerShell nên có mã hóa UTF-16 LE; `run_test.ps1` đọc bằng
  `Get-Content` nên vẫn nạp đúng. Không mở rồi lưu lại bằng trình soạn thảo khác.

## Thành viên và phần việc

| Thành viên | Phần việc |
|---|---|
| Dương Đức Hoàng (nhóm trưởng) | Cấu hình PgBouncer (Mốc 3-4), checklist vận hành, báo cáo tổng kết |
| Hoàng Ngọc Nhật Tân | Kịch bản k6, đo Mốc 0, read replica (Mốc 4), README, test và CI |
| Chưởng Vĩnh Tuấn | Môi trường Docker Compose, CSDL sạch, chạy lặp và tổng hợp số liệu |

Khai báo dùng AI: xem [AI_USE.md](AI_USE.md) và [AI_USE_Tuan.md](AI_USE_Tuan.md).
