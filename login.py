import requests
import json
import re
import socket
import time


def get_local_ip(target_host="10.2.5.251", target_port=80):
    """
    通过尝试连接目标服务器来获取本机真实内网 IP。
    这种方法比 socket.gethostbyname 更准确，因为它能选出真正用于上网的那个网卡。
    """
    try:
        # 创建一个 UDP 套接字（不会真的发送数据）
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect((target_host, target_port))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception as e:
        print(f"无法获取本机 IP: {e}")
        return None


# --- 配置区 ---
current_ip = get_local_ip()
print(f">>> 检测到本机 IP: {current_ip}")

if not current_ip:
    exit("错误：未检测到有效 IP，请检查物理连接。")

url = "http://10.2.5.251:801/eportal/"

# 模拟毫秒级时间戳，让 callback 参数看起来像真的一样
timestamp_ms = str(int(time.time() * 1000))
callback_name = f"dr{timestamp_ms}"

# 登录参数
params = {
    "c": "Portal",
    "a": "login",
    "callback": callback_name,
    "login_method": "1",
    "user_account": "[你的学号]@cmcc",  
    "user_password": "[你的密码]", 
    "wlan_user_ip": current_ip,  
    "wlan_user_mac": "000000000000",
    "jsVersion": "3.0",
    "_": timestamp_ms
}

# 伪装头
headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36 Edg/142.0.0.0",
    "Referer": "http://10.2.5.251/"
}

# 使用 Session 保持会话
session = requests.Session()

try:
    # 1. 预热，获取 Cookie
    session.get(url, headers=headers)

    # 2. 发起登录
    response = session.get(url, params=params, headers=headers)
    response.encoding = 'utf-8'

    # 3. 解析结果
    match = re.search(r'\((.*?)\)', response.text)
    if match:
        data = json.loads(match.group(1))
        print("\n--- 登录结果 ---")
        print(f"服务器回应: {data.get('msg')}")
        if data.get('result') == '1':
            print(">>> 成功连入互联网")
    else:
        print("返回异常:", response.text)

except Exception as e:
    print(f"发生错误: {e}")