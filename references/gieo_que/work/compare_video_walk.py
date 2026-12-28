"""compare_video.py of the project with one change: the camera of the robots goes part of the way with a walk to the front.

In this dance the dancer walks towards the camera (step 21) and grows 1.23 times in the picture. The robot walks 0.73 m;
with a camera that stands still it would grow 1.39 times. So the camera follows 45 % of the way. Same use as
compare_video.py; the picture of the dancer is not changed.
"""

import sys
from pathlib import Path

from scipy.ndimage import gaussian_filter1d

sys.path.insert(0, "../../../scripts")
import compare_video  # noqa: E402

SHARE = 0.45


class Robot(compare_video.Robot):
    def __init__(self, path):
        super().__init__(Path(path))
        self.front = gaussian_filter1d(self.q[:, 0], 0.4 * self.fps)

    def read(self, t):
        i = min(round(t * self.fps), len(self.q) - 1)
        self.camera.lookat[0] = SHARE * (self.front[i] - self.front[0])
        return super().read(t)


if __name__ == "__main__":
    compare_video.Robot = Robot
    compare_video.main()
