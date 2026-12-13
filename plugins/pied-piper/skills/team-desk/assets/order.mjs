export function createOrderTrace() {
  const blocks = new Map();
  const trace = {
    arrivals: [], sent: [], received: [], revealed: [], announced: [], visual: [], reading: []
  };
  function ordinal(key) {
    if (!blocks.has(key)) throw new Error("Unknown block in frame");
    return blocks.get(key);
  }
  return {
    arrive(key) {
      if (key == null || trace.arrivals.length >= 200) throw new Error("Missing block or trace limit reached");
      if (!blocks.has(key)) blocks.set(key, blocks.size + 1);
      return trace.arrivals.push(ordinal(key));
    },
    sent: n => trace.sent.push(n),
    received: n => trace.received.push(n),
    announced: n => trace.announced.push(n),
    revealed(n, visual, reading) {
      const screen = visual.map(ordinal);
      const documentOrder = reading.map(ordinal);
      trace.revealed.push(n);
      trace.visual.push(screen);
      trace.reading.push(documentOrder);
    },
    snapshot: () => structuredClone(trace),
  };
}

export function orderedCommit() {
  let tail = Promise.resolve();
  return (prepare, commit) => {
    const ready = Promise.resolve().then(prepare).then(
      value => ({ ok: true, value }),
      error => ({ ok: false, error })
    );
    tail = tail.then(() => ready).then(commit);
    return tail;
  };
}
