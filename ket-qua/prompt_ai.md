# Quy tắc nhờ trợ lý AI viết · TODO-4 `ear_vs_nhan` (EAR theo từng clip)

Nhóm DaiHa · L2 · người soạn: Nguyễn Văn Đại (A) · người đọc lại: Đỗ Thị Huyền (B)

Chọn TODO-4 vì đây là quy tắc dễ sai nhất nếu để AI tự đoán ngưỡng: AI thường đề xuất ngưỡng chung EAR < 0,2, sẽ cờ nhầm cả clip người đeo kính (đáp án lô luyện CAB-L01-005).

## Prompt đã dùng (mẫu 4 phần)

```text
Viết một hàm Python `todo4_dms_ear(L)` cho script QC dữ liệu cabin.

1. DỮ LIỆU VÀO
- L["frames"]: dict clip -> list dòng của dms/frames.csv, đã sắp theo frame.
  Cột dùng: clip (str), frame (str, số nguyên, 30 fps), eye ∈ {open, half, closed, occluded}.
- Hàm có sẵn diem_dung_duoc(L, clip, frame) -> dict point_id -> (x, y) tính bằng pixel,
  đã bỏ điểm Outside và điểm không có toạ độ.
- Hàm có sẵn ear_mat(diem, mat) với mat ∈ {"mattrai", "matphai"}; trả None nếu thiếu điểm.
  mattrai = điểm 14–21, matphai = 22–29, trái/phải tính THEO ẢNH.

2. QUY TẮC (chép từ guideline Day 21 + đề Day 23, không tự đổi ngưỡng)
- Mức "mắt mở" của clip = trung vị EAR ở các frame eye=open của CHÍNH clip đó, tính riêng từng mắt.
- Cờ một đoạn khi có >= 5 frame liên tục mà eye=open và EAR < 45% mức mở (mỗi mắt xét riêng).
- KHÔNG dùng ngưỡng chung 0,2 cho mọi người (người đeo kính có EAR lúc mở ~0,21).
- Frame có EAR None không tính là thấp.

3. KẾT QUẢ RA
- Mỗi đoạn gọi flag("dms", clip, "start-end", "ear_vs_nhan", "tb", "DMS × Bài 3", chi_tiet),
  start/end là số frame, tính cả hai đầu. chi_tiet ghi mắt nào, EAR thấp nhất và ngưỡng.

4. RÀNG BUỘC
- Chỉ thư viện chuẩn (statistics) và hàm runs() có sẵn; dưới 15 dòng cho phần quy tắc.
- Không đọc ảnh/video, không đọc lại file trong vòng lặp (dùng L đã nạp).
```

Dữ liệu dán kèm cho AI: chỉ header của `frames.csv`, `face_points.csv` và 3 dòng toạ độ đã đổi mã clip thành `clip_X`. Không dán ảnh mặt, video hay frame ảnh.

## Code AI trả về (phần lõi) và chỗ nhóm phải sửa

```python
def todo4_dms_ear(L):
    for clip, fr in L["frames"].items():
        for m in ("mattrai", "matphai"):
            ds = [ear_mat(diem_dung_duoc(L, clip, int(r["frame"])), m) for r in fr]
            mo = [v for v, r in zip(ds, fr) if r["eye"] == "open" and v is not None]
            if not mo: continue
            ng = 0.45 * statistics.median(mo)
            thap = [r["eye"] == "open" and v is not None and v < ng for v, r in zip(ds, fr)]
            for a, b in runs(thap):
                if b - a + 1 >= 5:
                    flag("dms", clip, f"{a}-{b}", "ear_vs_nhan", "tb", "DMS × Bài 3", f"{m} {min(ds[a:b+1]):.3f}")
```

| Chỗ sửa | Vì sao |
| --- | --- |
| `vi_tri` dùng `so[a]-so[b]` (số frame thật) thay cho chỉ số list `a-b` | AI giả định frame bắt đầu từ 0 và liên tục; đúng với lô này nhưng sai nếu clip bị cắt đầu |
| Gộp đoạn của hai mắt chồng nhau thành một cờ | Bản AI ra 2 cờ cho cùng một đoạn nhắm mắt (mỗi mắt một cờ), cờ thứ hai là cờ trùng |
| Tính EAR một lần cho mỗi frame rồi dùng cho cả hai mắt | Bản AI gọi `diem_dung_duoc` hai lần mỗi frame, chậm gấp đôi trên 143.000 dòng điểm |
| `chi_tiet` ghi rõ ngưỡng của clip | Người kiểm cần biết ngưỡng để quyết "nhãn sai hay điểm sai (lóa kính)" |

Bản đã tích hợp nằm ở `todo4_dms_ear` trong `src/kiem_cabin.py`. Phần quy tắc giữ đúng 15 dòng lõi; phần gộp đoạn và chi tiết thêm khoảng 10 dòng.

## Thử trước khi tin: 5 ca sai, 5 ca đúng

Script thử: `python ket-qua/thu_prompt_ear.py`. Dữ liệu là 10 clip giả, mỗi clip 60 frame, chỉ có toạ độ 8 điểm mỗi mắt dựng sao cho EAR đúng giá trị muốn (không có ảnh).

| Ca | Dựng | Kỳ vọng | Script ra | Kết quả |
| --- | --- | --- | --- | --- |
| SAI1 | mở 0,30; frame 20–29 EAR 0,05, nhãn open | 1 cờ 20-29 | 20-29 | Đạt |
| SAI2 | đeo kính, mở 0,21; frame 20–26 EAR 0,04, nhãn open | 1 cờ 20-26 | 20-26 | Đạt |
| SAI3 | lóa kính: chỉ mắt trái 0,02 ở 30–37 | 1 cờ 30-37 | 30-37 | Đạt |
| SAI4 | chỉ mắt phải 0,10 (< 45% của 0,30) đúng 5 frame 10–14 | 1 cờ 10-14 | 10-14 | Đạt |
| SAI5 | mở 0,25; đoạn dài 40–55 EAR 0,08 | 1 cờ 40-55 | 40-55 | Đạt |
| ĐÚNG1 | đeo kính, EAR lúc mở dao động 0,195–0,215 | 0 cờ | 0 cờ | Đạt |
| ĐÚNG2 | chớp mắt 4 frame (20–23) EAR 0,05 | 0 cờ | 0 cờ | Đạt |
| ĐÚNG3 | 20–39 EAR 0,05 và nhãn closed (nhãn đúng) | 0 cờ | 0 cờ | Đạt |
| ĐÚNG4 | lim dim: EAR 0,16 = 53% mức mở, nhãn open | 0 cờ | 0 cờ | Đạt |
| ĐÚNG5 | 20–29 EAR 0,10 nhưng nhãn half | 0 cờ | 0 cờ | Đạt |

Kết quả: **5/5 ca sai ra đủ 5 cờ, 5/5 ca đúng ra 0 cờ** (tổng 5 cờ). Đối chứng: nếu dùng ngưỡng chung 0,2 như AI đề xuất ban đầu, ca ĐÚNG1 có 30/60 frame bị coi là nhắm mắt.

Trên dữ liệu thật: lô luyện bắt đúng `cab_9004` 142–159 (CAB-L01-009) và không cờ clip đeo kính `cab_9002` (CAB-L01-005). Lô chấm ra 2 cờ, đều đã mở video: I-026 (lóa kính, sửa điểm) và I-027 (nhãn sai, mắt nhắm thật).
