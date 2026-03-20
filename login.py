from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By
import requests
import json
import os
from config import COURSE_HOME_URL, COOKIE_FILE
from logger import logger, log_function

# 学校门户首页
PORTAL_URL = "https://zhlj.whu.edu.cn/pc/index"

@log_function
def load_cookies(session):
    """从文件加载cookie"""
    if os.path.exists(COOKIE_FILE):
        try:
            with open(COOKIE_FILE, 'r', encoding='utf-8') as f:
                cookies = json.load(f)
                for cookie in cookies:
                    session.cookies.set(cookie['name'], cookie['value'])
                logger.info(f"从文件加载了 {len(cookies)} 个cookie")
                return True
        except Exception as e:
            logger.error(f"加载cookie失败: {e}")
            return False
    return False

@log_function
def test_session(session):
    """测试session是否有效"""
    # 设置请求头，模拟浏览器行为
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
        'Accept-Encoding': 'gzip, deflate, br',
        'Connection': 'keep-alive',
        'Referer': 'https://cas.whu.edu.cn/'
    }
    
    try:
        # 先访问学校门户首页，建立有效的session
        logger.info(f"先访问学校门户首页: {PORTAL_URL}")
        response = session.get(PORTAL_URL, headers=headers, timeout=30)
        logger.info(f"学校门户响应状态码: {response.status_code}")
        
        if response.status_code != 200:
            logger.error("无法访问学校门户首页")
            return False
        
        # 再访问课程网站
        logger.info(f"访问课程网站: {COURSE_HOME_URL}")
        response = session.get(COURSE_HOME_URL, headers=headers, timeout=30)
        logger.info(f"课程网站响应状态码: {response.status_code}")
        
        return response.status_code == 200
    except Exception as e:
        logger.error(f"测试session失败: {e}")
        return False

@log_function
def save_cookies(session):
    """保存cookie到文件"""
    try:
        cookies = []
        for cookie in session.cookies:
            cookies.append({
                'name': cookie.name,
                'value': cookie.value
            })
        with open(COOKIE_FILE, 'w', encoding='utf-8') as f:
            json.dump(cookies, f, ensure_ascii=False, indent=2)
        logger.info(f"已保存 {len(cookies)} 个cookie到文件")
    except Exception as e:
        logger.error(f"保存cookie失败: {e}")

@log_function
def manual_cookie_input(session):
    """手动输入cookie"""
    print("\n请手动输入cookie信息")
    print("格式: name=value (每行一个，输入空行结束)")
    
    while True:
        line = input("请输入cookie: ").strip()
        if not line:
            break
        if '=' in line:
            name, value = line.split('=', 1)
            session.cookies.set(name.strip(), value.strip())
            logger.info(f"添加cookie: {name.strip()}")
        else:
            logger.warning("格式错误，请重新输入")
    
    return len(session.cookies) > 0

@log_function
def login():
    """登录函数，支持自动登录、加载cookie和手动输入cookie"""
    session = requests.Session()
    
    # 尝试从文件加载cookie
    if load_cookies(session):
        # 测试cookie是否有效
        logger.info("测试cookie是否有效...")
        if test_session(session):
            logger.info("Cookie有效，使用已保存的cookie")
            return session
        else:
            logger.warning("Cookie无效，需要重新登录")
    
    # 提示用户选择登录方式
    print("\n请选择登录方式:")
    print("1. 自动打开浏览器登录")
    print("2. 手动输入cookie")
    
    choice = input("请输入选项 (1/2): ").strip()
    
    if choice == '1':
        # 自动登录
        login_url = "https://cas.whu.edu.cn/authserver/login?service=https%3A%2F%2Fzhlj.whu.edu.cn%2FcasLogin"
        
        # 配置Chrome浏览器
        chrome_options = Options()
        chrome_options.add_argument("--start-maximized")
        chrome_options.add_argument("--no-sandbox")  # 禁用沙箱
        chrome_options.add_argument("--disable-dev-shm-usage")  # 禁用共享内存
        
        try:
            logger.info("正在启动浏览器...")
            driver = webdriver.Chrome(options=chrome_options)
            logger.info("浏览器启动成功")
            
            # 打开登录页面
            logger.info(f"打开登录页面: {login_url}")
            driver.get(login_url)
            print("登录页面已打开，请在浏览器中登录...")
            print("登录完成后，浏览器将自动关闭")
            
            # 等待用户登录完成（通过检测URL变化）
            logger.info("等待登录完成...")
            WebDriverWait(driver, 600).until(
                lambda driver: "casLogin" not in driver.current_url
            )
            
            logger.info("登录成功！")
            
            # 获取cookie
            cookies = driver.get_cookies()
            logger.info(f"获取到 {len(cookies)} 个cookie")
            
            # 将cookie添加到session
            for cookie in cookies:
                session.cookies.set(cookie['name'], cookie['value'])
            
            logger.info("Cookie已保存到session")
            
            # 先访问学校门户首页，建立有效的session
            logger.info(f"先访问学校门户首页: {PORTAL_URL}")
            try:
                headers = {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
                    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                    'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
                    'Accept-Encoding': 'gzip, deflate, br',
                    'Connection': 'keep-alive',
                    'Referer': 'https://cas.whu.edu.cn/'
                }
                portal_response = session.get(PORTAL_URL, headers=headers, timeout=30)
                logger.info(f"学校门户响应状态码: {portal_response.status_code}")
                
                if portal_response.status_code == 200:
                    logger.info("学校门户访问成功")
                else:
                    logger.warning(f"学校门户访问失败，状态码: {portal_response.status_code}")
            except Exception as e:
                logger.error(f"访问学校门户时发生错误: {e}")
            
            # 再访问课程主页
            logger.info(f"访问课程主页: {COURSE_HOME_URL}")
            try:
                home_response = session.get(COURSE_HOME_URL, headers=headers, timeout=30)
                logger.info(f"课程主页响应状态码: {home_response.status_code}")
                logger.info(f"课程主页URL: {home_response.url}")
            except Exception as e:
                logger.error(f"访问课程主页时发生错误: {e}")
            
            # 打印当前session中的cookie
            logger.info("当前session中的cookie:")
            for cookie in session.cookies:
                logger.debug(f"  {cookie.name}: {cookie.value[:20]}..." if len(cookie.value) > 20 else f"  {cookie.name}: {cookie.value}")
            
            # 保存cookie到文件
            save_cookies(session)
            
            return session
            
        except Exception as e:
            logger.error(f"登录过程中发生错误: {e}")
            print("提示：如果在沙箱环境中运行，可能无法启动浏览器")
            print("请选择手动输入cookie的方式")
            # 尝试手动输入cookie
            if manual_cookie_input(session):
                save_cookies(session)
                return session
            else:
                raise
        finally:
            # 关闭浏览器
            try:
                if 'driver' in locals():
                    driver.quit()
                    logger.info("浏览器已关闭")
            except Exception as e:
                logger.error(f"关闭浏览器时发生错误: {e}")
    
    elif choice == '2':
        # 手动输入cookie
        if manual_cookie_input(session):
            # 测试cookie是否有效
            logger.info("测试cookie是否有效...")
            if test_session(session):
                logger.info("Cookie有效")
                save_cookies(session)
                return session
            else:
                logger.warning("Cookie无效，请重新输入")
                return login()
        else:
            logger.warning("未输入cookie，重新选择登录方式")
            return login()
    
    else:
        logger.warning("无效选项，重新选择")
        return login()
