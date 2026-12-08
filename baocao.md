## 1. Thiết lập môi trường thử nghiệm (Testbed & Methodology)

* **Kiến trúc hạ tầng Container (Docker Compose):**
* **Tầng Ứng dụng (`moodle_web`):** Moodle chạy trên nền tảng PHP-Apache (cổng `8088`), sử dụng thư mục `moodledata` riêng biệt.


* **Tầng Bộ nhớ đệm (`moodle_redis`):** Máy chủ Redis lưu trữ trạng thái phiên làm việc (Session) và bộ nhớ đệm ứng dụng (MUC Cache) trên RAM.


* **Tầng Điều phối kết nối (`moodle_pgbouncer`):** PgBouncer đóng vai trò Connection Pooler trung gian, quản lý hai pool độc lập là `moodle` (luồng ghi/đọc chính) và `moodle_ro` (luồng chỉ đọc).


* **Tầng Cơ sở dữ liệu (`moodle_pg_primary` & `moodle_pg_replica`):** Cụm PostgreSQL thiết lập cơ chế nhân bản luồng vật lý (Streaming Replication) gồm 1 node Primary xử lý giao dịch ghi và 1 node Read Replica đồng bộ dữ liệu phục vụ truy vấn đọc.




* **Kịch bản kiểm thử chịu tải tự động (`k6` — `quiz_load_test.js`):**
* **Mô hình tải (Load Profile):** Mô phỏng kỳ thi trắc nghiệm trực tuyến tập trung với tổng thời gian 2 phút 05 giây mỗi lượt đo, chia làm 4 giai đoạn: tăng tải khởi động (`20s` lên `50 VUs`), tăng tải cao điểm (`30s` lên `150 VUs`), duy trì đỉnh tải đồng thời (`1m` tại `150 VUs`) và hạ tải (`15s` về `0 VUs`).


* **Luồng nghiệp vụ End-to-End:** Xoay vòng 200 tài khoản sinh viên (`student1` $\rightarrow$ `student200`), thực hiện đầy đủ 4 bước nghiệp vụ có khoảng nghỉ đọc đề thực tế (`sleep 0.5s – 1s`): (1) Lấy `logintoken` và đăng nhập $\rightarrow$ (2) Mở trang đề thi và bóc tách `sesskey` $\rightarrow$ (3) Bắt đầu lượt thi (`startattempt.php`), tuần tự trả lời và lưu từng câu hỏi kèm mã kiểm soát trình tự `:sequencecheck` $\rightarrow$ (4) Nộp bài hoàn tất (`finishattempt=1`) và kiểm tra trang xem lại (`review.php`).


* **Ngưỡng đánh giá chất lượng (SLA Thresholds):** Tỷ lệ lỗi HTTP `http_req_failed < 5%` và thời gian phản hồi phân vị 95 (`p95`) `< 3,000 ms`.




* **Quy trình tự động hóa & Kiểm soát sai số (`run_test.ps1` & `run_benchmark.py`):**
* Trước mỗi lượt đo, hệ thống tự động khôi phục cơ sở dữ liệu sạch từ bản sao lưu chuẩn (`baseline_clean.sql` hoặc `tuned_clean.sql`), xóa toàn bộ cache đĩa cục bộ (`/bitnami/moodledata/cache/*`, `localcache/*`), làm rỗng Redis (`FLUSHALL`) và nạp đúng cấu hình của từng mốc.


* Các mốc được chạy tuần tự khép kín theo từng vòng (`Mốc 0` $\rightarrow$ `Mốc 4`) với thời gian nghỉ giữa các lượt để ổn định tài nguyên phần cứng trước khi tổng hợp giá trị trung bình bằng Python (`parse_results.py`).





---

## 2. Các mốc kỹ thuật tối ưu hóa (5 Mốc — 7 Hạng mục)

Hệ thống được đánh giá tiến hóa qua 5 cấu hình kiến trúc nối tiếp nhau:

