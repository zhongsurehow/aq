from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
import time

# 设置Chrome选项
chrome_options = Options()
chrome_options.add_argument('--headless')
chrome_options.add_argument('--no-sandbox')
chrome_options.add_argument('--disable-dev-shm-usage')

# 创建WebDriver实例
driver = webdriver.Chrome(options=chrome_options)

try:
    # 访问游戏页面
    driver.get("http://localhost:9000/")
    
    # 等待页面加载
    time.sleep(3)
    
    # 查找所有按钮
    buttons = driver.find_elements(By.TAG_NAME, "button")
    
    print(f"找到 {len(buttons)} 个按钮:")
    for i, button in enumerate(buttons):
        try:
            text = button.text.strip()
            visible = button.is_displayed()
            enabled = button.is_enabled()
            print(f"  {i+1}. 文本: '{text}' | 可见: {visible} | 可用: {enabled}")
        except Exception as e:
            print(f"  {i+1}. 获取按钮信息失败: {e}")
    
    # 特别查找包含"图鉴"的元素
    print("\n查找包含'图鉴'的元素:")
    elements_with_codex = driver.find_elements(By.XPATH, "//*[contains(text(), '图鉴')]")
    for i, element in enumerate(elements_with_codex):
        try:
            text = element.text.strip()
            tag = element.tag_name
            visible = element.is_displayed()
            print(f"  {i+1}. 标签: {tag} | 文本: '{text}' | 可见: {visible}")
        except Exception as e:
            print(f"  {i+1}. 获取元素信息失败: {e}")

finally:
    driver.quit()