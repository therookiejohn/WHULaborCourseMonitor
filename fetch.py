import requests
import json
import time
from config import COURSE_URL, CACHE_EXPIRY
from logger import logger, log_function

# 缓存字典，用于存储已请求的页面数据
_cache = {}
# 缓存最大条目数
MAX_CACHE_SIZE = 50

@log_function
def fetch_courses_by_page(session, page):
    """按页抓取课程数据"""
    # 构建当前页的URL
    if page == 1:
        url = COURSE_URL
    else:
        # 构建分页URL
        url = f"https://ek.whu.edu.cn/ldsjkc/ldsjkc/search?xz=&rq=&zt=&px=zxfb&bmzt=&rqDay=&calRq=&limit=10&page={page}&totalPages=152&total=1520&loading=true"
    
    # 检查缓存
    if url in _cache:
        cached_data, timestamp = _cache[url]
        # 检查缓存是否过期
        if time.time() - timestamp < CACHE_EXPIRY:
            logger.info(f"从缓存获取第 {page} 页课程数据")
            return cached_data
    
    # 设置请求头，模拟浏览器行为
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
        'Accept': 'application/json, text/javascript, */*; q=0.01',
        'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
        'Accept-Encoding': 'gzip, deflate, br',
        'Connection': 'keep-alive',
        'Referer': 'https://ek.whu.edu.cn/ldsjkc/',
        'Origin': 'https://ek.whu.edu.cn',
        'X-Requested-With': 'XMLHttpRequest'
    }
    
    try:
        logger.info(f"正在请求第 {page} 页课程数据: {url}")
        logger.debug(f"当前cookie数量: {len(session.cookies)}")
        
        response = session.get(url, headers=headers, timeout=30)
        logger.info(f"响应状态码: {response.status_code}")
        logger.debug(f"响应URL: {response.url}")
        
        # 检查响应状态
        if response.status_code != 200:
            logger.error(f"响应状态码异常: {response.status_code}")
            logger.error(f"响应内容: {response.text[:500]}")
            return [], 1
        
        data = response.json()
        
        # 检查数据结构
        if isinstance(data, dict):
            # 检查是否有'items'键
            if 'items' in data:
                courses = data['items']
                logger.info(f"第 {page} 页获取到 {len(courses)} 个课程")
            # 检查是否有'data'键
            elif 'data' in data:
                courses = data['data']
                logger.info(f"第 {page} 页获取到 {len(courses)} 个课程")
            else:
                logger.error("数据结构不符合预期，缺少'items'或'data'键")
                logger.error(f"响应内容: {data}")
                return [], 1
            
            # 获取总页数
            total_pages = data.get('totalPages', 1)
            logger.info(f"总页数: {total_pages}")
            
            # 检查缓存大小，如果超过限制，删除最旧的条目
            if len(_cache) >= MAX_CACHE_SIZE:
                # 按时间戳排序，删除最旧的
                oldest_url = min(_cache, key=lambda k: _cache[k][1])
                del _cache[oldest_url]
                logger.info(f"缓存达到上限，删除最旧的条目: {oldest_url}")
            
            # 缓存结果
            _cache[url] = ((courses, total_pages), time.time())
            
            return courses, total_pages
        else:
            logger.error("数据结构不符合预期")
            logger.error(f"响应内容: {data}")
            return [], 1
            
    except requests.exceptions.Timeout as e:
        logger.error(f"请求超时: {e}")
        raise
    except requests.exceptions.ConnectionError as e:
        logger.error(f"连接错误: {e}")
        logger.error("可能的原因:")
        logger.error("1. Cookie无效或过期")
        logger.error("2. 网络连接问题")
        logger.error("3. 服务器拒绝连接")
        logger.error("4. 未正确建立session（需要先访问学校门户）")
        raise
    except requests.RequestException as e:
        logger.error(f"网络请求错误: {e}")
        # 打印更详细的错误信息
        if 'response' in locals():
            logger.error(f"响应状态码: {response.status_code}")
            logger.debug(f"响应头: {dict(response.headers)}")
            logger.debug(f"响应内容前500字符: {response.text[:500]}")
        raise
    except json.JSONDecodeError as e:
        logger.error(f"JSON解析错误: {e}")
        if 'response' in locals():
            logger.error(f"响应内容: {response.text[:500]}")
        return [], 1
    except Exception as e:
        logger.error(f"发生错误: {e}")
        return [], 1

@log_function
def clear_cache():
    """清空缓存"""
    global _cache
    _cache.clear()
    logger.info("缓存已清空")
