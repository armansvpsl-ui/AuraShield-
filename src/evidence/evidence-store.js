/**
 * Append-only, hash-chained JSONL evidence store.
 * Evidence is tamper-evident, not cryptographically authenticated against a privileged host.
 */
'use strict';

const fs = require('node:fs/promises');
const path = require('node:path');
const crypto = require('node:crypto');

const GENESIS = '0'.repeat(64);

function canonical(value) {
  if (Array.isArray(value)) return '[' + value.map(canonical).join(',') + ']';
  if (value && typeof value === 'object') {
    return '{' + Object.keys(value).sort().map(key => JSON.stringify(key) + ':' + canonical(value[key])).join(',') + '}';
  }
  return JSON.stringify(value);
}

function digest(value) {
  return crypto.createHash('sha256').update(canonical(value)).digest('hex');
}

class EvidenceStore {
  constructor(filePath) {
    if (!filePath) throw new TypeError('evidence file path is required');
    this.filePath = path.resolve(filePath);
    this.queue = Promise.resolve();
  }

  async readRecords() {
    let raw;
    try { raw = await fs.readFile(this.filePath, 'utf8'); }
    catch (error) { if (error.code === 'ENOENT') return []; throw error; }
    if (!raw) return [];
    const lines = raw.split('\n');
    if (lines[lines.length - 1] === '') lines.pop();
    return lines.map((line, index) => {
      try { return JSON.parse(line); }
      catch { throw new Error(`invalid evidence JSON at line ${index + 1}`); }
    });
  }

  async append(event) {
    const operation = this.queue.then(async () => {
      if (!event || typeof event !== 'object' || Array.isArray(event)) throw new TypeError('evidence event must be an object');
      const forbidden = /password|secret|token|authorization|private.?key/i;
      const serialized = JSON.stringify(event);
      if (forbidden.test(serialized)) throw new Error('potential secret field rejected from evidence');
      const records = await this.readRecords();
      const previousHash = records.length ? records[records.length - 1].hash : GENESIS;
      const body = {
        sequence: records.length + 1,
        previousHash,
        recordedAt: new Date().toISOString(),
        event
      };
      const record = { ...body, hash: digest(body) };
      await fs.mkdir(path.dirname(this.filePath), { recursive: true });
      await fs.appendFile(this.filePath, JSON.stringify(record) + '\n', { encoding: 'utf8', flag: 'a', mode: 0o600 });
      return Object.freeze(record);
    });
    this.queue = operation.catch(() => {});
    return operation;
  }

  async verify() {
    const records = await this.readRecords();
    let previousHash = GENESIS;
    for (let index = 0; index < records.length; index += 1) {
      const record = records[index];
      const { hash, ...body } = record;
      if (record.sequence !== index + 1 || record.previousHash !== previousHash || digest(body) !== hash) {
        return { ok: false, failedSequence: index + 1, records: records.length };
      }
      previousHash = hash;
    }
    return { ok: true, records: records.length, headHash: previousHash };
  }
}

module.exports = { EvidenceStore, GENESIS, digest };
