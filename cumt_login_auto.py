import subprocess
import time
import requests
import json
import re
import socket
import datetime

# --- 用户配置区 ---
WIFI_SSID = "CUMT_Stu"
WIFI_INTERFACE = "WLAN"
USER_ACCOUNT = "[学号]@cmcc"
USER_PASSWORD = "[密码]"
TARGET_HOST = "10.2.5.251"  # 认证服务器 IP


# --- 日志模块 ---
def log(level, message):
    """
    生成标准化的日志输出
    格式: [YYYY-MM-DD HH:MM:SS] [LEVEL] Message
    """
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{now}] [{level:<7}] {message}")


def check_connection_status():
    """静默检查连接状态"""
    try:
        res = subprocess.run('netsh wlan show interfaces', shell=True, capture_output=True)
        try:
            output = res.stdout.decode('gbk', errors='ignore')
        except:
            output = res.stdout.decode('utf-8', errors='ignore')

        clean = output.replace(" ", "")
        if f"SSID:{WIFI_SSID}" in clean and ("已连接" in clean or "connected" in clean.lower()):
            return True
    except:
        pass
    return False


def task_connect_wifi():
    """任务 1: 建立物理连接"""
    log("INFO", f"正在检查网络接口 [{WIFI_INTERFACE}] 连接状态...")

    if check_connection_status():
        log("INFO", f"检测到已连接至 SSID: {WIFI_SSID}")
        return True

    log("INFO", f"未连接或连接不正确，正在尝试建立连接: {WIFI_SSID}...")

    cmd = f'netsh wlan connect name="{WIFI_SSID}" interface="{WIFI_INTERFACE}"'
    subprocess.run(cmd, shell=True, capture_output=True)

    # 给予网卡物理层协商时间
    for i in range(1, 6):
        if check_connection_status():
            log("INFO", "Wi-Fi 物理连接已建立")
            return True
        time.sleep(1)

    log("WARNING", "Wi-Fi 连接指令已发送，但在规定时间内未检测到状态变更")
    return True  # 依然返回 True，尝试让后续步骤通过 IP 检查来兜底


def task_wait_for_network():
    """任务 2: 等待网络层 (IP & Route) 就绪"""
    log("INFO", "正在验证 TCP/IP 协议栈及路由可达性...")

    for i in range(15):
        try:
            # 1. 检查 IP 分配
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect((TARGET_HOST, 80))
            local_ip = s.getsockname()[0]
            s.close()

            if local_ip and not local_ip.startswith("169.254"):
                # 2. 检查路由通畅性 (TCP握手)
                # 避免 WinError 10065
                sock = socket.create_connection((TARGET_HOST, 801), timeout=1)
                sock.close()

                log("INFO", f"网络链路检查通过 | 本机 IP: {local_ip}")
                return local_ip

        except (OSError, socket.error):
            # 端口不可达或路由未建立，静默重试
            pass

        time.sleep(1)

    log("ERROR", "获取 IP 超时或无法路由至认证服务器")
    return None


def task_login(current_ip):
    """任务 3: 执行 HTTP 认证"""
    log("INFO", f"开始发起认证请求 | 账号: {USER_ACCOUNT}")

    url = "http://10.2.5.251:801/eportal/"
    timestamp_ms = str(int(time.time() * 1000))

    params = {
        "c": "Portal",
        "a": "login",
        "callback": f"dr{timestamp_ms}",
        "login_method": "1",
        "user_account": USER_ACCOUNT,
        "user_password": USER_PASSWORD,
        "wlan_user_ip": current_ip,
        "wlan_user_mac": "000000000000",
        "jsVersion": "3.0",
        "_": timestamp_ms
    }

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36 Edg/142.0.0.0",
        "Referer": "http://10.2.5.251/"
    }

    try:
        session = requests.Session()
        # 预热请求，获取 Session Cookie
        session.get(url, headers=headers)

        # 正式登录
        response = session.get(url, params=params, headers=headers)
        response.encoding = 'utf-8'

        # 解析响应
        match = re.search(r'\((.*?)\)', response.text)
        if match:
            data = json.loads(match.group(1))
            server_msg = data.get('msg', 'Unknown')
            result_code = data.get('result')

            if result_code == '1' or "已经在线" in str(server_msg):
                log("SUCCESS", f"认证成功 | 服务器响应: {server_msg}")
            else:
                log("ERROR", f"认证失败 | 服务器响应: {server_msg}")
                # 失败时打印完整数据以供调试
                log("DEBUG", f"完整响应: {json.dumps(data, ensure_ascii=False)}")
        else:
            log("ERROR", "响应格式异常，未找到 JSONP 数据")
            log("DEBUG", f"原始响应: {response.text[:100]}...")

    except Exception as e:
        log("ERROR", f"认证过程中发生异常: {str(e)}")


if __name__ == "__main__":
    log("INFO", "--- 自动认证脚本启动 ---")

    # 步骤 1: 连接
    task_connect_wifi()

    # 步骤 2: 
    ip = task_wait_for_network()

    if ip:
        # 步骤 3: 登录
        task_login(ip)

    log("INFO", "--- 脚本执行结束 ---")
    time.sleep(2)