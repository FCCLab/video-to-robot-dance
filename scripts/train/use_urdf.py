"""Let unitree_rl_lab load the G1 from the URDF of unitree_ros (its own default is a USD file that must be downloaded by hand).

  python use_urdf.py third_party/unitree_rl_lab third_party/unitree_ros
"""

import re
import sys
from pathlib import Path

lab, ros = Path(sys.argv[1]), Path(sys.argv[2]).resolve()
path = lab / "source/unitree_rl_lab/unitree_rl_lab/assets/robots/unitree.py"
text = path.read_text()
text = re.sub(r'UNITREE_ROS_DIR = "[^"]*"', f'UNITREE_ROS_DIR = "{ros}"', text)
usd = '''    spawn=UnitreeUsdFileCfg(
        usd_path=f"{UNITREE_MODEL_DIR}/G1/29dof/usd/g1_29dof_rev_1_0/g1_29dof_rev_1_0.usd",
    ),'''
urdf = '''    spawn=UnitreeUrdfFileCfg(
        asset_path=f"{UNITREE_ROS_DIR}/robots/g1_description/g1_29dof_rev_1_0.urdf",
    ),'''
if not re.search(r"^" + re.escape(urdf), text, re.M):
    assert text.count(usd) == 2, f"{path} is not the version this was written for"  # the robot and its mimic twin
    text = text.replace(usd, urdf)
path.write_text(text)
print(f"{path.name}: G1 from {ros}/robots/g1_description")
