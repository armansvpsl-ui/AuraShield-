/**
 * Deterministic execution backend selection.
 * This module probes capabilities only; it never executes project code.
 */
'use strict';

const VALID_STATES = new Set(['AVAILABLE', 'UNAVAILABLE', 'UNKNOWN']);

function normalizeProbe(probe) {
  if (!probe || typeof probe !== 'object') throw new TypeError('probe result must be an object');
  if (!VALID_STATES.has(probe.state)) throw new TypeError('invalid capability state');
  return Object.freeze({
    state: probe.state,
    capabilities: Object.freeze([...(probe.capabilities || [])].sort()),
    details: probe.details || null
  });
}

class BackendManager {
  constructor(adapters = []) {
    this.adapters = new Map();
    for (const adapter of adapters) {
      if (!adapter || typeof adapter.id !== 'string' || !adapter.id) throw new TypeError('adapter.id is required');
      if (this.adapters.has(adapter.id)) throw new Error(`duplicate backend: ${adapter.id}`);
      if (typeof adapter.probe !== 'function' || typeof adapter.preflight !== 'function') {
        throw new TypeError(`backend ${adapter.id} must implement probe() and preflight()`);
      }
      this.adapters.set(adapter.id, adapter);
    }
  }

  async inspectCapabilities() {
    const results = {};
    for (const [id, adapter] of [...this.adapters.entries()].sort(([a], [b]) => a.localeCompare(b))) {
      try {
        results[id] = normalizeProbe(await adapter.probe());
      } catch (error) {
        results[id] = normalizeProbe({ state: 'UNKNOWN', capabilities: [], details: String(error.message || error) });
      }
    }
    return Object.freeze(results);
  }

  async select(taskProfile) {
    if (!taskProfile || !Array.isArray(taskProfile.requiredCapabilities)) {
      throw new TypeError('taskProfile.requiredCapabilities must be an array');
    }
    const required = new Set(taskProfile.requiredCapabilities);
    const trust = taskProfile.trustLevel || 'untrusted';
    const approved = taskProfile.approved === true;
    const candidates = taskProfile.preferredBackends || ['native-local', 'docker', 'vm-sandbox'];

    for (const id of candidates) {
      const adapter = this.adapters.get(id);
      if (!adapter) continue;
      const probe = normalizeProbe(await adapter.probe().catch(error => ({
        state: 'UNKNOWN', capabilities: [], details: String(error.message || error)
      })));
      if (probe.state !== 'AVAILABLE') continue;
      if ([...required].some(capability => !probe.capabilities.includes(capability))) continue;

      // Native local is intentionally limited to trusted/read-only checks.
      if (id === 'native-local' && trust !== 'trusted' && taskProfile.executesProjectCode === true) continue;
      if (taskProfile.executesProjectCode === true && !approved) continue;

      const preflight = await adapter.preflight(taskProfile);
      if (!preflight || preflight.ok !== true) continue;
      return Object.freeze({ status: 'SELECTED', backendId: id, capabilities: probe.capabilities });
    }

    return Object.freeze({
      status: 'BLOCKED',
      reason: 'NO_BACKEND_SATISFIES_TASK_PROFILE',
      requiredCapabilities: [...required].sort(),
      attemptedBackends: [...candidates]
    });
  }
}

module.exports = { BackendManager, normalizeProbe };
