# Flow2API

<div align="center">

[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/fastapi-0.119.0-green.svg)](https://fastapi.tiangolo.com/)
[![Docker](https://img.shields.io/badge/docker-supported-blue.svg)](https://www.docker.com/)

**一个功能完整的 OpenAI 兼容 API 服务，为 Flow 提供统一的接口**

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
  感谢 <strong>useapi.net</strong> 赞助了本项目！<strong>一个订阅，全部 API</strong>：useapi.net 为你自己的 Google 账号提供托管 API：<strong>Google Flow</strong>（Veo 3.1、带原生音频的 <strong>Omni 1.2 Flash</strong>，3 到 15 秒，可带音色延长；Nano Banana Pro）、<strong>Google Vids</strong>（Omni 1.2 Flash 15 秒视频，一张照片生成 30 秒会说话的数字人视频，文字转语音，<strong>无需验证码</strong>，额度与 Flow 分开，同一账号同时使用 Flow 和 Vids，Omni 产能约翻倍）、<strong>Google Flow Music</strong>（Lyria 3.5 整首歌曲）和 <strong>Gemini Notebook</strong>（NotebookLM），还有 <strong>Meta Muse</strong>（muse.ai，免费账号可用）。无需自己部署。同一订阅还包含 Dreamina、可灵 Kling、PixVerse、海螺 MiniMax、Mureka、Runway 等 API，每月固定 $15。<a href="https://useapi.net/docs/articles/gemini-omni-1-2-flash-api-zh?utm_source=flow2api&utm_medium=referral&utm_campaign=flow2api-sponsor">Omni 1.2 中文教程</a> · <a href="https://useapi.net/docs/articles/google-flow-api-zh?utm_source=flow2api&utm_medium=referral&utm_campaign=flow2api-sponsor">Flow 中文教程</a> · <a href="https://useapi.net/docs/articles/google-vids-api-zh?utm_source=flow2api&utm_medium=referral&utm_campaign=flow2api-sponsor">Vids 中文教程</a> · <a href="https://buy.stripe.com/8x2aEX4Bd8Vh9PMg4qeUU03?client_reference_id=flow2api">订阅</a><br><br>
  Thanks to <strong>useapi.net</strong> for sponsoring this project! <strong>One subscription, every API</strong>: useapi.net runs hosted APIs on your own Google account: <strong>Google Flow</strong> (Veo 3.1, audio-native <strong>Omni 1.2 Flash</strong> at 3 to 15 seconds with extend and voices, Nano Banana Pro), <strong>Google Vids</strong> (Omni 1.2 Flash 15-second videos, 30-second talking avatar videos from a photo, text to speech, <strong>no captcha</strong>, an allowance separate from Flow, so using both on one account roughly doubles your Omni capacity), <strong>Google Flow Music</strong> (full songs with Lyria 3.5), <strong>Gemini Notebook</strong> (NotebookLM) and <strong>Meta Muse</strong> (muse.ai, free plan included). Nothing to self-host. The same flat $15/month also covers Dreamina, Kling, PixVerse, MiniMax, Mureka, Runway and more. <a href="https://useapi.net/docs/articles/gemini-omni-1-2-flash-api?utm_source=flow2api&utm_medium=referral&utm_campaign=flow2api-sponsor">Omni 1.2 guide</a> · <a href="https://useapi.net/docs/api-google-flow-v1?utm_source=flow2api&utm_medium=referral&utm_campaign=flow2api-sponsor">Flow docs</a> · <a href="https://useapi.net/docs/api-google-vids-v1?utm_source=flow2api&utm_medium=referral&utm_campaign=flow2api-sponsor">Vids docs</a> · <a href="https://buy.stripe.com/8x2aEX4Bd8Vh9PMg4qeUU03?client_reference_id=flow2api">Subscribe</a>
</td>
</tr>
</table>

## ✨ 核心特性

- 🎨 **文生图** / **图生图**
- 🎬 **文生视频** / **图生视频**
- 🎞️ **首尾帧视频**
- 🔄 **Cookie 自动刷新** - 定时刷新完整 Google/Flow Cookie 并验证登录态，支持 browser/personal 浏览器兜底；登录失效后需重新同步 Cookie
- 🌐 **独立浏览器登录** - 尚未添加账号时，点击列表顶部「通过浏览器添加账号」，只需输入邮箱即可创建等待登录的账号并打开浏览器，无需先导入 Cookie；验证成功前账号保持停用。已有账号可在账号行点击「登录浏览器」，再选择「打开浏览器登录」。系统使用普通 Chrome（或 Edge）在运行 Flow2API 的机器上打开独立账号窗口，邮箱已预先填好（该账号的会话仍有效时直接进入 Flow）；输入密码和验证期间不由 Playwright/CDP 连接控制，浏览器只在本机回环地址上开启 DevTools 端口，供系统以普通 HTTP 观察是否已有标签页进入 Flow。用户完成 Google/Flow 登录、标签页到达 Flow 后，系统才连接一次读取账号身份、Flow 会话和 Cookie，随后自动关闭窗口并同步（约 3 秒），仅在此次交互登录成功时恢复账号；自行关闭窗口则回退为关闭后在后台验证。设置 `FLOW2API_MANUAL_LOGIN_AUTODETECT=0` 可关闭 DevTools 端口，恢复为只在关闭窗口后同步。每个账号使用独立的持久化 profile，重启后可继续使用，与验证码服务配置无关。后台同步遵循全局会话自动检查、账号自动刷新开关及账号刷新周期；「停止浏览器同步」关闭窗口并保留 profile。Google 撤销会话或要求验证时，仍需再次手动登录。远程服务器需要可操作的桌面环境；Docker 可使用已有的有头/虚拟显示部署方式。
- 📊 **余额显示** - 实时查询和显示 VideoFX Credits
- 🚀 **负载均衡** - 多 Token 轮询和并发控制
- 🌐 **代理支持** - 支持 HTTP/SOCKS5 代理
- 📱 **Web 管理界面** - 直观的 Token 和配置管理
- 🎨 **图片生成连续对话**
- 🧩 **Gemini 官方请求体兼容** - 支持 `generateContent` / `streamGenerateContent`、`systemInstruction`、`contents.parts.text/inlineData/fileData`
- ✅ **Gemini 官方格式已实测出图** - 已使用真实 Token 验证 `/models/{model}:generateContent` 可正常返回官方 `candidates[].content.parts[].inlineData`

手动浏览器登录完成后，请关闭该账号专用 profile 的全部浏览器窗口，系统才会开始验证和同步。此登录方式仅支持不含用户名和密码的代理；带认证的代理会返回明确提示。

## 🚀 快速开始

### 前置要求

- Docker 和 Docker Compose（推荐）
- 或 Python 3.8+

- 由于 Flow 增加了额外的验证码，你可以自行选择使用浏览器打码或第三方打码：
  - 注册 [YesCaptcha](https://yescaptcha.com/i/13Xd8K) 并获取 API Key，填入系统配置页面的 `YesCaptcha API 密钥`。
  - 注册 [CapSolver](https://dashboard.capsolver.com/passport/register?inviteCode=z95yVf1HvixI) 并获取 API Key，填入系统配置页面的 `CapSolver API 密钥`。
  - 注册 [Captcha.run](https://captcha.run/sso?inviter=36179602-dbd1-4227-8ec8-98f8c0170c59) 并获取 API Key，填入系统配置页面的 `Captcha.run API 密钥`。
  - 注册 [2Captcha](https://2captcha.com/auth/register/?from=24953866) 并获取 API Key，填入系统配置页面的 `2Captcha API 密钥`。
- YesCaptcha 支持在管理页切换 `type`：`RecaptchaV3TaskProxyless`、`RecaptchaV3TaskProxylessM1`、`RecaptchaV3TaskProxylessM1S7`、`RecaptchaV3TaskProxylessM1S9`；当前默认推荐 `M1S9`，S7/S9 会强制提交 `minScore` 0.7/0.9。
- 默认 `docker-compose.yml` 建议搭配第三方打码（yescaptcha/captcharun/twocaptcha/capmonster/ezcaptcha/capsolver）。
如需 Docker 内有头打码（browser/personal），请使用下方 `docker-compose.headed.yml`。

- 自动推送新版 Flow 登录态的浏览器扩展：[Flow2API-Token-Updater](https://github.com/TheSmallHanCat/Flow2API-Token-Updater)。

### 方式一：Docker 部署（推荐）

#### 标准模式（不使用代理）

```bash
# 克隆项目
git clone https://github.com/sonle0311/flow2api.git
cd flow2api

# 启动服务
docker-compose up -d

# 查看日志
docker-compose logs -f
```

> 说明：Compose 已默认挂载 `./tmp:/app/tmp`。如果把缓存超时设为 `0`，语义是“不自动过期删除”；若希望容器重建后仍保留缓存文件，也需要保留这个 `tmp` 挂载。

#### WARP 模式（使用代理）

```bash
# 使用 WARP 代理启动
docker-compose -f docker-compose.proxy.yml up -d

# 查看日志
docker-compose -f docker-compose.proxy.yml logs -f
```

#### Linux VPS：普通 Chrome 登录和 noVNC 桌面

已提供独立的 `Dockerfile.vps` 与 `docker-compose.vps.yml`，使用非 root Chrome、Xvfb 和经管理会话验证的 noVNC。首次运行 `bash docker/setup-vps.sh` 自动生成初始凭据并构建本地代码。默认只监听 VPS 本机 `127.0.0.1:8000`，通过 SSH tunnel 访问，无需公开 VNC 端口。仅支持 Linux amd64/x86_64。

详细越南语部署、首次登录、更新和备份步骤：[VPS 部署指南](docs/DEPLOY_VPS_VI.md)。Chrome 窗口在 VPS 上打开；通过「打开 VPS 桌面」登录 Google/Flow，关闭该 profile 窗口后同步 Cookie。关闭 noVNC 标签页不会关闭 Chrome。

#### Docker 有头打码模式（browser / personal）

> 适用于你有虚拟化桌面需求、希望在容器里启用有头浏览器打码的场景。  
> 该模式默认启动 `Xvfb + Fluxbox` 实现容器内部可视化，并设置 `ALLOW_DOCKER_HEADED_CAPTCHA=true`。  
> 仅开放应用端口，不提供任何远程桌面连接端口。
> `personal` 内置浏览器现在默认按有头模式启动；如需临时切回无头，可额外设置环境变量 `PERSONAL_BROWSER_HEADLESS=true`。

```bash
# 启动有头模式（首次建议带 --build）
docker compose -f docker-compose.headed.yml up -d --build

# 查看日志
docker compose -f docker-compose.headed.yml logs -f
```

- API 端口：`8000`
- 进入管理后台后，将验证码方式设为 `browser` 或 `personal`

### 方式二：本地部署

```bash
# 克隆项目
git clone https://github.com/sonle0311/flow2api.git
cd flow2api

# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
# Windows
venv\Scripts\activate
# Linux/Mac
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt

# 启动服务
python main.py
```

### 首次访问

服务启动后,访问管理后台: **http://localhost:8000**,首次登录后请立即修改密码!

- **用户名**: `admin`
- **密码**: `admin`

## 📈 监控接口

- `GET /health`：公开健康检查，返回服务是否存活、活跃 Token 数、即将过期 Token 数、已过期 Token 数、429 禁用数等摘要
- `GET /metrics`：Prometheus 指标接口
- `GET /api/tokens`：管理接口，返回 `at_expires`、`at_expired`、`at_expiring_within_1h`、`ban_reason`、`consecutive_error_count` 等 Token 状态

账号被“连续错误”规则自动停用（连续错误达到管理设置里的阈值，默认 3 次）后不再永久关闭：`ban_reason` 记为 `consecutive_errors`，休息 30 分钟（环境变量 `FLOW2API_ERROR_BAN_REST_MINUTES`，0 表示不自动恢复）后，服务会先校验其登录态再自动启用，并清零错误计数；再次连续出错会再次休息。手动停用的账号不会被自动启用，429 停用仍休息 12 小时。到 Flow 的连接被重置或超时（libcurl 错误）、风控（`UNUSUAL_ACTIVITY`）、验证码问题都不计入连续错误；风控还会让该账号冷却 5 分钟起（连续触发则加倍，最长 1 小时）。

Prometheus 可直接抓 `/metrics`。如果部署到 Kubernetes，建议只在集群内抓取，并在 Ingress/Gateway 层单独限制 `/metrics` 的外部访问。

### 输入图片上传缓存

参考图、首帧/尾帧、Veo/Omni 参考图在生成前都要上传到 Flow（每张约 16 秒：账号浏览器的 reCAPTCHA 加上传输）。同一账号、同一项目内内容相同（SHA-256）的图片只上传一次，之后复用 Flow 返回的 media id；每个账号有 4 个项目轮换，所以新图片在每个账号最多未命中 4 次。仅保存哈希和 media id，不保存图片。Flow 拒绝缓存的 media id（`code=[5]`）时会删除该条并重新上传一次。请求日志的 `performance.upload_cache` 显示命中数、未命中数和 `stale_evicted`。设置 `FLOW2API_UPLOAD_CACHE_HOURS=0` 可关闭，默认保留 24 小时。

### 请求日志

管理控制台的“日志”页提供：时间范围内的汇总（请求数、成功率、耗时中位数和 P95、输入图缓存命中率、请求趋势，以及按账号、模型、客户端密钥的分布）、服务端筛选（状态、账号、模型、客户端密钥、文本搜索，搜索范围含提示词和错误信息）、分页，以及单条请求的耗时分解（选择账号、上传输入图、Flow 生成、放大等各步骤）。每条日志记录模型、提示词摘录、发起请求的客户端密钥和任务 ID（`/v1/jobs`）。接口：`GET /api/logs`（筛选、分页，总数在响应头 `X-Total-Count`）、`GET /api/logs/summary`、`GET /api/logs/{id}`（含 `timings`）。

日志默认永久保留。在日志页底部设置“日志保留天数”（或 `PUT /api/logs/retention`）后，早于该天数的日志会立即删除，之后每小时清理一次；0 表示永久保留。删除不可恢复。升级时旧日志会根据已保存的请求内容补全模型和提示词，客户端密钥和任务 ID 只会出现在升级之后的新日志中。

### Muse 提供商（可选，默认关闭）

除 Flow 外，网关可以把名为 `muse-*` 的模型（`muse-chat`、`muse-spark-*`、`muse-image`、`muse-video`）转给 [muse2api](https://github.com/www222fff/muse2api) 网关，由它驱动 muse.ai。这是独立的提供商层（`src/providers/`）：关闭时（默认）这些模型不被识别，Flow 的请求路径与之前完全一致；开启后，只有 `muse-*` 模型离开 Flow 路径，其他模型不受影响。

- **接入方式：** muse2api 作为独立进程运行（默认 `http://127.0.0.1:18610`），本服务通过 HTTP 调用它，不共享代码、浏览器或配置。在管理页 **设置** 里的 Muse 卡片填写网关地址和 API Key（保存在表 `provider_settings`，接口从不返回密钥；Key 是 muse2api 目录里 `data/api_key` 文件的内容，不是自己起的密码）。网关在本机时，点“使用本机 muse2api 的 Key”即可（`POST /api/providers/muse/key-from-file`）：服务读取该文件、保存并检查；被网关拒绝的 Key 不会保留，被拒绝的旧管理 Key 会被清除。muse2api 目录按 `FLOW2API_MUSE2API_DIR`、项目旁的 `muse2api`、`~/muse2api`、`~/Projects/muse2api` 的顺序查找，网关地址不是本机回环地址时不会读取任何文件。然后点击“测试连接”检查连通性、Key 和驱动。muse2api 的驱动必须是 `browser` 才会真正访问 muse.ai；`mock` 驱动只返回假数据，测试页会警告。开启后，控制台 Studio 的图片/视频模型里会出现 Muse Image 和 Muse Video（可选画幅，视频可选时长；muse.ai 只把画幅和时长当作提示，不保证精确）。
- **请求形式：** 与 Flow 的媒体模型一致，都走 `POST /v1/chat/completions` 或 `POST /v1/jobs`（带 `Idempotency-Key`）。`muse-chat` 等聊天模型原样转发（含 `tools`、`user`、流式）；`muse-image` 从最后一条用户消息取提示词和参考图（最多 4 张），可带 `size`、`n`；`muse-video` 取提示词和首帧图，可带 `duration`、`size`，由本服务轮询任务直到完成。结果是含 `![Generated Image](...)` 或 `<video>` 链接的聊天回复；链接指向本服务的 `/media/muse/{name}`，客户端无需访问网关地址。
- **账号管理（Token 管理页底部的 muse.ai 账号）：** 可以用“用 Chrome 登录”添加账号（会让网关在其所在机器上打开 Chrome，登录后会话 Cookie 自动导入），也可以粘贴 Cookie 添加（Cookie 请求头、`{name: value}` 对象或 EditThisCookie 的 JSON 导出，必须含 `hatch_sess` 和 `hatch_native_auth_device`；属于已有账号的 Cookie 会刷新该账号）。每个账号可以停用/启用、重置、续期会话、删除；会话过期的账号标为 `invalid`，需要重新登录。只要保存了 Key，即使 Muse 还没开启也能先管理账号。接口：`POST/PATCH/DELETE /api/providers/muse/accounts[/{id}]`、`POST …/{id}/reset|renew`、`POST/GET/DELETE /api/providers/muse/login`。Cookie 只发给网关，从不返回给浏览器。
- **权限与日志：** 客户端 Key 的模型白名单同样适用（`muse-chat`、`muse-*`、`type:image`）；请求写入同一个请求日志，操作名为 `muse_chat`/`muse_image`/`muse_video`。Muse 请求不计入 Flow 的 credit 账本和 Flow 并发队列；客户端 Key 的速率和并发限制仍然生效。
- **局限：** 质量、速度和额度取决于 muse.ai 与 muse2api（上游文档称其浏览器驱动尚需真实账号验证）；使用网页自动化可能违反 muse.ai 的服务条款，风险自负。

### 模型测试页面

访问 **http://localhost:8000/test** 可打开内置的模型测试页面，支持：

- 按分类浏览所有可用模型（图片生成、文/图生视频、多图视频、视频放大等）
- 输入提示词一键测试，流式显示生成进度
- 图生图 / 图生视频场景支持上传图片
- 生成完成后直接预览图片或视频

## 🌐 界面语言 / Interface language

登录页、管理后台和模型测试页均支持 **简体中文 / English / Tiếng Việt**。使用页面右上角的语言选择器切换；首次访问会匹配浏览器语言，手动选择后保存在当前浏览器，跨页面及重新访问时继续生效。切换语言不会刷新页面，也不会清空表单、上传图片或中断生成任务。

The sign-in page, admin console, and model tester support **Simplified Chinese, English, and Vietnamese**. Use the language selector in the top-right corner. The initial language follows your browser, and your selection is saved locally. Switching languages preserves form inputs, uploaded images, and active generation tasks.

浏览器验证码扩展的设置页也提供中文、英文和越南文切换，偏好保存在扩展本地存储中，切换时保留未保存的配置。The captcha extension's settings page also supports all three languages and stores its preference separately, preserving unsaved settings when switching.

管理接口的提示和错误支持 `Accept-Language: zh-CN` / `Accept-Language: en` / `Accept-Language: vi`，并返回 `Content-Language`。未支持的语言回退至简体中文。账号信息、提示词、生成内容、日志原文和未知的上游错误保持原样；生成结果及 SSE 流不会经过翻译。

API messages and errors honor `Accept-Language: zh-CN`, `Accept-Language: en`, or `Accept-Language: vi` (including `vi-VN`) and return `Content-Language`. Unsupported languages fall back to Simplified Chinese. Account data, prompts, generated content, raw logs, and unknown upstream diagnostics remain unchanged. Generation results and SSE streams are passed through unchanged.

翻译词典位于 `static/locales/`：`common.json` 为共享文案，`login.json` / `manage.json` / `test.json` 对应三个页面，`backend.json` 对应 API 提示。每个词典包含 `zh-CN`、`en` 和 `vi`，使用原文作为消息键；新增译文时需保留 `{0}` 等占位符。

Translation catalogs live in `static/locales/`. Each catalog contains `zh-CN`, `en`, and `vi` entries keyed by the source message. Keep interpolation placeholders such as `{0}` unchanged when editing translations.

扩展的词典位于 `extension/locales.json`。The extension catalog is `extension/locales.json`.

## 📋 支持的模型

### 图片生成

当前 `/v1/models` 与 Gemini `/models` 公开 Nano Banana 2.1 和 Nano Banana 2 Lite 两个图片系列，共 30 个比例与分辨率变体。已有 `gemini-3.1-flash-image-*` 名称继续保留，调用新版 Nano Banana 2.1（`BELUGA`）。旧 Pro 名称 `gemini-3.0-pro-image-*` 继续调用 Nano Banana Pro（`GEM_PIX_2`），但不出现在模型列表中。旧 Imagen 模型已停止支持；模型不存在时不会回退到旧上游字段。

| 当前公开名称 | 分辨率 | 比例 |
|---|---:|---:|
| `gemini-3.1-flash-image-landscape` | 默认 | 横屏 |
| `gemini-3.1-flash-image-portrait` | 默认 | 竖屏 |
| `gemini-3.1-flash-image-square` | 默认 | 方图 |
| `gemini-3.1-flash-image-four-three` | 默认 | 横屏 4:3 |
| `gemini-3.1-flash-image-three-four` | 默认 | 竖屏 3:4 |
| `gemini-3.1-flash-image-landscape-2k` | 2K | 横屏 |
| `gemini-3.1-flash-image-portrait-2k` | 2K | 竖屏 |
| `gemini-3.1-flash-image-square-2k` | 2K | 方图 |
| `gemini-3.1-flash-image-four-three-2k` | 2K | 横屏 4:3 |
| `gemini-3.1-flash-image-three-four-2k` | 2K | 竖屏 3:4 |
| `gemini-3.1-flash-image-landscape-4k` | 4K | 横屏 |
| `gemini-3.1-flash-image-portrait-4k` | 4K | 竖屏 |
| `gemini-3.1-flash-image-square-4k` | 4K | 方图 |
| `gemini-3.1-flash-image-four-three-4k` | 4K | 横屏 4:3 |
| `gemini-3.1-flash-image-three-four-4k` | 4K | 竖屏 3:4 |

Nano Banana 2 Lite 使用 `gemini-3.1-flash-lite-image-*`，比例及分辨率后缀与上表一致，例如 `gemini-3.1-flash-lite-image-landscape`、`gemini-3.1-flash-lite-image-portrait-2k`、`gemini-3.1-flash-lite-image-square-4k`。也支持简化名称 `gemini-3.1-flash-lite-image` 搭配 `aspectRatio` / `imageSize` 参数。

2K/4K 变体通过生成后的高清放大实现，不代表 Lite 原生输出这些分辨率。主程序通过图片 RPC 明确提交模型、比例和参考图；浏览器打码与第三方打码均只提供验证码。`browser` / `personal` 模式不需要第三方打码密钥，图片、上传、放大及视频请求按所需 action 获取验证码。Lite 不会自动回退到其他图片模型。

### 视频生成

当前 `/v1/models` 与 Gemini `/models` 只公开 Flow 现行模型族。旧下划线模型名继续兼容，但不再出现在模型列表中。

| 当前公开名称 | 上游模型族 | 能力 |
|---|---|---|
| `veo-3.1-lite` / `veo-3.1-fast` / `veo-3.1-quality` / `omni-1.2-flash` | 当前默认模型 | 8 秒横屏文生视频 |
| `veo-3.1-lite-{4,6,8}s-{landscape,portrait}` | Veo 3.1 - Lite | 文生视频 |
| `veo-3.1-lite-lower-priority[-i2v|-r2v]-{4,6,8}s-{landscape,portrait}` | Veo 3.1 - Lite [Lower Priority]（`*_low_priority`，Flow 模型表中无积分定价；实测 4 次生成余额不变，耗时 49–149 秒） | 文生/图生/参考图视频 |
| `veo-3.1-fast-{4,6,8}s-{landscape,portrait}` | Veo 3.1 - Fast | 文生视频 |
| `veo-3.1-quality-{4,6,8}s-{landscape,portrait}` | Veo 3.1 - Quality | 文生视频 |
| `omni-1.2-flash-{3..15}s-{landscape,portrait}` | Omni 1.2 Flash (`macaron_cookie`) | 文生/参考图视频 |
| `omni-1.2-flash[-360p]-i2v-{3..15}s-{landscape,portrait}` | Omni 1.2 Flash Frames (`macaron_cookie_i2v[_fl]_Ns`) | 首帧或首尾帧生视频（首尾帧 3–10 秒，11–15 秒仅首帧；360p 为 1/3 积分） |
| `omni-1.1-flash-{4,6,8,10}s-{landscape,portrait}` | Omni 1.1 Flash (`abra`，上游 2026-12-05 下线) | 文生/参考图视频 |
| `veo-3.1-{lite,fast,quality}-i2v-{4,6}s-{landscape,portrait}` | Veo 3.1 | 首帧/首尾帧视频 |
| `veo-3.1-{lite,fast}-r2v-8s-{landscape,portrait}` | Veo 3.1 | 多参考图视频 |
| `omni-1.2-flash-extend-{3..10}s-{landscape,portrait}` | Omni 1.2 Flash (`macaron_cookie_extend_Ns`) | 视频续写（追加 N 秒，720p） |
| `omni-1.2-flash-edit-{3..15}s-{landscape,portrait}` | Omni 1.2 Flash (`macaron_cookie_edit`) | 视频编辑（重写整段视频，720p） |

表格中的花括号表示任选其中一个值。例如 `veo-3.1-fast-{4,6,8}s-{landscape,portrait}` 包含 4/6/8 秒与横屏/竖屏组合。

#### Omni 1.2 Flash

`Omni 1.2 Flash` 是 Flow 当前的默认视频模型（2026-11-08 实测抓取），同时支持文生视频和参考图视频。调用方使用同一组模型名，服务会根据请求中是否包含图片自动选择生成模式：

- `omni-1.2-flash` 是 `omni-1.2-flash-8s-landscape` 的默认别名。
- 完整模型名为 `omni-1.2-flash-{3..15}s-{landscape,portrait}`，可选择 3–15 秒以及横屏或竖屏，例如 `omni-1.2-flash-15s-landscape`。
- 无订阅账号支持 3–10 秒；11–15 秒的横屏和竖屏均需要 Google AI Plus、Pro 或 Ultra 订阅，详见 [Flow 官方支持范围](https://support.google.com/flow/answer/16352836?hl=en)。
- 仅传入文本时使用文生视频模式；传入 1–3 张 `image_url` 图片时使用参考图视频模式。
- 时长和画面方向由模型名指定，无需额外传入同名参数。
- 上一代 `omni-1.1-flash`（`abra`）上游已标记 2026-12-05 下线，下线前仍可继续调用。

参考图视频请求示例：

```json
{
  "model": "omni-1.2-flash-8s-landscape",
  "messages": [
    {
      "role": "user",
      "content": [
        { "type": "text", "text": "让画面中的人物自然转身并看向镜头" },
        {
          "type": "image_url",
          "image_url": {
            "url": "data:image/jpeg;base64,<参考图base64>"
          }
        }
      ]
    }
  ],
  "stream": true
}
```

#### 兼容旧名：文生视频 (T2V - Text to Video)
⚠️ **不支持上传图片**

| 模型名称 | 说明| 尺寸 |
|---------|---------|--------|
| `veo_3_1_t2v_fast_portrait` | 文生视频 | 竖屏 |
| `veo_3_1_t2v_fast_landscape` | 文生视频 | 横屏 |
| `veo_3_1_t2v_fast_portrait_ultra` | 文生视频 | 竖屏 |
| `veo_3_1_t2v_fast_ultra` | 文生视频 | 横屏 |
| `veo_3_1_t2v_fast_portrait_ultra_relaxed` | 文生视频 | 竖屏 |
| `veo_3_1_t2v_fast_ultra_relaxed` | 文生视频 | 横屏 |
| `veo_3_1_t2v_portrait` | 文生视频 | 竖屏 |
| `veo_3_1_t2v_landscape` | 文生视频 | 横屏 |
| `veo_3_1_t2v_landscape_4s` | 文生视频 4秒 | 横屏 |
| `veo_3_1_t2v_portrait_4s` | 文生视频 4秒 | 竖屏 |
| `veo_3_1_t2v_landscape_6s` | 文生视频 6秒 | 横屏 |
| `veo_3_1_t2v_portrait_6s` | 文生视频 6秒 | 竖屏 |
| `veo_3_1_t2v_fast_landscape_4s` | 文生视频 Fast 4秒 | 横屏 |
| `veo_3_1_t2v_fast_portrait_4s` | 文生视频 Fast 4秒 | 竖屏 |
| `veo_3_1_t2v_fast_landscape_6s` | 文生视频 Fast 6秒 | 横屏 |
| `veo_3_1_t2v_fast_portrait_6s` | 文生视频 Fast 6秒 | 竖屏 |
| `veo_3_1_t2v_lite_portrait` | 文生视频 Lite | 竖屏 |
| `veo_3_1_t2v_lite_landscape` | 文生视频 Lite | 横屏 |
| `veo_3_1_t2v_lite_4s_portrait` | 文生视频 Lite 4秒 | 竖屏 |
| `veo_3_1_t2v_lite_4s_landscape` | 文生视频 Lite 4秒 | 横屏 |
| `veo_3_1_t2v_lite_6s_portrait` | 文生视频 Lite 6秒 | 竖屏 |
| `veo_3_1_t2v_lite_6s_landscape` | 文生视频 Lite 6秒 | 横屏 |

#### 兼容旧名：首尾帧模型 (I2V - Image to Video)
📸 **支持1-2张图片：1张作为首帧，2张作为首尾帧**

> 💡 **自动适配**：系统会根据图片数量自动选择对应的 model_key
> - **单帧模式**（1张图）：使用首帧生成视频
> - **双帧模式**（2张图）：使用首帧+尾帧生成过渡视频
> - `veo_3_1_i2v_lite_*` 仅支持 **1 张** 首帧图片
> - `veo_3_1_interpolation_lite_*` 仅支持 **2 张** 首尾帧图片

| 模型名称 | 说明| 尺寸 |
|---------|---------|--------|
| `veo_3_1_i2v_s_fast_portrait_fl` | 图生视频 | 竖屏 |
| `veo_3_1_i2v_s_fast_fl` | 图生视频 | 横屏 |
| `veo_3_1_i2v_s_fast_portrait_ultra_fl` | 图生视频 | 竖屏 |
| `veo_3_1_i2v_s_fast_ultra_fl` | 图生视频 | 横屏 |
| `veo_3_1_i2v_s_fast_portrait_ultra_relaxed` | 图生视频 | 竖屏 |
| `veo_3_1_i2v_s_fast_ultra_relaxed` | 图生视频 | 横屏 |
| `veo_3_1_i2v_s_portrait` | 图生视频 | 竖屏 |
| `veo_3_1_i2v_s_landscape` | 图生视频 | 横屏 |
| `veo_3_1_i2v_s_landscape_4s` | 图生视频 4秒 | 横屏 |
| `veo_3_1_i2v_s_portrait_4s` | 图生视频 4秒 | 竖屏 |
| `veo_3_1_i2v_s_landscape_6s` | 图生视频 6秒 | 横屏 |
| `veo_3_1_i2v_s_portrait_6s` | 图生视频 6秒 | 竖屏 |
| `veo_3_1_i2v_s_fast_landscape_4s_fl` | 图生视频 Fast 4秒 | 横屏 |
| `veo_3_1_i2v_s_fast_portrait_4s_fl` | 图生视频 Fast 4秒 | 竖屏 |
| `veo_3_1_i2v_s_fast_landscape_6s_fl` | 图生视频 Fast 6秒 | 横屏 |
| `veo_3_1_i2v_s_fast_portrait_6s_fl` | 图生视频 Fast 6秒 | 竖屏 |
| `veo_3_1_i2v_lite_portrait` | 图生视频 Lite（仅首帧） | 竖屏 |
| `veo_3_1_i2v_lite_landscape` | 图生视频 Lite（仅首帧） | 横屏 |
| `veo_3_1_i2v_lite_4s_portrait` | 图生视频 Lite 4秒（仅首帧） | 竖屏 |
| `veo_3_1_i2v_lite_4s_landscape` | 图生视频 Lite 4秒（仅首帧） | 横屏 |
| `veo_3_1_i2v_lite_6s_portrait` | 图生视频 Lite 6秒（仅首帧） | 竖屏 |
| `veo_3_1_i2v_lite_6s_landscape` | 图生视频 Lite 6秒（仅首帧） | 横屏 |
| `veo_3_1_interpolation_lite_portrait` | 图生视频 Lite（首尾帧过渡） | 竖屏 |
| `veo_3_1_interpolation_lite_landscape` | 图生视频 Lite（首尾帧过渡） | 横屏 |
| `veo_3_1_interpolation_lite_4s_portrait` | 图生视频 Lite 4秒（首尾帧过渡） | 竖屏 |
| `veo_3_1_interpolation_lite_4s_landscape` | 图生视频 Lite 4秒（首尾帧过渡） | 横屏 |
| `veo_3_1_interpolation_lite_6s_portrait` | 图生视频 Lite 6秒（首尾帧过渡） | 竖屏 |
| `veo_3_1_interpolation_lite_6s_landscape` | 图生视频 Lite 6秒（首尾帧过渡） | 横屏 |

#### 兼容旧名：多图生成 (R2V - Reference Images to Video)
🖼️ **支持多张图片**

> **2026-03-06 更新**
>
> - 已同步上游新版 `R2V` 视频请求体
> - `textInput` 已切换为 `structuredPrompt.parts`
> - 顶层新增 `mediaGenerationContext.batchId`
> - 顶层新增 `useV2ModelConfig: true`
> - 横屏 / 竖屏 `R2V` 模型共用同一套新版请求体
> - 横屏 `R2V` 的上游 `videoModelKey` 已切换为 `*_landscape` 形式
> - 根据当前上游协议，`referenceImages` 当前最多传 **3 张**

| 模型名称 | 说明| 尺寸 |
|---------|---------|--------|
| `veo_3_1_r2v_fast_portrait` | 图生视频 | 竖屏 |
| `veo_3_1_r2v_fast_landscape` | 图生视频 | 横屏 |
| `veo_3_1_r2v_fast_portrait_ultra` | 图生视频 | 竖屏 |
| `veo_3_1_r2v_fast_landscape_ultra` | 图生视频 | 横屏 |
| `veo_3_1_r2v_fast_portrait_ultra_relaxed` | 图生视频 | 竖屏 |
| `veo_3_1_r2v_fast_landscape_ultra_relaxed` | 图生视频 | 横屏 |

#### 兼容旧名：视频放大模型 (Upsample)

这些模型不是直接调用上游 upsampler key，而是先用对应的 Veo 3.1 普通模型生成视频，再提交 1080P/4K 放大请求。

| 模型名称 | 说明 | 输出 |
|---------|---------|--------|
| `veo_3_1_t2v_landscape_4k` | 文生视频放大 | 4K |
| `veo_3_1_t2v_portrait_4k` | 文生视频放大 | 4K |
| `veo_3_1_t2v_landscape_1080p` | 文生视频放大 | 1080P |
| `veo_3_1_t2v_portrait_1080p` | 文生视频放大 | 1080P |
| `veo_3_1_t2v_landscape_4s_4k` | 文生视频 4秒放大 | 4K |
| `veo_3_1_t2v_portrait_4s_4k` | 文生视频 4秒放大 | 4K |
| `veo_3_1_t2v_landscape_4s_1080p` | 文生视频 4秒放大 | 1080P |
| `veo_3_1_t2v_portrait_4s_1080p` | 文生视频 4秒放大 | 1080P |
| `veo_3_1_t2v_landscape_6s_4k` | 文生视频 6秒放大 | 4K |
| `veo_3_1_t2v_portrait_6s_4k` | 文生视频 6秒放大 | 4K |
| `veo_3_1_t2v_landscape_6s_1080p` | 文生视频 6秒放大 | 1080P |
| `veo_3_1_t2v_portrait_6s_1080p` | 文生视频 6秒放大 | 1080P |
| `veo_3_1_t2v_fast_portrait_4k` | 文生视频放大 | 4K |
| `veo_3_1_t2v_fast_4k` | 文生视频放大 | 4K |
| `veo_3_1_t2v_fast_portrait_ultra_4k` | 文生视频放大 | 4K |
| `veo_3_1_t2v_fast_ultra_4k` | 文生视频放大 | 4K |
| `veo_3_1_t2v_fast_portrait_1080p` | 文生视频放大 | 1080P |
| `veo_3_1_t2v_fast_1080p` | 文生视频放大 | 1080P |
| `veo_3_1_t2v_fast_portrait_ultra_1080p` | 文生视频放大 | 1080P |
| `veo_3_1_t2v_fast_ultra_1080p` | 文生视频放大 | 1080P |
| `veo_3_1_i2v_s_fast_portrait_ultra_fl_4k` | 图生视频放大 | 4K |
| `veo_3_1_i2v_s_fast_ultra_fl_4k` | 图生视频放大 | 4K |
| `veo_3_1_i2v_s_fast_portrait_ultra_fl_1080p` | 图生视频放大 | 1080P |
| `veo_3_1_i2v_s_fast_ultra_fl_1080p` | 图生视频放大 | 1080P |
| `veo_3_1_i2v_s_landscape_4k` | 图生视频放大 | 4K |
| `veo_3_1_i2v_s_portrait_4k` | 图生视频放大 | 4K |
| `veo_3_1_i2v_s_landscape_1080p` | 图生视频放大 | 1080P |
| `veo_3_1_i2v_s_portrait_1080p` | 图生视频放大 | 1080P |
| `veo_3_1_i2v_s_landscape_4s_4k` | 图生视频 4秒放大 | 4K |
| `veo_3_1_i2v_s_portrait_4s_4k` | 图生视频 4秒放大 | 4K |
| `veo_3_1_i2v_s_landscape_4s_1080p` | 图生视频 4秒放大 | 1080P |
| `veo_3_1_i2v_s_portrait_4s_1080p` | 图生视频 4秒放大 | 1080P |
| `veo_3_1_i2v_s_landscape_6s_4k` | 图生视频 6秒放大 | 4K |
| `veo_3_1_i2v_s_portrait_6s_4k` | 图生视频 6秒放大 | 4K |
| `veo_3_1_i2v_s_landscape_6s_1080p` | 图生视频 6秒放大 | 1080P |
| `veo_3_1_i2v_s_portrait_6s_1080p` | 图生视频 6秒放大 | 1080P |
| `veo_3_1_r2v_fast_portrait_ultra_4k` | 多图视频放大 | 4K |
| `veo_3_1_r2v_fast_landscape_ultra_4k` | 多图视频放大 | 4K |
| `veo_3_1_r2v_fast_portrait_ultra_1080p` | 多图视频放大 | 1080P |
| `veo_3_1_r2v_fast_landscape_ultra_1080p` | 多图视频放大 | 1080P |

## 📡 API 使用示例（需要使用流式）

> 除了下方 `OpenAI-compatible` 示例，服务也支持 Gemini 官方格式：
> - `POST /v1beta/models/{model}:generateContent`
> - `POST /models/{model}:generateContent`
> - `POST /v1beta/models/{model}:streamGenerateContent`
> - `POST /models/{model}:streamGenerateContent`
>
> Gemini 官方格式支持以下认证方式：
> - `Authorization: Bearer <api_key>`
> - `x-goog-api-key: <api_key>`
> - `?key=<api_key>`
>
> Gemini 官方图片请求体已兼容：
> - `systemInstruction`
> - `contents[].parts[].text`
> - `contents[].parts[].inlineData`
> - `contents[].parts[].fileData.fileUri`
> - `generationConfig.responseModalities`
> - `generationConfig.imageConfig.aspectRatio`
> - `generationConfig.imageConfig.imageSize`

### Gemini 官方 generateContent（文生图）

> 已使用真实 Token 实测通过。
> 如需流式返回，可将路径替换为 `:streamGenerateContent?alt=sse`。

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
            "text": "一颗放在木桌上的红苹果，棚拍光线，极简背景"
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

### 文生图

```bash
curl -X POST "http://localhost:8000/v1/chat/completions" \
  -H "Authorization: Bearer han1234" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "gemini-3.1-flash-image-landscape",
    "messages": [
      {
        "role": "user",
        "content": "一只可爱的猫咪在花园里玩耍"
      }
    ],
    "stream": true
  }'
```

### 图生图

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
            "text": "将这张图片变成水彩画风格"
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

### 文生视频

```bash
curl -X POST "http://localhost:8000/v1/chat/completions" \
  -H "Authorization: Bearer han1234" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "veo-3.1-fast-8s-landscape",
    "messages": [
      {
        "role": "user",
        "content": "一只小猫在草地上追逐蝴蝶"
      }
    ],
    "stream": true
  }'
```

### 首尾帧生成视频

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
            "text": "从第一张图过渡到第二张图"
          },
          {
            "type": "image_url",
            "image_url": {
              "url": "data:image/jpeg;base64,<首帧base64>"
            }
          },
          {
            "type": "image_url",
            "image_url": {
              "url": "data:image/jpeg;base64,<尾帧base64>"
            }
          }
        ]
      }
    ],
    "stream": true
  }'
```

### 多图生成视频

> `R2V` 会由服务端自动组装新版视频请求体，调用方仍然使用 OpenAI 兼容输入即可。
> 服务端会将横屏 `R2V` 自动映射到最新的 `*_landscape` 上游模型键。
> 当前最多传 **3 张参考图**。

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
            "text": "以三张参考图的人物和场景为基础，生成一段镜头平滑推进的竖屏视频"
          },
          {
            "type": "image_url",
            "image_url": {
              "url": "data:image/jpeg;base64/<参考图1base64>"
            }
          },
          {
            "type": "image_url",
            "image_url": {
              "url": "data:image/jpeg;base64/<参考图2base64>"
            }
          },
          {
            "type": "image_url",
            "image_url": {
              "url": "data:image/jpeg;base64/<参考图3base64>"
            }
          }
        ]
      }
    ],
    "stream": true
  }'
```

---

## 📄 许可证

本项目采用 MIT 许可证。详见 [LICENSE](LICENSE) 文件。

---

## 🙏 致谢 / Ghi công

- [TheSmallHanCat/flow2api](https://github.com/TheSmallHanCat/flow2api): dự án gốc mà bản này phát triển từ đó (MIT)
- [PearNoDec](https://github.com/PearNoDec) 提供的YesCaptcha打码方案
- [raomaiping](https://github.com/raomaiping) 提供的无头打码方案
- Các tác giả của [muse2api](https://github.com/www222fff/muse2api), cổng mà phần Muse gọi tới
感谢所有贡献者和使用者的支持！

---

## 📞 联系方式

- Issue của bản này: [sonle0311/flow2api](https://github.com/sonle0311/flow2api/issues)
- Issue của dự án gốc: [TheSmallHanCat/flow2api](https://github.com/TheSmallHanCat/flow2api/issues)

---

**⭐ 如果这个项目对你有帮助，请给个 Star！**

## Star History

[![Star History Chart](https://star-history.dera.page/svg?repos=sonle0311/flow2api&type=date&legend=top-left)](https://star-history.dera.page/#sonle0311/flow2api&type=date&legend=top-left)
