import requests
import json
import re
import socket
import time


def get_local_ip(target_host="10.2.5.251", target_port=80):
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect((target_host, target_port))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return None


current_ip = get_local_ip()
print(f">>> 准备注销 IP: {current_ip}")

if not current_ip:
    exit("错误：未检测到有效 IP。")

url = "http://10.2.5.251:801/eportal/"
timestamp_ms = str(int(time.time() * 1000))

# 注销参数
params = {
    "c": "Portal",
    "a": "logout",
    "callback": f"dr{timestamp_ms}",
    "login_method": "1",
    "user_account": "drcom",  # 这里通常可以是任意值，只要 IP 对就行
    "user_password": "123",  # 密码同理
    "wlan_user_ip": current_ip,  # <--- 自动填入当前 IP
    "wlan_user_mac": "000000000000",
    "jsVersion": "3.0",
    "_": timestamp_ms
}

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36 Edg/142.0.0.0",
    "Referer": "http://10.2.5.251/"
}

try:
    # 注销不需要维持 Session，直接发送请求即可
    response = requests.get(url, params=params, headers=headers)
    response.encoding = 'utf-8'

    match = re.search(r'\((.*?)\)', response.text)
    if match:
        data = json.loads(match.group(1))
        print("\n--- 注销结果 ---")
        print(f"服务器回应: {data.get('msg')}")  # 正常应显示“注销成功”
    else:
        print("返回异常:", response.text)

except Exception as e:
    print(f"发生错误: {e}")