# -*- coding: utf-8 -*-
"""Simple test to verify Python environment."""

import sys
import os
import platform

print("=" * 50)
print("Python 环境测试")
print("=" * 50)
print(f"Python 版本: {sys.version}")
print(f"平台: {platform.platform()}")
print(f"工作目录: {os.getcwd()}")
print(f"Python 路径: {sys.executable}")
print()

# 测试常见库
libs = ["numpy", "scipy", "pandas", "matplotlib", "thermosteam", "biosteam"]
print("库可用性检测:")
for lib in libs:
    try:
        __import__(lib)
        print(f"  ✅ {lib}")
    except ImportError:
        print(f"  ❌ {lib} (未安装)")
    except Exception as e:
        print(f"  ⚠️  {lib} (错误: {e})")

print()
print("=" * 50)
print("测试完成！")
print("=" * 50)
