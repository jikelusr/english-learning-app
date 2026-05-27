import sys
import os

# 添加项目路径
path = '/home/你的用户名/english_learning_app'
if path not in sys.path:
    sys.path.insert(0, path)

from app import app as application
