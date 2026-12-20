// MessageTurnController - the LOCAL half of an iMessage turn (design §5.1, §10).
//
// A turn in this game is not "make a move and it's the other player's turn":
// several seats can be legal at once (§5.1), so the model is *stage a chain*.
// This controller establishes a base game, lets my seat apply one or more legal
// actions locally, and seals the result into a payload the extension inserts as
// the next bubble - which the human, never the code, actually sends (§11.4).
//
// Two ways to start:
//   • continuation - I opened a bubble; adopt its chain and reply (the common case).
//   • genesis - I tapped New game; deal a fresh game where I am seat 0 (§5.2).
// Either way the base is re-establishable from bytes I hold (the parent payload,
// or the deal seed), which is what makes undo free: rebuild the base and replay
// the pending actions minus the undone one (§10) - there is no second copy of
// state to unwind.
//
// It decides NOTHING about rules: every legal-move set and every apply is the
// kernel's answer (via MessageKernel, the single actor over the static Game).
//
// …and since the lift, nothing about the TURN either. What may be staged, what
// an arriving chain does to a staged move, what a send means and what a read
// publishes are msg_wire.c's `msg_turn_*`, reached through TurnWire. What is
// left here is the part C cannot own - the suspension points. The awaits, the
// one-slot resident game, the order the assignments land in: those are Swift's,
// and every historical bug in this file was one of them rather than a wrong
// rule.

import Foundation
import SwiftUI

@MainActor
public final class MessageTurnController: ObservableObject {
    @Published public private(set) var view: GameView?
    /// THE MENU, as the kernel wrote it. This is the published one - every play
    /// the board makes is the kernel's answer over these bytes (PlayWire /
    /// fio_play_probe) - and `legal` below is nothing but its decode, so the
    /// rules that narrow it (the held settlement in `publish`) are applied to
    /// one value and cannot leave the two describing different menus.
    @Published public private(set) var legalPacked: Data = MoveWire.emptyMenu {
        didSet {
            legal = MoveWire.decode(legalPacked)
            // …and the menu AS A HUMAN MAY PLAY IT, off the same bytes and the
            // view `publish` assigned one line earlier. See `humanLegal`.
            humanLegal = PlayWire.humanMoves(menu: legalPacked, battles: view?.battles ?? [])
        }
    }

    /// The same menu decoded, for the callers that read moves rather than ask
    /// questions about a selection. Assigned ONLY by `legalPacked` above.
    @Published public private(set) var legal: [Move] = []

    /// THE MENU MINUS WHAT A HUMAN MAY NOT DO - the kernel's own narrowing
    /// (fio_play_human_menu): no `wait`, and no `good` while an attack is still
    /// uncovered. It is what `iCanAct` counts, because the raw menu ALWAYS
    /// offers good - a bot needs it to leave the eligible set - and a seat whose
    /// only offer is a good the board will not let it make is not a seat with a
    /// move. Assigned by `legalPacked` above, off the same bytes, so the two can
    /// never describe different menus.
    @Published public private(set) var humanLegal: [Move] = []
    /// ROUND 16 - seconds this seat must still wait before it may pick up; 0
    /// means now. The board hides Take while it is non-zero and `apply` refuses
    /// a pickup, so the owner's "guarded by the kernel, as well as by the UI"
    /// is one number read in two places. Counted down by `holdTicker`, which
    /// exists so the button can APPEAR on its own - a defender who is waiting is
    /// looking straight at it, and a UI that only updated on the next kernel
    /// call would leave them looking at nothing.
    @Published public private(set) var pickupHold: Int = 0
    @Published public private(set) var pending: [Move] = []
    @Published public private(set) var rejectTick = 0
    /// The reason the LAST move was rejected - an ENGINE_REJECT_* code
    /// (fio_last_reject), mapped to a human line by FStrings.rejectReason. Paired
    /// with `rejectTick`: the tick fires the toast, this says what it reads. 0
    /// (generic) for a non-kernel reject (e.g. a drop that hit no legal target).
    @Published public private(set) var lastRejectReason = 0
    /// False until `begin()` has established the base game once.
    @Published public private(set) var ready = false
    /// True immediately after `undo()` rebuilds the base minus the last
    /// pending action - set BEFORE `refresh()` so a `view` change caused by
    /// undo is distinguishable from a real bout end (note 10) the instant it
    /// happens. Reset at the start of every OTHER state-changing entry point
    /// (`begin`, `apply`), so it only ever describes the MOST RECENT change.
    public private(set) var lastChangeWasUndo = false

    /// notes 6/12 + round-2 #9: the animations to play when this bubble opens -
    /// the move THIS BUBBLE carries (its own atoms, by the round-16 bubble
    /// delta: `baseAtomsBefore`), as the KERNEL's own viewer-aware evwire stream
    /// (MessageKernel.lastMoveEvents -> fio_replay_last_events_packed).
    /// Resolved HERE in `begin()`, synchronously before the board's first
    /// paint, so the view can pre-hide every card this open will move.
    ///
    /// This REPLACES the old GameView-diff reconstruction (openReplayNewHandCards
    /// / openReplayFromLog / ReplayDelta's LOG_* slicing). That diff could not
    /// recover MY OWN drawn/picked-up cards - the replayed hand looks the same
    /// from the diff's side, and the raw LOG_* stream redacts them even from the
    /// holder - so a reopened pickup animated every OTHER seat's refill but never
    /// mine (the "self deal draw" bug). The kernel, replaying with my seat as the
    /// viewer, hands them over: my cards with real identities, opponents' as backs
    /// (nil in `GameEvent.cards`). Empty when there is nothing to animate. A
    /// genesis deal's "last move" is the deal itself, so this covers it too.
    @Published public private(set) var openReplayEvents: [GameEvent] = []
    /// ROUND 21: THE BOARD THIS BUBBLE FOUND - the committed state of the step
    /// immediately before `openReplayEvents` begins, or nil when there is none
    /// to be had (a genesis, the first move on a fresh deal, a chain whose step
    /// index does not line up - see `MessageKernel.lastMoveEventsWithPrior`).
    ///
    /// It exists for the ROLE MARKS, which are the one thing a replay cannot
    /// read off its own stream. Everything else a cold open needs is IN the
    /// stream: which cards move, where from, where to. But a mark's motion is
    /// the difference between two boards, and the earliest board the stream
    /// carries is already one move too late - an event's `state` is the table AS
    /// OF that step. So a bubble whose move was a `good` opened with the check
    /// already on the badge and nothing left to animate (the owner: "I don't see
    /// the sword to good transition. It started out already in GOOD").
    ///
    /// Only ever a SEED. Once the board is live its marks are advanced by what
    /// it watched happen, and this is not consulted again.
    @Published public private(set) var openReplayPriorState: GameView?
    /// THE BOARD A COLD OPEN'S MARKS ARE SEEDED FROM before its sequence runs:
    /// the prior board, or - when there is none - the stream's first board, which
    /// is what `runEventStream` falls back to as well. The board's first paint
    /// (`pendingRoles`) and the arming seed both read this, so the marks painted
    /// before the sequence are the marks the sequence starts from.
    ///
    /// The started bubble is why the fallback matters: its stream is the deal,
    /// there is no step before it, and reading the LIVE view instead put the real
    /// defender's shield up on the first paint, flipped it away as the deal began
    /// and flipped it back after (filmed on the rig, 4p) - the flicker the
    /// no-shield-until-the-trump rule exists to prevent. Behind `open.deal`.
    public var openReplaySeedState: GameView? {
        if let prior = openReplayPriorState { return prior }
        return OpenDeal.shows ? openReplayEvents.first?.state : nil
    }
    /// Every REAL card identity `openReplayEvents` moves onto the table or into
    /// my hand this open (attack/cover/pass placements, my own draws/pickups) -
    /// the set `MessageTableView.replayLastMoveOnOpen` pre-hides synchronously
    /// before the first paint, so a cover never renders already-landed for a beat
    /// (notes 6/12). Opponents' cards are nil (redacted) and need no hiding - they
    /// render as backs regardless.
    public var openReplayTouchedCardIds: Set<String> {
        var ids = Set<String>()
        for ev in openReplayEvents {
            for case let c? in ev.cards { ids.insert(c.identity) }
        }
        return ids
    }

    /// The pre-bout TABLE for a bout-ending open-replay (a pickup or discard),
    /// so the board can lay it out (invisibly) and measure each card's real slot
    /// - making the reopened sweep START from the cards laid out on the table and
    /// fly off it, exactly like watching it live. Without this the pre-bout table
    /// is never rendered on open (`view` is already the cleared board), so every
    /// swept card falls back to one shared board-centre point and they bunch into
    /// a "grouped up" clump before flying (the owner's screenshots). Empty for a
    /// non-bout-end replay (an attack/cover: those cards are still ON the table in
    /// `view`, so they measure themselves).
    ///
    /// Which board it comes off, and why a pickup can still fall back to one
    /// cell per card, is the kernel's business now - see PreTableWire.swift and
    /// c/src/anim_plan.h.
    public var openReplayPreBattles: [BattleView] {
        // The prior board goes in too - see `preBoutTable`. A single-action
        // pickup turn carries no earlier step of its own to read the real table
        // off, and this is the only place that table still exists.
        Self.preBoutTable(openReplayEvents, prior: openReplayPriorState)
    }

    /// The rule above, as a pure function of ANY event stream - and the
    /// kernel's answer since the lift (c/src/anim_plan.c's anim_pre_bout_table,
    /// through sdk/swift/PreTableWire.swift).
    ///
    /// ROUND 16 lifted it out of the property because the LIVE bout-end needs
    /// the same answer: when a cover ends the bout in the same kernel apply, the
    /// board's own prior view is the table WITHOUT that cover on it (the view
    /// went straight from "uncovered attack" to "empty"), so a sweep built from
    /// it shows a table missing the card the player just played. The kernel's
    /// stream is the only place the covered table exists, live or on open, and
    /// there must be exactly one reading of it.
    ///
    /// Callers that must tell a real pairing from the flat reconstruction ask
    /// `PreBoutTable` directly - it carries that as `paired`.
    public static func preBoutTable(_ evs: [GameEvent], prior: GameView? = nil) -> [BattleView] {
        PreBoutTable(evs, prior: prior).battles
    }

    public let mySeat: Int
    /// Seat -> nickname, from the chain's joins. A `var` since round-12: a chain
    /// that ARRIVES into this same controller can carry a join the old one did
    /// not (a 2p opponent who names themselves on their first move), and the
    /// board would otherwise keep calling them "Seat 2" for the rest of the game.
    public private(set) var names: [Int: String]

    /// Bumped by `adopt` - a chain that ARRIVED while this board was open,
    /// folded into this controller instead of a fresh one.
    ///
    /// The board watches this to know that the next `view` change is not its own
    /// move but somebody else's turn landing, so it plays the arrival the way a
    /// cold open plays it (`replayLastMoveOnOpen`) rather than as an ordinary
    /// placement. Monotonic, so a board that missed one still notices.
    @Published public private(set) var arrivalTick = 0

    /// THE VEIL's owner. True from the moment a chain (opened or arrived) is
    /// resident with animations still to play, false once the board has taken
    /// those animations over.
    ///
    /// It lives on the CONTROLLER, not the board, and that is the whole point.
    /// It used to be `@State private var settled` initialized at construction,
    /// on the reasoning that construction is the one moment guaranteed to
    /// precede every paint - which is true, and is exactly why an arriving
    /// bubble had to REBUILD the whole board to be veiled in time. Rebuilding
    /// the board is what the owner sees as "still flashes if move comes in
    /// during expanded screen". Published state gets the veil up before the
    /// first paint of the new chain WITHOUT a teardown: `adopt` sets this and
    /// `openReplayEvents` before it publishes the new `view`, so the very first
    /// body evaluation that can see the arrival already knows to hide it.
    @Published public private(set) var replayPending = false

