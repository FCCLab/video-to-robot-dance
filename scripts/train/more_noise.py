"""Copy a checkpoint with a larger action noise, so that a finished model tries new things again (such as steps).

  python more_noise.py model_14500.pt NEW_FOLDER/model_14500.pt 0.5
"""

import sys
from pathlib import Path

import torch

source, target, std = sys.argv[1], Path(sys.argv[2]), float(sys.argv[3])
checkpoint = torch.load(source, map_location="cpu", weights_only=False)
weights = checkpoint["model_state_dict"]
print("noise before", float(weights["std"].mean()), "keys", list(checkpoint))
weights["std"].fill_(std)
target.parent.mkdir(parents=True, exist_ok=True)
torch.save(checkpoint, target)
