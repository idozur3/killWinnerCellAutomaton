import sys

from gui import run
import plotter   # bundled so the frozen exe can plot via "--plot"


def _run_plotter():
    # Re-dispatch as if plotter.py was called directly:  plotter <arg>
    sys.argv = ["plotter"] + sys.argv[2:]
    plotter.main()


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--plot":
        _run_plotter()
    else:
        run()
