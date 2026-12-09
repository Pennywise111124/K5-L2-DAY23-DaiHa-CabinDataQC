"""kiem_cabin.py — script QC lô cabin, Day 23 · GĐ2 (bản học viên).

Chạy:   python src/kiem_cabin.py lo/CAB-B01 --out report.csv
Chấm thử trên lô luyện:  python src/kiem_cabin.py luyen/CAB-L01 --out r.csv
                         python src/cham_report.py r.csv luyen/dap_an_CAB-L01.csv

Mỗi dòng report là MỘT CÂU HỎI cho người kiểm, chưa phải kết luận (Day 21).
Cột report: phan, doi_tuong, vi_tri, quy_tac, muc, bai, chi_tiet
  phan      : hoso | dms | oms
  doi_tuong : hoso -> tên file / consent_id / person_id / "ma_tran"
              dms  -> mã clip        oms -> image_id
  vi_tri    : dms  -> "start-end" (frame, tính cả hai đầu), để trống nếu cấp clip
              oms  -> "ann=<id>[;<id>...]"
              hoso -> tên cột liên quan: file | ghi_chu | consent_id | split; ô ma trận: "<phu_kien>|<light>"
  muc       : cao | tb | thap

Đã có sẵn (lấy từ script trong video Day 21, 22, 23):
  hoso_danh_tinh_co_ban, hoso_thieu_phieu_co_ban, dms_bang_su_kien, oms_bai1_co_ban
Phần TODO-1 … TODO-7 là phần bắt buộc của Lab. Phần TUỲ CHỌN (+) có điểm cộng.
Được nhờ trợ lý AI viết code, nhưng: quy tắc lấy từ guideline, không để AI đoán;
chạy thử trên dòng sai cố ý và dòng đúng trước khi tin; không dán ảnh mặt vào AI.
"""
import argparse, csv, json, math, os, re, statistics
from collections import Counter, defaultdict

from cabin_chuan import (GIA_TRI, SU_KIEN, SO_FRAME_TOI_THIEU, SKELETON, SKELETON_CUA_DIEM, EAR_DIEM, GHE,
                         THUOC_TINH_PERSON, CAP_POSE, MOC_DAU, NGUONG_POSE_VISIBLE,
                         doc_csv, ear_mat, mar, runs, doc_coco)

FLAGS = []
def flag(phan, doi_tuong, vi_tri, quy_tac, muc, bai, chi_tiet):
    FLAGS.append(dict(phan=phan, doi_tuong=str(doi_tuong), vi_tri=vi_tri, quy_tac=quy_tac,
                      muc=muc, bai=bai, chi_tiet=chi_tiet))

def gop_frame(frames, gap=1):
    """[3,4,5,9,10] -> [[3,5],[9,10]]: gộp frame liền nhau để báo theo đoạn."""
    out = []
    for f in sorted(set(frames)):
        if out and f - out[-1][1] <= gap: out[-1][1] = f
        else: out.append([f, f])
    return out

