"""python -m myohemi.bench run <controller.py> ...          (design A, bench.runner)
python -m myohemi.bench run-dynamic <controller.py> ...  (design B, bench.dynamic)"""
import sys

if len(sys.argv) > 1 and sys.argv[1] == "run-dynamic":
    from myohemi.bench.dynamic import main
    main(sys.argv[2:])
else:
    from myohemi.bench.runner import main
    main()
