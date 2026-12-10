Thành viên: Chưởng Vĩnh Tuấn

Công cụ AI: Google Gemini

Phần việc sử dụng: Phân tích log lỗi đồng bộ WAL và định tuyến Read Replica (Mốc 4), viết script Python tự động chạy lặp từng mốc (run_single_moc.py), rà soát cấu hình Docker/PostgreSQL/Moodle và chuẩn hóa văn phong báo cáo.

Cách kiểm chứng: Chạy kiểm thử tải thực tế bằng k6, giám sát kết nối đọc trên Replica qua pg_stat_activity, đo độ trễ nhân bản pg_last_xact_replay_timestamp() và đối chiếu trực tiếp từ tệp kết quả JSON gốc.