    private let kernel = MessageKernel.shared
    private let store: MessageGameStore

    #if DEBUG
    /// THE RIG'S ORACLE (HarnessScenario `arrival`). The harness drives the
    /// thread from outside the surface, so it can say what the board OUGHT to
    /// show but could never read what the board's controller actually publishes
    /// - and "the published view is behind the kernel" is exactly the defect
    /// the arrival rig exists to catch. Weak, so the rig never extends a
    /// torn-down controller's life; DEBUG-only, so shipping code cannot grow a
    /// dependency on it.
    public private(set) static weak var debugLatest: MessageTurnController?
    #endif

    /// The re-establishable base - the bytes the whole game derives from.
    private enum Base {
        case continuation(payload: Data)          // re-adopt this chain
        case genesis(seed: Data, players: Int)    // re-deal this game
    }
    /// All four are replaced wholesale by `adopt` when a newer chain arrives,
    /// which is why they are `var`: the controller's identity is the GAME and
    /// the SEAT, not any one chain along it.
    private var base: Base
    private let gameId: UInt64
    /// Which DEAL of `gameId` this board is (`MessageEnvelope.dealTag`). A
    /// rematch keeps the id and deals a new seed, so the id alone no longer
    /// says "this board's game".
    public let dealTag: String
    private var parent8: Data
    private var joins: [MessageJoin]
    /// Round-9 #5: this base is the chain THIS DEVICE just pressed Send on
    /// (MessageGameStore's one-shot just-sent marker matched at adopt). Opening
    /// it must be QUIET - the "last move" on it is my own, watched live seconds
    /// ago; replaying it (plus the Rule-R "superseded" the stale ledger used to
    /// add) is what made every send end in a confusing self-replay.
    private var suppressOpenReplay: Bool

    public var gameIdString: String { String(gameId) }

    /// A hand arrangement belongs to one DEAL. A rematch keeps the game id, so
    /// a row keyed by the id alone sorted the next deal's hand by the last
    /// one's. Clearing at game end is not enough: a device that never opens the
    /// final move never sees the end.
    public static let handOrderPerDealByDefault = true

    nonisolated public static var handOrderPerDeal: Bool {
        #if DEBUG || SOLO_TESTING
        return MessageDevBoard.flag("hand.perdeal", shipping: handOrderPerDealByDefault)
        #else
        return handOrderPerDealByDefault
        #endif
    }

    /// The key of a deal's row in the hand-order store (`MessageEnvelope.dealKey`).
    nonisolated public static func handOrderKey(gameId: String, dealTag: String,
                                    perDeal: Bool = handOrderPerDeal) -> String {
        perDeal ? "\(gameId).\(dealTag)" : gameId
    }

    public var handOrderKey: String {
        Self.handOrderKey(gameId: gameIdString, dealTag: dealTag)
    }

    /// Continue a chain I just opened. The resident game may already be this
    /// payload (the view decoded it to resolve my seat); `begin()` re-adopts it
    /// anyway so the controller owns the base unambiguously. `store` is where
    /// the hand-arrangement rows live (round-8 #4).
    public init(parentPayload: Data, parent: MessageEnvelope, mySeat: Int,
                store: MessageGameStore = .shared,
                suppressOpenReplay: Bool = false) {
        self.base = .continuation(payload: parentPayload)
        self.gameId = UInt64(parent.gameId) ?? 0
        self.dealTag = parent.dealTag
        self.parent8 = Self.firstEight(hex: parent.digest)
        self.joins = parent.joins
        self.store = store
        self.mySeat = mySeat
        self.names = Dictionary(parent.joins.map { ($0.seat, $0.name) },
                                uniquingKeysWith: { a, _ in a })
        self.suppressOpenReplay = suppressOpenReplay
        #if DEBUG
        Self.debugLatest = self
        #endif
    }

    /// Start a brand-new game as seat 0. TEST/HARNESS ONLY since lobby v3:
    /// `startGenesis` - the v2 DM path that dealt a board straight from New
    /// game - is deleted (it let the creator reroll a bad hand), and EVERY
    /// shipping game now begins as a WAITING lobby, DM included, so no
    /// production code constructs a genesis controller any more. Kept because
    /// the turn-mechanics suites drive a controller without a lobby through
    /// it. `players` is any 2-8 - nothing about a genesis is 2-player-shaped;
    /// the suites just happen to use 2. `seed` MUST be 32 bytes (the wide
    /// ChaCha deal); `gameId` is this game's random identity; `myNickname`
    /// seats me in the joins list.
    public init(genesisSeed seed: Data, players: Int, gameId: UInt64, myNickname: String,
                store: MessageGameStore = .shared) {
        self.base = .genesis(seed: seed, players: players)
        self.gameId = gameId
        self.dealTag = seed.prefix(8).map { String(format: "%02x", $0) }.joined()
        self.parent8 = Data(repeating: 0, count: 8)   // the root has no parent
        self.joins = [MessageJoin(seat: 0, name: myNickname)]
        self.store = store
        self.mySeat = 0
        self.names = [0: myNickname]
        self.suppressOpenReplay = false
        #if DEBUG
        Self.debugLatest = self
        #endif
    }

    // MARK: THE HELD SETTLEMENT
    //
    // A staged move is not a move. It sits in the input field until the human
    // presses Send, and until then it can be undone - or the bubble can simply
    // be deleted, which no amount of hiding the Undo button prevents. So a
    // staged move must never TELL its player anything they could act on.
    //
    // Three moves close a bout, and every one of them deals: the last good
    // owed, a cover that empties the defender's hand (four same-rank covers on
    // four same-rank attacks included - that is this case, not a rule of its
    // own), and a pickup, which refills the picker too when the table left them
    // short of six. Applied whole at staging time, each one hands its player a
    // look at the new hand with the move still retractable: say good, see the
    // deal, undo, throw in another card instead.
    //
    // So the turn is cut in two at the kernel's own boundary
    // (`MessageKernel.stagedTurn`'s settlementCut, answered by evwire.c's
    // evwire_frames_settlement_cut). The ACTION half plays as it is staged -
    // the cover lands, the table is taken, the good is declared. The
    // SETTLEMENT half - discard, deal, roles - is held here, with the board
    // showing the state before it, until `markSent` says the bytes went out.
    // Recipients need none of this: their bubble carries the whole turn and
    // they were never in a position to take it back, so they animate all of it
    // the moment it arrives.
    //
    // What is NOT involved: the App Group cache, or any other durable state.
    // The hold is an in-memory fact about a move this controller applied and
    // has not yet seen sent, which is exactly as long as it needs to live.
    private var heldSettlement: [GameEvent] = []
    /// The board as of the last step BEFORE the held settlement, masked for my
    /// seat - the kernel's own per-step snapshot, not a state assembled here.
    /// Published as `view` while the hold stands.
    private var heldView: GameView?
    /// The un-held truth, for the questions that are about the GAME rather than
    /// about what this device is currently showing (sealing, and whether this
    /// game is finished).
    private var residentOver = false

    /// Is a staged bout end waiting on Send? The board reads it to explain the
    /// wait; `legal` is already empty, so nothing can be played into it.
    public var settlementHeld: Bool { !heldSettlement.isEmpty }

    /// The half of a staged turn to animate NOW (everything before the
    /// settlement). nil when this move needs no special handling and the board
    /// should work the animation out the way it always has. Consumed by the
    /// board on the very next view change, like `pendingCover`.
    private var stagedAnimation: [GameEvent]?
    /// The held half, handed over the moment Send lands. Same one-shot
    /// contract; a value here means "play this, whatever the view diff looks
    /// like" - a released pickup goes from an empty table to an empty table and
    /// there is no diff to read.
    private var releasedSettlement: [GameEvent]?

    public func takeStagedAnimation() -> [GameEvent]? {
        defer { stagedAnimation = nil }
        return stagedAnimation
    }
    public func takeReleasedSettlement() -> [GameEvent]? {
        defer { releasedSettlement = nil }
        return releasedSettlement
    }

    /// Drop a hold without releasing it: the staged move it belonged to is
    /// gone (undone, or overtaken by a chain that arrived). The resident game
    /// has already been rebuilt without it, so there is nothing to animate and
    /// nothing to withhold.
    private func dropHold() {
        heldSettlement = []
        heldView = nil
        stagedAnimation = nil
        releasedSettlement = nil
    }

    /// THE SEND HAPPENED, WHATEVER WE THEN DECIDE ABOUT THE BYTES.
    ///
    /// The hold exists because a staged move can still be undone, or its bubble
    /// simply deleted out of the input field (see THE HELD SETTLEMENT above).
    /// Once the host reports Send, neither is true any more - and that fact is
    /// not in doubt even in the cases where the bytes that came with the signal
    /// are.
    ///
    /// So every exit from `markSent` releases, because `markSent` is the ONLY
    /// releaser there is: a return that keeps the hold keeps it forever, with
    /// `legal` forced empty and `view` pinned to `heldView` - a board no tap can
    /// move and no arrival can unstick. Owner, 1.0(35), on a bout-ending good in
    /// a two-player game: "it rotated my sword to a check, and the bubble
    /// preview showed the correct state after the good/discard/draw, but my
    /// board didn't move. It just stayed stuck in the good checkmark state, and
    /// didn't move when I sent it. had to close and reopen the extension, which
    /// is an antipattern." The 1.0(24) note further down this file describes the
    /// same symptom and fixed only the PREDICATE of the guard that caused it;
    /// this is the missing half, the CONSEQUENCE.
    ///
    /// It is also what makes the game-over screen reachable from a winning move:
    /// the board only learns the game is over from the released settlement.
    private func releaseHoldForSend() {
        guard !heldSettlement.isEmpty else { return }
        FlightRecorder.note("settle-release", "\(heldSettlement.count) steps")
        releasedSettlement = heldSettlement
        heldSettlement = []
        heldView = nil
        stagedAnimation = nil
    }

    /// HOW EVERY REFUSAL IN `markSent` ENDS: the rebase is refused, the release
    /// is not. Four verdicts come here - foreign bytes, an arrival that raced
    /// the send, another game's chain, bytes that will not decode - each after
    /// writing its own trail note, and each returns straight after.
    ///
    /// THE ORDER IS THE RULE, and it is the order all four spelled out by
    /// hand: the send window closes, then the held settlement is released,
    /// and only then the one `await`, so nothing can publish between the two
    /// writes. Being a call on this same actor it adds no suspension of its
    /// own ahead of them. The committing path does NOT end here - it has
    /// `pending` and `base` to move between those same two writes.
    private func endRefusedSend() async {
        sending = false
        releaseHoldForSend()
        await refresh()
    }

    /// Split the turn just staged at its settlement boundary, if it has one.
    /// Called after every `apply`, before the board is published, so the view
    /// that reaches the first paint is already the withheld one.
    private func captureSettlement() async {
        // Asked of the kernel here rather than read off `animAtomsBefore`: this
        // runs BEFORE `publish`, so the stored one still describes the board
        // before this move. One call, rebuilt from this controller's own chain,
        // for the reason `publish` spells out - a stream cut on somebody else's
        // board would withhold the wrong half of this turn.
        guard let turn = try? await kernel.stagedTurn(sealBase, replaying: pending,
                                                      seat: mySeat)
        else { dropHold(); return }
        let evs = turn.events
        // The cut is the kernel's, taken off the same frames these events were
        // decoded from (evwire_frames_settlement_cut), and so is the STEP whose
        // board is shown while the rest is withheld (`msg_turn_hold_state`, and
        // see msg_wire.h for why a `good`'s cut of 0 answers 0 rather than an
        // error).
        guard let cut = turn.settlementCut,
              let at = TurnWire.holdState(events: evs.count, cut: cut)
        else { dropHold(); return }
        // No snapshot to hold on means no honest way to show a half-applied
        // turn, so don't: a whole animation is a far smaller problem than a
        // board rendered from a state nobody vouched for.
        guard let held = evs[at].state else { dropHold(); return }
        heldSettlement = Array(evs[cut...])
        heldView = held
        stagedAnimation = Array(evs[..<cut])
        releasedSettlement = nil
    }

