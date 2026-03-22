import sys
import os

# Add the parent directory to sys.path to resolve 'coreai' as a package
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)
    
from coreai.app import app as application

if __name__ == "__main__":
    app.run()
