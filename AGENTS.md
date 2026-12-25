Commit early and often in logical units. Amend related unpushed work rather than creating fixup commits. Never amend pushed commits.

Just push to main. Once you're reasonably certain that a task is done, just push it without explicit approval.

Whenever display code changes, run `python3 -m unittest` and `python3 build_homepage.py` before pushing. Visually inspect the rendered homepage.html in a browser or screenshot for clipped or overlapping text, button alignment, and LED placement. Keep generated HTML out of Git.