    /// The host has told us the human TAPPED Send (didStartSending), but the
    /// rebase that follows is asynchronous - it decodes the bytes that went
    /// out. Nothing may be sent or undone in that window: the move is already
    /// on its way into the thread, so an Undo pill surviving into it offers to
    /// retract something that cannot be retracted, and re-staging from it
    /// re-sends a move the thread already has.
    ///
    /// Owner, 1.0(22): "the undo button disappeared... which should probably
    /// disappear the second you hit send btw". `markSent` used to be the only
    /// thing that cleared it, and reaching `markSent` costs a root-view rebuild,
    /// an onChange and a Task hop before its first line runs.
    @Published public private(set) var sending = false

    /// Called synchronously from the send signal, ahead of the async rebase.
    public func markSending() { if !sending { sending = true } }

    /// THIS DEVICE'S TURN, as the kernel's bits (TurnWire.State). Every staging
    /// decision below is msg_wire.c's answer over this value, so a second chain
    /// client meets the rules rather than re-deriving them.
    var chainState: TurnWire.State {
        var s: TurnWire.State = []
        if !pending.isEmpty          { s.insert(.staged) }
        if sending                   { s.insert(.sending) }
        if ready                     { s.insert(.ready) }
        if superseded                { s.insert(.superseded) }
        if conflictRetracting        { s.insert(.retracting) }
        if boardWatching             { s.insert(.boardWatching) }
        if !heldSettlement.isEmpty   { s.insert(.held) }
        if isGenesis                 { s.insert(.genesis) }
        return s
    }

    public var canSend: Bool { TurnWire.canSend(chainState) }
    /// Is there a sendable bubble right now? Either I've staged a move
    /// (`canSend`), OR it's a fresh genesis where I have no legal move - i.e. I
    /// dealt the game but I'm not the first attacker, so the ONLY way the game
    /// progresses is to send the deal to whoever IS the first attacker. Without
    /// this, a creator who doesn't hold the lowest trump is stuck on a board with
    /// no move and no send (B4 bug: "Start game" left you unable to send).
    /// The rule is `msg_turn_can_stage`.
    public var canStage: Bool { TurnWire.canStage(chainState, humanMoves: humanLegal.count) }
    /// `msg_turn_can_act`, over the HUMAN menu - see `humanLegal` for why the
    /// raw one is the wrong count.
    public var iCanAct: Bool { TurnWire.canAct(chainState, humanMoves: humanLegal.count) }

    /// ROUND 20: this board is a BRANCH OFF AN OLD BUBBLE. A chain that beats it
    /// under Rule P has already been through this device, so whatever is played
    /// here is played onto a state the table has moved past (owner: "prevent
    /// offline players from staging moves. They might be trying to cheat by
    /// holding an older state and branching from it instead of live game").
    ///
    /// READ-ONLY, not hidden: the board still renders, because looking back at
    /// an old bubble is a legitimate thing to do and always has been. What it
    /// stops is ACTING - `iCanAct` and `canStage` are the two questions the
    /// whole board is built out of, so standing them down takes the action bar,
    /// the cover highlights, the drop targets and the Send path with them, in
    /// one place rather than five.
    ///
    /// Set from outside (GameSurface owns the comparison; the kernel owns Rule
    /// P) and re-asked on every adopt, so the newest bubble arriving on a stale
    /// board hands it back the right to play. Defaults to FALSE and every path
    /// that cannot answer leaves it there: a device with nothing on file, or a
    /// kernel call that threw, must never be the reason a game cannot be played.
    @Published public private(set) var superseded = false

    public func setSuperseded(_ v: Bool) {
        guard superseded != v else { return }
        superseded = v
        AnimLog.say("board \(v ? "SUPERSEDED - read only" : "is live again")")
    }
    /// Is the GAME over - not "does the board show a finished game". They differ
    /// while a settlement is held: a cover that put me out has been applied and
    /// must be SEALED as a finished game (phase 3), while the board is still
    /// showing the bout that ended it.
    public var isOver: Bool { residentOver }
    /// The finished game's shareable REPLAY code (§12), captured the moment the
    /// game ends - see `publish`. nil while a game is running, and nil for a
    /// finished one the kernel cannot encode.
    @Published public private(set) var replayCode: String?
    /// …as the web replay URL, `foolish.cards/<code>-<names>`: a long path
    /// segment is classified as a self-contained replay payload by the site
    /// itself (src/app/[game_id]/page.tsx), so this lands on the replay screen
    /// and needs no lookup and no account.
    ///
    /// THE NICKNAMES RIDE ALONG (ReplayExtras). The kernel's code is the cards
    /// and nothing else, so a game between friends used to replay on the web as
    /// "P1" beating "P2" - the site has read a names channel off the end of the
    /// code since the channel existed, and this was the one producer never
    /// writing it. The roster is `names`, the chain's own joins, padded to the
    /// table's width because the reader counts seats from the moves and expects
    /// one entry per seat; a seat nobody ever named stays "" and renders as
    /// "P<n>" exactly as it does today.
    ///
    /// `numPlayers` comes from the VIEW rather than the joins for the same
    /// reason: joins are who introduced themselves, seats are how many are
    /// playing, and they are not always the same number (a 2p opponent who has
    /// not moved yet has no join). Without a view there is no seat count to pad
    /// to, so the link degrades to the bare moves code - the old behaviour, not
    /// a broken one.
    public var replayURL: URL? {
        replayCode.map { code in
            MessageEnvelope.replayLink(
                code: code,
                names: ReplayExtras.seatNames(names, count: view?.numPlayers ?? 0))
        }
    }
    /// A genesis game with no move yet is not sealable (a 0-action opening is not
    /// a valid FMSG body, MSG_EBODY); continuations always are.
    public var isGenesis: Bool { if case .genesis = base { return true }; return false }
    /// A continuation (I opened someone's bubble) is ALWAYS sealable, even with
    /// zero staged moves - re-sealing the adopted chain is valid FMSG. This is
    /// what lets an undo-to-empty REPLACE its stale staged bubble with the base
    /// state (§10 / 1.0(4)): Apple gives no API to remove an inserted bubble, so
    /// the closest to "cancel the staged move" is to overwrite it with a bubble
    /// that carries nothing new. A genesis with no move is NOT sealable (see the
    /// isGenesis note), so this is false there.
    public var isContinuation: Bool { !isGenesis }

    /// The chain this board is built on (nil for a genesis, which has no chain
    /// yet). What an ARRIVING bubble is Rule-P-compared against so a stale or
    /// duplicate delivery never tears the live board down (GameSurface's
    /// maybeAdoptIncoming).
    public var basePayload: Data? { if case .continuation(let p) = base { return p }; return nil }

    // MARK: lifecycle

    /// Establish the base game (adopt the parent, or deal the genesis), replay any
    /// Rule R survivors on top, then read the board. Call once from the view's
    /// `.task`.
    public func begin() async {
        lastChangeWasUndo = false
        // Ahead of every await below: `base` may already have been moved by
        // `adopt`, and a controller that says "new chain, old staged moves" is
        // one the board rebuilds from as written. (The assignment further down
        // is where this used to live; it is kept there as the no-op it now is
        // for the paths that reach `begin` without an adopt.)
        pending = []
        // Whatever this board was withholding belonged to a staged move on the
        // chain being replaced. `pending` is dropped just below for the same
        // reason; a hold is the animation half of the same fact.
        dropHold()
        let opened = await rebuildBase()
        // The open animations: the kernel's viewer-aware evwire for the LAST move
        // on the adopted chain (notes 6/12/#9), resolved after rebuildBase puts
        // the received chain resident. There is no "where I last looked" to
        // consult - the kernel decides the group from the chain alone, which is
        // what let round 43 delete the `prevPayload` this used to name.
        //
        // Note this does NOT depend on who sealed the chain. An earlier pass
        // suppressed the replay when `lastActorSeat == mySeat`, to kill a
        // double animation after sending - wrong cure: opening a chain always
        // shows its last move, mine included ("the replay works fine for the
        // OTHER player when they load the picked-up text, but for the self it
        // doesn't play at all"). The double was the HOST rebuilding this whole
        // surface when I sent - fixed where it happens (HarnessModel.boardEpoch;
        // StagedBubbleRouting in the extension), so there is no second load to
        // replay from in the first place.
        // Round 21: the stream AND the board it starts from, in one actor call
        // (see `openReplayPriorState`). One call rather than two because a
        // second hop through the kernel is a second chance for some other decode
        // to repoint the resident game between them - which is why round 22
        // moved it one step further back still, into the adopt itself.
        let opening: (events: [GameEvent], prior: GameView?) = suppressOpenReplay ? ([], nil) : opened
        let replay = opening.events
        // ROUND 9 (owner): the durable pending ledger - and the Rule R rebase
        // that replayed its survivors here as `preStaged` - is REMOVED. Staged
        // moves live only in memory; the staged input-field bubble itself still
        // carries them as a sealed chain.
        pending = []
        // ROUND 16: the two breadcrumbs the flight recorder wants from this
        // file. Adopting a chain is the biggest single piece of work the
        // extension does (a full replay of every atom, then a view and a legal
        // menu) and it grows with the game, so if the drawer dies late in a long
        // match this is the line the trail will end on. The atom count rides
        // along because "how far into the game" is the question being asked.
        FlightRecorder.note("adopt", "turn \(baseTurn), \(replay.count) to animate")
        // The veil and the board it describes go up TOGETHER - see `publish`.
        await publish(openReplay: replay, priorState: opening.prior)
        // Round-8 #4: opening a FINISHED chain is one of the two moments a game
        // provably ends on this device (the other is committing my own final
        // move, markSent below) - drop its stored hand arrangement, the cache
        // exists only to survive mid-game reopens. Not done at apply(): an
        // unsent final move can still be undone, and the arrangement must
        // survive that undo.
        if view?.isOver == true { store.clearHandOrder(gameId: handOrderKey) }
        ready = true
    }

    /// Fold a chain that ARRIVED into this same controller (design §7.2's adopt,
    /// without the teardown). Same game, same seat - only the chain moves on.
    ///
    /// Why not just build a fresh controller, which is what every adopt used to
    /// do? Because the board is keyed on the controller's identity
    /// (`GameSurface.expandedContent`'s `.id(ObjectIdentifier(controller))`), so
    /// a new controller means SwiftUI throws the whole board away and builds
    /// another: new `@State`, unmeasured geometry, a first paint at defaults.
    /// That teardown IS the flash the owner reports when a move arrives on an
    /// expanded board. Keeping the controller keeps the board, its measured
    /// frames and its animator - and the arrival plays as an animation on a
    /// board that never blinked.
    ///
    /// Staged moves do NOT survive: the arriving chain is the thread's truth and
    /// `pending` was composed against a parent that is now history. That is the
    /// same thing a fresh controller did (round 9 dropped the durable ledger),
    /// so nothing regresses here - see §7.4 for what a real rebase would add.
    /// May an arriving chain be folded into THIS controller rather than
    /// replacing it? Only when it is the same game, the same seat, and this
    /// controller is a started continuation that has finished `begin()`.
    ///
    /// A rule about IDENTITY - "the board on screen is still this board" - and
    /// getting it subtly wrong is worse than the flash it exists to prevent:
    /// re-adopting across a different game would put one game's chain onto
    /// another game's measured board.
    ///
    /// The SAME GAME is the id AND the deal: a rematch keeps the id and deals
    /// a new seed, and folding its chain into the finished board's controller
    /// would put one deal's chain onto another deal's board. `dealTag` nil
    /// compares the id alone, for the suites that drive one deal only.
    public func canAdopt(seat: Int, gameId: String, dealTag: String? = nil) -> Bool {
        ready && mySeat == seat && gameIdString == gameId
            && (dealTag == nil || dealTag == self.dealTag) && isContinuation
    }

