/**
 * 定义环境变量接口，以便 TypeScript 提供自动补全
 * 运行 `npx wrangler types` 会根据 wrangler.jsonc 自动更新
 */
export interface Env {
  MY_BUCKET: R2Bucket;   // 对应 wrangler.jsonc 中的 binding
  AUTH_TOKEN: string;    // 对应 Secret 变量
}

export default {
  async fetch(request: Request, env: Env): Promise<Response> {
    const url = new URL(request.url);
    // 移除开头的 '/' 并进行 URL 解码（处理中文文件名）
    const key = decodeURIComponent(url.pathname.slice(1));

    // --- 自定义逻辑 1：授权校验 (Authorization) ---
	// 生成AUTH_TOKEn:openssl rand -base64 32 , 保存:npx wrangler secret put AUTH_TOKEN --name r2-worker，也可以在worker>settings>Variables and Secrets手动加
    // 获取单个资源（带文件后缀名）允许公开访问，无需 token
    const isPublicFile = request.method === 'GET' && key && key.includes('.');
    if (!isPublicFile) {
      const authHeader = request.headers.get('Authorization');
      if (!env.AUTH_TOKEN || authHeader !== `Bearer ${env.AUTH_TOKEN}`) {
        return new Response('Unauthorized: Invalid or missing token', { status: 401 });
      }
    }

    try {
      switch (request.method) {
        // 1. 下载对象 (GET) 或 列表 (LIST)
        case 'GET':
          if (!key) {
            // --- 2. 列表操作 (LIST) ---
            // 访问curl -H "Authorization: Bearer xiItml49kA5f/wHYQ9RJfDkrktEWirz2k2jgn4ioH9E=" http://localhost:8787
            const options: R2ListOptions = {
              limit: 500,
              prefix: url.searchParams.get('prefix') || undefined,
              cursor: url.searchParams.get('cursor') || undefined,
              delimiter: url.searchParams.get('delimiter') || undefined,
            };
            
            const listed = await env.MY_BUCKET.list(options);
            return Response.json(listed);
          }

          // 获取对象
          const object = await env.MY_BUCKET.get(key);
          if (object === null) {
            return new Response('Object Not Found', { status: 404 });
          }

          const headers = new Headers();
          // 将 R2 的元数据（如 Content-Type）写入响应头
          object.writeHttpMetadata(headers);
          headers.set('etag', object.httpEtag);
          
          // --- 自定义逻辑 2：浏览器缓存控制 ---
          // 允许浏览器缓存文件 100 小时
          headers.set('Cache-Control', 'public, max-age=360000'); 

          return new Response(object.body, { headers });

        // 3. 上传对象 (PUT)
        case 'PUT':
          // --- 自定义逻辑 3：数据校验 ---
          if (!key) return new Response('Filename required', { status: 400 });
          
          const contentType = request.headers.get('Content-Type');
          
          // 如果需要限制文件大小，可以检查 Content-Length
          const contentLength = request.headers.get('Content-Length');
          if (contentLength && parseInt(contentLength) > 100 * 1024 * 1024) { // 限制 100MB
            return new Response('File too large', { status: 413 });
          }

          await env.MY_BUCKET.put(key, request.body, {
            httpMetadata: { 
              contentType: contentType || 'application/octet-stream' 
            },
          });
          
          return new Response(`Put ${key} successfully!`, { status: 201 });

        // 4. 删除对象 (DELETE)
        case 'DELETE':
          if (!key) return new Response('Filename required', { status: 400 });
          
          // 检查文件是否存在
          const checkExists = await env.MY_BUCKET.head(key);
          if (!checkExists) return new Response('Object Not Found', { status: 404 });

          await env.MY_BUCKET.delete(key);
          return new Response(`Deleted ${key} successfully!`);

        default:
          return new Response('Method Not Allowed', { 
            status: 405, 
            headers: { 'Allow': 'GET, PUT, DELETE' } 
          });
      }
    } catch (e: any) {
      return new Response(`Error: ${e.message}`, { status: 500 });
    }
  },
};