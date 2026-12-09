/**
 * Canonical task-result semantics for Inspector runs.
 * Missing capability or execution is never silently promoted to PASS.
 */
'use strict';

const STATUSES = Object.freeze(['PASS', 'FAIL', 'BLOCKED', 'NOT_RUN', 'CANCELLED']);
const STATUS_SET = new Set(STATUSES);

function requiredText(value, field) {
  if (typeof value !== 'string' || value.trim() === '') {
    throw new TypeError(`${field} must be a non-empty string`);
  }
  return value.trim();
}

function normalizeTaskResult(input) {
  if (!input || typeof input !== 'object' || Array.isArray(input)) {
    throw new TypeError('task result must be an object');
  }
  const status = input.status;
  if (!STATUS_SET.has(status)) throw new TypeError('invalid task result status');

  const result = {
    taskId: requiredText(input.taskId, 'taskId'),
    projectId: requiredText(input.projectId, 'projectId'),
    status,
    summary: typeof input.summary === 'string' ? input.summary : '',
    startedAt: input.startedAt || null,
    finishedAt: input.finishedAt || null,
    reason: input.reason || null,
    backendId: input.backendId || null,
    evidenceRefs: Array.isArray(input.evidenceRefs) ? [...input.evidenceRefs] : []
  };

  for (const field of ['startedAt', 'finishedAt']) {
    if (result[field] !== null && (typeof result[field] !== 'string' || Number.isNaN(Date.parse(result[field])))) {
      throw new TypeError(`${field} must be a valid date string or null`);
    }
  }
  if (status === 'BLOCKED' && !result.reason) {
    throw new TypeError('BLOCKED results require a reason');
  }
  if (status === 'PASS' && input.verified !== true) {
    throw new TypeError('PASS requires verified=true');
  }
  result.verified = status === 'PASS';
  return Object.freeze(result);
}

function aggregateTaskResults(results) {
  if (!Array.isArray(results)) throw new TypeError('results must be an array');
  const normalized = results.map(normalizeTaskResult);
  const counts = Object.fromEntries(STATUSES.map(status => [status, 0]));
  for (const result of normalized) counts[result.status] += 1;

  let status = 'NOT_RUN';
  if (normalized.length > 0) {
    if (counts.FAIL) status = 'FAIL';
    else if (counts.BLOCKED) status = 'BLOCKED';
    else if (counts.CANCELLED) status = 'CANCELLED';
    else if (counts.NOT_RUN) status = 'NOT_RUN';
    else status = 'PASS';
  }
  return Object.freeze({
    status,
    verified: status === 'PASS',
    total: normalized.length,
    counts: Object.freeze(counts),
    results: Object.freeze(normalized)
  });
}

module.exports = { STATUSES, normalizeTaskResult, aggregateTaskResults };
