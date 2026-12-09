# Báo cáo cá nhân · Day 23

- MSSV: 2A202604048
- Họ và tên: Đỗ Thị Huyền
- Tên nhóm: DaiHa (L2)

## Phần việc và bằng chứng

Người B, phụ trách DMS và Bài 3 trong `src/kiem_cabin.py`:

- **TODO-3 `todo3_dms_su_kien_vs_frame`**: đối chiếu hai chiều sự kiện ↔ nhãn frame (`su_kien_vs_frame`, `frame_thieu_su_kien`), giá trị ngoài `GIA_TRI` (`gia_tri_khong_hop_le`), sự kiện cùng loại chồng nhau (`chong_lan`). Lô luyện bắt `cab_9001` ngáp lệch 100 frame và `cab_9002` nhắm mắt 80–123 thiếu sự kiện. CAB-B01: I-024, I-025, I-028, I-033.
- **TODO-4 `todo4_dms_ear`**: ngưỡng 45% trung vị EAR mở của chính clip, mỗi mắt riêng, đoạn ≥5 frame. Lô luyện bắt `cab_9004` 142–159 và không cờ clip đeo kính `cab_9002`. CAB-B01: I-026, I-027.
- **TODO-5 `todo5_bai3_cau_truc`**: trùng Point ID (I-030), thiếu skeleton (I-031), Occluded + Outside (I-032), đảo trái/phải theo ảnh (I-029); gộp frame liền nhau bằng `gop_frame()`; không cờ môi Outside của clip đeo khẩu trang.
- **Điểm cộng**: `mar_vs_nhan` (I-035, ngáp bị gán talk/closed ở `cab_1008`), `lech_kich_ban` (chỉ đếm sự kiện hợp lệ), `diem_ngoai_hop`, `nhay_diem` (bỏ frame ranh giới đoạn đảo trái/phải), `thu_tu_doc` (I-034, hợp lệ).
- Mở video/biểu đồ EAR–MAR cho 13 cờ DMS (I-024 → I-036). Soạn Ô 4 `report/team/group_report.md` (quyết định Hold + Rework); kiểm chéo I-004, I-010, I-017 của A.

## Điều rút ra

Hai cờ `ear_vs_nhan` trên CAB-B01 giống hệt nhau trên report (EAR thấp trong khi nhãn `eye=open`) nhưng phải sửa ở hai chỗ khác nhau. Ở `cab_1004` 92–109 (I-027), EAR của **cả hai mắt** cùng tụt xuống ~0,02 và frame 100 cho thấy mắt nhắm thật: nhãn sai, sửa `eye=closed`. Ở `cab_1003` 154–171 (I-026), chỉ **mắt trái** tụt còn mắt phải vẫn ~0,21; frame 160 có vệt lóa trên tròng kính trái: nhãn đúng, điểm Bài 3 sai, phải đặt lại 8 điểm `mattrai`. Nếu sửa hàng loạt theo cờ (đổi hết thành `closed`) thì I-026 thành lỗi mới. Từ đó tôi đọc thêm cột `chi_tiet` (ghi mắt nào tụt) trước khi mở video, và đây là gợi ý để tách hai trường hợp trong script ở lần sau.
