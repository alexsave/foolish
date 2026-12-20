/* =============================================================================
 * Infinite Oracle - main-thread controller (§8.7)
 * Lazily fetches oracle.wasm.gz, spawns the worker fleet, merges their batch
 * streams into running per-candidate estimates, drives convergence, and
 * publishes throttled snapshots to the overlay. Owns lifecycle: a new job
 * cancels the prior run (run-generation counter drops stale batches); dispose
 * terminates the fleet. StrictMode-safe.
 * ========================================================================== */

import { gunzip } from '@sdk/ts/wasm/gunzip.ts';
import { OracleAccumulator } from './accumulator';
import { OracleInstance } from './oracleBridge';
import {
    OracleJob, OracleSnapshot, OracleStatus, WorkerToMain,
    oracleWorkerCount, ORACLE_HARD_CAP_MS, ORACLE_MIN_FOCUS_MS, ORACLE_PUBLISH_MS,
} from './types';

const ORACLE_WASM_URL = '/oracle.wasm.gz';
type Subscriber = (s: OracleSnapshot) => void;

// Coalesce publishes to one per animation frame, and no more than one per
// ORACLE_PUBLISH_MS: 8 workers post batches far faster than React should
// render, so a rAF loop collapses every batch that landed since the last frame
// into a single re-render (never a setState per worker message) - and the
// interval on top of it stops the panel repainting at display rate to move an
// error bar by a sub-pixel amount. The rAF stays underneath the interval so a
// publish still lands on a frame boundary rather than mid-composite.
const raf: (cb: () => void) => number =
    typeof requestAnimationFrame !== 'undefined'
        ? (cb) => requestAnimationFrame(() => cb())
        : (cb) => setTimeout(cb, 16) as unknown as number;
const now: () => number =
    typeof performance !== 'undefined' && typeof performance.now === 'function'
        ? () => performance.now()
        : () => Date.now();
const cancelRaf: (id: number) => void =
    typeof cancelAnimationFrame !== 'undefined'
        ? (id) => cancelAnimationFrame(id)
        : (id) => clearTimeout(id as unknown as ReturnType<typeof setTimeout>);

export class OracleController {
    private workers: Worker[] = [];
    private bytes: Uint8Array | null = null;
    /** A main-thread instance of the same module, for the kernel's ranking of
     *  the merged rows (c/src/oracle_rank.c); it never deliberates. */
    private ranker: OracleInstance | null = null;
    private loadPromise: Promise<void> | null = null;
    private ready = false;

    private gen = 0;                     // run generation; stale messages dropped
    private job: OracleJob | null = null;
    private acc: OracleAccumulator | null = null;
    private status: OracleStatus = 'idle';
    private error?: string;
    private startMs = 0;
    private rafId: number | null = null;
    private dirty = false;
    private lastFlushMs = 0;             // monotonic; paces the coalesced stream

    private subs = new Set<Subscriber>();

    subscribe(cb: Subscriber): () => void {
        this.subs.add(cb);
        if (this.job) cb(this.snapshot());
        return () => { this.subs.delete(cb); };
    }

    /** Fetch + gunzip + spawn + init the fleet (once). Throws on any failure so
     *  the overlay can render oracle_unavailable (§9.6). */
    private async ensureLoaded(): Promise<void> {
        if (this.ready) return;
        if (!this.loadPromise) this.loadPromise = this.load();
        await this.loadPromise;
    }

    private async load(): Promise<void> {
        const resp = await fetch(ORACLE_WASM_URL);
        if (!resp.ok) throw new Error(`oracle fetch ${resp.status}`);
        const gz = new Uint8Array(await resp.arrayBuffer());
        this.bytes = gunzip(gz);
        const ranker = new OracleInstance();
        await ranker.init(this.bytes);
        this.ranker = ranker;

        const n = oracleWorkerCount();
        const readies: Promise<void>[] = [];
        for (let i = 0; i < n; i++) {
            const w = new Worker(new URL('./oracleWorker.ts', import.meta.url), { type: 'module' });
            w.onmessage = (e: MessageEvent<WorkerToMain>) => this.onMessage(e.data);
            const ready = new Promise<void>((resolve) => {
                const onReady = (e: MessageEvent<WorkerToMain>) => {
                    if (e.data.t === 'ready') { w.removeEventListener('message', onReady); resolve(); }
                };
                w.addEventListener('message', onReady);
            });
            w.postMessage({ t: 'init', bytes: this.bytes });
            this.workers.push(w);
            readies.push(ready);
        }
        await Promise.all(readies);
        this.ready = true;
    }

    /** Begin analyzing `job`. Cancels any prior run. */
    async start(job: OracleJob): Promise<void> {
        this.gen++;
        const gen = this.gen;
        this.job = job;
        this.acc = null;    // made once the module (and its ranking) is loaded
        this.error = undefined;
        this.startMs = Date.now();
        this.status = 'loading';
        this.publish(true);

        try {
            await this.ensureLoaded();
        } catch (err) {
            if (gen !== this.gen) return;
            this.status = 'error';
            this.error = err instanceof Error ? err.message : String(err);
            this.publish(true);
            return;
        }
        if (gen !== this.gen) return;      // superseded while loading

        this.acc = new OracleAccumulator({ table: job, recordedKey: job.recordedKey, ranker: this.ranker! });
        this.status = 'running';
        this.workers.forEach((w, i) =>
            w.postMessage({ t: 'analyze', job, seedSalt: (i * 0x9e3779b1 + 1) >>> 0, gen }));
        this.publish(true);
    }

