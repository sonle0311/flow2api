"""Human-authored, translated integration notes. No runtime configuration or secrets.

Route schemas remain the source of truth for typed request fields. These notes
explain operational behavior and document untyped dictionary request bodies.
"""


def _text(en, vi, zh):
    return {"en": en, "vi": vi, "zh-CN": zh}


ENDPOINT_NOTES = {}

_ADMIN = _text(
    " Requires a live admin session: Authorization: Bearer <ADMIN_SESSION> or the admin_session cookie from login. The generation API key and plugin connection token do not authorize this route. Sessions live in process memory and are lost on restart. Validation failures may return HTTP 422; read success/message as well as the HTTP status.",
    " Cần phiên quản trị còn hiệu lực: Authorization: Bearer <ADMIN_SESSION> hoặc cookie admin_session từ đăng nhập. Khóa API tạo nội dung và token kết nối plugin không cấp quyền cho đường dẫn này. Phiên được giữ trong bộ nhớ tiến trình và mất khi khởi động lại. Dữ liệu không hợp lệ có thể trả HTTP 422; cần đọc cả success/message và mã HTTP.",
    " 需要有效管理会话：Authorization: Bearer <ADMIN_SESSION>，或登录返回的 admin_session Cookie。生成 API Key 和插件连接令牌不能用于此接口。会话保存在进程内存中，重启后失效。请求校验可能返回 HTTP 422；除 HTTP 状态外还应检查 success/message。",
)
_API = _text(
    " Requires a generation API key via Authorization: Bearer <API_KEY>, x-goog-api-key, or ?key=<API_KEY>, in that priority order. The server's master key or a per-client key (sk-flow-..., issued in the admin console or with POST /api/client-keys) is accepted; a disabled, rotated or deleted client key is rejected. Missing/invalid keys return HTTP 401. A client key may carry its own requests-per-minute and concurrency limits on generation routes; exceeding them returns HTTP 429 with Retry-After. Client keys work only on model listing and generation routes. Admin sessions and plugin connection tokens are separate credentials.",
    " Cần khóa API tạo nội dung qua Authorization: Bearer <API_KEY>, x-goog-api-key hoặc ?key=<API_KEY>, theo thứ tự ưu tiên đó. Chấp nhận khóa gốc của server hoặc khóa riêng của khách (sk-flow-..., cấp trong trang quản trị hoặc bằng POST /api/client-keys); khóa khách đã tắt, đã đổi hoặc đã xóa bị từ chối. Thiếu/sai khóa trả HTTP 401. Khóa khách có thể có giới hạn số request mỗi phút và số request đồng thời trên route tạo nội dung; vượt giới hạn trả HTTP 429 kèm Retry-After. Khóa khách chỉ dùng được cho route liệt kê model và tạo nội dung. Phiên quản trị và token kết nối plugin là thông tin xác thực riêng.",
    " 需要生成 API Key，依次支持 Authorization: Bearer <API_KEY>、x-goog-api-key、?key=<API_KEY>。接受服务器主 Key，或按客户端分配的 Key（sk-flow-...，在管理后台或通过 POST /api/client-keys 签发）；已停用、已轮换或已删除的客户端 Key 会被拒绝。缺失或无效返回 HTTP 401。客户端 Key 在生成路由上可带有每分钟请求数和并发上限，超出时返回 HTTP 429 和 Retry-After。客户端 Key 仅可用于模型列表和生成路由。管理会话和插件连接令牌属于不同凭据。",
)
_PLUGIN = _text(
    " Requires the plugin connection_token in Authorization (Bearer <PLUGIN_CONNECTION_TOKEN> or the raw token). Empty, missing or wrong tokens return HTTP 401. This is distinct from the generation API key, admin session, and CAPTCHA WebSocket authentication.",
    " Cần connection_token của plugin trong Authorization (Bearer <PLUGIN_CONNECTION_TOKEN> hoặc token thuần). Token trống, thiếu hoặc sai trả HTTP 401. Token này khác khóa API tạo nội dung, phiên quản trị và xác thực WebSocket CAPTCHA.",
    " Authorization 必须提供插件 connection_token（Bearer <PLUGIN_CONNECTION_TOKEN> 或原始令牌）。未配置、缺失或错误均返回 HTTP 401。它与生成 API Key、管理会话及 CAPTCHA WebSocket 认证不同。",
)


def _add(keys, summaries, details, *, auth="admin", body=None, query=None, fields=None):
    note = {"summary": _text(*summaries), "details": _text(*details)}
    suffix = {"admin": _ADMIN, "api": _API, "plugin": _PLUGIN}.get(auth)
    if suffix:
        note["details"] = {lang: value + suffix[lang] for lang, value in note["details"].items()}
    if body is not None:
        note["body_example"] = body
    if query is not None:
        note["query_example"] = query
    if fields is not None:
        note["body_fields"] = fields
    for key in keys if isinstance(keys, (list, tuple)) else [keys]:
        ENDPOINT_NOTES[key] = note


_add(["GET /openapi.json", "HEAD /openapi.json"],
     ("Machine-readable API contract", "Contract API cho công cụ", "机器可读 API 契约"),
     ("Public FastAPI OpenAPI JSON including request schemas and response declarations. HEAD returns headers only. Routes marked include_in_schema=False, WebSockets and mounted assets are documented separately by this reference.",
      "JSON OpenAPI công khai của FastAPI, gồm schema đầu vào và khai báo phản hồi. HEAD chỉ trả header. Route include_in_schema=False, WebSocket và tài nguyên mount được liệt kê riêng trong tài liệu này.",
      "公开 FastAPI OpenAPI JSON，包含请求 Schema 和响应声明。HEAD 仅返回响应头。include_in_schema=False 的路由、WebSocket 和挂载资源由本参考资料单独列出。"), auth=None)

_add(["GET /docs", "HEAD /docs", "GET /redoc", "HEAD /redoc"],
     ("Interactive API documentation", "Giao diện tài liệu API", "交互式 API 文档"),
     ("Public Swagger UI (/docs) or ReDoc (/redoc) HTML generated from /openapi.json. They do not create an admin session or grant permission to protected API operations. HEAD returns headers only.",
      "HTML Swagger UI (/docs) hoặc ReDoc (/redoc) công khai được tạo từ /openapi.json. Mở tài liệu không tạo phiên admin hay cấp quyền gọi API được bảo vệ. HEAD chỉ trả header.",
      "从 /openapi.json 生成的公开 Swagger UI (/docs) 或 ReDoc (/redoc) HTML。访问文档不会创建管理会话或授权受保护的操作。HEAD 仅返回响应头。"), auth=None)

_add(["GET /docs/oauth2-redirect", "HEAD /docs/oauth2-redirect"],
     ("Swagger OAuth redirect helper", "Trang hỗ trợ chuyển hướng OAuth của Swagger", "Swagger OAuth 重定向辅助页"),
     ("Framework-provided Swagger helper HTML. It is not a Flow2API login/token endpoint and does not replace the documented generation/admin/plugin authentication. HEAD returns headers only.",
      "HTML hỗ trợ Swagger do framework cung cấp. Không phải endpoint đăng nhập/lấy token của Flow2API và không thay thế xác thực API tạo nội dung, admin hay plugin. HEAD chỉ trả header.",
      "框架提供的 Swagger 辅助 HTML，不是 Flow2API 登录或令牌接口，不能替代生成、管理或插件认证。HEAD 仅返回响应头。"), auth=None)

_add("MOUNT /tmp", ("Cached generated media", "Nội dung đã tạo trong bộ nhớ đệm", "生成媒体缓存"),
     ("Public static files under /tmp/<filename>. Use the exact URL returned by generation; there is no directory-listing API. Cache configuration controls availability/retention. This mount is not an upload, generation, polling or arbitrary-video-upscale endpoint.",
      "Tệp tĩnh công khai tại /tmp/<filename>. Dùng đúng URL kết quả tạo; không có API liệt kê thư mục. Cấu hình cache quyết định khả năng truy cập và thời gian lưu. Mount này không phải API tải lên, tạo nội dung, polling hay upscale video bất kỳ.",
      "公开静态文件 /tmp/<filename>。使用生成结果返回的精确 URL，不提供目录列表 API。缓存配置决定可用性和保留时间。此挂载不是上传、生成、轮询或任意视频放大接口。"), auth=None)

_add("MOUNT /static/locales", ("Interface translation catalogs", "Catalog bản dịch giao diện", "界面翻译词典"),
     ("Public JSON files under /static/locales/<catalog>.json with zh-CN, en and vi sections. These are documentation/UI strings, not live account data or credential configuration.",
      "Tệp JSON công khai /static/locales/<catalog>.json với các phần zh-CN, en và vi. Đây là chuỗi tài liệu/giao diện, không phải dữ liệu tài khoản hay cấu hình thông tin xác thực đang dùng.",
      "公开 JSON /static/locales/<catalog>.json，含 zh-CN、en、vi 部分。它们是文档/界面字符串，不是实时账号数据或凭据配置。"), auth=None)


_add(["POST /api/admin/login", "POST /api/login"],
     ("Create an admin session", "Tạo phiên quản trị", "创建管理会话"),
     ("Both paths perform the same login. Submit the configured administrator username/password. Returns success, username and a newly generated token, and sets an HttpOnly, SameSite=Lax admin_session cookie at /. Use that token/cookie for management APIs. Incorrect credentials return HTTP 401. The returned token is not a generation API key.",
      "Hai đường dẫn đăng nhập giống nhau. Gửi tên đăng nhập/mật khẩu quản trị đã cấu hình. Trả success, username, token mới và đặt cookie admin_session HttpOnly, SameSite=Lax tại /. Dùng token/cookie cho API quản trị. Sai thông tin trả HTTP 401. Token trả về không phải khóa API tạo nội dung.",
      "两个路径执行相同登录。提交已配置的管理用户名和密码。返回 success、username 和新 token，并设置路径为 / 的 HttpOnly、SameSite=Lax admin_session Cookie。管理接口使用此 token/Cookie。凭据错误返回 HTTP 401；返回的 token 不是生成 API Key。"),
     auth=None, body={"username": "<ADMIN_USERNAME>", "password": "<ADMIN_PASSWORD>"})
_add(["POST /api/admin/logout", "POST /api/logout"],
     ("End the current admin session", "Kết thúc phiên quản trị", "结束当前管理会话"),
     ("Invalidates the authenticated session token and deletes its browser cookie. Other existing sessions remain valid. Returns success/message; a second call with the invalidated credential needs a fresh login.",
      "Hủy token phiên đang xác thực và xóa cookie trình duyệt. Các phiên khác vẫn có hiệu lực. Trả success/message; gọi lại bằng phiên đã hủy cần đăng nhập mới.",
      "注销本次认证使用的会话令牌并删除浏览器 Cookie，其他会话仍有效。返回 success/message；再次使用已注销令牌需要重新登录。"))
_add(["POST /api/admin/change-password", "POST /api/admin/password"],
     ("Change administrator credentials", "Đổi thông tin quản trị", "修改管理员凭据"),
     ("Both routes verify old_password against the current admin, then save new_password and optionally a nonempty username. A wrong old password returns HTTP 400. Configuration is reloaded immediately and ALL admin sessions are invalidated, including the caller; log in again after success.",
      "Hai đường dẫn xác minh old_password với quản trị hiện tại rồi lưu new_password và username không rỗng nếu có. Sai mật khẩu cũ trả HTTP 400. Cấu hình được nạp ngay và TẤT CẢ phiên quản trị bị hủy, gồm phiên gọi; đăng nhập lại sau khi thành công.",
      "两个路径均验证当前管理员的 old_password，然后保存 new_password 和可选非空 username。旧密码错误返回 HTTP 400。配置立即重载，并使包括当前调用方在内的全部管理会话失效；成功后需重新登录。"),
     body={"username": "<OPTIONAL_NEW_ADMIN_USERNAME>", "old_password": "<CURRENT_ADMIN_PASSWORD>", "new_password": "<NEW_ADMIN_PASSWORD>"})

_add("GET /api/tokens", ("Inspect accounts and scheduling state", "Xem tài khoản và trạng thái điều phối", "查看账号及调度状态"),
     ("Returns the account list with account/project metadata, credits, active/expiry state, image/video permissions and concurrency, proxy/extension routing and refresh results. Use it to obtain numeric token_id values for subsequent operations and diagnose why an account is unavailable. This is privileged account data; do not expose its response in public clients.",
      "Trả danh sách tài khoản cùng dự án, số dư, trạng thái hoạt động/hết hạn, quyền ảnh/video, đồng thời, proxy/định tuyến extension và kết quả làm mới. Lấy token_id số ở đây cho thao tác tiếp theo và chẩn đoán tài khoản không sẵn sàng. Đây là dữ liệu đặc quyền, không đưa phản hồi ra ứng dụng công khai.",
      "返回账号列表及项目、余额、启用/过期状态、图像/视频权限与并发、代理/扩展路由和刷新结果。由此取得后续操作所需的数字 token_id，并排查账号不可用原因。响应属于管理数据，不应暴露给公共客户端。"))

_ACCOUNT_EXAMPLE = {
    "st": "<OPTIONAL_SESSION_IDENTIFIER>", "project_id": "<OPTIONAL_FLOW_PROJECT_ID>",
    "project_name": "<OPTIONAL_PROJECT_NAME>", "remark": "<ACCOUNT_LABEL>",
    "captcha_proxy_url": "<OPTIONAL_CAPTCHA_PROXY_URL>", "extension_route_key": "<OPTIONAL_EXTENSION_ROUTE_KEY>",
    "image_enabled": True, "video_enabled": True, "image_concurrency": -1, "video_concurrency": -1,
    "protocol_mode": "protocol", "google_cookies": "<FULL_GOOGLE_FLOW_COOKIE_STRING>",
    "login_account": "account@example.com", "login_password": "<OPTIONAL_ACCOUNT_PASSWORD>",
    "proxy_url": "<OPTIONAL_ACCOUNT_PROXY_URL>", "auto_refresh_enabled": True, "refresh_interval_minutes": 30,
}
_add("POST /api/tokens", ("Add a Flow account", "Thêm tài khoản Flow", "添加 Flow 账号"),
     ("Validates supplied Google/Flow cookies, acquires access credentials and creates an account/project record. google_cookies is required (1–524288 characters); protocol_mode currently only accepts protocol. login_account is optional and normalized to lowercase; when supplied it must be an email address. The service can detect identity or use a placeholder identity. Set image/video permissions, concurrency (-1 is the unlimited sentinel), per-account proxy and extension route as needed. Refresh interval is 1–10080 minutes. Returns success/message and token {id,email,credits,project_id,project_name}; invalid account data returns HTTP 400 and other failures HTTP 500. Optional example fields can be omitted rather than submitting placeholder text.",
      "Xác minh đầy đủ cookie Google/Flow, lấy thông tin truy cập và tạo tài khoản/dự án. google_cookies bắt buộc (1–524288 ký tự); protocol_mode hiện chỉ nhận protocol. login_account tùy chọn, chuyển chữ thường và phải là email nếu có. Dịch vụ có thể nhận diện tài khoản hoặc dùng danh tính tạm. Có thể đặt quyền ảnh/video, đồng thời (-1 là không giới hạn), proxy và tuyến extension riêng. Chu kỳ làm mới 1–10080 phút. Trả success/message và token {id,email,credits,project_id,project_name}; dữ liệu sai trả HTTP 400, lỗi khác HTTP 500. Có thể bỏ các trường tùy chọn trong ví dụ thay vì gửi chuỗi giữ chỗ.",
      "验证完整 Google/Flow Cookie，获取访问凭据并创建账号/项目记录。google_cookies 必填（1–524288 字符）；protocol_mode 当前仅接受 protocol。login_account 可省略，提供时必须为邮箱并转为小写；服务可识别身份或使用占位身份。可设置图像/视频权限、并发（-1 表示无限制）、账号代理和扩展路由。刷新间隔为 1–10080 分钟。返回 success/message 和 token {id,email,credits,project_id,project_name}；无效账号数据返回 HTTP 400，其他错误 HTTP 500。示例中的可选字段可直接省略，无需提交占位文字。"), body=_ACCOUNT_EXAMPLE)
_add("PUT /api/tokens/{token_id}", ("Update and revalidate an account", "Cập nhật và xác minh lại tài khoản", "更新并重新验证账号"),
     ("Uses numeric account token_id. Revalidates the supplied cookies or the saved cookies even for a metadata-only update, then updates provided account/project, proxy, routing, generation permissions and refresh fields. Omitted optional values generally preserve saved values; empty st/cookies fall back to the saved credentials during validation. Nonempty new cookies are marked validated and concurrency limits are hot-reloaded. Returns success/message; validation ValueError becomes HTTP 400 and other errors HTTP 500. protocol_mode only accepts protocol when present. Do not assume this is an offline metadata patch.",
      "Dùng token_id số của tài khoản. Xác minh cookie mới hoặc cookie lưu sẵn ngay cả khi chỉ sửa thông tin, rồi cập nhật dự án, proxy, tuyến, quyền tạo và trường làm mới đã gửi. Trường tùy chọn bỏ qua thường giữ giá trị cũ; st/cookie rỗng dùng thông tin đã lưu khi xác minh. Cookie mới được đánh dấu hợp lệ và giới hạn đồng thời áp dụng ngay. Trả success/message; ValueError trả HTTP 400, lỗi khác HTTP 500. protocol_mode chỉ nhận protocol nếu gửi. Đây không phải cập nhật metadata ngoại tuyến.",
      "使用数字账号 token_id。即使仅修改备注，也会先用新 Cookie 或已保存 Cookie 重新验证，再更新提供的账号/项目、代理、路由、生成权限和刷新字段。省略可选字段通常保留原值；验证时空 st/Cookie 回退到已保存凭据。新 Cookie 会标记为已验证，并发限制立即刷新。返回 success/message；ValueError 转为 HTTP 400，其他错误 HTTP 500。提供 protocol_mode 时仅可为 protocol。此操作依赖账号在线验证。"), body=_ACCOUNT_EXAMPLE)
_add("DELETE /api/tokens/{token_id}", ("Delete an account", "Xóa tài khoản", "删除账号"),
     ("Deletes the local account record and removes its concurrency-manager state. Returns success/message; failures become HTTP 500. This removes the server's saved account configuration, not the upstream Google account.",
      "Xóa bản ghi tài khoản cục bộ và trạng thái bộ quản lý đồng thời. Trả success/message; lỗi trả HTTP 500. Thao tác xóa cấu hình tài khoản lưu trên máy chủ, không xóa tài khoản Google.",
      "删除本地账号记录并移除并发管理状态。返回 success/message，失败为 HTTP 500。删除的是服务器保存的账号配置，不是 Google 账号。"))
_add("POST /api/tokens/{token_id}/enable", ("Enable account scheduling", "Bật điều phối tài khoản", "启用账号调度"),
     ("Marks the account active for eligible future generation requests and returns success/message. An incomplete browser-pending account returns HTTP 409; complete browser sign-in and Cookie validation first. This does not itself repair expired cookies, increase credits or change image/video permissions; inspect account state and refresh when needed.",
      "Đánh dấu tài khoản hoạt động cho yêu cầu tạo phù hợp sau này và trả success/message. Tài khoản browser-pending chưa hoàn tất trả HTTP 409; cần đăng nhập trình duyệt và xác minh Cookie trước. Thao tác không sửa cookie hết hạn, tăng số dư hoặc đổi quyền ảnh/video; kiểm tra trạng thái và làm mới khi cần.",
      "将账号设为启用，使其可参与后续符合条件的生成请求，并返回 success/message。未完成的 browser-pending 账号返回 HTTP 409，必须先完成浏览器登录和 Cookie 验证。启用不会修复过期 Cookie、增加余额或更改图像/视频权限；需要时另行检查与刷新。"))
_add("POST /api/tokens/{token_id}/disable", ("Disable account scheduling", "Tắt điều phối tài khoản", "停用账号调度"),
     ("Marks the account inactive so it is excluded from future selection while retaining its configuration. Returns success/message. Useful before cookie replacement or account maintenance; use enable to restore availability.",
      "Đánh dấu tài khoản không hoạt động để loại khỏi lựa chọn tiếp theo nhưng giữ cấu hình. Trả success/message. Dùng trước khi đổi cookie hoặc bảo trì; gọi enable để bật lại.",
      "将账号设为停用，在保留配置的同时排除后续调度。返回 success/message。适用于更换 Cookie 或维护账号；通过 enable 恢复。"))
_add("POST /api/tokens/{token_id}/refresh-credits", ("Refresh upstream account credits", "Làm mới số dư tài khoản", "刷新上游账号余额"),
     ("Fetches current upstream credits and persists the account balance. Returns success/message/credits; upstream or account failures return HTTP 500. Use before capacity planning rather than treating the saved dashboard balance as live billing data.",
      "Lấy số dư hiện tại từ dịch vụ và lưu lại. Trả success/message/credits; lỗi dịch vụ hoặc tài khoản trả HTTP 500. Dùng trước khi đánh giá dung lượng thay vì coi số dư dashboard luôn tức thời.",
      "从上游读取当前余额并更新本地记录，返回 success/message/credits。上游或账号错误返回 HTTP 500。规划容量前可主动刷新，面板保存的余额未必实时。"))
_add("POST /api/tokens/{token_id}/refresh-at", ("Refresh and validate complete cookies", "Làm mới và xác minh cookie đầy đủ", "刷新并验证完整 Cookie"),
     ("Despite the historical refresh-at name, forces complete Google/Flow Cookie refresh and session validation regardless of AT expiry. Returns success/message and token {id,email,at_expires}. Failed refresh returns HTTP 500 with the saved sanitized refresh result or an instruction to resync full Google cookies. It is not just an expiry timestamp update.",
      "Dù tên cũ là refresh-at, thao tác buộc làm mới đầy đủ cookie Google/Flow và xác minh phiên bất kể AT đã hết hạn chưa. Trả success/message và token {id,email,at_expires}. Thất bại trả HTTP 500 với kết quả làm mới đã lọc hoặc yêu cầu đồng bộ lại cookie Google đầy đủ. Không chỉ đổi thời điểm hết hạn.",
      "虽然沿用 refresh-at 名称，实际会强制刷新完整 Google/Flow Cookie 并验证登录状态，不取决于 AT 是否到期。返回 success/message 和 token {id,email,at_expires}。失败返回 HTTP 500，附已清理的刷新结果或重新同步完整 Google Cookie 的提示；并非仅修改到期时间。"))

_add("POST /api/browser-sessions/accounts",
     ("Add an account through browser sign-in", "Thêm tài khoản bằng đăng nhập trình duyệt", "通过浏览器登录添加账号"),
     ("Accepts only the Google account email; no Cookie, API key, Google password or existing account ID is required. Works when the account list is empty. The email is an ASCII address of at most 254 characters with a local part of at most 64 characters, trimmed and normalized case-insensitively; extra body fields are rejected. An existing email reuses its account with created=false without replacing credentials or settings. Otherwise creates an inactive browser-pending draft with empty cookies and no access token, then starts the normal Chrome/Edge login flow. The draft is excluded from generation until the observed Flow identity matches this email and current RPC validation succeeds. Complete sign-in and close all windows of the dedicated profile to allow synchronization. Returns {success,created,session}; poll GET /api/tokens/{token_id}/browser-session using session.token_id. Invalid input returns HTTP 422, missing admin authentication HTTP 401, and an unrelated browser Origin HTTP 403. Browser failures are sanitized session error codes; a failed login leaves an inactive draft that can be retried or deleted. This endpoint does not bypass Google verification or change CAPTCHA settings.",
      "Chỉ cần email tài khoản Google; không cần Cookie, khóa API, mật khẩu Google hay ID tài khoản có sẵn. Dùng được khi danh sách chưa có tài khoản. Email là địa chỉ ASCII dài tối đa 254 ký tự, phần trước @ tối đa 64 ký tự, được bỏ khoảng trắng đầu/cuối và chuẩn hóa không phân biệt hoa thường; trường body ngoài email bị từ chối. Nếu email đã tồn tại, dùng lại tài khoản với created=false mà không thay thông tin xác thực hay cấu hình. Nếu chưa có, tạo bản nháp browser-pending đang tắt, cookie rỗng và chưa có access token, rồi mở luồng đăng nhập Chrome/Edge thông thường. Bản nháp không được dùng để tạo nội dung cho đến khi danh tính Flow khớp email và xác minh RPC hiện tại thành công. Hoàn tất đăng nhập rồi đóng toàn bộ cửa sổ của profile riêng để đồng bộ. Trả {success,created,session}; dùng session.token_id để thăm dò GET /api/tokens/{token_id}/browser-session. Dữ liệu sai trả HTTP 422, thiếu phiên admin trả HTTP 401, Origin trình duyệt khác nguồn trả HTTP 403. Lỗi trình duyệt dùng mã đã lọc; đăng nhập thất bại giữ bản nháp đang tắt để thử lại hoặc xóa. Endpoint không bỏ qua xác minh Google hay đổi cấu hình CAPTCHA.",
      "只需 Google 账号邮箱，无需 Cookie、API Key、Google 密码或已有账号 ID，账号列表为空时也可使用。邮箱必须是最多 254 字符的 ASCII 地址，@ 前最多 64 字符，去除首尾空白并按不区分大小写规范化；拒绝 email 以外的请求字段。邮箱已存在时复用该账号并返回 created=false，不替换凭据或配置。否则创建停用的 browser-pending 草稿，Cookie 为空且没有 Access Token，然后启动普通 Chrome/Edge 登录流程。只有 Flow 身份匹配邮箱并通过当前 RPC 验证后，草稿才可用于生成。完成登录后关闭该独立 profile 的所有窗口以同步。返回 {success,created,session}，使用 session.token_id 轮询 GET /api/tokens/{token_id}/browser-session。输入无效返回 HTTP 422，缺少管理认证返回 HTTP 401，浏览器 Origin 不同源返回 HTTP 403。浏览器失败使用清理后的会话错误码；登录失败保留停用草稿供重试或删除。本接口不会绕过 Google 验证或修改验证码配置。"),
     body={"email": "account@example.com"})

