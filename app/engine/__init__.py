"""Turns authored pattern content into everything the UI renders.

Pattern modules describe steps as the Java files they change. The engine
accumulates those into full snapshots, diffs them, derives class diagrams from
the code, lays the diagrams out and resolves trace references, producing a
validated ``Pattern``.
"""
