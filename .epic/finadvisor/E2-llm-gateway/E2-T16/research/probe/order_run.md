Run of order_probe.py and workers_probe.py: copy the worktree backend/ (without .venv) into a new
folder under the session scratchpad, copy the two probe files into it, then

    cd <copy> && PYTHONPATH=<copy> <scratchpad>/copy/backend/.venv/bin/python order_probe.py

Raw output: order_output.txt and workers_output.txt in this folder.