    // MARK: the conflict model (docs/ANIMATION_CATALOGUE.md, decided 1.0(28))

    /// True while a staged move is being VISIBLY retracted ahead of an arriving
    /// chain: the base view (staged moves dropped) is what is published, the
    /// board is flying the staged cards home in red, and the arrival itself is
    /// latched in `conflictLatch` waiting for `finishConflictAdopt`. Read
    /// imperatively by the board's view-change handler (no publish needed - the
    /// retraction's own view change is what wakes the board).
    public private(set) var conflictRetracting = false
    /// What the arriving chain will animate and where it opens - the verdict
    /// inputs (the kernel's `anim_conflict_*`, via ConflictWire) for the
    /// retraction. Peeked
    /// from the arriving payload BEFORE the retraction publishes, because the
    /// board must decide which staged cards fly home while the controller still
    /// stands on the OLD base. nil outside a retraction; `.unknown` when the
    /// arriving chain could not be read (then everything staged reverts, which
    /// is the honest default - an unreadable chain vouches for nothing).
    public private(set) var conflictFacts: ConflictFacts?
    /// The ONE latched arrival - newest wins, never a queue (the burst rule:
    /// "undo whatever is animating and play the last only"). An arrival landing
    /// while a retraction is already playing simply replaces the latch; the
    /// retraction is not restarted, because it already returns the board to the
    /// parent state and nothing new has played forward since.
    private var conflictLatch: (payload: Data, parent: MessageEnvelope, quietOpen: Bool)?
    /// The no-board safety net: if nothing calls `finishConflictAdopt` (the
    /// board died mid-retraction, or a retraction was armed with no board
    /// mounted after all), the latched arrival must still land - a dropped
    /// arrival is a board frozen one move in the past for good, which is a far
    /// worse failure than a skipped animation. Generous, because it must never
    /// fire while a real retraction flight is still airborne.
    private var conflictFailsafe: Task<Void, Never>?
    /// DERIVED, NOT TYPED - and that is the fix, not the number (the audit's
    /// U9).
    ///
    /// It was 3.0, justified in a comment against "one red flight (~0.55s) plus
    /// scheduling slack". That stopped being the figure it has to beat: the
    /// board DRAINS the sequences already running before it builds a single red
    /// flight, and `drainOtherSequences` waits `boutEndHold + beatTime * 2 +
    /// 1.0` - 3.5s at the shipped timings. So the net that must never fire
    /// early was half a second SHORTER than the thing it is waiting for, and a
    /// busy board could have the arrival land on top of its own retraction.
    ///
    /// Written as the drain's own expression plus the red flight that follows
    /// it plus a margin, so a change to the kernel's beat or hold moves
    /// both together - which is the real defect here. The setter is the test
    /// seam it always was (tests shrink the wait); assigning nil is not
    /// possible, so `conflictFailsafeOverride` carries the override and the
    /// default stays a function of the constants.
    static var conflictFailsafeOverride: Double?
    static var conflictFailsafeSeconds: Double {
        get { conflictFailsafeOverride ?? (boutEndHold + beatTime * 2 + 1.0
                                           + beatTime + 0.5) }
        set { conflictFailsafeOverride = newValue }
    }
    /// Whether a live board is mounted on this controller (set from the board's
    /// own lifecycle). Without one there is nobody to fly the retraction, so an
    /// arrival adopts immediately - the conflict model is about a board that is
    /// SHOWING something; no board, no theatre.
    private var boardWatching = false

    public func setBoardWatching(_ on: Bool) {
        boardWatching = on
        // A board torn down mid-retraction must not strand the latched arrival
        // behind the failsafe's full wait - nobody is watching, so land it now.
        if !on, conflictLatch != nil { Task { await self.finishConflictAdopt() } }
    }

    /// AN ARRIVAL, OFFERED RATHER THAN FORCED. The routing layer
    /// (MessagesRootView.seatOnBoard) calls this instead of `adopt` so a chain
    /// arriving over a STAGED MOVE is visibly retracted first - the staged
    /// cards fly home tinted red, against the OLD base - and only then adopted.
    /// This is the commonest conflict on a real table and the one where the old
    /// silent swap was least defensible: the card I chose was on the table one
    /// frame and gone the next, with nothing to say it was mine or why it went.
    ///
    /// The hard invariant is unchanged and is why the adopt is DEFERRED rather
    /// than the retraction inserted into it: the board must never render
    /// new-base-with-old-staged-moves, not even for one frame. The retraction
    /// publishes the OLD base with the staged moves dropped (an undo-all), the
    /// red flight plays against that board, and `adopt` - which itself still
    /// clears `pending` before its first suspension, see the test pinning it -
    /// runs only when the board reports the reversal landed.
    public func offerArrival(payload: Data, parent: MessageEnvelope,
                             quietOpen: Bool = false) async {
        // WHERE THIS ARRIVAL GOES is the kernel's answer (`msg_turn_arrival`),
        // over this controller's own bits. Four outcomes, and each of them is
        // a bug this extension has already had:
        //
        //   SKIP - a duplicate of the chain I am ALREADY on is not an arrival,
        //     staged moves or not. Retracting there red-flies a move because
        //     Messages re-delivered a bubble, with nothing to retract for.
        //   LATCH - mid-retraction, only the latch moves. Asked BEFORE the
        //     staged test, because the retraction has already emptied `pending`
        //     and a burst's second arrival would otherwise adopt UNDERNEATH the
        //     flight, the finish then putting the older chain on top of it.
        //   ADOPT - nothing staged, nobody mounted to fly it, or the bytes are
        //     already gone. A move the human has SENT is not a staged move, and
        //     retracting it offers to take back a bubble the thread has.
        //   RETRACT - the commonest real conflict, and the theatre it deserves.
        //
        // A sequence still in FLIGHT is the board's own conflict, reversed from
        // its recorded motions; the controller fronts only the case where the
        // MODEL has to walk back first.
        switch TurnWire.arrival(chainState, sameChain: basePayload == payload) {
        case .skip:
            AnimLog.say("offerArrival skipped - already on this chain (pending=\(pending.count))")
            return
        case .latch:
            conflictLatch = (payload, parent, quietOpen)
            return
        case .adopt:
            await adopt(payload: payload, parent: parent, quietOpen: quietOpen)
            return
        case .retract:
            break
        }
        conflictLatch = (payload, parent, quietOpen)
        conflictRetracting = true
        let staging = pending.count
        // The verdict inputs, peeked from the arriving chain before anything
        // moves: which cards its replay animates, and the board it opens on.
        // CLEAR is why this cannot be skipped - if the arriving chain is my own
        // sent move coming back (a lost send signal, a re-activation), my
        // staged cards are IN it, and flying them home first only for the
        // adopt to put them straight back is the flicker the web fixed.
        // The peek decodes into the resident slot, which is fine: every reader
        // in this file rebuilds its own chain before reading (round 22).
        if let peek = try? await kernel.openChain(payload: payload, viewer: mySeat) {
            conflictFacts = ConflictFacts(events: peek.events, prior: peek.prior)
        } else {
            conflictFacts = .unknown
        }
        // WHAT THE VERDICT WAS DECIDED ON, not just that a retraction happened.
        // A `conflict` line appearing after a successful `send-rebase` is itself
        // the spurious-undo signature; `prior=unknown` is why cards then flew
        // red rather than staying put, since empty facts make every card revert.
        FlightRecorder.note("conflict",
                            "retract \(staging) staged; prior=\(conflictFacts == .unknown ? "unknown" : "ok")")
        // An even newer arrival may have landed during that await - the latch
        // already holds it, and `finishConflictAdopt` adopts whatever is
        // newest. The facts describe the first conflicting chain, which is the
        // best knowledge the retraction had when it was decided; the burst rule
        // wants one reversal, not one per bubble.
        //
        // THE RETRACTION: drop the staged moves and publish the BASE view - the
        // undo-all. Same one-assignment discipline as `undo` and `adopt`
        // (`pending` empties before any suspension), and `lastChangeWasUndo` is
        // what routes the board's view-change handler into the reverse-flight
        // machinery it already has.
        let before = view
        pending = []
        dropHold()
        sending = false
        lastChangeWasUndo = true
        await refresh()
        // A retraction that changed nothing visible has nothing to fly - a
        // staged good is the real case: no card of its own on the table, and an
        // EQUAL view publishes no onChange for the board to act on. Waiting on
        // the failsafe would stall the arrival for nothing.
        if view == before {
            await finishConflictAdopt()
            return
        }
        armConflictFailsafe()
    }

    /// The reversal has landed (or provably never will): take the latched
    /// arrival and adopt it. Called by the board when its red flight lands, by
    /// `setBoardWatching(false)` when the board goes away, and by the failsafe.
    /// Idempotent - the latch is taken exactly once.
    public func finishConflictAdopt() async {
        guard let latch = conflictLatch else {
            conflictRetracting = false
            conflictFacts = nil
            return
        }
        conflictLatch = nil
        conflictRetracting = false
        conflictFacts = nil
        conflictFailsafe?.cancel()
        conflictFailsafe = nil
        await adopt(payload: latch.payload, parent: latch.parent,
                    quietOpen: latch.quietOpen)
    }

    private func armConflictFailsafe() {
        conflictFailsafe?.cancel()
        conflictFailsafe = Task { [weak self] in
            try? await Task.sleep(nanoseconds: UInt64(Self.conflictFailsafeSeconds * 1_000_000_000))
            guard !Task.isCancelled else { return }
            await self?.finishConflictAdopt()
        }
    }

    public func adopt(payload: Data, parent: MessageEnvelope, quietOpen: Bool = false) async {
        // A DUPLICATE DELIVERY IS NOT AN ARRIVAL. Messages can hand the same
        // bubble over twice (a re-delivered didReceive; two racing
        // maybeAdoptIncoming tasks whose "same chain" pre-check both read the
        // base this adopt had not written yet), and re-adopting the chain this
        // controller is already on re-armed the open-replay veil against a view
        // that was NOT going to change - `publish` guards that now, but there
        // is also no work here to redo: the chain is resident and the board is
        // showing it. Skipped only with nothing staged: with pending moves the
        // resident game is base+pending, and the conservative rebuild below is
        // the behaviour every duplicate got before this guard existed. (The
        // pending-nonempty duplicate no longer reaches here from the routing
        // layer at all - `offerArrival` skips it outright, keeping the staged
        // move - so this guard's narrowness only matters for direct callers.)
        if TurnWire.adoptIsDuplicate(chainState, sameChain: basePayload == payload) {
            AnimLog.say("adopt skipped - already on this chain")
            return
        }
        // What the input field holds, and the state the arrival FOUND - both
        // before anything below clears them (see `settleFieldAfterArrival`).
        let field = fieldBubble
        let found = chainState
        base = .continuation(payload: payload)
        // TOGETHER WITH THE BASE, and before any await. `begin` clears this too,
        // but only after it has suspended on the rebuild - and in that window
        // the controller would read as "the NEW chain, with the moves I staged
        // against the OLD one still on top", which the board rebuilds from
        // literally: stale moves replayed onto a parent they were never legal
        // against. They are dropped rather than rebased for the reason `adopt`
        // gives above - the arriving chain is the thread's truth.
        pending = []
        sending = false
        parent8 = Self.firstEight(hex: parent.digest)
        joins = parent.joins
        names = Dictionary(parent.joins.map { ($0.seat, $0.name) },
                           uniquingKeysWith: { a, _ in a })
        suppressOpenReplay = quietOpen
        lastChangeWasUndo = false
        arrivalTick += 1
        await begin()
        await settleFieldAfterArrival(field: field, found: found, arrived: payload)
    }

    // MARK: the input field, after an arrival (note 6)

