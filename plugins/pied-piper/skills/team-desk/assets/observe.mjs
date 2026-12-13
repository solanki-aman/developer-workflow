const states = new Set(["loading", "partial", "success", "empty", "conflict", "denied", "error", "cancelled"]);
const label = /^[a-z][a-z0-9_]{0,47}$/i;

function shape(value) {
  if (value === null) return "null";
  if (Array.isArray(value)) return value.length ? "array" : "empty-array";
  return typeof value;
}

export function createObserver(schema, { enabled = false, limit = 100 } = {}) {
  const events = [];
  const observe = (operation, state, { status, body, elapsedMs } = {}) => {
    if (!enabled || events.length >= Math.min(100, limit)) return;
    try {
      if (!Object.hasOwn(schema, operation) || !label.test(operation) || !states.has(state)) return;
      const fields = {};
      for (const name of schema[operation]) {
        if (!label.test(name)) continue;
        fields[name] = body && Object.hasOwn(body, name) ? shape(body[name]) : "absent";
      }
      const timing = !Number.isFinite(elapsedMs) || elapsedMs < 0 ? "unknown" :
        elapsedMs < 200 ? "fast" : elapsedMs < 1000 ? "moderate" : "slow";
      const code = Number.isInteger(status) && status >= 100 && status <= 599 ? status : null;
      events.push({ operation, state, status: code, fields, timing });
    } catch {
      return;
    }
  };
  return { observe, drain: () => events.splice(0) };
}