    /** Cancel the current run; keep the fleet warm. */
    stopCurrent(): void {
        this.gen++;
        this.workers.forEach((w) => w.postMessage({ t: 'stop' }));
        if (this.status === 'running' || this.status === 'loading') this.status = 'idle';
    }

    /** Terminate the fleet (replay-screen unmount). */
    dispose(): void {
        this.gen++;
        this.workers.forEach((w) => w.terminate());
        this.workers = [];
        this.ready = false;
        this.ranker = null;
        this.loadPromise = null;
        if (this.rafId != null) { cancelRaf(this.rafId); this.rafId = null; }
        this.subs.clear();
    }

    private terminal(): boolean {
        return this.status === 'exact' || this.status === 'forced'
            || this.status === 'converged' || this.status === 'error';
    }

    private onMessage(m: WorkerToMain): void {
        if (m.t === 'ready') return;
        if (m.gen !== this.gen || !this.acc || this.terminal()) return;

        switch (m.t) {
            case 'batch': {
                this.acc.add(m.record);
                // Solved only when every row is proven; until then the rows
                // the solver could not prove are still being scored.
                if (this.acc.solved()) {
                    this.status = 'exact';
                    this.stopFleet();
                    this.publish(true);
                    break;
                }
                // convergence checkpoint (§8.7), held past the minimum focus
                // duration so the sharpening is perceptible on fast devices.
                const elapsed = Date.now() - this.startMs;
                if ((this.acc.converged() && elapsed >= ORACLE_MIN_FOCUS_MS) || elapsed >= ORACLE_HARD_CAP_MS) {
                    this.status = 'converged';
                    this.stopFleet();
                    this.publish(true);
                } else {
                    this.publish(false);
                }
                break;
            }
            case 'forced':
                this.status = 'forced';
                this.stopFleet();
                this.publish(true);
                break;
            case 'empty':
                // No answer - a decision with no deliberation (unexpected). Treat as
                // forced so the panel settles rather than spinning.
                this.status = 'forced';
                this.stopFleet();
                this.publish(true);
                break;
            case 'error':
                this.status = 'error';
                this.error = m.message;
                this.stopFleet();
                this.publish(true);
                break;
        }
    }

    private stopFleet(): void {
        this.workers.forEach((w) => w.postMessage({ t: 'stop' }));
    }

    private snapshot(): OracleSnapshot {
        const job = this.job!;
        const acc = this.acc;
        const exact = this.status === 'exact' || (!!acc && acc.hasWinLoss());
        const candidates = acc ? acc.candidates(exact) : [];
        const elapsedMs = this.startMs ? Date.now() - this.startMs : 0;
        const totalWorlds = acc ? acc.totalWorlds : 0;
        const worldsPerSec = elapsedMs > 0 ? Math.round((totalWorlds / elapsedMs) * 1000) : 0;
        return {
            decisionId: job.decisionId,
            status: this.status,
            regime: exact ? 'exact' : 'mc',
            candidates,
            totalWorlds,
            worldsPerSec,
            batches: acc ? acc.batches : 0,
            elapsedMs,
            memoryOn: job.memoryOn,
            seat: job.seat,
            recordedKey: job.recordedKey,
            recordedLabel: job.recordedLabel,
            recordedPresent: acc ? acc.hasKey(job.recordedKey) : false,
            approx: job.approx,
            deckAlive: job.deckAlive,
            numPlayers: job.numPlayers,
            belief: acc?.belief ? {
                pinned: acc.belief.pinned,
                voids: acc.belief.voids,
                floor: acc.belief.floor,
                poolCount: acc.belief.poolCount,
                hand: acc.beliefCtx?.hand ?? [],
                oppCounts: acc.beliefCtx?.oppCounts ?? [],
                table: acc.beliefCtx?.table ?? [],
                defender: acc.beliefCtx?.defender ?? -1,
                trump: acc.beliefCtx?.trump ?? -1,
            } : undefined,
            error: this.error,
        };
    }

    private flush(): void {
        this.dirty = false;
        this.lastFlushMs = now();
        const snap = this.snapshot();
        this.subs.forEach((cb) => cb(snap));
    }

    /** Ask for the next frame, and re-ask on any frame that arrives too soon
     *  after the last publish. Re-arming rather than sleeping on a timer keeps
     *  every publish on a frame boundary however long the interval is. */
    private armFrame(): void {
        this.rafId = raf(() => {
            this.rafId = null;
            if (!this.dirty) return;
            if (now() - this.lastFlushMs < ORACLE_PUBLISH_MS) { this.armFrame(); return; }
            this.flush();
        });
    }

    private publish(force: boolean): void {
        if (!this.job) return;
        if (force) {
            // A terminal snapshot, a new run, or an error: show it now. The
            // interval paces the stream, it must never delay its end.
            if (this.rafId != null) { cancelRaf(this.rafId); this.rafId = null; }
            this.flush();
            return;
        }
        // Coalesce: mark dirty and render on the next animation frame that is
        // at least ORACLE_PUBLISH_MS after the last one.
        this.dirty = true;
        if (this.rafId != null) return;
        this.armFrame();
    }
}
