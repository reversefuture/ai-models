# 初始化
```sh
npm create cloudflare@latest -- r2-worker
# 选择 "Hello World" worker
# 选择使用 TypeScript (推荐，有类型提示)
```

# 配置AUTH_TOKEN
在 Cloudflare Workers 的开发流程中，`your-secret-token`（你的密钥）并不是由 Cloudflare 自动生成的，而是**由你自己定义**的一串随机字符串，就像是你给自己的 API 设置的一个“进门密码”。

为了安全起见，你**不应该**直接把这个密码写在 `index.ts` 代码里。你应该通过 **Secrets（机密变量）** 功能来管理它。

以下是获取和配置它的标准流程：

---

### 第一步：生成一个强密码

你可以使用任何方式生成一个长且随机的字符串。在 Linux/Mac 终端或 Git Bash 中，可以运行：

```bash
openssl rand -base64 32

```

或者随便找个随机密码生成器，得到类似 `jh723h8dsh...` 这样的字符串。

---

### 第二步：将密钥保存到 Cloudflare

你有两种方式将这个密钥告诉 Cloudflare，而不需要让它出现在代码库（如 GitHub）中。

#### 方法 A：使用命令行（推荐）

在你的项目根目录下运行：

```bash
npx wrangler secret put AUTH_TOKEN

```

* 系统会提示你输入值，直接粘贴你刚才生成的字符串并回车。
* 这样，Cloudflare 就会在云端安全地存储这个变量。

#### 方法 B：使用网页控制台

1. 登录 Cloudflare 仪表板。
2. 进入 **Workers & Pages** -> 找到你的项目。
3. 点击 **Settings (设置)** -> **Variables (变量)**。
4. 在 **Environment Variables (环境变量)** 部分，点击 **Add variable**。
5. **Variable name** 填 `AUTH_TOKEN`。
6. **Value** 填你的密钥。
7. 点击 **Encrypt (加密)**，然后保存。

---

### 第三步：在代码中引用

一旦你完成了上面的步骤，Worker 在运行时会自动把这个值注入到 `env` 对象中。

修改你的代码如下：

```typescript
export default {
  async fetch(request: Request, env: any): Promise<Response> {
    const authHeader = request.headers.get('Authorization');

    // 注意：这里使用 env.AUTH_TOKEN，它对应你刚才设置的变量名
    if (authHeader !== `Bearer ${env.AUTH_TOKEN}`) {
      return new Response('Unauthorized', { status: 401 });
    }

    // ... 后续 R2 操作代码
  }
}

```

---

### 第四步：本地开发调试

在本地运行 `npx wrangler dev` 时，Worker 无法读取云端的 Secrets。你需要创建一个名为 `.dev.vars` 的文件：

1. 在项目根目录新建文件 `.dev.vars`。
2. 写入：`AUTH_TOKEN=你生成的随机字符串`。
3. `.dev.vars` 会被 `.gitignore` 自动忽略（如果没有，请手动添加），确保它不会被提交。

---

### 总结

* **它是谁：** 你自定的 API 访问密码。
* **怎么传：** 通过 `wrangler secret put` 传给云端。
* **怎么用：** 代码里通过 `env.变量名` 访问。

**这样配置后，安全性大大提升：即便别人看到了你的开源代码，他们也不知道你的密钥是什么。**

# 发布 Worker 并进行线上 R2 测试

发布 Worker 并进行线上 R2 测试分为 **部署**、**环境配置** 和 **接口调用** 三个步骤。

### 1. 发布 Worker 到 Cloudflare

在你的项目根目录下，使用 `wrangler` 将代码推送到云端：

```bash
npx wrangler deploy

```

发布成功后，控制台会返回一个类似 `https://r2-worker.<你的用户名>.workers.dev` 的 URL。

---

### 2. 配置线上环境变量

