# Flow2API

<div align="center">

[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/fastapi-0.119.0-green.svg)](https://fastapi.tiangolo.com/)
[![Docker](https://img.shields.io/badge/docker-supported-blue.svg)](https://www.docker.com/)

**Dịch vụ API tương thích OpenAI đầy đủ chức năng, cung cấp giao diện thống nhất cho Flow**

</div>

**Flow2API của sonle0311** là cổng API tương thích OpenAI cho Google Flow (ảnh và video) và Muse (muse.ai): hàng đợi có giới hạn, khoá API riêng cho từng client, job API chạy lại an toàn, giao diện quản trị và Studio, cùng skill cho coding agent.

> **Nguồn gốc / Origin.** Dự án phát triển từ [Flow2API](https://github.com/TheSmallHanCat/flow2api) của [TheSmallHanCat](https://github.com/TheSmallHanCat) (giấy phép MIT, bản quyền gốc được giữ nguyên trong [LICENSE](LICENSE)). Phần cốt lõi (đăng nhập tài khoản Flow, tạo ảnh/video qua API tương thích OpenAI và Gemini, giao diện quản lý Token) là của tác giả gốc; những phần thêm vào được liệt kê dưới đây. This project is based on the original Flow2API by TheSmallHanCat (MIT); the original copyright notice is kept in LICENSE.

## 🧭 Phiên bản này thêm gì so với dự án gốc

Lần gộp cuối với nhánh gốc là commit `c557d17` (17/11/2026). Danh sách dưới đây lấy từ lịch sử commit của repo này:

- **Hàng đợi và giới hạn:** hàng đợi nhận yêu cầu có trần, trả `429` kèm `Retry-After`; khoá API riêng cho từng client với danh sách model được phép, giới hạn tốc độ/đồng thời và ngân sách credit hàng tháng.
- **Job API** `/v1/jobs`: gửi kèm `Idempotency-Key`, chạy lại sau khi mất kết nối không bị tính phí hai lần.
- **Model của Flow:** theo bảng model sống của Flow (có công cụ so sánh), Omni 1.2 nối dài/sửa video và Frames to Video (khung đầu, hoặc đầu và cuối), Veo 3.1 Lite [Lower Priority]; yêu cầu bị từ chối model sẽ chuyển sang tài khoản khác.
- **Tài khoản và đăng nhập:** đăng nhập bằng trình duyệt riêng cho từng tài khoản, mint reCAPTCHA trong profile Chrome của chính tài khoản (`managed`), phát hiện tài khoản hạ xuống gói Free, tài khoản bị khoá do lỗi liên tiếp tự nghỉ rồi dùng lại, bộ nhớ đệm ảnh tham chiếu đã tải lên.
- **Giám sát:** nhật ký yêu cầu có bộ lọc, tóm tắt và thời gian lưu; sổ credit theo client/model; cảnh báo webhook; theo dõi thay đổi bảng model.
- **Giao diện:** console mới (`/console`) có Studio, trang quản trị có thêm tiếng Việt, tab skill cho agent.
- **Muse (tuỳ chọn, mặc định tắt):** trả lời các model `muse-chat`, `muse-image`, `muse-video` qua cổng [muse2api](https://github.com/sonle0311/muse2api); quản lý tài khoản muse.ai, hạn mức và Studio nằm ngay trong giao diện (xem mục Muse bên dưới).
- **Skill cho coding agent:** `flow2api` (client tạo ảnh/video, gồm Muse) và `flow2api-gateway-ops` (vận hành gateway) trong `.agents/skills/`.

Dự án gốc vẫn được phát triển riêng. Bản này không tự động theo kịp nhánh gốc; các bản sửa lỗi của gốc được xem xét và gộp có chọn lọc.

## ❤️ Nhà tài trợ của dự án gốc

*Lời cảm ơn dưới đây dành cho dự án gốc của TheSmallHanCat; bản của sonle0311 không nhận tài trợ từ họ.*

<table>
<tr>
<td width="180" align="center" valign="middle">
  <a href="https://useapi.net/docs/articles/google-flow-api-zh?utm_source=flow2api&utm_medium=referral&utm_campaign=flow2api-sponsor">
    <img src="https://useapi.net/assets/images/sponsor/useapi-banner.png" alt="useapi.net" width="150">
  </a>
</td>
<td valign="middle">
  Cảm ơn <strong>useapi.net</strong> đã tài trợ cho dự án! <strong>Một gói đăng ký, mọi API</strong>: useapi.net cung cấp API được lưu trữ sẵn cho chính tài khoản Google của bạn: <strong>Google Flow</strong> (Veo 3.1, <strong>Omni 1.2 Flash</strong> có âm thanh gốc, 3 đến 15 giây, có nối dài kèm giọng nói; Nano Banana Pro), <strong>Google Vids</strong> (video Omni 1.2 Flash 15 giây, video người số hoá biết nói 30 giây tạo từ một tấm ảnh, chuyển văn bản thành giọng nói, <strong>không cần captcha</strong>, hạn mức tách riêng với Flow, dùng cả Flow và Vids trên cùng một tài khoản thì công suất Omni tăng gấp đôi), <strong>Google Flow Music</strong> (bài hát hoàn chỉnh với Lyria 3.5) và <strong>Gemini Notebook</strong> (NotebookLM), cùng <strong>Meta Muse</strong> (muse.ai, dùng được với tài khoản miễn phí). Không cần tự triển khai. Cùng gói đăng ký còn có các API Dreamina, Kling, PixVerse, MiniMax Hailuo, Mureka, Runway, v.v., giá cố định $15 mỗi tháng. <a href="https://useapi.net/docs/articles/gemini-omni-1-2-flash-api-zh?utm_source=flow2api&utm_medium=referral&utm_campaign=flow2api-sponsor">Hướng dẫn Omni 1.2 (tiếng Trung)</a> · <a href="https://useapi.net/docs/articles/google-flow-api-zh?utm_source=flow2api&utm_medium=referral&utm_campaign=flow2api-sponsor">Hướng dẫn Flow (tiếng Trung)</a> · <a href="https://useapi.net/docs/articles/google-vids-api-zh?utm_source=flow2api&utm_medium=referral&utm_campaign=flow2api-sponsor">Hướng dẫn Vids (tiếng Trung)</a> · <a href="https://buy.stripe.com/8x2aEX4Bd8Vh9PMg4qeUU03?client_reference_id=flow2api">Đăng ký</a><br><br>
  Thanks to <strong>useapi.net</strong> for sponsoring this project! <strong>One subscription, every API</strong>: useapi.net runs hosted APIs on your own Google account: <strong>Google Flow</strong> (Veo 3.1, audio-native <strong>Omni 1.2 Flash</strong> at 3 to 15 seconds with extend and voices, Nano Banana Pro), <strong>Google Vids</strong> (Omni 1.2 Flash 15-second videos, 30-second talking avatar videos from a photo, text to speech, <strong>no captcha</strong>, an allowance separate from Flow, so using both on one account roughly doubles your Omni capacity), <strong>Google Flow Music</strong> (full songs with Lyria 3.5), <strong>Gemini Notebook</strong> (NotebookLM) and <strong>Meta Muse</strong> (muse.ai, free plan included). Nothing to self-host. The same flat $15/month also covers Dreamina, Kling, PixVerse, MiniMax, Mureka, Runway and more. <a href="https://useapi.net/docs/articles/gemini-omni-1-2-flash-api?utm_source=flow2api&utm_medium=referral&utm_campaign=flow2api-sponsor">Omni 1.2 guide</a> · <a href="https://useapi.net/docs/api-google-flow-v1?utm_source=flow2api&utm_medium=referral&utm_campaign=flow2api-sponsor">Flow docs</a> · <a href="https://useapi.net/docs/api-google-vids-v1?utm_source=flow2api&utm_medium=referral&utm_campaign=flow2api-sponsor">Vids docs</a> · <a href="https://buy.stripe.com/8x2aEX4Bd8Vh9PMg4qeUU03?client_reference_id=flow2api">Subscribe</a>
</td>
</tr>
</table>

## ✨ Tính năng chính

- 🎨 **Tạo ảnh từ văn bản** / **tạo ảnh từ ảnh**
- 🎬 **Tạo video từ văn bản** / **tạo video từ ảnh**
- 🎞️ **Video theo khung đầu và khung cuối**
- 🔄 **Tự động làm mới Cookie** - Định kỳ làm mới toàn bộ Cookie Google/Flow và kiểm tra phiên đăng nhập, có trình duyệt browser/personal làm phương án dự phòng; khi phiên đăng nhập hết hiệu lực thì phải đồng bộ lại Cookie
- 🌐 **Đăng nhập bằng trình duyệt riêng** - Khi chưa có tài khoản nào, bấm "Thêm tài khoản bằng trình duyệt" ở đầu danh sách, chỉ cần nhập email là tạo được một tài khoản chờ đăng nhập và mở trình duyệt, không cần nhập Cookie trước; tài khoản vẫn bị tắt cho đến khi xác thực thành công. Với tài khoản đã có, bấm "Trình duyệt" trên dòng tài khoản rồi chọn "Mở trình duyệt đăng nhập". Hệ thống dùng Chrome (hoặc Edge) thông thường trên máy đang chạy Flow2API để mở một cửa sổ riêng cho tài khoản, email đã được điền sẵn (nếu phiên của tài khoản còn hiệu lực thì vào thẳng Flow); trong lúc nhập mật khẩu và xác minh, Playwright/CDP không điều khiển trình duyệt, trình duyệt chỉ mở cổng DevTools trên địa chỉ loopback của máy, để hệ thống dùng HTTP thông thường quan sát xem đã có thẻ nào vào Flow chưa. Khi người dùng đăng nhập xong Google/Flow và thẻ đã tới Flow, hệ thống mới kết nối một lần để đọc danh tính tài khoản, phiên Flow và Cookie, sau đó tự đóng cửa sổ và đồng bộ (khoảng 3 giây), chỉ khôi phục tài khoản khi lần đăng nhập tương tác này thành công; nếu bạn tự đóng cửa sổ thì chuyển sang kiểm tra ngầm sau khi đóng. Đặt `FLOW2API_MANUAL_LOGIN_AUTODETECT=0` để tắt cổng DevTools, quay lại cách chỉ đồng bộ sau khi đóng cửa sổ. Mỗi tài khoản dùng một profile lưu lâu dài riêng nên khởi động lại vẫn dùng tiếp được, không phụ thuộc cấu hình dịch vụ captcha. Việc đồng bộ ngầm tuân theo công tắc tự kiểm tra phiên toàn cục, công tắc tự làm mới tài khoản và chu kỳ làm mới của tài khoản; "Dừng đồng bộ trình duyệt" sẽ đóng cửa sổ và giữ lại profile. Khi Google thu hồi phiên hoặc yêu cầu xác minh, vẫn phải đăng nhập tay lại. Máy chủ từ xa cần có môi trường màn hình thao tác được; Docker có thể dùng các cách triển khai có giao diện/màn hình ảo sẵn có.
- 📊 **Hiển thị số dư** - Truy vấn và hiển thị VideoFX Credits theo thời gian thực
- 🚀 **Cân bằng tải** - Xoay vòng nhiều Token và kiểm soát số yêu cầu đồng thời
- 🌐 **Hỗ trợ proxy** - Hỗ trợ proxy HTTP/SOCKS5
- 📱 **Giao diện quản trị Web** - Quản lý Token và cấu hình trực quan
- 🎨 **Hội thoại liên tục khi tạo ảnh**
- 🧩 **Tương thích body yêu cầu chính thức của Gemini** - Hỗ trợ `generateContent` / `streamGenerateContent`, `systemInstruction`, `contents.parts.text/inlineData/fileData`
- ✅ **Định dạng chính thức của Gemini đã được thử ra ảnh thật** - Đã dùng Token thật để xác minh `/models/{model}:generateContent` trả về đúng `candidates[].content.parts[].inlineData` chính thức

Sau khi đăng nhập bằng trình duyệt thủ công xong, hãy đóng tất cả cửa sổ trình duyệt của profile riêng của tài khoản đó, hệ thống mới bắt đầu xác thực và đồng bộ. Cách đăng nhập này chỉ hỗ trợ proxy không có tên người dùng và mật khẩu; proxy có xác thực sẽ trả về thông báo rõ ràng.

## 🚀 Bắt đầu nhanh

### Yêu cầu trước

- Docker và Docker Compose (khuyến nghị)
- Hoặc Python 3.8+

- Vì Flow đã thêm captcha bổ sung, bạn có thể tự chọn giải captcha bằng trình duyệt hoặc dùng dịch vụ giải captcha bên thứ ba:
  - Đăng ký [YesCaptcha](https://yescaptcha.com/i/13Xd8K), lấy API Key rồi điền vào ô `YesCaptcha API 密钥` (khoá API YesCaptcha) trong trang cấu hình hệ thống.
  - Đăng ký [CapSolver](https://dashboard.capsolver.com/passport/register?inviteCode=z95yVf1HvixI), lấy API Key rồi điền vào ô `CapSolver API 密钥` (khoá API CapSolver) trong trang cấu hình hệ thống.
  - Đăng ký [Captcha.run](https://captcha.run/sso?inviter=36179602-dbd1-4227-8ec8-98f8c0170c59), lấy API Key rồi điền vào ô `Captcha.run API 密钥` (khoá API Captcha.run) trong trang cấu hình hệ thống.
  - Đăng ký [2Captcha](https://2captcha.com/auth/register/?from=24953866), lấy API Key rồi điền vào ô `2Captcha API 密钥` (khoá API 2Captcha) trong trang cấu hình hệ thống.
- YesCaptcha cho phép đổi `type` ở trang quản trị: `RecaptchaV3TaskProxyless`, `RecaptchaV3TaskProxylessM1`, `RecaptchaV3TaskProxylessM1S7`, `RecaptchaV3TaskProxylessM1S9`; hiện mặc định khuyến nghị `M1S9`, S7/S9 sẽ buộc gửi `minScore` 0.7/0.9.
- `docker-compose.yml` mặc định nên đi kèm dịch vụ giải captcha bên thứ ba (yescaptcha/captcharun/twocaptcha/capmonster/ezcaptcha/capsolver).
Nếu cần giải captcha có giao diện (browser/personal) trong Docker, hãy dùng `docker-compose.headed.yml` bên dưới.

- Tiện ích trình duyệt tự đẩy phiên đăng nhập Flow mới: [Flow2API-Token-Updater](https://github.com/TheSmallHanCat/Flow2API-Token-Updater).

### Cách 1: Triển khai bằng Docker (khuyến nghị)

#### Chế độ tiêu chuẩn (không dùng proxy)

```bash
# Sao chép dự án
git clone https://github.com/sonle0311/flow2api.git
cd flow2api

# Khởi động dịch vụ
docker-compose up -d

# Xem log
docker-compose logs -f
```

> Lưu ý: Compose đã gắn sẵn `./tmp:/app/tmp`. Nếu đặt thời gian chờ của bộ nhớ đệm là `0`, nghĩa là "không tự hết hạn và xoá"; nếu muốn giữ lại các tệp bộ nhớ đệm sau khi tạo lại container thì cũng cần giữ điểm gắn `tmp` này.

#### Chế độ WARP (dùng proxy)

```bash
# Khởi động bằng proxy WARP
docker-compose -f docker-compose.proxy.yml up -d

# Xem log
docker-compose -f docker-compose.proxy.yml logs -f
```

#### Linux VPS: đăng nhập Chrome thông thường và màn hình noVNC

Đã có sẵn `Dockerfile.vps` và `docker-compose.vps.yml` riêng, dùng Chrome không chạy bằng root, Xvfb và noVNC được xác thực qua phiên quản trị. Lần đầu chạy `bash docker/setup-vps.sh` để tự tạo thông tin đăng nhập ban đầu và dựng bản từ mã nguồn cục bộ. Mặc định chỉ lắng nghe `127.0.0.1:8000` trên chính VPS, truy cập qua SSH tunnel, không cần mở công khai cổng VNC. Chỉ hỗ trợ Linux amd64/x86_64.

Hướng dẫn chi tiết bằng tiếng Việt về triển khai, đăng nhập lần đầu, cập nhật và sao lưu: [Hướng dẫn triển khai VPS](docs/DEPLOY_VPS_VI.md). Cửa sổ Chrome được mở trên VPS; đăng nhập Google/Flow qua "Mở màn hình VPS", đóng cửa sổ profile đó rồi Cookie sẽ được đồng bộ. Đóng thẻ noVNC không làm đóng Chrome.

#### Chế độ Docker giải captcha có giao diện (browser / personal)

> Dùng khi bạn cần màn hình ảo và muốn bật trình duyệt có giao diện để giải captcha ngay trong container.  
> Chế độ này mặc định khởi động `Xvfb + Fluxbox` để hiển thị bên trong container, và đặt `ALLOW_DOCKER_HEADED_CAPTCHA=true`.  
> Chỉ mở cổng ứng dụng, không cung cấp bất kỳ cổng kết nối màn hình từ xa nào.
> Trình duyệt tích hợp `personal` hiện mặc định khởi động ở chế độ có giao diện; nếu cần tạm chuyển về không giao diện, đặt thêm biến môi trường `PERSONAL_BROWSER_HEADLESS=true`.

```bash
# Khởi động chế độ có giao diện (lần đầu nên thêm --build)
docker compose -f docker-compose.headed.yml up -d --build

# Xem log
docker compose -f docker-compose.headed.yml logs -f
```

- Cổng API: `8000`
- Sau khi vào trang quản trị, đặt phương thức captcha thành `browser` hoặc `personal`

### Cách 2: Triển khai cục bộ

```bash
# Sao chép dự án
git clone https://github.com/sonle0311/flow2api.git
cd flow2api

# Tạo môi trường ảo
python -m venv venv

# Kích hoạt môi trường ảo
# Windows
venv\Scripts\activate
# Linux/Mac
source venv/bin/activate

# Cài đặt thư viện
pip install -r requirements.txt

# Khởi động dịch vụ
python main.py
```

### Truy cập lần đầu

Sau khi dịch vụ khởi động, truy cập trang quản trị: **http://localhost:8000**, và hãy đổi mật khẩu ngay sau lần đăng nhập đầu tiên!

- **Tên người dùng**: `admin`
- **Mật khẩu**: `admin`

## 📈 Giám sát

- `GET /health`: kiểm tra sức khoẻ công khai, trả về bản tóm tắt gồm dịch vụ còn sống hay không, số Token đang hoạt động, số Token sắp hết hạn, số Token đã hết hạn, số tài khoản bị tắt do 429, v.v.
- `GET /metrics`: endpoint chỉ số Prometheus
- `GET /api/tokens`: API quản trị, trả về trạng thái Token như `at_expires`, `at_expired`, `at_expiring_within_1h`, `ban_reason`, `consecutive_error_count`

Tài khoản bị quy tắc "lỗi liên tiếp" tự động tắt (số lỗi liên tiếp đạt ngưỡng trong cài đặt quản trị, mặc định 3 lần) sẽ không còn bị khoá vĩnh viễn: `ban_reason` được ghi là `consecutive_errors`, tài khoản nghỉ 30 phút (biến môi trường `FLOW2API_ERROR_BAN_REST_MINUTES`, đặt 0 là không tự khôi phục), sau đó dịch vụ kiểm tra lại phiên đăng nhập rồi tự bật lại và xoá bộ đếm lỗi; nếu lại lỗi liên tiếp thì tiếp tục nghỉ. Tài khoản do bạn tắt thủ công sẽ không bao giờ tự bật lại, còn tài khoản bị tắt do 429 vẫn nghỉ 12 giờ. Kết nối tới Flow bị đặt lại hoặc quá thời gian (lỗi libcurl), kiểm soát rủi ro (`UNUSUAL_ACTIVITY`) và sự cố captcha đều không tính vào lỗi liên tiếp; kiểm soát rủi ro còn khiến tài khoản đó nghỉ ít nhất 5 phút (kích hoạt liên tiếp thì nhân đôi, tối đa 1 giờ).

Prometheus có thể lấy `/metrics` trực tiếp. Nếu triển khai lên Kubernetes, nên chỉ lấy chỉ số bên trong cụm và giới hạn riêng quyền truy cập `/metrics` từ bên ngoài ở lớp Ingress/Gateway.

### Bộ nhớ đệm ảnh đầu vào đã tải lên

Ảnh tham chiếu, khung đầu/khung cuối, ảnh tham chiếu của Veo/Omni đều phải được tải lên Flow trước khi tạo (khoảng 16 giây mỗi ảnh: reCAPTCHA của trình duyệt tài khoản cộng với thời gian truyền). Ảnh có cùng nội dung (SHA-256) trong cùng một tài khoản và cùng một dự án chỉ được tải lên một lần, những lần sau dùng lại media id mà Flow trả về; mỗi tài khoản xoay vòng 4 dự án, nên ảnh mới có thể trượt bộ nhớ đệm tối đa 4 lần cho mỗi tài khoản. Chỉ lưu hàm băm và media id, không lưu ảnh. Khi Flow từ chối media id đã lưu (`code=[5]`), mục đó bị xoá và ảnh được tải lên lại một lần. Trường `performance.upload_cache` trong nhật ký yêu cầu hiển thị số lần trúng, số lần trượt và `stale_evicted`. Đặt `FLOW2API_UPLOAD_CACHE_HOURS=0` để tắt, mặc định lưu 24 giờ.

### Nhật ký yêu cầu

Trang "Nhật ký" của bảng điều khiển quản trị cung cấp: tổng hợp theo khoảng thời gian (số yêu cầu, tỷ lệ thành công, thời gian xử lý trung vị và P95, tỷ lệ trúng bộ nhớ đệm ảnh đầu vào, xu hướng yêu cầu, và phân bố theo tài khoản, model, khoá client), bộ lọc phía máy chủ (trạng thái, tài khoản, model, khoá client, tìm kiếm văn bản gồm cả prompt và thông báo lỗi), phân trang, và phân tích thời gian của từng yêu cầu (chọn tài khoản, tải ảnh đầu vào, Flow tạo, nâng độ phân giải, v.v.). Mỗi dòng nhật ký ghi model, đoạn trích prompt, khoá client đã gửi yêu cầu và ID tác vụ (`/v1/jobs`). API: `GET /api/logs` (lọc, phân trang, tổng số nằm trong header phản hồi `X-Total-Count`), `GET /api/logs/summary`, `GET /api/logs/{id}` (có `timings`).

Nhật ký mặc định được giữ vĩnh viễn. Sau khi đặt "số ngày giữ nhật ký" ở cuối trang nhật ký (hoặc `PUT /api/logs/retention`), nhật ký cũ hơn số ngày đó bị xoá ngay, sau đó dọn dẹp mỗi giờ một lần; 0 nghĩa là giữ vĩnh viễn. Xoá rồi không khôi phục được. Khi nâng cấp, nhật ký cũ sẽ được bổ sung model và prompt dựa trên nội dung yêu cầu đã lưu, còn khoá client và ID tác vụ chỉ xuất hiện ở các nhật ký mới sau khi nâng cấp.

### Nhà cung cấp Muse (tuỳ chọn, mặc định tắt)

Ngoài Flow, cổng có thể chuyển các model tên `muse-*` (`muse-chat`, `muse-spark-*`, `muse-image`, `muse-video`) cho cổng [muse2api](https://github.com/www222fff/muse2api), cổng này điều khiển muse.ai. Đây là một lớp nhà cung cấp độc lập (`src/providers/`): khi tắt (mặc định) các model này không được nhận diện và đường đi của yêu cầu Flow giống hệt trước đây; khi bật, chỉ model `muse-*` rời khỏi đường đi Flow, các model khác không bị ảnh hưởng.

- **Cách kết nối:** muse2api chạy như một tiến trình riêng (mặc định `http://127.0.0.1:18610`), dịch vụ này gọi nó qua HTTP, không dùng chung mã nguồn, trình duyệt hay cấu hình. Điền địa chỉ cổng và API Key ở thẻ Muse trong trang **Cấu hình** (lưu trong bảng `provider_settings`, API không bao giờ trả về khoá; Key là nội dung tệp `data/api_key` trong thư mục muse2api, không phải mật khẩu tự đặt). Khi cổng ở cùng máy, bấm "Dùng key của muse2api trên máy này" là đủ (`POST /api/providers/muse/key-from-file`): dịch vụ đọc tệp đó, lưu và kiểm tra; Key bị cổng từ chối sẽ không được giữ lại, khoá quản trị cũ bị cổng từ chối sẽ bị xoá. Thư mục muse2api được tìm theo thứ tự `FLOW2API_MUSE2API_DIR`, thư mục `muse2api` cạnh dự án, `~/muse2api`, `~/Projects/muse2api`; nếu địa chỉ cổng không phải địa chỉ loopback của máy thì không đọc bất kỳ tệp nào. Sau đó bấm "Kiểm tra kết nối" để kiểm tra kết nối, Key và driver. Driver của muse2api phải là `browser` thì mới thật sự truy cập muse.ai; driver `mock` chỉ trả dữ liệu giả, trang kiểm tra sẽ cảnh báo. Sau khi bật, Studio của bảng điều khiển sẽ có Muse Image và Muse Video trong danh sách model ảnh/video (chọn được tỷ lệ khung hình, video chọn được thời lượng; muse.ai chỉ coi tỷ lệ và thời lượng là gợi ý, không đảm bảo chính xác).
- **Dạng yêu cầu:** giống model media của Flow, đều đi qua `POST /v1/chat/completions` hoặc `POST /v1/jobs` (kèm `Idempotency-Key`). Các model chat như `muse-chat` được chuyển tiếp nguyên trạng (gồm `tools`, `user`, streaming); `muse-image` lấy prompt và ảnh tham chiếu (tối đa 4 ảnh) từ tin nhắn người dùng cuối cùng, có thể kèm `size`, `n`; `muse-video` lấy prompt và ảnh khung đầu, có thể kèm `duration`, `size`, dịch vụ này sẽ thăm dò tác vụ cho đến khi xong. Kết quả là một phản hồi chat chứa liên kết `![Generated Image](...)` hoặc `<video>`; liên kết trỏ tới `/media/muse/{name}` của dịch vụ này nên client không cần truy cập địa chỉ của cổng.
- **Quản lý tài khoản (tài khoản muse.ai ở tab Muse của trang tài khoản):** có thể thêm tài khoản bằng "Đăng nhập bằng Chrome" (cổng mở Chrome trên máy nó đang chạy, đăng nhập xong Cookie phiên được nhập tự động), hoặc dán Cookie (header Cookie, đối tượng `{name: value}` hay tệp xuất JSON của EditThisCookie, bắt buộc có `hatch_sess` và `hatch_native_auth_device`; Cookie thuộc tài khoản đã có sẽ làm mới tài khoản đó). Mỗi tài khoản có thể tắt/bật, đặt lại, gia hạn phiên, xoá; tài khoản hết phiên được đánh dấu `invalid` và cần đăng nhập lại. Chỉ cần đã lưu Key thì dù Muse chưa bật vẫn quản lý được tài khoản trước. API: `POST/PATCH/DELETE /api/providers/muse/accounts[/{id}]`, `POST …/{id}/reset|renew`, `POST/GET/DELETE /api/providers/muse/login`. Cookie chỉ gửi cho cổng, không bao giờ trả về trình duyệt.
- **Quyền và nhật ký:** danh sách model được phép của khoá client cũng áp dụng (`muse-chat`, `muse-*`, `type:image`); yêu cầu được ghi vào cùng một nhật ký yêu cầu, tên thao tác là `muse_chat`/`muse_image`/`muse_video`. Yêu cầu Muse không tính vào sổ credit của Flow và hàng đợi đồng thời của Flow; giới hạn tốc độ và đồng thời của khoá client vẫn có hiệu lực.
- **Hạn chế:** chất lượng, tốc độ và hạn mức phụ thuộc vào muse.ai và muse2api (tài liệu gốc cho biết driver trình duyệt của nó vẫn cần được xác minh với tài khoản thật); dùng tự động hoá web có thể vi phạm điều khoản dịch vụ của muse.ai, bạn tự chịu rủi ro.

### Trang thử model

Truy cập **http://localhost:8000/test** để mở trang thử model tích hợp sẵn, hỗ trợ:

- Duyệt tất cả model khả dụng theo nhóm (tạo ảnh, tạo video từ văn bản/ảnh, video nhiều ảnh, nâng độ phân giải video, v.v.)
- Nhập prompt để thử bằng một cú bấm, hiển thị tiến trình tạo theo kiểu streaming
- Hỗ trợ tải ảnh lên trong các trường hợp tạo ảnh từ ảnh / tạo video từ ảnh
- Xem trực tiếp ảnh hoặc video sau khi tạo xong

## 🌐 Ngôn ngữ giao diện

Trang đăng nhập, trang quản trị và trang thử model đều hỗ trợ **Tiếng Trung giản thể / English / Tiếng Việt**. Dùng bộ chọn ngôn ngữ ở góc trên bên phải để chuyển; lần truy cập đầu tiên sẽ khớp với ngôn ngữ của trình duyệt, sau khi chọn tay thì lựa chọn được lưu trong trình duyệt hiện tại và tiếp tục có hiệu lực khi chuyển trang hoặc truy cập lại. Đổi ngôn ngữ không làm tải lại trang, không xoá biểu mẫu, ảnh đã tải lên hay làm gián đoạn tác vụ đang tạo.

Trang cài đặt của tiện ích mở rộng captcha trên trình duyệt cũng có tiếng Trung, tiếng Anh và tiếng Việt, tuỳ chọn được lưu riêng trong bộ nhớ cục bộ của tiện ích và khi chuyển ngôn ngữ thì cấu hình chưa lưu vẫn được giữ.

Thông báo và lỗi của API quản trị hỗ trợ `Accept-Language: zh-CN` / `Accept-Language: en` / `Accept-Language: vi` (kể cả `vi-VN`), và trả về `Content-Language`. Ngôn ngữ không được hỗ trợ sẽ quay về tiếng Trung giản thể. Thông tin tài khoản, prompt, nội dung được tạo, nội dung gốc của nhật ký và các lỗi không xác định từ upstream được giữ nguyên; kết quả tạo và luồng SSE không đi qua bước dịch.

Các từ điển dịch nằm ở `static/locales/`: `common.json` là văn bản dùng chung, `login.json` / `manage.json` / `test.json` tương ứng với ba trang, `backend.json` tương ứng với thông báo của API. Mỗi từ điển chứa `zh-CN`, `en` và `vi`, dùng văn bản gốc làm khoá thông báo; khi thêm bản dịch mới phải giữ nguyên các ký hiệu giữ chỗ như `{0}`.

Từ điển của tiện ích mở rộng nằm ở `extension/locales.json`.

## 📋 Model được hỗ trợ

### Tạo ảnh

Hiện tại `/v1/models` và `/models` của Gemini công bố hai dòng model ảnh là Nano Banana 2.1 và Nano Banana 2 Lite, tổng cộng 30 biến thể theo tỷ lệ và độ phân giải. Các tên `gemini-3.1-flash-image-*` đã có vẫn được giữ, và gọi tới Nano Banana 2.1 mới (`BELUGA`). Tên Pro cũ `gemini-3.0-pro-image-*` vẫn gọi tới Nano Banana Pro (`GEM_PIX_2`) nhưng không xuất hiện trong danh sách model. Các model Imagen cũ đã ngừng hỗ trợ; khi model không tồn tại thì không quay về các trường upstream cũ.

| Tên công khai hiện tại | Độ phân giải | Tỷ lệ |
|---|---:|---:|
| `gemini-3.1-flash-image-landscape` | Mặc định | Ngang |
| `gemini-3.1-flash-image-portrait` | Mặc định | Dọc |
| `gemini-3.1-flash-image-square` | Mặc định | Vuông |
| `gemini-3.1-flash-image-four-three` | Mặc định | Ngang 4:3 |
| `gemini-3.1-flash-image-three-four` | Mặc định | Dọc 3:4 |
| `gemini-3.1-flash-image-landscape-2k` | 2K | Ngang |
| `gemini-3.1-flash-image-portrait-2k` | 2K | Dọc |
| `gemini-3.1-flash-image-square-2k` | 2K | Vuông |
| `gemini-3.1-flash-image-four-three-2k` | 2K | Ngang 4:3 |
| `gemini-3.1-flash-image-three-four-2k` | 2K | Dọc 3:4 |
| `gemini-3.1-flash-image-landscape-4k` | 4K | Ngang |
| `gemini-3.1-flash-image-portrait-4k` | 4K | Dọc |
| `gemini-3.1-flash-image-square-4k` | 4K | Vuông |
| `gemini-3.1-flash-image-four-three-4k` | 4K | Ngang 4:3 |
| `gemini-3.1-flash-image-three-four-4k` | 4K | Dọc 3:4 |

Nano Banana 2 Lite dùng `gemini-3.1-flash-lite-image-*`, hậu tố tỷ lệ và độ phân giải giống bảng trên, ví dụ `gemini-3.1-flash-lite-image-landscape`, `gemini-3.1-flash-lite-image-portrait-2k`, `gemini-3.1-flash-lite-image-square-4k`. Cũng hỗ trợ tên rút gọn `gemini-3.1-flash-lite-image` đi kèm các tham số `aspectRatio` / `imageSize`.

Các biến thể 2K/4K được tạo bằng cách phóng to chất lượng cao sau khi tạo, không có nghĩa là Lite xuất trực tiếp các độ phân giải này. Chương trình chính gửi rõ ràng model, tỷ lệ và ảnh tham chiếu qua RPC ảnh; giải captcha bằng trình duyệt và bằng dịch vụ bên thứ ba đều chỉ cung cấp captcha. Chế độ `browser` / `personal` không cần khoá của dịch vụ giải captcha bên thứ ba; các yêu cầu tạo ảnh, tải lên, phóng to và video lấy captcha theo action cần thiết. Lite sẽ không tự động chuyển sang model ảnh khác.

### Tạo video

Hiện tại `/v1/models` và `/models` của Gemini chỉ công bố các dòng model hiện hành của Flow. Các tên model cũ có dấu gạch dưới vẫn tương thích nhưng không còn xuất hiện trong danh sách model.

| Tên công khai hiện tại | Dòng model upstream | Khả năng |
|---|---|---|
| `veo-3.1-lite` / `veo-3.1-fast` / `veo-3.1-quality` / `omni-1.2-flash` | Model mặc định hiện tại | Tạo video ngang 8 giây từ văn bản |
| `veo-3.1-lite-{4,6,8}s-{landscape,portrait}` | Veo 3.1 - Lite | Tạo video từ văn bản |
| `veo-3.1-lite-lower-priority[-i2v|-r2v]-{4,6,8}s-{landscape,portrait}` | Veo 3.1 - Lite [Lower Priority] (`*_low_priority`, bảng model của Flow không có giá credit; đo thực tế 4 lần tạo số dư không đổi, mất 49–149 giây) | Video từ văn bản / từ ảnh / từ ảnh tham chiếu |
| `veo-3.1-fast-{4,6,8}s-{landscape,portrait}` | Veo 3.1 - Fast | Tạo video từ văn bản |
| `veo-3.1-quality-{4,6,8}s-{landscape,portrait}` | Veo 3.1 - Quality | Tạo video từ văn bản |
| `omni-1.2-flash-{3..15}s-{landscape,portrait}` | Omni 1.2 Flash (`macaron_cookie`) | Video từ văn bản / từ ảnh tham chiếu |
| `omni-1.2-flash[-360p]-i2v-{3..15}s-{landscape,portrait}` | Omni 1.2 Flash Frames (`macaron_cookie_i2v[_fl]_Ns`) | Tạo video từ khung đầu hoặc từ khung đầu và khung cuối (khung đầu và cuối chỉ có ở 3–10 giây, 11–15 giây chỉ nhận khung đầu; 360p tốn 1/3 credit) |
| `omni-1.1-flash-{4,6,8,10}s-{landscape,portrait}` | Omni 1.1 Flash (`abra`, upstream ngừng ngày 2026-12-05) | Video từ văn bản / từ ảnh tham chiếu |
| `veo-3.1-{lite,fast,quality}-i2v-{4,6}s-{landscape,portrait}` | Veo 3.1 | Video từ khung đầu / khung đầu và khung cuối |
| `veo-3.1-{lite,fast}-r2v-8s-{landscape,portrait}` | Veo 3.1 | Video từ nhiều ảnh tham chiếu |
| `omni-1.2-flash-extend-{3..10}s-{landscape,portrait}` | Omni 1.2 Flash (`macaron_cookie_extend_Ns`) | Nối dài video (thêm N giây, 720p) |
| `omni-1.2-flash-edit-{3..15}s-{landscape,portrait}` | Omni 1.2 Flash (`macaron_cookie_edit`) | Sửa video (viết lại toàn bộ video, 720p) |

Dấu ngoặc nhọn trong bảng nghĩa là chọn một trong các giá trị. Ví dụ `veo-3.1-fast-{4,6,8}s-{landscape,portrait}` gồm các tổ hợp 4/6/8 giây với ngang/dọc.

#### Omni 1.2 Flash

`Omni 1.2 Flash` là model video mặc định hiện tại của Flow (đo thực tế ngày 2026-11-08), hỗ trợ cả tạo video từ văn bản và video từ ảnh tham chiếu. Bên gọi dùng cùng một bộ tên model, dịch vụ tự chọn chế độ tạo tuỳ theo yêu cầu có chứa ảnh hay không:

- `omni-1.2-flash` là bí danh mặc định của `omni-1.2-flash-8s-landscape`.
- Tên model đầy đủ là `omni-1.2-flash-{3..15}s-{landscape,portrait}`, có thể chọn 3–15 giây và hướng ngang hoặc dọc, ví dụ `omni-1.2-flash-15s-landscape`.
- Tài khoản không có gói đăng ký hỗ trợ 3–10 giây; 11–15 giây (cả ngang lẫn dọc) cần gói Google AI Plus, Pro hoặc Ultra, xem [phạm vi hỗ trợ chính thức của Flow](https://support.google.com/flow/answer/16352836?hl=en).
- Chỉ truyền văn bản thì dùng chế độ tạo video từ văn bản; truyền 1–3 ảnh `image_url` thì dùng chế độ video từ ảnh tham chiếu.
- Thời lượng và hướng khung hình được chỉ định bằng tên model, không cần truyền thêm tham số cùng tên.
- Thế hệ trước `omni-1.1-flash` (`abra`) đã được upstream đánh dấu ngừng ngày 2026-12-05, trước thời điểm đó vẫn gọi được.

Ví dụ yêu cầu video từ ảnh tham chiếu:

```json
{
  "model": "omni-1.2-flash-8s-landscape",
  "messages": [
    {
      "role": "user",
      "content": [
        { "type": "text", "text": "Cho nhân vật trong khung hình xoay người tự nhiên và nhìn vào camera" },
        {
          "type": "image_url",
          "image_url": {
            "url": "data:image/jpeg;base64,<base64_anh_tham_chieu>"
          }
        }
      ]
    }
  ],
  "stream": true
}
```

#### Tên cũ vẫn dùng được: tạo video từ văn bản (T2V - Text to Video)
⚠️ **Không hỗ trợ tải ảnh lên**

| Tên model | Mô tả | Hướng |
|---------|---------|--------|
| `veo_3_1_t2v_fast_portrait` | Tạo video từ văn bản | Dọc |
| `veo_3_1_t2v_fast_landscape` | Tạo video từ văn bản | Ngang |
| `veo_3_1_t2v_fast_portrait_ultra` | Tạo video từ văn bản | Dọc |
| `veo_3_1_t2v_fast_ultra` | Tạo video từ văn bản | Ngang |
| `veo_3_1_t2v_fast_portrait_ultra_relaxed` | Tạo video từ văn bản | Dọc |
| `veo_3_1_t2v_fast_ultra_relaxed` | Tạo video từ văn bản | Ngang |
| `veo_3_1_t2v_portrait` | Tạo video từ văn bản | Dọc |
| `veo_3_1_t2v_landscape` | Tạo video từ văn bản | Ngang |
| `veo_3_1_t2v_landscape_4s` | Tạo video từ văn bản 4 giây | Ngang |
| `veo_3_1_t2v_portrait_4s` | Tạo video từ văn bản 4 giây | Dọc |
| `veo_3_1_t2v_landscape_6s` | Tạo video từ văn bản 6 giây | Ngang |
| `veo_3_1_t2v_portrait_6s` | Tạo video từ văn bản 6 giây | Dọc |
| `veo_3_1_t2v_fast_landscape_4s` | Tạo video từ văn bản Fast 4 giây | Ngang |
| `veo_3_1_t2v_fast_portrait_4s` | Tạo video từ văn bản Fast 4 giây | Dọc |
| `veo_3_1_t2v_fast_landscape_6s` | Tạo video từ văn bản Fast 6 giây | Ngang |
| `veo_3_1_t2v_fast_portrait_6s` | Tạo video từ văn bản Fast 6 giây | Dọc |
| `veo_3_1_t2v_lite_portrait` | Tạo video từ văn bản Lite | Dọc |
| `veo_3_1_t2v_lite_landscape` | Tạo video từ văn bản Lite | Ngang |
| `veo_3_1_t2v_lite_4s_portrait` | Tạo video từ văn bản Lite 4 giây | Dọc |
| `veo_3_1_t2v_lite_4s_landscape` | Tạo video từ văn bản Lite 4 giây | Ngang |
| `veo_3_1_t2v_lite_6s_portrait` | Tạo video từ văn bản Lite 6 giây | Dọc |
| `veo_3_1_t2v_lite_6s_landscape` | Tạo video từ văn bản Lite 6 giây | Ngang |

#### Tên cũ vẫn dùng được: model khung đầu và khung cuối (I2V - Image to Video)
📸 **Hỗ trợ 1-2 ảnh: 1 ảnh làm khung đầu, 2 ảnh làm khung đầu và khung cuối**

> 💡 **Tự động thích ứng**: hệ thống tự chọn model_key tương ứng theo số lượng ảnh
> - **Chế độ một khung** (1 ảnh): dùng khung đầu để tạo video
> - **Chế độ hai khung** (2 ảnh): dùng khung đầu + khung cuối để tạo video chuyển cảnh
> - `veo_3_1_i2v_lite_*` chỉ hỗ trợ **1 ảnh** khung đầu
> - `veo_3_1_interpolation_lite_*` chỉ hỗ trợ **2 ảnh** khung đầu và khung cuối

| Tên model | Mô tả | Hướng |
|---------|---------|--------|
| `veo_3_1_i2v_s_fast_portrait_fl` | Tạo video từ ảnh | Dọc |
| `veo_3_1_i2v_s_fast_fl` | Tạo video từ ảnh | Ngang |
| `veo_3_1_i2v_s_fast_portrait_ultra_fl` | Tạo video từ ảnh | Dọc |
| `veo_3_1_i2v_s_fast_ultra_fl` | Tạo video từ ảnh | Ngang |
| `veo_3_1_i2v_s_fast_portrait_ultra_relaxed` | Tạo video từ ảnh | Dọc |
| `veo_3_1_i2v_s_fast_ultra_relaxed` | Tạo video từ ảnh | Ngang |
| `veo_3_1_i2v_s_portrait` | Tạo video từ ảnh | Dọc |
| `veo_3_1_i2v_s_landscape` | Tạo video từ ảnh | Ngang |
| `veo_3_1_i2v_s_landscape_4s` | Tạo video từ ảnh 4 giây | Ngang |
| `veo_3_1_i2v_s_portrait_4s` | Tạo video từ ảnh 4 giây | Dọc |
| `veo_3_1_i2v_s_landscape_6s` | Tạo video từ ảnh 6 giây | Ngang |
| `veo_3_1_i2v_s_portrait_6s` | Tạo video từ ảnh 6 giây | Dọc |
| `veo_3_1_i2v_s_fast_landscape_4s_fl` | Tạo video từ ảnh Fast 4 giây | Ngang |
| `veo_3_1_i2v_s_fast_portrait_4s_fl` | Tạo video từ ảnh Fast 4 giây | Dọc |
| `veo_3_1_i2v_s_fast_landscape_6s_fl` | Tạo video từ ảnh Fast 6 giây | Ngang |
| `veo_3_1_i2v_s_fast_portrait_6s_fl` | Tạo video từ ảnh Fast 6 giây | Dọc |
| `veo_3_1_i2v_lite_portrait` | Tạo video từ ảnh Lite (chỉ khung đầu) | Dọc |
| `veo_3_1_i2v_lite_landscape` | Tạo video từ ảnh Lite (chỉ khung đầu) | Ngang |
| `veo_3_1_i2v_lite_4s_portrait` | Tạo video từ ảnh Lite 4 giây (chỉ khung đầu) | Dọc |
| `veo_3_1_i2v_lite_4s_landscape` | Tạo video từ ảnh Lite 4 giây (chỉ khung đầu) | Ngang |
| `veo_3_1_i2v_lite_6s_portrait` | Tạo video từ ảnh Lite 6 giây (chỉ khung đầu) | Dọc |
| `veo_3_1_i2v_lite_6s_landscape` | Tạo video từ ảnh Lite 6 giây (chỉ khung đầu) | Ngang |
| `veo_3_1_interpolation_lite_portrait` | Tạo video từ ảnh Lite (chuyển cảnh khung đầu-cuối) | Dọc |
| `veo_3_1_interpolation_lite_landscape` | Tạo video từ ảnh Lite (chuyển cảnh khung đầu-cuối) | Ngang |
| `veo_3_1_interpolation_lite_4s_portrait` | Tạo video từ ảnh Lite 4 giây (chuyển cảnh khung đầu-cuối) | Dọc |
| `veo_3_1_interpolation_lite_4s_landscape` | Tạo video từ ảnh Lite 4 giây (chuyển cảnh khung đầu-cuối) | Ngang |
| `veo_3_1_interpolation_lite_6s_portrait` | Tạo video từ ảnh Lite 6 giây (chuyển cảnh khung đầu-cuối) | Dọc |
| `veo_3_1_interpolation_lite_6s_landscape` | Tạo video từ ảnh Lite 6 giây (chuyển cảnh khung đầu-cuối) | Ngang |

#### Tên cũ vẫn dùng được: tạo video từ nhiều ảnh (R2V - Reference Images to Video)
🖼️ **Hỗ trợ nhiều ảnh**

> **Cập nhật 2026-03-06**
>
> - Đã đồng bộ body yêu cầu video `R2V` mới của upstream
> - `textInput` đã chuyển sang `structuredPrompt.parts`
> - Cấp cao nhất thêm `mediaGenerationContext.batchId`
> - Cấp cao nhất thêm `useV2ModelConfig: true`
> - Các model `R2V` ngang / dọc dùng chung một body yêu cầu mới
> - `videoModelKey` upstream của `R2V` ngang đã chuyển sang dạng `*_landscape`
> - Theo giao thức upstream hiện tại, `referenceImages` hiện truyền tối đa **3 ảnh**

| Tên model | Mô tả | Hướng |
|---------|---------|--------|
| `veo_3_1_r2v_fast_portrait` | Tạo video từ ảnh | Dọc |
| `veo_3_1_r2v_fast_landscape` | Tạo video từ ảnh | Ngang |
| `veo_3_1_r2v_fast_portrait_ultra` | Tạo video từ ảnh | Dọc |
| `veo_3_1_r2v_fast_landscape_ultra` | Tạo video từ ảnh | Ngang |
| `veo_3_1_r2v_fast_portrait_ultra_relaxed` | Tạo video từ ảnh | Dọc |
| `veo_3_1_r2v_fast_landscape_ultra_relaxed` | Tạo video từ ảnh | Ngang |

#### Tên cũ vẫn dùng được: model nâng độ phân giải video (Upsample)

Các model này không gọi trực tiếp khoá upsampler của upstream, mà trước hết dùng model Veo 3.1 thông thường tương ứng để tạo video, rồi gửi yêu cầu nâng lên 1080P/4K.

| Tên model | Mô tả | Đầu ra |
|---------|---------|--------|
| `veo_3_1_t2v_landscape_4k` | Nâng độ phân giải video từ văn bản | 4K |
| `veo_3_1_t2v_portrait_4k` | Nâng độ phân giải video từ văn bản | 4K |
| `veo_3_1_t2v_landscape_1080p` | Nâng độ phân giải video từ văn bản | 1080P |
| `veo_3_1_t2v_portrait_1080p` | Nâng độ phân giải video từ văn bản | 1080P |
| `veo_3_1_t2v_landscape_4s_4k` | Nâng độ phân giải video từ văn bản 4 giây | 4K |
| `veo_3_1_t2v_portrait_4s_4k` | Nâng độ phân giải video từ văn bản 4 giây | 4K |
| `veo_3_1_t2v_landscape_4s_1080p` | Nâng độ phân giải video từ văn bản 4 giây | 1080P |
| `veo_3_1_t2v_portrait_4s_1080p` | Nâng độ phân giải video từ văn bản 4 giây | 1080P |
| `veo_3_1_t2v_landscape_6s_4k` | Nâng độ phân giải video từ văn bản 6 giây | 4K |
| `veo_3_1_t2v_portrait_6s_4k` | Nâng độ phân giải video từ văn bản 6 giây | 4K |
| `veo_3_1_t2v_landscape_6s_1080p` | Nâng độ phân giải video từ văn bản 6 giây | 1080P |
| `veo_3_1_t2v_portrait_6s_1080p` | Nâng độ phân giải video từ văn bản 6 giây | 1080P |
| `veo_3_1_t2v_fast_portrait_4k` | Nâng độ phân giải video từ văn bản | 4K |
| `veo_3_1_t2v_fast_4k` | Nâng độ phân giải video từ văn bản | 4K |
| `veo_3_1_t2v_fast_portrait_ultra_4k` | Nâng độ phân giải video từ văn bản | 4K |
| `veo_3_1_t2v_fast_ultra_4k` | Nâng độ phân giải video từ văn bản | 4K |
| `veo_3_1_t2v_fast_portrait_1080p` | Nâng độ phân giải video từ văn bản | 1080P |
| `veo_3_1_t2v_fast_1080p` | Nâng độ phân giải video từ văn bản | 1080P |
| `veo_3_1_t2v_fast_portrait_ultra_1080p` | Nâng độ phân giải video từ văn bản | 1080P |
| `veo_3_1_t2v_fast_ultra_1080p` | Nâng độ phân giải video từ văn bản | 1080P |
| `veo_3_1_i2v_s_fast_portrait_ultra_fl_4k` | Nâng độ phân giải video từ ảnh | 4K |
| `veo_3_1_i2v_s_fast_ultra_fl_4k` | Nâng độ phân giải video từ ảnh | 4K |
| `veo_3_1_i2v_s_fast_portrait_ultra_fl_1080p` | Nâng độ phân giải video từ ảnh | 1080P |
| `veo_3_1_i2v_s_fast_ultra_fl_1080p` | Nâng độ phân giải video từ ảnh | 1080P |
| `veo_3_1_i2v_s_landscape_4k` | Nâng độ phân giải video từ ảnh | 4K |
| `veo_3_1_i2v_s_portrait_4k` | Nâng độ phân giải video từ ảnh | 4K |
| `veo_3_1_i2v_s_landscape_1080p` | Nâng độ phân giải video từ ảnh | 1080P |
| `veo_3_1_i2v_s_portrait_1080p` | Nâng độ phân giải video từ ảnh | 1080P |
| `veo_3_1_i2v_s_landscape_4s_4k` | Nâng độ phân giải video từ ảnh 4 giây | 4K |
| `veo_3_1_i2v_s_portrait_4s_4k` | Nâng độ phân giải video từ ảnh 4 giây | 4K |
| `veo_3_1_i2v_s_landscape_4s_1080p` | Nâng độ phân giải video từ ảnh 4 giây | 1080P |
| `veo_3_1_i2v_s_portrait_4s_1080p` | Nâng độ phân giải video từ ảnh 4 giây | 1080P |
| `veo_3_1_i2v_s_landscape_6s_4k` | Nâng độ phân giải video từ ảnh 6 giây | 4K |
| `veo_3_1_i2v_s_portrait_6s_4k` | Nâng độ phân giải video từ ảnh 6 giây | 4K |
| `veo_3_1_i2v_s_landscape_6s_1080p` | Nâng độ phân giải video từ ảnh 6 giây | 1080P |
| `veo_3_1_i2v_s_portrait_6s_1080p` | Nâng độ phân giải video từ ảnh 6 giây | 1080P |
| `veo_3_1_r2v_fast_portrait_ultra_4k` | Nâng độ phân giải video nhiều ảnh | 4K |
| `veo_3_1_r2v_fast_landscape_ultra_4k` | Nâng độ phân giải video nhiều ảnh | 4K |
| `veo_3_1_r2v_fast_portrait_ultra_1080p` | Nâng độ phân giải video nhiều ảnh | 1080P |
| `veo_3_1_r2v_fast_landscape_ultra_1080p` | Nâng độ phân giải video nhiều ảnh | 1080P |

## 📡 Ví dụ sử dụng API (cần dùng streaming)

> Ngoài các ví dụ `OpenAI-compatible` bên dưới, dịch vụ cũng hỗ trợ định dạng chính thức của Gemini:
> - `POST /v1beta/models/{model}:generateContent`
> - `POST /models/{model}:generateContent`
> - `POST /v1beta/models/{model}:streamGenerateContent`
> - `POST /models/{model}:streamGenerateContent`
>
> Định dạng chính thức của Gemini hỗ trợ các cách xác thực sau:
> - `Authorization: Bearer <api_key>`
> - `x-goog-api-key: <api_key>`
> - `?key=<api_key>`
>
> Body yêu cầu ảnh chính thức của Gemini đã được hỗ trợ:
> - `systemInstruction`
> - `contents[].parts[].text`
> - `contents[].parts[].inlineData`
> - `contents[].parts[].fileData.fileUri`
> - `generationConfig.responseModalities`
> - `generationConfig.imageConfig.aspectRatio`
> - `generationConfig.imageConfig.imageSize`

### Gemini chính thức generateContent (tạo ảnh từ văn bản)

> Đã thử thực tế thành công bằng Token thật.
> Nếu cần trả về dạng streaming, thay đường dẫn bằng `:streamGenerateContent?alt=sse`.

```bash
curl -X POST "http://localhost:8000/models/gemini-3.1-flash-image:generateContent" \
  -H "x-goog-api-key: han1234" \
  -H "Content-Type: application/json" \
  -d '{
    "systemInstruction": {
      "parts": [
        {
          "text": "Return an image only."
        }
      ]
    },
    "contents": [
      {
        "role": "user",
        "parts": [
          {
            "text": "Một quả táo đỏ đặt trên bàn gỗ, ánh sáng studio, nền tối giản"
          }
        ]
      }
    ],
    "generationConfig": {
      "responseModalities": ["IMAGE"],
      "imageConfig": {
        "aspectRatio": "1:1",
        "imageSize": "1K"
      }
    }
  }'
```

### Tạo ảnh từ văn bản

```bash
curl -X POST "http://localhost:8000/v1/chat/completions" \
  -H "Authorization: Bearer han1234" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "gemini-3.1-flash-image-landscape",
    "messages": [
      {
        "role": "user",
        "content": "Một chú mèo dễ thương đang chơi trong khu vườn"
      }
    ],
    "stream": true
  }'
```

### Tạo ảnh từ ảnh

```bash
curl -X POST "http://localhost:8000/v1/chat/completions" \
  -H "Authorization: Bearer han1234" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "gemini-3.1-flash-image-landscape",
    "messages": [
      {
        "role": "user",
        "content": [
          {
            "type": "text",
            "text": "Biến bức ảnh này thành phong cách tranh màu nước"
          },
          {
            "type": "image_url",
            "image_url": {
              "url": "data:image/jpeg;base64,<base64_encoded_image>"
            }
          }
        ]
      }
    ],
    "stream": true
  }'
```

### Tạo video từ văn bản

```bash
curl -X POST "http://localhost:8000/v1/chat/completions" \
  -H "Authorization: Bearer han1234" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "veo-3.1-fast-8s-landscape",
    "messages": [
      {
        "role": "user",
        "content": "Một chú mèo con đuổi bướm trên bãi cỏ"
      }
    ],
    "stream": true
  }'
```

### Tạo video từ khung đầu và khung cuối

```bash
curl -X POST "http://localhost:8000/v1/chat/completions" \
  -H "Authorization: Bearer han1234" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "veo-3.1-fast-i2v-4s-landscape",
    "messages": [
      {
        "role": "user",
        "content": [
          {
            "type": "text",
            "text": "Chuyển cảnh từ ảnh thứ nhất sang ảnh thứ hai"
          },
          {
            "type": "image_url",
            "image_url": {
              "url": "data:image/jpeg;base64,<base64_khung_dau>"
            }
          },
          {
            "type": "image_url",
            "image_url": {
              "url": "data:image/jpeg;base64,<base64_khung_cuoi>"
            }
          }
        ]
      }
    ],
    "stream": true
  }'
```

### Tạo video từ nhiều ảnh

> `R2V` sẽ được máy chủ tự ghép thành body yêu cầu video phiên bản mới, bên gọi vẫn dùng đầu vào tương thích OpenAI như bình thường.
> Máy chủ tự ánh xạ `R2V` ngang sang khoá model upstream `*_landscape` mới nhất.
> Hiện truyền tối đa **3 ảnh tham chiếu**.

```bash
curl -X POST "http://localhost:8000/v1/chat/completions" \
  -H "Authorization: Bearer han1234" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "veo-3.1-fast-r2v-8s-portrait",
    "messages": [
      {
        "role": "user",
        "content": [
          {
            "type": "text",
            "text": "Dựa trên nhân vật và bối cảnh của ba ảnh tham chiếu, tạo một video dọc với chuyển động camera tiến lại gần mượt mà"
          },
          {
            "type": "image_url",
            "image_url": {
              "url": "data:image/jpeg;base64,<base64_anh_tham_chieu_1>"
            }
          },
          {
            "type": "image_url",
            "image_url": {
              "url": "data:image/jpeg;base64,<base64_anh_tham_chieu_2>"
            }
          },
          {
            "type": "image_url",
            "image_url": {
              "url": "data:image/jpeg;base64,<base64_anh_tham_chieu_3>"
            }
          }
        ]
      }
    ],
    "stream": true
  }'
```

---

## 📄 Giấy phép

Dự án này dùng giấy phép MIT. Xem chi tiết trong tệp [LICENSE](LICENSE).

---

## 🙏 Ghi công

- [TheSmallHanCat/flow2api](https://github.com/TheSmallHanCat/flow2api): dự án gốc mà bản này phát triển từ đó (MIT)
- [PearNoDec](https://github.com/PearNoDec) cung cấp giải pháp captcha YesCaptcha
- [raomaiping](https://github.com/raomaiping) cung cấp giải pháp giải captcha không giao diện
- Các tác giả của [muse2api](https://github.com/www222fff/muse2api), cổng mà phần Muse gọi tới

Cảm ơn sự ủng hộ của tất cả những người đóng góp và người dùng!

---

## 📞 Liên hệ

- Issue của bản này: [sonle0311/flow2api](https://github.com/sonle0311/flow2api/issues)
- Issue của dự án gốc: [TheSmallHanCat/flow2api](https://github.com/TheSmallHanCat/flow2api/issues)

---

**⭐ Nếu dự án này hữu ích với bạn, hãy tặng một Star nhé!**

## Star History

[![Star History Chart](https://star-history.dera.page/svg?repos=sonle0311/flow2api&type=date&legend=top-left)](https://star-history.dera.page/#sonle0311/flow2api&type=date&legend=top-left)
