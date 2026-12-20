// LiveArrivalRoleMarkTests - NOTE 2, the BOARD half: "Live arrival good take a
// while to show up?"
//
// A good that does not close the bout (three or more seats) emits no step, so
// the arrival's stream is legitimately empty and the only thing that changes
// is a role mark: the attacker's sword turns into the check.
// LiveArrival4pTests pins that the controller hands the board that change;
// these tests mount the REAL board on the controller, deliver the bubble the
// way GameSurface.seatOnBoard does, and read back what every seat's mark is
// drawing once the board is at rest.
//
// THE MECHANISM. The board's view-change router (`flyBoutEndToDiscard`) sends
// every arrival to the open-replay and reported "a sequence owns the roles",
// while the open-replay returned on an empty stream without starting one. So
// the `!sequenced` role sync in the board's `onChange` never ran, and a warm
// board kept drawing the marks of the bubble before (the ledger's roles
// outlive the view) until some later sequence happened to sync them.
// THE FIX makes the open-replay say whether it started a sequence and the
// router return that, so the one existing role sync for unsequenced view
// changes owns this case too (flag `arrival.emptyroles`, ships on).
//
// WARM, ON PURPOSE. A board that has never synced its roles draws the live
// view, so the defect only shows on a board that has already played a
// sequence - the cold open of the covered table below, whose cover is a real
// stream - which is every board a live arrival lands on in practice.
//
// The probe is `MessageTableView.drawnMarks` / `drawnRoles` (DEBUG), filled by
// the `traceMark` call every seat's mark already makes when it is drawn.

import XCTest
import SwiftUI
@testable import FoolishKit

@MainActor
final class LiveArrivalRoleMarkTests: XCTestCase {

    private var window: UIWindow?

    /// The probe is static, so one test's marks must not become the next one's
    /// history.
    override func setUp() async throws {
        try await super.setUp()
        MessageTableView.resetDrawnMarks()
    }

    /// Take the board down and let it go before the next test runs, so the
    /// next test does not start with this board's teardown still in flight
    /// (the same pause LiveArrivalNothingBubbleTests takes). It is NOT what
    /// keeps MemoryProfileTests honest any more: that test reads process-wide
    /// memory, and a pause here only ever moved the stray allocation out of
    /// its window on a quiet Mac. It now takes the best of three trials, which
    /// a stray allocation cannot reach on any Mac.
    override func tearDown() async throws {
        window?.isHidden = true
        window?.rootViewController = nil
        window = nil
        try? await Task.sleep(nanoseconds: 300_000_000)
        try await super.tearDown()
    }

    /// The board, mounted for real in the app test host, on a controller that
    /// has NOT begun - so the board's own `.task` begins it and the cold open
    /// runs through the same view change a tapped bubble does.
    private func mount(_ f: LiveArrivalFixture, seat: Int,
                       on bubble: ChainBubble) throws -> MessageTurnController {
        let scene = try XCTUnwrap(UIApplication.shared.connectedScenes
            .compactMap { $0 as? UIWindowScene }.first, "needs the app test host")
        let c = MessageTurnController(parentPayload: bubble.payload, parent: bubble.env,
                                      mySeat: seat)
        let w = UIWindow(windowScene: scene)
        w.rootViewController = UIHostingController(
            rootView: MessageTableView(controller: c, onSend: { _, _ in }))
        w.makeKeyAndVisible()
        window = w
        return c
    }

    /// Wait for the board to come to rest: no sequence running, for long
    /// enough that a role flip or a closing beat would have shown up.
    ///
    /// The deadline is a hang guard (see LiveArrivalNothingBubbleTests.waitFor):
    /// a board at rest returns as soon as it has been quiet for a second.
    private func settle(_ what: String) async {
        let deadline = Date().addingTimeInterval(120)
        var quietSince: Date?
        while Date() < deadline {
            try? await Task.sleep(nanoseconds: 50_000_000)
            if BoardAnimator.isSequencing { quietSince = nil; continue }
            if quietSince == nil { quietSince = Date() }
            if Date().timeIntervalSince(quietSince!) > 1.0 { return }
        }
        XCTFail("\(what): the board never came to rest")
    }

