"""S3 兼容存储服务

支持任何 S3 兼容的对象存储服务：
- Cloudflare R2
- AWS S3
- MinIO
- DigitalOcean Spaces
- 其他 S3 兼容服务
"""

import os
from typing import Optional
from datetime import datetime
from urllib.parse import urljoin

import boto3
from botocore.client import Config
from botocore.exceptions import ClientError

from app.core.config import settings
from app.core.logging import logger


class S3StorageService:
    """S3 兼容存储服务"""

    def __init__(
        self,
        bucket_name: str | None = None,
        endpoint_url: str | None = None,
        access_key_id: str | None = None,
        secret_access_key: str | None = None,
        public_url: str | None = None,
        region: str = 'auto',
    ):
        """
        初始化 S3 存储服务

        Args:
            bucket_name: S3 bucket 名称
            endpoint_url: S3 兼容端点 URL
            access_key_id: AWS Access Key ID
            secret_access_key: AWS Secret Access Key
            public_url: 公开访问的基础 URL
            region: AWS 区域 (默认: auto)
        """
        self.bucket_name = bucket_name or settings.S3_BUCKET_NAME
        self.endpoint_url = endpoint_url or settings.S3_ENDPOINT_URL
        self.access_key_id = access_key_id or settings.S3_ACCESS_KEY_ID
        self.secret_access_key = secret_access_key or settings.S3_SECRET_ACCESS_KEY
        self.public_url = public_url or settings.S3_PUBLIC_URL
        self.region = region

        # 初始化 S3 客户端
        self._client = None

    @property
    def client(self):
        """延迟初始化 S3 客户端"""
        if self._client is None:
            config = Config(
                region_name=self.region,
                signature_version='s3v4',
            )

            self._client = boto3.client(
                's3',
                endpoint_url=self.endpoint_url,
                aws_access_key_id=self.access_key_id,
                aws_secret_access_key=self.secret_access_key,
                config=config,
            )

            logger.info(f"S3 存储服务初始化成功: {self.endpoint_url}")
        return self._client

    def generate_key(
        self,
        prefix: str,
        filename: str,
        user_id: int,
        date_path: bool = True
    ) -> str:
        """
        生成存储 key

        Args:
            prefix: 文件前缀 (如: models, clothing, results)
            filename: 文件名
            user_id: 用户 ID
            date_path: 是否包含日期路径

        Returns:
            存储的 key 路径
        """
        parts = [prefix, str(user_id)]

        if date_path:
            date_str = datetime.now().strftime('%Y/%m/%d')
            parts.append(date_str)

        parts.append(filename)
        return '/'.join(parts)

    async def upload_file(
        self,
        file_data: bytes,
        key: str,
        content_type: str = 'application/octet-stream',
        metadata: dict | None = None,
        acl: str = 'public-read',
    ) -> str:
        """
        上传文件到 S3 兼容存储

        Args:
            file_data: 文件二进制数据
            key: 存储的 key
            content_type: Content-Type
            metadata: 自定义元数据
            acl: ACL 权限 (public-read, private)

        Returns:
            文件的公开访问 URL
        """
        try:
            put_params = {
                'Bucket': self.bucket_name,
                'Key': key,
                'Body': file_data,
                'ContentType': content_type,
                'ACL': acl,
            }

            if metadata:
                put_params['Metadata'] = metadata

            self.client.put_object(**put_params)
            logger.info(f"S3 上传成功: {key}")

            # 返回公开访问 URL
            return self.get_public_url(key)

        except ClientError as e:
            logger.error(f"S3 上传失败: {e}")
            raise

    async def upload_image(
        self,
        image_data: bytes,
        content_type: str,
        user_id: int,
        image_category: str = 'uploads',
        task_id: Optional[int] = None,
    ) -> str:
        """
        上传图片

        Args:
            image_data: 图片二进制数据
            content_type: Content-Type (image/jpeg, image/png, image/webp)
            user_id: 用户 ID
            image_category: 图片分类 (model, clothing, result)
            task_id: 任务 ID（用于结果图片）

        Returns:
            图片的公开访问 URL
        """
        # 确定文件扩展名
        ext_map = {
            'image/jpeg': 'jpg',
            'image/jpg': 'jpg',
            'image/png': 'png',
            'image/webp': 'webp',
        }
        ext = ext_map.get(content_type.lower(), 'jpg')

        # 生成唯一文件名
        import uuid
        filename = f"{uuid.uuid4()}.{ext}"

        # 生成存储 key
        if image_category == 'model':
            key = self.generate_key('models', filename, user_id)
        elif image_category == 'clothing':
            key = self.generate_key('clothing', filename, user_id)
        elif image_category == 'result' and task_id:
            key = self.generate_key(f'results/{task_id}', filename, user_id)
        else:
            key = self.generate_key('uploads', filename, user_id)

        return await self.upload_file(
            file_data=image_data,
            key=key,
            content_type=content_type,
            metadata={
                'user_id': str(user_id),
                'content_type': content_type,
                'upload_time': datetime.now().isoformat(),
            }
        )

    async def delete_file(self, key: str) -> bool:
        """
        删除文件

        Args:
            key: 文件的 key

        Returns:
            是否删除成功
        """
        try:
            self.client.delete_object(
                Bucket=self.bucket_name,
                Key=key,
            )
            logger.info(f"S3 删除成功: {key}")
            return True
        except ClientError as e:
            logger.error(f"S3 删除失败: {e}")
            return False

    async def delete_files(self, keys: list[str]) -> dict[str, bool]:
        """
        批量删除文件

        Args:
            keys: 文件的 key 列表

        Returns:
            删除结果字典 {key: success}
        """
        results = {}

        # S3 批量删除每次最多 1000 个对象
        for i in range(0, len(keys), 1000):
            batch = keys[i:i + 1000]

            try:
                # 构造删除对象列表
                delete_objects = [{'Key': key} for key in batch]

                response = self.client.delete_objects(
                    Bucket=self.bucket_name,
                    Delete={'Objects': delete_objects}
                )

                # 处理删除结果
                for deleted in response.get('Deleted', []):
                    results[deleted['Key']] = True

                # 处理错误
                for error in response.get('Errors', []):
                    results[error['Key']] = False
                    logger.error(f"S3 批量删除失败: {error['Key']} - {error['Message']}")

            except ClientError as e:
                logger.error(f"S3 批量删除失败: {e}")
                for key in batch:
                    results[key] = False

        return results

    async def get_file_url(
        self,
        key: str,
        expires_in: int = 3600
    ) -> str:
        """
        生成预签名 URL (用于私有文件)

        Args:
            key: 文件的 key
            expires_in: 过期时间（秒），默认 1 小时

        Returns:
            预签名 URL
        """
        try:
            url = self.client.generate_presigned_url(
                'get_object',
                Params={'Bucket': self.bucket_name, 'Key': key},
                ExpiresIn=expires_in,
            )
            return url
        except ClientError as e:
            logger.error(f"生成预签名 URL 失败: {e}")
            raise

    def get_public_url(self, key: str) -> str:
        """
        获取文件的公开访问 URL

        Args:
            key: 文件的 key

        Returns:
            公开 URL
        """
        if self.public_url:
            return urljoin(self.public_url, key)

        # 如果没有配置公开 URL，返回端点 URL
        return f"{self.endpoint_url}/{self.bucket_name}/{key}"

    async def file_exists(self, key: str) -> bool:
        """
        检查文件是否存在

        Args:
            key: 文件的 key

        Returns:
            文件是否存在
        """
        try:
            self.client.head_object(
                Bucket=self.bucket_name,
                Key=key,
            )
            return True
        except ClientError:
            return False

    async def get_file_info(self, key: str) -> dict | None:
        """
        获取文件信息

        Args:
            key: 文件的 key

        Returns:
            文件信息字典或 None
        """
        try:
            response = self.client.head_object(
                Bucket=self.bucket_name,
                Key=key,
            )

            return {
                'key': key,
                'size': response.get('ContentLength', 0),
                'content_type': response.get('ContentType', ''),
                'last_modified': response.get('LastModified'),
                'metadata': response.get('Metadata', {}),
                'etag': response.get('ETag', '').strip('"'),
            }
        except ClientError as e:
            logger.error(f"获取文件信息失败: {e}")
            return None

    async def list_files(
        self,
        prefix: str,
        max_keys: int = 1000,
        continuation_token: str | None = None
    ) -> dict:
        """
        列出指定前缀的文件

        Args:
            prefix: 文件前缀
            max_keys: 最大返回数量
            continuation_token: 分页 continuation token

        Returns:
            包含文件列表和 next continuation token 的字典
        """
        try:
            list_params = {
                'Bucket': self.bucket_name,
                'Prefix': prefix,
                'MaxKeys': max_keys,
            }

            if continuation_token:
                list_params['ContinuationToken'] = continuation_token

            response = self.client.list_objects_v2(**list_params)

            files = []
            for obj in response.get('Contents', []):
                files.append({
                    'key': obj['Key'],
                    'size': obj['Size'],
                    'last_modified': obj['LastModified'],
                    'etag': obj['ETag'],
                    'url': self.get_public_url(obj['Key']),
                })

            return {
                'files': files,
                'is_truncated': response.get('IsTruncated', False),
                'next_continuation_token': response.get('NextContinuationToken'),
            }

        except ClientError as e:
            logger.error(f"列出文件失败: {e}")
            return {'files': [], 'is_truncated': False}

    async def copy_file(
        self,
        source_key: str,
        dest_key: str
    ) -> bool:
        """
        复制文件

        Args:
            source_key: 源文件的 key
            dest_key: 目标文件的 key

        Returns:
            是否复制成功
        """
        try:
            self.client.copy_object(
                CopySource={'Bucket': self.bucket_name, 'Key': source_key},
                Bucket=self.bucket_name,
                Key=dest_key,
            )
            logger.info(f"S3 复制成功: {source_key} -> {dest_key}")
            return True
        except ClientError as e:
            logger.error(f"S3 复制失败: {e}")
            return False

    async def download_file(
        self,
        key: str,
    ) -> bytes | None:
        """
        下载文件

        Args:
            key: 文件的 key

        Returns:
            文件的二进制数据
        """
        try:
            response = self.client.get_object(
                Bucket=self.bucket_name,
                Key=key,
            )
            return response['Body'].read()
        except ClientError as e:
            logger.error(f"S3 下载失败: {e}")
            return None

    async def get_presigned_post_url(
        self,
        key: str,
        expires_in: int = 3600,
        content_type: str = 'image/jpeg',
        max_file_size: int = 10 * 1024 * 1024,
    ) -> dict:
        """
        生成预签名 POST URL（用于前端直传）

        Args:
            key: 上传目标的 key
            expires_in: 过期时间（秒）
            content_type: 限制的内容类型
            max_file_size: 最大文件大小（字节）

        Returns:
            包含 URL 和必要字段的字典
        """
        try:
            response = self.client.generate_presigned_post(
                Bucket=self.bucket_name,
                Key=key,
                Fields={
                    'Content-Type': content_type,
                },
                Conditions=[
                    {'Content-Type': content_type},
                    ['content-length-range', 1, max_file_size],
                ],
                ExpiresIn=expires_in,
            )

            return {
                'url': response['url'],
                'fields': response['fields'],
                'key': key,
            }
        except ClientError as e:
            logger.error(f"生成预签名 POST URL 失败: {e}")
            raise

    async def create_multipart_upload(
        self,
        key: str,
        content_type: str = 'application/octet-stream',
        metadata: dict | None = None
    ) -> str:
        """
        初始化分片上传

        Args:
            key: 文件的 key
            content_type: Content-Type
            metadata: 自定义元数据

        Returns:
            Upload ID
        """
        try:
            response = self.client.create_multipart_upload(
                Bucket=self.bucket_name,
                Key=key,
                ContentType=content_type,
                Metadata=metadata or {},
            )
            return response['UploadId']
        except ClientError as e:
            logger.error(f"初始化分片上传失败: {e}")
            raise

    async def complete_multipart_upload(
        self,
        key: str,
        upload_id: str,
        parts: list[dict]
    ) -> bool:
        """
        完成分片上传

        Args:
            key: 文件的 key
            upload_id: Upload ID
            parts: 分片信息列表 [{'PartNumber': 1, 'ETag': '...'}, ...]

        Returns:
            是否完成成功
        """
        try:
            self.client.complete_multipart_upload(
                Bucket=self.bucket_name,
                Key=key,
                UploadId=upload_id,
                MultipartUpload={'Parts': parts}
            )
            return True
        except ClientError as e:
            logger.error(f"完成分片上传失败: {e}")
            raise

    async def abort_multipart_upload(
        self,
        key: str,
        upload_id: str
    ) -> bool:
        """
        取消分片上传

        Args:
            key: 文件的 key
            upload_id: Upload ID

        Returns:
            是否取消成功
        """
        try:
            self.client.abort_multipart_upload(
                Bucket=self.bucket_name,
                Key=key,
                UploadId=upload_id
            )
            return True
        except ClientError as e:
            logger.error(f"取消分片上传失败: {e}")
            return False

    async def list_recent_clothing_images(
        self,
        user_id: int,
        limit: int = 5
    ) -> list[dict]:
        """
        获取用户最近上传的衣服图片

        Args:
            user_id: 用户 ID
            limit: 返回数量限制

        Returns:
            图片信息列表，按最后修改时间降序排列
        """
        try:
            # 列出用户的所有衣服图片
            prefix = f'clothing/{user_id}/'
            result = await self.list_files(prefix, max_keys=1000)

            # 按最后修改时间排序，取最新的几张
            files = result['files']
            files.sort(key=lambda x: x['last_modified'], reverse=True)

            # 提取文件名
            recent_files = []
            for file_info in files[:limit]:
                # 从 key 中提取文件名
                key = file_info['key']
                filename = key.split('/')[-1] if '/' in key else key

                recent_files.append({
                    'key': key,
                    'url': file_info['url'],
                    'filename': filename,
                    'size': file_info['size'],
                    'last_modified': file_info['last_modified'],
                })

            return recent_files

        except ClientError as e:
            logger.error(f"获取用户最近图片失败: {e}")
            return []


# 全局存储服务实例（使用配置中的默认值）
storage_service = S3StorageService()
