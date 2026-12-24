# Featherpost themes

Theme cho [Featherpost](https://github.com/featherpost/featherpost), mỗi thư mục trong `themes/` là một theme.

| Theme | Dành cho | Nét riêng |
|---|---|---|
| [`phuot`](themes/phuot/) | Blog du lịch, đi phượt | Tên blog viết cọ trên ảnh bìa, đường mòn nối các bài, tag là sticker |
| [`bep`](themes/bep/) | Blog ngành F&B | Bài mới là phiếu order, bài cũ hơn là thực đơn, tag là những chiếc đĩa |

![Phượt](themes/phuot/assets/screenshot.png)

![Bếp](themes/bep/assets/screenshot.png)

## Cài

Đóng gói theme (xem bên dưới), rồi vào Blog › Theme trong trang quản trị, tải file zip lên và kích hoạt.

## Sửa và đóng gói

Cần `fpost-theme`, cài từ một bản checkout của Featherpost:

```bash
cargo install --locked --path crates/fp-theme-kit
```

Rồi trong repo này:

```bash
fpost-theme dev themes/phuot --lang vi          # xem thử tại http://127.0.0.1:4000/
fpost-theme check --strict themes/phuot
mkdir -p dist
fpost-theme pack themes/phuot --out dist        # dist/phuot-<version>.zip
```

Khi sửa một theme, tăng `version` trong `theme.toml` của nó trước khi đóng gói.

## Tài liệu

- [Hướng dẫn đóng góp](CONTRIBUTING.md): cấu trúc thư mục, quy trình đóng góp và merge
- [Chính sách bảo mật](SECURITY.md)
- [Theme contract](https://github.com/featherpost/featherpost/blob/main/docs/themes.md) và [hướng dẫn viết theme](https://github.com/featherpost/featherpost/blob/main/docs/theme-authoring.md)

## Giấy phép

AGPL-3.0-only (xem [`LICENSE`](LICENSE)). Font đi kèm: SIL Open Font License 1.1, giấy phép nằm trong `assets/fonts/` của từng theme.