    /// The marks the board is drawing must be the game's, at rest, and no seat
    /// may have drawn the same mark twice since `MessageTableView.resetDrawnMarks`
    /// (a mark that comes back is a mark that animated twice).
    private func assertMarksAtRest(_ c: MessageTurnController, _ what: String,
                                   file: StaticString = #filePath, line: UInt = #line) {
        guard let view = c.view else { return XCTFail("\(what): no view", file: file, line: line) }
        XCTAssertEqual(MessageTableView.drawnRoles, MessageTableView.RoleState(view),
                       "\(what): the board is drawing stale role marks at rest "
                       + "(marks drawn: \(MessageTableView.drawnMarks))", file: file, line: line)
        for (seat, history) in MessageTableView.drawnMarks {
            XCTAssertEqual(Set(history).count, history.count,
                           "\(what): seat \(seat)'s mark came back to one it had left: \(history)",
                           file: file, line: line)
        }
    }

    // MARK: - the non-closing good (note 2)

    func testANonClosingGoodArrivingOnAWarmBoardTurnsTheSwordAtThreeSeats() async throws {
        try await nonClosingGoodsTurnTheirSwords(players: 3, goods: 1)
    }

    /// Four seats: two goods in a row, each arriving on the board the last one
    /// left - the good-run of the owner's 4p session.
    func testNonClosingGoodsArrivingOnAWarmBoardTurnTheSwordsAtFourSeats() async throws {
        try await nonClosingGoodsTurnTheirSwords(players: 4, goods: 2)
    }

    private func nonClosingGoodsTurnTheirSwords(players: Int, goods: Int) async throws {
        let f = try await LiveArrivalFixture.coveredTable(players: players)
        let c = try mount(f, seat: f.defender, on: f.root)
        await settle("\(players)p cold open")
        XCTAssertFalse(c.openReplayEvents.isEmpty,
                       "\(players)p precondition: the cold open is a real sequence, so the board is warm")
        assertMarksAtRest(c, "\(players)p cold open of the covered table")

        var parent = f.root
        for seat in f.attackers.prefix(goods) {
            let x = try await f.good(seat, after: parent)
            MessageTableView.resetDrawnMarks()
            await f.arrive(x, at: c)
            XCTAssertEqual(c.basePayload, x.payload)
            XCTAssertTrue(c.openReplayEvents.isEmpty,
                          "\(players)p: a non-closing good has no step [\(c.openReplayEvents.kindNames)]")
            await settle("\(players)p good by seat \(seat)")
            XCTAssertEqual(MessageTableView.drawnMarks[seat]?.last, "check",
                           "\(players)p: seat \(seat) said good and the board still draws "
                           + "\(MessageTableView.drawnMarks[seat] ?? [])")
            assertMarksAtRest(c, "\(players)p after seat \(seat)'s good arrived")
            parent = x
        }
    }

    func testTheFixShipsOn() {
        XCTAssertTrue(MessageTableView.opensEmptyWithRoleSyncByDefault)
    }

    // MARK: - a role change landing inside an earlier stream (item 3)

    func testTheClosingBeatFixShipsOn() {
        XCTAssertTrue(MessageTableView.closingBeatReadsLiveViewByDefault)
    }

