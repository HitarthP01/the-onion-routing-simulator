# PLAN.md — Simplified Onion Routing Project

## Project Title
Simplified Onion Routing for Privacy-Preserving Communication

---

## Goal
Build a system where:
Client → Relay1 → Relay2 → Relay3 → Destination

- Uses layered encryption (onion routing)
- Each relay only knows partial information
- Demonstrates privacy preservation
- Measures latency and packet size overhead

---

## Final Design Decisions

Environment:
- Docker Compose

Communication:
- TCP sockets
- JSON messages
- Length-prefixed framing

Request:
- GET /hello

Crypto:
- RSA (for key exchange)
- AES (for payload encryption)

Circuit:
- Fixed 3 relays

Response:
- Simple return path (no reverse onion encryption)

Final Hop:
- Plain TCP from Relay3 to Destination

Relay:
- One relay.py reused for all relays

Priority:
- Simple, correct, demo-ready

---

## Components

Client (client.py)
- Fetch relay list
- Build onion layers
- Send request
- Receive response

Directory (directory.py)
- Stores relay info
- Returns relay list + public keys

Relay (relay.py)
- Runs 3 times
- Decrypts one layer
- Forwards packet

Destination (destination.py)
- Receives GET /hello
- Returns response

---

## Encryption Model

Client creates 3 AES keys:
- One for each relay

Message layering:
Inner (for Relay3)
→ encrypt with AES3

Middle (for Relay2)
→ wrap inner
→ encrypt with AES2

Outer (for Relay1)
→ wrap middle
→ encrypt with AES1

Each relay:
- decrypts one layer
- forwards remaining packet

---

## Message Format

Example:
{
  "type": "ONION",
  "circuit_id": "abc123",
  "wrapped_key": "...",
  "iv": "...",
  "ciphertext": "..."
}

After decrypting:
{
  "next_host": "relay2",
  "next_port": 9002,
  "inner_packet": {...}
}

Final request:
{
  "method": "GET",
  "path": "/hello"
}

---

## What Must Work

- Request goes through 3 relays
- Destination receives correct request
- Client receives response
- Relays cannot see full data

---

## Measurements

Latency:
- direct vs 3-hop

Packet Size:
- original vs onion

Expected:
- higher latency
- larger packets

---

## Privacy Claim

No single relay knows:
- client + destination together
- full plaintext
- full path

---

## Limitations

- Trusted directory
- Fixed path
- No reverse onion
- No global attacker protection
- No timing attack protection
- Final hop not encrypted

---

## Implementation Order

Phase 1:
- destination.py
- relay.py (plaintext)
- client.py (1 relay)
- extend to 3 relays

Phase 2:
- crypto_utils.py
- onion build (client)
- decryption (relay)

Phase 3:
- directory.py
- integrate directory

Phase 4:
- full testing
- logging

Phase 5:
- docker-compose.yml
- measurements
- packet capture

---

## AI Usage Rules

Use AI for:
- code generation
- debugging
- boilerplate

Do NOT use AI for:
- design decisions
- explanations

---

## Key Rule

Do NOT build full Tor.
Keep it simple and correct.

---

## Next Step

Start with:
- framing.py
- destination.py
- relay.py

Test:
client → relay → destination
