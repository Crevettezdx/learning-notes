# 运行工作目录里的 scenes.py，生成 index.html、timeline.json、字幕
import os, sys, runpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(1, os.getcwd())
runpy.run_path('scenes.py', run_name='__main__')
