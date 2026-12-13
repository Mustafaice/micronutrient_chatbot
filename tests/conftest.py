import os
import sys

# Make the project root importable and run from it (data files use relative paths).
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
