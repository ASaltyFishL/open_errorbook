# -*- coding: utf-8 -*-
"""
OCR识别系统启动脚本
自动检查依赖、创建目录、启动服务
"""
import sys
import os
from pathlib import Path

# 在Windows上设置输出编码为UTF-8
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')


def check_dependencies():
    """检查必要的依赖包"""
    print("=" * 60)
    print("检查依赖包...")
    print("=" * 60)
    
    # 必需依赖包
    required_packages = {
        "flask": "Flask",
        "flask_cors": "flask-cors",
        "requests": "requests",
        "PIL": "Pillow",
    }
    
    # 可选依赖包（不影响基本功能）
    optional_packages = {
        "pymysql": "pymysql",
        "alibabacloud_ocr20210707": "alibabacloud-ocr20210707 (阿里云OCR，可选)",
    }
    
    # 检查火山引擎SDK（可能有多种导入方式）
    print("\n检查可选依赖包...")
    volcengine_available = False
    import_paths = [
        ("volcenginesdkarkruntime.resources.chat.chat", "volcenginesdkarkruntime.resources.chat.chat"),
        ("volcenginesdkarkruntime", "volcenginesdkarkruntime"),
        ("volcengine.ark", "volcengine.ark"),
    ]
    
    for import_path, display_path in import_paths:
        try:
            if import_path == "volcenginesdkarkruntime.resources.chat.chat":
                from volcenginesdkarkruntime.resources.chat.chat import Ark
            elif import_path == "volcenginesdkarkruntime":
                from volcenginesdkarkruntime import Ark
            elif import_path == "volcengine.ark":
                from volcengine.ark import Ark
            print(f"✓ volcengine-python-sdk[ark] 已安装 (from {display_path})")
            volcengine_available = True
            break
        except ImportError:
            continue
        except Exception as e:
            print(f"⚠ 尝试从 {display_path} 导入时出错: {e}")
            continue
    
    if not volcengine_available:
        print("⚠ volcengine-python-sdk[ark] 未安装（AI优化功能，可选）")
        print("  安装命令: pip install --upgrade \"volcengine-python-sdk[ark]\"")
    
    # 检查其他可选依赖
    for module_name, package_name in optional_packages.items():
        try:
            __import__(module_name)
            print(f"✓ {package_name} 已安装")
        except ImportError:
            print(f"⚠ {package_name} 未安装（可选，不影响基本功能）")
    
    missing_packages = []
    
    # 检查必需依赖
    print("检查必需依赖包...")
    for module_name, package_name in required_packages.items():
        try:
            __import__(module_name)
            print(f"✓ {package_name} 已安装")
        except ImportError:
            print(f"✗ {package_name} 未安装")
            missing_packages.append(package_name)
    
    
    if missing_packages:
        print("\n" + "=" * 60)
        print("缺少以下依赖包，正在安装...")
        print("=" * 60)
        
        import subprocess
        try:
            # 逐个安装缺失的包，避免requirements.txt编码问题
            for package in missing_packages:
                print(f"正在安装: {package}...")
                subprocess.check_call([
                    sys.executable, "-m", "pip", "install", package
                ])
            print("\n✓ 依赖包安装完成")
        except subprocess.CalledProcessError as e:
            print(f"\n✗ 依赖包安装失败: {e}")
            print("\n请手动执行以下命令安装缺失的包:")
            for package in missing_packages:
                print(f"  pip install {package}")
            return False
    
    print("\n✓ 所有依赖包检查完成")
    return True


def check_config():
    """检查配置文件"""
    print("\n" + "=" * 60)
    print("检查配置文件...")
    print("=" * 60)
    
    try:
        from app.config.settings import AppSettings

        settings = AppSettings.from_env()

        if settings.baidu_api_key and settings.baidu_secret_key:
            if settings.baidu_api_key.startswith("YOUR_") or settings.baidu_secret_key.startswith("YOUR_"):
                print("⚠ 百度OCR使用占位符配置（请设置环境变量）")
            else:
                print("✓ 百度OCR配置已设置")
        else:
            print("✗ 百度OCR配置缺失")

        if settings.aliyun_access_key_id and settings.aliyun_access_key_secret:
            if settings.aliyun_access_key_id.startswith("YOUR_"):
                print("⚠ 阿里云OCR使用占位符配置（请设置环境变量）")
            else:
                print("✓ 阿里云OCR配置已设置")
        else:
            print("✗ 阿里云OCR配置缺失")

        if settings.doubao_api_key and not settings.doubao_api_key.startswith("YOUR_"):
            print("✓ 豆包AI配置已设置")
        else:
            print("⚠ 豆包AI未配置（AI优化功能将不可用）")

        print("\n✓ 配置检查完成")
        return True

    except ImportError as e:
        print(f"✗ 导入配置失败: {e}")
        return False
    except Exception as e:
        print(f"✗ 配置检查出错: {e}")
        return False


def create_directories():
    """创建必要的目录"""
    print("\n" + "=" * 60)
    print("创建必要目录...")
    print("=" * 60)
    
    directories = [
        "uploads",
        "templates",
        "static",
    ]
    
    for directory in directories:
        dir_path = Path(directory)
        if not dir_path.exists():
            dir_path.mkdir(parents=True, exist_ok=True)
            print(f"✓ 创建目录: {directory}")
        else:
            print(f"✓ 目录已存在: {directory}")
    
    # 检查关键文件
    required_files = {
        "app.py": "Flask应用主文件",
    }
    
    print("\n检查关键文件...")
    all_files_exist = True
    for file_path, description in required_files.items():
        if Path(file_path).exists():
            print(f"✓ {description}: {file_path}")
        else:
            print(f"✗ {description}缺失: {file_path}")
            all_files_exist = False
    
    if not all_files_exist:
        print("\n⚠ 部分文件缺失，可能影响功能")
    
    return all_files_exist


def start_server():
    """启动Flask服务器"""
    print("\n" + "=" * 60)
    print("启动Flask服务器...")
    print("=" * 60)
    
    try:
        # 导入并启动app
        from app import create_app
        app = create_app()
        
        print("\n" + "=" * 60)
        print("服务器启动成功！")
        print("=" * 60)
        print("访问地址: http://localhost:5000")
        print("按 Ctrl+C 停止服务")
        print("=" * 60 + "\n")
        
        app.run(debug=True, host="0.0.0.0", port=5000)
        
    except ImportError as e:
        print(f"\n✗ 导入app失败: {e}")
        print("请检查 app.py 文件是否存在且正确")
        return False
    except Exception as e:
        print(f"\n✗ 启动服务器失败: {e}")
        import traceback
        print("\n详细错误信息:")
        traceback.print_exc()
        return False


def main():
    """主函数"""
    print("\n" + "=" * 60)
    print("OCR识别与AI优化系统 - 启动脚本")
    print("=" * 60)
    
    # 检查Python版本
    if sys.version_info < (3, 7):
        print(f"\n✗ Python版本过低: {sys.version}")
        print("需要Python 3.7或更高版本")
        return 1
    
    print(f"✓ Python版本: {sys.version.split()[0]}")
    
    # 检查依赖
    if not check_dependencies():
        return 1
    
    # 检查配置
    if not check_config():
        print("\n⚠ 配置检查有警告，但可以继续运行")
    
    # 创建目录
    create_directories()
    
    # 启动服务器
    try:
        start_server()
    except KeyboardInterrupt:
        print("\n\n" + "=" * 60)
        print("服务器已停止")
        print("=" * 60)
        return 0
    except Exception as e:
        print(f"\n✗ 运行出错: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)

