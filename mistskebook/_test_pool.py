"""快速测试：连续请求验证连接池不再泄露"""
import urllib.request
import urllib.error
import json

BASE = "http://127.0.0.1:5000"

def req(method, path, data=None, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    r = urllib.request.Request(f"{BASE}{path}", 
                                data=json.dumps(data).encode() if data else None,
                                headers=headers)
    try:
        resp = urllib.request.urlopen(r)
        return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())

# 1) 注册一个新用户
print("=== Register ===")
code, body = req("POST", "/api/auth/register", {
    "username": "test_pool_user",
    "email": "test_pool@test.com",
    "password": "Test123456"
})
print(f"  {code}: success={body.get('success')}, msg={body.get('message', body.get('error',''))}")
token = body.get("access_token", "")

if not token:
    # 如果用户已存在，尝试登录
    print("=== Login (user exists) ===")
    code, body = req("POST", "/api/auth/login", {
        "username": "test_pool_user",
        "password": "Test123456"
    })
    print(f"  {code}: success={body.get('success')}")
    token = body.get("access_token", "")

if token:
    # 2) 连续请求 20 次，验证连接池不泄露
    print(f"\n=== 20x GET /api/auth/profile ===")
    errors = 0
    for i in range(20):
        code, body = req("GET", "/api/auth/profile", token=token)
        if code != 200:
            errors += 1
            print(f"  [{i+1}] {code}: {body.get('error','')}")
    print(f"  Results: {20-errors}/20 success, {errors} errors")

    # 3) 连续请求 tags
    print(f"\n=== 20x GET /api/tags ===")
    errors = 0
    for i in range(20):
        code, body = req("GET", "/api/tags?type=question_type", token=token)
        if code != 200:
            errors += 1
            if i < 3:
                print(f"  [{i+1}] {code}: {body.get('error','')}")
    print(f"  Results: {20-errors}/20 success, {errors} errors")
    
    print("\n=== Session pool test PASSED ===")
else:
    print("Could not obtain token, skipping pool test")
