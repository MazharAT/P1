'''her vil chi squard attack blive skrevet i kode, for at tjekke p-værdien
Chi-square steganalysis for 8-bit LSB replacement images.
vigtig påmindelse:
p-value er en upper-tail goodness-of-fit værdi for
pair-equalisation model, ikke en fuldt ud sandsynlighed for embedding er lavet på billedet'''

from pathlib import Path

import numpy as np
from PIL import Image
from scipy.stats import chi2