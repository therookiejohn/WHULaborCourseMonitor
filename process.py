import time
import json
import os
import sys
import subprocess
from datetime import datetime
from config import NOTIFICATION_TIMEOUT
from logger import logger, log_function

# 只使用plyer作为通知库
try:
    from plyer import notification
    HAS_NOTIFICATION = True
    logger.info("已加载plyer库，支持跨平台通知")
except ImportError:
    HAS_NOTIFICATION = False
    logger.warning("未安装plyer库，无法显示通知")
    logger.warning("请使用 'pip install plyer' 安装")
# 存储已处理过的课程
processed_courses = set()

# 存储之前检测到的有效课程（用于对比是否有新课程）
previous_valid_courses = set()

# 存储上次检测到的课程信息和时间
last_courses_info = {}
last_check_time = None

# 检查间隔（秒）
NOTIFICATION_INTERVAL = 180

# 最大存储的课程数量
MAX_COURSES_STORED = 1000

@log_function
def cleanup_resources():
    """清理资源，释放内存"""
    global processed_courses, previous_valid_courses, last_courses_info
    
    # 清理processed_courses，如果超过限制
    if len(processed_courses) > MAX_COURSES_STORED:
        # 保留最新的课程
        # 这里简化处理，直接清空，实际应用中可以根据时间戳保留最新的
        processed_courses.clear()
        logger.info("清理了processed_courses缓存")
    
    # 清理last_courses_info，如果超过限制
    if len(last_courses_info) > MAX_COURSES_STORED:
        # 只保留最新的检查结果
        last_courses_info = {}
        logger.info("清理了last_courses_info缓存")

# 时间格式处理
def parse_time(time_str):
    """解析时间字符串"""
    if not time_str:
        return None
    try:
        # 处理ISO格式时间
        return datetime.fromisoformat(time_str.replace('Z', '+00:00'))
    except Exception as e:
        print(f"时间解析错误: {e}")
        return None

def is_time_valid(kcsj):
    """检查时间是否有效（检查课程开始时间）"""
    now = datetime.now()  # 使用本地时间
    
    # 检查课程时间
    if kcsj and kcsj != '未知':
        # 解析kcsj格式的时间："2026-03-20 08:50 - 2026-03-20 12:15"
        try:
            # 提取开始时间部分
            start_time_str = kcsj.split(' - ')[0]
            # 解析开始时间
            start_time = datetime.strptime(start_time_str, '%Y-%m-%d %H:%M')
            # 检查当前时间是否晚于课程开始时间
            if now > start_time:
                return False
        except Exception as e:
            print(f"时间解析错误: {e}")
    
    return True

@log_function
def check_courses_page(courses):
    """检查一页课程数据，返回符合要求的课程和是否需要停止检查"""
    valid_courses = []  # 存储符合要求的课程
    stop_check = False
    
    for course in courses:
        # 确保course是字典类型
        if not isinstance(course, dict):
            logger.warning(f"跳过非字典类型的课程: {course}")
            continue
        
        # 只处理包含jsList的课程
        if 'jsList' in course and course['jsList']:
            logger.info("发现包含jsList的课程，检查其中的课程信息")
            for js_item in course['jsList']:
                if isinstance(js_item, dict) and 'kc' in js_item:
                    # 课程信息在kc字段中
                    kc_info = js_item['kc']
                    if isinstance(kc_info, dict):
                        course_name = kc_info.get('mc', '未知')
                        logger.info(f"检查jsList中的课程: {course_name}")
                        logger.debug(f"开课学院: '{kc_info.get('kcyxy', 'None')}'")
                        
                        # 检查时间是否有效（使用kcsj字段）
                        kcsj = course.get('kcsj', '未知')
                        if not is_time_valid(kcsj):
                            logger.info(f"课程 {course_name} 时间已过期，结束检查")
                            stop_check = True
                            return valid_courses, stop_check
                        
                        # 获取名额和已报名人数
                        zmrs = kc_info.get('zmrs', 0)
                        ybm = course.get('ybm', 0)  # 使用jsList外面的ybm
                        logger.info(f"名额: {zmrs}, 已报名: {ybm}")
                        
                        # 检查报名人数是否小于名额
                        if ybm < zmrs:
                            # 生成课程唯一标识（使用课程ID或标题）
                            course_id = kc_info.get('id', course_name)
                            
                            # 复制kc_info并添加kcsj字段
                            course_info = kc_info.copy()
                            course_info['kcsj'] = course.get('kcsj', '未知')
                            
                            # 收集符合要求的课程
                            valid_courses.append((course_info, ybm))
                        else:
                            logger.info(f"课程 {course_name} 已报满")
                else:
                    logger.warning(f"跳过无效的jsList项: {js_item}")
        else:
            logger.info(f"跳过没有jsList的课程: {course.get('mc', '未知')}")
    
    return valid_courses, stop_check

