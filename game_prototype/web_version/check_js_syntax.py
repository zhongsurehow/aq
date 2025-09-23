#!/usr/bin/env python3
"""
JavaScript语法检查器
用于检测game.html中的JavaScript语法错误
"""

import re
import json

def extract_javascript_from_html(file_path):
    """从HTML文件中提取JavaScript代码"""
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 提取<script>标签中的内容，并记录起始行号
    lines = content.split('\n')
    scripts = []
    in_script = False
    script_content = []
    script_start_line = 0
    
    for i, line in enumerate(lines, 1):
        if '<script' in line and not line.strip().endswith('</script>'):
            in_script = True
            script_start_line = i + 1  # 下一行开始是脚本内容
            script_content = []
        elif '</script>' in line and in_script:
            in_script = False
            scripts.append({
                'content': '\n'.join(script_content),
                'start_line': script_start_line
            })
        elif in_script:
            script_content.append(line)
    
    return scripts

def check_vue_instance_syntax(js_code, start_line):
    """检查Vue实例的语法"""
    issues = []
    
    # 检查基本结构
    if 'createApp(' not in js_code:
        issues.append("未找到createApp调用")
    
    if '.mount(' not in js_code:
        issues.append("未找到mount调用")
    
    # 检查括号匹配
    open_braces = js_code.count('{')
    close_braces = js_code.count('}')
    if open_braces != close_braces:
        issues.append(f"大括号不匹配: 开括号{open_braces}个，闭括号{close_braces}个")
    
    open_parens = js_code.count('(')
    close_parens = js_code.count(')')
    if open_parens != close_parens:
        issues.append(f"小括号不匹配: 开括号{open_parens}个，闭括号{close_parens}个")
    
    # 检查常见语法错误
    lines = js_code.split('\n')
    for i, line in enumerate(lines):
        line_stripped = line.strip()
        actual_line_num = start_line + i
        
        # 检查方法定义后是否缺少逗号
        if (line_stripped.endswith('}') and 
            i + 1 < len(lines) and 
            lines[i + 1].strip() and 
            not lines[i + 1].strip().startswith('}') and
            not lines[i + 1].strip().startswith(')') and
            not lines[i + 1].strip().startswith('.mount') and
            not line_stripped.endswith('},') and
            not line_stripped.endswith('};')):
            
            # 检查下一行是否是新的属性或方法
            next_line = lines[i + 1].strip()
            if (next_line and 
                (next_line.endswith('() {') or 
                 next_line.endswith(': {') or
                 next_line.endswith('() =>') or
                 'async' in next_line or
                 'computed:' in next_line or
                 'methods:' in next_line or
                 'mounted()' in next_line)):
                issues.append(f"第{actual_line_num}行可能缺少逗号: {line_stripped}")
        
        # 检查未闭合的字符串
        if line_stripped.count('"') % 2 != 0 or line_stripped.count("'") % 2 != 0:
            issues.append(f"第{actual_line_num}行可能有未闭合的字符串: {line_stripped}")
    
    return issues

def main():
    file_path = "templates/game.html"
    
    print("检查game.html中的JavaScript语法...")
    
    try:
        scripts = extract_javascript_from_html(file_path)
        
        if not scripts:
            print("未找到JavaScript代码")
            return
        
        print(f"找到{len(scripts)}个script块")
        
        for i, script_info in enumerate(scripts, 1):
            script = script_info['content']
            start_line = script_info['start_line']
            
            print(f"\n--- Script块 {i} (从第{start_line}行开始) ---")
            print(f"代码长度: {len(script)}字符")
            
            if len(script.strip()) == 0:
                print("空脚本块，跳过")
                continue
            
            issues = check_vue_instance_syntax(script, start_line)
            
            if issues:
                print("发现问题:")
                for issue in issues:
                    print(f"  - {issue}")
            else:
                print("未发现明显的语法问题")
            
            # 检查Vue实例的关键部分
            if 'createApp' in script:
                print("\nVue实例分析:")
                
                # 查找data函数
                if 'data()' in script:
                    print("  ✓ 找到data函数")
                else:
                    print("  ✗ 未找到data函数")
                
                # 查找methods
                if 'methods:' in script:
                    print("  ✓ 找到methods")
                else:
                    print("  ✗ 未找到methods")
                
                # 查找computed
                if 'computed:' in script:
                    print("  ✓ 找到computed")
                else:
                    print("  ✗ 未找到computed")
                
                # 查找mounted
                if 'mounted()' in script:
                    print("  ✓ 找到mounted")
                else:
                    print("  ✗ 未找到mounted")
    
    except Exception as e:
        print(f"检查失败: {e}")

if __name__ == "__main__":
    main()