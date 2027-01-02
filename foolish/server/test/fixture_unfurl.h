// fixture_unfurl.h - the /m/<payload> goldens unit_unfurl.c holds the C route to.
//
// WHERE THEY CAME FROM. The payloads are kernel-made by
// foolish/server/tools/unfurl_payloads.c: games dealt from a fixed seed and
// played to the turn each case names, sealed by the kernel, renamed where a case
// needs other names, base32'd. When the replay or message format changes, run
// that tool again and paste its payloads here.
//
// The tags are NOT the tool's and not the C route's. On 2026-10-14 they were
// taken from the TypeScript route, foolish/src/app/m/[payload]/layout.tsx
// generateMetadata, run under tsx with bots.wasm loaded, its Metadata mapped to
// tags in the order and spelling Next 16 renders them and each tag rendered by
// react-dom/server's renderToStaticMarkup, so the HTML escaping is React's own.
// The mapping was checked against a real `next start` page for the generic
// case, tag for tag.
//
// Why not straight from `next start`: under `next build` the route never
// decoded anything. Its server bundle hands node:fs a URL object from another
// realm when it loads bots.wasm.gz ("The "path" argument must be of type
// string or an instance of Buffer or URL. Received an instance of URL"), the
// catch swallows it, and every link unfurled with the generic tags. Production
// foolish.cards did exactly that on 2026-10-14. These goldens are what the
// route was written to say, which is what the C route says.
//
// The TS route is deleted (foolish/src/app/m/ is gone), so these strings are
// the contract from here on, not something to regenerate. A new payload for a
// case keeps its names, seat count, phase and turn, so the tags stay.
#ifndef CB_FIXTURE_UNFURL_H
#define CB_FIXTURE_UNFURL_H

#define UNFURL_N_TAGS 10

typedef struct {
    const char *label;
    const char *payload;                // exactly as it follows /m/ in the path
    const char *tags[UNFURL_N_TAGS];    // in page order, as React writes them
} unfurl_golden;

