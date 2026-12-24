# Featherpost themes

Theme cho [Featherpost](https://github.com/featherpost/featherpost), mỗi thư mục là một theme.

| Theme | Dành cho | Nét riêng |
|---|---|---|
| [`phuot`](phuot/) | Blog du lịch, đi phượt | Tên blog viết cọ trên ảnh bìa, đường mòn nối các bài, tag là sticker |
| [`bep`](bep/) | Blog ngành F&B | Bài mới là phiếu order, bài cũ hơn là thực đơn, tag là những chiếc đĩa |

![Phượt](phuot/assets/screenshot.png)

![Bếp](bep/assets/screenshot.png)

## Cài

Đóng gói theme (xem bên dưới), rồi vào Blog › Theme trong trang quản trị, tải file zip lên và kích hoạt.

## Sửa và đóng gói

Cần `fpost-theme`, cài từ một bản checkout của Featherpost:

```bash
cargo install --locked --path crates/fp-theme-kit
```

Rồi trong repo này:

```bash
fpost-theme dev phuot --lang vi          # xem thử tại http://127.0.0.1:4000/
fpost-theme check --strict phuot
mkdir -p dist
fpost-theme pack phuot --out dist        # dist/phuot-<version>.zip
```

Khi sửa một theme, tăng `version` trong `theme.toml` của nó trước khi đóng gói.

## Giấy phép

AGPL-3.0-only (xem [`LICENSE`](LICENSE)). Font đi kèm: SIL Open Font License 1.1, giấy phép nằm trong `assets/fonts/` của từng theme.
