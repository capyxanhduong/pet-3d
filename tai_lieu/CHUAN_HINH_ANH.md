# Style Bible — Dương Zoo

Thông số do chủ kênh cung cấp. Mục ghi **(code)** đã được hiện thực trong `loi/`; mục khác là quy chuẩn chờ dựng.

## 1. Shader (code)
- `BLENDER_EEVEE`, view transform `Standard`, `use_dof=False`.
- Toon 2–3 bước: `Diffuse (Roughness 1.0, không specular) → Shader to RGB → ColorRamp (constant)`.
- Viền Inverted Hull (`Solidify`, lật normal), màu mực ấm trong dải `#290700`–`#2E1A00` (đang dùng `#290700`), dày `0.004–0.008 m`.
- **Tắt outline** cho kính, nước, bóng, hoa văn tường.
- Đáy bể có bóng tiếp xúc mềm `bong_day_be` (`#2E1A00`, rộng hơn đáy `0.02 m` mỗi cạnh). Khung kính không đổ bóng.
- Kính: trong suốt, vệt chéo trắng `alpha 0.18`. Nước: `toon_water()` (`#4FA3B5`, alpha 0.55). Gỗ: `toon_wood()` vân 8–10%.

## 2. Bảng màu theo bối cảnh
| Bối cảnh | Tường / nền | Gỗ / phụ | Sàn / đất |
|---|---|---|---|
| **Phòng ấm (chuẩn chính thức)** | `#E8D8B8` | `#7D5032` | `#C37542` |
| Phòng sáng | `#CBE2E1` | `#D1B5AC` | `#D8E2DC` |
| Ngoại cảnh | `#A6D6DA` | `#718943` | `#345565` |

> Phòng ấm là bảng đang dùng trong `loi/boi_canh_phong.py`, đã được duyệt ở Test #1: **không đổi**. Phòng sáng và ngoại cảnh chưa dựng.

Viền mực `#290700`. Khung bể `#2A272E`.

## 3. Camera (code: `loi/may_quay.py`)
- **One-Take là mặc định.**
- Mặc định `move_smooth()` (nội suy mượt theo quỹ đạo). Hook đẩy nhanh trong `0.6–0.8 s`.
- `cut_to()` **chỉ** khi nhảy mốc thời gian, đổi POV hoặc mặt cắt.
- Lens 45 mm, `shift_y -0.05`. Vùng an toàn: trừ 20% trên và 30% dưới.

### Luật đạo diễn (cứng)
- **Nhịp hành động 3 giây:** trong cảnh chính, tuyệt đối không để thú cưng nằm im một chỗ quá **2 giây** (60 khung); cứ mỗi **2–3 giây** phải có thay đổi rõ: hành động của thú, đạo cụ hạ cánh, hoặc góc lia máy.
- **Bối cảnh PiP 3D (`pip_*.py`):** mỗi clip phải thuộc đúng một trong hai dạng:
  - (a) **Sơ đồ / giải thích cơ chế 3D:** nền studio sáng, phẳng, riêng biệt, không giống mặt tủ trong phòng.
  - (b) **Cận cảnh trong bể:** bắt buộc dựng lại đúng nền bể (đất / sỏi / nước) và vách kính phía sau, để không bị hiểu nhầm là thú nằm ngoài tủ.

## 4. Remotion 2D (code: `do_hoa_2d/`, khung 1080×1920)
Font **Be Vietnam Pro 800**, đóng gói sẵn trong dự án (không tải mạng khi render).

