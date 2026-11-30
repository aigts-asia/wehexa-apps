# WeHexa

WeHexa là ứng dụng nhắn tin nội bộ của Hexagon Consulting Hub, dựng lại từ bộ client Element (Element X Android, Element X iOS, Element Web và Element Desktop) với tên, biểu tượng và màu thương hiệu của [hexagon.global](https://hexagon.global). Ứng dụng kết nối mặc định tới máy chủ Matrix `wehexa.net` (homeserver `https://matrix.wehexa.net`).

![Bộ nhận diện WeHexa](docs/brand-preview.png)

## Cách repo này hoạt động

Repo này không chứa bản sao mã nguồn Element. Nó chứa một bộ công cụ đổi thương hiệu. Mỗi lần build, GitHub Actions tải mã gốc của Element ở đúng phiên bản được ghim trong `brand.json`, chạy script đổi thương hiệu, rồi build ra ứng dụng. Cách làm này giúp việc nâng cấp lên bản Element mới chỉ còn là sửa một dòng phiên bản và chạy lại.

Mọi thông tin thương hiệu nằm ở một chỗ duy nhất là `brand.json`: tên app, mã định danh (bundle id, application id), tên miền máy chủ, đường dẫn website và toàn bộ bảng màu. Biểu tượng gốc là các file SVG trong `assets/src/`; script `scripts/make_assets.py` sinh ra mọi kích thước cần cho từng nền tảng.

| Thư mục / file | Nội dung |
|---|---|
| `brand.json` | Tên, định danh, máy chủ, màu, phiên bản Element được ghim |
| `assets/src/` | SVG gốc của biểu tượng và logo chữ |
| `scripts/rebrand_android.py` | Đổi thương hiệu Element X Android |
| `scripts/rebrand_ios.py` | Đổi thương hiệu Element X iOS |
| `scripts/rebrand_web.py` | Đổi thương hiệu Element Web và Element Desktop |
| `.github/workflows/` | Ba quy trình build: `android.yml`, `ios.yml`, `web-desktop.yml` |
| `site/` | File cần đưa lên hexagon.global và file cấu hình cho ESS |

Màu chủ đạo lấy trực tiếp từ CSS của hexagon.global: xanh brand `#13A8F0`, xanh nút `#0071E3`, navy `#0B0F5C`. Script thay đúng nhóm màu "accent" của hệ thiết kế Compound (nút chính, liên kết hành động, huy hiệu, gradient), còn màu báo thành công vẫn giữ xanh lá và màu cảnh báo vẫn giữ đỏ để người dùng không bị nhầm ý nghĩa.

## Triển khai lần đầu

### Bước 1. Đưa repo lên GitHub

Repo nên để **public** trong tổ chức `aigts-asia`, vì Element phát hành theo giấy phép AGPL-3.0 (xem phần Giấy phép bên dưới). Repo public còn được GitHub Actions cho dùng miễn phí cả máy Linux, Windows lẫn macOS.

```bash
git init && git add . && git commit -m "WeHexa brand kit"
gh repo create aigts-asia/wehexa-apps --public --source . --push
```

### Bước 2. Đưa vài file lên hexagon.global

Đăng nhập bằng ứng dụng mới dùng chuẩn OAuth qua Matrix Authentication Service. Chuẩn này yêu cầu logo, trang điều khoản và trang chính sách nằm cùng tên miền với website khai báo cho ứng dụng (`https://hexagon.global`). Vì vậy cần có trên hexagon.global:

| Đường dẫn | Lấy từ |
|---|---|
| `/wehexa/icon-512.png` | `site/wehexa/icon-512.png` |
| `/wehexa/logo-circle.svg` | `site/wehexa/logo-circle.svg` |
| `/wehexa/privacy` | Trang chính sách quyền riêng tư (bạn tự soạn) |
| `/wehexa/terms` | Trang điều khoản sử dụng (bạn tự soạn) |
| `/wehexa/copyright` | Trang bản quyền, có thể ghi rõ app dựa trên Element (AGPL-3.0) và link tới repo này |
| `/.well-known/apple-app-site-association` | `site/.well-known/apple-app-site-association` (chỉ cần cho iOS, sau khi thay Team ID) |

Nếu muốn đổi sang tên miền khác (ví dụ `wehexa.net`), sửa các trường `website`, `logoUrl`, `privacyUrl`, `termsUrl`, `copyrightUrl` trong `brand.json`, và đổi `android.oauthSchemeReversed` thành tên miền viết ngược (ví dụ `net.wehexa`).

### Bước 3. Android

Tạo khóa ký ứng dụng một lần và giữ thật kỹ, vì mất khóa thì không cập nhật được app đã cài:

```bash
keytool -genkeypair -v -keystore wehexa.jks -alias wehexa -keyalg RSA -keysize 4096 -validity 10000
base64 -w0 wehexa.jks > wehexa.jks.b64
```

Trong repo GitHub, vào Settings, Secrets and variables, Actions, rồi thêm bốn secret: `WEHEXA_KEYSTORE_BASE64` (nội dung file `.b64`), `WEHEXA_KEYSTORE_PASSWORD`, `WEHEXA_KEY_ALIAS` (`wehexa`), `WEHEXA_KEY_PASSWORD`.

Sau đó vào tab Actions, chọn "WeHexa Android", bấm "Run workflow". Khi chạy xong (thường mất vài chục phút), file APK nằm trong mục Artifacts của lần chạy. Nhân viên tải APK về điện thoại và cài trực tiếp. Bản này là bản "F-Droid flavour", không dùng dịch vụ Google.

Thông báo đẩy trên Android dùng UnifiedPush. Nhân viên cài thêm app [ntfy](https://ntfy.sh) (miễn phí) và chọn ntfy làm nhà phân phối thông báo trong cài đặt WeHexa. Nếu muốn không phụ thuộc máy chủ ntfy công cộng, có thể tự chạy ntfy trên chính máy chủ hiện tại.

### Bước 4. iOS

Không cần máy Mac: workflow "WeHexa iOS" chạy trên máy macOS của GitHub. Khi chưa có tài khoản Apple, chạy workflow ở chế độ mặc định để kiểm tra mã nguồn đã đổi thương hiệu build được.

Để phát cho nhân viên qua TestFlight cần tài khoản Apple Developer Program (99 USD/năm). Sau khi có tài khoản:

1. Ghi lại Team ID (10 ký tự) trong trang developer.apple.com, mục Membership.
2. Trong App Store Connect, tạo app mới với bundle id `net.wehexa.app`, tên WeHexa.
3. Trong App Store Connect, mục Users and Access, Integrations, tạo API key với quyền App Manager và tải file `.p8`.
4. Thêm secret trên GitHub: `APPLE_TEAM_ID`, `ASC_KEY_ID`, `ASC_ISSUER_ID`, `ASC_KEY_P8_BASE64` (nội dung `base64 -i AuthKey_XXXX.p8`).
5. Thay `SET_YOUR_TEAM_ID` trong `brand.json` và trong `site/.well-known/apple-app-site-association` bằng Team ID, rồi đưa file đó lên hexagon.global.
6. Chạy workflow "WeHexa iOS" với ô "testflight" được chọn. Bản build sẽ xuất hiện trong TestFlight để mời nhân viên cài.

Thông báo đẩy trên iPhone bắt buộc đi qua máy chủ của Apple (APNs), nên cần một push gateway riêng là Sygnal chạy ở `https://push.wehexa.net` với khóa APNs của tài khoản Apple. Đây là việc cài đặt phía máy chủ, làm sau khi đã có tài khoản Apple. Trước khi có Sygnal, app iOS vẫn nhắn tin bình thường khi đang mở, chỉ chưa có thông báo lúc tắt app.

### Bước 5. Web

Có hai cách, nên làm cách A trước vì không cần build gì.

**Cách A, đổi giao diện bản web ESS đang chạy ở chat.wehexa.net.** File `site/ess/ess-values-wehexa.yaml` chứa tên WeHexa, logo và hai giao diện màu Hexagon (sáng, tối). Gộp file này vào values của ESS Community rồi chạy lại `helm upgrade` như bình thường. Nếu trong values đã có `elementWeb.additional.user-config.json`, hãy gộp tay hai khối JSON lại thành một.

**Cách B, tự phục vụ bản web đã build sẵn.** Workflow "WeHexa Web + Desktop" tạo file `WeHexa-web-<phiên bản>.tar.gz`. Giải nén vào thư mục web tĩnh (nginx, Caddy) là chạy, `config.json` đã trỏ sẵn tới wehexa.net. Bản này đổi được cả favicon, tiêu đề tab và biểu tượng khi cài lên màn hình chính, điều mà cách A không làm được.

### Bước 6. Desktop (Windows, macOS, Linux)

Cùng workflow "WeHexa Web + Desktop" build ra `.msi` cho Windows, `.dmg` cho macOS, `.deb` và `.AppImage` cho Linux. Các bộ cài này chưa được ký số, nên Windows sẽ hiện cảnh báo SmartScreen (bấm "More info", rồi "Run anyway") và macOS sẽ chặn lần mở đầu (chuột phải vào app, chọn Open). Muốn bỏ cảnh báo thì cần chứng chỉ ký mã Windows và tài khoản Apple Developer để notarize, có thể bổ sung sau.

## Phát hành một phiên bản

Vào tab Actions của repo, chọn "WeHexa Release", bấm "Run workflow" và nhập tên phiên bản (ví dụ `v1.0.0`). Workflow này tạo tag và trang Release, rồi tự chạy ba workflow build. Khoảng 20 phút sau, APK, bản web, bộ cài desktop cùng các gói mã nguồn đã đổi thương hiệu sẽ có đủ trên trang Releases. Tên có hậu tố như `v1.0.0-test` sẽ được đánh dấu là bản thử (pre-release). Nội dung ghi chú phát hành lấy từ file `.github/release-notes.md`.

Trên Android, nên tải file `WeHexa-android-arm64-v8a-release.apk` (khoảng 120 MB) cho hầu hết điện thoại đời mới. File `universal` chạy trên mọi máy nhưng nặng gần gấp ba.

## Nâng cấp lên bản Element mới

Sửa các phiên bản trong `brand.json`, mục `upstream`, rồi chạy lại workflow. Script được viết để báo lỗi rõ ràng nếu Element đổi mã ở chỗ cần vá; khi đó thông báo sẽ chỉ ra file và đoạn mã không còn khớp để sửa script. Có thể thử trước trên máy:

```bash
git clone --depth 1 --branch v26.11.1 https://github.com/element-hq/element-x-android.git /tmp/a
python3 scripts/make_assets.py
python3 scripts/rebrand_android.py /tmp/a
```

Các phiên bản hiện đang ghim: Android `v26.11.1`, iOS `release/26.09.2`, Web và Desktop `v1.12.36`. iOS tạm ghim ở bản cũ hơn vì từ `release/26.10.x` Element yêu cầu Xcode 27, mà máy Mac của GitHub hiện chỉ có tới Xcode 26.6. Khi GitHub có Xcode 27, đổi `upstream.ios` lên bản mới nhất là xong.

## Những gì đã đổi và những gì còn giữ

Đã đổi trên mọi nền tảng: tên hiển thị, mã định danh ứng dụng, biểu tượng, logo màn hình đăng nhập, hình nền chào mừng, màu nhấn, máy chủ mặc định `wehexa.net`, đường dẫn website, điều khoản và quyền riêng tư. Nút "Tạo tài khoản" bị ẩn vì tài khoản nhân viên do quản trị viên tạo (đổi `allowSelfRegistration` trong `brand.json` nếu muốn mở). Báo lỗi tự động gửi về máy chủ của Element đã được tắt.

Vẫn giữ nguyên: vài chuỗi chữ hiếm gặp nhắc tới "Element Classic" hoặc "Element Call" (tên tính năng gọi video), và các ảnh chụp màn hình dùng cho kiểm thử tự động của Element. Những chỗ này không ảnh hưởng tới người dùng hằng ngày.

## Giấy phép

Element X Android, Element X iOS, Element Web và Element Desktop được phát hành theo GNU AGPL-3.0. WeHexa là bản sửa đổi, nên khi phát hành cho người khác dùng, mã nguồn đã sửa cũng phải được công khai theo cùng giấy phép. Repo public này cùng các gói `*-source.tar.gz` đính kèm mỗi bản phát hành đáp ứng yêu cầu đó. Bộ công cụ trong repo này cũng phát hành theo AGPL-3.0 (file `LICENSE`).

Tên "Element" và logo Element là thương hiệu của Element; WeHexa đã thay toàn bộ phần nhận diện đó bằng nhận diện riêng.
