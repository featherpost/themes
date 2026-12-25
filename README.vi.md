# Theme cho Featherpost

[English](README.md)

Theme cho [Featherpost](https://github.com/featherpost/featherpost), mỗi thư mục trong `themes/` là một theme. Xem và thử tại **<https://featherpost.github.io/themes/>**.

| Theme | Dành cho | Nét riêng |
|---|---|---|
| [`phuot`](themes/phuot/) | Blog du lịch, đi phượt | Tên blog viết cọ trên ảnh bìa, đường mòn nối các bài, tag là sticker |
| [`bep`](themes/bep/) | Blog ngành F&B | Bài mới là phiếu order, bài cũ hơn là thực đơn, tag là những chiếc đĩa |
| [`the-nhan-vien`](themes/the-nhan-vien/) | Blog chuyện đi làm | Mỗi bài là một chiếc thẻ nhân viên đeo dây, tag là tên phòng ban ở chân thẻ |
| [`ho-so`](themes/ho-so/) | Blog kinh nghiệm nghề nghiệp | Mỗi bài là một bìa hồ sơ xếp chồng, tag đầu tiên là tai bìa |
| [`cong-so`](themes/cong-so/) | Blog chuyện văn phòng | Tên blog là biển trên nóc, mỗi bài là một ô cửa sổ, tag là hòm thư |
| [`lich-bloc`](themes/lich-bloc/) | Nhật ký đi làm | Mỗi bài là một tờ lịch với số ngày thật to, xếp theo tháng |

| | |
|---|---|
| ![Phượt](themes/phuot/assets/screenshot.png) | ![Bếp](themes/bep/assets/screenshot.png) |
| ![Thẻ Nhân Viên](themes/the-nhan-vien/assets/screenshot.png) | ![Hồ Sơ](themes/ho-so/assets/screenshot.png) |
| ![Công Sở](themes/cong-so/assets/screenshot.png) | ![Lịch Bloc](themes/lich-bloc/assets/screenshot.png) |

## Cài

Trong trang quản trị, mở Blog › Theme › Kho theme rồi bấm Cài (Featherpost 0.4.0-rc.9 trở lên).

Với Featherpost cũ hơn, tải file zip ở trang [Releases](https://github.com/featherpost/themes/releases), hoặc tự đóng gói nếu theme chưa có ở đó (xem bên dưới). Sau đó vào Blog › Theme trong trang quản trị, tải zip lên và kích hoạt.

## Sửa và đóng gói

Cần Rust 1.100 và Python 3.11 trở lên.

```bash
scripts/install-kit.sh                          # cài fpost-theme
fpost-theme dev themes/phuot --lang vi          # xem thử tại http://127.0.0.1:4000/
scripts/test.sh phuot                           # chạy bộ test
mkdir -p dist
fpost-theme pack themes/phuot --out dist        # dist/phuot-<version>.zip
```

Khi sửa một theme, tăng `version` trong `theme.toml` của nó trước khi đóng gói.

## Tài liệu

- [Hướng dẫn đóng góp](CONTRIBUTING.md): cấu trúc thư mục, quy trình đóng góp, bộ test và merge
- [Quy ước làm theme](THEME-GUIDE.md): thế nào là một theme của kho này, quy ước về tuỳ chọn, chữ, giao diện và khả năng truy cập
- [Chính sách bảo mật](SECURITY.md) và [hướng dẫn bảo mật kèm checklist](SECURITY-GUIDE.md)
- [Theme contract](https://github.com/featherpost/featherpost/blob/main/docs/themes.md) và [hướng dẫn viết theme](https://github.com/featherpost/featherpost/blob/main/docs/theme-authoring.md)

## Giấy phép

AGPL-3.0-only (xem [`LICENSE`](LICENSE)). Font đi kèm: SIL Open Font License 1.1, giấy phép nằm trong `assets/fonts/` của từng theme.
