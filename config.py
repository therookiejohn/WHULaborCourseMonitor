import json
import os

# 配置文件路径
CONFIG_FILE = "config.json"

# 默认配置
DEFAULT_CONFIG = {
    "course_url": "https://ek.whu.edu.cn/ldsjkc/ldsjkc/search?xz=&rq=&zt=&px=zxfb&bmzt=&rqDay=&calRq=&limit=10&page=1&totalPages=0&total=0&loading=true",
    "course_home_url": "https://ek.whu.edu.cn/ldsjkc/?855049=1&ticket=ST-6426276-KXoFatvnkgfYxIun2US91773459227232-hbvd-cas#/",
    "check_interval": 180,
    "cookie_file": "cookies.json",
    "cache_expiry": 60,
    "notification_timeout": 5
}

# 加载配置
def load_config():
    """加载配置文件"""
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"加载配置文件失败: {e}")
            return DEFAULT_CONFIG
    else:
        # 如果配置文件不存在，创建默认配置
        save_config(DEFAULT_CONFIG)
        return DEFAULT_CONFIG

def save_config(config):
    """保存配置文件"""
    try:
        with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
    except Exception as e:
        print(f"保存配置文件失败: {e}")

# 加载配置
config = load_config()

# 导出配置变量
COURSE_URL = config.get("course_url", DEFAULT_CONFIG["course_url"])
COURSE_HOME_URL = config.get("course_home_url", DEFAULT_CONFIG["course_home_url"])
CHECK_INTERVAL = config.get("check_interval", DEFAULT_CONFIG["check_interval"])
COOKIE_FILE = config.get("cookie_file", DEFAULT_CONFIG["cookie_file"])
CACHE_EXPIRY = config.get("cache_expiry", DEFAULT_CONFIG["cache_expiry"])
NOTIFICATION_TIMEOUT = config.get("notification_timeout", DEFAULT_CONFIG["notification_timeout"])
