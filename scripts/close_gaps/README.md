# close_gaps

Freerouting levels off with a few connections open. This tool starts from its best result and closes them: it searches a path on a 0.1 mm grid, rips up the tracks in the way and routes those again. It also simulates the ground pour and joins the pieces the tracks cut off.

From `scripts/`, with the unrouted board and the router's `board.ses` in `build/`:

```
g++ -O3 -march=native -std=c++17 -o build/close_gaps close_gaps/close_gaps.cpp
python3 close_gaps/export_tracks.py build build/in.txt
build/close_gaps build/in.txt build/out.txt 1 80      # seed, seconds; run several seeds in parallel
python3 close_gaps/import_tracks.py build/out.txt build
python3 route.py - && python3 check_pcb.py
```

The last lines of its output must say `best 0` and `islands left 0`. If they do not, try other seeds, or run it again from its own result.
