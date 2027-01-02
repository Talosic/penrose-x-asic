# Local protocol workbench

Run from the repository root with Python 3 and the existing compiler, optimizer,
assembler and protocol examples:

    python3 test/check_workbench.py
    python3 software/demo_server.py

Open http://127.0.0.1:8765 in a browser. No internet, dependencies or board
required. The server binds only to loopback. Select an example, edit its JSON
timing/pins/states, optionally enable graph sharing, compile, and download the
descriptor image, host records or graph certificate.

Suggested review: default two-mode graph (40 virtual states, 22 descriptors
after sharing); turn sharing off to see the capacity rejection. Then choose a
post-freeze contract and alter timings or bit order. The examples use the
existing Python compiler, not a browser reimplementation. Output is generated
live; nothing is transmitted to a physical board. A successful compiler result
does not imply a new program has been simulated or proved electrically correct.

The endpoint regression checks all available example compiles, real optimizer
output and invalid input rejection. The browser interface displays actual
compiler results and permits downloading the resulting JSON.
