# Báo cáo cá nhân · Day 23

- MSSV: 2A202604070
- Họ và tên: Nguyễn Văn Đại
- Tên nhóm: DaiHa (L2)

## Phần việc và bằng chứng

Người A, phụ trách hồ sơ và OMS trong `src/kiem_cabin.py`:

- **TODO-1 `todo1_hoso_phieu`**: chỉ xét clip `source=real`; ra `thieu_phieu`, `phieu_khong_ton_tai`, `phieu_sai_nguoi`, `phieu_khong_hop_le` (đã rút, thiếu ô tick, `nguoi_tick` khác người tham gia). Bỏ checker thiếu phiếu cơ bản khỏi `main()`: trên lô luyện, cờ `thieu_phieu` giảm từ 22 xuống 1 (`cab_2071`), cờ nhầm synthetic về 0. Trên CAB-B01 bắt C021 đã rút (I-015), `cab_2033`/`cab_2275` thiếu phiếu (I-016), `cab_2094` sai người (I-017), C026 thiếu `rut_lai` (I-018), C045 do nhân viên tick (I-019).
- **TODO-2 `todo2_hoso_chia_tap_ma_tran`**: synthetic trong test (I-021), P002 rò rỉ train/test (I-020), 3 ô ma trận khẩu trang dưới mục tiêu 10 (I-022).
- **TODO-6 `todo6_bai2_mat_na`**: dựng mặt nạ bằng `PIL.ImageDraw.polygon`; bắt thiếu mặt nạ dây chéo (I-004), mặt nạ phủ cổ tay (I-006), hai mặt nạ lap trùng 92% (I-005).
- **TODO-7 `todo7_bai4_pose`**: thiếu pose (I-008), điểm vừa Occluded vừa Outside (I-009), thiếu `UNCERTAIN_SCOPE` (I-010), đảo L/R vai và hông (I-007); không kiểm cổ tay để khỏi cờ nhầm khoanh tay (ảnh 11 lô luyện).
- **Điểm cộng**: danh tính nâng cao (tên chữ thường `tran.thi.binh_...`, toạ độ không có chữ GPS `cab_2078`, biển số `cab_2276` → I-023); OMS nâng cao (`seat_theo_hong` I-014, `belt_khong_can_cu` I-011, `ghe_tre_lech` I-012, `ghe_tre_khong_tre` I-013). Sửa `hoso_danh_tinh_co_ban` để không cờ "GPS tắt".
- Mở ảnh và quyết định toàn bộ 8 cờ OMS mức cao cùng 6 cờ OMS khác (I-001 → I-014), 9 cờ hồ sơ (I-015 → I-023). Soạn `ket-qua/prompt_ai.md` và `TEAM.md`; kiểm chéo I-024, I-027, I-031 của B.

## Điều rút ra

Cờ `thieu_mat_na` trên lô luyện từng báo ảnh 13 (ann=73): person `belt=fastened` mà không có mặt nạ dây chéo. Mở ảnh thì thấy ngực người này bị che, không có pixel dây nào nhìn thấy. Theo Bài 2 "chỉ tô pixel nhìn thấy" thì thiếu mặt nạ là đúng, lỗi thật nằm ở thuộc tính `belt` (phải là `unknown`). Nếu sửa theo cờ là vẽ thêm mặt nạ, người gán sẽ tô dây ở chỗ không nhìn thấy. Tôi đã sửa quy tắc để bỏ qua person có hai vai không Visible và để `belt_khong_can_cu` báo đúng chỗ (I-011 trên CAB-B01). Bài học: cờ chỉ ra *chỗ có vấn đề*, còn *sửa cái gì* phải mở ảnh mới biết.

Một lỗi script vẫn bỏ lọt: box #194 ảnh 28 chỉ rộng 61×34 px, ôm mỗi đầu (I-010). Script hiện không có quy tắc so box với pose, nên lỗi box lỏng/hẹp chỉ lộ ra khi tình cờ có cờ khác trên cùng người.
