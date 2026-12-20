/* =============================================================================
 * Infinite Oracle - Worker entry: protocol + batch loop (§8.5, §8.6)
 * One oracle.wasm instance per worker (Mode A: instance fleet). Loops
 * import -> seed -> choose -> read the answer, posts each batch to the controller,
 * adapts OG_W1 to device speed, and honours the exact/forced/defuse stop rules.
 * Cancellation-safe: a new 'analyze' (or 'stop') bumps the generation and the
 * running loop exits at its next checkpoint.
 * ========================================================================== */

import { OracleInstance } from './oracleBridge';
import {
    MainToWorker, WorkerToMain, OracleJob, OracleKnobs, ORACLE_KNOBS,
    ORACLE_W1_MIN, ORACLE_W1_MAX,
    ORACLE_BATCH_FAST_MS, ORACLE_BATCH_SLOW_MS,
} from './types';

const ctx = self as unknown as {
    postMessage(m: WorkerToMain): void;
    onmessage: ((e: MessageEvent<MainToWorker>) => void) | null;
};

let inst: OracleInstance | null = null;
let activeGen = -1;          // the generation the fleet should currently run

const post = (m: WorkerToMain) => ctx.postMessage(m);

function cryptoU32(): number {
    const a = new Uint32Array(1);
    globalThis.crypto.getRandomValues(a);
    return a[0] >>> 0;
}

ctx.onmessage = (e: MessageEvent<MainToWorker>) => {
    const msg = e.data;
    if (msg.t === 'init') {
        inst = new OracleInstance();
        inst.init(msg.bytes).then(() => post({ t: 'ready' }));
    } else if (msg.t === 'analyze') {
        activeGen = msg.gen;
        void runLoop(msg.job, msg.seedSalt, msg.gen);
    } else if (msg.t === 'stop') {
        activeGen = -1;      // cancels any running loop at its next checkpoint
    }
};

async function runLoop(job: OracleJob, seedSalt: number, gen: number): Promise<void> {
    if (!inst) return;

    // Fresh crypto-seeded xorshift32 per run, offset by the worker index so the
    // fleet never shares a world stream. Never 0 (§8.5 step 5).
    let seedState = ((seedSalt ^ cryptoU32() ^ 0x9e3779b9) >>> 0) || 0x1234567;
    const nextSeed = () => {
        let x = seedState;
        x ^= x << 13; x ^= x >>> 17; x ^= x << 5;
        seedState = x >>> 0;
        return seedState || 1;
    };

    // ORACLE_KNOBS is racing OFF (uniform nsim per batch) and a batch of w1 + 1
    // worlds per candidate; this loop only ever moves w1 and the probe budget.
    let w1 = ORACLE_KNOBS.w1;
    let solveBudget = ORACLE_KNOBS.solveBudget;
    let knobsDirty = true;
    const knobs = (): OracleKnobs => ({ ...ORACLE_KNOBS, w1, solveBudget });

    while (activeGen === gen) {
        if (knobsDirty) { inst.setKnobs(knobs()); knobsDirty = false; }

        const seed = nextSeed();
        const t0 = performance.now();
        const res = inst.analyzeOnce(job, seed);
        const batchMs = performance.now() - t0;

        if ('error' in res) {
            if (res.error === 'empty') post({ t: 'empty', decisionId: job.decisionId, gen });
            else post({ t: 'error', decisionId: job.decisionId, gen, message: res.error });
            return;
        }

        const rec = res.record;
        post({ t: 'batch', decisionId: job.decisionId, record: rec, batchMs, gen });

        const solverApplied = !!(rec.solver && rec.solver.applied);
        const cands = rec.candidates || [];

        // 11a SOLVED is the controller's to call, on every batch it has merged
        // (OracleAccumulator.solved: every row proven). A proven row beside a
        // '?' is not solved, and this keeps batching so the '?' gets a score.
        // 11b FORCED - the batch sampled nothing (one move left, or every row
        // proven), so no later batch will either; stop after this one. The
        // controller has already called a proven board solved from its batch.
        const allZero = cands.length > 0 && cands.every((c) => (c.nsim || 0) === 0);
        if (allZero) { post({ t: 'forced', decisionId: job.decisionId, gen }); return; }
        // 11c DEFUSE - the probe ran. Its verdicts are the same on every batch
        // of this position (the accumulator keeps the first), and a row it left
        // unproven stays so at any budget (c/ENDGAME_CYCLES.md). So set the
        // probe budget to 0 (the kernel asks for it per probe), and later
        // batches are pure-MC-priced.
        if (solverApplied && solveBudget !== 0) { solveBudget = 0; knobsDirty = true; }

        // Adaptive batch sizing (§8.6): aim ~40 ms/batch.
        if (batchMs < ORACLE_BATCH_FAST_MS && w1 < ORACLE_W1_MAX) {
            w1 = Math.min(ORACLE_W1_MAX, w1 * 2); knobsDirty = true;
        } else if (batchMs > ORACLE_BATCH_SLOW_MS && w1 > ORACLE_W1_MIN) {
            w1 = Math.max(ORACLE_W1_MIN, Math.floor(w1 / 2)); knobsDirty = true;
        }

        // Yield so incoming stop/analyze messages are processed.
        await new Promise((r) => setTimeout(r, 0));
    }
}