- **Sub (`SubOverlay`):** 1–2 chữ, tự gom từ `tu_ngu.json`; vùng `y = 1230–1415 px`, tâm `1320 px`; cỡ `66 px`; chữ `#FFFFFF`, viền `#18181B` `6.5 px` (nét ngoài, stroke `13 px`), đổ bóng `0 4px 0 rgba(24,24,27,0.35)`; từ nhấn `#FFB84D` (danh sách `emphasis`); pop-in 3 frame.
- **PiP (`PipFrame`):** `y = 180–760 px`, `x = 60–1020 px`, bo góc `28 px`, viền kép trắng `6 px` + `#18181B` `5 px`, đổ bóng nhẹ, pop-in/out. Clip là **3D Blender** cùng shader, dựng ngang `1216×720` (`init_scene(frames, pip=True)`).
- **Tua lại (`RewindOverlay`):** pill `◀◀ TUA LẠI` góc trên trái + chớp trắng nhẹ (tối đa 16%).
- **Callout Pill (`CalloutPill`):** bo tròn `999 px`, chữ `50 px`, icon vẽ SVG.

| Loại | Nền | Viền `#18181B` | Chữ | Icon mặc định | Dùng khi |
|---|---|---|---|---|---|
| `metric` | `#FFFFFF` | `4 px` | `#18181B` | `temp` | Thông số ngắn: `28–32°C`, `UVB 5.0` |
| `upgrade` | `#22C55E` (hoặc `#FFB84D`) | `5 px` | `#FFFFFF` | `check` | Chốt đạo cụ vừa lắp: `ĐÃ LẮP NẮP LƯỚI` |
| `alert` | `#EF4444` (hoặc `#F97316`) | `5 px` | `#FFFFFF` | `alert` | Nhịp lỗi trực quan, Twist 70–80% |

Icon có sẵn: `check`, `alert`, `temp`, `sun`, `drop`, `none`. Không gõ `✓` vào `text`, icon đã có.
Vị trí mặc định của pill: `y = 340` (trên tường, cao hơn viền bể), hoặc `y = 830` khi đang có PiP. Muốn khác thì đặt `y` trong `nhip_phim.json`.

- Video nền và PiP dùng `OffthreadVideo`; `xuat_2d.py` render với `--concurrency=2`.

## 4b. Âm thanh (code: `cong_cu/tron_am_thanh.py`)
- `giong_doc.wav` giữ nguyên, ưu tiên tuyệt đối. SFX trong `am_thanh/hieu_ung/`, đặt mốc trong `nhip_phim.json`, thường `-8` đến `-16 dB`.
- BGM tùy chọn trong `am_thanh/nhac_nen/`, tự hạ khoảng 10 dB khi có giọng.
- Đích: `-15.1 LUFS`, True Peak tối đa `-1.2 dBTP`, `48 kHz` stereo AAC.

## 5. Công thức kịch bản (95–125 s)
- 6–8 vòng, mỗi vòng: **lỗi trực quan xảy ra trước hoặc song song thoại → giải thích / PiP 3D → đạo cụ nâng cấp bể → chốt nhãn 2D**.
- **Twist bản năng** ở mốc 70–80% thời lượng.
- Kết: kéo lùi khoe bể hoàn chỉnh, loop về `0:00`.

## 6. Cổng kiểm (`cong_cu/kiem_tra.py`)
1. **Safe-zone:** đầu + cổ thú trong vùng an toàn mọi khung; cả bể, đạo cụ, thú trong `establishing_frames`. Cảnh cận (kể cả PiP) thì không khai `establishing_frames`.
2. **No-Teleport:** không vật gắn role nào nhảy quá `0.30 m` một khung hoặc bật/tắt hiển thị, trừ `cut_frames`. Đạo cụ có `appear_frame` chỉ được kiểm từ khung đó.
3. **No-Clipping:** không điểm nào trên đỉnh và cạnh (mỗi 8 mm) của thú hoặc đạo cụ nằm trong thành/viền bể hoặc chìm dưới sàn (theo `TankBounds`).
4. **Curve Pinch:** đường bò không gập gắt hơn `2.5 × radius`.
5. **Hygiene:** `BLENDER_EEVEE`, `Standard`, `look None`, không DOF, 30 fps, tem `@DuongZoo`, mọi mesh có material và viền đúng slot mực.

Giới hạn: chỉ kiểm thú và đạo cụ với bể và sàn; chưa kiểm thú xuyên đạo cụ, chậu cây hoặc tự xuyên thân.
