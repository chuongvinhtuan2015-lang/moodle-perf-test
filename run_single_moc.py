import os
import subprocess
import sys
import time

# ==========================================================
# CẤU HÌNH MẶC ĐỊNH (Có thể nhập trực tiếp khi chạy script)
# ==========================================================
MAC_DINH_MOC = "4"       # Mốc mặc định nếu nhấn Enter (0, 1, 2, 3, hoặc 4)
MAC_DINH_SO_LAN = 5      # Số lần lặp mặc định nếu nhấn Enter
THOI_GIAN_NGHI = 15      # Số giây nghỉ giữa mỗi lần chạy để hệ thống ổn định

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RUN_SCRIPT = os.path.join(BASE_DIR, "run_test.ps1")
PARSE_SCRIPT = os.path.join(BASE_DIR, "results", "parse_results.py")


def main():
    # 1. Nhập số mốc cần kiểm thử
    moc_input = input(f"Nhap so Moc can test (0-4) [Mac dinh: {MAC_DINH_MOC}]: ").strip()
    moc = moc_input if moc_input in {"0", "1", "2", "3", "4"} else MAC_DINH_MOC
    if moc_input and moc_input not in {"0", "1", "2", "3", "4"}:
        print(f"[LUU Y] Moc '{moc_input}' khong hop le, tu dong chuyen ve Moc {MAC_DINH_MOC}.")

    # 2. Nhập số lần chạy lặp lại cho mốc đó
    so_lan_input = input(f"Nhap so lan chay lap lai [Mac dinh: {MAC_DINH_SO_LAN}]: ").strip()
    try:
        so_lan = int(so_lan_input) if so_lan_input else MAC_DINH_SO_LAN
        if so_lan <= 0:
            raise ValueError
    except ValueError:
        print(f"[LUU Y] So lan khong hop le, tu dong dung {MAC_DINH_SO_LAN} lan.")
        so_lan = MAC_DINH_SO_LAN

    bat_dau = time.time()
    print(f"\n=== BAT DAU TEST RIENG MOC {moc} ({so_lan} LAN LIEN TIEP) ===\n")

    for lan in range(1, so_lan + 1):
        print(f">>> [Lan {lan}/{so_lan}] Dang chay Moc {moc}...")

        cmd = [
            "powershell",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            RUN_SCRIPT,
            "-Moc",
            moc,
        ]

        # Chờ chạy xong hoàn toàn lượt hiện tại mới sang lượt kế tiếp
        result = subprocess.run(cmd, cwd=BASE_DIR)

        if result.returncode != 0:
            print(f"[CANH BAO] Moc {moc} (Lan {lan}) ket thuc voi ma loi {result.returncode}.")

        # Nghỉ giữa các lần đo (bỏ qua ở lần cuối cùng)
        if lan < so_lan:
            print(f"--- Nghi {THOI_GIAN_NGHI} giay de he thong on dinh truoc lan do tiep theo ---\n")
            time.sleep(THOI_GIAN_NGHI)

    # Tự động cập nhật lại bảng tổng hợp trung bình sau khi chạy xong
    if os.path.exists(PARSE_SCRIPT):
        print("\n=== DANG CAP NHAT BANG TONG HOP TRUNG BINH ===")
        subprocess.run([sys.executable, PARSE_SCRIPT], cwd=BASE_DIR)

    tong_phut = round((time.time() - bat_dau) / 60, 1)
    print(f"\n=== HOAN TAT {so_lan} LAN TEST MOC {moc} TRONG {tong_phut} PHUT ===")


if __name__ == "__main__":
    main()