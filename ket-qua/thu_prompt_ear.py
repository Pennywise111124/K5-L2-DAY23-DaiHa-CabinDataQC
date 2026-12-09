"""Thử quy tắc TODO-4 (ear_vs_nhan) trên 10 clip giả: 5 sai cố ý, 5 đúng. Không dùng ảnh/video."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from collections import defaultdict
import kiem_cabin as K

def diem_mat(x0, earL, earR):
    """Dựng 8 điểm mỗi mắt sao cho EAR = (d1 + d2) / (2 * 40) đúng bằng giá trị muốn."""
    pts = []
    for (k1, k2, a, b, c, d), x, e in (((14, 18, 15, 21, 17, 19), x0, earL), ((22, 26, 23, 29, 25, 27), x0 + 100, earR)):
        h = e * 40 / 2
        pts += [(k1, x, 300), (k2, x + 40, 300), (a, x + 13, 300 - h), (b, x + 13, 300 + h), (c, x + 27, 300 - h), (d, x + 27, 300 + h)]
    return pts

def clip(ten, n, earL, earR, eye):
    """earL/earR/eye: hàm frame -> giá trị."""
    fr, diem = [], {}
    for f in range(n):
        fr.append(dict(clip=ten, frame=str(f), eye=eye(f)))
        diem[(ten, f)] = [dict(point_id=str(p), x=str(x), y=str(y), outside="0")
                          for p, x, y in diem_mat(500, earL(f), earR(f))]
    return fr, diem

def nhay(base, lo, a, b):
    return lambda f: lo if a <= f <= b else base + (0.01 if f % 2 else -0.01)

CA = {
 # 5 ca SAI cố ý (mỗi ca phải ra đúng 1 cờ)
 "SAI1_nhan_open_mat_nham":   (nhay(0.30, 0.05, 20, 29), nhay(0.30, 0.05, 20, 29), lambda f: "open", (20, 29)),
 "SAI2_kinh_nham_that":       (nhay(0.21, 0.04, 20, 26), nhay(0.21, 0.04, 20, 26), lambda f: "open", (20, 26)),
 "SAI3_loa_kinh_mot_mat":     (nhay(0.22, 0.02, 30, 37), nhay(0.22, 0.22, -1, -1), lambda f: "open", (30, 37)),
 "SAI4_mat_phai_dung_5frame": (nhay(0.30, 0.30, -1, -1), nhay(0.30, 0.10, 10, 14), lambda f: "open", (10, 14)),
 "SAI5_doan_dai":             (nhay(0.25, 0.08, 40, 55), nhay(0.25, 0.08, 40, 55), lambda f: "open", (40, 55)),
 # 5 ca ĐÚNG (mỗi ca phải ra 0 cờ)
 "DUNG1_kinh_ear_0_2":        (nhay(0.205, 0.205, -1, -1), nhay(0.205, 0.205, -1, -1), lambda f: "open", None),
 "DUNG2_chop_mat_4_frame":    (nhay(0.30, 0.05, 20, 23), nhay(0.30, 0.05, 20, 23), lambda f: "open", None),
 "DUNG3_nhan_closed_dung":    (nhay(0.30, 0.05, 20, 39), nhay(0.30, 0.05, 20, 39), lambda f: "closed" if 20 <= f <= 39 else "open", None),
 "DUNG4_lim_dim_53pct":       (nhay(0.30, 0.16, 20, 29), nhay(0.30, 0.16, 20, 29), lambda f: "open", None),
 "DUNG5_nhan_half":           (nhay(0.30, 0.10, 20, 29), nhay(0.30, 0.10, 20, 29), lambda f: "half" if 20 <= f <= 29 else "open", None),
}
L = {"frames": defaultdict(list), "diem": defaultdict(list)}
for ten, (eL, eR, eye, _) in CA.items():
    fr, d = clip(ten, 60, eL, eR, eye); L["frames"][ten] = fr; L["diem"].update(d)
K.FLAGS.clear(); K.todo4_dms_ear(L)
co = defaultdict(list)
for x in K.FLAGS: co[x["doi_tuong"]].append(x["vi_tri"])
ok = 0
print(f"{'ca':28s} {'kỳ vọng':10s} {'script':12s} kết quả")
for ten, (*_, ky) in CA.items():
    kv = f"{ky[0]}-{ky[1]}" if ky else "0 cờ"; th = ";".join(co[ten]) or "0 cờ"
    dat = (th == kv) if ky else (not co[ten]); ok += dat
    print(f"{ten:28s} {kv:10s} {th:12s} {'ĐẠT' if dat else 'SAI'}")
print(f"{ok}/10 ca đạt; tổng cờ {len(K.FLAGS)}")
# đối chứng: ngưỡng chung 0,2 sẽ cờ nhầm ca DUNG1
from cabin_chuan import ear_mat
n = sum(1 for r in L["frames"]["DUNG1_kinh_ear_0_2"]
        if (ear_mat(K.diem_dung_duoc(L, r["clip"], int(r["frame"])), "mattrai") or 1) < 0.2)
print(f"Đối chứng ngưỡng chung 0,2 trên DUNG1: {n}/60 frame bị coi là nhắm")
