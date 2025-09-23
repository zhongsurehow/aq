from selenium import webdriver
from selenium.webdriver.chrome.options import Options
import time

options = Options()
options.add_argument('--headless')
options.add_argument('--no-sandbox')
options.add_argument('--disable-dev-shm-usage')

driver = webdriver.Chrome(options=options)
try:
    driver.get('http://localhost:9000/game')
    time.sleep(3)
    
    # 检查Vue实例和挂载状态
    app_exists = driver.execute_script('return document.getElementById("app") !== null;')
    vue_exists = driver.execute_script('return typeof window.vueApp !== "undefined";')
    
    print(f'App元素存在: {app_exists}')
    print(f'Vue实例存在: {vue_exists}')
    
    if vue_exists:
        tutorial_step = driver.execute_script('return window.vueApp.tutorialStep;')
        print(f'tutorialStep值: {tutorial_step}')
        
        # 检查页面源码
        page_source = driver.page_source
        
        # 检查是否有未渲染的模板
        if '[[tutorialStep]]' in page_source:
            print('✗ 发现未渲染的[[tutorialStep]]')
        else:
            print('✓ 没有未渲染的[[tutorialStep]]')
            
        # 检查是否有渲染后的值
        if f'>{tutorial_step}<' in page_source or f' {tutorial_step} ' in page_source:
            print('✓ tutorialStep已渲染到页面')
        else:
            print('✗ tutorialStep未渲染到页面')
            
        # 检查Vue挂载状态
        mounted = driver.execute_script('return document.getElementById("app").__vue_app__ !== undefined;')
        print(f'Vue已挂载: {mounted}')
        
        # 检查控制台错误
        logs = driver.get_log('browser')
        errors = [log for log in logs if log['level'] == 'SEVERE']
        print(f'控制台错误数量: {len(errors)}')
        for error in errors[:3]:  # 只显示前3个错误
            print(f'  - {error["message"]}')
    
finally:
    driver.quit()