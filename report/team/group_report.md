# Hồ sơ gói dữ liệu cabin GĐ2 — Ô 4: QC tự động (lô CAB-B01)

Người lập: Đỗ Thị Huyền (2A202604048), đọc lại: Nguyễn Văn Đại (2A202604070) · Nhóm DaiHa · L2   Ngày: 09/12/2026   Guideline: Day21-DMS Gán nhãn và kiểm tra · Day22-OMS và kiểm tra

Report: `ket-qua/report_CAB-B01.csv`, sinh bằng `python src/kiem_cabin.py lo/CAB-B01 --out ket-qua/report_CAB-B01.csv` (70 cờ). Script trên lô luyện CAB-L01: 45 cờ, precision bắt buộc 100%, recall bắt buộc 100% (26/26).

## 1. Máy quét gì
| Phần | Số mục quét | Số cờ | Cờ mức cao |
|---|---|---|---|
| Hồ sơ (manifest, phiếu, chia tập, ma trận) | 354 dòng manifest (300 real, 54 synth) · 56 phiếu · 354 dòng chia tập · 15 ô ma trận | 29 | 26 |
| DMS (frame, sự kiện, Bài 3) | 8 clip / 2.880 frame · 11 sự kiện · 143.695 điểm Bài 3 | 21 | 7 |
| OMS (Bài 1, 2, 4) | 40 ảnh / 264 nhãn (97 person, 10 child_seat, 7 item, 150 mặt nạ dây) · 1.632 điểm pose | 20 | 8 |
| **Tổng** | | **70** | **41** |

Trong 70 cờ có 51 cờ thuộc quy tắc bắt buộc (hồ sơ 26, DMS 15, OMS 10) và 19 cờ thuộc quy tắc nâng cao. Cờ hồ sơ mức cao nhiều vì mỗi clip trỏ tới phiếu xấu sinh một cờ: 14 cờ `phieu_khong_hop_le` thực chất chỉ là 3 phiếu (C021, C026, C045).

## 2. Người xem gì
- Đã mở ảnh/video hoặc bảng nguồn: **36 cờ** (`ket-qua/issue_list.csv`, I-001 → I-036). Cách chọn: **toàn bộ 8 cờ OMS mức cao** (I-001 → I-008), thêm 6 cờ OMS khác để mỗi quy tắc OMS có ít nhất một mẫu; hồ sơ 9 cờ, mỗi loại phiếu/danh tính/chia tập/ma trận một cờ; DMS 13 cờ, mỗi clip có cờ ít nhất một mẫu và đủ mỗi quy tắc. OMS và DMS xem bằng `src/xem.py` (ảnh cắt trong `ket-qua/issue/`); hồ sơ đối chiếu tên bảng, khóa dòng và cột.
- Trong số đã mở: **34 lỗi thật, 2 hợp lệ** → precision ước lượng = 34/36 = **94,4%**. Hai ca hợp lệ đều là cờ mức thấp của quy tắc nâng cao: ghế trẻ em trống thật (I-013) và mặt ngửa ở kịch bản DMS-06 (I-034). 29/29 cờ thuộc quy tắc bắt buộc đã mở đều là lỗi thật.
- Kiểm chéo: A xem lại I-024, I-027, I-031 của B; B xem lại I-004, I-010, I-017 của A; không lệch quyết định. Khi xem lại I-010, nhóm thấy thêm box quá hẹp mà script không bắt (ghi trong issue).
- Mẫu kiểm tay ngoài cờ: 3 ảnh OMS không bị cờ (ảnh 5, 7, 25 · 23 nhãn), 5 dòng manifest không bị cờ (cab_2162, cab_2047, cab_2009, cab_2171, syn_0031, đối chiếu phiếu và chia tập), và các đoạn không cờ trên biểu đồ EAR/MAR của cả 8 clip DMS. Thấy **0 lỗi** trong mẫu này. Mẫu nhỏ (khoảng 30 mục) nên chỉ nói được tỉ lệ lỗi lọt có lẽ dưới ~10% (quy tắc 3/n, độ tin cậy 95%), chưa chứng minh là không có lỗi lọt.

