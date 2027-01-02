# The Steam store page

Draft. Alex approves the text before it goes to Steamworks.

## Basic info

- Name: Foolish
- Price: $4.99
- Platforms: Windows, macOS, Linux
- Genre: Casual, Strategy
- Tags: Card Game, Multiplayer, Online PvP, Strategy, Casual, Turn-Based Tactics, 2D, Competitive
- Features: Online PvP, Steam Achievements
- Requires: an internet connection for all play. Steam signs the player in to a foolish.cards account.
- Support: https://foolish.cards/support.html
- Privacy: https://foolish.cards/privacy.html

## Short description (300 characters at most)

Durak, the Russian card game where nobody wins and one player loses. Attack, cover, pass the trouble on, and get rid of your cards before everybody else. Play online with 2 to 8 players, against friends or against eight bots named after cities.

## About this game

Durak means "fool". Everybody tries to empty their hand, and the last player with cards is the fool.

**How a bout goes.** One player attacks with cards of one rank. The defender covers each card with a higher one of its suit, or with a trump. Or the defender passes the attack to the next player with a card of the same rank. Or the defender picks everything up. Meanwhile the others throw in more.

**What is different here.** I brought this game to school years ago, and it got muddled up over a lot of lunches, usually with 8 players. Throw-ins are first come, first served. You can attack with as many cards as the defender holds, even if that is more than 6. It gets crazy with a full table.

- 2 to 8 players online, in private games or open tables
- Eight bots named after cities, from Miami, who plays anything, to Moscow
- The same players and the same games as foolish.cards: a friend can join from a browser
- Ratings and a leaderboard
- 30 achievements
- 25 languages

## System requirements

| | Windows | macOS | Linux |
|---|---|---|---|
| System | Windows 10, 64-bit | macOS 11 | 64-bit, glibc 2.28 |
| Graphics | OpenGL 3.3 | Any Mac with macOS 11 | OpenGL 3.3 |
| Memory | 1 GB | 1 GB | 1 GB |
| Storage | 150 MB | 200 MB | 120 MB |

## Content survey

- Violence, sex, drugs, gambling: none. Cards are played for points, with no money or stake.
- Players see each other's names. The names go through the server's name filter. There is no chat.
- Content made with AI: yes, pre-generated (Alex, 2027-01-02). The sound and the translations were made with AI. The wood, the wool and the fern are Alex's own work, and so is the English text. Nothing is generated while the game runs.

The text for the AI section, which players see on the store page:

> The sound effects were made with AI tools. The game's text was written in English by the developer and translated into the other languages with AI. The artwork was made by the developer. The game does not generate any content while it runs.

## Pictures

`tools/store_art.gd` draws them: `header_capsule`, `small_capsule`, `main_capsule`, `vertical_capsule`, `page_background`, `library_capsule`, `library_header`, `library_hero`, `library_logo`.
Steam needs at least 5 screenshots of play at 1920x1080.
