"""
Flask 应用入口（兼容旧版导入）

建议使用 run.py 启动应用。
此文件保留是为了向后兼容，所有路由已迁移到 app/controllers/ 下。
"""

from app import create_app

app = create_app()

if __name__ == "__main__":
    print("=" * 60)
    print("OCR识别与AI优化系统")
    print("=" * 60)
    print("访问地址: http://localhost:5000")
    print("提示：建议使用 'python run.py' 启动应用")
    print("=" * 60)
    app.run(debug=True, host="0.0.0.0", port=5000)