## 3. Rủi ro đã biết (nói thật phần còn lọt)
- **Loại lỗi script không thấy được:** box lỏng hoặc quá hẹp (ảnh 28, box #194 chỉ 61×34 px ôm mỗi đầu, chỉ lộ ra nhờ cờ pose ở I-010); người hoàn toàn không có box (script chỉ đoán được khi có ghế trẻ em trống); seat của `item`; nhãn `head`/`gaze` sai nhưng vẫn nằm trong tập giá trị (không có điểm đối chiếu); mặt nạ dây vẽ lệch mà không phủ cổ tay; sự kiện `phone` đặt lệch khi `gaze=phone` vẫn đủ một nửa.
- **Quy tắc còn báo nhầm hoặc báo trùng:** `ghe_tre_khong_tre` ra 5 cờ, đã mở 2 thì cả 2 là ghế trống hợp lệ (ảnh 10, 18). Hướng sửa: chỉ cờ khi kịch bản không phải OMS-02 hoặc khi có pose/box nhỏ trong vùng ghế. `thu_tu_doc` cờ nhầm mặt ngửa; hướng sửa: bỏ qua frame `head=up`. `seat_theo_hong` ann=18 trùng với `trung_ghe` ảnh 3, nên gộp khi cùng ann. Cờ phiếu nên gộp theo `consent_id` để người kiểm không phải mở 14 dòng cho 3 phiếu.
- Một cờ ra đúng chỗ nhưng cách sửa khác nhau: hai cờ `ear_vs_nhan` (I-026, I-027) cùng là "EAR thấp mà nhãn open", nhưng I-026 phải sửa điểm Bài 3 (lóa kính, chỉ một mắt tụt) còn I-027 phải sửa nhãn (mắt nhắm thật).

## 4. Quyết định lô: Release / Hold / Rework
- Quyết định: **Hold** — giữ lô, không gửi khách; phần nhãn chuyển **Rework** theo danh sách issue rồi chạy lại script.
- Lý do (dẫn mã issue): P021 đã rút đồng ý mà 5 clip vẫn trong lô (I-015), 2 clip thật không có phiếu (I-016), 1 clip trỏ phiếu người khác (I-017), 2 phiếu không hợp lệ ảnh hưởng 9 clip (I-018, I-019). Đây là lỗi pháp lý, không Release được trước khi xử lý. Ngoài ra có rò rỉ người train/test (I-020), synthetic trong test (I-021), ma trận phủ thiếu 3 ô (I-022), thông tin định danh trong ghi chú (I-023), và lỗi nhãn OMS/DMS ở 8/8 cờ OMS mức cao (I-001 → I-008) cùng các đoạn DMS (I-024 → I-036).
- Việc phải xong trước khi gửi khách:
  1. Xoá 5 clip của P021 cùng nhãn, ghi log, báo team model (I-015). Tạm giữ 11 clip chờ phiếu hợp lệ (I-016, I-018, I-019); sửa `cab_2094` sang C002 (I-017).
  2. Đưa toàn bộ clip P002 về một tập, chuyển syn_0001–0003 về train (I-020, I-021); xoá biển số, toạ độ, tên khỏi `ghi_chu`/tên file (I-023).
  3. Annotator sửa nhãn OMS I-001 → I-012, I-014 và DMS I-024 → I-033, I-035, I-036; QA mở lại từng mục sau khi sửa.
  4. Chạy lại `kiem_cabin.py` trên lô đã sửa: không còn cờ mức cao chưa giải thích thì mới xét Release. Lập kế hoạch thu thêm clip khẩu trang cho 3 ô thiếu (I-022) cho lô sau.
