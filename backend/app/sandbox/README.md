# sandbox

Runs player code safely.

## Interface

- `Sandbox.run(code, function, inputs)`: returns a future with one result per input, and anything printed. If the sandbox is slow or broken, every input gets an error instead, so the match can carry on
- `Sandbox.close()`

## What it hides

Talking to the separate sandbox service, queues, timeouts and crashes. Player code never runs in this process, and correct answers are never sent out.

Built in ticket 04.
