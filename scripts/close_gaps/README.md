# close_gaps

Routes the 4-layer board. It searches a path on a 0.1 mm grid, rips up the tracks in the way and routes those again. It starts from the unrouted board, or from another router's `build/board.ses` if there is one (delete an old one first).

- Tracks go on F.Cu, In2.Cu and B.Cu. In1.Cu is the ground plane; GND is not routed here, because every ground pad has its own via to it.
- The pad pairs in `CRITICAL` (`placement_info.py`) come first and are then locked.
- When nothing is open, it routes each net again and keeps the result if it gets shorter or loses vias.

From `scripts/`, with the unrouted board of `gen_pcb.py` in `build/`:

```
g++ -O3 -march=native -std=c++17 -o build/close_gaps close_gaps/close_gaps.cpp
python3 close_gaps/export_tracks.py build build/in.txt
build/close_gaps build/in.txt build/out.txt 1 90 25   # seed, seconds to route, seconds to improve; run several seeds in parallel, each with its own output
python3 close_gaps/import_tracks.py build/out.txt build
python3 route.py - && python3 check_pcb.py
```

The output must say `best 0`. About four seeds in ten got there on this board; take the one with the fewest vias.
