/**
 * Conservative Native Local backend.
 * Provides inventory and read-only text inspection only. It does not execute project code.
 */
'use strict';

const fs = require('node:fs/promises');
const path = require('node:path');

const DEFAULT_LIMITS = Object.freeze({ maxFiles: 5000, maxFileBytes: 2_000_000, maxTotalBytes: 50_000_000 });

function inside(root, candidate) {
  const rel = path.relative(root, candidate);
  return rel === '' || (!rel.startsWith('..' + path.sep) && rel !== '..' && !path.isAbsolute(rel));
}

async function walk(root, current, limits, state, output) {
  const entries = await fs.readdir(current, { withFileTypes: true });
  entries.sort((a, b) => a.name.localeCompare(b.name));
  for (const entry of entries) {
    if (entry.name === '.git' || entry.name === 'node_modules' || entry.name === '.venv') continue;
    const absolute = path.resolve(current, entry.name);
    if (!inside(root, absolute)) throw new Error('workspace path escaped root');
    if (entry.isSymbolicLink()) throw new Error(`symlink rejected: ${path.relative(root, absolute)}`);
    if (entry.isDirectory()) {
      await walk(root, absolute, limits, state, output);
      continue;
    }
    if (!entry.isFile()) continue;
    const stat = await fs.stat(absolute);
    if (stat.size > limits.maxFileBytes) {
      output.push({ path: path.relative(root, absolute), status: 'SKIPPED_SIZE_LIMIT', sizeBytes: stat.size });
      continue;
    }
    state.files += 1;
    state.bytes += stat.size;
    if (state.files > limits.maxFiles || state.bytes > limits.maxTotalBytes) throw new Error('workspace inventory limit exceeded');
    output.push({ path: path.relative(root, absolute), status: 'INVENTORIED', sizeBytes: stat.size });
  }
}

class NativeLocalBackend {
  constructor(options = {}) {
    this.id = 'native-local';
    this.limits = { ...DEFAULT_LIMITS, ...(options.limits || {}) };
  }

  async probe() {
    return { state: 'AVAILABLE', capabilities: ['source-inventory', 'read-only-text-inspection', 'report-generation'] };
  }

  async preflight(taskProfile) {
    if (taskProfile && taskProfile.executesProjectCode === true) {
      return { ok: false, reason: 'native-local-backend-does-not-execute-project-code' };
    }
    return { ok: true };
  }

  async inspectWorkspace(workspacePath) {
    const root = await fs.realpath(workspacePath);
    const stat = await fs.stat(root);
    if (!stat.isDirectory()) throw new TypeError('workspace must be a directory');
    const files = [];
    const state = { files: 0, bytes: 0 };
    await walk(root, root, this.limits, state, files);
    return Object.freeze({
      status: 'PASS',
      backendId: this.id,
      files,
      totals: { files: state.files, bytes: state.bytes }
    });
  }
}

module.exports = { NativeLocalBackend, DEFAULT_LIMITS };