_add("GET /api/tokens/{token_id}/browser-session",
     ("Inspect a managed browser session", "Xem phiên trình duyệt được quản lý", "查看托管浏览器会话"),
     ("Returns {success,session:{token_id,enabled,status,browser_open,last_sync_at,error_code,interval_minutes}} without opening a browser. States are not_configured, opening, awaiting_login, syncing, ready, needs_login, error and stopped. last_sync_at is an ISO timestamp or null; error_code is a sanitized code or null. No cookies, passwords, proxy credentials or profile paths are returned. A missing account returns HTTP 404. ready describes the last successful synchronization, not a guarantee that Google will never expire the session.",
      "Trả {success,session:{token_id,enabled,status,browser_open,last_sync_at,error_code,interval_minutes}} mà không mở trình duyệt. Trạng thái gồm not_configured, opening, awaiting_login, syncing, ready, needs_login, error, stopped. last_sync_at là thời điểm ISO hoặc null; error_code là mã lỗi đã lọc hoặc null. Không trả cookie, mật khẩu, thông tin xác thực proxy hay đường dẫn profile. Tài khoản không tồn tại trả HTTP 404. ready mô tả lần đồng bộ thành công gần nhất, không bảo đảm Google sẽ không làm hết hạn phiên.",
      "返回 {success,session:{token_id,enabled,status,browser_open,last_sync_at,error_code,interval_minutes}}，不会打开浏览器。状态包括 not_configured、opening、awaiting_login、syncing、ready、needs_login、error、stopped。last_sync_at 是 ISO 时间或 null；error_code 是经过清理的错误代码或 null。不会返回 Cookie、密码、代理凭据或 profile 路径。账号不存在返回 HTTP 404。ready 仅描述最近一次同步成功，不保证 Google 永不使会话失效。"))

_add("POST /api/tokens/{token_id}/browser-session/login",
     ("Open a normal account browser for manual sign-in", "Mở trình duyệt thông thường để đăng nhập tài khoản", "打开普通账号浏览器手动登录"),
     ("No request body. Opens installed Chrome or Edge as a normal standalone browser on the Flow2API server using an isolated persistent account profile. No automation or remote-debugging connection controls the browser during Google sign-in. The user must complete Google/Flow sign-in and then close all windows of that dedicated profile. Only after the browser exits can the application reopen the profile in the background, verify the Flow account identity and current RPC, and save cookies. Poll GET browser-session; the watcher waits up to ten minutes. Successful explicit login may reactivate this account; background sync never reactivates it. Periodic sync requires the profile, global and account refresh switches. CAPTCHA settings are independent. Login/launch failures use sanitized error_code; a missing account returns HTTP 404. Requires installed Chrome/Edge and an interactive server desktop. Authenticated browser proxies are unsupported for this manual launcher. Google may still require verification or reject sign-in for other reasons.",
      "Không cần body. Mở Chrome hoặc Edge đã cài như trình duyệt thông thường trên máy chạy Flow2API, dùng profile riêng cho tài khoản. Trong lúc đăng nhập Google không có điều khiển tự động hay kết nối gỡ lỗi từ xa. Người dùng cần đăng nhập Google/Flow rồi đóng toàn bộ cửa sổ của profile riêng đó. Sau khi trình duyệt thoát, ứng dụng mới mở lại profile trong nền, kiểm tra đúng danh tính Flow và RPC hiện tại rồi lưu cookie. Thăm dò GET browser-session; bộ theo dõi chờ tối đa mười phút. Đăng nhập chủ động thành công có thể bật lại tài khoản; đồng bộ nền không tự bật tài khoản. Đồng bộ định kỳ cần bật profile, công tắc làm mới chung và riêng tài khoản. Hoạt động độc lập với CAPTCHA. Lỗi đăng nhập/mở trình duyệt dùng error_code đã lọc; tài khoản không tồn tại trả HTTP 404. Cần Chrome/Edge đã cài và màn hình thao tác trên server. Luồng mở thủ công chưa hỗ trợ proxy cần tên đăng nhập/mật khẩu. Google vẫn có thể yêu cầu xác minh hoặc từ chối đăng nhập vì nguyên nhân khác.",
      "无需请求正文。在 Flow2API 服务器使用账号独立持久化 profile，启动已安装的普通 Chrome 或 Edge。Google 登录期间没有自动化控制或远程调试连接。用户完成 Google/Flow 登录后必须关闭该独立 profile 的所有窗口。浏览器退出后，程序才会在后台重新打开 profile，检查 Flow 身份与当前 RPC，然后保存 Cookie。通过 GET browser-session 轮询，最长等待十分钟。主动登录成功可以恢复此账号，后台同步不会自动启用账号。定时同步需启用 profile、全局和账号刷新开关，与验证码配置独立。失败返回清理后的 error_code，账号不存在返回 HTTP 404。需要已安装的 Chrome/Edge 和可操作的服务器桌面。手动启动暂不支持需要用户名密码的浏览器代理。Google 仍可能要求验证或因其他原因拒绝登录。"))

_add("POST /api/tokens/{token_id}/browser-session/sync",
     ("Synchronize cookies from the saved browser profile", "Đồng bộ cookie từ profile trình duyệt đã lưu", "从保存的浏览器 profile 同步 Cookie"),
     ("No request body. Performs an immediate synchronization from this account's managed profile. Reuses its open browser, or may open a temporary headless context from the saved profile and close it afterwards. Never imports another account's profile or exposes raw cookies. Checks Flow identity and validates the current RPC before committing cookie/credential changes. Does not reactivate a disabled account or change CAPTCHA settings. A missing/expired login is reported as needs_login with a sanitized error_code; use the explicit login endpoint when user action is needed. Returns the same session envelope as GET; success=true means the operation was handled, so inspect session.status and error_code rather than assuming authentication was renewed. A missing account returns HTTP 404.",
      "Không cần body. Đồng bộ ngay từ profile được quản lý của tài khoản này. Dùng lại trình duyệt đang mở hoặc có thể mở context không cửa sổ tạm từ profile đã lưu rồi đóng sau đó. Không dùng profile tài khoản khác hay trả cookie thô. Kiểm tra danh tính Flow và xác minh RPC hiện tại trước khi lưu cookie/thông tin truy cập. Không tự bật tài khoản đang tắt và không đổi cấu hình CAPTCHA. Chưa đăng nhập hoặc phiên hết hiệu lực được báo needs_login cùng error_code đã lọc; dùng endpoint login khi cần người dùng thao tác. Trả cùng cấu trúc session như GET; success=true chỉ nghĩa thao tác đã được xử lý, cần đọc session.status và error_code để biết đã gia hạn được hay chưa. Thiếu tài khoản trả HTTP 404.",
      "无需请求正文，立即从该账号的托管 profile 同步。复用已打开浏览器，或从保存的 profile 临时启动无头上下文并在完成后关闭。不会使用其他账号的 profile 或返回原始 Cookie。提交 Cookie/凭据变更前检查 Flow 身份并验证当前 RPC。不会重新启用已禁用账号，也不修改 CAPTCHA 设置。缺失或失效的登录以 needs_login 及清理后的 error_code 表示；需要用户操作时调用主动登录接口。返回与 GET 相同的 session 包装；success=true 仅表示操作已处理，是否续期成功须检查 session.status 和 error_code。账号不存在返回 HTTP 404。"))

_add("POST /api/tokens/{token_id}/browser-session/stop",
     ("Stop browser synchronization and close its window", "Dừng đồng bộ trình duyệt và đóng cửa sổ", "停止浏览器同步并关闭窗口"),
     ("No request body. Cancels the account's pending login watcher, disables managed-profile periodic synchronization and closes its browser context. Preserves the account's existing cookies and on-disk profile so a later login can reuse it; this is not Google logout or recursive profile deletion. Does not change the global refresh switch, account generation permissions or CAPTCHA provider. Returns session with enabled=false and status=stopped. A missing account returns HTTP 404.",
      "Không cần body. Hủy bộ theo dõi đăng nhập đang chờ, tắt đồng bộ profile định kỳ và đóng context trình duyệt của tài khoản. Giữ cookie hiện có của tài khoản và profile trên đĩa để lần đăng nhập sau dùng lại; không đăng xuất Google hay xóa đệ quy profile. Không đổi công tắc làm mới chung, quyền tạo nội dung hay nhà cung cấp CAPTCHA. Trả session với enabled=false, status=stopped. Thiếu tài khoản trả HTTP 404.",
      "无需请求正文。取消该账号待完成的登录监视，禁用托管 profile 定时同步并关闭浏览器上下文。保留账号现有 Cookie 和磁盘 profile，后续登录可以复用；此操作不是 Google 退出登录，也不会递归删除 profile。不修改全局刷新开关、账号生成权限或 CAPTCHA 提供方。返回 session，其中 enabled=false、status=stopped。账号不存在返回 HTTP 404。"))
_add("POST /api/tokens/st2at", ("Validate cookies without saving an account", "Xác minh cookie mà không lưu tài khoản", "验证 Cookie 而不保存账号"),
     ("Calls the current Flow credential validation/conversion path and returns success/message/access_token/email/expires without adding a database account. The historical st field remains accepted, but current account onboarding uses complete google_cookies. Invalid credentials/upstream conversion failures return HTTP 400. Treat the returned access_token as sensitive.",
      "Gọi luồng xác minh/chuyển đổi thông tin Flow hiện tại và trả success/message/access_token/email/expires mà không thêm tài khoản vào cơ sở dữ liệu. Trường st cũ vẫn được nhận nhưng thêm tài khoản hiện dùng google_cookies đầy đủ. Thông tin sai hoặc lỗi chuyển đổi trả HTTP 400. access_token trả về là dữ liệu nhạy cảm.",
      "调用当前 Flow 凭据验证/转换逻辑，返回 success/message/access_token/email/expires，不添加数据库账号。保留历史 st 字段，但当前账号接入使用完整 google_cookies。凭据无效或转换失败返回 HTTP 400。返回的 access_token 属于敏感凭据。"), body={"st": "<OPTIONAL_SESSION_IDENTIFIER>", "google_cookies": "<FULL_GOOGLE_FLOW_COOKIE_STRING>"})

_IMPORT_ITEM = {key: value for key, value in _ACCOUNT_EXAMPLE.items() if key not in {"st", "login_password"}}
_IMPORT_ITEM["is_active"] = True
_add("POST /api/tokens/import", ("Batch import current cookie accounts", "Nhập hàng loạt tài khoản cookie", "批量导入当前 Cookie 账号"),
     ("Accepts a JSON object {tokens:[...]} with 1–100 account objects; it is not a raw cookie list, file upload, legacy ST-only array, or arbitrary token export. Each item requires google_cookies, only permits declared fields (extra fields rejected), and supports the settings shown in the example. login_account may be omitted for identity detection; nonempty emails must be unique case-insensitively within the batch. Cookies are validated one item at a time; existing email identities are updated, new identities added. is_active=false or already-expired credentials disable the account. Returns added/updated counts and per-item errors (or null); partial success can have success=true plus errors, so inspect both. Invalid batch schema returns HTTP 422 before any imports. No transactional all-or-nothing guarantee.",
      "Nhận đối tượng JSON {tokens:[...]} gồm 1–100 tài khoản; không nhận danh sách cookie thuần, tải tệp, mảng chỉ ST cũ hoặc bản xuất token bất kỳ. Mỗi mục bắt buộc google_cookies, chỉ nhận trường khai báo và hỗ trợ cấu hình trong ví dụ. Có thể bỏ login_account để tự nhận diện; email có giá trị phải duy nhất không phân biệt hoa thường trong lô. Cookie được xác minh từng mục; email đã có được cập nhật, mới được thêm. is_active=false hoặc thông tin đã hết hạn sẽ tắt tài khoản. Trả added/updated và lỗi từng mục (hoặc null); thành công một phần có thể success=true kèm errors nên đọc cả hai. Sai schema trả HTTP 422 trước khi nhập. Không bảo đảm giao dịch toàn bộ hoặc không mục nào.",
      "接收 JSON 对象 {tokens:[...]}，包含 1–100 个账号对象；不是纯 Cookie 列表、文件上传、旧版仅 ST 数组或任意 Token 导出格式。每项必填 google_cookies，仅允许声明字段，支持示例中的设置。可省略 login_account 自动识别；批次内非空邮箱忽略大小写后必须唯一。逐项验证 Cookie，按邮箱更新已有账号或新增账号。is_active=false 或凭据已过期时停用账号。返回 added/updated 计数和逐项 errors（无错误为 null）；部分成功可能同时有 success=true 和 errors，应同时检查。批次结构无效会在导入前返回 HTTP 422。此接口不保证整批原子性。"), body={"tokens": [_IMPORT_ITEM]})

_PROXY_BODY = {"proxy_enabled": True, "proxy_url": "<REQUEST_PROXY_URL>", "media_proxy_enabled": True, "media_proxy_url": "<MEDIA_PROXY_URL>"}
_add("GET /api/config/proxy", ("Read request and media proxy settings", "Đọc proxy yêu cầu và media", "读取请求与媒体代理设置"),
     ("Returns {success,config:{enabled,proxy_url,media_proxy_enabled,media_proxy_url}}. Request and media-download proxies are independently configurable. This response shape differs from GET /api/proxy/config, which returns flat proxy_enabled fields.",
      "Trả {success,config:{enabled,proxy_url,media_proxy_enabled,media_proxy_url}}. Proxy yêu cầu và tải media được cấu hình riêng. Dạng phản hồi khác GET /api/proxy/config vốn trả các trường phẳng proxy_enabled.",
      "返回 {success,config:{enabled,proxy_url,media_proxy_enabled,media_proxy_url}}。请求代理与媒体下载代理可分别配置；与返回扁平 proxy_enabled 字段的 GET /api/proxy/config 结构不同。"))
_add("GET /api/proxy/config", ("Read flat proxy settings", "Đọc cấu hình proxy dạng phẳng", "读取扁平代理配置"),
     ("Frontend-compatible read alias returning proxy_enabled, proxy_url, media_proxy_enabled and media_proxy_url directly, without success/config wrapping. Reads the same saved settings as /api/config/proxy.",
      "Đường dẫn tương thích frontend trả trực tiếp proxy_enabled, proxy_url, media_proxy_enabled, media_proxy_url, không bọc success/config. Đọc cùng cấu hình lưu với /api/config/proxy.",
      "前端兼容读取路径，直接返回 proxy_enabled、proxy_url、media_proxy_enabled、media_proxy_url，没有 success/config 包装；读取与 /api/config/proxy 相同的配置。"))
_add(["POST /api/config/proxy", "POST /api/proxy/config"],
     ("Save request and media proxy settings", "Lưu proxy yêu cầu và media", "保存请求与媒体代理"),
     ("Both POST paths accept the same body: required proxy_enabled and optional proxy_url/media_proxy_enabled/media_proxy_url. Proxy validation/normalization is delegated to ProxyManager. Returns success/message; an invalid proxy can return HTTP 200 with success=false, so do not infer success from status alone. Saving does not run the connectivity probe; call /api/proxy/test separately.",
      "Hai đường dẫn POST nhận cùng body: proxy_enabled bắt buộc và proxy_url/media_proxy_enabled/media_proxy_url tùy chọn. ProxyManager xác minh/chuẩn hóa proxy. Trả success/message; proxy sai có thể trả HTTP 200 với success=false, không chỉ dựa vào mã HTTP. Lưu không tự kiểm tra kết nối; gọi riêng /api/proxy/test.",
      "两个 POST 路径接收同一请求：必填 proxy_enabled，可选 proxy_url/media_proxy_enabled/media_proxy_url。由 ProxyManager 验证和规范化代理。返回 success/message；代理无效可能仍是 HTTP 200、success=false，应检查正文。保存不会执行连通性探测，需要另调 /api/proxy/test。"), body=_PROXY_BODY)
_add("POST /api/proxy/test", ("Probe proxy connectivity", "Kiểm tra kết nối proxy", "测试代理连通性"),
     ("Tests the supplied proxy without saving configuration. Defaults target Flow and timeout 15 seconds; timeout is clamped to 5–60 seconds. Follows redirects using a browser impersonation; this probe disables TLS certificate verification. Returns success/message/test_url and, when available, final_url/status_code/elapsed_ms. Target HTTP 200–399 counts as success. Empty/invalid proxies, network errors and target failures are reported in the body rather than necessarily non-2xx status codes.",
      "Kiểm tra proxy gửi lên mà không lưu. Mặc định đích Flow, chờ 15 giây; thời gian được giới hạn 5–60 giây. Theo chuyển hướng với giả lập trình duyệt và tắt xác minh chứng chỉ TLS cho phép thử này. Trả success/message/test_url cùng final_url/status_code/elapsed_ms khi có. HTTP 200–399 của đích là thành công. Proxy rỗng/sai, lỗi mạng và lỗi đích được báo trong body, không nhất thiết mã HTTP ngoài 2xx.",
      "测试传入代理，不保存配置。默认访问 Flow、超时 15 秒，超时会限制在 5–60 秒。探测模拟浏览器并跟随重定向，且关闭 TLS 证书验证。返回 success/message/test_url，以及可用时的 final_url/status_code/elapsed_ms；目标返回 HTTP 200–399 视为成功。空/无效代理、网络和目标错误通常通过正文表达，不一定返回非 2xx。"),
     body={"proxy_url": "<PROXY_URL>", "test_url": "https://flow.google.com/", "timeout_seconds": 15})

_add(["GET /api/config/generation", "GET /api/generation/timeout"],
     ("Read generation timeouts and retry budget", "Đọc thời gian chờ và số lần thử lại", "读取生成超时与重试次数"),
     ("Both paths return {success,config:{image_timeout,video_timeout,max_retries}}. Values control server-side generation, independently of the HTTP client's own timeout. Configure a client/proxy timeout long enough for the selected image/video workload.",
      "Hai đường dẫn trả {success,config:{image_timeout,video_timeout,max_retries}}. Các giá trị điều khiển tạo nội dung phía máy chủ, độc lập thời gian chờ HTTP của máy khách. Cần đặt thời gian chờ máy khách/proxy đủ dài cho tác vụ ảnh/video.",
      "两个路径返回 {success,config:{image_timeout,video_timeout,max_retries}}，控制服务端生成，与 HTTP 客户端超时独立。客户端与反向代理的超时应足够覆盖所选图像/视频任务。"))
_add(["POST /api/config/generation", "POST /api/generation/timeout"],
     ("Update generation timeouts and retry budget", "Cập nhật thời gian chờ và thử lại", "更新生成超时与重试次数"),
     ("Both paths accept optional integer image_timeout/video_timeout (seconds) and max_retries; omitted/null fields are passed as None to the persistence layer. Saves settings and reloads runtime configuration, then returns success/message. These request fields have no explicit numeric range constraints in the route schema; use sensible nonnegative retry counts and positive timeouts.",
      "Hai đường dẫn nhận số nguyên tùy chọn image_timeout/video_timeout (giây) và max_retries; trường bỏ qua/null được chuyển None tới lớp lưu. Lưu và nạp lại cấu hình chạy rồi trả success/message. Schema đường dẫn không giới hạn khoảng số; dùng số lần thử lại không âm và thời gian chờ dương hợp lý.",
      "两个路径接受可选整数 image_timeout/video_timeout（秒）及 max_retries；省略/null 作为 None 传给持久化层。保存并重载运行配置后返回 success/message。路由模型未为这些字段声明数值范围，应使用合理的正超时和非负重试次数。"), body={"image_timeout": 300, "video_timeout": 1500, "max_retries": 3})
_add("GET /api/call-logic/config", ("Read account selection mode", "Đọc chế độ chọn tài khoản", "读取账号选择模式"),
     ("Returns success/config with call_mode (default or polling) and compatibility boolean polling_mode_enabled. Older stored configuration is normalized to one of those modes. This controls selection across eligible accounts, not video job status polling.",
      "Trả success/config gồm call_mode (default hoặc polling) và boolean tương thích polling_mode_enabled. Cấu hình cũ được chuẩn hóa về hai chế độ. Điều khiển lựa chọn tài khoản phù hợp, không phải thăm dò trạng thái tác vụ video.",
      "返回 success/config，含 call_mode（default 或 polling）及兼容布尔值 polling_mode_enabled。旧配置会归一为这两种模式。此处控制候选账号选择，不是视频任务状态轮询。"))
_add("POST /api/call-logic/config", ("Change account selection mode", "Đổi chế độ chọn tài khoản", "更改账号选择模式"),
     ("call_mode must be exactly default or polling; any other value returns HTTP 400. Saves and hot-reloads selection policy, returning success/message/config with both call_mode and polling_mode_enabled. Use polling to rotate through eligible accounts; availability/permissions/concurrency still apply.",
      "call_mode phải chính xác default hoặc polling; giá trị khác trả HTTP 400. Lưu và áp dụng ngay chính sách lựa chọn, trả success/message/config với call_mode và polling_mode_enabled. Dùng polling để luân phiên tài khoản phù hợp; điều kiện hoạt động/quyền/đồng thời vẫn áp dụng.",
      "call_mode 必须精确为 default 或 polling，其他值返回 HTTP 400。保存并立即重载选择策略，返回 success/message/config，含 call_mode 与 polling_mode_enabled。polling 用于轮换符合条件的账号，仍受可用性、权限和并发限制。"), body={"call_mode": "polling"})

_add("GET /api/system/info", ("Read system account totals", "Đọc tổng tài khoản hệ thống", "读取系统账号汇总"),
     ("Returns {success,info:{total_tokens,active_tokens,total_credits,version}} for a compact management overview. The route reports a fixed version string; use release/deployment metadata rather than this field for exact build identification.",
      "Trả {success,info:{total_tokens,active_tokens,total_credits,version}} cho tổng quan quản trị gọn. Đường dẫn báo chuỗi phiên bản cố định; dùng metadata phát hành/triển khai để xác định bản dựng chính xác.",
      "返回 {success,info:{total_tokens,active_tokens,total_credits,version}}，用于精简管理概览。路由中的 version 为固定字符串，识别实际构建版本应参考发布/部署元数据。"))
_add("GET /health", ("Public health and account availability", "Sức khỏe và khả dụng công khai", "公开健康与账号可用性"),
     ("No authentication. Returns the public health snapshot, including backend_running and has_active_tokens. If snapshot construction fails, the fallback still returns backend_running=true and has_active_tokens=false. HTTP 200 alone therefore does not prove a generation account or CAPTCHA provider is usable.",
      "Không cần xác thực. Trả ảnh chụp sức khỏe công khai gồm backend_running và has_active_tokens. Nếu tạo ảnh chụp lỗi, phương án dự phòng vẫn trả backend_running=true và has_active_tokens=false. Vì vậy HTTP 200 chưa chứng minh tài khoản hoặc nhà cung cấp CAPTCHA dùng được.",
      "无需认证。返回公开健康快照，含 backend_running 和 has_active_tokens。构造快照失败时仍回退返回 backend_running=true、has_active_tokens=false。因此仅 HTTP 200 不能证明生成账号或 CAPTCHA 服务可用。"), auth=None)
_add("GET /metrics", ("Public Prometheus metrics", "Chỉ số Prometheus công khai", "公开 Prometheus 指标"),
     ("No route authentication. Returns Prometheus text exposition for the main service, database/account state and concurrency where available, rather than JSON. Suitable for scraping; restrict exposure at the deployment boundary if operational metrics should be private.",
      "Đường dẫn không xác thực. Trả văn bản Prometheus của dịch vụ chính, trạng thái cơ sở dữ liệu/tài khoản và đồng thời khi có, không phải JSON. Dùng để thu thập chỉ số; giới hạn ở lớp triển khai nếu cần giữ chỉ số nội bộ.",
      "路由无需认证。返回主服务、数据库/账号状态及可用并发信息的 Prometheus 文本，而非 JSON。适合采集；若运维指标应保密，可在部署入口限制访问。"), auth=None)
_add("GET /api/stats", ("Read dashboard statistics", "Đọc thống kê dashboard", "读取面板统计"),
     ("Returns the database dashboard statistics object directly, without a success/config envelope. Use for management summaries of account/request activity; combine with logs for individual request diagnostics.",
      "Trả trực tiếp đối tượng thống kê dashboard từ cơ sở dữ liệu, không bọc success/config. Dùng tổng quan tài khoản/yêu cầu; kết hợp logs để chẩn đoán từng yêu cầu.",
      "直接返回数据库面板统计对象，无 success/config 包装。适用于账号/请求活动汇总，单次请求问题应结合日志排查。"))
