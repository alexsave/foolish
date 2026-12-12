// ad_mqtt.c - the bench-history adapter for M3 (63d24ea39, 2026-10-18, #372):
// binary /v1 requests over HTTP and the push stream as MQTT 3.1.1 over a
// WebSocket on GET /mqtt (subprotocol "mqtt"), which AWS IoT Core serves in
// production behind a custom authorizer and `cbase serve` serves itself
// (c_base/src/realtime/rt_local.c, stream_mqtt.c).
//
// WHY THIS FILE IS SHORT. At M3 the kernel client (foolish/c/src/netclient.c)
// already speaks the whole stream: it writes the CONNECT (the access token as
// the password), the SUBSCRIBE of u/<user>/c/<game>, the PINGREQ every
// NC_PING_MS, and reads CONNACK, SUBACK and PUBLISH, whole, several to a
// message or split over messages (shared/c/mqtt). The web app and the iOS app
// hand it the socket's bytes and nothing else (foolish/src/common/backend.ts
// Stream), and so does this adapter. A second MQTT codec here would measure a
// client the product never ran, so the adapter links the commit's own, under
// build_client.sh's sha gate, and is ad_ws.c with the subprotocol offered.
//
// THE GAME FLOW, THE METRICS, THE MATCHING RULE: ad_ws.c's, unchanged. The ack
// is the /v1 action's answer (NcAction.version); the opponent's receipt is the
// first cast or refetched view of the game at or past that version.
#define BH_STREAM_PROTO "mqtt"
#define BH_AD_NAME "mqtt-netwire"
#include "ad_ws.c"