    /// THE BUBBLE THIS CONTROLLER LAST PUT IN THE INPUT FIELD and has not seen
    /// leave it: set by every seal for staging (`stagedPayload`), cleared by
    /// Send (`markSent`) and by the human deleting it (`cancelStage`). Not
    /// `lastSealed`, which must outlive the send - it is how `markSent` knows a
    /// second signal for the same bytes is its own.
    private var fieldBubble: Data?

    /// AN ARRIVAL LEFT A STALE BUBBLE IN THE INPUT FIELD, and the board owes it
    /// the Undo's NOTHING bubble (MessageTableView.restageNothingAfterArrival,
    /// which runs `stageBaseNow` - the very code an Undo-to-empty runs). A
    /// flag rather than a tick so a board that mounts late still pays it.
    @Published public private(set) var nothingBubbleOwed = false

    /// The board takes the debt exactly once.
    public func takeNothingBubbleOwed() -> Bool {
        defer { nothingBubbleOwed = false }
        return nothingBubbleOwed
    }

    /// NOTE 6 (owner): "Live arrival that invalidates a good should update the
    /// staged bubble" - and, on how: "make it be a 'nothing burger' bubble,
    /// same as if you pickup and then undo. we can't unstage a bubble, but we
    /// can make it no-op."
    ///
    /// An adopt has just dropped the staged moves (the arriving chain is the
    /// thread's truth, and nothing is re-applied). The bubble those moves were
    /// sealed into is still in the input field, though - Messages offers no
    /// call to remove one - and sending it was worse than a no-op: at three or
    /// more seats a good staged before another attacker's throw-in is a SIBLING
    /// of the throw-in with MORE atoms, so Rule P ranked it first and the send
    /// erased the throw-in for the whole thread (LiveArrival4pTests).
    ///
    /// Whether the field's bubble survives the arrival is the kernel's answer
    /// (`msg_staged_fate`, then `msg_turn_field_after_arrival`), asked of the
    /// bytes in the field and the bytes adopted. One await, and only a field
    /// that did not move during it is answered for: a new stage, a send or a
    /// cancel in that window has already decided what the field holds.
    private func settleFieldAfterArrival(field: Data?, found: TurnWire.State,
                                         arrived: Data) async {
        guard Self.restagesNothingAfterArrival, let field else { return }
        let fate = (try? await kernel.stagedFate(staged: field, arrived: arrived)) ?? .superseded
        guard fieldBubble == field else { return }
        switch TurnWire.fieldAfterArrival(found, fieldFate: fate) {
        case .keep:
            break
        case .nothing:
            FlightRecorder.note("field-nothing", "an arrival left the staged bubble stale (\(fate))")
            nothingBubbleOwed = true
        }
    }

    /// Ships on; `arrival.restagenothing=0` in `dev.flags` puts back the input
    /// field an arrival never touched.
    public static let restagesNothingAfterArrivalByDefault = true

    static var restagesNothingAfterArrival: Bool {
        #if DEBUG || SOLO_TESTING
        return MessageDevBoard.flag("arrival.restagenothing",
                                    shipping: restagesNothingAfterArrivalByDefault)
        #else
        return restagesNothingAfterArrivalByDefault
        #endif
    }

    /// NOTES 4/5: an arrival that raced the send keeps the board where the
    /// kernel says (MSG_TURN_SEND_OVERTAKEN). Ships on; `arrival.sendovertaken=0`
    /// puts back the rebase that followed the send whatever had landed.
    public static let sendRespectsArrivalsByDefault = true

    static var sendRespectsArrivals: Bool {
        #if DEBUG || SOLO_TESTING
        return MessageDevBoard.flag("arrival.sendovertaken", shipping: sendRespectsArrivalsByDefault)
        #else
        return sendRespectsArrivalsByDefault
        #endif
    }

    /// Re-establish the chain underneath this board AND read the animation its
    /// last bubble asks for - together, in one trip through the kernel.
    ///
    /// The stream used to be fetched on a SECOND hop, using the boundary this
    /// decode had just put down. That gap is where "pickup button won't appear
    /// if attack arrives while board is open" lives: an arrival adopts here
    /// while the surface is snapshotting bubbles, and whatever chain wins the
    /// race is the one the stream gets cut on. Callers that only want the base
    /// (an undo) simply drop the opening.
    @discardableResult
    private func rebuildBase() async -> (events: [GameEvent], prior: GameView?) {
        switch base {
        case .continuation(let payload):
            // The envelope's own clock and bubble delta come back with the
            // decode - the hold measures from the one, the open-replay groups
            // on the other, and both belong to the CHAIN, not to this device.
            //
            // WHAT THIS BOARD HAS ALREADY SHOWN is the chain it was on before
            // this one: `shownPayload` still holds it here (`adoptBaseFacts`
            // replaces it just below), nil on a cold open, where nothing has
            // been shown and nothing may be clamped. The kernel compares the two
            // chains and answers where the replay starts (MessageKernel.OpenFrom)
            // - a number this side remembered cannot, because a pending good is
            // an atom only until something follows it.
            let from: MessageKernel.OpenFrom = Self.opensFromShownChain
                ? .shown(shownPayload) : .legacyFloor(baseTurn)
            guard let opened = try? await kernel.openChain(payload: payload, viewer: mySeat,
                                                           from: from) else {
                adoptBaseFacts(nil, payload: nil)
                return ([], nil)
            }
            adoptBaseFacts(opened.env, payload: payload)
            // A started chain (nobody has moved) opens on its deal - the one
            // step its replay holds. Flag off, it opens quiet as it used to.
            if opened.env.turn == 0, !OpenDeal.shows { return ([], nil) }
            return (opened.events, opened.prior)
        case .genesis(let seed, let players):
            adoptBaseFacts(nil, payload: nil)   // nothing sent, nothing before my moves, no boundary
            try? await kernel.newGame(seed: seed, players: players)
            return ([], nil)      // nothing was sent, so there is nothing to replay
        }
    }

    /// The three things this controller knows about the chain UNDERNEATH its
    /// staged moves. They are set together, from one decode, by everything that
    /// changes WHICH chain that is: an undo (`rebuildBase`) and - since round 16
    /// stopped closing the drawer on Send - my own bubble becoming it
    /// (`markSent`). Kept in one place because a half-updated base is not a
    /// visible bug on this device, it is a wrong boundary on somebody else's.
    /// `payload` is the chain those facts were read from - the one this board
    /// now shows, which the NEXT open measures what it has already shown by.
    private func adoptBaseFacts(_ env: MessageEnvelope?, payload: Data?) {
        shownPayload = env == nil ? nil : payload
        baseSentAt = env?.sentAt ?? 0
        baseTurn = env?.turn ?? 0
        baseAtomsBefore = env?.atomsBefore ?? -1
        passingAllowed = env?.passingAllowed ?? true
    }

    /// THE TABLE'S RULES, as the chain states them: may the defender transfer?
    ///
    /// The board never asks this to decide what a player may DO - the kernel
    /// simply stops offering a transfer, so the Pass button and the drag-to-pass
    /// disappear on their own (the board's kernel probe reads `legalPacked` for both). It is here for
    /// the one thing the legal menu cannot say: which RULES to teach. A
    /// podkidnoy player opening How to play must not be shown a page about
    /// passing.
    @Published public private(set) var passingAllowed = true

    /// The board has taken the pending animations over (or there were none):
    /// drop the veil. Idempotent - every view change calls it.
    public func consumeReplayPending() {
        if replayPending { replayPending = false }
    }

    /// The SEND CLOCK of the chain this controller is playing on (0 for a
    /// genesis, or for a format-2 chain from a build older than round 16). The
    /// pickup hold measures from it; see MessageEnvelope.sentAt.
    private var baseSentAt = 0
    private var holdTicker: Task<Void, Never>?

    /// The atom count of the chain this controller adopted, and the boundary
    /// the bubble it came in carried (`MessageEnvelope.atomsBefore`; -1 on a
    /// format-2 chain or a genesis, which means "the kernel guesses").
    private var baseTurn = 0
    private var baseAtomsBefore = -1
    /// The chain this board is showing (nil before anything was adopted, and
    /// on a genesis): what the next arrival's replay is measured against.
    private var shownPayload: Data?

    /// THE REPLAY OF AN ARRIVAL STARTS WHERE THE KERNEL SAYS, from the chain on
    /// screen and the one arriving (MessageKernel.OpenFrom.shown,
    /// c/src/msg_wire.h msg_open_boundary). Before this, the previous chain's
    /// atom count was the floor, and after pending goods it overshot the
    /// arriving chain: at 3+ seats a bout-closing good, or any move after a
    /// pending good, animated nothing on any receiver (owner's 4p notes 3, 8, 9;
    /// LiveArrival4pTests). Ships on; `arrival.openboundary=0` in `dev.flags`
    /// puts back the old floor.
    public static let opensFromShownChainByDefault = true

    static var opensFromShownChain: Bool {
        #if DEBUG || SOLO_TESTING
        return MessageDevBoard.flag("arrival.openboundary", shipping: opensFromShownChainByDefault)
        #else
        return opensFromShownChainByDefault
        #endif
    }

    /// Where the animation now on screen STARTS, for
    /// `MessageKernel.lastMoveEvents`: the number of atoms that were on the
    /// chain before it.
    ///
    /// Two things get animated on this board and they have different answers.
    /// With nothing staged, what is on screen is the bubble I opened, and that
    /// bubble states its own boundary. Once I have staged moves the resident
    /// game is that bubble PLUS my actions, so the boundary is the whole chain
    /// I adopted - everything past it is mine, however many atoms the codec
    /// made of it (which is exactly why this is a base and not a count: a
    /// staged action is not reliably one atom).
    ///
    /// Getting it wrong is not a crash, it is a re-run: too high a base drops
    /// the front of my own turn, too low a one replays the move before it -
    /// which is the very bug the delta exists to kill.
    ///
    /// The staged answer is the KERNEL's (`stagedAtomsBefore`, measured from its
    /// log mark), not `baseTurn` as it was until this round. The chain I adopted
    /// states its atom count, but the atom stream is re-derived from the whole
    /// log on every encode, so the same history can re-encode to FEWER atoms
    /// than that count once my move supersedes a pending good. Handed on as a
    /// starting point it lands past the end of the stream and the kernel
    /// correctly reports that this turn added nothing - so my own bout end
    /// animated not at all, and (round 16) was not recognised as a settlement to
    /// withhold. 22 of 848 staged turns in the sweep, all of them silent.
    public private(set) var animAtomsBefore: Int = -1

    public func refresh() async {
        await publish(openReplay: nil)
    }

    /// THIS TURN'S ANIMATION STREAM, from this controller's own chain.
    ///
    /// The board asks for it when a bout ends and it has not been handed a half
    /// (`MessageTableView.playBoutEnd`). It used to ask the kernel directly,
    /// which meant the discards and refills it flew came from whatever game was
    /// resident at that instant - and the instant in question is an arrival,
    /// when Rule P, the surface route and a bubble bake are all decoding at
    /// once. Same rebuild-then-read as `publish`; the boundary is the one
    /// `publish` published, so the stream and the board it plays over agree.
    public func turnEvents() async -> [GameEvent] {
        (try? await kernel.turnEvents(sealBase, replaying: pending, seat: mySeat,
                                      atomsBefore: animAtomsBefore)) ?? []
    }

