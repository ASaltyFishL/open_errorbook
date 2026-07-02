"""
阿里云 OSS 对象存储客户端
用于将错题图片上传到 OSS，返回可公开访问的 URL
"""
import io
import os
import uuid
from datetime import datetime

try:
    import oss2
    OSS_AVAILABLE = True
except ImportError:
    OSS_AVAILABLE = False


class AliyunOSSClient:
    """阿里云 OSS 上传客户端"""

    def __init__(self, access_key_id: str, access_key_secret: str,
                 endpoint: str, bucket_name: str):
        self.enabled = False
        if not OSS_AVAILABLE:
            print("[OSS] oss2 未安装，图片将保存到本地")
            return
        if not bucket_name:
            print("[OSS] OSS_BUCKET_NAME 未配置，图片将保存到本地")
            return
        try:
            auth = oss2.Auth(access_key_id, access_key_secret)
            self.bucket = oss2.Bucket(auth, f"https://{endpoint}", bucket_name)
            self.bucket_name = bucket_name
            self.endpoint = endpoint
            self.enabled = True
        except Exception as e:
            print(f"[OSS] 初始化失败: {e}")

    def upload_bytes(self, data: bytes, original_filename: str = "image.jpg") -> str | None:
        """
        上传字节数据到 OSS
        :param data: 图片字节
        :param original_filename: 原始文件名（用于获取扩展名）
        :return: 签名访问 URL 或 None
        """
        if not self.enabled:
            return None
        try:
            ext = os.path.splitext(original_filename)[-1].lower() or ".jpg"
            date_prefix = datetime.now().strftime("%Y/%m/%d")
            object_key = f"mistakes/{date_prefix}/{uuid.uuid4().hex}{ext}"
            self.bucket.put_object(object_key, io.BytesIO(data))
            # 生成签名 URL，有效期1年（适用于私有 Bucket）
            url = self.bucket.sign_url('GET', object_key, 365 * 24 * 3600, slash_safe=True)
            return url
        except Exception as e:
            print(f"[OSS] 上传失败: {e}")
            return None

    def get_signed_url(self, object_key: str, expires: int = 365 * 24 * 3600) -> str | None:
        """
        根据 object_key 生成签名访问 URL（用于已存储的旧图片）
        """
        if not self.enabled:
            return None
        try:
            return self.bucket.sign_url('GET', object_key, expires, slash_safe=True)
        except Exception as e:
            print(f"[OSS] 生成签名URL失败: {e}")
            return None

    def resign_url(self, plain_url: str, expires: int = 365 * 24 * 3600) -> str | None:
        """
        将已存储的 plain OSS URL 转换为签名 URL
        """
        if not self.enabled:
            return None
        prefix = f"https://{self.bucket_name}.{self.endpoint}/"
        if not plain_url.startswith(prefix):
            return plain_url
        object_key = plain_url[len(prefix):]
        return self.get_signed_url(object_key, expires)

    def upload_file(self, file_path: str) -> str | None:
        """
        上传本地文件到 OSS
        :return: 公开访问 URL 或 None
        """
        if not self.enabled:
            return None
        try:
            with open(file_path, "rb") as f:
                data = f.read()
            return self.upload_bytes(data, os.path.basename(file_path))
        except Exception as e:
            print(f"[OSS] 上传文件失败: {e}")
            return None
