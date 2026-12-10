#!/usr/bin/env python
"""Use the actual vLLM CLI with a multiprocessing-safe entrypoint."""
if __name__ == "__main__":
    import sys
    from vllm.entrypoints.cli.main import main
    sys.exit(main())