* **Mốc 0 — Cấu hình cơ sở (Baseline):**
* Sử dụng cấu hình mặc định của Moodle và PostgreSQL (`max_connections = 100`, `baseline_clean.sql` với `logstore_standard buffersize = 50`).


* Không áp dụng file tinh chỉnh PHP OPcache mở rộng (`zzz-opcache-opt.ini`), không dùng Redis và không qua PgBouncer (`override.0-1.php` kết nối thẳng tới `postgres-primary:5432`).




* **Mốc 1 — Tối ưu tầng ứng dụng (PHP OPcache & Moodle Logstore Buffer):**
* *Hạng mục 1 (PHP OPcache Tuning):* Nạp `opcache-opt.ini` để lưu trữ toàn bộ mã bytecode PHP đã biên dịch trong RAM, loại bỏ chi phí đọc và biên dịch lại mã nguồn Moodle từ đĩa cứng ở mỗi request.


* *Hạng mục 2 (Logstore Buffer Tuning):* Sử dụng `tuned_clean.sql` nâng kích thước bộ đệm ghi nhật ký hoạt động (`buffersize`) từ `50` lên `500` sự kiện, giúp giảm 90% số giao dịch `INSERT` log lẻ tẻ xuống database trong lúc sinh viên làm bài.




* **Mốc 2 — Tách trạng thái phiên và bộ nhớ đệm lên Redis (Stateless Web Tier):**
* Kế thừa Mốc 1, bổ sung *Hạng mục 3 (Redis Session)* qua `override.2-redis.php` và *Hạng mục 4 (Redis MUC Cache)* qua `muc_redis.php`.


* Chuyển toàn bộ dữ liệu phiên đăng nhập (nén nhị phân `igbinary`) và cache cấu hình/khóa học từ ổ đĩa cục bộ của container web lên RAM của máy chủ Redis tập trung, chuẩn bị nền tảng mở rộng ngang cho tầng Web.




* **Mốc 3 — Điều phối kết nối và tinh chỉnh bộ nhớ đệm PostgreSQL:**
* Kế thừa Mốc 2, bổ sung *Hạng mục 5 (Connection Pooling với PgBouncer)* qua `override.3-pgbouncer.php` và *Hạng mục 6 (PostgreSQL Memory & Connection Tuning)*.


* Nâng giới hạn kết nối PostgreSQL `max_connections` từ `100` lên `250`, tối ưu các tham số vùng nhớ đệm (`shared_buffers`, `work_mem`) và tái sử dụng kết nối DB qua PgBouncer để loại bỏ chi phí khởi tạo tiến trình (fork) liên tục trên PostgreSQL.




* **Mốc 4 — Phân tải đọc/ghi với PostgreSQL Read Replica (Read/Write Splitting):**
* Kế thừa Mốc 3, bổ sung *Hạng mục 7 (Read/Write Splitting)* qua `override.4-replica.php`.


* Cấu hình trình điều khiển cơ sở dữ liệu Moodle tách biệt hai luồng: mọi thao tác ghi bài làm (`INSERT/UPDATE`) đi qua pool `moodle` vào node Primary, trong khi toàn bộ truy vấn đọc đề thi (`SELECT`) được điều hướng qua pool `moodle_ro` sang node `postgres-replica` với độ trễ đồng bộ cho phép `'latency' => 0.02`.



---

## 3. Kết quả thực nghiệm và Biện luận

*(Chèn bảng số liệu trung bình từ sheet `TrungBinhTheoMoc` của file `tong_hop_hieu_nang.xlsx` và biểu đồ cột so sánh thông lượng `req/s` / biểu đồ đường độ trễ `p(95)` vào vị trí này).*

### Phân tích diễn biến hiệu năng qua các mốc:

* **Hiệu quả rõ rệt ở tầng ứng dụng (Mốc 0 $\rightarrow$ Mốc 1):** Việc giữ mã bytecode trên RAM bằng OPcache và gom nhóm ghi log (`buffersize = 500`) giúp giảm đáng kể áp lực CPU và I/O ghi tuần tự, kéo thời gian phản hồi giảm và tăng số lượng bài nộp hoàn tất so với Baseline.