_add("GET /api/logs", ("List request logs (filtered, paged)", "Liệt kê nhật ký yêu cầu (lọc, phân trang)", "列出请求日志（可筛选、分页）"),
     ("Returns a JSON array of log summaries, newest first: account identity, operation, model, a one-line prompt excerpt, the client key and job that made the request, status_code, duration, progress/status_text, timestamps and error_summary for failed requests. The X-Total-Count response header is the number of rows that match the filters, for paging. Filters (all optional, combined with AND): status (success, failed or running), model, token_id, operation, client_key_id, job_id, hours (only the last N hours), q (text found in the model, job id, account email, prompt or response). limit defaults to 100 and is clamped to 1–200; offset skips rows. Full request/response payloads are excluded for list performance; fetch /api/logs/{log_id} on demand. Runtime messages remain in their original language.",
      "Trả mảng JSON tóm tắt log, mới nhất trước: danh tính tài khoản, thao tác, model, đoạn prompt một dòng, khóa client và job đã tạo yêu cầu, status_code, duration, tiến độ/status_text, thời điểm và error_summary khi lỗi. Header phản hồi X-Total-Count là số dòng khớp bộ lọc, dùng để phân trang. Bộ lọc (tùy chọn, kết hợp bằng AND): status (success, failed hoặc running), model, token_id, operation, client_key_id, job_id, hours (chỉ N giờ gần nhất), q (chuỗi có trong model, job id, email tài khoản, prompt hoặc phản hồi). limit mặc định 100, giới hạn 1–200; offset bỏ qua số dòng đầu. Không kèm toàn bộ body để danh sách nhẹ; lấy /api/logs/{log_id} khi cần. Thông báo chạy giữ nguyên ngôn ngữ gốc.",
      "返回按时间倒序的日志摘要数组：账号身份、操作、模型、单行提示词摘录、发起请求的客户端密钥和任务、status_code、duration、进度/status_text、时间及失败时的 error_summary。响应头 X-Total-Count 是符合筛选条件的总行数，用于分页。筛选条件（均可选，按 AND 组合）：status（success、failed 或 running）、model、token_id、operation、client_key_id、job_id、hours（仅最近 N 小时）、q（在模型、任务 ID、账号邮箱、提示词或响应中查找文本）。limit 默认 100，限制为 1–200；offset 跳过前面的行。为提高列表性能不加载完整请求/响应正文；按需调用 /api/logs/{log_id}。运行时消息保留原语言。"), query={"limit": 50, "offset": 0, "status": "failed", "hours": 24})
_add("GET /api/logs/summary", ("Summarize request logs for a time window", "Tóm tắt nhật ký theo khoảng thời gian", "汇总时间窗口内的请求日志"),
     ("Returns counts (total, success, failed, running), success_rate, the median and 95th-percentile duration of successful requests, the upload cache hit rate (hits and misses for requests that sent images), breakdowns by account, model (top 50) and client key, and buckets for a bar chart. hours selects the window (default 24, 0 = all time, at most 2160). Computed from at most 20000 newest rows of the window; truncated is true when the window had more.",
      "Trả số đếm (total, success, failed, running), success_rate, thời gian trung vị và phân vị 95 của yêu cầu thành công, tỉ lệ trúng cache ảnh đầu vào (hit và miss của yêu cầu có gửi ảnh), thống kê theo tài khoản, model (50 đầu) và khóa client, cùng các cột cho biểu đồ. hours chọn khoảng thời gian (mặc định 24, 0 = toàn bộ, tối đa 2160). Tính trên tối đa 20000 dòng mới nhất của khoảng; truncated là true khi khoảng có nhiều hơn.",
      "返回计数（total、success、failed、running）、success_rate、成功请求的中位数与第 95 百分位耗时、上传缓存命中率（含图片请求的命中与未命中）、按账号、模型（前 50）和客户端密钥的分布，以及柱状图数据。hours 选择窗口（默认 24，0 为全部，最大 2160）。最多基于窗口内最新的 20000 行计算；窗口行数更多时 truncated 为 true。"), query={"hours": 24})
_add("GET /api/logs/retention", ("Read the request log retention setting", "Đọc thiết lập thời gian lưu nhật ký", "读取请求日志保留设置"),
     ("Returns retention_days (0 keeps every log), when the cleanup last ran and how many logs it deleted. The cleanup runs hourly and whenever the setting is saved.",
      "Trả retention_days (0 là giữ toàn bộ), lần dọn gần nhất và số log đã xóa. Việc dọn chạy mỗi giờ và mỗi khi lưu thiết lập.",
      "返回 retention_days（0 表示全部保留）、上次清理时间及删除数量。清理每小时运行一次，保存设置时也会运行。"))
_add("PUT /api/logs/retention", ("Set how long request logs are kept", "Đặt thời gian lưu nhật ký", "设置请求日志保留时长"),
     ("Body {\"retention_days\": N}, a whole number from 0 to 3650. 0 keeps every log; any other value deletes the logs older than N days immediately and then hourly. Returns purged, the number deleted by this call. Deleted logs cannot be recovered.",
      "Body {\"retention_days\": N}, số nguyên từ 0 đến 3650. 0 giữ toàn bộ; giá trị khác xóa ngay log cũ hơn N ngày rồi lặp lại mỗi giờ. Trả purged là số log bị xóa trong lần gọi này. Log đã xóa không khôi phục được.",
      "请求体 {\"retention_days\": N}，0 到 3650 的整数。0 表示全部保留；其他值会立即删除早于 N 天的日志，之后每小时清理一次。返回 purged（本次删除数量）。已删除的日志无法恢复。"),
     body={"retention_days": 30})
_add("GET /api/logs/{log_id}", ("Read full request log detail", "Đọc chi tiết đầy đủ nhật ký", "读取完整请求日志"),
     ("Returns a single log object with request_body and response_body loaded on demand, plus summary metadata and error_summary. Numeric log_id comes from the log list; nonexistent logs return HTTP 404. Payloads may contain prompts, media references and upstream diagnostics, so handle them as privileged data.",
      "Trả một log với request_body và response_body nạp khi cần, metadata tóm tắt và error_summary. log_id số lấy từ danh sách; không tồn tại trả HTTP 404. Body có thể chứa prompt, tham chiếu media và chẩn đoán dịch vụ nên xử lý như dữ liệu đặc quyền.",
      "按需加载单条日志的 request_body、response_body，同时返回摘要元数据和 error_summary。数字 log_id 来自日志列表，不存在返回 HTTP 404。正文可能包含提示词、媒体引用及上游诊断，属于管理数据。"))
_add("DELETE /api/logs", ("Clear all request logs", "Xóa toàn bộ nhật ký yêu cầu", "清空全部请求日志"),
     ("Deletes all saved request logs; no filter or per-log deletion is supported here. Returns success/message; database failure returns HTTP 500. Export any diagnostics you need before calling.",
      "Xóa toàn bộ log yêu cầu đã lưu; không hỗ trợ bộ lọc hoặc xóa từng log tại đây. Trả success/message; lỗi cơ sở dữ liệu trả HTTP 500. Xuất dữ liệu chẩn đoán cần giữ trước khi gọi.",
      "删除全部已保存请求日志，不支持筛选或逐条删除。返回 success/message，数据库错误返回 HTTP 500。调用前请保留所需诊断。"))
_add("GET /api/providers/muse", ("Read the Muse provider settings", "Đọc thiết lập nhà cung cấp Muse", "读取 Muse 提供商设置"),
     ("Returns whether the Muse provider is enabled, the address of the muse2api gateway it talks to, whether its API key and admin key are set (never their values) and the three timeouts. The provider is off by default; while it is off, models named muse-* are not recognised and the Flow path is unchanged.",
      "Trả trạng thái bật/tắt của nhà cung cấp Muse, địa chỉ cổng muse2api, việc khóa API và khóa quản trị đã đặt chưa (không bao giờ trả giá trị) và ba thời gian chờ. Mặc định tắt; khi tắt, model muse-* không được nhận diện và luồng Flow không đổi.",
      "返回 Muse 提供商是否启用、所连 muse2api 网关地址、API Key 与管理 Key 是否已设置（不返回其值）以及三个超时。默认关闭；关闭时不识别 muse-* 模型，Flow 流程不变。"))
_add("PUT /api/providers/muse", ("Change the Muse provider settings", "Đổi thiết lập nhà cung cấp Muse", "修改 Muse 提供商设置"),
     ("Send only the fields to change: enabled, base_url (http or https, no credentials), api_key, admin_key (omitted keeps the stored value, an empty string clears it; the admin key falls back to the API key), chat_timeout, image_timeout, video_timeout (10-3600 seconds). Invalid values return HTTP 400 and change nothing.",
      "Chỉ gửi trường cần đổi: enabled, base_url (http hoặc https, không kèm thông tin đăng nhập), api_key, admin_key (bỏ qua là giữ giá trị đã lưu, chuỗi rỗng là xóa; khóa quản trị mặc định dùng khóa API), chat_timeout, image_timeout, video_timeout (10-3600 giây). Giá trị sai trả HTTP 400 và không đổi gì.",
      "只发送要修改的字段：enabled、base_url（http 或 https，不含凭据）、api_key、admin_key（省略表示保持原值，空字符串表示清除；管理 Key 默认使用 API Key）、chat_timeout、image_timeout、video_timeout（10-3600 秒）。无效值返回 HTTP 400 且不做任何修改。"),
     body={"enabled": True, "base_url": "http://127.0.0.1:18610", "api_key": "<MUSE_GATEWAY_API_KEY>"})
_add("POST /api/providers/muse/test", ("Test the connection to the Muse gateway", "Kiểm tra kết nối tới cổng Muse", "测试与 Muse 网关的连接"),
     ("Calls the gateway's /readyz, /v1/models and /admin/status and reports reachable, api_key_ok, admin_key_ok, the driver it runs (mock answers with fake data), its account counts and the muse-* models it serves. Always HTTP 200; read the flags.",
      "Gọi /readyz, /v1/models và /admin/status của cổng rồi báo reachable, api_key_ok, admin_key_ok, driver đang chạy (mock trả dữ liệu giả), số tài khoản và các model muse-* nó phục vụ. Luôn HTTP 200; đọc các cờ.",
      "调用网关的 /readyz、/v1/models 和 /admin/status，返回 reachable、api_key_ok、admin_key_ok、所运行的驱动（mock 返回假数据）、账号数量及其提供的 muse-* 模型。始终 HTTP 200，请检查各标志。"))
_add("POST /api/providers/muse/key-from-file", ("Use the API key of the muse2api on this machine", "Dùng API key của muse2api trên máy này", "使用本机 muse2api 的 API Key"),
     ("Reads data/api_key of a muse2api that runs on this machine (the folder named by FLOW2API_MUSE2API_DIR, a muse2api folder beside this project, or ~/muse2api, ~/Projects/muse2api), saves it as the gateway API key and checks it. Only for a loopback gateway address (HTTP 400 gateway_not_local otherwise). A key the gateway refuses is not kept (HTTP 409 key_file_rejected); a saved admin key the gateway refuses while the new key works is cleared (admin_key_cleared). A missing file is HTTP 404 key_file_not_found, a gateway that is down HTTP 502. The key is never returned.",
      "Đọc data/api_key của muse2api chạy trên máy này (thư mục trong FLOW2API_MUSE2API_DIR, thư mục muse2api cạnh dự án này, hoặc ~/muse2api, ~/Projects/muse2api), lưu làm API key của cổng rồi kiểm tra. Chỉ dùng cho địa chỉ cổng loopback (nếu không trả HTTP 400 gateway_not_local). Key bị cổng từ chối sẽ không được giữ (HTTP 409 key_file_rejected); admin key đã lưu bị cổng từ chối trong khi key mới dùng được sẽ bị xóa (admin_key_cleared). Không thấy file trả HTTP 404 key_file_not_found, cổng không chạy trả HTTP 502. Không bao giờ trả key về.",
      "读取本机运行的 muse2api 的 data/api_key（FLOW2API_MUSE2API_DIR 指定的目录、本项目旁边的 muse2api 目录，或 ~/muse2api、~/Projects/muse2api），保存为网关 API Key 并检查。仅适用于回环网关地址（否则返回 HTTP 400 gateway_not_local）。网关拒绝的 Key 不会保留（HTTP 409 key_file_rejected）；已保存的管理 Key 被网关拒绝而新 Key 可用时会被清除（admin_key_cleared）。找不到文件返回 HTTP 404 key_file_not_found，网关不可用返回 HTTP 502。Key 不会被返回。"))
_add("GET /api/providers/muse/accounts", ("List the Muse gateway accounts", "Liệt kê tài khoản của cổng Muse", "列出 Muse 网关账号"),
     ("Returns the gateway's muse.ai accounts without their cookies: label, status, enabled, cooldown, last error, use counts, whether a proxy is set, the earliest cookie expiry and the quota snapshot when the gateway has one. The gateway being down returns HTTP 502.",
      "Trả các tài khoản muse.ai của cổng, không kèm cookie: nhãn, trạng thái, bật/tắt, thời gian nghỉ, lỗi gần nhất, số lần dùng, có proxy hay không, hạn cookie sớm nhất và hạn mức khi cổng có. Cổng không chạy trả HTTP 502.",
      "返回网关中的 muse.ai 账号（不含 Cookie）：标签、状态、是否启用、冷却、最近错误、使用次数、是否设置代理、最早 Cookie 过期时间，网关提供时还有额度快照。网关不可用返回 HTTP 502。"))
_add("POST /api/providers/muse/login", ("Open Chrome to sign in to muse.ai", "Mở Chrome để đăng nhập muse.ai", "打开 Chrome 登录 muse.ai"),
     ("Asks the gateway to open a Chrome window on the machine that runs it. Sign in there, including any one-time code; the session cookies are imported as a new or updated gateway account. Returns at once; poll GET /api/providers/muse/login. label names a new account, timeout (30-1800 s) is how long the gateway waits.",
      "Yêu cầu cổng mở cửa sổ Chrome trên máy chạy cổng. Đăng nhập ở đó, kể cả mã một lần; cookie phiên được nhập thành tài khoản mới hoặc cập nhật tài khoản của cổng. Trả về ngay; thăm dò GET /api/providers/muse/login. label đặt tên tài khoản mới, timeout (30-1800 giây) là thời gian cổng chờ.",
      "让网关在其所在机器上打开 Chrome 窗口。在窗口中登录（含一次性验证码），会话 Cookie 将作为新账号或更新后的账号导入网关。立即返回；请轮询 GET /api/providers/muse/login。label 为新账号命名，timeout（30-1800 秒）为网关等待时长。"),
     body={"label": "<ACCOUNT_LABEL>", "timeout": 600})
_add("GET /api/providers/muse/login", ("Read the Muse sign-in progress", "Đọc tiến trình đăng nhập Muse", "读取 Muse 登录进度"),
     ("Returns the state of the sign-in started above: idle (nothing running; message \"cancelled\" after a cancel), starting, waiting, done or error, with a message, the label and the imported account id.",
      "Trả trạng thái lần đăng nhập đã bắt đầu ở trên: idle (không chạy gì; message \"cancelled\" sau khi hủy), starting, waiting, done hoặc error, kèm thông điệp, nhãn và id tài khoản đã nhập.",
      "返回上面发起的登录状态：idle（无任务；取消后 message 为 \"cancelled\"）、starting、waiting、done 或 error，附带消息、标签和已导入的账号 ID。"))
_add("DELETE /api/providers/muse/login", ("Cancel the Muse sign-in", "Hủy đăng nhập Muse", "取消 Muse 登录"),
     ("Closes the Chrome window of a sign-in that is still waiting and returns its final state.",
      "Đóng cửa sổ Chrome của lần đăng nhập còn đang chờ và trả trạng thái cuối.",
      "关闭仍在等待中的登录所用的 Chrome 窗口，并返回最终状态。"))
_add("POST /api/providers/muse/accounts", ("Add a muse.ai account from cookies", "Thêm tài khoản muse.ai từ cookie", "用 Cookie 添加 muse.ai 账号"),
     ("Body {label, cookies, proxy}. cookies is a Cookie header string (\"a=1; b=2\"), a {name: value} object or a cookie export (a list of objects such as EditThisCookie's). The cookies hatch_sess and hatch_native_auth_device are required; a missing one returns HTTP 400. Cookies that belong to an account the gateway already has refresh that account (created is false) and make it usable again. The cookies are sent to the gateway and never returned.",
      "Body {label, cookies, proxy}. cookies là chuỗi header Cookie (\"a=1; b=2\"), đối tượng {tên: giá trị} hoặc bản xuất cookie (danh sách đối tượng, ví dụ của EditThisCookie). Bắt buộc có hatch_sess và hatch_native_auth_device; thiếu một cái trả HTTP 400. Cookie thuộc tài khoản cổng đã có thì làm mới tài khoản đó (created là false) và dùng lại được. Cookie chỉ gửi cho cổng, không bao giờ trả lại.",
      "请求体 {label, cookies, proxy}。cookies 可以是 Cookie 请求头字符串（\"a=1; b=2\"）、{名称: 值} 对象，或 Cookie 导出（如 EditThisCookie 的对象列表）。必须包含 hatch_sess 和 hatch_native_auth_device，缺少任一返回 HTTP 400。属于网关已有账号的 Cookie 会刷新该账号（created 为 false）并使其重新可用。Cookie 只发送给网关，不会返回。"),
     body={"label": "<ACCOUNT_LABEL>", "cookies": "hatch_sess=<VALUE>; hatch_native_auth_device=<VALUE>", "proxy": ""})
_add("PATCH /api/providers/muse/accounts/{account_id}", ("Change a muse.ai account", "Sửa tài khoản muse.ai", "修改 muse.ai 账号"),
     ("Send only what changes: enabled (false stops the gateway using the account), label, proxy (empty means the gateway's own network; an address such as socks5://host:port routes this account through it). account_id comes from the account list and looks like acc_xxxx; anything else is HTTP 404.",
      "Chỉ gửi phần đổi: enabled (false là cổng ngừng dùng tài khoản), label, proxy (rỗng là mạng của cổng; địa chỉ như socks5://host:port là đi qua proxy đó). account_id lấy từ danh sách tài khoản, dạng acc_xxxx; giá trị khác trả HTTP 404.",
      "只发送要修改的内容：enabled（false 表示网关不再使用该账号）、label、proxy（空表示使用网关自己的网络；如 socks5://host:port 则该账号走此代理）。account_id 来自账号列表，形如 acc_xxxx，其他值返回 HTTP 404。"),
     body={"enabled": False})
_add("DELETE /api/providers/muse/accounts/{account_id}", ("Delete a muse.ai account from the gateway", "Xóa tài khoản muse.ai khỏi cổng", "从网关删除 muse.ai 账号"),
     ("Removes the account and its saved cookies from the gateway. It cannot be undone; sign in again to add it back.",
      "Xóa tài khoản và cookie đã lưu khỏi cổng. Không hoàn tác được; muốn dùng lại phải đăng nhập lại.",
      "从网关删除该账号及其已保存的 Cookie，无法撤销；需要重新登录才能再添加。"))
_add("POST /api/providers/muse/accounts/{account_id}/reset", ("Give a muse.ai account another chance", "Cho tài khoản muse.ai thêm cơ hội", "重置 muse.ai 账号状态"),
     ("Clears the account's error, cooldown and blocks so the gateway tries it again. It does not fix expired cookies: an account marked invalid because the session ended needs a new sign-in.",
      "Xóa lỗi, thời gian nghỉ và chặn của tài khoản để cổng thử lại. Không sửa được cookie hết hạn: tài khoản bị đánh dấu invalid vì phiên đã hết cần đăng nhập lại.",
      "清除账号的错误、冷却和限制，让网关重新尝试。无法修复已过期的 Cookie：因会话结束而被标记为 invalid 的账号需要重新登录。"))
_add("POST /api/providers/muse/accounts/{account_id}/renew", ("Renew a muse.ai session", "Gia hạn phiên muse.ai", "续期 muse.ai 会话"),
     ("Asks the gateway to renew the account's session cookies and wake its machine. Returns ok, and error when the session is no longer valid (the account is then marked invalid).",
      "Yêu cầu cổng gia hạn cookie phiên của tài khoản và đánh thức máy của nó. Trả ok, và error khi phiên không còn hợp lệ (tài khoản khi đó bị đánh dấu invalid).",
      "让网关续期该账号的会话 Cookie 并唤醒其机器。返回 ok；会话已失效时返回 error（账号随后被标记为 invalid）。"))
_add("POST /api/providers/muse/accounts/{account_id}/quota", ("Read the usage of a muse.ai account", "Đọc hạn mức dùng của tài khoản muse.ai", "读取 muse.ai 账号的用量"),
     ("Asks the gateway for the account's muse.ai usage: plan, used_percent (of the weekly allowance), resets (when it renews) and extra_left (extra tokens, as muse.ai words them). The gateway caches the reading for a while; ?refresh=true reads the page again. quota is null when muse.ai showed no figures. The account list carries the last reading and, in blocked, the kinds (image, video) the gateway has paused for that account until the given time.",
      "Hỏi cổng hạn mức dùng của tài khoản trên muse.ai: plan, used_percent (phần đã dùng của hạn mức tuần), resets (ngày làm mới) và extra_left (token thêm, nguyên văn muse.ai). Cổng lưu đệm kết quả một lúc; ?refresh=true đọc lại trang. quota là null khi muse.ai không hiện số liệu. Danh sách tài khoản kèm lần đọc gần nhất và blocked: các loại (image, video) mà cổng đang tạm dừng cho tài khoản đó đến thời điểm cho trước.",
      "向网关查询该账号在 muse.ai 的用量：plan、used_percent（本周额度已用比例）、resets（刷新时间）和 extra_left（额外 token，原文）。网关会缓存一段时间；?refresh=true 会重新读取页面。muse.ai 未显示数字时 quota 为 null。账号列表带有最近一次读数，以及 blocked：网关为该账号暂停的类型（image、video）及恢复时间。"))
_add("GET /media/muse/{name}", ("Download a file made by Muse", "Tải tệp do Muse tạo", "下载 Muse 生成的文件"),
     ("Streams an image or video that the muse gateway generated. No authentication: the names are random, and the link is what a muse-image or muse-video answer contains. Returns HTTP 404 when the provider is off or the file is gone (the gateway keeps files for 14 days by default).",
      "Truyền tệp ảnh hoặc video do cổng muse tạo. Không xác thực: tên là ngẫu nhiên và liên kết này nằm trong câu trả lời của muse-image hoặc muse-video. Trả HTTP 404 khi nhà cung cấp tắt hoặc tệp đã mất (cổng giữ tệp 14 ngày theo mặc định).",
      "流式返回 muse 网关生成的图片或视频。无需认证：名称随机，该链接就包含在 muse-image 或 muse-video 的回复中。提供商关闭或文件已不存在时返回 HTTP 404（网关默认保留文件 14 天）。"), auth=None)

_add("GET /api/admin/config", ("Read admin settings and API key", "Đọc cấu hình quản trị và khóa API", "读取管理设置与 API Key"),
     ("Returns flat admin_username/api_key/error_ban_threshold/debug_enabled fields. api_key is the actual generation API credential, not a masked display value or admin session. debug_enabled reflects current in-memory state. Keep this response within the management interface.",
      "Trả các trường phẳng admin_username/api_key/error_ban_threshold/debug_enabled. api_key là khóa tạo nội dung thật, không phải giá trị che hay phiên quản trị. debug_enabled phản ánh bộ nhớ hiện tại. Chỉ dùng phản hồi trong giao diện quản trị.",
      "直接返回 admin_username/api_key/error_ban_threshold/debug_enabled。api_key 是实际生成凭据，并非脱敏显示或管理会话。debug_enabled 反映当前内存状态。响应应仅供管理界面使用。"))
_add("POST /api/admin/config", ("Set automatic account error threshold", "Đặt ngưỡng lỗi tài khoản", "设置账号错误阈值"),
     ("Updates only integer error_ban_threshold in the saved admin configuration and returns success/message. Other admin settings have separate endpoints. The request schema does not declare a minimum or maximum for this integer.",
      "Chỉ cập nhật số nguyên error_ban_threshold trong cấu hình quản trị đã lưu và trả success/message. Cấu hình khác có đường dẫn riêng. Schema không khai báo mức nhỏ/lớn nhất cho số này.",
      "仅更新已保存管理配置中的整数 error_ban_threshold，返回 success/message。其他管理设置使用各自接口；请求模型未声明此整数的最小或最大值。"), body={"error_ban_threshold": 3})
_add("POST /api/admin/apikey", ("Rotate the generation API key", "Đổi khóa API tạo nội dung", "更换生成 API Key"),
     ("Saves new_api_key and reloads runtime configuration immediately. Existing external clients must switch to the new generation key; this does not replace admin login credentials or the plugin connection token. Returns success/message. No nonempty/minimum-length constraint is declared in the request schema.",
      "Lưu new_api_key và nạp lại cấu hình ngay. Máy khách ngoài cần đổi sang khóa tạo mới; thao tác không đổi đăng nhập quản trị hoặc token plugin. Trả success/message. Schema không khai báo ràng buộc không rỗng/độ dài tối thiểu.",
      "保存 new_api_key 并立即重载配置，外部客户端需改用新生成密钥。此操作不更改管理登录凭据或插件连接令牌。返回 success/message；请求模型未声明非空或最短长度限制。"), body={"new_api_key": "<NEW_GENERATION_API_KEY>"})
