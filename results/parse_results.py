import glob
import json
import os
import re
import pandas as pd

# Tên hiển thị tương ứng với từng mốc
MOC_LABELS = {
    0: "Mốc 0 (Baseline)",
    1: "Mốc 1 (App & Logstore Tuning)",
    2: "Mốc 2 (Redis Session & MUC)",
    3: "Mốc 3 (PgBouncer & DB Tuning)",
    4: "Mốc 4 (Read Replica R/W Splitting)",
}

def extract_moc_number(filename: str) -> int:
    """Trích xuất số mốc từ tên file (vd: moc_4_210616.json -> 4)."""
    match = re.search(r"moc_(\d+)", os.path.basename(filename), re.IGNORECASE)
    return int(match.group(1)) if match else 999

def parse_k6_json(filepath: str) -> dict:
    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)

    metrics = data.get("metrics", {})
    checks = data.get("root_group", {}).get("checks", {})
    moc_num = extract_moc_number(filepath)

    # Trích xuất các chỉ số cốt lõi từ k6 summary
    dur = metrics.get("http_req_duration", {})
    dur_ok = metrics.get("http_req_duration{expected_response:true}", {})
    reqs = metrics.get("http_reqs", {})
    failed = metrics.get("http_req_failed", {})
    chk_metric = metrics.get("checks", {})

    nop_bai = checks.get("4. Nop bai hoan tat", {}).get("passes", 0)
    dang_nhap = checks.get("1. Dang nhap thanh cong", {}).get("passes", 0)

    return {
        "Mốc": MOC_LABELS.get(moc_num, f"Mốc {moc_num}"),
        "File nguồn": os.path.basename(filepath),
        "p(95) Tổng (ms)": dur.get("p(95)", 0),
        "p(95) Hợp lệ (ms)": dur_ok.get("p(95)", 0),
        "Trung bình avg (ms)": dur.get("avg", 0),
        "Trung vị med (ms)": dur.get("med", 0),
        "Thông lượng (req/s)": reqs.get("rate", 0),
        "Tổng Request": reqs.get("count", 0),
        "Đăng nhập OK": dang_nhap,
        "Nộp bài OK": nop_bai,
        "Tỷ lệ lỗi HTTP (%)": failed.get("value", 0) * 100,
        "Check Pass (%)": chk_metric.get("value", 0) * 100,
        "_sort_key": moc_num,
    }

def main():
    current_dir = os.path.dirname(os.path.abspath(__file__))
    json_files = glob.glob(os.path.join(current_dir, "*.json"))

    if not json_files:
        print("Không tìm thấy file .json nào trong thư mục:", current_dir)
        return

    rows = []
    for fp in json_files:
        try:
            rows.append(parse_k6_json(fp))
        except Exception as e:
            print(f"Bỏ qua file {os.path.basename(fp)} do lỗi đọc JSON: {e}")

    # Bảng chi tiết từng lần chạy (sắp xếp theo Mốc và File nguồn)
    df_detail = pd.DataFrame(rows).sort_values(by=["_sort_key", "File nguồn"])

    # Gom nhóm theo Mốc và tính giá trị trung bình
    df_avg = (
        df_detail.groupby(["_sort_key", "Mốc"], as_index=False)
        .agg(
            **{
                "Số lần đo": ("File nguồn", "count"),
                "p(95) Tổng (ms)": ("p(95) Tổng (ms)", "mean"),
                "p(95) Hợp lệ (ms)": ("p(95) Hợp lệ (ms)", "mean"),
                "Trung bình avg (ms)": ("Trung bình avg (ms)", "mean"),
                "Trung vị med (ms)": ("Trung vị med (ms)", "mean"),
                "Thông lượng (req/s)": ("Thông lượng (req/s)", "mean"),
                "Tổng Request": ("Tổng Request", "mean"),
                "Đăng nhập OK": ("Đăng nhập OK", "mean"),
                "Nộp bài OK": ("Nộp bài OK", "mean"),
                "Tỷ lệ lỗi HTTP (%)": ("Tỷ lệ lỗi HTTP (%)", "mean"),
                "Check Pass (%)": ("Check Pass (%)", "mean"),
            }
        )
        .sort_values(by="_sort_key")
        .drop(columns=["_sort_key"])
    )

    # Làm tròn số liệu cho đẹp và đồng nhất
    round_1 = ["p(95) Tổng (ms)", "p(95) Hợp lệ (ms)", "Trung bình avg (ms)", "Trung vị med (ms)", "Check Pass (%)"]
    round_2 = ["Thông lượng (req/s)", "Tỷ lệ lỗi HTTP (%)"]
    round_0 = ["Tổng Request", "Đăng nhập OK", "Nộp bài OK"]

    df_avg[round_1] = df_avg[round_1].round(1)
    df_avg[round_2] = df_avg[round_2].round(2)
    df_avg[round_0] = df_avg[round_0].round(0).astype(int)

    # Làm tròn bảng chi tiết để lưu phụ lục Excel
    df_detail_clean = df_detail.drop(columns=["_sort_key"]).copy()
    df_detail_clean[round_1] = df_detail_clean[round_1].round(1)
    df_detail_clean[round_2] = df_detail_clean[round_2].round(2)

    # 1. In bảng trung bình theo Mốc ra Console
    print("\n=== BẢNG TRUNG BÌNH HIỆU NĂNG MOODLE THEO MỐC (k6) ===\n")
    print(df_avg.to_string(index=False))

    # 2. Xuất ra file Markdown (bảng trung bình theo mốc)
    md_path = os.path.join(current_dir, "tong_hop_hieu_nang.md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("# Bảng tổng hợp hiệu năng trung bình hệ thống Moodle qua các mốc tối ưu\n\n")
        f.write(df_avg.to_markdown(index=False))

    # 3. Xuất ra file Excel (.xlsx) gồm 2 sheet: Trung bình theo mốc & Chi tiết từng lần đo
    xlsx_path = os.path.join(current_dir, "tong_hop_hieu_nang.xlsx")
    with pd.ExcelWriter(xlsx_path) as writer:
        df_avg.to_excel(writer, index=False, sheet_name="TrungBinhTheoMoc")
        df_detail_clean.to_excel(writer, index=False, sheet_name="ChiTietTungLanDo")

    print(f"\nĐã xuất thành công:\n - Markdown: {md_path}\n - Excel:    {xlsx_path}")

if __name__ == "__main__":
    main()