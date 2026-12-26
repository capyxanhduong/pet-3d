# pet-3d — engine hoạt hình toon của kênh Dương Zoo

Blender 5.3.1, 9:16, 30 fps. Luật làm việc: [CLAUDE.md](CLAUDE.md). Thông số hình ảnh: [tai_lieu/CHUAN_HINH_ANH.md](tai_lieu/CHUAN_HINH_ANH.md).

| Thư mục | Nội dung |
|---|---|
| `loi/` | `canh_co_ban`, `may_quay`, `duong_cong`, `chuong_nuoi`, `boi_canh_phong` (Phòng Nuôi Thú V2), `boi_canh_phong_cu` (đóng băng), `boi_canh_hai_phong` (nhà 2 phòng mặt cắt), `be_kinh`, `vat_lieu_toon`, `vien_muc`, `hinh_khoi`, `khong_gian_be` (mặt đỡ, vật cản), `dien_xuat_thu` (6 biểu cảm) |
| `vat_the/` | `ran_ngo`, `rua_nuoc`, `chen_nuoc`, `chau_nhua_rua`, `bai_phoi_nang`, `den_suoi_uvb`, `vien_thuc_an`, `may_loc_nuoc`, `nap_luoi`, `lavabo_rua`, `khuc_lua`, `vach_ngan_luoi`, `khay_cat_trung`, `canh_tay`, `noi_that_hai_phong` |
| `canh_test/` | `test01_ran_vuot_be` (240 khung), `duyet_phong_moi` (5 ảnh duyệt phòng) |
| `tap/` | mỗi tập một thư mục; `tap01_rua` là Tập 1; `test02_quy_trinh` là mẫu thử |
| `do_hoa_2d/` | phụ đề, callout, khung PiP, overlay tua lại |
| `am_thanh/` | `hieu_ung/` tự sinh, `nhac_nen/` tùy chọn |
| `cong_cu/` | `kiem_tra` (8 cổng), `xuat_duyet_canh` (ảnh duyệt 2 khung mỗi cảnh), `kiem_thu_nhanh`, `xuat_video`, `xuat_hinh`, `anh_xem_nhanh`, `dong_bo_giong`, `xuat_2d`, `tron_am_thanh` |

## Chạy (PowerShell, tại root repo)

```powershell
$B = "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
& $B -b --factory-startup --python-exit-code 1 --python canh_test/test01_ran_vuot_be.py   # bo_nho_dem/test01.blend + .meta.json
& $B -b bo_nho_dem/test01.blend --python-exit-code 1 --python cong_cu/kiem_tra.py              # 0 lỗi mới render
python cong_cu/xuat_video.py bo_nho_dem/test01.blend draft                                    # hoặc: final
& $B -b bo_nho_dem/test01.blend --python cong_cu/xuat_hinh.py -- stills 540 960 8 xuat/_stills 15,105,225
python cong_cu/anh_xem_nhanh.py xuat/_stills xuat/contact_sheet.jpg
```

Ghi chú: Blender 5.x gọi EEVEE Next là `BLENDER_EEVEE`.