_add("POST /api/admin/debug", ("Toggle temporary debug logging", "Bật/tắt log debug tạm thời", "切换临时调试日志"),
     ("Changes boolean enabled in memory only and returns success/message/enabled. It is intentionally not persisted to the database and debug mode is disabled again on restart. Failures return HTTP 500. Use temporarily while reproducing an issue.",
      "Đổi boolean enabled chỉ trong bộ nhớ và trả success/message/enabled. Cố ý không lưu cơ sở dữ liệu; debug tắt lại khi khởi động lại. Lỗi trả HTTP 500. Dùng tạm khi tái hiện sự cố.",
      "仅在内存中更改布尔 enabled，返回 success/message/enabled，不写入数据库，重启后调试模式再次关闭。失败返回 HTTP 500。适合临时复现问题时使用。"), body={"enabled": True})

_add("GET /api/token-refresh/config", ("Read automatic credential refresh settings", "Đọc cấu hình làm mới tự động", "读取自动凭据刷新设置"),
     ("Returns success/config with at_auto_refresh_enabled=true, protocol_refresh_enabled and refresh_interval_minutes. AT automatic refresh is always enabled; the configurable switch governs protocol/Cookie refresh. Per-account intervals are visible in the account list.",
      "Trả success/config với at_auto_refresh_enabled=true, protocol_refresh_enabled, refresh_interval_minutes. Tự làm mới AT luôn bật; công tắc cấu hình điều khiển làm mới protocol/cookie. Chu kỳ riêng từng tài khoản xem trong danh sách tài khoản.",
      "返回 success/config，含固定 true 的 at_auto_refresh_enabled、protocol_refresh_enabled 和 refresh_interval_minutes。AT 自动刷新始终启用；可配置开关控制协议/Cookie 刷新。账号专属间隔可在账号列表查看。"))
_add("POST /api/token-refresh/enabled", ("Toggle protocol credential refresh", "Bật/tắt làm mới protocol", "切换协议凭据刷新"),
     ("Optional JSON body; enabled absent/null makes no change. A supplied enabled value is converted with Python bool(), so send JSON true/false rather than strings. Changes the protocol-refresh switch only; AT refresh stays enabled. Returns success/message.",
      "Body JSON tùy chọn; thiếu/null enabled thì không đổi. Giá trị gửi được chuyển bằng bool() Python, hãy dùng true/false JSON thay vì chuỗi. Chỉ đổi công tắc làm mới protocol; AT vẫn luôn bật. Trả success/message.",
      "JSON 正文可省略；enabled 缺失/null 时不更改。提供的值通过 Python bool() 转换，应发送 JSON true/false 而不是字符串。仅控制协议刷新，AT 刷新始终启用。返回 success/message。"), body={"enabled": True}, fields={"enabled": "Optional boolean; absent/null preserves the setting. Send JSON booleans; nonempty strings are truthy."})
_add("POST /api/token-refresh/config", ("Save refresh interval and apply to accounts", "Lưu chu kỳ và áp dụng tài khoản", "保存刷新间隔并应用到账号"),
     ("Optional enabled and refresh_interval_minutes update global protocol-refresh settings; interval range is 1–10080 minutes. apply_to_tokens defaults false. When true and an interval is supplied, also overwrites all saved accounts' refresh intervals. Returns success/applied_to_tokens/config, including the always-true AT refresh indicator.",
      "enabled và refresh_interval_minutes tùy chọn đổi cấu hình protocol toàn cục; khoảng 1–10080 phút. apply_to_tokens mặc định false. Nếu true và có chu kỳ thì ghi đè chu kỳ của tất cả tài khoản lưu. Trả success/applied_to_tokens/config gồm chỉ báo AT luôn true.",
      "可选 enabled 和 refresh_interval_minutes 更新全局协议刷新设置，间隔范围为 1–10080 分钟。apply_to_tokens 默认 false；设为 true 且提供间隔时，同时覆盖全部已保存账号的刷新间隔。返回 success/applied_to_tokens/config，含始终为 true 的 AT 刷新标志。"), body={"enabled": True, "refresh_interval_minutes": 30, "apply_to_tokens": False})

_add("GET /api/cache/config", ("Read generated media cache settings", "Đọc cấu hình bộ nhớ đệm media", "读取生成媒体缓存设置"),
     ("Returns success/config with enabled, timeout, base_url and effective_base_url. Empty base_url reports the legacy effective fallback http://127.0.0.1:8000; configure a client-reachable public origin when cached URLs must work outside the server. This is generated-file caching, not prompt/response deduplication.",
      "Trả success/config gồm enabled, timeout, base_url, effective_base_url. base_url rỗng báo dự phòng cũ http://127.0.0.1:8000; đặt origin công khai mà máy khách truy cập được khi URL cache cần dùng ngoài máy chủ. Đây là cache tệp tạo ra, không khử trùng lặp prompt/phản hồi.",
      "返回 success/config，含 enabled、timeout、base_url、effective_base_url。base_url 为空时报告历史回退 http://127.0.0.1:8000；缓存链接需供外部客户端访问时，应配置其可访问的公开源地址。这是生成文件缓存，不是提示词/响应去重。"))
_add("POST /api/cache/enabled", ("Toggle generated media caching", "Bật/tắt cache media tạo ra", "切换生成媒体缓存"),
     ("Reads enabled with a default of false, persists it, reloads config and refreshes the cache cleanup task. Sending {} therefore disables caching. Returns success/message; this route does not purge all existing files.",
      "Đọc enabled mặc định false, lưu, nạp lại cấu hình và làm mới tác vụ dọn cache. Gửi {} sẽ tắt cache. Trả success/message; đường dẫn không xóa toàn bộ tệp hiện có.",
      "enabled 默认 false，保存后重载配置并刷新缓存清理任务，因此发送 {} 会关闭缓存。返回 success/message；此接口不清空所有现有文件。"), body={"enabled": True}, fields={"enabled": "Boolean; defaults false when omitted."})
_add("POST /api/cache/config", ("Update complete cache configuration", "Cập nhật cấu hình cache", "更新完整缓存配置"),
     ("Accepts optional enabled, timeout (seconds), base_url. Omitted/null values preserve settings through the persistence layer. timeout is converted to an integer and must be >=0, otherwise HTTP 400. Saves, hot-reloads settings and refreshes cleanup timing; returns success/message. Use base_url for externally reachable generated-file links.",
      "Nhận enabled, timeout (giây), base_url tùy chọn. Giá trị thiếu/null giữ cấu hình qua lớp lưu. timeout chuyển sang số nguyên và phải >=0, nếu sai trả HTTP 400. Lưu, áp dụng ngay và làm mới lịch dọn; trả success/message. Dùng base_url để liên kết tệp tạo truy cập được từ ngoài.",
      "接受可选 enabled、timeout（秒）、base_url，省略/null 由持久化层保留原设置。timeout 会转换为整数且必须 >=0，否则 HTTP 400。保存并立即刷新配置和清理时间，返回 success/message。base_url 用于生成外部可访问的文件链接。"),
     body={"enabled": True, "timeout": 7200, "base_url": "https://<PUBLIC_FLOW2API_HOST>"}, fields={"enabled": "Optional boolean; omitted/null preserves saved value.", "timeout": "Optional integer seconds >=0; conversion or negative values cause HTTP 400.", "base_url": "Optional generated-file public base URL; empty string clears explicit base URL."})
_add("POST /api/cache/base-url", ("Set the generated media public base URL", "Đặt URL công khai của media", "设置生成媒体公开基地址"),
     ("Updates only base_url (default empty string), reloads config and refreshes cleanup task. Returns success/message. Sending {} clears the explicit base URL; include the external scheme/host/port used by consumers when setting it.",
      "Chỉ đổi base_url (mặc định chuỗi rỗng), nạp lại cấu hình và làm mới tác vụ dọn. Trả success/message. Gửi {} xóa URL chỉ định; khi đặt, dùng scheme/host/cổng mà máy khách truy cập.",
      "仅更新 base_url（默认空字符串），重载配置并刷新清理任务。返回 success/message。发送 {} 会清除显式基地址；设置时应使用客户端实际访问的协议、主机及端口。"), body={"base_url": "https://<PUBLIC_FLOW2API_HOST>"}, fields={"base_url": "String; defaults empty, clearing the explicit URL."})

_CAPTCHA_BODY = {
    "captcha_method": "personal", "yescaptcha_api_key": "<OPTIONAL_YESCAPTCHA_KEY>",
    "yescaptcha_base_url": "https://<YESCAPTCHA_HOST>", "yescaptcha_task_type": "RecaptchaV3TaskProxylessM1S9",
    "capmonster_api_key": "<OPTIONAL_CAPMONSTER_KEY>", "capmonster_base_url": "https://<CAPMONSTER_HOST>",
    "ezcaptcha_api_key": "<OPTIONAL_EZCAPTCHA_KEY>", "ezcaptcha_base_url": "https://<EZCAPTCHA_HOST>",
    "capsolver_api_key": "<OPTIONAL_CAPSOLVER_KEY>", "capsolver_base_url": "https://<CAPSOLVER_HOST>",
    "captcharun_api_key": "<OPTIONAL_CAPTCHARUN_KEY>", "captcharun_base_url": "https://<CAPTCHARUN_HOST>",
    "twocaptcha_api_key": "<OPTIONAL_2CAPTCHA_KEY>", "twocaptcha_base_url": "https://<2CAPTCHA_HOST>",
    "remote_browser_base_url": "https://<REMOTE_BROWSER_HOST>", "remote_browser_api_key": "<OPTIONAL_REMOTE_BROWSER_KEY>",
    "remote_browser_timeout": 60, "browser_proxy_enabled": False, "browser_proxy_url": "<OPTIONAL_BROWSER_PROXY_URL>",
    "browser_count": 1, "personal_project_pool_size": 4, "personal_max_resident_tabs": 5,
    "browser_personal_fresh_restart_every_n_solves": 10, "personal_idle_tab_ttl_seconds": 600,
}
_CAPTCHA_FIELDS = {
    "captcha_method": "Supported operational modes: yescaptcha, flow2api_team, captcharun, twocaptcha, capmonster, ezcaptcha, capsolver, browser, personal, managed, remote_browser, extension. managed mints reCAPTCHA tokens headless inside each account's own signed-in Chrome profile (managed browser session required, no third-party solver cost). Lowercased; empty/missing becomes yescaptcha. Unknown strings are not rejected here and can fail during solving.",
    "yescaptcha_task_type": "One of RecaptchaV3TaskProxyless, RecaptchaV3TaskProxylessM1, RecaptchaV3TaskProxylessM1S7, RecaptchaV3TaskProxylessM1S9; invalid/missing falls back to M1S9 (0.9).",
    "remote_browser_timeout": "Integer seconds, default 60, minimum 5; invalid integer returns success=false.",
    "remote_browser_base_url": "HTTP(S) base URL; required nonempty in remote_browser mode.",
    "remote_browser_api_key": "String API key for remote service; required nonempty in remote_browser mode; distinct from local API key.",
    "browser_proxy_enabled": "Boolean, defaults false on each call; disabled passes None for proxy URL.",
    "browser_proxy_url": "Defaults empty; when enabled/nonempty requires http/https/socks5/socks5h host:port, optional user:password; bare host:port is accepted by local validation.",
    "browser_count": "Integer browser slots; default 1, clamped 1–20.",
    "personal_project_pool_size": "Optional integer; persisted range clamped 1–50; retained if omitted.",
    "personal_max_resident_tabs": "Optional integer; persisted range clamped 1–50; retained if omitted.",
    "browser_personal_fresh_restart_every_n_solves": "Integer >=0; default 10 on each call; 0 disables restart after solve count.",
    "personal_idle_tab_ttl_seconds": "Optional integer seconds; persisted minimum 60; retained if omitted.",
    "twocaptcha_base_url": "Optional HTTP(S) string; blank normalizes to provider default, invalid type/URL returns success=false.",
    "twocaptcha_api_key": "Optional string; invalid type returns success=false.",
}
for _provider in ("yescaptcha", "capmonster", "ezcaptcha", "capsolver", "captcharun"):
    _CAPTCHA_FIELDS[f"{_provider}_api_key"] = "Optional provider credential string; omitted preserves saved value. Use your own key only for the selected provider."
    _CAPTCHA_FIELDS[f"{_provider}_base_url"] = "Optional provider service base URL; omitted preserves saved value."
_add("POST /api/captcha/config", ("Configure CAPTCHA provider and browser runtime", "Cấu hình CAPTCHA và môi trường trình duyệt", "配置 CAPTCHA 服务与浏览器环境"),
     ("Configures API providers, extension, local browser/personal or remote_browser modes. The example lists every accepted dictionary field; replace only fields needed for your selected mode and omit unused provider placeholders. This is not a pure partial update: missing captcha_method normalizes to yescaptcha; browser_proxy_enabled/count/remote timeout/restart count have per-call defaults. Provider keys/base URLs and optional personal pool settings can be retained when omitted. Team service address/key/task type are fixed in code, not writable request fields. remote_browser requires its base URL and key in this request. Returns success/message plus runtime_prepare_started/runtime_prepare_message/runtime_status_method. Browser/personal preparation runs in the background; poll runtime-status instead of treating save success as runtime readiness. Many validation failures return HTTP 200 with success=false. Inspect both body and status.",
      "Cấu hình nhà cung cấp API, extension, browser/personal cục bộ hoặc remote_browser. Ví dụ liệt kê mọi trường dictionary được nhận; chỉ thay trường cần cho chế độ chọn và bỏ giữ chỗ nhà cung cấp không dùng. Đây không phải cập nhật từng phần thuần túy: thiếu captcha_method sẽ thành yescaptcha; browser_proxy_enabled/count, timeout từ xa và số lần giải trước khởi động lại có mặc định mỗi lần gọi. Khóa/URL nhà cung cấp và cấu hình pool personal tùy chọn có thể giữ khi bỏ qua. Địa chỉ/khóa/loại tác vụ dịch vụ nhóm cố định trong mã, không ghi bằng body. remote_browser yêu cầu URL và khóa trong yêu cầu này. Trả success/message cùng runtime_prepare_started/runtime_prepare_message/runtime_status_method. Chuẩn bị browser/personal chạy nền; thăm dò runtime-status, không coi lưu thành công là sẵn sàng. Nhiều lỗi trả HTTP 200 và success=false, cần đọc cả hai.",
      "配置 API 服务、extension、本地 browser/personal 或 remote_browser 模式。示例列出全部字典请求字段；按所选模式填写需要的字段并省略无关服务占位值。此接口不是纯局部更新：缺失 captcha_method 会变成 yescaptcha；browser_proxy_enabled/count、远程超时和重启计数每次调用都有默认值。省略服务密钥/地址及可选 personal 池设置可保留原值。团队服务地址、密钥和任务类型固定在代码中，不能通过请求修改。remote_browser 要求本次请求中提供地址与密钥。返回 success/message 及 runtime_prepare_started/runtime_prepare_message/runtime_status_method。browser/personal 环境准备在后台执行，应轮询 runtime-status，保存成功不代表运行环境已就绪。许多校验失败返回 HTTP 200、success=false，需同时检查正文和状态。"), body=_CAPTCHA_BODY, fields=_CAPTCHA_FIELDS)
_add("GET /api/captcha/config", ("Read CAPTCHA provider configuration", "Đọc cấu hình nhà cung cấp CAPTCHA", "读取 CAPTCHA 服务配置"),
     ("Returns flat provider credentials/base URLs, method, browser/proxy/personal runtime settings and fixed team-service information. Saved provider API keys and the remote-browser key are returned as configured; only the fixed team key is masked. This endpoint is privileged and its payload must not be copied into public examples. Read before editing to preserve fields with per-call defaults.",
      "Trả dạng phẳng khóa/URL nhà cung cấp, chế độ, cấu hình browser/proxy/personal và thông tin dịch vụ nhóm cố định. Khóa nhà cung cấp và khóa trình duyệt từ xa được trả đúng cấu hình; chỉ khóa nhóm cố định được che. Dữ liệu đặc quyền, không sao chép vào ví dụ công khai. Đọc trước khi sửa để giữ các trường có mặc định mỗi lần gọi.",
      "直接返回服务凭据/基地址、模式、浏览器/代理/personal 设置及固定团队服务信息。已保存的服务 API Key 和远程浏览器密钥按配置原样返回，仅固定团队密钥被脱敏。此响应属于管理数据，不应复制进公共示例。编辑前读取配置，有助于保留具有调用默认值的字段。"))
_add("GET /api/captcha/runtime-status", ("Poll local browser runtime readiness", "Thăm dò môi trường trình duyệt", "轮询本地浏览器环境状态"),
     ("method defaults browser and must be browser or personal (case-insensitive after trimming), otherwise HTTP 400. Returns preparation state/progress/messages plus method and task_running. This only inspects an existing background preparation task; it does not install or launch a runtime by itself. Start preparation by saving the relevant CAPTCHA mode.",
      "method mặc định browser và phải browser hoặc personal (sau bỏ khoảng trắng/chuyển chữ thường), nếu khác HTTP 400. Trả trạng thái/tiến độ/thông báo chuẩn bị cùng method, task_running. Chỉ xem tác vụ nền hiện có, không tự cài/chạy môi trường. Bắt đầu chuẩn bị bằng cách lưu chế độ CAPTCHA tương ứng.",
      "method 默认 browser，去空格转小写后必须为 browser 或 personal，否则 HTTP 400。返回准备状态/进度/消息及 method、task_running。仅检查已有后台准备任务，不会自行安装或启动环境；保存对应 CAPTCHA 模式可开始准备。"), query={"method": "personal"})
_add("GET /api/captcha/browser-stats", ("Inspect existing headed-browser slots", "Xem các phiên browser hiện có", "查看现有有头浏览器槽位"),
     ("Inspects existing browser-mode service without initializing it. Returns captcha_method/running/browsers and service statistics when already instantiated. Other CAPTCHA modes or an unstarted browser service return running=false and browsers=[]. It does not report personal-mode tabs or prove provider health.",
      "Xem dịch vụ chế độ browser hiện có mà không khởi tạo. Trả captcha_method/running/browsers và thống kê khi đã tạo phiên. Chế độ khác hoặc browser chưa chạy trả running=false, browsers=[]. Không báo tab personal hay chứng minh sức khỏe nhà cung cấp.",
      "检查已有 browser 模式服务，不会初始化它。已实例化时返回 captcha_method/running/browsers 及服务统计；其他模式或尚未启动时返回 running=false、browsers=[]。不展示 personal 标签页，也不能证明服务健康。"))
_add("POST /api/captcha/score-test", ("Run a live CAPTCHA score diagnostic", "Chạy chẩn đoán điểm CAPTCHA thực", "执行实时 CAPTCHA 分数诊断"),
     ("Optional body selects website_url/website_key/action/verify_url/enterprise. An omitted body uses model defaults (Flow homepage, homepage action, configured public site key, antcpt verification endpoint, enterprise=false); explicit null values can trigger different fallback target values in the handler. The currently configured CAPTCHA method solves a real challenge and can consume provider credit or start browser work. Result includes success/message, token_acquired, a masked token_preview, timing, verify_http_status/verify_result/score and fingerprint/proxy/request metadata where available. For normal tests, success reflects verification; many failures return HTTP 200 success=false. The CapSolver antcpt fallback only tests token connectivity and returns success=true, connectivity_only=true, verified=false, score=null and verify_http_status=null; it does not measure a score. Browser/personal verification may happen in-page; remote_browser delegates to remote service. This diagnostic score is not a guarantee that Flow generation will succeed, and extension mode may not support the generic score-test target.",
      "Body tùy chọn gồm website_url/website_key/action/verify_url/enterprise. Bỏ body dùng mặc định model (trang Flow, action homepage, site key công khai cấu hình, xác minh antcpt, enterprise=false); giá trị null tường minh có thể kích hoạt đích dự phòng khác trong hàm xử lý. Chế độ CAPTCHA hiện tại giải thử thách thật, có thể tốn số dư hoặc chạy trình duyệt. Trả success/message, token_acquired, token_preview đã che, thời gian, verify_http_status/verify_result/score và fingerprint/proxy/request khi có. Ở phép thử thông thường, success phản ánh xác minh; nhiều lỗi trả HTTP 200 success=false. Fallback antcpt của CapSolver chỉ kiểm tra kết nối lấy token và trả success=true, connectivity_only=true, verified=false, score=null, verify_http_status=null; không đo điểm. Browser/personal có thể xác minh trong trang; remote_browser gọi dịch vụ từ xa. Điểm này không bảo đảm tạo Flow thành công; extension có thể không hỗ trợ đích thử điểm chung.",
      "可选正文指定 website_url/website_key/action/verify_url/enterprise。省略正文使用模型默认值（Flow 首页、homepage 动作、配置的公开站点密钥、antcpt 验证地址、enterprise=false）；显式 null 可能触发处理器中不同的回退目标。当前 CAPTCHA 模式会实际求解，可能消耗服务余额或执行浏览器工作。返回 success/message、token_acquired、脱敏 token_preview、耗时、verify_http_status/verify_result/score，以及可用的指纹/代理/请求元数据。常规测试的 success 反映校验结果；许多失败返回 HTTP 200、success=false。CapSolver antcpt 降级仅检查取码连通性，返回 success=true、connectivity_only=true、verified=false、score=null、verify_http_status=null，并未测量分数。browser/personal 可能在页面内验证，remote_browser 委托远程服务。诊断分数不保证 Flow 生成成功，extension 模式也未必支持通用分数测试目标。"),
     body={"website_url": "https://<AUTHORIZED_TEST_SITE>/", "website_key": "<PUBLIC_RECAPTCHA_SITE_KEY>", "action": "<PAGE_ACTION>", "verify_url": "https://<AUTHORIZED_VERIFY_HOST>/<VERIFY_PATH>", "enterprise": False})

_add("GET /api/plugin/config", ("Read Token Updater connection settings", "Đọc cấu hình kết nối Token Updater", "读取 Token Updater 连接配置"),
     ("Returns success/config with connection_token, connection_url and auto_enable_on_update. The URL points to /api/plugin/update-token and uses the request host/scheme, honoring first x-forwarded-host and valid x-forwarded-proto values. Configure trusted proxy forwarding to obtain the externally usable URL. The returned token authenticates plugin sync/check calls and is separate from CAPTCHA WebSocket/API keys.",
      "Trả success/config gồm connection_token, connection_url, auto_enable_on_update. URL trỏ /api/plugin/update-token theo host/scheme yêu cầu, dùng giá trị đầu x-forwarded-host và x-forwarded-proto hợp lệ. Cấu hình chuyển tiếp proxy tin cậy để có URL ngoài dùng được. Token xác thực đồng bộ/kiểm tra plugin, khác WebSocket CAPTCHA/khóa API.",
      "返回 success/config，含 connection_token、connection_url、auto_enable_on_update。URL 指向 /api/plugin/update-token，按请求主机/协议构造，并使用首个 x-forwarded-host 和有效 x-forwarded-proto。应正确配置可信反向代理转发以得到外部可用地址。此令牌用于插件同步/检查，与 CAPTCHA WebSocket/API Key 不同。"))
_add("POST /api/plugin/config", ("Configure or rotate plugin sync credentials", "Cấu hình/đổi thông tin đồng bộ plugin", "配置或更换插件同步凭据"),
     ("Accepts connection_token (default empty) and auto_enable_on_update (default true). An empty/omitted token generates a new random connection token; {} therefore rotates the credential and resets auto-enable to true. Returns success/message/connection_token/auto_enable_on_update. Reconfigure external Token Updater clients after rotation. This token does not authorize model generation or /captcha_ws.",
      "Nhận connection_token (mặc định rỗng), auto_enable_on_update (mặc định true). Token rỗng/thiếu tạo token kết nối ngẫu nhiên mới; vì vậy {} đổi token và đặt lại tự bật thành true. Trả success/message/connection_token/auto_enable_on_update. Cập nhật Token Updater ngoài sau khi đổi. Token không cấp quyền tạo model hoặc /captcha_ws.",
      "接受 connection_token（默认空）和 auto_enable_on_update（默认 true）。空/省略令牌会生成随机新令牌，因此 {} 会轮换凭据并将自动启用恢复为 true。返回 success/message/connection_token/auto_enable_on_update。更换后需更新外部 Token Updater 客户端；此令牌不能用于模型生成或 /captcha_ws。"),
     body={"connection_token": "<PLUGIN_CONNECTION_TOKEN_OR_EMPTY_TO_GENERATE>", "auto_enable_on_update": True}, fields={"connection_token": "String; missing/empty generates and saves a fresh random token.", "auto_enable_on_update": "Boolean; defaults true on each call; controls re-enabling updated existing accounts."})