    /// Read the board and PUBLISH IT IN ONE GO - view, legal moves, the pickup
    /// hold and (on `begin`) the open-replay stream, assigned back to back with
    /// no `await` between them.
    ///
    /// ROUND 16, and the reason this is not just tidiness. These are separate
    /// `@Published` properties and every `await` here is a chance for SwiftUI to
    /// paint what has been assigned so far. Assigned one at a time, the board
    /// gets painted with the NEW open-replay events against the OLD view - and
    /// `MessageTableView.pendingOpen` reads exactly that pair, freezing every
    /// badge to "the old board, minus a move that has not landed in it yet".
    /// That is a count too high for one paint, corrected the moment the view
    /// catches up: the owner's "briefly have their card count bumped". The same
    /// window let `legal` describe a board that was already gone, which is a
    /// button offering a move the kernel would refuse.
    ///
    /// `openReplay` nil means "leave the replay stream alone" (an ordinary
    /// refresh after a move); a value replaces it, which only `begin` does.
    /// `priorState` travels with it and is meaningless without it.
    private func publish(openReplay: [GameEvent]?, priorState: GameView? = nil) async {
        // ONE actor call, and it rebuilds THIS controller's chain before it
        // reads. These five values used to be five separate trips into the
        // kernel, which holds one resident game that decoding ADOPTS - so a
        // bubble snapshot, a Rule-P comparison or a surface reload landing
        // between two of them handed back a board from one chain and a menu
        // from another. 1.0(21), twice: "the 6 of diamonds somehow transformed
        // into a 6 of hearts covered by the 8 of hearts, and the pickup button
        // popped back up", and "pickup button won't appear if attack arrives
        // while board is open". See MessageEnvelope.readBoard, and
        // MessageResidentDriftTests for both halves.
        //
        // A rebuild that THROWS leaves everything below untouched: a board that
        // keeps showing the last state it could vouch for is a far smaller
        // problem than one blanked by a chain it could not read.
        guard let read = try? await kernel.readBoard(sealBase, replaying: pending,
                                                     seat: mySeat, sentAt: baseSentAt)
        else {
            FlightRecorder.note("read-failed", "\(pending.count) staged")
            return
        }
        let v = read.view
        let staged = read.stagedAtomsBefore
        let held = read.hold
        // The replay code comes back with the view rather than being asked for
        // when the link is tapped: it is a question about a particular game, and
        // on tap it would be whatever game the engine happened to hold by then.
        let code = read.replayCode
        // WHAT THIS READ PUBLISHES is the kernel's answer (`msg_turn_publish`),
        // taken once and applied to every value below, so the veil, the board,
        // the menu and the animation boundary cannot come from four readings of
        // the same facts.
        //
        // THE HELD SETTLEMENT is both of the first two outs. While one stands
        // the board a staged move produced is the kernel's pre-settlement
        // snapshot, and NOTHING is legal. Both halves matter: the view is what
        // keeps the deal out of sight, the empty menu is what stops the same
        // player acting on it anyway - a defender whose last cover swept the
        // table becomes the next first attacker, so without it they could pick
        // that attack out of a hand they are not supposed to have seen yet,
        // with the whole turn still retractable.
        //
        // THE VEIL goes up only when the view is actually about to change. The
        // one thing that takes it down is the board's
        // `.onChange(of: controller.view)`, and SwiftUI does not fire onChange
        // for an assignment of an EQUAL value - so arming it over an unchanged
        // board (a duplicate delivery of the chain already on screen was the
        // reproduced case) stranded every card in `openReplayTouchedCardIds`
        // behind `pendingOpen` forever: laid out in its slot, opacity 0, on a
        // board otherwise correct ("the attack flies, lands, then disappears",
        // 1.0(19) on device).
        let out = TurnWire.publish(chainState,
                                   baseAtomsBefore: baseAtomsBefore,
                                   stagedAtomsBefore: staged,
                                   openReplay: openReplay?.count ?? 0,
                                   viewWouldChange: (heldView ?? v) != view)
        let published = out.showHeldView ? (heldView ?? v) : v
        if let evs = openReplay {
            openReplayEvents = evs
            openReplayPriorState = priorState
            // Raised in the same breath as the view it describes: the paint that
            // first shows this chain must already know which cards are still to
            // fly, and must never see one without the other.
            replayPending = out.raiseVeil
        }
        residentOver = v?.isOver ?? false
        animAtomsBefore = out.animAtomsBefore
        // `view` before `legalPacked`, because the menu's own `didSet` narrows
        // itself against the board just published (see `humanLegal`).
        view = published
        legalPacked = out.emptyMenu ? MoveWire.emptyMenu : read.legalPacked
        if code != replayCode { replayCode = code }
        if held != pickupHold { pickupHold = held }
        armHoldTicker(held)
    }

    /// Re-ask the kernel for the hold and, if one stands, keep asking once a
    /// second until it lapses. Every path that changes the game runs through
    /// `refresh()`, so the hold cannot outlive the state it was computed from:
    /// staging a cover makes the last action a cover, which ends the hold on the
    /// next read (owner: "if the player chooses a card in the mean time, this
    /// shouldn't cause any issues - the timer should just not do anything").
    private func armHoldTicker(_ held: Int) {
        holdTicker?.cancel()
        guard held > 0 else { holdTicker = nil; return }
        holdTicker = Task { [weak self] in
            while !Task.isCancelled {
                try? await Task.sleep(nanoseconds: 1_000_000_000)
                guard let self, !Task.isCancelled else { return }
                let now = self.baseSentAt == 0 ? 0
                        : await self.kernel.pickupHold(seat: self.mySeat, sentAt: self.baseSentAt)
                if now != self.pickupHold { self.pickupHold = now }
                if now == 0 { return }
            }
        }
    }

    // MARK: turn actions

    /// Returns whether the move ACTUALLY HAPPENED - false for every refusal,
    /// silent or not.
    ///
    /// ROUND 40, and it is not bookkeeping: the board raises the veil over a
    /// played card SYNCHRONOUSLY, before this is called (MessageTableView
    /// `playAt` - `preHide` + `showHeld`, which is the only moment early enough
    /// to beat the paint), and from then on the only thing that ever takes that
    /// veil down is what happens NEXT - a view change, or `rejectTick`. Two of
    /// the three refusals below announce themselves that way; the retraction
    /// guard announced nothing at all, so a tap that landed in its window left
    /// its cards pre-hidden for the life of the board. `handSlotDeferred` then
    /// excludes them from a CENTRED fan forever - the hand lays out fewer cards
    /// than it holds with nothing animating, which is the owner's own
    /// breadcrumb, term for term:
    ///
    ///     fan-rows 1 rows laid=1 hand=4 width=398 deferred=3 veiled=3
    ///              preHidden=3 hidden=3 settled=true seq=0
    ///
    /// A refusal is now a FACT the caller is handed rather than a silence it
    /// has to infer from nothing happening.
    @discardableResult
    public func apply(_ move: Move) async -> Bool {
        // THE DOOR, and the kernel keeps it (`msg_turn_admit`). Three refusals,
        // and the order between them is the rule: the retraction is asked FIRST
        // because it is the SILENT one - the window is one red flight long and
        // the tap simply does nothing, exactly as it would a frame later with
        // the arrival's board up. The other two announce themselves, because the
        // board raised a veil over the played card synchronously before this was
        // called and only a view change or a `rejectTick` ever takes it down.
        //
        // Both are enforced here as well as displayed: the buttons are already
        // gone, so this only fires on a path the UI does not draw - a drop
        // gesture, the dev harness, a future shortcut - which is exactly why it
        // is a rule and not a button state.
        switch TurnWire.admit(chainState, move: move, pickupHold: pickupHold) {
        case .retracting:
            return false
        case .superseded, .heldPickup:
            lastChangeWasUndo = false
            sending = false
            lastRejectReason = 0
            rejectTick += 1
            return false
        case .ok:
            break
        }
        lastChangeWasUndo = false
        sending = false
        do {
            try await kernel.apply(seat: mySeat, move: move)
            pending.append(move)
            // Before `refresh`, never after: `captureSettlement` decides what
            // this board is allowed to show, and publishing the resident view
            // first would put the deal on screen for a paint.
            await captureSettlement()
            await refresh()
            return true
        } catch MessageEnvelope.Failure.rejected(let reason) {
            lastRejectReason = reason
            rejectTick += 1
        } catch {
            lastRejectReason = 0
            rejectTick += 1
        }
        return false
    }

    /// The extension reports my staged chain was actually SENT (the human pressed
    /// Send -> didStartSending). The moves are now in the thread's sent chain, so
    /// they are no longer STAGED: empty the in-memory pending list so `canSend`/
    /// `canUndo` go false and the collapsed view's Undo button disappears.
    ///
    /// Round-6 bug 4: without this, sending left `pending` populated, so the Undo
    /// button lingered in the compact drawer and tapping it re-staged (and let the
    /// human re-send) a move already in the thread. The sent move stays applied to
    /// the resident game, so the board keeps showing the state I just sent, only
    /// without a pending move to undo or re-send. No-op when nothing is staged
    /// AND no bytes are handed over (e.g. a genesis with no move).
    ///
    /// ROUND 16 - `payload` is the chain that actually went out, and passing it
    /// REBASES this controller onto it. Until this round the send closed the
    /// drawer (didStartSending's `dismiss()`), so the next move was always played
    /// by a controller rebuilt from the sent bubble; now that the drawer stays
    /// open, the same controller plays it, and everything that rebuild used to
    /// refresh has to be refreshed here instead. Without it the next bubble is
    /// measured against the chain this drawer ADOPTED - one bubble stale - so it
    /// claims BOTH moves as its own and replays the one its recipient just
    /// watched (pinned in MessageSendStaysOpenTests; it is the same doubled cover
    /// n_new exists to prevent, arriving by a different road), and it points its
    /// parent tag past the bubble it was actually sent after.
    ///
    /// The decode replaces the resident game with a game identical to the one
    /// already there - the sent chain IS the base plus my moves - so nothing on
    /// screen moves. A payload that will not decode, or none to be had at all,
    /// leaves BOTH the base and the staged moves alone: half of that pair is a
    /// board walked backwards (see the 1.0(26) note in the body).
    ///
    /// The rebase does NOT depend on there being a staged move to clear. It
    /// used to: an empty `pending` returned before the decode, so a send that
    /// carried nothing of this controller's own (an undo-to-empty re-seal, a
    /// lobby bubble, a second signal for the same send) left the base pointing
    /// at the chain this drawer opened, one bubble behind the thread. The
    /// bubble after it then claimed BOTH moves - the very doubling this rebase
    /// exists to prevent. Being handed the bytes that went out is the whole
    /// signal; what was pending is only what to forget.
    /// WHICH BYTES WENT OUT, as a value - the rule stated above, extracted so
    /// it can be exercised rather than argued.
    ///
    /// It replaced two layers written in two different rounds, and the claim
    /// that they are equivalent is the whole risk of that change: this is the
    /// send path, and getting it wrong strands a settlement or red-retracts a
    /// move the thread already has. `MarkSentBytesTests` enumerates all eight
    /// combinations of (staged, host nil, sealed nil) against the superseded
    /// two-layer expression written out longhand, so the equivalence is checked
    /// rather than reasoned about.
    /// `nonisolated` because it is pure: three values in, one out, no actor
    /// state touched. That is what lets a test enumerate the input space
    /// without a controller and without hopping to the main actor.
    ///
    /// THE CHOICE IS THE KERNEL'S (`msg_turn_sent_source`); the BLOBS are not.
    /// A payload the kernel never wrote is not something it can have an opinion
    /// about, so what crosses is three booleans and what comes back is which of
    /// the two this device is holding - and this line does the holding.
    nonisolated static func sentBytes(staged: Bool, host: Data?, sealed: Data?) -> Data? {
        switch TurnWire.sentSource(staged: staged, host: host != nil, sealed: sealed != nil) {
        case .sealed: return sealed
        case .host:   return host
        case .none:   return nil
        }
    }