# =====================================================================
# Nạp lô — đã viết sẵn, không cần sửa
# =====================================================================
def nap_lo(lo):
    L = {}
    hd, dd, od = (os.path.join(lo, x) for x in ("hoso", "dms", "oms"))
    L["manifest"] = doc_csv(os.path.join(hd, "manifest.csv"))
    L["nguoi"] = {r["person_id"]: r for r in doc_csv(os.path.join(hd, "nguoi_tham_gia.csv"))}
    L["phieu"] = {r["consent_id"]: r for r in doc_csv(os.path.join(hd, "phieu_dong_y.csv"))}
    L["chia_tap"] = {r["file"]: r["split"] for r in doc_csv(os.path.join(hd, "chia_tap.csv"))}
    L["kich_ban"] = {r["scenario"]: r for r in doc_csv(os.path.join(hd, "kich_ban.csv"))}
    L["muc_tieu"] = json.load(open(os.path.join(hd, "muc_tieu.json"), encoding="utf-8"))
    # DMS
    L["frames"] = defaultdict(list)                    # clip -> list dòng frames.csv (đã sắp theo frame)
    for r in doc_csv(os.path.join(dd, "frames.csv")):
        L["frames"][r["clip"]].append(r)
    for c in L["frames"]:
        L["frames"][c].sort(key=lambda r: int(r["frame"]))
    L["events"] = defaultdict(list)                    # clip -> list dòng events.csv
    for r in doc_csv(os.path.join(dd, "events.csv")):
        L["events"][r["clip"]].append(r)
    L["diem"] = defaultdict(list)                      # (clip, frame) -> list dòng face_points.csv
    with open(os.path.join(dd, "face_points.csv"), newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            L["diem"][(r["clip"], int(r["frame"]))].append(r)
    # OMS
    L["coco"], L["ten_lop"] = doc_coco(os.path.join(od, "instances_default.json"))
    L["anh"] = defaultdict(list)                       # image_id -> list annotation
    for a in L["coco"]["annotations"]:
        L["anh"][a["image_id"]].append(a)
    L["pose"] = defaultdict(dict)                      # person_ann_id -> {point: dòng pose_points.csv}
    for r in doc_csv(os.path.join(od, "pose_points.csv")):
        L["pose"][int(r["person_ann_id"])][int(r["point"])] = r
    L["vung_ghe"] = json.load(open(os.path.join(od, "so_do_ghe.json"), encoding="utf-8"))["vung"]
    return L

def diem_dung_duoc(L, clip, frame):
    """dict point_id -> (x, y) cho các điểm có toạ độ và không Outside."""
    return {int(p["point_id"]): (float(p["x"]), float(p["y"]))
            for p in L["diem"][(clip, frame)] if p["x"] != "" and p["outside"] == "0"}

# =====================================================================
# ĐÃ CÓ SẴN — bản cơ bản theo video
# =====================================================================
def hoso_danh_tinh_co_ban(L):
    """Video Day 23 · chặng 2: check_danh_tinh.py. Chỉ bắt dạng Ho_Ten và chữ GPS."""
    bt = re.compile(r"[A-Z][a-z]+_[A-Z][a-z]+|(GPS|gps)\s*-?\d{1,3}\.\d+")
    for r in L["manifest"]:
        if bt.search(r["file"] + " " + r["ghi_chu"]):
            flag("hoso", r["file"], "file+ghi_chu", "danh_tinh", "cao", "Ô 2", "DANH TINH")

def hoso_thieu_phieu_co_ban(L):
    """Video: ai chưa có mã phiếu thì in THIEU PHIEU. (Bản này còn ngây thơ — xem TODO-1.)"""
    for r in L["manifest"]:
        if not r["consent_id"]:
            flag("hoso", r["file"], "consent_id", "thieu_phieu", "cao", "Ô 2", "THIEU PHIEU")

def dms_bang_su_kien(L):
    """Video Day 21 · chặng 5: check_events.py (đã sửa: nhắm mắt <= 15 frame là quá ngắn)."""
    for clip, evs in L["events"].items():
        for e in evs:
            s, t, ten = int(e["start"]), int(e["end"]), e["event"]
            if t < s:
                flag("dms", clip, f"{t}-{s}", "end_nho_hon_start", "cao", "DMS", f"dòng {e['row']}: end < start")
                continue
            if t - s + 1 < SO_FRAME_TOI_THIEU.get(ten, 1):
                flag("dms", clip, f"{s}-{t}", "su_kien_qua_ngan", "cao", "DMS", f"dòng {e['row']}: {ten} {t-s+1} frame")

def oms_bai1_co_ban(L):
    """Video Day 22 (kiem_oms.py) + Day 23 (check_oms.py đã sửa: chỉ đếm person, trừ 1 người lớn + 1 trẻ)."""
    ten = L["ten_lop"]
    for img, anns in L["anh"].items():
        ghe = defaultdict(list)
        for a in anns:
            if ten[a["category_id"]] != "person":
                continue
            at = a.get("attributes", {})
            thieu = [k for k in ("seat", "age", "belt") if not at.get(k)]
            if thieu:
                flag("oms", img, f"ann={a['id']}", "thieu_thuoc_tinh", "cao", "Bài 1", "THIEU " + ",".join(thieu))
            if at.get("age") == "child" and at.get("seat") == "S1":
                flag("oms", img, f"ann={a['id']}", "tre_ghe_lai", "cao", "Bài 1", "TRE O GHE LAI")
            if at.get("seat"):
                ghe[at["seat"]].append(a)
        for s, ps in ghe.items():
            tuoi = [p.get("attributes", {}).get("age") or "chua_gan" for p in ps]
            if len(ps) > 1 and not (len(ps) == 2 and {"adult", "child"} == set(tuoi)):
                flag("oms", img, "ann=" + ";".join(str(p["id"]) for p in ps), "trung_ghe", "cao", "Bài 1", f"ghế {s}: {tuoi}")

# =====================================================================
# TODO — BẮT BUỘC
# =====================================================================
O_TICK = ("muc_dich", "du_lieu", "thoi_han", "rut_lai", "lien_he", "don_vi")

def todo1_hoso_phieu(L):
    """TODO-1 (Ô 2). Chỉ clip source=real cần phiếu; phiếu phải tồn tại, đúng người, còn hiệu lực,
    đủ 6 ô tick và do chính người tham gia tick. Báo theo từng file, vi_tri = cột consent_id."""
    for r in L["manifest"]:
        if r["source"] != "real":
            continue
        f, cid = r["file"], r["consent_id"].strip()
        if not cid:
            flag("hoso", f, "consent_id", "thieu_phieu", "cao", "Ô 2", f"clip thật {r['person_id']} không có consent_id")
            continue
        p = L["phieu"].get(cid)
        if p is None:
            flag("hoso", f, "consent_id", "phieu_khong_ton_tai", "cao", "Ô 2", f"{cid} không có trong phieu_dong_y.csv")
            continue
        if p["person_id"] != r["person_id"]:
            flag("hoso", f, "consent_id", "phieu_sai_nguoi", "cao", "Ô 2",
                 f"phiếu {cid} của {p['person_id']}, clip của {r['person_id']}")
        ly_do = []
        if p["trang_thai"] == "da_rut":
            ly_do.append(f"đã rút {p['ngay_rut']}".strip())
        thieu = [k for k in O_TICK if p.get(k, "").strip() != "1"]
        if thieu:
            ly_do.append("thiếu tick " + ",".join(thieu))
        if p["nguoi_tick"] != "nguoi_tham_gia":
            ly_do.append(f"nguoi_tick={p['nguoi_tick']}")
        if ly_do:
            flag("hoso", f, "consent_id", "phieu_khong_hop_le", "cao", "Ô 2", f"phiếu {cid}: " + "; ".join(ly_do))

def todo2_hoso_chia_tap_ma_tran(L):
    """TODO-2 (Ô 1, Ô 3). Synthetic không ở test; một người không ở cả train và test; ô ma trận đủ mục tiêu."""
    man = {r["file"]: r for r in L["manifest"]}
    tap_nguoi = defaultdict(lambda: defaultdict(list))
    for f, split in L["chia_tap"].items():
        r = man.get(f)
        if r is None:
            continue
        if r["source"] == "synth" and split == "test":
            flag("hoso", f, "split", "synth_trong_test", "cao", "Ô 3", "dữ liệu synthetic nằm trong tập test")
        if r["source"] == "real" and r["person_id"]:
            tap_nguoi[r["person_id"]][split].append(f)
    for pid, tap in sorted(tap_nguoi.items()):
        if "train" in tap and "test" in tap:
            flag("hoso", pid, "split", "ro_ri_nguoi", "cao", "Ô 3",
                 f"{pid}: train {len(tap['train'])} clip, test {len(tap['test'])} clip ({';'.join(tap['test'])})")
    mt = L["muc_tieu"]
    dem = Counter()
    for r in L["manifest"]:
        if r["source"] != "real":
            continue
        pk = L["nguoi"].get(r["person_id"], {}).get("phu_kien", "")
        dem[(pk, r["light"])] += 1
    for pk in mt["hang"]:
        for lt in mt["cot"]:
            n = dem[(pk, lt)]
            if n < mt["muc_tieu_moi_o"]:
                flag("hoso", "ma_tran", f"{pk}|{lt}", "o_thieu", "tb", "Ô 1",
                     f"{n} clip thật < mục tiêu {mt['muc_tieu_moi_o']}")

NHAN_SU_KIEN = {"eyes_closed": ("eye", "closed"), "yawn": ("mouth", "yawn"), "phone": ("gaze", "phone")}

def _khoang_su_kien(e):
    s, t = int(e["start"]), int(e["end"])
    return min(s, t), max(s, t)

def todo3_dms_su_kien_vs_frame(L):
    """TODO-3 (DMS). Đối chiếu hai chiều events.csv <-> nhãn frame; giá trị ngoài GIA_TRI; sự kiện chồng nhau."""
    for clip, fr in L["frames"].items():
        so = [int(r["frame"]) for r in fr]
        theo_frame = {int(r["frame"]): r for r in fr}
        evs = L["events"].get(clip, [])
        # a) sự kiện -> frame
        for e in evs:
            s, t = int(e["start"]), int(e["end"])
            if t < s or e["event"] not in NHAN_SU_KIEN or t - s + 1 < SO_FRAME_TOI_THIEU[e["event"]]:
                continue  # đảo hoặc quá ngắn đã có checker cơ bản báo
            cot, gt = NHAN_SU_KIEN[e["event"]]
            ds = [theo_frame[f] for f in range(s, t + 1) if f in theo_frame]
            if not ds:
                continue
            if e["event"] == "eyes_closed":
                mo = [int(r["frame"]) for r in ds if r["eye"] == "open"]
                if mo:
                    flag("dms", clip, f"{s}-{t}", "su_kien_vs_frame", "cao", "DMS",
                         f"dòng {e['row']}: eyes_closed nhưng {len(mo)} frame eye=open")
            else:
                dung = sum(r[cot] == gt for r in ds)
                if dung * 2 < len(ds):
                    flag("dms", clip, f"{s}-{t}", "su_kien_vs_frame", "cao", "DMS",
                         f"dòng {e['row']}: {e['event']} chỉ {dung}/{len(ds)} frame {cot}={gt}")
        # b) frame -> sự kiện
        for ten, (cot, gt) in NHAN_SU_KIEN.items():
            for a, b in runs([r[cot] == gt for r in fr]):
                s, t = so[a], so[b]
                if t - s + 1 < SO_FRAME_TOI_THIEU[ten]:
                    continue
                phu = 0
                for e in evs:
                    if e["event"] != ten:
                        continue
                    es, et = _khoang_su_kien(e)
                    phu = max(phu, min(t, et) - max(s, es) + 1)
                if phu * 2 < t - s + 1:
                    flag("dms", clip, f"{s}-{t}", "frame_thieu_su_kien", "cao", "DMS",
                         f"{cot}={gt} liên tục {t-s+1} frame nhưng không có sự kiện {ten}")
        # c) giá trị ngoài tập
        for cot, hop_le in GIA_TRI.items():
            sai = [int(r["frame"]) for r in fr if r[cot] not in hop_le]
            for s, t in gop_frame(sai):
                gt = sorted({theo_frame[f][cot] or "(trống)" for f in range(s, t + 1) if f in theo_frame})
                flag("dms", clip, f"{s}-{t}", "gia_tri_khong_hop_le", "tb", "DMS", f"{cot} = {','.join(gt)}")
        # d) chồng lấn cùng loại
        hop = [e for e in evs if int(e["end"]) >= int(e["start"])]
        for i in range(len(hop)):
            for j in range(i + 1, len(hop)):
                e1, e2 = hop[i], hop[j]
                if e1["event"] != e2["event"]:
                    continue
                s1, t1 = int(e1["start"]), int(e1["end"]); s2, t2 = int(e2["start"]), int(e2["end"])
                if s1 <= t2 and s2 <= t1:
                    flag("dms", clip, f"{min(s1, s2)}-{max(t1, t2)}", "chong_lan", "tb", "DMS",
                         f"dòng {e1['row']} ({s1}-{t1}) và {e2['row']} ({s2}-{t2}) cùng {e1['event']}")

def todo4_dms_ear(L):
    """TODO-4 (DMS × Bài 3). Ngưỡng EAR theo từng clip: 45% trung vị EAR lúc eye=open, mỗi mắt riêng."""
    for clip, fr in L["frames"].items():
        so = [int(r["frame"]) for r in fr]
        ear = {"mattrai": [], "matphai": []}
        for r in fr:
            d = diem_dung_duoc(L, clip, int(r["frame"]))
            for m in ear:
                ear[m].append(ear_mat(d, m))
        doan = []
        for m, ds in ear.items():
            mo = [v for v, r in zip(ds, fr) if r["eye"] == "open" and v is not None]
            if not mo:
                continue
            nguong = 0.45 * statistics.median(mo)
            thap = [r["eye"] == "open" and v is not None and v < nguong for v, r in zip(ds, fr)]
            for a, b in runs(thap):
                if b - a + 1 >= 5:
                    doan.append((so[a], so[b], m, min(ds[a:b + 1]), nguong))
        doan.sort()
        gop = []
        for s, t, m, v, ng in doan:
            if gop and s <= gop[-1][1] + 1:
                g = gop[-1]; g[1] = max(g[1], t); g[2].add(m); g[3] = min(g[3], v)
            else:
                gop.append([s, t, {m}, v, ng])
        for s, t, ms, v, ng in gop:
            flag("dms", clip, f"{s}-{t}", "ear_vs_nhan", "tb", "DMS × Bài 3",
                 f"eye=open nhưng EAR {','.join(sorted(ms))} xuống {v:.3f} < ngưỡng {ng:.3f} (45% trung vị EAR mở của clip)")

def todo5_bai3_cau_truc(L):
    """TODO-5 (Bài 3). Trùng Point ID, thiếu skeleton, Occluded+Outside, đảo trái/phải theo ảnh."""
    gap = defaultdict(lambda: defaultdict(set))       # clip -> quy_tac -> {frame}
    chi = defaultdict(lambda: defaultdict(set))       # clip -> quy_tac -> {chi tiết}
    for (clip, frame), ds in L["diem"].items():
        nhom = defaultdict(list)
        for p in ds:
            nhom[p["group"]].append(p)
        for g, ps in nhom.items():
            c = Counter(int(p["point_id"]) for p in ps)
            lap = [pid for pid, n in c.items() if n > 1]
            if lap:
                gap[clip]["trung_point_id"].add(frame); chi[clip]["trung_point_id"].update(map(str, lap))
            for sk, ids in SKELETON.items():
                if not any(i in c for i in ids):
                    gap[clip]["thieu_skeleton"].add(frame); chi[clip]["thieu_skeleton"].add(sk)
            for p in ps:
                if p["occluded"] == "1" and p["outside"] == "1":
                    gap[clip]["occ_va_out"].add(frame); chi[clip]["occ_va_out"].add(p["point_id"])
            xy = defaultdict(list)
            for p in ps:
                if p["x"] != "" and p["outside"] == "0":
                    xy[SKELETON_CUA_DIEM.get(int(p["point_id"]))].append(float(p["x"]))
            for trai, phai in (("mattrai", "matphai"), ("longmaytrai", "longmayphai")):
                if xy[trai] and xy[phai] and statistics.mean(xy[trai]) >= statistics.mean(xy[phai]):
                    gap[clip]["dao_trai_phai"].add(frame); chi[clip]["dao_trai_phai"].add(f"{trai}/{phai}")
    ten_rule = {"trung_point_id": "Point ID lặp", "thieu_skeleton": "thiếu hẳn skeleton",
                "occ_va_out": "điểm vừa Occluded vừa Outside", "dao_trai_phai": "đảo trái/phải theo ảnh"}
    for clip in sorted(gap):
        for qt in sorted(gap[clip]):
            ct = ",".join(sorted(chi[clip][qt]))
            for s, t in gop_frame(gap[clip][qt]):
                flag("dms", clip, f"{s}-{t}", qt, "tb", "Bài 3", f"{ten_rule[qt]}: {ct}")

def _mat_na(seg, w, h):
    from PIL import Image, ImageDraw
    import numpy as np
    im = Image.new("1", (w, h), 0)
    dr = ImageDraw.Draw(im)
    for poly in seg:
        if len(poly) >= 6:
            dr.polygon([(poly[i], poly[i + 1]) for i in range(0, len(poly) - 1, 2)], fill=1)
    return np.array(im, dtype=bool)

def todo6_bai2_mat_na(L):
    """TODO-6 (Bài 2). Dây thắt mà thiếu mặt nạ dây chéo; mặt nạ phủ cổ tay Visible; hai mặt nạ trùng > 30%."""
    ten = L["ten_lop"]
    kich = {im["id"]: (im["width"], im["height"]) for im in L["coco"]["images"]}
    for img, anns in sorted(L["anh"].items()):
        w, h = kich[img]
        persons = [a for a in anns if ten[a["category_id"]] == "person"]
        belts = [a for a in anns if ten[a["category_id"]] == "seatbelt"]
        cheo = defaultdict(list)
        for b in belts:
            if b.get("attributes", {}).get("part") == "diagonal":
                cheo[b.get("attributes", {}).get("seat")].append(b)
        for p in persons:
            at = p.get("attributes", {})
            px, py, pw, ph = p["bbox"]
            trong_box = [b for ds in cheo.values() for b in ds
                         if _trong(b["bbox"][0] + b["bbox"][2] / 2, b["bbox"][1] + b["bbox"][3] / 2, (px, py, px + pw, py + ph))]
            pose = L["pose"].get(p["id"], {})
            vai_khuat = pose and not (_visible(pose.get(6)) or _visible(pose.get(7)))
            # ngực bị che: không có pixel dây nhìn thấy để tô -> lỗi nằm ở belt (belt_khong_can_cu), không ở mặt nạ
            if at.get("belt") == "fastened" and not cheo.get(at.get("seat")) and not trong_box and not vai_khuat:
                flag("oms", img, f"ann={p['id']}", "thieu_mat_na", "cao", "Bài 2",
                     f"{at.get('seat')} belt=fastened nhưng không có mặt nạ diagonal")
        mn = {b["id"]: _mat_na(b.get("segmentation") or [], w, h) for b in belts}
        for p in persons:
            pose = L["pose"].get(p["id"], {})
            for b in [x for ds in cheo.values() for x in ds]:
                m = mn[b["id"]]
                for pt in (10, 11):
                    r = pose.get(pt)
                    if not r or r["x"] == "" or r["outside"] != "0" or r["occluded"] != "0":
                        continue
                    x, y = int(float(r["x"])), int(float(r["y"]))
                    if 0 <= x < w and 0 <= y < h and m[y, x]:
                        flag("oms", img, f"ann={p['id']};{b['id']}", "mat_na_phu_tay", "cao", "Bài 2",
                             f"cổ tay {pt} Visible nằm trong mặt nạ dây chéo {b['attributes'].get('seat')}")
                        break
        for i in range(len(belts)):
            for j in range(i + 1, len(belts)):
                a, b = mn[belts[i]["id"]], mn[belts[j]["id"]]
                nho = min(a.sum(), b.sum())
                if nho and (a & b).sum() > 0.3 * nho:
                    flag("oms", img, f"ann={belts[i]['id']};{belts[j]['id']}", "mat_na_trung", "cao", "Bài 2",
                         f"hai mặt nạ trùng {(a & b).sum() / nho:.0%} diện tích mặt nạ nhỏ")

def _visible(r):
    return r is not None and r["x"] != "" and r["occluded"] == "0" and r["outside"] == "0"

def todo7_bai4_pose(L):
    """TODO-7 (Bài 4). Thiếu pose, Occluded+Outside, thiếu UNCERTAIN_SCOPE, đảo L/R vai và hông (không xét cổ tay)."""
    ten = L["ten_lop"]
    for img, anns in sorted(L["anh"].items()):
        for p in anns:
            if ten[p["category_id"]] != "person":
                continue
            pose = L["pose"].get(p["id"])
            vt = f"ann={p['id']}"
            if not pose:
                flag("oms", img, vt, "thieu_pose", "cao", "Bài 4", "person không có điểm pose nào")
                continue
            oo = [k for k, r in sorted(pose.items()) if r["occluded"] == "1" and r["outside"] == "1"]
            if oo:
                flag("oms", img, vt, "pose_occ_out", "tb", "Bài 4", f"điểm {oo} vừa occluded vừa outside")
            vis = [k for k, r in pose.items() if _visible(r)]
            scope = {r["scope"] for r in pose.values() if r["scope"]}
            if len(vis) < NGUONG_POSE_VISIBLE and any(k in MOC_DAU for k in vis) and "UNCERTAIN_SCOPE" not in scope:
                flag("oms", img, vt, "pose_thieu_scope", "tb", "Bài 4",
                     f"chỉ {len(vis)}/17 điểm Visible mà scope không phải UNCERTAIN_SCOPE")
            dao = []
            for r_, l_ in ((6, 7), (12, 13)):
                a, b = pose.get(r_), pose.get(l_)
                if a and b and a["x"] != "" and b["x"] != "" and a["outside"] == "0" and b["outside"] == "0":
                    if float(b["x"]) >= float(a["x"]):
                        dao.append(f"x({l_})={float(b['x']):.0f} >= x({r_})={float(a['x']):.0f}")
            if dao:
                flag("oms", img, vt, "pose_dao_lr", "cao", "Bài 4", "đảo L/R theo ảnh: " + "; ".join(dao))

# =====================================================================
# TUỲ CHỌN (+)
# =====================================================================
HO_PHO_BIEN = "nguyen|tran|le|pham|hoang|huynh|phan|vu|vo|dang|bui|do|ho|ngo|duong|ly|dinh|mai|truong|lam"
TEN_THUONG = re.compile(rf"(?<![a-z])({HO_PHO_BIEN})[._][a-z]+([._][a-z]+)?(?=[._\s]|$)")
TOA_DO = re.compile(r"-?\d{1,3}\.\d{3,}\s*,\s*-?\d{1,3}\.\d{3,}")
BIEN_SO = re.compile(r"\b\d{2}[A-Z]{1,2}\d?-\d{3}\.?\d{2}\b")

def tuychon_danh_tinh_nang_cao(L):
    """(+) Tên chữ thường kiểu tran.thi.binh_..., toạ độ không có chữ GPS, biển số 30A-512.34.
    'GPS tắt' không có toạ độ nên không cờ."""
    da_co = {x["doi_tuong"] for x in FLAGS if x["phan"] == "hoso" and x["quy_tac"].startswith("danh_tinh")}
    for r in L["manifest"]:
        f, gc = r["file"], r["ghi_chu"]
        if f in da_co:
            continue
        if TEN_THUONG.search(f.lower() if f.islower() else f) or TEN_THUONG.search(gc):
            flag("hoso", f, "file+ghi_chu", "danh_tinh_ten_nang_cao", "cao", "Ô 2", "tên người dạng chữ thường")
        if TOA_DO.search(gc):
            flag("hoso", f, "ghi_chu", "danh_tinh_gps_nang_cao", "cao", "Ô 2", f"toạ độ trong ghi chú: {gc}")
        if BIEN_SO.search(f + " " + gc):
            flag("hoso", f, "ghi_chu", "danh_tinh_bien_so", "cao", "Ô 2", f"biển số xe: {BIEN_SO.search(f + ' ' + gc).group()}")

def tuychon_dms_mar_kich_ban(L):
    """(+) MAR cao >= 10 frame mà mouth khác yawn; số sự kiện khác kich_ban.csv (cờ cấp clip)."""
    for clip, fr in L["frames"].items():
        so = [int(r["frame"]) for r in fr]
        ms = [mar(diem_dung_duoc(L, clip, int(r["frame"]))) for r in fr]
        dong = [v for v, r in zip(ms, fr) if r["mouth"] == "closed" and v is not None]
        ngap = [v for v, r in zip(ms, fr) if r["mouth"] == "yawn" and v is not None]
        if not dong:
            continue
        nguong = max(0.5, 3 * statistics.median(dong)) if not ngap else max(0.5, 0.6 * statistics.median(ngap))
        cao = [v is not None and v > nguong and r["mouth"] not in ("yawn", "occluded") for v, r in zip(ms, fr)]
        for a, b in runs(cao):
            if b - a + 1 >= 10:
                flag("dms", clip, f"{so[a]}-{so[b]}", "mar_vs_nhan", "tb", "DMS × Bài 3",
                     f"MAR > {nguong:.2f} trong {b-a+1} frame nhưng mouth={fr[a]['mouth']}")
    man = {r["file"].rsplit(".", 1)[0]: r for r in L["manifest"]}
    for clip in sorted(L["frames"]):
        sc = man.get(clip, {}).get("scenario")
        kb = L["kich_ban"].get(sc)
        if not kb:
            continue
        ky_vong = Counter()
        for muc in kb["su_kien_ky_vong"].split(";"):
            if "=" in muc:
                k, v = muc.split("="); ky_vong[k.strip()] = int(v)
        thuc = Counter(e["event"] for e in L["events"].get(clip, [])
                       if abs(int(e["end"]) - int(e["start"])) + 1 >= SO_FRAME_TOI_THIEU.get(e["event"], 1))
        if any(ky_vong[k] != thuc[k] for k in SU_KIEN):
            flag("dms", clip, "", "lech_kich_ban", "thap", "DMS",
                 f"{sc} kỳ vọng {dict(ky_vong) or '-'}, đã gán {dict(thuc) or '-'}")

def _trong(x, y, box):
    return box[0] <= x <= box[2] and box[1] <= y <= box[3]

def tuychon_oms_nang_cao(L):
    """(+) Seat theo hông; belt=fastened mà hai vai không Visible; trẻ nằm trong ghế trẻ em khác seat;
    ghế trẻ em không có trẻ (mức thấp)."""
    ten = L["ten_lop"]
    for img, anns in sorted(L["anh"].items()):
        persons = [a for a in anns if ten[a["category_id"]] == "person"]
        gtre = [a for a in anns if ten[a["category_id"]] == "child_seat"]
        for p in persons:
            at = p.get("attributes", {}); pose = L["pose"].get(p["id"], {})
            h12, h13 = pose.get(12), pose.get(13)
            if h12 and h13 and h12["x"] != "" and h13["x"] != "" and "0" == h12["outside"] == h13["outside"]:
                x = (float(h12["x"]) + float(h13["x"])) / 2; y = (float(h12["y"]) + float(h13["y"])) / 2
                ghe = [s for s, b in L["vung_ghe"].items() if _trong(x, y, b)]
                if ghe and at.get("seat") and at["seat"] not in ghe:
                    flag("oms", img, f"ann={p['id']}", "seat_theo_hong", "tb", "Bài 1 × Bài 4",
                         f"seat={at['seat']} nhưng trung điểm hông ở {ghe[0]}")
            if at.get("belt") == "fastened" and pose and not (_visible(pose.get(6)) or _visible(pose.get(7))):
                flag("oms", img, f"ann={p['id']}", "belt_khong_can_cu", "tb", "Bài 1",
                     "belt=fastened nhưng hai vai không Visible (cân nhắc unknown)")
        for c in gtre:
            x, y, w, h = c["bbox"]; cs = c.get("attributes", {}).get("seat")
            tre = [p for p in persons if p.get("attributes", {}).get("age") == "child"]
            trong = [p for p in tre if _trong(p["bbox"][0] + p["bbox"][2] / 2, p["bbox"][1] + p["bbox"][3] / 2,
                                               (x, y, x + w, y + h))]
            for p in trong:
                if cs and p.get("attributes", {}).get("seat") != cs:
                    flag("oms", img, f"ann={p['id']};{c['id']}", "ghe_tre_lech", "tb", "Bài 1",
                         f"trẻ nằm trong ghế trẻ em {cs} nhưng seat={p['attributes'].get('seat')}")
            if not trong and not any(p.get("attributes", {}).get("seat") == cs for p in tre):
                flag("oms", img, f"ann={c['id']}", "ghe_tre_khong_tre", "thap", "Bài 1",
                     f"ghế trẻ em {cs} không có trẻ: ghế trống hay thiếu nhãn trẻ? mở ảnh")

def _dao_lr(ds):
    xy = defaultdict(list)
    for p in ds:
        if p["x"] != "" and p["outside"] == "0":
            xy[SKELETON_CUA_DIEM.get(int(p["point_id"]))].append(float(p["x"]))
    return any(xy[a] and xy[b] and statistics.mean(xy[a]) >= statistics.mean(xy[b])
               for a, b in (("mattrai", "matphai"), ("longmaytrai", "longmayphai")))

def tuychon_bai3_vi_tri(L):
    """(+) Điểm ngoài hộp mặt; skeleton nhảy > 10% bề rộng mặt; thứ tự dọc mắt < mũi < miệng (mức thấp)."""
    for clip, fr in L["frames"].items():
        ngoai, nhay, doc = set(), set(), set()
        dao = {f for (c, f), ds in L["diem"].items() if c == clip and _dao_lr(ds)}
        truoc = None
        for r in fr:
            f = int(r["frame"])
            x1, y1, x2, y2 = (float(r[k]) for k in ("face_x1", "face_y1", "face_x2", "face_y2"))
            d = diem_dung_duoc(L, clip, f)
            if any(not (x1 <= x <= x2 and y1 <= y <= y2) for x, y in d.values()):
                ngoai.add(f)
            tam = {}
            for sk, ids in SKELETON.items():
                ps = [d[i] for i in ids if i in d]
                if ps:
                    tam[sk] = (statistics.mean(p[0] for p in ps), statistics.mean(p[1] for p in ps))
            if truoc and f not in ngoai and f - 1 not in ngoai and f not in dao and f - 1 not in dao:
                bw = x2 - x1
                if any(math.hypot(tam[s][0] - truoc[s][0], tam[s][1] - truoc[s][1]) > 0.1 * bw
                       for s in tam if s in truoc):
                    nhay.add(f)
            truoc = tam
            if all(s in tam for s in ("mattrai", "matphai", "songmui", "moingoai")):
                ym = (tam["mattrai"][1] + tam["matphai"][1]) / 2
                if not (ym < tam["songmui"][1] < tam["moingoai"][1]):
                    doc.add(f)
        for tap, qt, muc, ct in ((ngoai, "diem_ngoai_hop", "tb", "điểm nằm ngoài hộp mặt"),
                                 (nhay, "nhay_diem", "tb", "skeleton nhảy > 10% bề rộng mặt"),
                                 (doc, "thu_tu_doc", "thap", "thứ tự dọc mắt<mũi<miệng không giữ (mặt ngửa có thể hợp lệ)")):
            for s, t in gop_frame(tap):
                flag("dms", clip, f"{s}-{t}", qt, muc, "Bài 3", ct)

# =====================================================================
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("lo"); ap.add_argument("--out", default="report.csv")
    a = ap.parse_args()
    L = nap_lo(a.lo)
    for fn in (hoso_danh_tinh_co_ban, dms_bang_su_kien, oms_bai1_co_ban,
               todo1_hoso_phieu, todo2_hoso_chia_tap_ma_tran, todo3_dms_su_kien_vs_frame, todo4_dms_ear,
               todo5_bai3_cau_truc, todo6_bai2_mat_na, todo7_bai4_pose,
               tuychon_danh_tinh_nang_cao, tuychon_dms_mar_kich_ban, tuychon_oms_nang_cao, tuychon_bai3_vi_tri):
        fn(L)
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["phan", "doi_tuong", "vi_tri", "quy_tac", "muc", "bai", "chi_tiet"])
        w.writeheader(); w.writerows(FLAGS)
    c = Counter((x["phan"], x["quy_tac"]) for x in FLAGS)
    print(f"{len(FLAGS)} cờ -> {a.out}")
    for (p, q), n in sorted(c.items()):
        print(f"  {p:5s} {q:22s} {n}")

if __name__ == "__main__":
    main()
