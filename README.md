# mcp-canbus

> MCP server exposing CAN bus connectivity for reading and writing CAN frames.

[![PyPI](https://img.shields.io/pypi/v/mcp-canbus.svg)](https://pypi.org/project/mcp-canbus/)
[![Python](https://img.shields.io/pypi/pyversions/mcp-canbus.svg)](https://pypi.org/project/mcp-canbus/)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)

## Install

```bash
pip install mcp-canbus
```

## Usage

```python
from mcp_canbus import mcp

mcp.run()
```

## MCP Tools

### list_interfaces
Lists all available CAN interfaces on the system.

### get_interface_info
Gets detailed information about a specific CAN interface.

### read_frame
Reads a single CAN frame from an interface.

### write_frame
Writes a CAN frame to an interface.

### configure_interface
Configures CAN interface parameters (bitrate, etc.).

### get_bus_statistics
Gets bus statistics for an interface.

## CLI

```bash
mcp-canbus --help
```

## API

### MCP Server

The server exposes the following tools via the MCP protocol:

- `list_interfaces()` -> List[str]: Returns available CAN interface names
- `get_interface_info(interface: str)` -> Dict: Returns interface details
- `read_frame(interface: str, timeout: float)` -> Dict: Reads a CAN frame
- `write_frame(interface: str, arbitration_id: int, data: List[int], ...)` -> bool: Writes a CAN frame
- `configure_interface(interface: str, bitrate: int, ...)` -> bool: Configures an interface
- `get_bus_statistics(interface: str)` -> Dict: Returns bus statistics

## Development

```bash
git clone https://github.com/dclavijo/mcp-canbus.git
cd mcp-canbus
pip install -e ".[test]"

# run tests
pytest

# format
ruff format src/ tests/

# lint
ruff check src/ tests/

# type check
mypy src/
```

mcp-name: io.github.dclavijo/mcp-canbus
