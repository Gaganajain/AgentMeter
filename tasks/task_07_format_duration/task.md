# Format a duration

In `duration.py`, write the function `format_duration(seconds)`.

It receives a whole number of seconds and returns readable text:

- Use the units `h`, `m` and `s`, with a space between the parts: `3725` gives `1h 2m 5s`
- Leave out parts that are zero: `3600` gives `1h`, `3605` gives `1h 5s`
- `0` gives `0s`
- There are no days: `90000` gives `25h`
- Negative numbers get one minus sign in front: `-65` gives `-1m 5s`
