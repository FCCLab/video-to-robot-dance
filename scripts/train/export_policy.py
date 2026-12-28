"""Checkpoint of a training run -> ONNX policy for dance_sim.py and the robot's deploy code.

  python export_policy.py <run>/model_500.pt ../out/hai_doa_hoa_mua_xuan/policy
"""

import shutil
import sys
from pathlib import Path

import torch
from torch import nn


def main():
    checkpoint, target = Path(sys.argv[1]), Path(sys.argv[2])
    state = torch.load(checkpoint, map_location="cpu", weights_only=False)["model_state_dict"]
    weights = {k.removeprefix("actor."): v for k, v in state.items() if k.startswith("actor.")}
    sizes = [weights["0.weight"].shape[1]] + [weights[f"{i}.weight"].shape[0] for i in (0, 2, 4, 6)]
    layers = []
    for a, b in zip(sizes[:-1], sizes[1:]):
        layers += [nn.Linear(a, b), nn.ELU()]
    actor = nn.Sequential(*layers[:-1])
    actor.load_state_dict(weights)
    for folder in ("exported", "params"):
        (target / folder).mkdir(parents=True, exist_ok=True)
    example = torch.zeros(1, sizes[0])
    names = {"input_names": ["obs"], "output_names": ["actions"]}
    torch.onnx.export(actor, example, str(target / "exported/policy.onnx"), dynamo=False, opset_version=17, **names)
    shutil.copy(checkpoint.parent / "params/deploy.yaml", target / "params/deploy.yaml")
    print(f"{checkpoint.name} -> {target}, layers {sizes}")


if __name__ == "__main__":
    main()
