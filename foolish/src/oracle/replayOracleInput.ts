/* =============================================================================
 * Infinite Oracle - the paused decision, as an OracleJob (§5.1, §8.4)
 * =============================================================================
 * The position and the memory are the kernel's: the board the acting seat
 * decided on, masked as that seat saw it, and the public log before the move,
 * both written by web.wasm from the replay code itself
 * (c/src/replay_steps.h replay_steps_board_v6, replay_steps_memory_v6) and
 * handed to oracle.wasm unchanged. This file finds the decision under the
 * cursor and names the recorded move; it reads no byte of either.
 *
 * The Oracle does NOT get to see everyone's cards: it reasons from the acting
 * seat's view, so every card that seat could not see is hidden. Handing it the
 * exact hands a replay holds would not be a better analysis, it would be a
 * different game - one where the bot cheats.
 * ========================================================================== */

import { replayStepLogs, replayStepMaskedState } from '@sdk/ts/wasm/bots.ts';
import { ReplayFrame } from '../replay/frames';
import { REPLAY_ATOM_ATTACK, REPLAY_ATOM_COVER, REPLAY_ATOM_PASS, REPLAY_ATOM_PICKUP, REPLAY_ATOM_GOOD, REPLAY_ATOM_ROUND_END } from '@sdk/ts/gen/kernel_consts.bots.ts';
import { OracleJob, oracleCardToken, canonicalMoveKey } from './types';

// The decisions octogen actually deliberates (derived steps excluded).
const ORACLE_DECISION_KINDS: ReadonlySet<number> = new Set([
    REPLAY_ATOM_ATTACK, REPLAY_ATOM_COVER, REPLAY_ATOM_PASS,
    REPLAY_ATOM_PICKUP, REPLAY_ATOM_GOOD, REPLAY_ATOM_ROUND_END,
]);

// A step's kind -> the move-type name a candidate row carries (oracleBridge.ts MOVE_NAME).
const KIND_TO_MTYPE: Record<number, string> = {
    [REPLAY_ATOM_ATTACK]: 'attack',
    [REPLAY_ATOM_COVER]: 'cover',
    [REPLAY_ATOM_PASS]: 'pass',
    [REPLAY_ATOM_PICKUP]: 'pickup',
    [REPLAY_ATOM_GOOD]: 'good',
    [REPLAY_ATOM_ROUND_END]: 'good',   // the closer's (see decider)
};

/** Whose decision a step is: its actor, or the seat whose good closed the bout. */
const decider = (f: ReplayFrame): number | null => f.kind === REPLAY_ATOM_ROUND_END ? f.closer : f.seat;

/** The decision step under the cursor: the nearest decision at or before the
 *  paused step. Returns null when none exists (Oracle button disabled).
 *  A multi-cover is ONE step by the time it gets here - buildReplayFrames
 *  merges the run the wire split - so there is nothing to group again. */
export function findDecisionIndex(frames: ReplayFrame[], stepIdx: number): number | null {
    for (let j = Math.min(stepIdx, frames.length - 1); j >= 1; j--) {
        if (decider(frames[j]) !== null && ORACLE_DECISION_KINDS.has(frames[j].kind)) return j;
    }
    return null;
}

/** Canonical key + human label of the move recorded at step `j`. */
function recordedMove(frames: ReplayFrame[], j: number, trump: number): { key: string; label: string } {
    const frame = frames[j];
    const type = KIND_TO_MTYPE[frame.kind] ?? 'wait';
    // THE KERNEL SAYS HOW MANY CARDS THE MOVE NAMED (replay_steps.h, the step
    // index's third byte). A step's cards are not always its move's: a pickup
    // carries the pile it swept, which nobody chose. Slicing to the kernel's
    // count is what stops this side inventing a second answer to a question the
    // kernel already answers for octogen's rows - they disagreed about pickup,
    // and every recorded pickup read as "not considered" because of it.
    // A cover names its pairs; everything else names the cards the kernel counted.
    const cards: string[] = [];
    const targets: string[] = [];
    if (type === 'cover' && frame.pairs?.length) {
        for (const p of frame.pairs) {
            cards.push(oracleCardToken(p.card, trump));
            targets.push(oracleCardToken(p.target, trump));
        }
    } else {
        for (const c of frame.cards.slice(0, frame.named)) cards.push(oracleCardToken(c, trump));
        if (frame.named > 0 && frame.target) targets.push(oracleCardToken(frame.target, trump));
    }
    const key = canonicalMoveKey(type, cards, targets);
    let label: string;
    if (type === 'cover') {
        // The same arrow the candidate rows draw (OracleOverlay moveTitleText):
        // it is a cell on the 15-segment array, where "->" is a dash and a '>'
        // the font has no glyph for, so the header fell out to plain text for
        // two characters in the middle of a readout.
        label = `cover ${cards.map((c, k) => `${c}→${targets[k] ?? '?'}`).join(' ')}`;
    } else if (type === 'pickup') label = 'pickup';
    else if (type === 'good') label = 'good';
    else label = `${type} ${cards.join(' ')}`.trim();
    return { key, label };
}

/**
 * Assemble the analysis job for the decision under the cursor, or null when no
 * decision exists at/before it, or the kernel cannot vouch for its memory (a
 * good, or a move whose log record does not pair with it). `code` is the replay
 * code the frames were built from; `gameId` seeds the decisionId (§5.1).
 */
export function buildOracleJob(
    frames: ReplayFrame[],
    code: Uint8Array,
    stepIdx: number,
    memoryOn: boolean,
    gameId: string,
): OracleJob | null {
    const j = findDecisionIndex(frames, stepIdx);
    if (j == null || j < 1) return null;          // step 0 is the deal; j >= 1
    const move = frames[j];
    const pre = frames[j - 1].game;               // the board the move was made on
    const seat = decider(move);
    if (seat == null) return null;

    // The KERNEL's step, not this array's index: a merged cover run makes them
    // differ (buildReplayFrames mergeCoverRuns), and both of these address the
    // wire. The run's FIRST wire step is the one the move was decided on.
    const wireStep = move.step;
    const state = replayStepMaskedState(code, wireStep, seat);
    if (!state) return null;
    const logsWire = memoryOn ? replayStepLogs(code, wireStep) : new Uint8Array(0);
    if (!logsWire) return null;

    const rec = recordedMove(frames, j, pre.powerSuit);
    return {
        decisionId: `${gameId}:${j}:${memoryOn ? 1 : 0}`,
        seat,
        memoryOn,
        state,
        logsWire,
        powerSuit: pre.powerSuit,
        recordedKey: rec.key,
        recordedLabel: rec.label,
        numPlayers: pre.seats.length,
        deckAlive: pre.deckCount > 0 || pre.hasFlipped,
        // The position is the engine's own, never a guess (see the header).
        approx: false,
        eliminations: pre.elimination.length,
    };
}