    /// The good is not shown to this viewer while the throw-in is uncovered;
    /// what is pinned is that the board rests on the view's own marks.
    ///
    /// A throw-in arrives (a real stream: its card flies), and while it is
    /// still flying a non-closing good by ANOTHER attacker arrives. The good's
    /// stream is empty, so it starts no sequence and the board's `onChange`
    /// turns that attacker's sword into the check at once - and then the
    /// throw-in's closing beat synced the roles to ITS OWN final view, which
    /// predates the good, and turned the check back into a sword. The board
    /// then drew the sword at rest over a seat that had said good.
    ///
    /// Layer: the controller seam (host doc N6) with the real board mounted.
    /// Two arrivals this close cannot be produced through simulator Messages
    /// (host doc L12, N3), so this claims nothing about host delivery, only
    /// what the board does with two bubbles that did arrive in this order.
    func testAHiddenGoodArrivingDuringAThrowInsFlightLeavesTheSword() async throws {
        var throwIn: (seat: Int, move: Move)?
        var gooder = -1
        let f = try await LiveArrivalFixture.coveredTable(players: 4) { f in
            for a in f.attackers {
                guard let m = try await f.legal(a, on: f.root).first(where: { $0.type == .attack })
                else { continue }
                let x1 = try await f.play(a, m, after: f.root)
                for b in f.attackers where b != a {
                    if try await f.legal(b, on: x1).contains(where: { $0.type == .good }) {
                        throwIn = (a, m); gooder = b
                        return true
                    }
                }
            }
            return false
        }
        let (a, m) = try XCTUnwrap(throwIn)
        let c = try mount(f, seat: f.defender, on: f.root)
        await settle("4p cold open")
        let x1 = try await f.play(a, m, after: f.root)
        let x2 = try await f.good(gooder, after: x1)

        MessageTableView.resetDrawnMarks()
        await f.arrive(x1, at: c)
        XCTAssertFalse(c.openReplayEvents.isEmpty, "precondition: the throw-in is a real stream")
        // Into its flight before the good lands.
        let deadline = Date().addingTimeInterval(120)   // a hang guard, as in `settle`
        while !BoardAnimator.isSequencing, Date() < deadline {
            try? await Task.sleep(nanoseconds: 10_000_000)
        }
        XCTAssertTrue(BoardAnimator.isSequencing, "precondition: the throw-in's stream is playing")
        await f.arrive(x2, at: c)
        XCTAssertTrue(c.openReplayEvents.isEmpty, "precondition: a non-closing good has no step "
                      + "[\(c.openReplayEvents.kindNames)]")
        XCTAssertTrue(BoardAnimator.isSequencing,
                      "precondition: the good landed while the throw-in was still playing")
        await settle("4p throw-in then good")
        // The throw-in is uncovered, so the kernel does not show another
        // seat's good to this viewer (game_viewer_good_mask): the sword stays.
        XCTAssertNotEqual(MessageTableView.drawnMarks[gooder]?.last, "check",
                          "seat \(gooder)'s good is hidden while the throw-in is uncovered, "
                          + "and the board draws \(MessageTableView.drawnMarks[gooder] ?? [])")
        assertMarksAtRest(c, "4p after a good landed inside a throw-in's stream")
    }

    // MARK: - controls

    /// THE 2P CONTROL: the closing good is a full sequence (sweep, refill, role
    /// hand-off) and ends with the marks right, each turned once.
    func testTwoSeatsTheClosingGoodSweepsAndEndsWithTheRightMarks() async throws {
        let f = try await LiveArrivalFixture.coveredTable(players: 2)
        let c = try mount(f, seat: f.defender, on: f.root)
        await settle("2p cold open")
        let x1 = try await f.good(f.attackers[0], after: f.root)
        MessageTableView.resetDrawnMarks()
        await f.arrive(x1, at: c)
        XCTAssertTrue(c.openReplayEvents.sweepsTheTable,
                      "2p closing good [\(c.openReplayEvents.kindNames)]")
        await settle("2p closing good")
        assertMarksAtRest(c, "2p after the closing good")
    }

    /// A COLD OPEN of a non-closing good keeps what it did: its stream is empty,
    /// so it draws the bubble's own roles from the first paint and turns
    /// nothing.
    func testAColdOpenOfANonClosingGoodDrawsItsRolesAndTurnsNothing() async throws {
        let f = try await LiveArrivalFixture.coveredTable(players: 3)
        let a = f.attackers[0]
        let x1 = try await f.good(a, after: f.root)
        MessageTableView.resetDrawnMarks()
        let c = try mount(f, seat: f.defender, on: x1)
        await settle("3p cold open of a good")
        XCTAssertTrue(c.openReplayEvents.isEmpty, "[\(c.openReplayEvents.kindNames)]")
        XCTAssertEqual(MessageTableView.drawnMarks[a], ["check"],
                       "a cold open of a good draws the check and nothing else")
        assertMarksAtRest(c, "3p cold open of a good")
    }
}
