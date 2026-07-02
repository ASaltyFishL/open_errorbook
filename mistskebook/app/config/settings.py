import os
from dataclasses import dataclass

# 手动加载.env文件
def _load_env():
    env_file = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), '.env')
    if os.path.exists(env_file):
        with open(env_file, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#'):
                    if '=' not in line:
                        continue
                    key, value = line.split('=', 1)
                    key = key.strip()
                    value = value.strip()
                    # 移除引号
                    if (value.startswith('"') and value.endswith('"')) or (value.startswith("'") and value.endswith("'")):
                        value = value[1:-1]
                    os.environ.setdefault(key, value)

# 加载.env文件
_load_env()

def _get_env(name: str, default: str = "") -> str:
    value = os.getenv(name)
    if value is None:
        return default
    return value


@dataclass
class AppSettings:
    upload_folder: str
    max_content_length: int
    template_folder: str
    static_folder: str

    baidu_api_key: str
    baidu_secret_key: str
    baidu_token_url: str
    baidu_ocr_url: str

    aliyun_access_key_id: str
    aliyun_access_key_secret: str
    aliyun_endpoint: str

    oss_access_key_id: str
    oss_access_key_secret: str
    oss_endpoint: str
    oss_bucket_name: str

    doubao_base_url: str
    doubao_api_key: str
    doubao_model: str

    db_host: str
    db_port: int
    db_user: str
    db_password: str
    db_name: str
    db_url: str

    aistudio_access_token: str
    aistudio_ocr_url: str

    jwt_secret: str
    jwt_expiration: int

    @classmethod
    def from_env(cls) -> "AppSettings":
        return cls(
            upload_folder=_get_env("UPLOAD_FOLDER", "uploads"),
            max_content_length=int(_get_env("MAX_CONTENT_LENGTH", str(16 * 1024 * 1024))),
            template_folder=_get_env("TEMPLATE_FOLDER", "templates"),
            static_folder=_get_env("STATIC_FOLDER", "static"),
            baidu_api_key=_get_env("BAIDU_API_KEY", "YOUR_BAIDU_API_KEY"),
            baidu_secret_key=_get_env("BAIDU_SECRET_KEY", "YOUR_BAIDU_SECRET_KEY"),
            baidu_token_url=_get_env(
                "BAIDU_TOKEN_URL",
                "https://aip.baidubce.com/oauth/2.0/token",
            ),
            baidu_ocr_url=_get_env(
                "BAIDU_OCR_URL",
                "https://aip.baidubce.com/rest/2.0/ocr/v1/general_basic",
            ),
            aliyun_access_key_id=_get_env("ALIYUN_ACCESS_KEY_ID", "YOUR_ALIYUN_ACCESS_KEY_ID"),
            aliyun_access_key_secret=_get_env(
                "ALIYUN_ACCESS_KEY_SECRET",
                "YOUR_ALIYUN_ACCESS_KEY_SECRET",
            ),
            aliyun_endpoint=_get_env("ALIYUN_ENDPOINT", "ocr.cn-hangzhou.aliyuncs.com"),
            oss_access_key_id=_get_env("OSS_ACCESS_KEY_ID", _get_env("ALIYUN_ACCESS_KEY_ID", "")),
            oss_access_key_secret=_get_env("OSS_ACCESS_KEY_SECRET", _get_env("ALIYUN_ACCESS_KEY_SECRET", "")),
            oss_endpoint=_get_env("OSS_ENDPOINT", "oss-cn-shenzhen.aliyuncs.com"),
            oss_bucket_name=_get_env("OSS_BUCKET_NAME", ""),
            doubao_base_url=_get_env(
                "DOUBAO_BASE_URL",
                "https://ark.cn-beijing.volces.com/api/v3",
            ),
            doubao_api_key=_get_env("DOUBAO_API_KEY", "YOUR_DOUBAO_API_KEY"),
            doubao_model=_get_env("DOUBAO_MODEL", "doubao-seed-1-6-lite-251015"),
            
            db_host=_get_env("DB_HOST", "localhost"),
            db_port=int(_get_env("DB_PORT", "3306")),
            db_user=_get_env("DB_USER", "root"),
            db_password=_get_env("DB_PASSWORD", "password"),
            db_name=_get_env("DB_NAME", "mistake_book"),
            db_url=_get_env("DATABASE_URL", "mysql://root:password@localhost:3306/mistake_book"),
            
            aistudio_access_token=_get_env("AISTUDIO_ACCESS_TOKEN", ""),
            aistudio_ocr_url=_get_env("AISTUDIO_OCR_URL", ""),

            jwt_secret=_get_env("JWT_SECRET", "your-secret-key"),
            jwt_expiration=int(_get_env("JWT_EXPIRATION", "86400")),
        )
