import time
import requests
import os
from config import CHECK_INTERVAL
from login import login
from fetch import fetch_courses_by_page
from process import check_courses_page, process_valid_courses
from logger import logger, log_function

@log_function
def main():
    """主函数"""
    logger.info("开始监控新课程发布...")
    logger.info(f"每{CHECK_INTERVAL//60}分钟检查一次")
    
    # 先登录
    try:
        session = login()
    except Exception as e:
        logger.error(f"登录失败: {e}")
        return
    
    while True:
        try:
            # 清屏
            os.system('cls')
            logger.info("开始监控新课程发布...")
            logger.info(f"每{CHECK_INTERVAL//60}分钟检查一次")
            
            valid_courses = []  # 存储符合要求的课程
            page = 1
            stop_check = False
            
            while not stop_check:
                # 抓取当前页数据
                courses, total_pages = fetch_courses_by_page(session, page)
                
                if courses:
                    # 检查当前页课程
                    page_valid_courses, stop_check = check_courses_page(courses)
                    valid_courses.extend(page_valid_courses)
                    
                    # 如果没有停止检查且还有下一页，继续检查
                    if not stop_check and page < total_pages:
                        page += 1
                        # 避免请求过快
                        time.sleep(1)
                    else:
                        break
                else:
                    logger.warning("未获取到课程数据")
                    break
            
            # 处理所有符合要求的课程
            if valid_courses:
                process_valid_courses(valid_courses)
            else:
                logger.info("没有发现可报名的课程")
                
        except requests.RequestException as e:
            logger.error(f"网络请求错误: {e}")
            logger.error("网络请求错误，停止运行")
            break
        except KeyboardInterrupt:
            logger.info("用户中断程序，停止运行")
            break
        except Exception as e:
            logger.error(f"发生错误: {e}")
        
        # 等待下一次检查
        logger.info(f"等待{CHECK_INTERVAL//60}分钟后再次检查")
        time.sleep(CHECK_INTERVAL)

if __name__ == "__main__":
    main()