部署完成后，你的线上 Worker 还没法工作，因为它找不到 `AUTH_TOKEN` 和真实的 `MY_BUCKET`。

#### A. 设置密钥 (Secret)

在终端运行命令，将你之前生成的 Token 同步到云端：

```bash
npx wrangler secret put AUTH_TOKEN

```

按照提示输入你的 Token 字符串。

#### B. 确认 R2 桶绑定

确保你的 `wrangler.jsonc` (或 `wrangler.toml`) 里的 `bucket_name` 是你在 Cloudflare 控制台里真实存在的桶名：

```jsonc
"r2_buckets": [
  {
    "binding": "MY_BUCKET",
    "bucket_name": "real-bucket-name-in-dashboard" 
  }
]

```

如果修改了文件名，需要重新执行 `npx wrangler deploy`。

---

### 3. 在线测试 R2 操作

由于我们设置了 `Authorization` 校验，直接用浏览器访问会报 `401 Unauthorized`。推荐使用 **Postman**、**Insomnia** 或 **cURL** 进行测试。

#### A. 测试上传 (PUT)

将本地文件 `test.jpg` 上传到 R2：

```bash
测试
上传： curl -X PUT -H "Authorization: Bearer your-secret-token" --data-binary "@test.jpg" https://your-worker.workers.dev/test.jpg

下载： curl -H "Authorization: Bearer your-secret-token" https://your-worker.workers.dev/test.jpg

列表： curl -H "Authorization: Bearer your-secret-token" https://your-worker.workers.dev/

```

#### B. 测试列表 (LIST)

查看桶内所有文件：

```bash
curl -X GET https://your-worker.workers.dev/ \
     -H "Authorization: Bearer 你的TOKEN"

```

#### C. 测试下载 (GET)

直接获取刚才上传的文件：

```bash
curl -X GET https://your-worker.workers.dev/test.jpg \
     -H "Authorization: Bearer 你的TOKEN" \
     --output downloaded.jpg

```

---

### 4. 在 Cloudflare 控制台观察结果

