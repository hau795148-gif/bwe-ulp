"""Exercise the packed integer predictor on deterministic feature vectors."""
import json
from pathlib import Path

import numpy as np
from predictor import Img

root = Path(__file__).resolve().parent
rng = np.random.default_rng(97)
features = rng.integers(-128, 129, size=(32, 57))
output = {}
for path in sorted((root.parents[1] / "weights_and_fits/policy").glob("IMG_*.npy")):
    models = [Img(words) for words in np.load(path, allow_pickle=False)]
    assert len(models) == 11
    output[path.stem] = [[model.z(features).tolist(), model.K(features).tolist()]
                         for model in models]
print(json.dumps(output, sort_keys=True))
