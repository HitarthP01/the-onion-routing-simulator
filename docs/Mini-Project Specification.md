# Mini-Project Specification

**CMPT471 Network Computing |**

---

## 1. Title

**Simplified Onion Routing for Privacy-Preserving Communication**

---

## 2. Brief Description

This project designs and implements a simplified onion-routing system in Python for privacy-preserving communication.

A client obtains relay information and public keys from a directory node, builds a 3-hop circuit, layers encryption, and forwards requests through three relays to a destination server.

Each relay removes one encryption layer and knows only its previous and next hop. The system will be tested in a local virtual network and evaluated using packet captures and latency measurements.

The goal is to demonstrate core privacy ideas from Tor without reproducing the full Tor protocol, while analyzing the overhead added by layered encryption and multi-hop forwarding.

---

## 3. Network Design Diagram

Compositional Network Architecture view: an onion-routing overlay runs on top of an IP/TCP/TLS underlay.

### Simplified Onion Routing Design

    Client → Relay 1 → Relay 2 → Relay 3 → Destination
       \        |         |         /
        \       |         |        /
               Directory Node

**Notes:**
- Underlay: adjacent hops communicate over TCP/TLS on IP  
- Directory distributes relay info and public keys  

---

## 4. Test Procedures

All components run as separate Python processes in Docker on a local virtual network.

The client sends a plaintext request such as `GET /hello` through a 3-hop circuit selected from the directory node.

### Expected Result
The destination server receives the correct plaintext request and returns a response to the client.

### Verification
- Confirm end-to-end delivery  
- Capture traffic using Scapy or Wireshark to verify each relay sees only one encryption layer  
- Inspect relay logs or forwarding state to ensure no single relay can link:
  - original client  
  - final destination  
  - plaintext  

### Performance Metrics
- Per-hop latency  
- Packet-size overhead introduced by layered encryption  