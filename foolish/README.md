# Foolish

A дурак (Durak) card game.
Play it in a browser at **[www.foolish.cards](https://www.foolish.cards)**, or inside an iMessage thread with **Foolish for iMessage** on the App Store.

![A game of Foolish being played inside an iMessage thread: Eva types, her six of diamonds animates onto the board, and it is covered with the king of diamonds](media/foolish-showcase.gif)

One real exchange, inside an iMessage thread. She types, her card animates onto your open board, you answer with the king of diamonds, and your move animates back into the conversation.

**[The full 56 seconds, with sound off and three exchanges](https://github.com/alexsave/foolish/releases/download/v2.0.0/foolish-showcase.mp4)** - or [how it was cut](media/README.md).

That is the product.
The repository is a stranger thing, and this file exists because the previous version of it described a Next.js app with three languages and a C folder for bot research.
None of that is true any more.

## The one sentence

**There is exactly one implementation of Durak in this repository, it is written in C, and everything else is a way of reaching it.**

The website, the iPhone app, the iMessage extension, the backend (c_base, in C), a discrete-event network simulator and a set of frozen Rust benchmarks all run on [`c/src`](c/src).
Four separate build trees compile those same files: `c/Makefile`, the iOS xcframework, `foolyard/` and `rust/`.
None of them contains a rule.
A client that disagrees with the kernel is a bug in the client, and a good deal of the test suite exists only to say so out loud.

This was not a plan, it was a conclusion.
The TypeScript rules engine and the TypeScript bots were **deleted**, after a differential harness replayed about 100,000 mirrored actions plus 30,000 adversarial probes through both engines with identical seeds and byte-compared states, logs, events and rejection messages.
Zero divergence, so one of them was redundant.

By volume this stopped being a web app a while ago:

| | lines |
| --- | --- |
| C and headers | 93,026 |
| Swift | 65,667 |
| TypeScript and TSX | 50,956 |
| Markdown | 35,348 |

The Next.js client is 22,939 lines, which makes it the fourth-largest tree in the repo.
It has seven runtime npm dependencies.
2,024 commits and 201 pull requests since June 2025.

---

## Quick start

```bash
npm install
npm run dev          # http://localhost:3000
```

`predev` runs `npm run gen` first, and that matters more than it looks: **a large part of the TypeScript the client imports does not exist in git.**
[`shared/tools/structgen`](../shared/tools/structgen) and [`shared/tools/datagen`](../shared/tools/datagen) read the C through libclang at build time and write it.
A checkout without a working `clang` cannot build the website, which is why CI installs libclang and why [`shared/scripts/ci_llvm.sh`](../shared/scripts/ci_llvm.sh) exists.

The dev server needs the backend (c_base, `cbase serve` locally), configured through one client-exposed variable:

- `NEXT_PUBLIC_BACKEND_URL` (for example `http://127.0.0.1:8080`)

| Script | What it does |
| --- | --- |
| `npm run gen` | Regenerate the TS and Swift modules from the C. Ten other scripts run it first. |
| `npm run sounds` | Synthesise the placeholder sounds into `public/audio/gen/` (see [`docs/AUDIO.md`](docs/AUDIO.md)). `dev` and `build` run it first. |
| `npm run dev` / `build` / `start` | The website. |
| `npm run test:e2e` | The kernel through the shipped wasm, the client and the page in jsdom, against a kernel-backed stand-in for the backend (see [`e2e/README.md`](e2e/README.md)). |
| `npm run test:validate` | The 17 derived gates in `e2e/validation/`: node tests that read the repo's own files. |
| `npm run typecheck` | The app and the e2e suite, separately. |
| `npm run bot:game` | Headless bot-vs-bot games through the C kernel. |
| `npm run metrics` | The numbers the `metrics` workflow posts on a pull request. |

```bash
cd c && make tests           # 200 C tests in one binary
make -C c difftests          # the differential suites
make -C c tests-asan         # the same, under ASAN + UBSAN
```

For the Apple side see [`ios/README.md`](ios/README.md); for the engine, [`c/README.md`](c/README.md).

---

## The map

```
c/            THE KERNEL, codename cnitro. 39,417 lines in c/src alone.
  src/        rules, legality, dealing, per-seat view masking, the replay
              codec, four wire formats, the animation planner, the table and
              session layer, the post-game analyser, 21 bot strategies, an
              exact endgame solver, and 8 CLI tools.
  i18n/       every string all three products render, as C data: 25 languages
              x 388 keys, no holes. Linked by nothing - it is a generator's
              source, not a translation unit (see below).
  ios/        the flat `fio_*` C bridge, 117 functions.
  wasm/       the WebAssembly entry points.
  tests/      11 files, 18,134 lines, including three differential harnesses.
  tools/      research tooling: the precomputed endgame book, a retrograde
              solver, a wasm section analyser, transposition-table dataviz.

sdk/          One thin binding per language. No game logic lives here, ever.
  ts/         wasm instances, FFI, packed wire layouts. Loaded by the website
              and the e2e harness.
  swift/      EngineC.swift plus the codecs. Compiled into FoolishKit.

tools/        structgen reads struct LAYOUT and never a value; datagen reads
              table CONTENTS and never a layout. Both via libclang. Both emit
              TypeScript and Swift.

src/          The Next.js client. Routes: /, /:game_id, /about, /tutorial,
              /dashboard, /leaderboard, /history, /m/:payload, /delete-account.
  oracle/     the Infinite Oracle - in-browser move-strength analysis over a
              paused replay decision (docs/INFINITE_ORACLE_DESIGN.md).
  utils/      procedural texture generation: fractal, wool, wood, concrete.

server/       Host-neutral backend code. api/ is the contract the web still
              imports and is 157 lines, because the kernel does the work. The
              deployed backend is c_base/ at the repo root (C, on an AWS VM).
              (The old native C server, impls/native/, was retired 2026-10-17; the last tree is in git at 56ad0609.)

ios/          Ten Xcode targets, generated from project.yml by xcodegen.
  FoolishKit/      the shared UI framework, extension-safe by construction.
  FoolishMessages/ the iMessage extension - the shipping product.
  FoolishNet/      the only module that talks to the backend (through the
                   kernel's client), enforced by a lint script that fails the build.
  WatchUI/         a finished watchOS design, parked and deliberately not built.
  Tools/rig/       drives the real extension inside Apple's real Messages app
                   on a simulator, deterministically, for QA and store photos.

e2e/          198 files: the kernel through the shipped wasm, the client and
              the page in jsdom, against a kernel-backed backend stand-in.
  validation/ derived gates: tests that walk the repo and assert about it.

foolyard/     a discrete-event simulation of the whole table: simulated server,
              real kernel, clients on modelled wires, time as a number that
              only moves when an event says so.
rust/         a frozen experiment whose answer was "do not rewrite the kernel
              in Rust". Built by nothing. Read its README before assuming.
experiments/  a WASM Component Model bake-off. A recorded negative result.
offlinefun/   the PWA and service-worker layer.
docs/         62 design documents.
```

---

## The kernel

`c/src` is the engine, and the split inside it is roughly half rules and half bots:

| | lines |
| --- | --- |
| pure rules core (`game`, `legal`, `deal_rng`, `card`, `view`) | 3,484 |
| replay codec | 3,743 |
| wire formats (action, events, the iMessage envelope) | 3,840 |
| animation planner | 2,965 |
| table and session layer | 3,098 |
| post-game analyser | 1,504 |
| 21 bot strategies and their infrastructure | 18,796 |

It ships as WebAssembly to the web and as a static `xcframework` to Apple, both built from those same sources by a 1,411-line `c/Makefile` that is mostly prose, and it is linked natively into c_base, which compiles the same files with its own source list.

**A move is bytes the whole way.**
It leaves the browser as a packed action wire, the exact bytes the client's own wasm validated, POSTed as a binary body to c_base's `/v1/action`.
The server maps the caller to a seat and hands the bytes to the kernel, which in one synchronous section loads the persisted state blob, validates and applies the move, finalizes a win, and emits the new blob plus a per-recipient masked animation stream.
"You only see your own hand" is computed in [`c/src/view.c`](c/src/view.c), not in TypeScript.
The blob commits under an optimistic-concurrency compare-and-swap, then pushes over c_base's binary stream to each player's own topic plus a public spectator topic.
The client decodes back to JavaScript only at the React render boundary.

**The strings are C too.**
[`c/i18n`](c/i18n) holds 25 languages and 388 keys as designated initializers, one file per language, and `shared/tools/datagen` writes both the website's table and FoolishKit's from them.
Neither host is the other's upstream, which was the whole problem before: the phone carried 25 languages in a 5,063-line Swift table while the website carried three in TypeScript, they shared ten key names, and they disagreed about sixteen of the thirty cells those ten covered.
Per-language files rather than one grid is a bundle decision, so a visitor downloads the one language they read.
None of it is linked into anything, because 25 languages is about 150 KB of string data and the shipped wasm has an 80 KiB budget.
That is not a comment you have to trust: a test gunzips the shipped module and searches it.

**The bot roster is C.**
[`c/src/bot_roster.c`](c/src/bot_roster.c) is the single source of truth for what a named bot *is*, read by c_base's bot seeding (`c_base/src/store/store.c`), the iOS bridge and the wasm.
The ladder players meet runs `random` → `simple_heuristic` → `handwritten` → `espresso` → `robusta` → `firecracker` → `gunpowder` → `blackpowder` → `cordite` → `octogen`.
Ten more brains exist for the arena only ([`c/src/strategy.h`](c/src/strategy.h)), and none of them has a roster row.
Three research bots - `semtex`, `torpex` and the cheating-ceiling probe `novichok` - were retired and their code removed; their strategy ids stay retired rather than being handed out again.
Cordite is a belief-constrained determinized Monte-Carlo player with an exact endgame solver that deduces hidden information rather than peeking, under a strict no-LLM, no-cheating contract.
Octogen is built on it and sits at the top.

---

## Nothing crosses a language boundary by hand

`shared/tools/structgen` asks clang for *shape* and never reads a value.
`shared/tools/datagen` asks for *contents* and never reads a layout.
Between them, the TypeScript and Swift that describe C structures and C tables are build outputs, regenerated on every lane and committed nowhere.

The generated files are not in git on purpose, and the reason is a specific incident: a committed artifact under the generated directory was excused from the freshness check by one `diff -x` flag and rotted for months.
So `gen.sh --check` no longer asks "does the committed copy match".
It generates twice, in two processes into two temporary trees, and refuses a difference.

The other half of that handshake is a layout hash.
Every wasm and iOS module is compiled with `-DSG_LAYOUT_HASH=<hash of its own struct layout>` and the host verifies it on first call.
A stale module is a startup refusal, never a silently wrong byte offset.
That guard exists because the alternative already happened: a kernel fix that shipped, was tested, and was absent.

---

## The side projects

Several things in here would be their own repository anywhere else.

**structgen, and its sibling datagen.**
[`shared/tools/structgen`](../shared/tools/structgen) is a libclang program: it loads the kernel's headers through clang's own parser, asks the real compiler for the real layout of a struct under one target's flags, and writes TypeScript accessors over wasm32 linear memory and Swift value snapshots over the natively-linked struct.
The same header is a different shape on each: a pointer is 4 bytes on wasm32 and 8 on iOS, so the offsets cannot be shared, only derived.
[`shared/tools/datagen`](../shared/tools/datagen) is the mirror image, reading a `static const` table's initializers instead of its layout, which is what turns 25 C files of translations into 25 modules per host.
Between them they are the reason no offset and no string in this repo is typed twice, and they are a compiler-adjacent tool that happens to live in a card game.

**The replay codec.**
[`c/src/replay.c`](c/src/replay.c) encodes a complete finished game into a single integer with rANS entropy coding and base32s it into a URL short enough to stay inside QR alphanumeric mode.
One shared driver runs encode and decode.
Derived events cost zero bits, every hidden card's identity is entropy-coded at the moment it is dealt, and an optional blob packs player names and per-move timing spanning nanoseconds to weeks.
The server verifies the round trip byte for byte before persisting.

**The iMessage game runs entirely on the players' devices.**
The entire game state rides the `MSMessage` URL and is replayed locally on each device, 2 to 8 players.
The shipped extension links no network stack at all, and that is verified on the archive rather than asserted: `otool -L` shows no CFNetwork or Network.framework, and a symbol grep for websocket and URLSession returns nothing.
Keeping the bot ladder out of that bundle takes enforcement at two levels, C archive and Swift module, because either one alone can be undone by link order.

**Procedural rendering.**
Almost every surface is computed in the browser and cached in IndexedDB rather than downloaded: a Barnsley-fern IFS fractal, woven wool, parametric wood grain, seeded-noise concrete.
The one exception is the Khokhloma card-back pattern, which is a real PNG.

**The Infinite Oracle.**
In-browser move-strength analysis over a paused replay decision, with a second shared-memory-threaded wasm build behind a cross-origin-isolation flag that is off by default because its blast radius is the whole site rather than the replay route.

**foolyard.**
A single-threaded deterministic process simulating the server, the clients and the wires between them, with the real kernel deciding every rule.
It exists to reach states a fuzzer structurally cannot: stale-version moves landing, interleaved bot cycles, double-applied retransmits.
It found that a push-only unordered transport strands a client at zero packet loss.

**rust/.**
Four kernel hot paths ported to safe Rust once, benchmarked against the shipped C, and frozen.
The answer the experiment produced was "do not do the rewrite", and its README opens by telling future readers to stop assuming someone is mid-port.

---

## Tests

`npm run test:e2e` runs the **actually shipped** kernel through the same wasm the browser loads, the real client reconciliation, and the real page tree in jsdom.
Only the page's one seam to the backend, `src/common/backend.ts`, is stood in for, and what stands in serves real kernel-made envelopes and pushes.
The server is c_base, and its own tests (`c_base/test`) cover the routes, both stores, the push stream and a smoke that plays whole games against `cbase serve`.
Nothing about gameplay is mocked, and the fuzz and rearrange suites have found real card-duplication exploits; the ones whose every question was for the kernel now live in `c/tests/tests.c`.

`e2e/validation/` is a different animal: gates that **derive** their answer by walking the repo, because a hand-written list rots silently and several already did.
The generated modules must match what the C currently says.
The i18n source of truth must stay in C.
The Apple App Site Association must name the Team ID the Xcode project actually signs with.
Every one of those was written because the un-derived version of it had already failed green.

On the C side, `c/tests/tests.c` is 9,972 lines and 200 tests in a hand-rolled single-binary harness, alongside three differential suites that check the bitboard rollout engine, the apply path and the solver against the struct engine.

Nine GitHub Actions workflows build Foolish: `web_aws` (the site's compile gate and deploy), `c_base` (the backend's tests and deploy), `wasm`, `memory`, `validate`, `coverage`, `foolyard`, `ios`, and `metrics`.
The Apple suite (847 Swift tests plus snapshot tests) runs on a Mac by hand via `ios/scripts/mac_tests.sh`, deliberately, because macOS Actions minutes bill at ten times Linux.

---

## Deploy

**CI builds and deploys, on AWS.**
[`.github/workflows/web_aws.yml`](../.github/workflows/web_aws.yml) generates the modules and builds the static export with libclang present; on a pull request it is the compile gate.
On every push to `main`, [`.github/workflows/c_base.yml`](../.github/workflows/c_base.yml) runs every backend gate and that same build, then its `deploy` job runs `../cbase/tools/cbase deploy` from this folder ([`cbase.conf`](cbase.conf)): the server on the `cbase-vm` instance, `out/` into the web bucket, and the `cbase-app-foolish` stack's two CloudFront distributions.
It assumes one GitHub OIDC role ([`c_base/providers/aws/ops/github_oidc.yaml`](../c_base/providers/aws/ops/github_oidc.yaml)); [`c_base/RUNBOOK.md`](../c_base/RUNBOOK.md) "GitHub deploys" has the rest.

The shipped wasm is a **build output**, like `sdk/ts/gen`: [`scripts/wasm_build.sh`](scripts/wasm_build.sh) is the one entry point, every lane that loads a module builds it, and nothing is committed.
It used to be built by hand on a Mac and committed, which needed two gates to hold it up - a freshness check that compared commit *order* because it could not compare bytes, and a `WASM_STAMP` committed beside the artifacts to prove a human had run `make`.
Neither caught the drift it was written for: `public/oracle.wasm.gz` sat unrebuilt for three weeks and served one seat the opposite endgame verdict, and it was behind again by exactly one raw byte on the day they were deleted.
What made the change safe is a measurement - with the toolchain pinned (clang 22.1.8 + binaryen 130, [`shared/scripts/ci_llvm.sh`](../shared/scripts/ci_llvm.sh)) the raw module is byte-identical on macOS arm64, Linux arm64 and Linux x86_64 - so `wasm_build.sh --check` can build twice and refuse a difference, which is a stronger question than any freshness gate could ask.

---

## Where to read next

- [`c/README.md`](c/README.md) and [`c/CORDITE.md`](c/CORDITE.md) for the engine and the bots.
- [`sdk/README.md`](sdk/README.md) for why the bindings are thin.
- [`ios/README.md`](ios/README.md) for the Apple targets and the bootstrap.
- [`e2e/README.md`](e2e/README.md) for the test matrix.
- [`docs/ARCHITECTURE_REVIEW.md`](docs/ARCHITECTURE_REVIEW.md) for the July 2026 audit, which predates c_base and is kept as history.
- [`docs/PROTOCOL.md`](docs/PROTOCOL.md) for the wire, and [`c_base/DESIGN.md`](../c_base/DESIGN.md) for the server.
- [`ROADMAP.md`](ROADMAP.md) for the feature-gap review, which is dated July 2026 and predates the C consolidation.