_add("POST /api/plugin/update-token", ("Sync validated cookies from Token Updater", "Đồng bộ cookie đã xác minh từ Token Updater", "从 Token Updater 同步已验证 Cookie"),
     ("Token Updater 1.3+ payload requires full google_cookies (1–524288 characters), optional login_account email and protocol_mode=protocol. Unknown body fields are forbidden. Validates cookies first (HTTP 400 on failure), then finds an existing account by email or cookie-session hash; omitted identity can reuse a matching account or a placeholder email. Updates existing credentials or adds an account with automatic refresh and a 30-minute interval. Existing disabled accounts may be re-enabled according to plugin configuration. Returns success/message/action=updated or added; added includes token_id and an auto-enabled update can include auto_enabled=true. Persistence failures return HTTP 500. Does not accept legacy raw ST/AT-only payloads.",
      "Payload Token Updater 1.3+ bắt buộc google_cookies đầy đủ (1–524288 ký tự), login_account email tùy chọn, protocol_mode=protocol. Cấm trường body không khai báo. Xác minh cookie trước (lỗi HTTP 400), tìm tài khoản theo email hoặc hash phiên cookie; thiếu danh tính có thể dùng tài khoản khớp hoặc email tạm. Cập nhật thông tin hoặc thêm tài khoản tự làm mới chu kỳ 30 phút. Tài khoản tắt có thể tự bật theo cấu hình plugin. Trả success/message/action=updated hoặc added; added có token_id, cập nhật tự bật có thể có auto_enabled=true. Lỗi lưu trả HTTP 500. Không nhận payload cũ chỉ ST/AT thuần.",
      "Token Updater 1.3+ 请求必填完整 google_cookies（1–524288 字符），可选 login_account 邮箱及 protocol_mode=protocol，禁止未声明字段。先验证 Cookie（失败 HTTP 400），再按邮箱或 Cookie 会话哈希查找已有账号；省略身份时可复用匹配账号或生成占位邮箱。更新凭据或新增自动刷新、间隔 30 分钟的账号。已有停用账号可按插件配置自动启用。返回 success/message/action=updated 或 added；新增含 token_id，自动启用更新可含 auto_enabled=true。保存失败返回 HTTP 500。不接受旧版纯 ST/AT 请求。"), auth="plugin",
     body={"google_cookies": "<FULL_GOOGLE_FLOW_COOKIE_STRING>", "login_account": "account@example.com", "protocol_mode": "protocol"})
_add("POST /api/plugin/check-tokens", ("Check account status for external syncers", "Kiểm tra trạng thái cho bộ đồng bộ", "供外部同步器检查账号状态"),
     ("Optional body may include emails:[...] for a trimmed, case-insensitive filter. Omitted body, non-list emails or an empty effective filter returns every account. Returns success/tokens with id,email,is_active,needs_refresh,at_expires,last_used_at,protocol_mode,auto_refresh_enabled,refresh_interval_minutes,last_st_refresh_at,last_st_refresh_result and credits. No raw cookies/access credentials are included in this status response. Use needs_refresh to decide which account to resync; the endpoint itself does not refresh credentials.",
      "Body tùy chọn có emails:[...] để lọc sau bỏ khoảng trắng, không phân biệt hoa thường. Bỏ body, emails không phải danh sách hoặc bộ lọc rỗng sẽ trả mọi tài khoản. Trả success/tokens với id,email,is_active,needs_refresh,at_expires,last_used_at,protocol_mode,auto_refresh_enabled,refresh_interval_minutes,last_st_refresh_at,last_st_refresh_result,credits. Phản hồi trạng thái không chứa cookie/thông tin truy cập thô. Dùng needs_refresh chọn tài khoản cần đồng bộ; đường dẫn không tự làm mới.",
      "可选正文提供 emails:[...]，按去空格、忽略大小写的邮箱筛选。省略正文、emails 非列表或有效筛选为空时返回全部账号。返回 success/tokens，含 id,email,is_active,needs_refresh,at_expires,last_used_at,protocol_mode,auto_refresh_enabled,refresh_interval_minutes,last_st_refresh_at,last_st_refresh_result,credits，不含原始 Cookie/访问凭据。可根据 needs_refresh 决定重新同步哪些账号，接口本身不执行刷新。"), auth="plugin", body={"emails": ["<ACCOUNT_EMAIL>"]}, fields={"emails": "Optional array of email strings; empty/missing/non-list means no filter and returns all accounts."})

_add("GET /v1/models", ("List OpenAI-style model IDs", "Liệt kê model dạng OpenAI", "列出 OpenAI 格式模型"),
     ("Returns object=list and data entries with id/object/owned_by/description, including current public video family IDs and concrete variants. Prefer a simple family ID with generationConfig parameters. These are image/video generation routes exposed through a chat-shaped API, not a general conversational LLM catalog. The aliases endpoint additionally lists image and legacy aliases.",
      "Trả object=list và data gồm id/object/owned_by/description, bao gồm tên dòng video công khai và biến thể cụ thể. Ưu tiên tên dòng đơn giản cùng tham số generationConfig. Đây là tạo ảnh/video qua API dạng chat, không phải danh mục LLM hội thoại chung. Đường dẫn aliases bổ sung bí danh ảnh và legacy.",
      "返回 object=list 与 data，条目含 id/object/owned_by/description，包括当前公开视频系列名称和具体变体。建议使用简化系列名与 generationConfig 参数。这些是通过聊天格式暴露的图像/视频生成模型，并非通用对话 LLM 目录。aliases 接口另列出图片及旧版别名。"), auth="api")
_add("GET /v1/models/aliases", ("List simplified model aliases", "Liệt kê bí danh model đơn giản", "列出简化模型别名"),
     ("Returns an OpenAI-style list of base alias IDs with descriptions and is_alias=true. Use an alias with supported generationConfig options to resolve a concrete model; consult model capability notes for valid aspect ratio, resolution and mode combinations. Listing aliases does not perform generation.",
      "Trả danh sách dạng OpenAI gồm bí danh gốc, mô tả và is_alias=true. Dùng bí danh với generationConfig được hỗ trợ để chọn model cụ thể; xem khả năng model cho tổ hợp tỷ lệ, độ phân giải, chế độ hợp lệ. Liệt kê không tạo nội dung.",
      "返回 OpenAI 格式的基础别名列表，含描述与 is_alias=true。可结合支持的 generationConfig 选项解析为具体模型；有效宽高比、分辨率及模式组合应参考模型能力说明。列出别名不执行生成。"), auth="api")
_add(["GET /v1beta/models", "GET /models"], ("List Gemini-compatible models", "Liệt kê model tương thích Gemini", "列出 Gemini 兼容模型"),
     ("Both paths return {models:[...]} using Gemini model resource shapes, including names and supported generation methods. Includes the service's concrete models and simplified aliases. Use the model portion of the returned name in generateContent/streamGenerateContent URLs.",
      "Hai đường dẫn trả {models:[...]} theo tài nguyên model Gemini, gồm tên và phương thức tạo hỗ trợ. Bao gồm model cụ thể và bí danh đơn giản của dịch vụ. Dùng phần model trong tên trả về cho URL generateContent/streamGenerateContent.",
      "两个路径返回 {models:[...]}，使用 Gemini 模型资源格式，含名称和支持的生成方法，包括本服务具体模型与简化别名。生成 URL 中使用返回名称中的模型部分。"), auth="api")
_add(["GET /v1beta/models/{model}", "GET /models/{model}"],
     ("Inspect one Gemini-compatible model", "Xem một model tương thích Gemini", "查看单个 Gemini 兼容模型"),
     ("Looks up the model ID in the local catalog and returns a Gemini model resource. Unknown IDs return HTTP 404 with Gemini-style error {code,message,status}. This does not query Google directly or verify that an eligible account currently has generation capacity.",
      "Tra ID model trong danh mục cục bộ và trả tài nguyên Gemini. ID không biết trả HTTP 404 với lỗi dạng Gemini {code,message,status}. Không truy vấn Google trực tiếp hoặc xác minh tài khoản có dung lượng tạo hiện tại.",
      "在本地目录查找 model ID 并返回 Gemini 模型资源。未知 ID 返回 HTTP 404 与 Gemini 风格 {code,message,status} 错误。不会直接查询 Google，也不验证当前账号是否具有生成容量。"), auth="api")
_add("POST /v1/chat/completions", ("Generate images or videos through OpenAI chat format", "Tạo ảnh/video theo định dạng chat OpenAI", "通过 OpenAI 聊天格式生成图像或视频"),
     ("Unified image/video generation endpoint. model chooses the capability; text and image parts are normalized from messages, with additional supported top-level reference-image fields and generationConfig options defined by the request schema. Supply a nonempty prompt (otherwise HTTP 400). stream=false collects a final OpenAI-style result; stream=true returns SSE deltas and completion framing, so use a streaming parser and allow long-lived connections. This service does not implement general chat reasoning, tool execution or every OpenAI parameter. Upstream/model/account errors may appear in generated result/error payloads; after an SSE response starts, inspect events for failure rather than relying on the initial HTTP 200. Nonstream results expose generated media through the handler's content/media fields, not an Images API data array. Use reference images only with compatible model modes.",
      "Đường dẫn tạo ảnh/video chung. model chọn khả năng; phần văn bản/ảnh được chuẩn hóa từ messages, cùng trường ảnh tham chiếu cấp cao và generationConfig được schema hỗ trợ. Prompt phải không rỗng (nếu không HTTP 400). stream=false gom kết quả dạng OpenAI; stream=true trả delta SSE và khung kết thúc, cần bộ đọc luồng và kết nối dài. Không triển khai suy luận chat chung, thực thi công cụ hay mọi tham số OpenAI. Lỗi upstream/model/tài khoản có thể nằm trong payload lỗi; sau khi SSE bắt đầu phải kiểm tra sự kiện thay vì chỉ HTTP 200 ban đầu. Kết quả không luồng cung cấp media qua content/trường media của handler, không phải mảng data Images API. Chỉ dùng ảnh tham chiếu với chế độ model tương thích.",
      "统一图像/视频生成接口。model 决定能力，messages 中的文字/图像部分会被规范化，同时支持请求模型定义的顶层参考图字段和 generationConfig。提示词不能为空，否则 HTTP 400。stream=false 收集最终 OpenAI 格式结果；stream=true 返回 SSE delta 和结束标记，需使用流式解析并允许长连接。并不实现通用聊天推理、工具执行或全部 OpenAI 参数。上游/模型/账号错误可能出现在结果错误正文；SSE 开始后应检查事件中的错误，不能只看初始 HTTP 200。非流式结果通过处理器的 content/媒体字段提供输出，不是 Images API 的 data 数组。参考图应与模型模式兼容。"), auth="api",
     body={"model": "omni-1.2-flash", "messages": [{"role": "user", "content": "<GENERATION_PROMPT>"}], "stream": False, "generationConfig": {"videoConfig": {"durationSeconds": 8, "aspectRatio": "16:9"}}})
_add(["POST /v1beta/models/{model}:generateContent", "POST /models/{model}:generateContent"],
     ("Generate media with Gemini contents", "Tạo media với contents Gemini", "使用 Gemini contents 生成媒体"),
     ("Both paths normalize Gemini contents (text plus supported inlineData/fileData reference images) and generationConfig into the same image/video generation pipeline. model is supplied in the URL. Empty prompts return HTTP 400 in Gemini error format. Returns candidates/content/parts and modelVersion; generated image data can be represented as inlineData and video output as fileData/direct URL metadata according to output conversion. Handler and normalization failures are translated into Gemini {error:{code,message,status}} responses. Compatibility is limited to implemented image/video behavior; unsupported general Gemini features are not promised. Keep client timeout long enough for generation and use a supported alias/config combination.",
      "Hai đường dẫn chuẩn hóa contents Gemini (text cùng ảnh tham chiếu inlineData/fileData được hỗ trợ) và generationConfig vào cùng luồng tạo ảnh/video. model đặt trong URL. Prompt rỗng trả HTTP 400 dạng lỗi Gemini. Trả candidates/content/parts, modelVersion; ảnh có thể biểu diễn inlineData và video fileData/metadata URL trực tiếp theo chuyển đổi đầu ra. Lỗi handler/chuẩn hóa đổi thành {error:{code,message,status}} Gemini. Tương thích giới hạn ở hành vi ảnh/video đã triển khai, không bảo đảm tính năng Gemini chung. Đặt timeout đủ dài và dùng tổ hợp bí danh/cấu hình được hỗ trợ.",
      "两个路径将 Gemini contents（文字及支持的 inlineData/fileData 参考图）和 generationConfig 规范化后送入同一图像/视频生成流程，model 放在 URL 中。空提示词返回 Gemini 格式 HTTP 400。返回 candidates/content/parts、modelVersion；按输出转换，图像可为 inlineData，视频可为 fileData/直链元数据。处理器和规范化错误转换为 Gemini {error:{code,message,status}}。兼容范围限于已实现的图像/视频行为，不承诺通用 Gemini 功能。客户端应设置足够长的超时，并使用支持的别名/配置组合。"), auth="api",
     body={"contents": [{"role": "user", "parts": [{"text": "<GENERATION_PROMPT>"}]}], "generationConfig": {"videoConfig": {"durationSeconds": 8, "aspectRatio": "16:9"}}})
_add(["POST /v1beta/models/{model}:streamGenerateContent", "POST /models/{model}:streamGenerateContent"],
     ("Stream Gemini-compatible generation events", "Nhận sự kiện tạo dạng Gemini", "流式接收 Gemini 兼容生成事件"),
     ("Both paths accept the same Gemini body as generateContent and always return text/event-stream. alt is accepted for SDK compatibility (commonly alt=sse), but is not used to switch transport. Events convert the generation stream into Gemini-style candidates/errors, with final media conversion when output is available. Validate prompt/model/reference images before starting; pre-stream normalization errors use Gemini JSON error responses, while in-stream errors must be handled from SSE. A streaming connection does not provide a resumable job ID or separate status-poll endpoint.",
      "Hai đường dẫn nhận cùng body Gemini như generateContent và luôn trả text/event-stream. alt được nhận để tương thích SDK (thường alt=sse) nhưng không đổi phương thức truyền. Sự kiện chuyển luồng thành candidates/lỗi dạng Gemini và chuyển media cuối khi có. Xác minh prompt/model/ảnh trước khi bắt đầu; lỗi chuẩn hóa trước luồng dùng JSON Gemini, lỗi trong luồng cần đọc SSE. Kết nối luồng không cung cấp ID tác vụ tiếp tục hay đường dẫn thăm dò riêng.",
      "两个路径接受与 generateContent 相同的 Gemini 正文，并始终返回 text/event-stream。alt 为 SDK 兼容而接受（通常 alt=sse），不会用于切换传输格式。事件将生成流转换为 Gemini candidates/错误，并在输出可用时转换最终媒体。应在启动前验证提示词、模型和参考图；流开始前的规范化错误用 Gemini JSON 返回，流中错误应从 SSE 处理。流式连接不提供可恢复任务 ID 或独立状态轮询接口。"), auth="api", query={"alt": "sse"},
     body={"contents": [{"role": "user", "parts": [{"text": "<GENERATION_PROMPT>"}]}], "generationConfig": {"videoConfig": {"durationSeconds": 8, "aspectRatio": "16:9"}}})
_CLIENT_KEY_FIELDS = {
    "name": "String, 1-64 characters, required on create. A label for the client; not a secret.",
    "rate_limit_per_minute": "Integer 0-100000, default 60 on create. Generation requests allowed per rolling 60 seconds; 0 means unlimited. Over the limit: HTTP 429, code rate_limit_exceeded, Retry-After.",
    "max_concurrent": "Integer 0-1000, default 3 on create. Generation requests this key may have running at once, streams included until they end; 0 means unlimited. Over the limit: HTTP 429, code concurrency_limit_exceeded, Retry-After 5.",
    "is_active": "Boolean, update only. false makes the key fail authentication at once (HTTP 401).",
    "allowed_models": "Array of up to 200 strings, optional. Models this key may use; an empty array (the default) allows every model. Entries are model, family or alias IDs from GET /api/client-keys/models, patterns where * matches any characters (for example veo-3.1-fast* or gemini-3.1-flash-image*), or type:image / type:video for every model of that kind. Every non-type entry must match at least one known model, otherwise HTTP 422. On update the array replaces the previous list; omit it to keep the list.",
    "credit_budget": "Integer 0-10000000, default 0 (unlimited). Credits this key may spend per calendar month (UTC), measured from the account balance after each generation. Once spent, new requests answer HTTP 429, code credit_budget_exceeded, with Retry-After until the 1st of the next month. The check happens when a request is admitted, so requests already running can overshoot slightly. The list response also carries credits_used and credits_remaining.",
    "reset_credits_used": "Boolean, update only. true sets this month's credits_used back to 0.",
}
_add("GET /api/client-keys", ("List per-client API keys", "Liệt kê API key theo khách", "列出按客户端分配的 API Key"),
     ("Returns every client key with name, key_prefix (only the first characters, never the secret), is_active, rate_limit_per_minute, max_concurrent (0 means unlimited), total_requests, created_at, last_used_at and live in_flight and requests_last_minute counters. The secret is shown only when a key is created or rotated, because only its hash is stored. Counters live in server memory; total_requests is saved periodically.",
      "Trả mọi khóa khách với name, key_prefix (chỉ vài ký tự đầu, không bao giờ là secret), is_active, rate_limit_per_minute, max_concurrent (0 là không giới hạn), total_requests, created_at, last_used_at cùng bộ đếm trực tiếp in_flight và requests_last_minute. Secret chỉ hiện khi tạo hoặc đổi khóa vì server chỉ lưu hash. Bộ đếm nằm trong bộ nhớ server; total_requests được lưu định kỳ.",
      "返回全部客户端 Key，包括 name、key_prefix（仅前几个字符，绝不含密钥）、is_active、rate_limit_per_minute、max_concurrent（0 表示不限）、total_requests、created_at、last_used_at，以及实时的 in_flight 和 requests_last_minute 计数。密钥只在创建或轮换时显示，因为服务端只保存其哈希。计数保存在服务端内存中，total_requests 定期写入存储。"))
_add("GET /api/client-keys/models", ("List models a client key can be limited to", "Liệt kê model có thể giới hạn cho khóa khách", "列出可用于限制客户端 Key 的模型"),
     ("Returns {success, models:[{id, type, kind}]}: every listed model, plus simplified aliases and public video families, with type image or video and kind model (one concrete variant) or family (a name that resolves to several variants, depending on generationConfig). Use these IDs, or patterns built from them, in the allowed_models field of a client key.",
      "Trả {success, models:[{id, type, kind}]}: mọi model được liệt kê, cùng alias đơn giản và dòng video công khai, với type là image hoặc video và kind là model (một biến thể cụ thể) hoặc family (tên phân giải ra nhiều biến thể tùy generationConfig). Dùng các ID này, hoặc mẫu tạo từ chúng, trong trường allowed_models của khóa khách.",
      "返回 {success, models:[{id, type, kind}]}：全部已列出模型，以及简化别名和公开视频系列；type 为 image 或 video，kind 为 model（一个具体变体）或 family（会按 generationConfig 解析为多个变体的名称）。把这些 ID 或由它们组成的通配符用于客户端 Key 的 allowed_models 字段。"))
_add("POST /api/client-keys", ("Create a per-client API key", "Tạo API key riêng cho khách", "创建按客户端分配的 API Key"),
     ("Creates a key for one client. The response contains api_key, the only time the secret is shown: copy it at once and give it to the client, who uses it like the master key (Authorization: Bearer sk-flow-...). Each client gets its own rate_limit_per_minute and max_concurrent, so one client cannot use all the capacity. Limits apply to generation requests, live in server memory and reset on restart. Invalid values return HTTP 422.",
      "Tạo khóa cho một khách. Phản hồi có api_key, lần duy nhất secret được hiển thị: hãy sao chép ngay và đưa cho khách, họ dùng như khóa gốc (Authorization: Bearer sk-flow-...). Mỗi khách có rate_limit_per_minute và max_concurrent riêng nên một khách không thể chiếm hết năng lực. Giới hạn áp dụng cho request tạo nội dung, nằm trong bộ nhớ server và đặt lại khi khởi động lại. Giá trị không hợp lệ trả HTTP 422.",
      "为一个客户端创建 Key。响应中的 api_key 是密钥唯一一次显示：请立即复制并交给客户端，客户端像主 Key 一样使用它（Authorization: Bearer sk-flow-...）。每个客户端有独立的 rate_limit_per_minute 和 max_concurrent，因此单个客户端无法占满全部容量。限制只作用于生成请求，保存在服务端内存中，重启后重置。值无效返回 HTTP 422。"),
     body={"name": "<CLIENT_NAME>", "rate_limit_per_minute": 60, "max_concurrent": 3, "allowed_models": ["gemini-3.1-flash-image*", "type:video"]}, fields=_CLIENT_KEY_FIELDS)
_add("PUT /api/client-keys/{key_id}", ("Update a client API key", "Cập nhật API key của khách", "更新客户端 API Key"),
     ("Partial update of name, is_active, rate_limit_per_minute or max_concurrent; omitted fields stay unchanged. Disabling a key makes its next requests fail with HTTP 401 at once; requests already running continue. New limits apply from the next request. An unknown key_id returns HTTP 404; invalid values return HTTP 422.",
      "Cập nhật một phần name, is_active, rate_limit_per_minute hoặc max_concurrent; trường bỏ trống giữ nguyên. Tắt khóa khiến request sau đó lỗi HTTP 401 ngay; request đang chạy vẫn tiếp tục. Giới hạn mới áp dụng từ request kế tiếp. key_id không tồn tại trả HTTP 404; giá trị không hợp lệ trả HTTP 422.",
      "部分更新 name、is_active、rate_limit_per_minute 或 max_concurrent，省略的字段保持不变。停用 Key 后，其后续请求立即返回 HTTP 401，已在运行的请求继续。新限制从下一个请求开始生效。未知 key_id 返回 HTTP 404，值无效返回 HTTP 422。"),
     body={"is_active": True, "rate_limit_per_minute": 120, "allowed_models": []}, fields=_CLIENT_KEY_FIELDS)
_add("POST /api/client-keys/{key_id}/rotate", ("Rotate a client API key", "Đổi secret của API key khách", "轮换客户端 API Key"),
     ("Issues a new secret and invalidates the previous one at once: requests using the old secret return HTTP 401. The new secret is returned only in this response. Name, limits and usage counters are kept. Use it when a client key leaks or a client changes. An unknown key_id returns HTTP 404.",
      "Cấp secret mới và vô hiệu secret cũ ngay lập tức: request dùng secret cũ trả HTTP 401. Secret mới chỉ có trong phản hồi này. Giữ nguyên tên, giới hạn và bộ đếm sử dụng. Dùng khi khóa khách bị lộ hoặc khách thay đổi. key_id không tồn tại trả HTTP 404.",
      "签发新密钥并立即使旧密钥失效：使用旧密钥的请求返回 HTTP 401。新密钥只在此响应中返回。名称、限制和使用计数保持不变。客户端 Key 泄露或客户变更时使用。未知 key_id 返回 HTTP 404。"))
_add("DELETE /api/client-keys/{key_id}", ("Delete a client API key", "Xóa API key của khách", "删除客户端 API Key"),
     ("Deletes the key permanently: it stops authenticating at once and its usage counters are lost. Requests already running continue. Prefer is_active=false through PUT when the key may return. An unknown key_id returns HTTP 404.",
      "Xóa vĩnh viễn khóa: khóa ngừng xác thực ngay và bộ đếm sử dụng bị mất. Request đang chạy vẫn tiếp tục. Nên dùng is_active=false qua PUT nếu khóa có thể dùng lại. key_id không tồn tại trả HTTP 404.",
      "永久删除 Key：它立即停止通过认证，使用计数随之丢失。已在运行的请求继续。如果 Key 之后可能恢复使用，请优先通过 PUT 设置 is_active=false。未知 key_id 返回 HTTP 404。"))
_JOB_REQUEST_NOTE = (
    "Same JSON body as POST /v1/chat/completions (model, messages, generationConfig, …); stream is ignored. Optional header Idempotency-Key (1-128 characters of A-Z a-z 0-9 . _ : -): a retry with the same key and body returns the original job (HTTP 200, Idempotent-Replayed: true) instead of generating again; the same key with a different body returns HTTP 409.",
    "Cùng body JSON với POST /v1/chat/completions (model, messages, generationConfig, …); stream bị bỏ qua. Header tùy chọn Idempotency-Key (1-128 ký tự A-Z a-z 0-9 . _ : -): gửi lại cùng key và body trả job gốc (HTTP 200, Idempotent-Replayed: true) thay vì tạo lại; cùng key nhưng body khác trả HTTP 409.",
    "与 POST /v1/chat/completions 相同的 JSON 正文（model、messages、generationConfig 等）；stream 会被忽略。可选请求头 Idempotency-Key（1-128 个字符，A-Z a-z 0-9 . _ : -）：用相同 key 和正文重试会返回原任务（HTTP 200，Idempotent-Replayed: true），不会重复生成；同一个 key 配不同正文返回 HTTP 409。",
)
_add("POST /v1/jobs", ("Start an asynchronous generation job", "Bắt đầu job tạo nội dung bất đồng bộ", "启动异步生成任务"),
     ("Runs the same generation as chat completions in the background and returns a job at once (HTTP 202, Location: /v1/jobs/{id}) so the client can disconnect and poll later. " + _JOB_REQUEST_NOTE[0] + " Validation, model access (403), client limits and queue rejection (429) are answered immediately, before a job exists. At most 100 jobs run at once (HTTP 429, code too_many_jobs).",
      "Chạy cùng quá trình tạo nội dung như chat completions ở nền và trả job ngay (HTTP 202, Location: /v1/jobs/{id}) để client ngắt kết nối rồi poll sau. " + _JOB_REQUEST_NOTE[1] + " Lỗi dữ liệu, quyền model (403), giới hạn khách và hàng đợi đầy (429) được trả ngay, trước khi có job. Tối đa 100 job chạy cùng lúc (HTTP 429, code too_many_jobs).",
      "在后台执行与 chat completions 相同的生成，并立即返回任务（HTTP 202，Location: /v1/jobs/{id}），客户端可断开连接稍后轮询。" + _JOB_REQUEST_NOTE[2] + " 数据校验、模型权限（403）、客户端限制和队列已满（429）会在任务创建之前立即返回。最多同时运行 100 个任务（HTTP 429，code too_many_jobs）。"),
     auth="api", body={"model": "omni-1.2-flash", "messages": [{"role": "user", "content": "<GENERATION_PROMPT>"}], "generationConfig": {"videoConfig": {"durationSeconds": 8, "aspectRatio": "16:9", "mode": "auto"}}})
