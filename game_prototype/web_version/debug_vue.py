#!/usr/bin/env python3
"""
Vue.js调试脚本
专门检查主游戏页面的Vue初始化问题
"""

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import json

def debug_vue_initialization():
    """调试Vue初始化问题"""
    
    # Chrome选项
    chrome_options = Options()
    chrome_options.add_argument('--headless')
    chrome_options.add_argument('--no-sandbox')
    chrome_options.add_argument('--disable-dev-shm-usage')
    chrome_options.add_argument('--disable-gpu')
    chrome_options.add_argument('--window-size=1920,1080')
    
    driver = webdriver.Chrome(options=chrome_options)
    
    try:
        print("=== Vue.js 调试报告 ===")
        
        # 访问主游戏页面
        url = "http://localhost:9000/game/test123"
        print(f"访问页面: {url}")
        driver.get(url)
        
        # 等待页面加载
        time.sleep(3)
        
        # 检查页面标题
        title = driver.title
        print(f"页面标题: {title}")
        
        # 检查控制台错误
        print("\n=== 控制台日志 ===")
        logs = driver.get_log('browser')
        if logs:
            for log in logs:
                level = log['level']
                message = log['message']
                print(f"[{level}] {message}")
        else:
            print("无控制台错误")
        
        # 检查Vue.js是否加载
        print("\n=== Vue.js 检查 ===")
        vue_loaded = driver.execute_script("return typeof Vue !== 'undefined';")
        print(f"Vue.js 已加载: {vue_loaded}")
        
        if vue_loaded:
            vue_version = driver.execute_script("return Vue.version || 'unknown';")
            print(f"Vue.js 版本: {vue_version}")
        
        # 检查createApp是否可用
        create_app_available = driver.execute_script("return typeof Vue !== 'undefined' && typeof Vue.createApp === 'function';")
        print(f"createApp 可用: {create_app_available}")
        
        # 检查#app元素是否存在
        print("\n=== DOM 元素检查 ===")
        app_element_exists = driver.execute_script("return document.getElementById('app') !== null;")
        print(f"#app 元素存在: {app_element_exists}")
        
        if app_element_exists:
            app_element_html = driver.execute_script("return document.getElementById('app').outerHTML.substring(0, 200);")
            print(f"#app 元素HTML: {app_element_html}...")
        
        # 检查Vue实例是否挂载
        print("\n=== Vue 实例检查 ===")
        vue_instance_exists = driver.execute_script("""
            try {
                const appElement = document.getElementById('app');
                return appElement && appElement.__vue_app__ !== undefined;
            } catch (e) {
                return false;
            }
        """)
        print(f"Vue 实例已挂载: {vue_instance_exists}")
        
        # 尝试获取Vue实例数据
        if vue_instance_exists:
            try:
                vue_data = driver.execute_script("""
                    try {
                        const appElement = document.getElementById('app');
                        const vueApp = appElement.__vue_app__;
                        const instance = vueApp._instance;
                        return {
                            hasData: instance && instance.data !== undefined,
                            hasGameState: instance && instance.data && instance.data.gameState !== undefined
                        };
                    } catch (e) {
                        return { error: e.toString() };
                    }
                """)
                print(f"Vue 数据状态: {vue_data}")
            except Exception as e:
                print(f"获取Vue数据失败: {e}")
        
        # 检查脚本标签
        print("\n=== 脚本标签检查 ===")
        script_tags = driver.execute_script("""
            const scripts = document.querySelectorAll('script');
            const result = [];
            scripts.forEach((script, index) => {
                result.push({
                    index: index,
                    src: script.src || 'inline',
                    hasContent: script.innerHTML.length > 0,
                    contentLength: script.innerHTML.length
                });
            });
            return result;
        """)
        
        for script in script_tags:
            print(f"脚本 {script['index']}: {script['src']} (内容长度: {script['contentLength']})")
        
        # 检查Vue相关的全局变量
        print("\n=== 全局变量检查 ===")
        global_vars = driver.execute_script("""
            return {
                Vue: typeof Vue,
                createApp: typeof createApp,
                window_Vue: typeof window.Vue,
                app: typeof app
            };
        """)
        
        for var_name, var_type in global_vars.items():
            print(f"{var_name}: {var_type}")
        
        # 尝试手动创建Vue实例
        print("\n=== 手动Vue实例测试 ===")
        manual_vue_test = driver.execute_script("""
            try {
                if (typeof Vue !== 'undefined' && typeof Vue.createApp === 'function') {
                    const testApp = Vue.createApp({
                        data() {
                            return { test: 'success' };
                        }
                    });
                    return { success: true, message: '可以创建Vue实例' };
                } else {
                    return { success: false, message: 'Vue或createApp不可用' };
                }
            } catch (e) {
                return { success: false, message: e.toString() };
            }
        """)
        
        print(f"手动Vue测试: {manual_vue_test}")
        
    except Exception as e:
        print(f"调试过程中出错: {e}")
    
    finally:
        driver.quit()

if __name__ == "__main__":
    debug_vue_initialization()