1. 登录 [Cloudflare Dashboard](https://dash.cloudflare.com/)。
2. 点击左侧 **R2** -> 选择你的 **存储桶**。
3. 在 **对象 (Objects)** 列表下，你应该能看到刚才通过 Worker 上传的 `test.jpg`。
4. 点击左侧 **Workers & Pages** -> 你的 Worker 名字 -> **观察 (Observability)**。
5. 点击 **实时日志 (Live Logs)**，然后再次发起 cURL 请求，你可以实时看到 Worker 的执行情况和任何 `console.log` 输出。

---

### 常见问题排查

* **401 Unauthorized：** 检查 `Bearer` 后面是否有空格，以及 Secret 是否在 Cloudflare 控制台配置正确。
* **500 Internal Server Error：** 通常是代码逻辑错误。去 **Live Logs** 查看报错堆栈，常见原因是 `env.MY_BUCKET` 没绑定成功。
* **跨域问题 (CORS)：** 如果你打算从前端网页（如 Vue/React）调用这个 Worker，你需要在代码的 `Response` 中添加跨域头（如 `Access-Control-Allow-Origin`）。

**如果你需要从前端网页直接上传文件，我们需要给这个 Worker 添加 CORS 预检请求（OPTIONS）的处理逻辑，需要我帮你加上吗？**

# 使用API Token生成临时Presigned URLs
1. 创建 API Token（用于生成 Presigned URLs）

在仪表板中，转到 R2 > Overview > Manage R2 API Tokens。
点击 Create API token。
选择权限：至少选择 Object Read & Write（或根据需要更细粒度，如只读）。
应用到特定桶或所有桶。
创建后，记录 Access Key ID 和 Secret Access Key。这些是生成 Presigned URLs 的凭证（类似于 AWS 的 Access Key）。

注意：这些凭证是永久的，不要直接暴露。它们仅用于服务器端生成 Presigned URLs。

2. 代码：
```py
import boto3
from botocore.config import Config

s3 = boto3.client('s3',
    endpoint_url='https://<account-id>.r2.cloudflarestorage.com',
    aws_access_key_id='<access-key-id>',
    aws_secret_access_key='<secret-access-key>',
    config=Config(signature_version='s3v4')
)

presigned_url = s3.generate_presigned_url('get_object',
    Params={'Bucket': 'my-bucket', 'Key': 'image.png'},
    ExpiresIn=3600
)
```

# 自定义域名直接访问 R2 VS Worker 路由
### 1. **通过自定义域名直接访问**
   - **访问方式**：使用 `https://your-custom-domain.com/<object-key>`（例如 `https://images.example.com/photo.jpg`）。
   - **前提**：bucket 必须设置为公共（Public Bucket），否则私有 bucket 无法直接访问（会返回 403）。在 R2 仪表板中，进入 bucket 设置，启用 Public Access 并连接自定义域名。
   - **优点**：
     - **简单高效**：无需额外代码，直接用 URL 访问。Cloudflare 会自动处理 CDN 缓存（Cache），加速全球访问。首次请求击中 R2，后续相同区域的请求从边缘缓存获取，不再消耗 R2 的 Class B 操作（GetObject），节省成本（R2 的 GetObject 操作有免费额度 1000 万/月，但超额收费 $0.36/百万）。
     - **高性能**：利用 Cloudflare 的全球网络和 Smart Tiered Cache，延迟低，支持大流量。适合公开图片（如网站静态资源）。
     - **额外功能**：可以集成 WAF（Web Application Firewall）、Bot Management、访问控制（如 Zero Trust），无需 Worker。
     - **SEO 和品牌友好**：自定义域名更专业，不暴露 R2 的默认端点（如 r2.cloudflarestorage.com）。
   - **缺点**：
     - **无动态逻辑**：无法添加自定义验证（如检查 token）。如果 bucket 是私有的，直接访问无效；预签名 URL（Presigned URL）只能用 R2 默认端点，不能无缝集成自定义域名。
     - **安全性**：公共 bucket 意味着任何人知道 URL 都能访问，除非用 WAF 规则限制。
   - **适用场景**：图片是公开的，无需认证。只是简单服务静态图片。

### 2. **通过 Worker 访问（绑定 R2）**
   - **访问方式**：将自定义域名绑定到 Worker 的路由（Route），如 `*.example.com/*` 指向 Worker。然后在 Worker 代码中，从 R2 获取图片并返回。示例 URL：`https://your-custom-domain.com/photo.jpg?token=xxx`（Worker 处理 token 验证）。
   - **前提**：在 Worker 中绑定 R2 bucket（使用 `env.BUCKET.get(key)` 等 API）。自定义域名可以直接指向 Worker。
   - **优点**：
     - **灵活控制**：Worker 可以添加逻辑，如验证 token（类似 SAS）、图片处理（resize、watermark）、日志记录、速率限制等。适合私有 bucket，需要访问验证的场景。
     - **安全**：不暴露 R2 直接访问；Worker 充当代理，隐藏 bucket 细节。结合自定义域名，用户只看到品牌域名。
     - **缓存集成**：Worker 可以手动设置响应头（如 `Cache-Control`），利用 Cloudflare 缓存减少 R2 访问。
     - **扩展性**：如果未来需要更多功能（如 A/B 测试、动态路由），Worker 更容易扩展。
   - **缺点**：
     - **稍高复杂性**：需要编写 Worker 代码（JavaScript 或 Rust）
     - **潜在成本**：Worker 调用有免费额度（10 万/天），但高流量可能收费。每次请求都执行 Worker，略增加延迟（不过 Cloudflare 边缘执行，很低）。
     - **不适合纯静态**：如果无需验证，直接用域名更高效。
   - **适用场景**：需要访问验证、动态处理图片，或私有 bucket。

### 推荐
- **如果图片无需验证（公共访问）**：优先用**自定义域名直接访问**。它更简单、成本低、性能高，利用缓存处理大流量图片服务。
- **如果需要验证（如带 token）**：用**Worker + 自定义域名**。Worker 处理逻辑，确保安全，同时保持品牌域名。避免直接用 R2 端点，因为预签名 URL 不兼容自定义域名。
- **混合使用**：对于公共图片用域名，对于私有用 Worker 路由（例如 `/private/*` 指向 Worker）。


# 将自定义域名绑定到 Cloudflare Worker 的路由（Route）

Cloudflare Workers 支持两种主要方式将自定义域名与 Worker 关联：**Routes**（路由模式）和 **Custom Domains**（自定义域名）。Routes 允许你指定路径模式（如 `api.example.com/*`），而 Custom Domains 则直接将整个域名或子域名指向 Worker（如 `shop.example.com`），无需额外路径匹配。Routes 更灵活，适合部分路径的 Worker，而 Custom Domains 适合 Worker 作为完整 origin 的场景。

如果你指的是 Routes（路由），以下是详细步骤。前提：你的域名已在 Cloudflare 中作为 Zone 管理（即通过 Cloudflare DNS），且 Worker 已创建。

#### 步骤 1: 设置 DNS 记录
- 登录 Cloudflare 仪表板（Dashboard）。
- 转到你的域名（Zone） > **DNS** 标签。
- 添加记录：
  - 对于子域名（如 `api.example.com`）：添加 CNAME 记录，Name 为 `api`，Target 为任意值（如 `example.com`），启用 Proxy（橙色云图标）。这会让流量通过 Cloudflare。
  - 对于根域名（如 `example.com`）：添加 A 记录，Name 为 `@`，IPv4 为任意 IP（如 192.0.2.1），启用 Proxy。Routes 不直接支持根域名无路径，但可以匹配 `*example.com/*`。
- 等待 DNS 传播（通常几分钟）。

#### 步骤 2: 添加 Worker Route
- 在仪表板中，转到你的域名（Zone） > **Workers Routes**（或直接搜索 Workers）。
- 点击 **Add Route**（添加路由）。
- 在 **Route** 字段输入匹配模式，例如：
  - `api.example.com/*`（匹配子域名所有路径）。
  - `example.com/api/*`（匹配根域名下的特定路径）。
- 在 **Worker** 下拉菜单中选择你的 Worker 服务。
- 点击 **Save**（保存）。

现在，访问该路由（如 https://api.example.com/）会触发 Worker。注意：如果 Worker 是私有 R2 的代理，确保 Worker 代码处理请求（如之前示例）。

#### 如果你想用 Custom Domains（替代 Routes）
- 转到你的 Worker 项目 > **Settings** > **Domains & Routes** > **Add** > **Custom Domain**。
- 输入域名（如 `shop.example.com`）。
- Cloudflare 会自动创建 DNS 记录和证书。
- 点击 **Add Custom Domain**。

#### 注意事项
- **证书**：Cloudflare 自动处理 SSL/TLS，无需手动配置。
- **冲突**：确保路由不与其他 Worker 或 Pages 重叠。Custom Domains 会覆盖整个域名，避免与主站冲突。
- **测试**：使用 `wrangler` CLI 部署 Worker 时，可以在 `wrangler.toml` 中定义 routes，如 `route = { pattern = "api.example.com/*", zone_name = "example.com" }`。
- **免费额度**：Routes 和 Custom Domains 都在免费计划中可用，但高流量可能需付费计划。
- 如果遇到错误（如 1016 Origin DNS error），检查 DNS 是否 Proxied。

如果你的 Worker 是用于 R2 图片（如之前讨论），Routes 适合动态路径，而 Custom Domains 适合静态服务。提供更多细节（如错误信息），我可以进一步帮助。