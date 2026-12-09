'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const os = require('node:os');
const path = require('node:path');

const { BackendManager } = require('../src/execution/backend-manager');
const { NativeLocalBackend } = require('../src/execution/native-local-backend');
const { EvidenceStore } = require('../src/evidence/evidence-store');

test('native backend inventories files without executing project code', async () => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'aurashield-native-'));
  try {
    await fs.writeFile(path.join(root, 'hello.txt'), 'safe');
    const backend = new NativeLocalBackend();
    const result = await backend.inspectWorkspace(root);
    assert.equal(result.status, 'PASS');
    assert.equal(result.totals.files, 1);
    assert.equal(result.files[0].path, 'hello.txt');
    assert.deepEqual(await backend.preflight({ executesProjectCode: true }), {
      ok: false, reason: 'native-local-backend-does-not-execute-project-code'
    });
  } finally {
    await fs.rm(root, { recursive: true, force: true });
  }
});

test('native backend rejects symlinks', async () => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'aurashield-symlink-'));
  const outside = path.join(os.tmpdir(), `aurashield-outside-${process.pid}`);
  try {
    await fs.writeFile(outside, 'outside');
    await fs.symlink(outside, path.join(root, 'link'));
    await assert.rejects(() => new NativeLocalBackend().inspectWorkspace(root), /symlink rejected/);
  } finally {
    await fs.rm(root, { recursive: true, force: true });
    await fs.rm(outside, { force: true });
  }
});

test('backend manager selects native only for compatible approved task', async () => {
  const native = new NativeLocalBackend();
  const manager = new BackendManager([native]);
  const selected = await manager.select({
    requiredCapabilities: ['source-inventory'],
    trustLevel: 'trusted',
    executesProjectCode: false
  });
  assert.equal(selected.status, 'SELECTED');
  assert.equal(selected.backendId, 'native-local');

  const blocked = await manager.select({
    requiredCapabilities: ['container-execution'],
    trustLevel: 'trusted',
    executesProjectCode: true,
    approved: true
  });
  assert.equal(blocked.status, 'BLOCKED');
});

test('backend manager does not execute project code without explicit approval', async () => {
  const fake = {
    id: 'test-backend',
    async probe() { return { state: 'AVAILABLE', capabilities: ['unit-test-execution'] }; },
    async preflight() { return { ok: true }; }
  };
  const manager = new BackendManager([fake]);
  const result = await manager.select({
    requiredCapabilities: ['unit-test-execution'],
    preferredBackends: ['test-backend'],
    trustLevel: 'trusted',
    executesProjectCode: true,
    approved: false
  });
  assert.equal(result.status, 'BLOCKED');
});

test('evidence store appends a verifiable hash chain', async () => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'aurashield-evidence-'));
  try {
    const store = new EvidenceStore(path.join(root, 'evidence', 'events.jsonl'));
    await store.append({ type: 'inspection.completed', status: 'PASS', projectId: 'demo' });
    await store.append({ type: 'test.blocked', status: 'BLOCKED', reason: 'docker-unavailable' });
    const result = await store.verify();
    assert.equal(result.ok, true);
    assert.equal(result.records, 2);
  } finally {
    await fs.rm(root, { recursive: true, force: true });
  }
});

test('evidence store rejects likely secret-bearing records', async () => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'aurashield-evidence-secret-'));
  try {
    const store = new EvidenceStore(path.join(root, 'events.jsonl'));
    await assert.rejects(() => store.append({ type: 'test', access_token: 'do-not-store' }), /secret field rejected/);
  } finally {
    await fs.rm(root, { recursive: true, force: true });
  }
});


const { normalizeTaskResult, aggregateTaskResults } = require('../src/execution/task-result');

test('task results require explicit verification before PASS', () => {
  assert.throws(() => normalizeTaskResult({
    taskId: 'unit-tests', projectId: 'demo', status: 'PASS'
  }), /verified=true/);
  const passed = normalizeTaskResult({
    taskId: 'unit-tests', projectId: 'demo', status: 'PASS', verified: true
  });
  assert.equal(passed.verified, true);
});

test('BLOCKED tasks require a reason and remain blocked in aggregation', () => {
  assert.throws(() => normalizeTaskResult({
    taskId: 'container-tests', projectId: 'demo', status: 'BLOCKED'
  }), /require a reason/);
  const summary = aggregateTaskResults([
    { taskId: 'inventory', projectId: 'demo', status: 'PASS', verified: true },
    { taskId: 'container-tests', projectId: 'demo', status: 'BLOCKED', reason: 'docker-unavailable' }
  ]);
  assert.equal(summary.status, 'BLOCKED');
  assert.equal(summary.verified, false);
  assert.equal(summary.counts.PASS, 1);
  assert.equal(summary.counts.BLOCKED, 1);
});

test('a failing task dominates blocked or not-run tasks', () => {
  const summary = aggregateTaskResults([
    { taskId: 'lint', projectId: 'demo', status: 'FAIL' },
    { taskId: 'container', projectId: 'demo', status: 'BLOCKED', reason: 'runtime-unavailable' },
    { taskId: 'integration', projectId: 'demo', status: 'NOT_RUN' }
  ]);
  assert.equal(summary.status, 'FAIL');
  assert.equal(summary.verified, false);
});

test('empty aggregate is NOT_RUN, never PASS', () => {
  const summary = aggregateTaskResults([]);
  assert.equal(summary.status, 'NOT_RUN');
  assert.equal(summary.verified, false);
});
