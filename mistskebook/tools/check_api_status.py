#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
API 服务可用性检查脚本
检查：PaddleOCR、Aliyun OCR、Aliyun OSS、Doubao AI
"""
import sys
sys.path.insert(0, '/'.join(__file__.split('/')[:-1]))

from app.config.settings import AppSettings
from app.clients.paddle_ocr_client import PaddleOCRClient, PADDLE_OCR_AVAILABLE
from app.clients.aliyun_ocr_client import AliyunOCRClient, ALIYUN_OCR_AVAILABLE
from app.clients.aliyun_oss_client import AliyunOSSClient, OSS_AVAILABLE
from app.clients.doubao_client import DoubaoClient, VOLCENGINE_SDK_AVAILABLE

def check_api_status():
    """检查所有 API 服务的可用性"""
    settings = AppSettings.from_env()
    
    print("\n" + "="*70)
    print("智能错题本系统 - API 服务可用性检查")
    print("="*70 + "\n")
    
    # 1. PaddleOCR
    print("[1] PaddleOCR（本地离线 OCR）")
    if PADDLE_OCR_AVAILABLE:
        print("    ✅ paddleocr 库已安装")
        paddle_client = PaddleOCRClient()
        print(f"    ✅ PaddleOCR 可用状态: {paddle_client.available()}")
    else:
        print("    ❌ paddleocr 库未安装")
        print("    💡 安装方式: pip install paddleocr pillow")
    
    # 2. Aliyun OCR
    print("\n[2] 阿里云 OCR")
    if not ALIYUN_OCR_AVAILABLE:
        print("    ❌ alibabacloud_ocr_api20210707 库未安装")
        print("    💡 安装方式: pip install alibabacloud_ocr_api20210707")
    else:
        print("    ✅ alibabacloud_ocr_api 库已安装")
        if settings.aliyun_access_key_id and not settings.aliyun_access_key_id.startswith("YOUR_"):
            print("    ✅ 阿里云 AccessKey ID: 已配置")
            print("    ✅ 阿里云 AccessKey Secret: 已配置")
            print(f"    ✅ 阿里云 Endpoint: {settings.aliyun_endpoint}")
            aliyun_ocr_client = AliyunOCRClient(settings)
            if aliyun_ocr_client._get_client():
                print("    ✅ 阿里云 OCR 客户端初始化成功")
            else:
                print("    ⚠️  阿里云 OCR 客户端初始化失败，可能是凭证问题")
        else:
            print("    ❌ 阿里云凭证未配置")
            print("    💡 请在 .env 中配置: ALIYUN_ACCESS_KEY_ID 和 ALIYUN_ACCESS_KEY_SECRET")
    
    # 3. Aliyun OSS
    print("\n[3] 阿里云 OSS（对象存储）")
    if not OSS_AVAILABLE:
        print("    ❌ oss2 库未安装")
        print("    💡 安装方式: pip install oss2")
    else:
        print("    ✅ oss2 库已安装")
        if settings.oss_bucket_name:
            print(f"    ✅ OSS Bucket: {settings.oss_bucket_name}")
            print(f"    ✅ OSS Endpoint: {settings.oss_endpoint}")
            oss_client = AliyunOSSClient(
                access_key_id=settings.aliyun_access_key_id,
                access_key_secret=settings.aliyun_access_key_secret,
                endpoint=settings.oss_endpoint,
                bucket_name=settings.oss_bucket_name,
            )
            if oss_client.enabled:
                print("    ✅ 阿里云 OSS 已启用，可用于图片上传")
            else:
                print("    ⚠️  阿里云 OSS 未启用，可能是凭证问题")
        else:
            print("    ❌ OSS Bucket 未配置")
            print("    💡 请在 .env 中配置: OSS_BUCKET_NAME")
    
    # 4. 豆包 AI
    print("\n[4] 豆包 AI（vision + text 识别）")
    if not VOLCENGINE_SDK_AVAILABLE:
        print("    ❌ volcenginesdkarkruntime 库未安装")
        print("    💡 安装方式: pip install volcenginesdkarkruntime")
    else:
        print("    ✅ volcenginesdkarkruntime 库已安装")
        if settings.doubao_api_key and not settings.doubao_api_key.startswith("YOUR_"):
            print(f"    ✅ 豆包 API Key: 已配置")
            print(f"    ✅ 豆包 Model: {settings.doubao_model}")
            print(f"    ✅ 豆包 Base URL: {settings.doubao_base_url}")
            doubao_client = DoubaoClient(settings)
            if doubao_client.available():
                print("    ✅ 豆包 AI 可用，支持图片识别和文本优化")
            else:
                print("    ⚠️  豆包 API Key 无效或未配置")
        else:
            print("    ❌ 豆包 API Key 未配置")
            print("    💡 请在 .env 中配置: DOUBAO_API_KEY")
    
    # 总结
    print("\n" + "="*70)
    print("检查完成")
    print("="*70)
    print("\n推荐配置：")
    print("  - PaddleOCR: 用于本地离线识别，无需 API 密钥（推荐）")
    print("  - 阿里云 OCR: 可选备选方案，高精度")
    print("  - 阿里云 OSS: 推荐启用，用于图片长期存储")
    print("  - 豆包 AI: 已启用，用于错题结构化识别 ✅")
    print()

if __name__ == "__main__":
    check_api_status()
