import sys
from pathlib import Path
root = Path(__file__).parent
sys.path[:0] = [str(root / "tests"), str(root / "scripts"), str(root)]