_add("GET /v1/jobs/{job_id}", ("Read a generation job", "Đọc job tạo nội dung", "读取生成任务"),
     ("Returns {id, object:'job', status, model, created, started, finished} and, when finished, result (the same OpenAI payload a chat completion returns), output_url (the media URL extracted from it) or error ({message, type, code, status_code}). status is queued, running, succeeded, failed or canceled. A running job answers with Retry-After: 5. A job is visible only to the key that created it; any other id returns HTTP 404. Jobs are kept for 7 days; a job still running when the server restarted is failed with code server_restarted.",
      "Trả {id, object:'job', status, model, created, started, finished} và khi xong có result (cùng payload OpenAI của chat completion), output_url (URL media trích từ đó) hoặc error ({message, type, code, status_code}). status là queued, running, succeeded, failed hoặc canceled. Job đang chạy trả Retry-After: 5. Job chỉ hiển thị với key đã tạo; id khác trả HTTP 404. Job được giữ 7 ngày; job còn chạy khi server khởi động lại bị đánh dấu failed với code server_restarted.",
      "返回 {id, object:'job', status, model, created, started, finished}，完成后还有 result（与 chat completion 相同的 OpenAI payload）、output_url（从中提取的媒体 URL）或 error（{message, type, code, status_code}）。status 为 queued、running、succeeded、failed 或 canceled。运行中的任务返回 Retry-After: 5。任务只对创建它的 Key 可见，其他 id 返回 HTTP 404。任务保留 7 天；服务重启时仍在运行的任务以 failed 结束，code 为 server_restarted。"),
     auth="api")
_add("GET /v1/jobs", ("List your recent generation jobs", "Liệt kê job gần đây của bạn", "列出你最近的生成任务"),
     ("Returns {object:'list', data:[job…]}, newest first, for the calling key only. limit is 1-200 (default 50). Each job has the same shape as GET /v1/jobs/{job_id}.",
      "Trả {object:'list', data:[job…]}, mới nhất trước, chỉ của key đang gọi. limit từ 1-200 (mặc định 50). Mỗi job có cùng dạng với GET /v1/jobs/{job_id}.",
      "返回 {object:'list', data:[job…]}，最新的在前，仅限调用方 Key 自己的任务。limit 为 1-200（默认 50）。每个任务的结构与 GET /v1/jobs/{job_id} 相同。"),
     auth="api", query={"limit": 50})
_add("DELETE /v1/jobs/{job_id}", ("Cancel a generation job", "Hủy job tạo nội dung", "取消生成任务"),
     ("Stops waiting for a queued or running job and frees its slot; the job ends as canceled and the response sets upstream_cancelled: false. Generation that Flow already accepted cannot be recalled and may still be charged. A finished job is returned unchanged. Another key's job returns HTTP 404.",
      "Ngừng chờ job đang xếp hàng hoặc đang chạy và giải phóng slot; job kết thúc là canceled và phản hồi có upstream_cancelled: false. Việc tạo mà Flow đã nhận không thu hồi được và có thể vẫn bị tính phí. Job đã xong được trả nguyên trạng. Job của key khác trả HTTP 404.",
      "停止等待排队或运行中的任务并释放其名额；任务以 canceled 结束，响应含 upstream_cancelled: false。Flow 已接受的生成无法收回，仍可能被扣费。已完成的任务原样返回。其他 Key 的任务返回 HTTP 404。"),
     auth="api")
_add("GET /api/admin/security-status", ("Check default credentials and exposure", "Kiểm tra thông tin mặc định và mức phơi bày", "检查默认凭据与暴露面"),
     ("Returns {default_admin_password, default_api_key, listening_on_all_interfaces, host, port}. While the admin password is still the factory default every other admin route answers HTTP 401 password_change_required; sign-in still works and returns must_change_password so the console can ask for a new password first.",
      "Trả {default_admin_password, default_api_key, listening_on_all_interfaces, host, port}. Khi mật khẩu admin còn là mặc định, mọi route admin khác trả HTTP 401 password_change_required; đăng nhập vẫn được và trả must_change_password để console yêu cầu đặt mật khẩu mới trước.",
      "返回 {default_admin_password, default_api_key, listening_on_all_interfaces, host, port}。管理员密码仍为出厂默认值时，其他管理接口都返回 HTTP 401 password_change_required；仍可登录，并返回 must_change_password，让控制台先要求设置新密码。"))
_add("GET /api/admin/usage", ("Credits spent per day, client key and model", "Credit đã dùng theo ngày, khóa khách và model", "按天、客户端 Key 和模型统计 credit 消耗"),
     ("Returns {days, total_credits, by_day, by_key, by_model} for the last days (1-90, default 7). Spending is measured from each account's balance after every generation (video: the balance in Flow's submit response; image: the balance read after it finished), not from a price list. The master key appears as client_key_id 0.",
      "Trả {days, total_credits, by_day, by_key, by_model} cho days ngày gần nhất (1-90, mặc định 7). Mức chi được đo từ số dư của từng tài khoản sau mỗi lần tạo (video: số dư trong phản hồi submit của Flow; ảnh: số dư đọc sau khi xong), không phải từ bảng giá. Khóa gốc hiện là client_key_id 0.",
      "返回最近 days 天（1-90，默认 7）的 {days, total_credits, by_day, by_key, by_model}。消耗按每次生成后账号余额的变化实测（视频取 Flow 提交响应中的余额，图片在完成后读取余额），而非价目表。主 Key 的 client_key_id 为 0。"),
     query={"days": 7})
_add("GET /api/admin/skills/{skill_name}/download", ("Download the flow2api client skill as a zip", "Tải skill client flow2api dạng zip", "下载 flow2api 客户端技能 zip 包"),
     ("Returns application/zip with the skill folder flow2api/ (SKILL.md, scripts/, references/) built from the copy shipped with this server, so references/contract.json matches the models this server serves. Only flow2api can be downloaded; any other name returns HTTP 404. The console's Agent skill tab links here; the admin session cookie authenticates a plain browser download.",
      "Trả application/zip chứa thư mục skill flow2api/ (SKILL.md, scripts/, references/) dựng từ bản đi kèm server này, nên references/contract.json khớp với các model server đang phục vụ. Chỉ tải được flow2api; tên khác trả HTTP 404. Tab Agent skill của console trỏ tới đây; cookie phiên admin xác thực việc tải trực tiếp từ trình duyệt.",
      "返回 application/zip，包含由本服务附带副本生成的技能目录 flow2api/（SKILL.md、scripts/、references/），因此 references/contract.json 与本服务提供的模型一致。只能下载 flow2api，其他名称返回 HTTP 404。控制台的 Agent skill 页面链接到这里；管理会话 Cookie 可直接认证浏览器下载。"))
_add("GET /api/admin/alerts", ("Read alert settings, current problems and recent events", "Đọc cài đặt cảnh báo, vấn đề hiện tại và sự kiện gần đây", "读取告警设置、当前问题和最近事件"),
     ("Returns {settings, conditions, history}. conditions are the problems that exist now (no usable account, only one usable account, an account that needs to sign in, low credits, captcha failures, an unreadable or changed Flow model table). history lists the last events with delivered true/false/null. The webhook URL is never returned, only its host.",
      "Trả {settings, conditions, history}. conditions là các vấn đề đang tồn tại (không còn tài khoản dùng được, chỉ còn một tài khoản, tài khoản cần đăng nhập lại, credit thấp, lỗi captcha, bảng model Flow đọc lỗi hoặc đổi). history liệt kê sự kiện gần đây với delivered true/false/null. URL webhook không bao giờ được trả lại, chỉ có host.",
      "返回 {settings, conditions, history}。conditions 是当前存在的问题（无可用账号、只剩一个可用账号、账号需要重新登录、credit 偏低、验证码失败、Flow 模型表无法读取或发生变化）。history 列出最近事件，delivered 为 true/false/null。不会返回 Webhook 地址，只返回其主机名。"))
_add("PUT /api/admin/alerts", ("Change alert settings", "Đổi cài đặt cảnh báo", "修改告警设置"),
     ("Partial update of webhook_url (http or https; sending an empty string clears it and turns alerts off), enabled, low_credits (0-10000000, 0 switches the low-credit alert off) and cooldown_minutes (1-10080: how long before a lasting problem is announced again). The webhook receives a JSON POST with event, kind (raised, reminder, recovered, event), severity, message, details and time; text and content hold the same one-line message so Slack, Discord and Telegram accept it. Invalid values return HTTP 422.",
      "Cập nhật một phần webhook_url (http hoặc https; chuỗi rỗng sẽ xóa và tắt cảnh báo), enabled, low_credits (0-10000000, 0 là tắt cảnh báo credit thấp) và cooldown_minutes (1-10080: bao lâu thì nhắc lại một vấn đề kéo dài). Webhook nhận POST JSON gồm event, kind (raised, reminder, recovered, event), severity, message, details và time; text và content chứa cùng một dòng nên Slack, Discord, Telegram đều nhận được. Giá trị không hợp lệ trả HTTP 422.",
      "部分更新 webhook_url（http 或 https；空字符串表示清除并关闭告警）、enabled、low_credits（0-10000000，0 关闭低额度告警）和 cooldown_minutes（1-10080：持续存在的问题多久后再次通知）。Webhook 会收到包含 event、kind（raised、reminder、recovered、event）、severity、message、details 和 time 的 JSON POST；text 与 content 为同一行消息，Slack、Discord、Telegram 可直接接收。值无效返回 HTTP 422。"),
     body={"webhook_url": "https://hooks.example.com/<SECRET>", "enabled": True, "low_credits": 500, "cooldown_minutes": 360})
_add("POST /api/admin/alerts/test", ("Send a test alert", "Gửi cảnh báo thử", "发送测试告警"),
     ("Posts one test message to the configured webhook and reports whether it was delivered. No webhook configured returns HTTP 422; a failing webhook returns HTTP 502 with the reason.",
      "Gửi một tin nhắn thử tới webhook đã cấu hình và báo có gửi được không. Chưa cấu hình webhook trả HTTP 422; webhook lỗi trả HTTP 502 kèm lý do.",
      "向已配置的 Webhook 发送一条测试消息并报告是否送达。未配置 Webhook 返回 HTTP 422；Webhook 失败返回 HTTP 502 并给出原因。"))
_add("POST /api/admin/alerts/check", ("Check account health now", "Kiểm tra sức khỏe tài khoản ngay", "立即检查账号健康状况"),
     ("Runs the account health check immediately instead of waiting for the next minute and returns the same body as GET /api/admin/alerts.",
      "Chạy kiểm tra sức khỏe tài khoản ngay thay vì chờ phút kế tiếp và trả cùng nội dung với GET /api/admin/alerts.",
      "立即运行账号健康检查而不必等到下一分钟，返回与 GET /api/admin/alerts 相同的内容。"))
_add("GET /api/admin/catalog-status", ("Read the Flow model-table monitor", "Đọc trạng thái theo dõi bảng model Flow", "读取 Flow 模型表监控状态"),
     ("Returns {last_checked, last_error, entries, report, last_diff}. report lists model keys this server submits that Flow no longer lists (requests for them will fail), reference-image limits that differ from Flow's and retirement dates the registry lacks; last_diff lists keys Flow added, removed or re-priced since the previous reading. The table is read once a day (FLOW2API_CATALOG_CHECK_HOURS) with a signed-in account; nothing is generated.",
      "Trả {last_checked, last_error, entries, report, last_diff}. report liệt kê model key server này gửi mà Flow không còn liệt kê (request cho chúng sẽ lỗi), giới hạn ảnh tham chiếu khác Flow và ngày ngừng mà registry chưa có; last_diff liệt kê key Flow thêm, bỏ hoặc đổi giá so với lần đọc trước. Bảng được đọc mỗi ngày một lần (FLOW2API_CATALOG_CHECK_HOURS) bằng một tài khoản đã đăng nhập; không tạo nội dung gì.",
      "返回 {last_checked, last_error, entries, report, last_diff}。report 列出本服务提交但 Flow 已不再列出的模型 key（对应请求会失败）、与 Flow 不一致的参考图上限以及注册表缺少的下线日期；last_diff 列出自上次读取以来 Flow 新增、移除或调价的 key。每天用一个已登录账号读取一次（FLOW2API_CATALOG_CHECK_HOURS），不会生成任何内容。"))
_add("POST /api/admin/catalog-check", ("Read Flow's model table now", "Đọc bảng model Flow ngay", "立即读取 Flow 模型表"),
     ("Reads the model table immediately, compares it with the registry and the previous reading, raises or clears the matching alerts and returns the same body as GET /api/admin/catalog-status.",
      "Đọc bảng model ngay, so với registry và lần đọc trước, bật hoặc xóa các cảnh báo tương ứng và trả cùng nội dung với GET /api/admin/catalog-status.",
      "立即读取模型表，与注册表及上次读取结果比较，触发或清除相应告警，并返回与 GET /api/admin/catalog-status 相同的内容。"))
_add("GET /api/admin/captcha-diagnostics", ("Captcha minting per account", "Chẩn đoán tạo captcha theo tài khoản", "按账号查看验证码生成情况"),
     ("Returns {method, accounts:[{token_id, last_hour:{ok, failed, rejected}, total, mint_seconds_avg, mint_seconds_max, token_length_last, last_failure}]} for the managed captcha method (kept in memory since the last restart). failed means no token could be minted; rejected means Flow refused a token it was given (PUBLIC_ERROR_UNUSUAL_ACTIVITY and similar). Three failures within 15 minutes raise an alert for that account.",
      "Trả {method, accounts:[{token_id, last_hour:{ok, failed, rejected}, total, mint_seconds_avg, mint_seconds_max, token_length_last, last_failure}]} cho phương thức captcha managed (giữ trong bộ nhớ từ lần khởi động gần nhất). failed là không tạo được token; rejected là Flow từ chối token đã nhận (PUBLIC_ERROR_UNUSUAL_ACTIVITY và tương tự). Ba lỗi trong 15 phút sẽ bật cảnh báo cho tài khoản đó.",
      "返回托管验证码方式的 {method, accounts:[{token_id, last_hour:{ok, failed, rejected}, total, mint_seconds_avg, mint_seconds_max, token_length_last, last_failure}]}（自上次重启起保存在内存中）。failed 表示无法生成令牌；rejected 表示 Flow 拒绝了所给令牌（PUBLIC_ERROR_UNUSUAL_ACTIVITY 等）。15 分钟内出现三次失败会为该账号触发告警。"))
_add("WEBSOCKET /captcha_ws", ("Connect a CAPTCHA extension worker", "Kết nối worker extension CAPTCHA", "连接 CAPTCHA 扩展工作端"),
     ("WebSocket control channel for extension CAPTCHA mode, not a generation REST endpoint. Authenticate with the GENERATION API key in ?key=, ?api_key=, x-goog-api-key, or Authorization: Bearer; a Bearer header overrides the other sources. Missing/invalid credentials close with code 1008 before accept. Optional route_key/client_label query parameters identify a browser/account route. Client may send JSON {type:'register',route_key,client_label}; server replies register_ack. Server sends {type:'get_token',req_id,action,project_id,route_key}; the owning socket replies with the same req_id, status:'success',token:<captcha token>, or a failure status/error. Responses from another socket are ignored. Route matching is exact: an empty account route only uses an empty extension route, never borrows a keyed worker. Requests have an internal timeout (default service timeout 20 seconds); disconnected/unmatched workers fail generation. Plugin connection_token does not authenticate this channel.",
      "Kênh điều khiển WebSocket cho chế độ CAPTCHA extension, không phải REST tạo nội dung. Xác thực bằng khóa API TẠO NỘI DUNG trong ?key=, ?api_key=, x-goog-api-key hoặc Authorization: Bearer; header Bearer ghi đè nguồn khác. Thiếu/sai khóa đóng mã 1008 trước accept. Query route_key/client_label tùy chọn nhận diện tuyến trình duyệt/tài khoản. Máy khách gửi JSON {type:'register',route_key,client_label}, máy chủ trả register_ack. Máy chủ gửi {type:'get_token',req_id,action,project_id,route_key}; socket sở hữu trả cùng req_id, status:'success',token:<captcha token> hoặc trạng thái lỗi/error. Bỏ phản hồi từ socket khác. Tuyến phải khớp chính xác: tuyến tài khoản rỗng chỉ dùng extension tuyến rỗng, không mượn worker có khóa. Yêu cầu có timeout nội bộ (mặc định dịch vụ 20 giây); worker ngắt/không khớp làm tạo thất bại. connection_token plugin không xác thực kênh này.",
      "extension CAPTCHA 模式的 WebSocket 控制通道，不是生成 REST 接口。通过 ?key=、?api_key=、x-goog-api-key 或 Authorization: Bearer 提供生成 API Key；Bearer 头会覆盖其他来源。缺失/错误密钥在接受连接前以 1008 关闭。可选 route_key/client_label 查询参数标识浏览器/账号路由。客户端可发送 JSON {type:'register',route_key,client_label}，服务端回复 register_ack。服务端发送 {type:'get_token',req_id,action,project_id,route_key}；拥有该请求的套接字使用相同 req_id 回复 status:'success',token:<captcha token>，或失败状态/error。其他套接字的响应会被忽略。路由精确匹配：空账号路由只能使用空扩展路由，不会借用有键工作端。请求具有内部超时（服务默认 20 秒）；断线或路由不匹配会使生成失败。插件 connection_token 不能认证此通道。"), auth=None,
     query={"key": "<GENERATION_API_KEY>", "route_key": "<OPTIONAL_ACCOUNT_ROUTE_KEY>", "client_label": "<OPTIONAL_WORKER_LABEL>"})

_add(["GET /", "GET /login"], ("Open the admin login page", "Mở trang đăng nhập quản trị", "打开管理登录页"),
     ("Public HTML login UI; / serves the login document directly rather than performing an HTTP redirect. A missing frontend document returns HTTP 404. Use /api/admin/login or /api/login for programmatic authentication.",
      "Giao diện HTML đăng nhập công khai; / phục vụ tài liệu đăng nhập trực tiếp, không chuyển hướng HTTP. Thiếu tài liệu frontend trả HTTP 404. Dùng /api/admin/login hoặc /api/login để xác thực bằng chương trình.",
      "公开 HTML 登录界面；/ 直接提供登录文档，而非执行 HTTP 重定向。缺少前端文件时返回 HTTP 404。程序化认证使用 /api/admin/login 或 /api/login。"), auth=None)
_add("GET /manage", ("Open the management console", "Mở bảng quản trị", "打开管理控制台"),
     ("HTML console guarded specifically by a valid admin_session cookie. Without a live cookie session it redirects to /login with HTTP 302; a Bearer header alone does not satisfy this page guard. The page's management APIs independently accept admin cookie/Bearer authentication. Missing frontend HTML returns HTTP 404 after the session check.",
      "Bảng HTML được bảo vệ riêng bằng cookie admin_session hợp lệ. Không có phiên cookie sống sẽ chuyển /login HTTP 302; chỉ header Bearer không đủ qua bảo vệ trang. API quản trị của trang nhận cookie/Bearer riêng. Thiếu HTML trả HTTP 404 sau kiểm tra phiên.",
      "HTML 控制台页面专门校验有效 admin_session Cookie。没有有效 Cookie 会话时以 HTTP 302 跳转 /login，仅 Bearer 头不能通过页面检查。页面调用的管理 API 则分别支持管理 Cookie/Bearer。通过会话检查后若缺少 HTML 文件则返回 HTTP 404。"), auth=None)
_add("GET /test", ("Open the model testing interface", "Mở giao diện thử model", "打开模型测试界面"),
     ("HTML model-testing UI protected by a live admin_session cookie, with HTTP 302 to /login if missing/expired. A Bearer header alone does not grant page access. Generation requests from the test UI use the configured generation API key. Missing test HTML returns HTTP 404 after authorization.",
      "Giao diện HTML thử model bảo vệ bằng cookie admin_session sống; thiếu/hết hạn chuyển HTTP 302 tới /login. Chỉ Bearer không cấp quyền trang. Yêu cầu tạo từ UI thử dùng khóa API tạo đã cấu hình. Thiếu HTML trả HTTP 404 sau xác thực.",
      "模型测试 HTML 界面，要求有效 admin_session Cookie，缺失/失效时 HTTP 302 跳转 /login。仅 Bearer 头不能访问页面。测试界面的生成请求使用已配置的生成 API Key。授权后若缺少测试 HTML 则返回 HTTP 404。"), auth=None)
_add("GET /static/i18n.js", ("Load interface translations", "Tải bản dịch giao diện", "加载界面翻译"),
     ("Public JavaScript asset for the interface language system, served with no-cache page asset headers and excluded from OpenAPI. It is not a JSON translation API or an authenticated configuration endpoint.",
      "Tệp JavaScript công khai cho ngôn ngữ giao diện, trả header không cache của tài nguyên trang và không nằm OpenAPI. Không phải API bản dịch JSON hay cấu hình có xác thực.",
      "界面语言系统使用的公开 JavaScript 资源，带页面资源无缓存响应头，未列入 OpenAPI。不是 JSON 翻译 API 或认证配置接口。"), auth=None)
_add("GET /static/integration.js", ("Load integration guide interface", "Tải giao diện hướng dẫn tích hợp", "加载集成指南界面"),
     ("Public JavaScript asset powering the integration guide UI, served with no-cache headers and excluded from OpenAPI. This is browser code rather than a generation/configuration API.",
      "Tệp JavaScript công khai vận hành hướng dẫn tích hợp, có header không cache và loại khỏi OpenAPI. Là mã trình duyệt, không phải API tạo/cấu hình.",
      "集成指南界面使用的公开 JavaScript 资源，带无缓存响应头且未列入 OpenAPI。属于浏览器代码，不是生成/配置 API。"), auth=None)

_add("GET /api/integration/reference", ("Read live integration contracts", "Đọc hợp đồng tích hợp hiện tại", "读取实时集成契约"),
     ("Read-only reference generated from the running application's registered routes, request schemas and model registry, enriched with translated operational notes and placeholder examples. Use it to inspect actual endpoint/model availability for this deployment. It contains documentation metadata rather than saved account credentials or configured secrets. capacity reports live throughput limits as numbers only (captcha method and parallel slots, active account counts, per-account and server launch limits, launch spacing, queue timeout, recommended maximum parallel requests per media type) so clients can size their concurrency.",
      "Tài liệu chỉ đọc tạo từ đường dẫn, schema yêu cầu và danh mục model đã đăng ký của ứng dụng đang chạy, bổ sung hướng dẫn đa ngôn ngữ và ví dụ giữ chỗ. Dùng để kiểm tra endpoint/model thực có trong triển khai này. Nội dung là metadata tài liệu, không chứa thông tin tài khoản lưu hoặc bí mật cấu hình. capacity trả giới hạn thông lượng hiện tại chỉ dưới dạng số (phương thức captcha và slot song song, số tài khoản hoạt động, giới hạn mỗi tài khoản và giới hạn gửi của server, giãn cách gửi, thời gian chờ hàng đợi, số request song song tối đa khuyến nghị theo loại media) để client đặt mức đồng thời.",
      "只读参考资料，根据运行应用已注册路由、请求模型与模型目录生成，并补充翻译说明和占位示例。用于检查当前部署实际可用的接口/模型。内容为文档元数据，不包含已保存账号凭据或配置密钥。 capacity 仅以数字返回当前吞吐限制（验证码方式与并行槽位、活跃账号数、每账号及服务端发车上限、发车间隔、排队超时、按媒体类型的建议最大并行请求数），供客户端确定并发。"))
_add("GET /static/integration-recipes.js", ("Load integration recipes", "Tải công thức tích hợp", "加载集成示例"),
     ("Public JavaScript documentation asset supplying practical integration workflows and examples. Static placeholder code is not a live account/configuration response. Use the authenticated reference endpoint to inspect the current route/model contract.",
      "Tài nguyên JavaScript công khai cung cấp quy trình và ví dụ tích hợp. Mã giữ chỗ tĩnh không phải phản hồi cấu hình/tài khoản thực. Dùng đường dẫn reference có xác thực để xem hợp đồng route/model hiện tại.",
      "公开 JavaScript 文档资源，提供实用集成流程和示例。静态占位代码不是实时账号/配置响应。检查当前路由/模型契约可使用需认证的参考接口。"), auth=None)

