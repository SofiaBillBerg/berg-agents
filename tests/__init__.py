"""The test package: one module per behaviour under test.

``__init__`` carries no tests of its own - it exists so the modules here
import as ``tests.<module>`` and a test never has to put this directory
on ``sys.path`` itself (which the older files in this tree did, and is
why two of them disagreed about where the repo root was).
"""
