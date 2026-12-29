import sys
if sys.version_info < (3,10):
    sys.exit("InferFit requires Python 3.10+")
from inferfit.cli import main
sys.exit(main())