_add("GET /static/managed-browser.js", ("Load managed browser account controls", "Tải điều khiển phiên trình duyệt tài khoản", "加载账号托管浏览器控件"),
     ("Public JavaScript interface asset for the account browser-session dialog. Loading this file or viewing the management page does not launch a login window. Account status and operations use the separately authenticated browser-session endpoints; the asset contains no account cookies, browser profiles or runtime credentials.",
      "Tài nguyên JavaScript công khai cho hộp thoại phiên trình duyệt tài khoản. Tải tệp hoặc xem trang quản trị không tự mở cửa sổ đăng nhập. Trạng thái và thao tác tài khoản dùng các endpoint browser-session có xác thực riêng; tệp không chứa cookie tài khoản, profile trình duyệt hay thông tin xác thực đang dùng.",
      "账号浏览器会话弹窗使用的公开 JavaScript 资源。加载文件或查看管理页面不会自动打开登录窗口。账号状态与操作通过单独认证的 browser-session 接口执行；资源不含账号 Cookie、浏览器 profile 或运行时凭据。"), auth=None)

# Cookie formats are strings inside the outer JSON request, including when the
# string itself contains a serialized browser-cookie JSON export.
_COOKIE_FORMATS = _text(
    " google_cookies is a STRING: either complete semicolon/newline-separated name=value Cookie text, or JSON serialized as a string containing browser-cookie objects (an array, a {cookies:[...]} wrapper, or a single cookie object with name/value and optional scope/attributes). Preserve domain/path/secure metadata when exporting browser cookies. A nested JSON array directly in google_cookies does not satisfy the string schema. A Netscape tab-separated cookies.txt file is not a supported structured import format here. The outer batch format remains {tokens:[...]}; complete Google/Flow cookies are required rather than an isolated legacy session-token value.",
    " google_cookies là CHUỖI: toàn bộ Cookie name=value phân cách chấm phẩy/xuống dòng, hoặc JSON tuần tự hóa thành chuỗi chứa đối tượng cookie trình duyệt (mảng, {cookies:[...]} hoặc một đối tượng name/value có scope/thuộc tính tùy chọn). Giữ domain/path/secure khi xuất cookie. Mảng JSON lồng trực tiếp trong google_cookies không đúng schema chuỗi. Tệp cookies.txt kiểu Netscape phân tách tab không phải dạng nhập có cấu trúc được hỗ trợ ở đây. Lô ngoài vẫn là {tokens:[...]}; cần cookie Google/Flow đầy đủ thay vì một session-token cũ đơn lẻ.",
    " google_cookies 必须为字符串：完整的分号/换行分隔 name=value Cookie 文本，或序列化为字符串的浏览器 Cookie JSON（数组、{cookies:[...]} 包装或单个含 name/value 及可选作用域/属性的对象）。导出时应保留 domain/path/secure 元数据。直接将 JSON 数组放入 google_cookies 不符合字符串模型。此处不支持 Netscape 制表符 cookies.txt 结构导入。外层批量格式仍为 {tokens:[...]}；需要完整 Google/Flow Cookie，而非孤立的旧版会话令牌。",
)
for _key in ("POST /api/tokens", "PUT /api/tokens/{token_id}", "POST /api/tokens/import", "POST /api/tokens/st2at", "POST /api/plugin/update-token"):
    for _language in ("en", "vi", "zh-CN"):
        ENDPOINT_NOTES[_key]["details"][_language] += _COOKIE_FORMATS[_language]


def _response(keys, example):
    for key in keys if isinstance(keys, (tuple, list)) else [keys]:
        ENDPOINT_NOTES[key]["response_example"] = example


# Representative shapes, not real server data. Runtime message/error text stays
# untranslated; placeholders avoid implying that its language is localized.
for _key, _note in ENDPOINT_NOTES.items():
    if _key.startswith(("POST /api/", "PUT /api/", "DELETE /api/")):
        _note["response_example"] = {"success": True, "message": "<RUNTIME_MESSAGE>"}

_response(["POST /api/admin/login", "POST /api/login"], {"success": True, "token": "<ADMIN_SESSION>", "username": "<ADMIN_USERNAME>"})
_response("GET /api/tokens", [{
    "id": 1, "st": "<SAVED_SESSION_IDENTIFIER>", "at": "<SAVED_ACCESS_TOKEN>", "at_expires": "<ISO_8601_TIMESTAMP>",
    "at_expired": False, "at_expiring_within_1h": False, "token": "<SAVED_ACCESS_TOKEN>",
    "email": "<ACCOUNT_EMAIL>", "name": "<ACCOUNT_NAME>", "remark": "<ACCOUNT_LABEL>", "is_active": True,
    "created_at": "<ISO_8601_TIMESTAMP>", "last_used_at": None, "use_count": 0, "credits": 0,
    "user_paygate_tier": "<UPSTREAM_TIER>", "current_project_id": "<FLOW_PROJECT_ID>", "current_project_name": "<PROJECT_NAME>",
    "captcha_proxy_url": "<OPTIONAL_CAPTCHA_PROXY_URL>", "extension_route_key": "<OPTIONAL_ROUTE_KEY>",
    "protocol_mode": "protocol", "google_cookies": "<SAVED_GOOGLE_COOKIES>", "login_account": "<ACCOUNT_EMAIL>",
    "login_password": "<OPTIONAL_SAVED_ACCOUNT_PASSWORD>", "proxy_url": "<OPTIONAL_ACCOUNT_PROXY_URL>",
    "auto_refresh_enabled": True, "refresh_interval_minutes": 30, "last_st_refresh_at": None, "last_st_refresh_result": "",
    "image_enabled": True, "video_enabled": True, "image_concurrency": -1, "video_concurrency": -1,
    "image_count": 0, "video_count": 0, "error_count": 0, "today_error_count": 0, "consecutive_error_count": 0,
    "last_error_at": None, "ban_reason": None, "banned_at": None,
}])
_response("POST /api/tokens", {"success": True, "message": "<RUNTIME_MESSAGE>", "token": {"id": 1, "email": "<ACCOUNT_EMAIL>", "credits": 0, "project_id": "<FLOW_PROJECT_ID>", "project_name": "<PROJECT_NAME>"}})
_response("POST /api/tokens/{token_id}/refresh-credits", {"success": True, "message": "<RUNTIME_MESSAGE>", "credits": 0})
_response("POST /api/tokens/{token_id}/refresh-at", {"success": True, "message": "<RUNTIME_MESSAGE>", "token": {"id": 1, "email": "<ACCOUNT_EMAIL>", "at_expires": "<ISO_8601_TIMESTAMP>"}})
_BROWSER_SESSION_EXAMPLE = {
    "token_id": 1, "enabled": True, "status": "ready", "browser_open": False,
    "last_sync_at": "<ISO_8601_TIMESTAMP>", "error_code": None, "interval_minutes": 30,
}
_response("POST /api/browser-sessions/accounts", {"success": True, "created": True, "session": {**_BROWSER_SESSION_EXAMPLE, "status": "opening", "browser_open": False, "last_sync_at": None}})
_response(["GET /api/tokens/{token_id}/browser-session", "POST /api/tokens/{token_id}/browser-session/sync"], {"success": True, "session": _BROWSER_SESSION_EXAMPLE})
_response("POST /api/tokens/{token_id}/browser-session/login", {"success": True, "session": {**_BROWSER_SESSION_EXAMPLE, "status": "opening", "browser_open": False, "last_sync_at": None}})
_response("POST /api/tokens/{token_id}/browser-session/stop", {"success": True, "session": {**_BROWSER_SESSION_EXAMPLE, "enabled": False, "status": "stopped"}})
_response("POST /api/tokens/st2at", {"success": True, "message": "<RUNTIME_MESSAGE>", "access_token": "<ACCESS_TOKEN>", "email": "<ACCOUNT_EMAIL>", "expires": "<ISO_8601_TIMESTAMP>"})
_response("POST /api/tokens/import", {"success": True, "added": 1, "updated": 0, "errors": None, "message": "<RUNTIME_MESSAGE>"})
_response("GET /api/config/proxy", {"success": True, "config": {"enabled": False, "proxy_url": "", "media_proxy_enabled": False, "media_proxy_url": ""}})
_response("GET /api/proxy/config", {"proxy_enabled": False, "proxy_url": "", "media_proxy_enabled": False, "media_proxy_url": ""})
_response("POST /api/proxy/test", {"success": True, "message": "<RUNTIME_MESSAGE>", "test_url": "https://flow.google.com/", "final_url": "https://<TARGET_HOST>/<PATH>", "status_code": 200, "elapsed_ms": 0})
_response(["GET /api/config/generation", "GET /api/generation/timeout"], {"success": True, "config": {"image_timeout": 300, "video_timeout": 1500, "max_retries": 3}})
_response("GET /api/call-logic/config", {"success": True, "config": {"call_mode": "polling", "polling_mode_enabled": True}})
_response("POST /api/call-logic/config", {"success": True, "message": "<RUNTIME_MESSAGE>", "config": {"call_mode": "polling", "polling_mode_enabled": True}})
_response("GET /api/system/info", {"success": True, "info": {"total_tokens": 0, "active_tokens": 0, "total_credits": 0, "version": "1.0.0"}})
_response("GET /health", {"backend_running": True, "has_active_tokens": False, "total_tokens": 0, "active_tokens": 0, "tokens_missing_at": 0, "tokens_expired": 0, "tokens_expiring_within_1h": 0, "banned_429_tokens": 0, "captcha_method": "<CONFIGURED_METHOD>", "remote_browser_configured": False})
_response("GET /api/stats", {"total_tokens": 0, "active_tokens": 0, "total_images": 0, "total_videos": 0, "total_errors": 0, "today_images": 0, "today_videos": 0, "today_errors": 0})
_LOG_EXAMPLE = {"id": 1, "token_id": 1, "token_email": "<ACCOUNT_EMAIL>", "token_username": "<ACCOUNT_NAME>", "operation": "<OPERATION>", "model": "<MODEL_ID>", "prompt_excerpt": "<PROMPT_FIRST_200_CHARS>", "client_key_id": 1, "client_key_name": "<CLIENT_KEY_NAME>", "job_id": "<JOB_ID_OR_EMPTY>", "status_code": 200, "duration": 0, "status_text": "<RUNTIME_STATUS>", "progress": 100, "created_at": "<TIMESTAMP>", "updated_at": "<TIMESTAMP>", "error_summary": ""}
_response("GET /api/logs", [_LOG_EXAMPLE])
_response("GET /api/logs/{log_id}", {**_LOG_EXAMPLE, "timings": {"total_ms": 0, "stages": [{"id": "upload_images", "ms": 0}], "other_ms": 0, "input_images": 0, "upload_cache": {"hits": 0, "misses": 0}}, "request_body": "<SAVED_REQUEST_PAYLOAD>", "response_body": "<SAVED_RESPONSE_PAYLOAD>"})
_response("GET /api/logs/summary", {"hours": 24, "since": "<TIMESTAMP>", "total": 0, "truncated": False, "success": 0, "failed": 0, "running": 0, "success_rate": None, "duration": {"count": 0, "median": None, "p95": None}, "upload_cache": {"requests": 0, "hits": 0, "misses": 0, "hit_rate": None}, "by_account": [], "by_model": [], "by_client_key": [], "buckets": []})
_response("GET /api/logs/retention", {"success": True, "retention_days": 0, "last_run_at": None, "last_purged": 0})
_response("PUT /api/logs/retention", {"success": True, "purged": 0, "retention_days": 30, "last_run_at": "<TIMESTAMP>", "last_purged": 0})
_MUSE_SETTINGS = {"success": True, "enabled": False, "base_url": "http://127.0.0.1:18610", "default_base_url": "http://127.0.0.1:18610", "has_api_key": True, "has_admin_key": False, "chat_timeout": 300, "image_timeout": 300, "video_timeout": 900, "models": ["muse-chat", "muse-image", "muse-video"]}
_response("GET /api/providers/muse", _MUSE_SETTINGS)
_response("PUT /api/providers/muse", _MUSE_SETTINGS)
_response("POST /api/providers/muse/test", {"success": True, "reachable": True, "api_key_ok": True, "admin_key_ok": True, "driver": "browser", "accounts": {"total": 1, "available": 1, "invalid": 0, "inflight": 0}, "models": ["muse-chat", "muse-image", "muse-video"]})
_response("POST /api/providers/muse/key-from-file", {**_MUSE_SETTINGS, "key_file": "<PATH_TO_API_KEY_FILE>", "admin_key_cleared": False, "probe": {"reachable": True, "api_key_ok": True, "admin_key_ok": True, "driver": "browser", "accounts": {"total": 1, "available": 1, "invalid": 0, "inflight": 0}}})
_response("GET /api/providers/muse/accounts", {"success": True, "accounts": [{"id": "<ACCOUNT_ID>", "label": "<ACCOUNT_LABEL>", "status": "active", "enabled": True, "cooldown_until": 0, "last_error": None, "last_used_at": 0, "success_count": 0, "fail_count": 0, "proxy": False, "session_expires": 0, "quota": None}]})
_LOGIN_STATE = {"success": True, "status": "waiting", "message": "<RUNTIME_MESSAGE>", "started_at": 0, "account_id": None, "created": None, "label": "<ACCOUNT_LABEL>"}
_response(["POST /api/providers/muse/login", "GET /api/providers/muse/login", "DELETE /api/providers/muse/login"], _LOGIN_STATE)
_MUSE_ACCOUNT = {"id": "acc_0123456789", "label": "<ACCOUNT_LABEL>", "status": "active", "enabled": True, "cooldown_until": 0, "last_error": None, "last_used_at": 0, "success_count": 0, "fail_count": 0, "proxy": False, "session_expires": 0, "quota": {"plan": "<PLAN_NAME>", "used_percent": 0.0, "resets": "<DATE>", "extra_left": "<TEXT>", "checked_at": 0}, "blocked": {}}
_response("POST /api/providers/muse/accounts", {"success": True, "created": True, "missing_cookies": [], "account": _MUSE_ACCOUNT})
_response(["PATCH /api/providers/muse/accounts/{account_id}", "POST /api/providers/muse/accounts/{account_id}/reset"], {"success": True, "account": _MUSE_ACCOUNT})
_response("DELETE /api/providers/muse/accounts/{account_id}", {"success": True, "deleted": "acc_0123456789"})
_response("POST /api/providers/muse/accounts/{account_id}/renew", {"success": True, "ok": True, "error": None})
_response("POST /api/providers/muse/accounts/{account_id}/quota", {"success": True, "quota": _MUSE_ACCOUNT["quota"]})
_response("GET /api/admin/config", {"admin_username": "<ADMIN_USERNAME>", "api_key": "<GENERATION_API_KEY>", "error_ban_threshold": 3, "debug_enabled": False})
_response("POST /api/admin/debug", {"success": True, "message": "<RUNTIME_MESSAGE>", "enabled": True})
_REFRESH_CONFIG = {"at_auto_refresh_enabled": True, "protocol_refresh_enabled": True, "refresh_interval_minutes": 30}
_response("GET /api/token-refresh/config", {"success": True, "config": _REFRESH_CONFIG})
_response("POST /api/token-refresh/config", {"success": True, "applied_to_tokens": 0, "config": _REFRESH_CONFIG})
_response("GET /api/cache/config", {"success": True, "config": {"enabled": True, "timeout": 7200, "base_url": "https://<PUBLIC_FLOW2API_HOST>", "effective_base_url": "https://<PUBLIC_FLOW2API_HOST>"}})
_response("POST /api/captcha/config", {"success": True, "message": "<RUNTIME_MESSAGE>", "runtime_prepare_started": True, "runtime_prepare_message": "<RUNTIME_MESSAGE>", "runtime_status_method": "personal"})
_response("GET /api/captcha/config", {**_CAPTCHA_BODY, "flow2api_team_base_url": "<FIXED_TEAM_SERVICE_URL>", "flow2api_team_client_key": "<MASKED_TEAM_KEY>", "flow2api_team_task_type": "RecaptchaV3TaskProxylessM1S9"})
_response("GET /api/captcha/runtime-status", {"state": "idle", "active": False, "message": "", "error": "", "updated_at": None, "last_completed_at": None, "sequence": 0, "method": "personal", "task_running": False})
_response("GET /api/captcha/browser-stats", {"captcha_method": "browser", "running": False, "browsers": []})
_response("POST /api/captcha/score-test", {
    "success": True, "message": "<RUNTIME_MESSAGE>", "captcha_method": "<CONFIGURED_METHOD>",
    "website_url": "https://<TEST_SITE>/", "website_key": "<PUBLIC_SITE_KEY>", "action": "<PAGE_ACTION>",
    "verify_url": "https://<VERIFY_HOST>/<PATH>", "enterprise": False, "token_acquired": True,
    "token_preview": "<MASKED_CAPTCHA_TOKEN>", "token_elapsed_ms": 0, "verify_elapsed_ms": 0,
    "verify_http_status": 200, "score": 0.9, "verify_result": {"success": True, "score": 0.9},
    "verify_request_meta": {"mode": "server_post", "proxy_used": False, "user_agent": "<USER_AGENT>", "accept_language": "<ACCEPT_LANGUAGE>", "sec_ch_ua": "<CLIENT_HINT>", "sec_ch_ua_mobile": "<CLIENT_HINT>", "sec_ch_ua_platform": "<CLIENT_HINT>", "origin": "<ORIGIN>", "referer": "<REFERER>", "x_requested_with": "XMLHttpRequest", "proxy_source": "none", "proxy_url": "", "impersonate": "chrome"},
    "browser_proxy_enabled": False, "browser_proxy_url": "", "fingerprint": {}, "elapsed_ms": 0,
})
_response("GET /api/plugin/config", {"success": True, "config": {"connection_token": "<PLUGIN_CONNECTION_TOKEN>", "connection_url": "https://<FLOW2API_HOST>/api/plugin/update-token", "auto_enable_on_update": True}})
_response("POST /api/plugin/config", {"success": True, "message": "<RUNTIME_MESSAGE>", "connection_token": "<PLUGIN_CONNECTION_TOKEN>", "auto_enable_on_update": True})
_response("POST /api/plugin/update-token", {"success": True, "message": "<RUNTIME_MESSAGE>", "action": "added", "token_id": 1})
_response("POST /api/plugin/check-tokens", {"success": True, "tokens": [{"id": 1, "email": "<ACCOUNT_EMAIL>", "is_active": True, "needs_refresh": False, "at_expires": "<ISO_8601_TIMESTAMP>", "last_used_at": None, "protocol_mode": "protocol", "auto_refresh_enabled": True, "refresh_interval_minutes": 30, "last_st_refresh_at": None, "last_st_refresh_result": "", "credits": 0}]})
_response("GET /v1/models", {"object": "list", "data": [{"id": "<CONCRETE_MODEL_ID>", "object": "model", "owned_by": "flow2api", "description": "<MODEL_DESCRIPTION>"}]})
_response("GET /v1/models/aliases", {"object": "list", "data": [{"id": "<BASE_ALIAS_ID>", "object": "model", "owned_by": "flow2api", "description": "<MODEL_DESCRIPTION>", "is_alias": True}]})

_GEMINI_MODEL = {"name": "models/<MODEL_ID>", "displayName": "<MODEL_ID>", "description": "<MODEL_DESCRIPTION>", "version": "flow2api", "inputTokenLimit": 0, "outputTokenLimit": 0, "supportedGenerationMethods": ["generateContent", "streamGenerateContent"]}
_response(["GET /v1beta/models", "GET /models"], {"models": [_GEMINI_MODEL]})
_response(["GET /v1beta/models/{model}", "GET /models/{model}"], _GEMINI_MODEL)
_response("POST /v1/chat/completions", {"id": "<CHAT_COMPLETION_ID>", "object": "chat.completion", "created": 0, "model": "flow2api", "choices": [{"index": 0, "message": {"role": "assistant", "content": "![Generated Image](https://<MEDIA_HOST>/<IMAGE_PATH>)"}, "finish_reason": "stop"}]})
_response(["POST /v1beta/models/{model}:generateContent", "POST /models/{model}:generateContent"], {"candidates": [{"content": {"role": "model", "parts": [{"inlineData": {"mimeType": "image/png", "data": "<BASE64_IMAGE_BYTES>"}}]}, "finishReason": "STOP", "index": 0}], "modelVersion": "<RESOLVED_MODEL_ID>"})
_response(["POST /v1beta/models/{model}:streamGenerateContent", "POST /models/{model}:streamGenerateContent"], "data: {\"candidates\":[{\"content\":{\"role\":\"model\",\"parts\":[{\"text\":\"<PROGRESS_OR_OUTPUT>\"}]},\"index\":0}],\"modelVersion\":\"<RESOLVED_MODEL_ID>\"}\n\n")
_response("GET /api/integration/reference", {"version": 1, "endpoints": [], "models": [], "aliases": [], "model_parameters": [], "schemas": {}})
_CLIENT_KEY_EXAMPLE = {
    "id": 1, "name": "<CLIENT_NAME>", "key_prefix": "sk-flow-ab12", "is_active": True,
    "rate_limit_per_minute": 60, "max_concurrent": 3, "allowed_models": [], "total_requests": 0,
    "created_at": "<ISO_8601_TIMESTAMP>", "last_used_at": None, "in_flight": 0, "requests_last_minute": 0,
}
_response("GET /api/client-keys", {"success": True, "client_keys": [_CLIENT_KEY_EXAMPLE]})
_response(["POST /api/client-keys", "POST /api/client-keys/{key_id}/rotate"], {"success": True, "client_key": _CLIENT_KEY_EXAMPLE, "api_key": "<CLIENT_API_KEY_SHOWN_ONCE>"})
_response("PUT /api/client-keys/{key_id}", {"success": True, "client_key": _CLIENT_KEY_EXAMPLE})
_response("DELETE /api/client-keys/{key_id}", {"success": True})
_response("GET /api/client-keys/models", {"success": True, "models": [{"id": "<MODEL_ID>", "type": "image", "kind": "model"}]})


