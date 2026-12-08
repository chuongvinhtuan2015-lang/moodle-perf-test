import os
import subprocess
import sys
import time

# ==========================================================
# CẤU HÌNH SỐ LẦN LẶP (Mỗi lần sẽ chạy đủ 0 -> 1 -> 2 -> 3 -> 4)
# ==========================================================
SO_LAN_CHAY = 5          # Sửa số lần chạy tại đây (vd: 1, 2, 3...)
THOI_GIAN_NGHI = 15      # Số giây nghỉ giữa mỗi mốc để hệ thống hạ nhiệt
MOC_LIST = ["0", "1", "2", "3", "4"]

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RUN_SCRIPT = os.path.join(BASE_DIR, "run_test.ps1")
PARSE_SCRIPT = os.path.join(BASE_DIR, "results", "parse_results.py")


def main():
    tong_luot = SO_LAN_CHAY * len(MOC_LIST)
    luot_hien_tai = 0
    bat_dau = time.time()

    print(f"=== BAT DAU CHAY BENCHMARK TU DONG ({SO_LAN_CHAY} VONG x 5 MOC = {tong_luot} LUOT) ===\n")

    for vong in range(1, SO_LAN_CHAY + 1):
        print(f"================ VONG {vong}/{SO_LAN_CHAY} ================")
        for moc in MOC_LIST:
            luot_hien_tai += 1
            print(f"\n>>> [{luot_hien_tai}/{tong_luot}] Dang chay Vong {vong} - Moc {moc}...")

            cmd = [
                "powershell",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                RUN_SCRIPT,
                "-Moc",
                moc,
            ]

            # subprocess.run se cho cho toi khi lenh PowerShell & k6 chay xong hoan toan moi di tiep
            result = subprocess.run(cmd, cwd=BASE_DIR)

            if result.returncode != 0:
                print(f"[CANH BAO] Moc {moc} (Vong {vong}) ket thuc voi ma loi {result.returncode}.")

            # Nghi giua cac moc (bo qua nghi o luot cuoi cung)
            if luot_hien_tai < tong_luot:
                print(f"--- Nghi {THOI_GIAN_NGHI} giay de he thong on dinh truoc moc tiep theo ---")
                time.sleep(THOI_GIAN_NGHI)

    # Tu dong tong hop ket qua trung binh sau khi chay xong tat ca
    if os.path.exists(PARSE_SCRIPT):
        print("\n=== DANG TONG HOP KET QUA TRUNG BINH THEO MOC ===")
        subprocess.run([sys.executable, PARSE_SCRIPT], cwd=BASE_DIR)

    tong_phut = round((time.time() - bat_dau) / 60, 1)
    print(f"\n=== HOAN TAT TOAN BO {SO_LAN_CHAY} VONG TEST TRONG {tong_phut} PHUT ===")


if __name__ == "__main__":
    main()