@log_function
def process_valid_courses(valid_courses):
    """处理所有符合要求的课程，一次性输出"""
    global previous_valid_courses, last_courses_info, last_check_time
    
    # 清理资源
    cleanup_resources()
    
    # 对当前检测到的课程进行自检，剔除过期或已报满的课程
    filtered_courses = []
    for course, ybm in valid_courses:
        # 检查课程时间是否有效
        kcsj = course.get('kcsj', '未知')
        if not is_time_valid(kcsj):
            logger.info(f"剔除过期课程: {course.get('mc', '未知')}")
            continue
        
        # 检查报名人数是否已满
        zmrs = course.get('zmrs', 0)
        if ybm >= zmrs:
            logger.info(f"剔除已报满课程: {course.get('mc', '未知')}")
            continue
        
        filtered_courses.append((course, ybm))
    
    # 生成当前有效课程的唯一标识集合
    current_courses_set = set()
    for course, ybm in filtered_courses:
        course_id = course.get('id', course.get('mc', '未知'))
        current_courses_set.add((course_id, ybm))
    
    # 检查是否有新课程
    new_courses = []
    for course, ybm in filtered_courses:
        course_id = course.get('id', course.get('mc', '未知'))
        if (course_id, ybm) not in previous_valid_courses:
            new_courses.append((course, ybm))
    
    if new_courses:
        logger.info("发现符合要求的新课程")
        # 发送通知
        for course_info, ybm in new_courses:
            send_notification(course_info)
        # 显示课程详情窗口
        show_courses_window(new_courses)
    else:
        logger.info("没有发现新课程")
    
    # 更新之前检测到的有效课程
    previous_valid_courses = current_courses_set
    
    if not filtered_courses:
        logger.info("没有发现可报名的课程")

# 保留原函数以便兼容
def process_courses(courses):
    valid_courses, _ = check_courses_page(courses)
    process_valid_courses(valid_courses)

def show_courses_window(valid_courses):
    """显示课程信息通知"""
    if not HAS_NOTIFICATION:
        logger.error("错误: 未安装通知库，无法显示通知")
        return
    
    show_windows_notification(valid_courses)

def create_course_detail_script(valid_courses):
    """创建显示课程详情的临时脚本"""
    script_content = '''
import time
import sys

print("="*60)
print("新课程详细信息")
print("="*60)
'''
    
    for i, (course, ybm) in enumerate(valid_courses, 1):
        script_content += f'''
print(f"\\n课程 {i}:")
print(f"  课程名称: {course.get('mc', '未知')}")
print(f"  课程时间: {course.get('kcsj', '未知')}")
print(f"  学时: {course.get('xs', '未知')}")
print(f"  地点: {course.get('dd', '未知')}")
print(f"  名额: {course.get('zmrs', '未知')}")
print(f"  已报名: {ybm if ybm is not None else course.get('bmrs', '未知')}")
print("-"*60)
'''
    
    script_content += '''
print("\\n" + "="*60)
print("按回车键关闭窗口...")
input()
'''
    
    # 保存临时脚本
    temp_script = os.path.join(os.path.dirname(__file__), 'temp_course_detail.py')
    with open(temp_script, 'w', encoding='utf-8') as f:
        f.write(script_content)
    
    return temp_script

