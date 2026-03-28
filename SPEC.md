# SPEC.md — canbus-mcp

## Purpose

An MCP server that exposes CAN bus connectivity, allowing AI assistants to interact with CAN (Controller Area Network) devices. The server provides tools for discovering interfaces, reading CAN frames, writing CAN frames, and monitoring bus statistics.

## Scope

### In Scope
- CAN interface discovery and management
- Reading CAN frames from specified interfaces
- Writing CAN frames to specified interfaces
- Bus configuration (bitrate, filters)
- Bus statistics and status monitoring
- Support for both standard (11-bit) and extended (29-bit) CAN identifiers
- Support for both classic CAN and CAN-FD frames

### Out of Scope
- Direct hardware access (relies on python-can library)
- Persistent connection management (stateless tool operations)
- GUI or visualization components
- Multi-node CAN simulations

## Public API / Interface

### MCP Tools

#### `list_interfaces`
Lists all available CAN interfaces on the system.
- **Returns**: List of interface names (e.g., ["vcan0", "can0"])
- **Raises**: RuntimeError if no interfaces found

#### `get_interface_info`
Gets detailed information about a specific CAN interface.
- **Args**: `interface` (str) - Interface name
- **Returns**: Dict with channel, state, flags, bitrate, etc.
- **Raises**: ValueError if interface not found

#### `read_frame`
Reads a single CAN frame from an interface.
- **Args**:
  - `interface` (str) - Interface name
  - `timeout` (float, default=1.0) - Read timeout in seconds
- **Returns**: Dict with arbitration_id, data, is_extended_id, is_fd, timestamp
- **Raises**: TimeoutError if no frame received, ValueError if interface invalid

#### `write_frame`
Writes a CAN frame to an interface.
- **Args**:
  - `interface` (str) - Interface name
  - `arbitration_id` (int) - CAN arbitration ID (11-bit or 29-bit)
  - `data` (List[int]) - CAN data payload (0-64 bytes for CAN-FD, 0-8 for classic)
  - `is_extended_id` (bool, default=false) - Use 29-bit extended ID
  - `is_fd` (bool, default=false) - Use CAN-FD frame format
- **Returns**: bool - True if write successful
- **Raises**: ValueError for invalid parameters, RuntimeError for write failure

#### `configure_interface`
Configures CAN interface parameters.
- **Args**:
  - `interface` (str) - Interface name
  - `bitrate` (int, optional) - CAN bitrate (e.g., 500000)
  - `fd_bitrate` (int, optional) - CAN-FD data bitrate
  - `receive_own_messages` (bool, default=false)
- **Returns**: bool - True if configuration successful
- **Raises**: ValueError if interface not found or parameter invalid

#### `get_bus_statistics`
Gets bus statistics for an interface.
- **Args**: `interface` (str) - Interface name
- **Returns**: Dict with tx_frames, rx_frames, tx_errors, rx_errors, bus_errors
- **Raises**: ValueError if interface not found

## Data Formats

### CAN Frame Structure
```python
{
    "arbitration_id": int,      # 11-bit (0-0x7FF) or 29-bit (0-0x1FFFFFFF)
    "data": List[int],          # 0-64 bytes
    "is_extended_id": bool,     # True for 29-bit ID
    "is_fd": bool,              # True for CAN-FD
    "is_remote_transmission": bool,  # RTR frame
    "bitrate_switch": bool,     # CAN-FD at higher bitrate
    "error_state_indicator": bool,   # CAN-FD error state
    "timestamp": float          # Seconds since epoch
}
```

### Interface Info Structure
```python
{
    "name": str,                # Interface name
    "channel": str,             # Channel identifier
    "state": str,               # "active", "passive", "bus-off", "unknown"
    "bitrate": int,             # Current bitrate
    "fd_bitrate": int | None,   # FD bitrate if configured
    "is_fd": bool,              # CAN-FD enabled
    "is_listening": bool        # Interface in listen-only mode
}
```

## Edge Cases

1. **No CAN interfaces available**: Return empty list or descriptive error
2. **Interface not found**: Raise ValueError with available interfaces hint
3. **Read timeout**: Raise TimeoutError with elapsed time
4. **Invalid arbitration ID**: Validate range (11-bit vs 29-bit based on is_extended_id)
5. **Data payload too large**: Reject frames exceeding 64 bytes (CAN-FD) or 8 bytes (classic)
6. **Write failure**: Raise RuntimeError with underlying error details
7. **Bus-off state**: Report state clearly and prevent writes
8. **Interface already in use**: Handle gracefully with descriptive error
9. **Non-hex data in frame**: Accept only 0-255 integer values
10. **Concurrent access**: Document thread-safety considerations (not guaranteed)

## Performance & Constraints

- Read operations timeout at configurable interval (default 1 second)
- Write operations should complete within 100ms
- No persistent connections between tool calls (stateless)
- Maximum data payload: 64 bytes (CAN-FD)
- Minimum bitrate: 10000 bps
- Maximum bitrate: 1000000 bps for classic CAN, 8000000 bps for CAN-FD
