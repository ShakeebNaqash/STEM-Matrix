import sys
from pathlib import Path

FINETUNE = Path(__file__).resolve().parents[1]
if str(FINETUNE) not in sys.path:
    sys.path.insert(0, str(FINETUNE))