_MODEL_PARAMETER_NOTES = _text(
    " Use model=omni-1.2-flash or omni-1.1-flash with generationConfig.videoConfig {durationSeconds,aspectRatio}; Veo families veo-3.1-fast/lite/quality also accept mode=t2v/i2v/r2v where registered, and omni-1.2-flash accepts mode=i2v (Frames to Video), mode=extend and mode=edit. Veo defaults to t2v; Omni uses auto and selects text/reference generation from 0–10 input images (0–7 for Omni 1.1). Existing family defaults remain 8 seconds and 16:9. Selecting Veo i2v without a duration defaults to 4 seconds; r2v/extend/edit default to 8. Omni 1.2 supports integer seconds 3–15 in both 16:9 and 9:16 (11–15 seconds need a Google AI Plus, Pro or Ultra subscription); Omni 1.1 supports 4/6/8/10. Veo t2v supports 4/6/8, i2v supports 4/6, and r2v supports 8 on fast/lite only. Omni 1.2 i2v takes a start frame, or a start and an end frame (two images) for 3–10 seconds and a start frame only for 11–15 seconds. Omni 1.2 extend appends 3–10 seconds and edit rewrites a 3–15 second source (durationSeconds is the source length); both are 720p only and run on the account that owns the source video. Use the exact variants in model_parameters rather than combining independent parameter value lists. Unsupported combinations return HTTP 400 before generation; malformed typed bodies return HTTP 422. Explicit concrete IDs and legacy aliases retain their configured behavior. Canonical videoConfig accepts only durationSeconds/aspectRatio/mode. Top-level duration_seconds/durationSeconds and aspect_ratio/aspectRatio are compatibility alternatives; canonical fields take priority. Raw extra_body/extraBody.generationConfig.videoConfig is accepted; OpenAI SDK extra_body merges the same generationConfig into outgoing JSON. Keep image options in generationConfig.imageConfig. Gemini requests use the family name in the URL and the same generationConfig body; video extension and editing require the OpenAI source-media marker flow (extend://ID in an image_url part, ID = data-media-id of a streamed or job result).",
    " Dùng model=omni-1.2-flash hoặc omni-1.1-flash cùng generationConfig.videoConfig {durationSeconds,aspectRatio}; dòng Veo veo-3.1-fast/lite/quality còn nhận mode=t2v/i2v/r2v nếu có trong registry, còn omni-1.2-flash nhận mode=i2v (Frames to Video), mode=extend và mode=edit. Veo mặc định t2v; Omni dùng auto, tự chọn tạo từ chữ/ảnh theo 0–10 ảnh đầu vào (0–7 với Omni 1.1). Mặc định dòng giữ 8 giây và 16:9. Chọn Veo i2v mà thiếu thời lượng dùng 4 giây; r2v/extend/edit dùng 8. Omni 1.2 nhận số giây nguyên 3–15 cho cả 16:9 và 9:16 (11–15 giây cần gói Google AI Plus, Pro hoặc Ultra); Omni 1.1 nhận 4/6/8/10. Veo t2v nhận 4/6/8, i2v nhận 4/6, r2v chỉ nhận 8 trên fast/lite. Omni 1.2 i2v nhận ảnh đầu, hoặc ảnh đầu và ảnh cuối (hai ảnh) với 3–10 giây, còn 11–15 giây chỉ nhận ảnh đầu. Omni 1.2 extend nối thêm 3–10 giây, edit viết lại video nguồn dài 3–15 giây (durationSeconds là độ dài nguồn); cả hai chỉ có 720p và chạy trên tài khoản sở hữu video nguồn. Dùng biến thể chính xác trong model_parameters, không ghép tùy ý các danh sách giá trị. Tổ hợp không hỗ trợ trả HTTP 400 trước khi tạo; body sai kiểu trả HTTP 422. ID biến thể và alias legacy giữ hành vi cũ. videoConfig chuẩn chỉ nhận durationSeconds/aspectRatio/mode. duration_seconds/durationSeconds và aspect_ratio/aspectRatio cấp ngoài là cách tương thích; trường chuẩn được ưu tiên. Nhận raw extra_body/extraBody.generationConfig.videoConfig; OpenAI SDK gộp generationConfig từ extra_body vào JSON gửi đi. Tham số ảnh giữ trong generationConfig.imageConfig. Gemini đặt tên dòng trong URL và dùng cùng body generationConfig; nối dài và chỉnh sửa video cần luồng đánh dấu media nguồn của OpenAI (extend://ID trong part image_url, ID = data-media-id của kết quả stream hoặc job).",
    " 使用 model=omni-1.2-flash 或 omni-1.1-flash，参数放在 generationConfig.videoConfig {durationSeconds,aspectRatio}；Veo 系列 veo-3.1-fast/lite/quality 可按 registry 支持设置 mode=t2v/i2v/r2v，omni-1.2-flash 支持 mode=i2v（首尾帧生视频）、mode=extend 与 mode=edit。Veo 默认 t2v；Omni 使用 auto，按 0–10 张输入图选择文生或参考图路径（Omni 1.1 为 0–7 张）。现有系列默认保持 8 秒、16:9。Veo i2v 未指定时长时默认 4 秒，r2v/extend/edit 默认 8 秒。Omni 1.2 在 16:9 和 9:16 均支持整数 3–15 秒（11–15 秒需要 Google AI Plus、Pro 或 Ultra 订阅）；Omni 1.1 支持 4/6/8/10 秒。Veo t2v 支持 4/6/8，i2v 支持 4/6，r2v 仅 fast/lite 支持 8 秒。Omni 1.2 i2v 接受首帧，或首帧加尾帧（两张图，3–10 秒）；11–15 秒只接受首帧。Omni 1.2 extend 追加 3–10 秒，edit 重写 3–15 秒的源视频（durationSeconds 为源视频长度）；两者仅支持 720p，并在拥有源视频的账号上执行。应使用 model_parameters 中的实际变体，不应任意组合独立参数列表。不支持的组合在生成前返回 HTTP 400，类型或结构错误返回 HTTP 422。具体变体 ID 和旧别名保持原有行为。标准 videoConfig 仅接受 durationSeconds/aspectRatio/mode；顶层 duration_seconds/durationSeconds、aspect_ratio/aspectRatio 为兼容格式，标准字段优先。支持原始 extra_body/extraBody.generationConfig.videoConfig；OpenAI SDK 会把 extra_body 中的 generationConfig 合并至发送 JSON。图片参数继续使用 generationConfig.imageConfig。Gemini 将系列名放在 URL，使用相同 generationConfig 正文；视频续写与编辑需要 OpenAI 源媒体标记流程（image_url 中的 extend://ID，ID 为流式或任务结果中的 data-media-id）。",
)
_MEDIA_CONFIG_NOTES = _text(
    " Public video family requests reject malformed raw extra_body/extraBody or wrapped generationConfig objects and nonempty imageConfig. Image family aliases reject nonempty videoConfig. Null, empty objects and config objects containing only null values remain omitted defaults; concrete IDs and legacy video aliases retain their existing resolution behavior.",
    " Yêu cầu dòng video công khai từ chối raw extra_body/extraBody hoặc generationConfig bọc ngoài sai cấu trúc, và imageConfig có giá trị. Alias dòng ảnh từ chối videoConfig có giá trị. Null, đối tượng rỗng hoặc cấu hình chỉ chứa null vẫn được xem là bỏ qua để dùng mặc định; ID cụ thể và alias video legacy giữ cách phân giải cũ.",
    " 公开视频系列请求会拒绝结构错误的原始 extra_body/extraBody 或其 generationConfig，以及含有效字段值的 imageConfig。图片系列别名拒绝含有效字段值的 videoConfig。null、空对象及字段全为 null 的配置仍按省略处理并使用默认值；具体 ID 和旧视频别名保持现有解析行为。",
)
for _key in (
    "POST /v1/chat/completions",
    "POST /v1beta/models/{model}:generateContent", "POST /models/{model}:generateContent",
    "POST /v1beta/models/{model}:streamGenerateContent", "POST /models/{model}:streamGenerateContent",
    "GET /api/integration/reference",
):
    for _language in ("en", "vi", "zh-CN"):
        ENDPOINT_NOTES[_key]["details"][_language] += _MODEL_PARAMETER_NOTES[_language] + _MEDIA_CONFIG_NOTES[_language]

_BUSY_NOTES = _text(
    " Capacity and limits: when every account is at its concurrency limit the request waits in a bounded first-in-first-out queue (its length and wait time come from the server configuration; see capacity in the integration reference). A full queue or an expired wait returns HTTP 429 with a Retry-After header in seconds; the error has type rate_limit_error, code server_busy and retry_after, and no generation was started. A per-client key can also return HTTP 429 with code rate_limit_exceeded (requests per minute), concurrency_limit_exceeded (concurrent requests) or credit_budget_exceeded (monthly credit budget spent; Retry-After runs to the 1st of the next month, UTC), also with Retry-After. For streaming, a rejection known before streaming starts is a normal HTTP 429 response; a wait that expires after streaming began is delivered as an SSE error event with status_code 429 and retry_after. When no account can serve the model at all the response stays HTTP 503. Long or retried work should use the job API: POST /v1/jobs (same body as chat completions) returns a job to poll at GET /v1/jobs/{id}, and an Idempotency-Key header makes a retry return the original job instead of generating twice.",
    " Năng lực và giới hạn: khi mọi tài khoản đều đạt giới hạn đồng thời, request chờ trong hàng đợi vào trước ra trước có giới hạn (độ dài và thời gian chờ lấy từ cấu hình server, xem capacity trong tài liệu tích hợp). Hàng đợi đầy hoặc hết thời gian chờ trả HTTP 429 kèm header Retry-After (giây); lỗi có type rate_limit_error, code server_busy và retry_after, và việc tạo chưa bắt đầu. Khóa riêng của khách còn có thể trả HTTP 429 với code rate_limit_exceeded (số request mỗi phút), concurrency_limit_exceeded (số request đồng thời) hoặc credit_budget_exceeded (đã dùng hết hạn mức credit tháng; Retry-After tính đến ngày 1 tháng sau, UTC), cũng kèm Retry-After. Với stream, từ chối biết trước khi luồng bắt đầu là phản hồi HTTP 429 bình thường; chờ hết hạn sau khi luồng đã bắt đầu được gửi dưới dạng sự kiện lỗi SSE có status_code 429 và retry_after. Khi không tài khoản nào phục vụ được model, phản hồi vẫn là HTTP 503. Việc dài hoặc cần retry nên dùng API job: POST /v1/jobs (cùng body với chat completions) trả job để poll tại GET /v1/jobs/{id}, và header Idempotency-Key giúp retry trả về job gốc thay vì tạo hai lần.",
    " 容量与限制：所有账号都达到并发上限时，请求在服务端有界先进先出队列中等待（长度与等待时间来自服务端配置，见集成参考中的 capacity）。队列已满或等待到期时返回 HTTP 429 和 Retry-After 响应头（秒）；错误含 type rate_limit_error、code server_busy 和 retry_after，且生成尚未开始。按客户端分配的 Key 还可能返回 HTTP 429，code 为 rate_limit_exceeded（每分钟请求数）、concurrency_limit_exceeded（并发请求数）或 credit_budget_exceeded（本月 credit 额度已用完，Retry-After 到下月 1 日 UTC），同样带 Retry-After。对流式路由，流开始前即可判定的拒绝是普通 HTTP 429 响应；流开始后才到期的等待以 status_code 429 和 retry_after 的 SSE 错误事件送达。若没有任何账号能服务该模型，仍返回 HTTP 503。较长或需要重试的工作应使用任务 API：POST /v1/jobs（正文与 chat completions 相同）返回任务，在 GET /v1/jobs/{id} 轮询；Idempotency-Key 请求头可让重试返回原任务而不是重复生成。",
)
for _key in (
    "POST /v1/chat/completions",
    "POST /v1beta/models/{model}:generateContent", "POST /models/{model}:generateContent",
    "POST /v1beta/models/{model}:streamGenerateContent", "POST /models/{model}:streamGenerateContent",
):
    for _language in ("en", "vi", "zh-CN"):
        ENDPOINT_NOTES[_key]["details"][_language] += _BUSY_NOTES[_language]

_MODEL_ACCESS_NOTES = _text(
    " Per-key model access: a client key may be limited to certain models (allowed_models on the key; empty means every model). A request for a model outside the list returns HTTP 403 with type permission_error and code model_not_allowed, before any generation starts and without using account capacity. The check uses both the requested name and the model it resolves to, so a key allowed only gemini-3.1-flash-image-square can call the family gemini-3.1-flash-image with a square aspect ratio but not a landscape one. The server master key is never limited.",
    " Quyền model theo khóa: khóa khách có thể bị giới hạn vào một số model (allowed_models của khóa; rỗng nghĩa là mọi model). Request model ngoài danh sách trả HTTP 403 với type permission_error và code model_not_allowed, trước khi bắt đầu tạo và không tốn năng lực tài khoản. Việc kiểm tra dùng cả tên được yêu cầu lẫn model mà nó phân giải ra, nên khóa chỉ được phép gemini-3.1-flash-image-square có thể gọi dòng gemini-3.1-flash-image với tỉ lệ vuông nhưng không gọi được tỉ lệ ngang. Khóa gốc của server không bao giờ bị giới hạn.",
    " 按 Key 限制模型：客户端 Key 可以只允许部分模型（Key 的 allowed_models，空表示全部模型）。请求列表之外的模型会在生成开始前返回 HTTP 403，type 为 permission_error，code 为 model_not_allowed，且不占用账号容量。检查同时使用请求的名称和解析后的模型，因此只允许 gemini-3.1-flash-image-square 的 Key 可以用正方形比例调用系列 gemini-3.1-flash-image，但不能用横向比例。服务器主 Key 永不受限。",
)
for _key in (
    "POST /v1/chat/completions",
    "POST /v1beta/models/{model}:generateContent", "POST /models/{model}:generateContent",
    "POST /v1beta/models/{model}:streamGenerateContent", "POST /models/{model}:streamGenerateContent",
):
    for _language in ("en", "vi", "zh-CN"):
        ENDPOINT_NOTES[_key]["details"][_language] += _MODEL_ACCESS_NOTES[_language]

_MODEL_LISTING_NOTES = _text(
    " With a client key that has an allow-list, the list contains only the models that key may use; a family or alias is included when the name or any variant it can resolve to is allowed. Other keys see every model.",
    " Với khóa khách có danh sách cho phép, danh sách chỉ gồm model khóa đó được dùng; dòng hoặc alias được đưa vào khi tên đó hoặc bất kỳ biến thể nào nó phân giải ra được phép. Các khóa khác thấy mọi model.",
    " 使用设置了允许列表的客户端 Key 时，返回的列表只包含该 Key 可用的模型；当名称本身或其可解析出的任一变体被允许时，系列或别名会被包含。其他 Key 看到全部模型。",
)
for _key in (
    "GET /v1/models", "GET /v1/models/aliases",
    "GET /v1beta/models", "GET /models", "GET /v1beta/models/{model}", "GET /models/{model}",
):
    for _language in ("en", "vi", "zh-CN"):
        ENDPOINT_NOTES[_key]["details"][_language] += _MODEL_LISTING_NOTES[_language]

for _key in ("POST /api/client-keys", "PUT /api/client-keys/{key_id}"):
    for _language, _note in zip(("en", "vi", "zh-CN"), (
        " allowed_models limits the models the key may use (empty array: every model); see the field description. Changes apply from the next request.",
        " allowed_models giới hạn model khóa được dùng (mảng rỗng: mọi model); xem mô tả trường. Thay đổi áp dụng từ request kế tiếp.",
        " allowed_models 限制该 Key 可用的模型（空数组：全部模型），见字段说明。更改从下一个请求开始生效。",
    )):
        ENDPOINT_NOTES[_key]["details"][_language] += _note

_FLOW_CATALOG_NOTES = _text(
    " Models follow Flow's own model table. Omni 1.2 Flash accepts up to 10 reference images (Omni 1.1: 7). Omni 1.2 360p drafts cost one third of the credits and are requested by explicit ID omni-1.2-flash-360p-{3..15}s-{landscape|portrait}, which also take up to 10 reference images. Nano Banana Pro is the family gemini-3.0-pro-image (concrete IDs gemini-3.0-pro-image-*). Flow retires Veo 3.1 Fast, Veo 3.1 Quality and Omni 1.1 Flash on 2026-12-05: until then their listing descriptions end with (retires YYYY-MM-DD); from that date they leave every model list and a request for them returns HTTP 400.",
    " Model bám theo bảng model của chính Flow. Omni 1.2 Flash nhận tối đa 10 ảnh tham chiếu (Omni 1.1: 7). Bản nháp Omni 1.2 360p tốn 1/3 credit, gọi bằng ID tường minh omni-1.2-flash-360p-{3..15}s-{landscape|portrait} và cũng nhận tối đa 10 ảnh tham chiếu. Nano Banana Pro là dòng gemini-3.0-pro-image (ID cụ thể gemini-3.0-pro-image-*). Flow gỡ Veo 3.1 Fast, Veo 3.1 Quality và Omni 1.1 Flash vào 2026-12-05: trước ngày đó mô tả trong danh sách kết thúc bằng (retires YYYY-MM-DD); từ ngày đó chúng biến mất khỏi mọi danh sách model và request trả HTTP 400.",
    " 模型以 Flow 自己的模型表为准。Omni 1.2 Flash 最多接受 10 张参考图（Omni 1.1 为 7 张）。Omni 1.2 360p 草稿只需三分之一积分，用显式 ID omni-1.2-flash-360p-{3..15}s-{landscape|portrait} 调用，同样最多 10 张参考图。Nano Banana Pro 是系列 gemini-3.0-pro-image（具体 ID 为 gemini-3.0-pro-image-*）。Flow 将在 2026-12-05 下线 Veo 3.1 Fast、Veo 3.1 Quality 和 Omni 1.1 Flash：此前列表描述以 (retires YYYY-MM-DD) 结尾；从该日起它们不再出现在任何模型列表中，请求会返回 HTTP 400。",
)
for _key in (
    "GET /v1/models", "GET /v1beta/models", "GET /models", "POST /v1/chat/completions",
):
    for _language in ("en", "vi", "zh-CN"):
        ENDPOINT_NOTES[_key]["details"][_language] += _FLOW_CATALOG_NOTES[_language]



# Authenticated remote desktop for the optional Linux VPS stack.
_add("GET /api/browser-desktop/config",
     ("Inspect remote desktop availability", "Xem khả năng mở màn hình VPS", "查看服务器桌面可用性"),
     ("Returns {success,desktop:{enabled,url}}. The optional VPS environment enables the desktop; local/default installs return enabled=false and url=null. The only enabled viewer URL is /browser-desktop/. No VNC address, password or browser profile is disclosed.",
      "Trả {success,desktop:{enabled,url}}. Môi trường VPS tùy chọn bật màn hình; bản local/mặc định trả enabled=false, url=null. Đường dẫn xem khi bật là /browser-desktop/. Không trả địa chỉ VNC, mật khẩu hay profile trình duyệt.",
      "返回 {success,desktop:{enabled,url}}。可选 VPS 环境启用桌面；本地或默认部署返回 enabled=false、url=null。启用时查看地址仅为 /browser-desktop/。不返回 VNC 地址、密码或浏览器 profile。"))
_add("GET /browser-desktop/",
     ("Open the administrator's VPS desktop", "Mở màn hình VPS của quản trị viên", "打开管理员 VPS 桌面"),
     ("Cookie-admin-session protected HTML viewer. Unauthenticated requests redirect to /login. Disabled or unavailable desktop returns HTTP 503. Uses noVNC over the same authenticated origin; it does not sign into Google automatically. The human operates normal Chrome, then closes the dedicated profile windows to let cookie synchronization run. Closing the viewer tab only disconnects the desktop viewer.",
      "Trang HTML cần cookie phiên quản trị. Chưa đăng nhập chuyển tới /login. Màn hình chưa bật hoặc không sẵn sàng trả HTTP 503. Dùng noVNC cùng origin đã xác thực; không tự đăng nhập Google. Người dùng thao tác Chrome thường rồi đóng các cửa sổ profile riêng để đồng bộ cookie. Đóng tab xem chỉ ngắt kết nối màn hình.",
      "HTML 查看器需要管理会话 Cookie；未登录重定向至 /login。桌面未启用或不可用时返回 HTTP 503。通过同源 noVNC 连接，不自动登录 Google。用户操作普通 Chrome，关闭该独立 profile 的窗口后才同步 Cookie。关闭查看标签页仅断开桌面查看连接。"), auth="public")
_add("GET /browser-desktop/assets/{asset_path:path}",
     ("Load protected noVNC assets", "Tải tài nguyên noVNC được bảo vệ", "加载受保护的 noVNC 资源"),
     ("Serves noVNC ES modules and assets from a fixed configured server directory after admin authentication. Rejects path traversal, absolute paths and symlink escapes. Disabled desktop returns 503 and missing assets return 404. These are viewer dependencies, not account files or exported cookies.",
      "Trả module ES và tài nguyên noVNC từ thư mục server cố định sau khi xác thực quản trị. Từ chối đi ngược thư mục, đường dẫn tuyệt đối và liên kết vượt thư mục. Màn hình chưa bật trả 503, tệp thiếu trả 404. Đây là tài nguyên của trình xem, không phải tệp tài khoản hay cookie xuất ra.",
      "管理验证后从固定服务器目录提供 noVNC ES 模块和资源。拒绝路径遍历、绝对路径和符号链接越界。未启用桌面返回 503，资源不存在返回 404。仅提供查看器依赖，不提供账号文件或导出 Cookie。"))
_add("WEBSOCKET /api/browser-desktop/ws",
     ("Connect the authenticated desktop stream", "Kết nối luồng màn hình đã xác thực", "连接已验证的桌面流"),
     ("Browser WebSocket using only the admin_session cookie and exact same-origin Origin. Query parameters are rejected; do not send API keys, passwords or remote destinations in the URL. Relays binary RFB only to fixed container-loopback port 5900; there is no user-selectable target. Invalid/expired session or origin closes with 1008; unavailable desktop closes with 1013. Revoked admin sessions disconnect within the session-check interval. Viewer disconnect closes only its relay, preserving Chrome and the login watcher. RFB client may offer the binary subprotocol.",
      "WebSocket trình duyệt chỉ dùng cookie admin_session và Origin khớp chính xác cùng nguồn. Từ chối query; không gửi API key, mật khẩu hay đích kết nối qua URL. Chỉ chuyển RFB nhị phân tới cổng 5900 loopback cố định trong container; không chọn đích từ người dùng. Phiên hoặc Origin sai/hết hạn đóng mã 1008; màn hình không sẵn sàng đóng 1013. Phiên quản trị bị thu hồi sẽ ngắt trong chu kỳ kiểm tra. Ngắt trình xem chỉ đóng cầu nối, giữ Chrome và bộ theo dõi đăng nhập. Có thể đề nghị subprotocol binary.",
      "浏览器 WebSocket 仅使用 admin_session Cookie 和完全同源 Origin。拒绝查询参数；不要在 URL 中发送 API Key、密码或远程目标。仅将二进制 RFB 转发至容器固定 loopback 5900，不接受用户指定目标。会话或 Origin 无效/过期以 1008 关闭，桌面不可用以 1013 关闭。管理会话撤销后在检查周期内断开。断开查看器仅关闭转发连接，保留 Chrome 与登录监视。客户端可请求 binary 子协议。"), auth="public")
_add("GET /static/browser-desktop.js",
     ("Load the desktop viewer logic", "Tải mã trình xem màn hình VPS", "加载桌面查看器逻辑"),
     ("Public no-store JavaScript for the translated noVNC viewer; it contains no credentials or VNC connection secret. Actual viewer assets and desktop WebSocket require the administrator session.",
      "JavaScript công khai không lưu cache cho trình xem noVNC đa ngôn ngữ; không chứa thông tin xác thực hoặc bí mật VNC. Tài nguyên noVNC và WebSocket thực tế cần phiên quản trị.",
      "公开且不缓存的多语言 noVNC 查看器 JavaScript，不含凭据或 VNC 连接密钥。实际 noVNC 资源和桌面 WebSocket 需要管理会话。"), auth="public")

# A credit balance is not evidence of a subscription entitlement.
_ENTITLEMENT_NOTES = _text(
    " user_paygate_tier may be null when the provider has not supplied verified entitlement metadata; null means unknown, not a verified Free subscription. Credit balance alone never establishes a tier. Same-account refreshes preserve previously verified entitlement. Replacing account identity or unverified Cookie credentials clears the previous entitlement until the provider supplies new verified metadata. Ordinary metadata-only edits preserve the account's inactive state.",
    " user_paygate_tier có thể là null khi nhà cung cấp chưa trả quyền gói đã xác minh; null nghĩa là chưa rõ, không phải đã xác nhận gói Free. Số dư credit không quyết định hạng tài khoản. Làm mới đúng tài khoản giữ quyền gói đã xác minh. Thay danh tính hoặc Cookie chưa xác minh sẽ xóa quyền cũ cho tới khi có dữ liệu quyền mới từ nhà cung cấp. Chỉ sửa thông tin phụ không tự bật tài khoản đang tắt.",
    " 提供方未返回已验证套餐权限时，user_paygate_tier 可以为 null；null 表示未知，而不是已确认的 Free 套餐。积分余额不能决定套餐。相同账号刷新保留已验证权限；更换账号身份或未经身份确认的 Cookie 时清除旧权限，等待提供方返回新的已验证元数据。仅修改普通设置不会启用已停用账号。",
)
for _key in (
    "GET /api/tokens", "POST /api/tokens", "PUT /api/tokens/{token_id}",
    "POST /api/tokens/{token_id}/refresh-credits", "POST /api/plugin/update-token",
):
    for _language in ("en", "vi", "zh-CN"):
        ENDPOINT_NOTES[_key]["details"][_language] += _ENTITLEMENT_NOTES[_language]


_add("GET /static/{asset_name}",
     ("Load Instrument interface assets", "Tải tài nguyên giao diện Instrument", "加载 Instrument 界面资源"),
     ("Serves only an allowlist of shipped Instrument CSS/JavaScript assets with no-cache headers. Unknown names return404. It does not expose static HTML pages or account/configuration files.",
      "Chỉ phục vụ danh sách CSS/JavaScript Instrument được phép với header không cache. Tên không hợp lệ trả404. Không mở truy cập HTML tĩnh hay tệp tài khoản/cấu hình.",
      "仅提供允许列表中的 Instrument CSS/JavaScript，使用不缓存标头。未知名称返回404，不公开静态 HTML 或账号/配置文件。"), auth="public")
_add("GET /console", ("Open the separate admin console", "Mở console quản trị mới", "打开新版管理控制台"),
     ("HTML console (new frontend, currently the generation Studio) guarded by a valid admin_session cookie; without one it redirects to /login with HTTP 302. The classic /manage and /test pages remain available. Missing console HTML returns HTTP 404 after the session check.",
      "Console HTML (frontend mới, hiện có Studio tạo nội dung) được bảo vệ bằng cookie admin_session hợp lệ; thiếu cookie sẽ chuyển /login HTTP 302. Trang cũ /manage và /test vẫn dùng được. Thiếu HTML trả HTTP 404 sau kiểm tra phiên.",
      "新版 HTML 控制台（目前包含生成工作室），要求有效 admin_session Cookie，否则以 HTTP 302 跳转 /login。旧版 /manage 与 /test 页面仍可使用。通过会话检查后若缺少 HTML 则返回 HTTP 404。"), auth=None)
_add("GET /static/console/{asset_name}",
     ("Load console interface assets", "Tải tài nguyên giao diện console", "加载控制台界面资源"),
     ("Serves only an allowlist of the console's own CSS, JavaScript and interface text with no-cache headers. Unknown names return404. It does not expose the console HTML, other static pages or account/configuration files.",
      "Chỉ phục vụ danh sách CSS, JavaScript và văn bản giao diện của console được phép, với header không cache. Tên không hợp lệ trả404. Không mở truy cập HTML console, trang tĩnh khác hay tệp tài khoản/cấu hình.",
      "仅提供允许列表中的控制台 CSS、JavaScript 与界面文本，使用不缓存标头。未知名称返回404，不公开控制台 HTML、其他静态页面或账号/配置文件。"), auth="public")
_add("GET /static/fonts/{font_name}",
     ("Load self-hosted interface fonts", "Tải font giao diện từ máy chủ", "加载本地界面字体"),
     ("Serves the two bundled Be Vietnam Pro font files as font/ttf. Unknown font names return404. No account credentials are needed.",
      "Phục vụ hai tệp font Be Vietnam Pro đi kèm dưới dạng font/ttf. Tên font không hợp lệ trả404. Không cần thông tin tài khoản.",
      "以 font/ttf 提供随附的两个 Be Vietnam Pro 字体文件。未知字体名称返回404，无需账号凭据。"), auth="public")
