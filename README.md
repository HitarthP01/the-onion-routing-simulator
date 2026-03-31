# Simplified Onion Routing for Privacy-Preserving Communication

An exploration and prototype of secure, layered encryption networking (Onion Routing) modeling the core architectural concepts of the Tor protocol.

## Features & Architecture

This repository encapsulates a complete, Docker-containerized virtual network containing:
- **Centralized Directory Node**: Dynamic service tracking proxy registrations and distributing routing keys.
- **Relay Proxies**: Independently isolated router nodes that asynchronously build RSA keypairs and cryptographically peel exactly one layer of the onion encapsulation.
- **Destination Server**: A mock final destination rendering HTTP JSON.
- **Hybrid Encryption Client**: Formulates circuits, generates fresh AES/Fernet symmetric keys, aggressively wraps them asynchronously using RSA (OAEP-SHA256 padding), and tracks specific per-hop latency calculations mirroring Tor client behavior.

This project was built cleanly in decoupled Python 3.9 utilizing the `cryptography` standard library, eliminating local file-system dependencies by isolating the whole thing into a Docker `bridge` network constraint.

## Prerequisites
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (Docker Engine + Docker Compose)

## Usage

1. **Clone and Enter the Project**
2. **Start the Virtual Network**
    ```powershell
    docker-compose up --build
    ```
    *(Note: This fires up the internal `onion_net` network and initializes all 6 explicit services: `directory`, `destination`, `relay1`, `relay2`, `relay3`, and the `client`.)*

3. **Observe the Logs**
   - The directory handles Relay registrations online.
   - The Relays securely broadcast their `port`, `IP`, and `RSA Public Key`.
   - The Client awakens, pulls the network topology from the directory, determines the circuit, and launches the aggressively wrapped request.

The log readout will finally capture and calculate:
- The exact **Bytes Size Overhead** resulting from the nested layers of AES and RSA padding compared to plain JSON text.
- The **Latency Overhead Benchmarks** (`ms`) comparing a direct destination connection versus routing the packet across all three isolated network relays.

## Codebase Flow

- `src/utils/crypto_utils.py`: Manages RSA generations, asymmetric key wrapping, and symmetric Fernet layering.
- `src/utils/framing.py`: Handles structured JSON data passing across strict TCP boundaries via big-endian byte-length prefixing.
- `src/client.py`: Demonstrates the outer layer protocol assembly.
- `src/relay.py`: Reusable proxy service that un-wraps one distinct layer boundary using its private core key. 

---
*Built for CMPT471 Network Computing - Privacy Preserved Communication Project*
