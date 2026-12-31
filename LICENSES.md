# Licences and credits

| Material | Licence | Scope |
| --- | --- | --- |
| `open/` and the package documentation and checks | Apache License 2.0 | Author-owned code, scripts, documentation, numerical checks and measurement tables. See [LICENSE](LICENSE) and [NOTICE](NOTICE). |
| `weights_and_fits/` | Creative Commons Attribution-NonCommercial 4.0 International | Author-distributed program images, neural weights, predictor fits and related training-derived material. See [LICENSE-WEIGHTS](LICENSE-WEIGHTS). |

The figures under `weights_and_fits/figures/` include derived study data.
The source digests identify the data before public labels were applied.
The package contains processed tables and program images. Obtain source
recordings separately from their publishers under the respective terms.

## Source datasets

| Dataset | Upstream licence and credit |
| --- | --- |
| EARS | CC BY-NC 4.0. Credit to the EARS dataset authors. The linked repository gives the publication citation and attribution. [Dataset and citation](https://github.com/facebookresearch/ears_dataset) |
| VCTK 0.92 | CC BY 4.0. Credit to the University of Edinburgh Centre for Speech Technology Research and the corpus authors. [Corpus citation and rights](https://datashare.ed.ac.uk/items/30e7453c-9ea8-48b4-8e18-f96d0dc62928/full) |
| Hi-Fi TTS, OpenSLR 109 | CC BY 4.0. Credit to the Hi-Fi TTS dataset authors. [Dataset and citation](https://www.openslr.org/109/) |
| OpenSLR 70, Nigerian English | CC BY-SA 4.0. Credit to Google and the dataset contributors. [Dataset and licence](https://www.openslr.org/70/) |
| OpenSLR 83, English dialects of the British Isles | CC BY-SA 4.0. Credit to Google and the dataset contributors. [Dataset, citation and licence](https://www.openslr.org/83/) |
| OpenSLR 71, Chilean Spanish | CC BY-SA 4.0. Credit to Google and the dataset contributors. [Dataset, citation and licence](https://www.openslr.org/71/) |
| OpenSLR 72, Colombian Spanish | CC BY-SA 4.0. Credit to Google and the dataset contributors. [Dataset, citation and licence](https://www.openslr.org/72/) |

## External software

Scores of AP-BWE, VM-ASR, mdctGAN and NU-Wave 2 were computed by us with the official weights of
their authors. The package contains neither those weights nor their code.

The source audit identified no vendored third-party software. The checks use
the following separately installed dependencies under their upstream terms.

| Dependency | Upstream terms |
| --- | --- |
| Python | [Python Software Foundation licence](https://docs.python.org/3/license.html) |
| NumPy and SciPy | BSD 3-Clause. [NumPy](https://numpy.org/doc/stable/license.html), [SciPy](https://docs.scipy.org/doc/scipy/license.html) |
| Python SoundFile and libsndfile | BSD 3-Clause and LGPL-2.1-or-later, respectively. [SoundFile](https://github.com/bastibe/python-soundfile/blob/master/LICENSE), [libsndfile](https://github.com/libsndfile/libsndfile/blob/master/COPYING) |
| OpenSSL | Apache 2.0 for OpenSSL 3.x. [Upstream licence information](https://openssl-library.org/source/license/) |
| GNU Bash and GCC | GPLv3-or-later. The GCC runtime exception applies where indicated by GCC. [Bash](https://www.gnu.org/software/bash/), [GCC runtime exception](https://www.gnu.org/licenses/gcc-exception-3.1.html) |