def open_course_detail_window(valid_courses):
    """打开新的终端窗口显示课程详情"""
    try:
        # 创建临时脚本
        temp_script = create_course_detail_script(valid_courses)
        
        # 获取Python解释器路径
        python_exe = sys.executable
        
        # 构建命令
        cmd = f'start cmd /k "{python_exe}" "{temp_script}"'
        
        # 执行命令，打开新的终端窗口
        subprocess.Popen(cmd, shell=True)
        
        logger.info("已打开课程详情窗口")
        
        # 延迟删除临时脚本
        def cleanup():
            time.sleep(60)  # 1分钟后删除
            try:
                if os.path.exists(temp_script):
                    os.remove(temp_script)
                    logger.debug(f"已删除临时脚本: {temp_script}")
            except Exception as e:
                logger.error(f"删除临时脚本失败: {e}")
        
        import threading
        threading.Thread(target=cleanup, daemon=True).start()
        
    except Exception as e:
        logger.error(f"打开课程详情窗口失败: {e}")

def show_windows_notification(valid_courses):
    """使用plyer显示通知"""
    # 构建通知内容
    if len(valid_courses) == 1:
        course, ybm = valid_courses[0]
        title = f"新课程: {course.get('mc', '未知')}"
        msg = f"时间: {course.get('kcsj', '未知')}\n地点: {course.get('dd', '未知')}\n名额: {course.get('zmrs', '未知')} | 已报名: {ybm}"
    else:
        title = f"发现 {len(valid_courses)} 个新课程"
        msg = "课程详情已显示在终端\n"
        for i, (course, ybm) in enumerate(valid_courses[:3], 1):  # 只显示前3个
            msg += f"{i}. {course.get('mc', '未知')}\n"
        if len(valid_courses) > 3:
            msg += f"...还有 {len(valid_courses)-3} 个课程"
    
    # 使用plyer显示通知
    if HAS_NOTIFICATION:
        try:
            notification.notify(
                title=title,
                message=msg,
                app_name="课程监控",
                timeout=NOTIFICATION_TIMEOUT
            )
            logger.info("Plyer通知已显示")
        except Exception as e:
            logger.error(f"使用plyer显示通知失败: {e}")
    
    # 同时在主终端显示详细信息
    logger.info("\n" + "="*60)
    logger.info("新课程详细信息:")
    logger.info("="*60)
    for i, (course, ybm) in enumerate(valid_courses, 1):
        logger.info(f"\n课程 {i}:")
        logger.info(f"  课程名称: {course.get('mc', '未知')}")
        logger.info(f"  课程时间: {course.get('kcsj', '未知')}")
        logger.info(f"  学时: {course.get('xs', '未知')}")
        logger.info(f"  地点: {course.get('dd', '未知')}")
        logger.info(f"  名额: {course.get('zmrs', '未知')}")
        logger.info(f"  已报名: {ybm if ybm is not None else course.get('bmrs', '未知')}")
        logger.info("-"*60)

def display_course(course, ybm=None):
    """在终端显示课程信息"""
    print("\n=== 新课程发布 ===")
    print(f"课程名称: {course.get('mc', '未知')}")
    
    # 使用kcsj字段作为课程时间
    kcsj = course.get('kcsj', '未知')
    print(f"课程时间: {kcsj}")
    print(f"学时: {course.get('xs', '未知')}")
    print(f"地点: {course.get('dd', '未知')}")
    print(f"名额: {course.get('zmrs', '未知')}")
    print(f"已报名: {ybm if ybm is not None else course.get('bmrs', '未知')}")
    print("==================")

@log_function
def send_notification(course):
    """发送本地通知"""
    logger.info(f"本地通知已发送: {course.get('mc', '未知')}")
