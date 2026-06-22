#!/bin/bash
# 双击此文件即可启动番茄钟
# 切换到脚本所在目录，确保相对路径正确
cd "$(dirname "$0")"
# 使用系统自带 Python（带 tkinter），后台启动不占用终端
/usr/bin/python3 "番茄钟.py"