    public func markSent(payload: Data? = nil) async {
        // THE SIGNAL MAY ARRIVE WITHOUT ITS BYTES, AND ON DEVICE IT DOES.
        //
        // Owner, 1.0(26), sending an attack: "nothing should animate, right?"
        // - and it animated the bubble BEFORE it. The trail says exactly what
        // happened, in three lines: `send` at 43.09s, `anim-live n=2 from=45
        // seats=0/1 kinds=pick,refi` at 43.13s, and NO `send-rebase` between
        // them. No `send-foreign` and no `send-unreadable` either, and those
        // three notes cover every way out of this function - so the payload was
        // NIL. That is the one path that empties `pending` while leaving `base`
        // where it stands.
        //
        // Both halves of the complaint follow from it. Emptying `pending`
        // un-plays the staged attack (base+pending is what the board is drawn
        // from since round 22), so the table drops from one card to none; the
        // board reads a table that just cleared as a bout ending and asks for
        // that turn's stream; and `animAtomsBefore` has just fallen back from
        // the staged boundary to `baseAtomsBefore`, which is the bubble before
        // mine. Hence `pick,refi from=45` - the arrival's own move, replayed a
        // second time, to land on the board from BEFORE the move just sent.
        // Whatever the previous bubble happened to be is what a send appears to
        // animate: a pickup here, a round-ending good in the 1.0(24) report.
        //
        // So the bytes stop being something this function has to be handed.
        // They travel from `didStartSending` through a root-view rebuild and a
        // SwiftUI `onChange` to reach it, which is a long way for a value to
        // survive, and none of it is necessary: `lastSealed` IS the chain this
        // controller sealed, and staging is the only thing that makes one. See
        // the resolution below for which of the two wins, and when.
        // THE TRAIL HAS TO SHOW THIS FUNCTION RAN AT ALL.
        //
        // Every note this function writes today is on a PATH through it, so a
        // `send-signal` with nothing after it is ambiguous between "the Task
        // never ran", "the controller was gone" and "it ran and fell out of a
        // branch that says nothing". 1.0(26) had to infer which by elimination
        // across three separate notes; this settles it in one line, and the
        // owner can pull it off the device with the gear hold.
        FlightRecorder.note("send-mark",
            "\(pending.count) staged, in=\(payload?.count ?? -1)b,"
          + " sealed=\(lastSealed?.count ?? -1)b, held=\(heldSettlement.count)")
        // Send empties the input field, whatever is decided about the bytes.
        fieldBubble = nil
        // WHICH BYTES WENT OUT - one rule, from two rounds that each found half
        // of it and never met.
        //
        // 1.0(26): the host's payload can arrive NIL. It travels from
        // `didStartSending` through a root-view rebuild and a SwiftUI
        // `onChange` into a Task, and a nil emptied `pending` while leaving
        // `base` where it stood - which un-plays the staged move, so the board
        // reads its own table clearing as a bout end and animates the bubble
        // BEFORE the one just sent. The answer was `lastSealed` as a fallback
        // for nil.
        //
        // 1.0(36): the host's payload can arrive STALE, which took the refusal
        // below instead - and a refusal is not the shrug it was written as. It
        // strands the withheld settlement that only this function releases, and
        // leaves `pending` full so the next arrival red-retracts a move the
        // thread already has. Owner, on a sent pickup then an ordinary throw-in:
        // "Somehow this caused an UNDO animation of the previous pickup! ... My
        // pickup definitely wasn't superceded."
        //
        // Those were fixed as two layers - a `??` for the nil and a
        // substitution for the stale - and the second silently reversed the
        // first's stated preference without deleting it. They are one sentence:
        //
        //   WITH MOVES STAGED, OUR OWN SEALED CHAIN IS THE BUBBLE.
        //   WITH NOTHING STAGED, ONLY THE HOST CAN SAY.
        //
        // Staged, there is exactly one bubble in the input field and this
        // controller sealed it (`stagedPayload` is the only thing that makes
        // one), so a send signal can only be that bubble going out - whatever
        // bytes came along for the ride, absent or stale. Unstaged there is no
        // such claim, which is also the shape a genuinely foreign signal arrives
        // in (a reload handed a chain this controller never made), and the
        // refusal below still stands untouched for it.
        //
        // Byte-for-byte identical to the two layers it replaces, checked over
        // all eight combinations of (staged, host nil, sealed nil). The two
        // trail notes keep their names: they are what the owner greps a device
        // dump for, and they still separate the two ways the host let us down.
        let staged = !pending.isEmpty
        let sent = Self.sentBytes(staged: staged, host: payload, sealed: lastSealed)
        // WHAT THE SEND DOES TO THIS BOARD - one verdict from the kernel
        // (`msg_turn_send_verdict`), asked over the same three facts the picker
        // above took plus the one comparison only this side can make. Asked
        // once here and once after the decode below, which is the only await it
        // owes; the facts are stated in ONE place so the two asks cannot differ
        // by anything but the decode.
        let verdictNow: (Bool?, Bool?, TurnWire.StagedFate?, Bool?) -> TurnWire.SendVerdict = {
            [lastSealed] decoded, sameGame, fate, sentWins in
            TurnWire.sendVerdict(staged: staged,
                                 host: payload != nil,
                                 sealed: lastSealed != nil,
                                 hostIsSealed: payload != nil && payload == lastSealed,
                                 decoded: decoded,
                                 sameGame: sameGame,
                                 fate: fate,
                                 sentWins: sentWins)
        }
        var verdict = verdictNow(nil, nil, nil, nil)
        if staged {
            if let mine = lastSealed, mine != payload {
                if let host = payload {
                    FlightRecorder.note("send-substituted",
                                        "host \(host.count)b != sealed \(mine.count)b - using mine")
                } else {
                    FlightRecorder.note("send-bytesless",
                                        "rebased onto my own sealed chain instead")
                }
            }
        }

        // A SEND MAY NEVER MOVE THIS BOARD BACKWARDS.
        //
        // Owner, 1.0(22): a throw-in, Send, and then "the 10 of spades... the
        // card I picked up in the previous bout" flew into their hand, another
        // seat's count moved, a card dealt to that seat, and the board ended in
        // the state BEFORE the throw-in - correct again only after closing and
        // reopening the bubble. That is this rebase running on an OLDER chain:
        // `base` moves back a bubble, `baseAtomsBefore` with it, and the board
        // then animates the previous bubble's last move over the previous
        // bubble's board. The bytes that actually WENT OUT were the right ones,
        // which is why reopening put it right. The way in is
        // `didStartSending`'s `payload(of: message) ?? pendingStage?.payload`
        // with an unserialised `stage()` behind it (fixed in
        // MessagesViewController); this is the backstop.
        //
        // THE TEST IS "DID I SEAL THESE BYTES", NOT RULE P.
        //
        // Round 22 first asked Rule P whether the sent chain outranked the base
        // - and that was wrong, because Rule P cannot answer this question.
        // `msg_rule_p`'s own comment says so: a child can seal to a turn LOWER
        // than its parent's (the atom fold supersedes pending goods), and only
        // rule 4's parent-digest link can order such a pair - a link it also
        // documents as blind to descent at two removes. Measured on the rig,
        // 1.0(24) refused an ordinary pickup: base=[t6 r1] sent=[t5 r1],
        // rank=-1. The board then kept its staged move forever, never released
        // the withheld settlement, and `sending` stood - a board stuck mid-send.
        // A guard against a rare wrong rebase became a common broken one.
        //
        // The exact answer needs no ordering. The chain being sent is the chain
        // THIS controller sealed; `stagedPayload` is the only thing that makes
        // one, and it keeps the bytes. Anything else is a payload we did not
        // build, and the conservative move is to leave the board alone. Nil
        // `lastSealed` means this controller has sealed nothing yet and has no
        // opinion - a reload can legitimately hand it a chain it did not make.
        if verdict == .foreign, let sent, let mine = lastSealed {
            // WHAT differed, not just that something did. Equal lengths with a
            // differing prefix is a STALE chain (the value-transport hazard the
            // substitution above covers); different lengths is a different game
            // or a truncation, which is a different bug entirely.
            FlightRecorder.note("send-foreign",
                "in=\(sent.count)b/\(sent.prefix(4).map { String(format: "%02x", $0) }.joined()) "
              + "mine=\(mine.count)b/\(mine.prefix(4).map { String(format: "%02x", $0) }.joined())")
            if AnimLog.on {
                let ce = try? await kernel.peek(payload: mine)
                let se = try? await kernel.peek(payload: sent)
                AnimLog.say("markSent REFUSED - not my bytes. "
                    + "mine=[t\(ce?.turn ?? -1) r\(ce?.round ?? -1) actor\(ce?.lastActorSeat ?? -1)] "
                    + "sent=[t\(se?.turn ?? -1) r\(se?.round ?? -1) actor\(se?.lastActorSeat ?? -1)]")
            }
            // THE REBASE IS REFUSED; THE RELEASE IS NOT. The human pressed Send,
            // so the move can no longer be undone or its bubble deleted, and
            // holding its settlement past that point is a board that cannot be
            // moved by any input at all. See `releaseHoldForSend`.
            await endRefusedSend()
            return
        }
        // AND A REFUSAL CHANGES NOTHING. Not the base, and not `pending`
        // either: the staged moves are what the board is DRAWN from, so
        // dropping them while declining to rebase would walk the board back by
        // exactly the move the player just watched - a smaller version of the
        // same complaint. `sending` stays up too, so the move cannot be undone
        // or re-sent while we do not know what went out. Playing on clears it
        // (`apply`), as does an arrival.
        //
        // The other alternative - re-deriving the sent bytes from base+pending -
        // was rejected: a re-seal stamps a fresh send clock, so it would be a
        // DIFFERENT chain with a different digest from the one the thread
        // actually received, and the next move would name a parent nobody has.

        // READ THE NEW CHAIN FIRST, MUTATE AFTERWARDS - and mutate all of it
        // without an await in between.
        //
        // This used to empty `pending`, then suspend on the decode, then move
        // `base`. Between those two lines the controller said "nothing staged,
        // still on the OLD chain" - and since round 22 `base` + `pending` is
        // exactly what the board is rebuilt from, so any publish landing in
        // that window rendered THE BOARD BEFORE THE MOVE, with
        // `animAtomsBefore` still pointing at the previous bubble so it
        // animated that bubble's move to get there. 1.0(23), twice: "i just did
        // a cover. whwn i sent it strangely animated to the state before the
        // cover", and a round-ending good that "did some weird animation
        // sequence that ended up back with the ace of clubs covering the king
        // of clubs again". Reopening the bubble put it right because a cold
        // open has no such window.
        //
        // It was invisible before round 22 only by luck: `publish` read the
        // RESIDENT game, which still had the staged moves applied to it, so a
        // half-updated controller still rendered correctly. Making base+pending
        // the single source of truth is what turned the window lethal.
        //
        // A payload that will not DECODE leaves everything alone rather than
        // emptying `pending` on the way to a base it never reaches: that is the
        // same walk backwards, with no race needed to produce it at all.
        var adopted: MessageEnvelope?
        if verdict == .decode, let sent {
            adopted = try? await kernel.decode(payload: sent, viewer: mySeat)
            // …AND WHICH GAME THEY TURNED OUT TO BE, which is the one thing
            // about these bytes that is not knowable before the decode.
            //
            // A thread holds many games and every bubble in it stays tappable,
            // so "one game open, scroll up, tap a different game's bubble" is
            // an ordinary afternoon. The staged bubble is a DRAFT and Messages
            // offers no call to remove one, so it survives that tap sitting in
            // the input field - and the Send the human then presses arrives
            // here, on the board they switched TO. `foreign` cannot catch it:
            // that test is "did I seal these bytes", and this board has sealed
            // nothing, so it has no opinion. The verdict was REBASE.
            //
            // Which is not a wrong animation, it is the wrong GAME: `base`
            // would become the other game's chain, decoded MASKED FOR THIS
            // BOARD'S SEAT NUMBER - a seat that over there belongs to somebody
            // else, whose hand this board would then draw face-up.
            //
            // Owner, 1.0(37): "it should completely switch to that other game.
            // Not rebase, completely switch. If a bubble was staged, make the
            // bubble a noop." This is what makes the leftover draft a no-op on
            // the board that did not compose it. The chain itself is not
            // damaged and not discarded: it is still a legal, sealed move on
            // its own game, and it lands there for everyone - including this
            // device, next time it opens that game.
            // The id AND the deal: a rematch keeps the id.
            let sameGame = adopted.map { $0.gameId == gameIdString && $0.dealTag == dealTag }
            // NOTES 4/5: AN ARRIVAL MAY HAVE RACED THE SEND. Between the tap on
            // Send and this line the board can have adopted another chain - an
            // arrival in the send window is adopted at once - and then these
            // bytes are not the board's next state but a rival to the one it
            // shows. Which of the two the board keeps is the kernel's
            // (MSG_TURN_SEND_OVERTAKEN): the relation of the sent bytes to the
            // chain the board stands on and, for siblings, Rule P. Both are
            // byte comparisons that adopt nothing.
            var fate: TurnWire.StagedFate?
            var sentWins: Bool?
            if Self.sendRespectsArrivals, adopted != nil, sameGame == true,
               let shown = basePayload {
                fate = try? await kernel.stagedFate(staged: sent, arrived: shown)
                if fate == .superseded {
                    sentWins = (try? await kernel.preferred(shown, sent)).map { $0 > 0 }
                }
            }
            verdict = verdictNow(adopted != nil, sameGame, fate, sentWins)
            if verdict == .overtaken {
                FlightRecorder.note("send-overtaken",
                    "an arrival moved the board \(fate == .landed ? "past" : "away from") the sent bytes - board unchanged")
                AnimLog.say("markSent REFUSED - an arrival raced the send (\(String(describing: fate)))")
                // The rebase is refused; the release is not (`releaseHoldForSend`).
                await endRefusedSend()
                return
            }
            if verdict == .otherGame {
                FlightRecorder.note("send-othergame",
                    "sent game \(adopted?.gameId ?? "?") != board \(gameIdString) - board unchanged")
                AnimLog.say("markSent REFUSED - another game's chain "
                    + "(\(adopted?.gameId ?? "?") vs \(gameIdString))")
                // The same shape as every other refusal in this function: the
                // REBASE is refused, the release is not (see `releaseHoldForSend`).
                await endRefusedSend()
                return
            }
            if verdict == .unreadable {
                FlightRecorder.note("send-unreadable", "kept the board on its staged move")
                AnimLog.say("markSent: the sent bytes will not decode - board unchanged")
                // The board keeps its staged move, but not its held settlement
                // and not the send window - see `releaseHoldForSend`.
                await endRefusedSend()
                return
            }
        }
        // ---- NO `await` PAST THIS LINE until the state is whole again ----
        // `sending` is cleared before the guard below: one left standing by an
        // ordinary early return is an Undo pill that never comes back.
        sending = false
        // NO BYTES AT ALL. With nothing staged there was no send of ours to
        // account for (NOOP) and nothing is held. WITH MOVES STAGED, keep them
        // (BLIND): the answer a refusal gets, and for the same reason - the
        // staged moves are what the board is DRAWN from, so dropping them
        // without a base to replace them walks the board back by exactly the
        // move the player just watched. Only reachable if a seal never happened
        // (`lastSealed` nil with `pending` full), which the staging path does
        // not allow; kept as the floor under a value that has gone missing once
        // already.
        guard let sent else {
            if verdict == .blind {
                FlightRecorder.note("send-blind", "kept the staged move - no chain to rebase onto")
                releaseHoldForSend()
                await refresh()
            }
            return
        }
        pending = []
        lastChangeWasUndo = false
        if let env = adopted {
            base = .continuation(payload: sent)
            parent8 = Self.firstEight(hex: env.digest)
            // My own seal appended my nickname if the parent had not named me
            // yet (`sealJoins`), so the roster comes back from the wire rather
            // than being patched here - the same way `adopt` takes it.
            joins = env.joins
            names = Dictionary(env.joins.map { ($0.seat, $0.name) },
                               uniquingKeysWith: { a, _ in a })
            adoptBaseFacts(env, payload: sent)
            // The base MOVING is the fact the animation boundary follows, so it
            // belongs in the trail beside the stream that then runs. A send that
            // replays the bubble before it is either this note missing (the
            // rebase never happened) or this note carrying the old boundary.
            FlightRecorder.note("send-rebase", "turn \(env.turn) atoms \(env.atomsBefore)")
        }
        // THE HELD SETTLEMENT IS RELEASED HERE, and only here. The move is in
        // the thread now: there is no undo left and no bubble left to delete,
        // so the deal it dealt is finally the player's to see. The board picks
        // these up on the view change the `refresh` below publishes.
        releaseHoldForSend()
        await refresh()
        // Round-8 #4: the final move is committed to the thread (no undo left),
        // so this game's stored hand arrangement has nothing left to order.
        if view?.isOver == true { store.clearHandOrder(gameId: handOrderKey) }
    }

