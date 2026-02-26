# 静态资源目录

此目录下的文件会在构建时复制到输出目录的根目录，可以直接通过根路径访问。

## 文件结构

```
public/
├── images/              # 图片资源
│   └── wx-personal-pay.jpg  # 微信个人收款码
├── favicon.ico          # 网站图标（可选）
└── robots.txt           # 搜索引擎爬虫规则（可选）
```

## 访问方式

在代码中可以直接使用根路径引用：

```tsx
// ❌ 错误方式
<img src="/public/images/wx-personal-pay.jpg" />

// ✅ 正确方式
<img src="/images/wx-personal-pay.jpg" />
```

## 环境变量配置

在后端 `.env` 中配置收款码URL时，可以使用：

```env
# 开发环境（使用前端开发服务器）
PAYMENT_QR_CODE_URL=http://localhost:3000/images/wx-personal-pay.jpg

# 生产环境（使用实际域名）
PAYMENT_QR_CODE_URL=https://your-domain.com/images/wx-personal-pay.jpg
```

## 注意事项

1. 此目录中的文件不会被 Vite 处理，直接按原样复制
2. 文件名建议使用小写字母、数字和连字符
3. 大文件建议使用 CDN，而不是放在此目录
4. 图片建议使用优化后的格式（WebP、压缩后的 JPG 等）