static const unfurl_golden UNFURL_GOLDENS[] = {
    { "live3_turn10",
      "164CQAAXPZWVYSZ2FEMAQUAAAAMAQAAAAAAAAAAAAAAAQCAQDAUCQMBYJBEFAWDINBYHRCEISCMKRKFQXDEMRUGY5DUPB6AAAAABQABCBNZXDAAIEIFXG4MICARAW43RSBIAAMOXLEJDQSEWICGEZYIILMW6A",
      {
        "<title>Ann0 vs Ann1 vs Ann2 - turn 10</title>",
        "<meta name=\"description\" content=\"A Durak game in iMessage. Foolish turns a message thread into a card table.\"/>",
        "<meta name=\"robots\" content=\"noindex, follow\"/>",
        "<meta property=\"og:title\" content=\"Ann0 vs Ann1 vs Ann2 - turn 10\"/>",
        "<meta property=\"og:description\" content=\"A Durak game in iMessage. Foolish turns a message thread into a card table.\"/>",
        "<meta property=\"og:site_name\" content=\"Foolish\"/>",
        "<meta property=\"og:type\" content=\"website\"/>",
        "<meta name=\"twitter:card\" content=\"summary\"/>",
        "<meta name=\"twitter:title\" content=\"Ann0 vs Ann1 vs Ann2 - turn 10\"/>",
        "<meta name=\"twitter:description\" content=\"A Durak game in iMessage. Foolish turns a message thread into a card table.\"/>",
      } },
    { "live2_turn12",
      "164CQAAXPZWVYSZ2FEMAQYAAAAIAQEAAAAAAAAAAAAAAQCAQDAUCQMBYJBEFAWDINBYHRCEISCMKRKFQXDEMRUGY5DUPB6AAAAABAABCBNZXDAAIEIFXG4MIMAAIEBABT2MIEQZ2BQPRBBJIFDACPY",
      {
        "<title>Ann0 vs Ann1 - turn 12</title>",
        "<meta name=\"description\" content=\"A Durak game in iMessage. Foolish turns a message thread into a card table.\"/>",
        "<meta name=\"robots\" content=\"noindex, follow\"/>",
        "<meta property=\"og:title\" content=\"Ann0 vs Ann1 - turn 12\"/>",
        "<meta property=\"og:description\" content=\"A Durak game in iMessage. Foolish turns a message thread into a card table.\"/>",
        "<meta property=\"og:site_name\" content=\"Foolish\"/>",
        "<meta property=\"og:type\" content=\"website\"/>",
        "<meta name=\"twitter:card\" content=\"summary\"/>",
        "<meta name=\"twitter:title\" content=\"Ann0 vs Ann1 - turn 12\"/>",
        "<meta name=\"twitter:description\" content=\"A Durak game in iMessage. Foolish turns a message thread into a card table.\"/>",
      } },
    { "finished4",
      "164CQAA7PZWVYSZ2FEMAXEAAAAQARCAAAAAAAAAAAAAAQCAQDAUCQMBYJBEFAWDINBYHRCEISCMKRKFQXDEMRUGY5DUPB6AAAAACAABCBNRSXQAIEJVUXEYICAVFG63TBOMBQKUDSNF4WC4QAA4AMFZMVRF6D7Y6YL2GLJTXCKTBHGXN533NPMY3HURQ2XHY2G2I6VG7ICKTJOA5OABZYU4GH37Y3IQNRS4DXQLK5JLLSAOX4",
      {
        "<title>Alex vs Mira vs Jonas vs Priya - a finished Durak game</title>",
        "<meta name=\"description\" content=\"A Durak game in iMessage. Foolish turns a message thread into a card table.\"/>",
        "<meta name=\"robots\" content=\"noindex, follow\"/>",
        "<meta property=\"og:title\" content=\"Alex vs Mira vs Jonas vs Priya - a finished Durak game\"/>",
        "<meta property=\"og:description\" content=\"A Durak game in iMessage. Foolish turns a message thread into a card table.\"/>",
        "<meta property=\"og:site_name\" content=\"Foolish\"/>",
        "<meta property=\"og:type\" content=\"website\"/>",
        "<meta name=\"twitter:card\" content=\"summary\"/>",
        "<meta name=\"twitter:title\" content=\"Alex vs Mira vs Jonas vs Priya - a finished Durak game\"/>",
        "<meta name=\"twitter:description\" content=\"A Durak game in iMessage. Foolish turns a message thread into a card table.\"/>",
      } },
    { "rematch4",
      "164DAAAHPZWVYSZ2FEMAQAAAAAQAQAJLGOBW3QJS4ZDA5INGESF6RNI7M4BQKH7MOGX3OMOIAGDEORE7EBALIIWCAH32BCAHRAAAP6RGJ5UAQEBAAARAWYZLYAECE22LSMEBAKSTPNZQXGAYFKBZGS6LBAAAA",
      {
        "<title>Alex vs Mira vs Jonas vs Priya - a rematch, waiting to start</title>",
        "<meta name=\"description\" content=\"A Durak game in iMessage. Foolish turns a message thread into a card table.\"/>",
        "<meta name=\"robots\" content=\"noindex, follow\"/>",
        "<meta property=\"og:title\" content=\"Alex vs Mira vs Jonas vs Priya - a rematch, waiting to start\"/>",
        "<meta property=\"og:description\" content=\"A Durak game in iMessage. Foolish turns a message thread into a card table.\"/>",
        "<meta property=\"og:site_name\" content=\"Foolish\"/>",
        "<meta property=\"og:type\" content=\"website\"/>",
        "<meta name=\"twitter:card\" content=\"summary\"/>",
        "<meta name=\"twitter:title\" content=\"Alex vs Mira vs Jonas vs Priya - a rematch, waiting to start\"/>",
        "<meta name=\"twitter:description\" content=\"A Durak game in iMessage. Foolish turns a message thread into a card table.\"/>",
      } },
    { "lobby_one_name",
      "164DAAAHPZWVYSZ2FEMAQAAAAAQAQAJLGOBW3QJS4ZDA5INGESF6RNI7M4BQKH7MOGX3OMOIAGDEORE7EBALIIWCAH32BCAHRAAAP6AAAAAAP6AIAARAWYZLYAAAA",
      {
        "<title>4 players - turn 0</title>",
        "<meta name=\"description\" content=\"A Durak game in iMessage. Foolish turns a message thread into a card table.\"/>",
        "<meta name=\"robots\" content=\"noindex, follow\"/>",
        "<meta property=\"og:title\" content=\"4 players - turn 0\"/>",
        "<meta property=\"og:description\" content=\"A Durak game in iMessage. Foolish turns a message thread into a card table.\"/>",
        "<meta property=\"og:site_name\" content=\"Foolish\"/>",
        "<meta property=\"og:type\" content=\"website\"/>",
        "<meta name=\"twitter:card\" content=\"summary\"/>",
        "<meta name=\"twitter:title\" content=\"4 players - turn 0\"/>",
        "<meta name=\"twitter:description\" content=\"A Durak game in iMessage. Foolish turns a message thread into a card table.\"/>",
      } },
    { "lobby_plain",
      "164DAAAHPZWVYSZ2FEMAQAAAAAQAQAJLGOBW3QJS4ZDA5INGESF6RNI7M4BQKH7MOGX3OMOIAGDEORE7EBALIIWCAH32BCAHRAAAP6AAAAAAP6AQAARAWYZLYAECE22LSMEAAA",
      {
        "<title>Alex vs Mira - turn 0</title>",
        "<meta name=\"description\" content=\"A Durak game in iMessage. Foolish turns a message thread into a card table.\"/>",
        "<meta name=\"robots\" content=\"noindex, follow\"/>",
        "<meta property=\"og:title\" content=\"Alex vs Mira - turn 0\"/>",
        "<meta property=\"og:description\" content=\"A Durak game in iMessage. Foolish turns a message thread into a card table.\"/>",
        "<meta property=\"og:site_name\" content=\"Foolish\"/>",
        "<meta property=\"og:type\" content=\"website\"/>",
        "<meta name=\"twitter:card\" content=\"summary\"/>",
        "<meta name=\"twitter:title\" content=\"Alex vs Mira - turn 0\"/>",
        "<meta name=\"twitter:description\" content=\"A Durak game in iMessage. Foolish turns a message thread into a card table.\"/>",
      } },
    { "names_html",
      "164CQAAXPZWVYSZ2FEMAQYAAAAIAQEAAAAAAAAAAAAAAQCAQDAUCQMBYJBEFAWDINBYHRCEISCMKRKFQXDEMRUGY5DUPB6AAAAABAACR4MI7EC3TOHQXWEPQBCFKG63JAEYQCESTFOJZHSIRAE5FCODAACBAIAM6TCBEGOQMD4IIKKBIYAT6A",
      {
        "<title>&lt;b&gt;Ann&lt;/b&gt; vs Tom &amp; &quot;Jerry&quot; &#x27;J&#x27; - turn 12</title>",
        "<meta name=\"description\" content=\"A Durak game in iMessage. Foolish turns a message thread into a card table.\"/>",
        "<meta name=\"robots\" content=\"noindex, follow\"/>",
        "<meta property=\"og:title\" content=\"&lt;b&gt;Ann&lt;/b&gt; vs Tom &amp; &quot;Jerry&quot; &#x27;J&#x27; - turn 12\"/>",
        "<meta property=\"og:description\" content=\"A Durak game in iMessage. Foolish turns a message thread into a card table.\"/>",
        "<meta property=\"og:site_name\" content=\"Foolish\"/>",
        "<meta property=\"og:type\" content=\"website\"/>",
        "<meta name=\"twitter:card\" content=\"summary\"/>",
        "<meta name=\"twitter:title\" content=\"&lt;b&gt;Ann&lt;/b&gt; vs Tom &amp; &quot;Jerry&quot; &#x27;J&#x27; - turn 12\"/>",
        "<meta name=\"twitter:description\" content=\"A Durak game in iMessage. Foolish turns a message thread into a card table.\"/>",
      } },
    { "names_utf8",
      "164CQAAXPZWVYSZ2FEMAQYAAAAIAQEAAAAAAAAAAAAAAQCAQDAUCQMBYJBEFAWDINBYHRCEISCMKRKFQXDEMRUGY5DUPB6AAAAABAACGQQHILXUF22CYACCK2N7B2WIHQT6BY6DAACBAIAM6TCBEGOQMD4IIKKBIYAT6A",
      {
        "<title>\320\201\320\273\320\272\320\260 vs Zo\303\253 \360\237\203\217 - turn 12</title>",
        "<meta name=\"description\" content=\"A Durak game in iMessage. Foolish turns a message thread into a card table.\"/>",
        "<meta name=\"robots\" content=\"noindex, follow\"/>",
        "<meta property=\"og:title\" content=\"\320\201\320\273\320\272\320\260 vs Zo\303\253 \360\237\203\217 - turn 12\"/>",
        "<meta property=\"og:description\" content=\"A Durak game in iMessage. Foolish turns a message thread into a card table.\"/>",
        "<meta property=\"og:site_name\" content=\"Foolish\"/>",
        "<meta property=\"og:type\" content=\"website\"/>",
        "<meta name=\"twitter:card\" content=\"summary\"/>",
        "<meta name=\"twitter:title\" content=\"\320\201\320\273\320\272\320\260 vs Zo\303\253 \360\237\203\217 - turn 12\"/>",
        "<meta name=\"twitter:description\" content=\"A Durak game in iMessage. Foolish turns a message thread into a card table.\"/>",
      } },
    { "names_bad_utf8",
      "164CQAAXPZWVYSZ2FEMAQYAAAAIAQEAAAAAAAAAAAAAAQCAQDAUCQMBYJBEFAWDINBYHRCEISCMKRKFQXDEMRUGY5DUPB6AAAAABAAA2BQBBACA2D4KBAYAAQICADHUYQJBTUDA7CCCSQKGAE7Q",
      {
        "<title>A\357\277\275B vs C\357\277\275 - turn 12</title>",
        "<meta name=\"description\" content=\"A Durak game in iMessage. Foolish turns a message thread into a card table.\"/>",
        "<meta name=\"robots\" content=\"noindex, follow\"/>",
        "<meta property=\"og:title\" content=\"A\357\277\275B vs C\357\277\275 - turn 12\"/>",
        "<meta property=\"og:description\" content=\"A Durak game in iMessage. Foolish turns a message thread into a card table.\"/>",
        "<meta property=\"og:site_name\" content=\"Foolish\"/>",
        "<meta property=\"og:type\" content=\"website\"/>",
        "<meta name=\"twitter:card\" content=\"summary\"/>",
        "<meta name=\"twitter:title\" content=\"A\357\277\275B vs C\357\277\275 - turn 12\"/>",
        "<meta name=\"twitter:description\" content=\"A Durak game in iMessage. Foolish turns a message thread into a card table.\"/>",
      } },
    { "names_one_empty",
      "164CQAAXPZWVYSZ2FEMAQYAAAAIAQEAAAAAAAAAAAAAAQCAQDAUCQMBYJBEFAWDINBYHRCEISCMKRKFQXDEMRUGY5DUPB6AAAAABAAAABANBG6YQMAAIEBABT2MIEQZ2BQPRBBJIFDACPY",
      {
        "<title>2 players - turn 12</title>",
        "<meta name=\"description\" content=\"A Durak game in iMessage. Foolish turns a message thread into a card table.\"/>",
        "<meta name=\"robots\" content=\"noindex, follow\"/>",
        "<meta property=\"og:title\" content=\"2 players - turn 12\"/>",
        "<meta property=\"og:description\" content=\"A Durak game in iMessage. Foolish turns a message thread into a card table.\"/>",
        "<meta property=\"og:site_name\" content=\"Foolish\"/>",
        "<meta property=\"og:type\" content=\"website\"/>",
        "<meta name=\"twitter:card\" content=\"summary\"/>",
        "<meta name=\"twitter:title\" content=\"2 players - turn 12\"/>",
        "<meta name=\"twitter:description\" content=\"A Durak game in iMessage. Foolish turns a message thread into a card table.\"/>",
      } },
    { "share_suffix",
      "164CQAAXPZWVYSZ2FEMAQYAAAAIAQEAAAAAAAAAAAAAAQCAQDAUCQMBYJBEFAWDINBYHRCEISCMKRKFQXDEMRUGY5DUPB6AAAAABAABCBNZXDAAIEIFXG4MIMAAIEBABT2MIEQZ2BQPRBBJIFDACPY-ABCDEFGH",
      {
        "<title>Ann0 vs Ann1 - turn 12</title>",
        "<meta name=\"description\" content=\"A Durak game in iMessage. Foolish turns a message thread into a card table.\"/>",
        "<meta name=\"robots\" content=\"noindex, follow\"/>",
        "<meta property=\"og:title\" content=\"Ann0 vs Ann1 - turn 12\"/>",
        "<meta property=\"og:description\" content=\"A Durak game in iMessage. Foolish turns a message thread into a card table.\"/>",
        "<meta property=\"og:site_name\" content=\"Foolish\"/>",
        "<meta property=\"og:type\" content=\"website\"/>",
        "<meta name=\"twitter:card\" content=\"summary\"/>",
        "<meta name=\"twitter:title\" content=\"Ann0 vs Ann1 - turn 12\"/>",
        "<meta name=\"twitter:description\" content=\"A Durak game in iMessage. Foolish turns a message thread into a card table.\"/>",
      } },
    { "lowercase",
      "164cqaaxpzwvysz2femaqyaaaaiaqeaaaaaaaaaaaaaaqcaqdaucqmbyjbefawdinbyhrceiscmkrkfqxdemrugy5dupb6aaaaabaabcbnzxdaaieifxg4mimaaiebabt2mieqz2bqprbbjifdacpy",
      {
        "<title>Ann0 vs Ann1 - turn 12</title>",
        "<meta name=\"description\" content=\"A Durak game in iMessage. Foolish turns a message thread into a card table.\"/>",
        "<meta name=\"robots\" content=\"noindex, follow\"/>",
        "<meta property=\"og:title\" content=\"Ann0 vs Ann1 - turn 12\"/>",
        "<meta property=\"og:description\" content=\"A Durak game in iMessage. Foolish turns a message thread into a card table.\"/>",
        "<meta property=\"og:site_name\" content=\"Foolish\"/>",
        "<meta property=\"og:type\" content=\"website\"/>",
        "<meta name=\"twitter:card\" content=\"summary\"/>",
        "<meta name=\"twitter:title\" content=\"Ann0 vs Ann1 - turn 12\"/>",
        "<meta name=\"twitter:description\" content=\"A Durak game in iMessage. Foolish turns a message thread into a card table.\"/>",
      } },
    { "percent_blanks",
      "%20%0A164CQAAXPZWVYSZ2FEMAQUAAAAMAQAAAAAAAAAAAAAAAQCAQDAUCQMBYJBEFAWDINBYHRCEISCMKRKFQXDEMRUGY5DUPB6AAAAABQABCBNZXDAAIEIFXG4MICARAW43RSBIAAMOXLEJDQSEWICGEZYIILMW6A%20",
      {
        "<title>Ann0 vs Ann1 vs Ann2 - turn 10</title>",
        "<meta name=\"description\" content=\"A Durak game in iMessage. Foolish turns a message thread into a card table.\"/>",
        "<meta name=\"robots\" content=\"noindex, follow\"/>",
        "<meta property=\"og:title\" content=\"Ann0 vs Ann1 vs Ann2 - turn 10\"/>",
        "<meta property=\"og:description\" content=\"A Durak game in iMessage. Foolish turns a message thread into a card table.\"/>",
        "<meta property=\"og:site_name\" content=\"Foolish\"/>",
        "<meta property=\"og:type\" content=\"website\"/>",
        "<meta name=\"twitter:card\" content=\"summary\"/>",
        "<meta name=\"twitter:title\" content=\"Ann0 vs Ann1 vs Ann2 - turn 10\"/>",
        "<meta name=\"twitter:description\" content=\"A Durak game in iMessage. Foolish turns a message thread into a card table.\"/>",
      } },
    { "truncated",
      "164CQAAXPZWVYSZ2FEMAQUAAAAMAQAAAAAAAAAAAAAAAQCAQDAUCQMBYJBEFAWDINBYHRCEISCMKRKF",
      {
        "<title>A Durak game in iMessage</title>",
        "<meta name=\"description\" content=\"Foolish turns a message thread into a card table.\"/>",
        "<meta name=\"robots\" content=\"noindex, follow\"/>",
        "<meta property=\"og:title\" content=\"A Durak game in iMessage\"/>",
        "<meta property=\"og:description\" content=\"Foolish turns a message thread into a card table.\"/>",
        "<meta property=\"og:site_name\" content=\"Foolish\"/>",
        "<meta property=\"og:type\" content=\"website\"/>",
        "<meta name=\"twitter:card\" content=\"summary\"/>",
        "<meta name=\"twitter:title\" content=\"A Durak game in iMessage\"/>",
        "<meta name=\"twitter:description\" content=\"Foolish turns a message thread into a card table.\"/>",
      } },
    { "other_version",
      "264CQAAXPZWVYSZ2FEMAQUAAAAMAQAAAAAAAAAAAAAAAQCAQDAUCQMBYJBEFAWDINBYHRCEISCMKRKFQXDEMRUGY5DUPB6AAAAABQABCBNZXDAAIEIFXG4MICARAW43RSBIAAMOXLEJDQSEWICGEZYIILMW6A",
      {
        "<title>A Durak game in iMessage</title>",
        "<meta name=\"description\" content=\"Foolish turns a message thread into a card table.\"/>",
        "<meta name=\"robots\" content=\"noindex, follow\"/>",
        "<meta property=\"og:title\" content=\"A Durak game in iMessage\"/>",
        "<meta property=\"og:description\" content=\"Foolish turns a message thread into a card table.\"/>",
        "<meta property=\"og:site_name\" content=\"Foolish\"/>",
        "<meta property=\"og:type\" content=\"website\"/>",
        "<meta name=\"twitter:card\" content=\"summary\"/>",
        "<meta name=\"twitter:title\" content=\"A Durak game in iMessage\"/>",
        "<meta name=\"twitter:description\" content=\"Foolish turns a message thread into a card table.\"/>",
      } },
    { "garbage",
      "hello-world",
      {
        "<title>A Durak game in iMessage</title>",
        "<meta name=\"description\" content=\"Foolish turns a message thread into a card table.\"/>",
        "<meta name=\"robots\" content=\"noindex, follow\"/>",
        "<meta property=\"og:title\" content=\"A Durak game in iMessage\"/>",
        "<meta property=\"og:description\" content=\"Foolish turns a message thread into a card table.\"/>",
        "<meta property=\"og:site_name\" content=\"Foolish\"/>",
        "<meta property=\"og:type\" content=\"website\"/>",
        "<meta name=\"twitter:card\" content=\"summary\"/>",
        "<meta name=\"twitter:title\" content=\"A Durak game in iMessage\"/>",
        "<meta name=\"twitter:description\" content=\"Foolish turns a message thread into a card table.\"/>",
      } },
    { "one_garbage",
      "1zzzz9999",
      {
        "<title>A Durak game in iMessage</title>",
        "<meta name=\"description\" content=\"Foolish turns a message thread into a card table.\"/>",
        "<meta name=\"robots\" content=\"noindex, follow\"/>",
        "<meta property=\"og:title\" content=\"A Durak game in iMessage\"/>",
        "<meta property=\"og:description\" content=\"Foolish turns a message thread into a card table.\"/>",
        "<meta property=\"og:site_name\" content=\"Foolish\"/>",
        "<meta property=\"og:type\" content=\"website\"/>",
        "<meta name=\"twitter:card\" content=\"summary\"/>",
        "<meta name=\"twitter:title\" content=\"A Durak game in iMessage\"/>",
        "<meta name=\"twitter:description\" content=\"Foolish turns a message thread into a card table.\"/>",
      } },
    { "bad_escape",
      "1%E0%A4%A",
      {
        "<title>A Durak game in iMessage</title>",
        "<meta name=\"description\" content=\"Foolish turns a message thread into a card table.\"/>",
        "<meta name=\"robots\" content=\"noindex, follow\"/>",
        "<meta property=\"og:title\" content=\"A Durak game in iMessage\"/>",
        "<meta property=\"og:description\" content=\"Foolish turns a message thread into a card table.\"/>",
        "<meta property=\"og:site_name\" content=\"Foolish\"/>",
        "<meta property=\"og:type\" content=\"website\"/>",
        "<meta name=\"twitter:card\" content=\"summary\"/>",
        "<meta name=\"twitter:title\" content=\"A Durak game in iMessage\"/>",
        "<meta name=\"twitter:description\" content=\"Foolish turns a message thread into a card table.\"/>",
      } },
    { "bad_utf8_escape",
      "164CQAAXPZWVYSZ2FEMAQYAAAAIAQEAAAAAAAAAAAAAAQCAQDAUCQMBYJBEFAWDINBYHRCEISCMKRKFQXDEMRUGY5DUPB6AAAAABAABCBNZXDAAIEIFXG4MIMAAIEBABT2MIEQZ2BQPRBBJIFDACPY%FF",
      {
        "<title>A Durak game in iMessage</title>",
        "<meta name=\"description\" content=\"Foolish turns a message thread into a card table.\"/>",
        "<meta name=\"robots\" content=\"noindex, follow\"/>",
        "<meta property=\"og:title\" content=\"A Durak game in iMessage\"/>",
        "<meta property=\"og:description\" content=\"Foolish turns a message thread into a card table.\"/>",
        "<meta property=\"og:site_name\" content=\"Foolish\"/>",
        "<meta property=\"og:type\" content=\"website\"/>",
        "<meta name=\"twitter:card\" content=\"summary\"/>",
        "<meta name=\"twitter:title\" content=\"A Durak game in iMessage\"/>",
        "<meta name=\"twitter:description\" content=\"Foolish turns a message thread into a card table.\"/>",
      } },
    { "replay_refuses",
      "164CQAAXPZWVYSZ2FEMAQUAAAAMAQCAAAAAAAAAAAAAAQCAQDAUCQMBYJBEFAWDINBYHRCEISCMKRKFQXDEMRUGY5DUPB6AAAAABQABCBNZXDAAIEIFXG4MICARAW43RSBIAAMOXLEJDQSEWICGEZYIILMW6A",
      {
        "<title>A Durak game in iMessage</title>",
        "<meta name=\"description\" content=\"Foolish turns a message thread into a card table.\"/>",
        "<meta name=\"robots\" content=\"noindex, follow\"/>",
        "<meta property=\"og:title\" content=\"A Durak game in iMessage\"/>",
        "<meta property=\"og:description\" content=\"Foolish turns a message thread into a card table.\"/>",
        "<meta property=\"og:site_name\" content=\"Foolish\"/>",
        "<meta property=\"og:type\" content=\"website\"/>",
        "<meta name=\"twitter:card\" content=\"summary\"/>",
        "<meta name=\"twitter:title\" content=\"A Durak game in iMessage\"/>",
        "<meta name=\"twitter:description\" content=\"Foolish turns a message thread into a card table.\"/>",
      } },
};

#define UNFURL_N_GOLDENS ((int)(sizeof UNFURL_GOLDENS / sizeof UNFURL_GOLDENS[0]))

#endif