    /// Undo the last staged action by rebuilding the base and replaying all but
    /// the last pending action (§10). No-op if nothing is pending.
    public func undo() async {
        // Same guard as `apply`: the retraction IS an undo of everything
        // staged, already in flight - a second one racing it would fly cards
        // that are already flying.
        guard !conflictRetracting else { return }
        guard !pending.isEmpty else { return }
        // ONE assignment, no await, no replay.
        //
        // This used to empty `pending`, rebuild the base, and then re-apply the
        // survivors one at a time - so for the length of that rebuild the
        // controller said "this chain, nothing staged", and every step of the
        // replay was another partial state. Since round 22 the board is rebuilt
        // from `base` + `pending` on every read, which makes all of that both
        // redundant (nothing depends on what the kernel happens to hold) and
        // dangerous (each intermediate is a board a publish can land on). The
        // survivors were legal as a whole list, so they are legal as a prefix
        // of it - dropping the last one cannot invalidate the ones before it.
        let keep = Array(pending.dropLast())
        pending = keep
        // The undone move may be the one whose settlement is being held. The
        // board no longer contains it, so the hold has nothing left to
        // describe - dropped, not released.
        dropHold()
        // An earlier staged move can END A BOUT just as well as the undone one
        // did (cover, cover-that-swept, undo the throw-in that followed): what
        // survives the undo is held on exactly the same terms.
        if !keep.isEmpty { await captureSettlement() }
        // note 10: set BEFORE refresh() - the state may legally go
        // battles→empty here (undoing the move that opened a bout), and
        // flyBoutEndToDiscard must not mistake that for a real bout end and
        // replay the PREVIOUS bout's draws.
        lastChangeWasUndo = true
        await refresh()
    }

    /// What the caller must do to the INPUT FIELD after `cancelStage` has done
    /// what it does to the GAME. The kernel's `msg_turn_cancel`, retyped.
    public enum StageCancel: Sendable, Equatable {
        /// Nothing happened; the board is exactly as it was.
        case noop
        /// A move came back off the chain and the shorter one still needs a
        /// bubble - re-stage.
        case restage
        /// A move came back off the chain and nothing is staged now. Do NOT put
        /// a bubble back: the human deleted the one there was.
        case clear
    }

    /// THE HUMAN X-ED THE STAGED BUBBLE OUT OF THE INPUT FIELD.
    ///
    /// Owner: "X-ing the staged bubble should be the SAME as hitting the undo
    /// button. If the player has ALREADY undone via the button, then X-ing the
    /// bubble is a NO-OP." So this is `undo()` - the one that is already here,
    /// not a second walk back that would have to agree with it - behind the
    /// kernel's gate, and it answers what the input field owes.
    ///
    /// The gate is `msg_turn_cancel` rather than a `guard` here because it is a
    /// rule and not a formality: it is what makes the cancel idempotent with an
    /// undo that already happened (a stage-then-undo leaves the BASE state
    /// staged, and X-ing THAT must not take a second move back), and what keeps
    /// a cancel out of the send window and out of a retraction already flying.
    public func cancelStage() async -> StageCancel {
        // Whatever the game owes, the FIELD is empty: the human deleted it.
        fieldBubble = nil
        switch TurnWire.cancel(chainState, pending: pending.count) {
        case .noop:    return .noop
        case .restage: await undo(); return .restage
        case .clear:   await undo(); return .clear
        }
    }

    /// The joins to seal: the parent's, plus MY seat if it wasn't named yet - a
    /// joiner appends their own nickname the first time they act (§5.2), so a 2p
    /// opponent stops showing as "Seat 2" once they reply. Seat order preserved.
    var sealJoins: [MessageJoin] {
        if joins.contains(where: { $0.seat == mySeat }) { return joins }
        let mine = MessageJoin(seat: mySeat, name: MessageGameStore.shared.nickname)
        return (joins + [mine]).sorted { $0.seat < $1.seat }
    }

    /// Seal the staged chain into the next bubble's payload. The kernel derives
    /// turn/round from the body it writes, so a device cannot emit a chain it
    /// would itself reject. Phase is FINISHED if my move ended the game, else LIVE.
    /// Throws if nothing is staged on a genesis game (see `isGenesis`).
    ///
    /// `sentAt` is the round-16 send clock and defaults to this device's own -
    /// the receiving defender's 15-second pickup hold measures from it. The
    /// only caller that passes anything else is the test that pins what a
    /// CLOCKLESS (pre-round-16, format 2) bubble does, which is nothing.
    /// ROUND 20 SEALS THE CHAIN THIS CONTROLLER IS PLAYING, not whatever game
    /// happens to be resident when the send lands.
    ///
    /// It used to call `seal` directly, which reads the kernel's ONE resident
    /// game - and between the move and the send this board makes several
    /// separate trips through that actor, any of which a tap, a reload or a
    /// bubble snapshot can decode a different chain into. In a rematch that
    /// other chain is a WAITING lobby dealt at capacity EIGHT, and the bubble
    /// that came out was that lobby's untouched deal wearing this board's
    /// roster: eight hands of six, deck 4, seats 4-8 reading "Seat N" - on every
    /// screen in the chat, because it named the live chain as its parent and
    /// Rule P's child rule ranks a child above it.
    ///
    /// `resealFromBase` rebuilds from THIS controller's own base and pending
    /// moves and seals in one uninterruptible actor call, so the game it
    /// describes is the game those moves were made on by construction. Phase is
    /// decided in there, after the replay, for the same reason.
    /// The bytes this controller most recently SEALED - the only chain it can
    /// vouch for as "the one I am sending". See `markSent`.
    private var lastSealed: Data?

    public func stagedPayload(sentAt: Int = MessageKernel.clockNow()) async throws -> Data {
        FlightRecorder.note("seal", "\(pending.count) staged")
        do {
            let sealed = try await kernel.resealFromBase(sealBase, replaying: pending,
                                                   seat: mySeat,
                                                   gameId: gameId,
                                                   parent8: parent8,
                                                   joins: sealJoins,
                                                   sentAt: sentAt)
            lastSealed = sealed
            fieldBubble = sealed
            return sealed
        } catch {
            // The callers stage with `try?`, so a refusal is SILENT - which is
            // the right behaviour (staging nothing beats staging a bubble that
            // describes another game) and the wrong diagnostics. Leave a trail:
            // this is the one place that knows a send was refused and why, and
            // the flight recorder is the only evidence a field report can carry.
            FlightRecorder.note("seal-failed", "\(error)")
            throw error
        }
    }

    /// This controller's base, in the form the kernel's atomic reseal takes.
    /// The same two cases `rebuildBase` switches on - an undo already rebuilds
    /// from exactly these bytes, which is what makes replaying them at seal time
    /// a re-derivation rather than a second opinion.
    private var sealBase: MessageKernel.SealBase {
        switch base {
        case .continuation(let payload): return .continuation(payload: payload)
        case .genesis(let seed, let players): return .genesis(seed: seed, players: players)
        }
    }

    /// First 8 bytes of a hex digest, zero-padded - the parent-pointer tag (§7.4).
    public static func firstEight(hex: String) -> Data {
        var out = Data(); var i = hex.startIndex
        while out.count < 8, i < hex.endIndex {
            let j = hex.index(i, offsetBy: 2, limitedBy: hex.endIndex) ?? hex.endIndex
            if let b = UInt8(hex[i..<j], radix: 16) { out.append(b) }
            i = j
        }
        while out.count < 8 { out.append(0) }
        return out
    }
}