* **Hiện tượng "điểm trũng" tại Mốc 2 và quy luật điểm nghẽn cổ chai (Theory of Constraints):** Khi chuyển Session và MUC Cache sang Redis ở Mốc 2, hiệu năng đầu cuối tạm thời suy giảm. Nguyên nhân là do kịch bản thi trắc nghiệm có đặc trưng **ghi nặng (Write-heavy)** (lưu đáp án và nộp bài liên tục), trong khi giới hạn kết nối `max_connections = 100` của PostgreSQL ở tầng dưới vẫn chưa được tháo gỡ. Đồng thời, trên môi trường Docker đơn máy chủ, chi phí giao tiếp mạng TCP qua Docker Bridge tới Redis kèm cơ chế khóa phiên tuần tự (`session_redis_acquire_lock_timeout`) cao hơn việc đọc file cục bộ từ OS Page Cache. Tuy nhiên, Mốc 2 đóng vai trò **bàn đạp kiến trúc bắt buộc** để biến tầng Web thành Stateless và gánh sẵn tải đọc cấu hình cho hai mốc sau.


* **Bứt phá hiệu năng khi mở khóa tầng Database (Mốc 2 $\rightarrow$ Mốc 3 & Mốc 4):** Ngay khi PgBouncer và bộ nhớ đệm PostgreSQL (`max_connections = 250`) được kích hoạt ở Mốc 3, nút thắt cổ chai kết nối được giải phóng hoàn toàn, giúp thông lượng tăng vọt và kéo độ trễ trung vị `med` xuống mức thấp nhất. Sang Mốc 4, việc phân tách truy vấn đọc sang Read Replica kết hợp dual-pool PgBouncer giúp hệ thống đạt sự cân bằng tải tối ưu nhất, đảm bảo 100% các bước nghiệp vụ từ đăng nhập đến nộp bài đều thành công dưới áp lực 150 người dùng đồng thời.



---

## 4. Hạn chế của đề tài và Hướng phát triển

* **Hạn chế về môi trường triển khai đơn nút vật lý (Single-Host Docker):**
* Toàn bộ các container (Web, Redis, PgBouncer, PostgreSQL Primary và Replica) đều chạy chung trên một máy tính Windows duy nhất và chia sẻ chung một ổ đĩa SSD vật lý. Điều này khiến chi phí giao tiếp mạng giữa các container bị pha trộn với tài nguyên cục bộ, đồng thời việc nhân bản dữ liệu sang Read Replica vẫn tiêu tốn chung băng thông I/O đĩa của máy chủ vật lý, làm giảm một phần lợi thế lý thuyết của kiến trúc phân tán.


* **Hạn chế về quy mô tải và tính chất kịch bản:**
* Kịch bản kiểm thử mới tập trung vào một bài thi trắc nghiệm chuẩn (`150 VUs` đồng thời) với câu hỏi dạng văn bản thuần túy, chưa bao gồm các tác vụ nặng về băng thông như tải file đính kèm, hình ảnh dung lượng lớn, video bài giảng hoặc tác vụ chạy ngầm của Moodle Cron.


* **Hướng phát triển tiếp theo:**
* **Triển khai đa máy chủ thực tế (Multi-Node Cluster / Kubernetes):** Tách riêng Web Tier, Cache Tier và Database Primary/Replica lên các máy ảo (VM) hoặc node vật lý độc lập để đo lường chính xác hiệu quả mở rộng ngang (Horizontal Auto-scaling) của nhiều container `moodle_web` đứng sau Load Balancer (Nginx/HAProxy).
* **Mở rộng kịch bản tải hỗn hợp (Mixed Workload):** Kết hợp đồng thời luồng sinh viên làm bài thi, giảng viên chấm điểm/xuất báo cáo và tiến trình nền `cron.php` để đánh giá toàn diện độ ổn định dài hạn (Soak Testing) của hệ thống.