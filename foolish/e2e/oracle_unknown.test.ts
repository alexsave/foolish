/* =============================================================================
 * Infinite Oracle - solved means every row is proven
 * =============================================================================
 * In a two-player endgame with the deck empty, the exact probe proves some
 * rows and leaves others '?'. The panel used to say "Exact (solved)" as soon
 * as ONE row was proven, and the run stopped there, so a '?' row was never
 * scored. And when octogen's own win hunt found a win it stopped before the
 * Monte Carlo, so in those positions no row was ever scored at all.
 *
 * The '?' is not a budget problem. The probe stops at the solver's 48-ply cap
 * (c/src/cordite_sim.c CD_SIM_SOLVE_MAX_DEPTH): these endgames contain cycles,
 * because a pickup gives the cards back, so a line can run past any cap
 * (c/ENDGAME_CYCLES.md). A larger budget does not change one of them.
 *
 * So: solved is the kernel's call (c/src/oracle_rank.c `solved`, every row
 * proven), and until then the Oracle keeps scoring the rows it could not prove
 * (c/src/octogen_strategy.c og_ex_every_move_proven). Both are held here on
 * real games, found by a seeded search rather than pinned to a step, so a bot
 * change cannot leave this file pointing at nothing.
 * ========================================================================== */

import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

import { gunzip } from '../sdk/ts/wasm/gunzip.ts';
import { buildReplayFrames } from '../src/replay/frames.ts';
import { buildOracleJob, findDecisionIndex } from '../src/oracle/replayOracleInput.ts';
import { OracleInstance } from '../src/oracle/oracleBridge.ts';
import { OracleAccumulator } from '../src/oracle/accumulator.ts';
import { ORACLE_KNOBS, type OracleJob, type OracleRecord } from '../src/oracle/types.ts';
import { playBotTable, seedBytes } from './helpers/bot_table.ts';

const ORACLE_BYTES = gunzip(new Uint8Array(readFileSync('public/oracle.wasm.gz')));
const proven = (v: string) => v === 'win' || v === 'loss' || v === 'draw';

interface Found { job: OracleJob; record: OracleRecord; at: string }

/** Every two-player deck-empty decision of seeds 0..`seeds` with its first
 *  batch, where `want` holds of it. */
async function search(inst: OracleInstance, want: (r: OracleRecord) => boolean, seeds = 6): Promise<Found[]> {
    const out: Found[] = [];
    for (let s = 0; s < seeds; s++) {
        const code = playBotTable(['handwritten', 'handwritten'], seedBytes(2, s)).code;
        const frames = buildReplayFrames(code, 'g', null);
        for (let j = 1; j < frames.length; j++) {
            if (findDecisionIndex(frames, j) !== j) continue;
            const pre = frames[j - 1].game;
            if (pre.deckCount > 0 || pre.hasFlipped) continue;
            const job = buildOracleJob(frames, code, j, true, `2p-${s}`);
            if (!job) continue;
            inst.setKnobs({ ...ORACLE_KNOBS, w1: 8 });
            const r = inst.analyzeOnce(job, 0x5eed + j);
            if ('record' in r && r.record.solver.applied && want(r.record)) out.push({ job, record: r.record, at: `seed ${s} step ${j}` });
        }
    }
    return out;
}

test('a proven row beside a \'?\' is not solved, and the \'?\' row is still scored', async () => {
    const inst = new OracleInstance();
    await inst.init(ORACLE_BYTES);
    // The hardest shape: the probe proved a WIN, which is where octogen's win
    // hunt used to stop before sampling anything.
    const found = await search(inst, (rec) => rec.candidates.some((c) => c.verdict === 'win')
        && rec.candidates.some((c) => c.verdict === 'unknown'));
    assert.ok(found.length >= 3, `two-player endgames that prove a win and leave a row unknown: ${found.length}`);
    let scored = 0;
    for (const { job, record, at } of found) {
        const acc = new OracleAccumulator({ table: job, recordedKey: job.recordedKey, ranker: inst });
        acc.add(record);
        assert.ok(acc.hasWinLoss(), `${at}: a row is proven`);
        assert.ok(!acc.solved(), `${at}: but a '?' row is left, so it is not solved`);
        for (const c of record.candidates.filter((x) => x.verdict === 'unknown')) {
            assert.ok(c.nsim > 0 && c.score !== null, `${at}: the '?' row ${c.label} is scored by the Monte Carlo (nsim ${c.nsim})`);
            scored++;
        }
    }

    const { job, record, at } = found[0];
    const acc = new OracleAccumulator({ table: job, recordedKey: job.recordedKey, ranker: inst });
    acc.add(record);

    // The next batch has the probe defused, as the worker does once it ran: the
    // verdicts stay, and the '?' rows keep gaining worlds.
    const before = new Map(acc.candidates(true).map((c) => [c.key, c]));
    inst.setKnobs({ ...ORACLE_KNOBS, w1: 8, solveBudget: 0 });
    const next = inst.analyzeOnce(job, 0x5eed + 1);
    assert.ok('record' in next, `${at}: the second batch answers`);
    acc.add((next as { record: OracleRecord }).record);
    for (const c of acc.candidates(true)) {
        const was = before.get(c.key);
        if (!was) continue;
        assert.equal(c.verdict, was.verdict, `${at}: ${c.label} keeps its verdict`);
        if (c.verdict === 'unknown') assert.ok(c.n > was.n, `${at}: ${c.label} gains worlds (${was.n} -> ${c.n})`);
    }
    assert.ok(!acc.solved(), `${at}: still not solved`);
    console.log(`  ${found.length} positions, ${scored} '?' rows scored beside their proven ones`);
});

test('a board the solver proves row by row is solved', async () => {
    const inst = new OracleInstance();
    await inst.init(ORACLE_BYTES);
    const found = await search(inst, (rec) => rec.candidates.length > 1 && rec.candidates.every((c) => proven(c.verdict)));
    assert.ok(found.length > 0, 'some two-player endgame is proven row by row');
    for (const { job, record, at } of found) {
        const acc = new OracleAccumulator({ table: job, recordedKey: job.recordedKey, ranker: inst });
        acc.add(record);
        assert.ok(acc.solved(), `${at}: every row proven is solved`);
    }
});
