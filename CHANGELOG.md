# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

### Added
- Initial release
- MCP server with CAN bus tools:
  - list_interfaces: Discover available CAN interfaces
  - get_interface_info: Get interface details
  - read_frame: Read CAN frames with timeout
  - write_frame: Write CAN frames (standard/extended ID, CAN-FD support)
  - configure_interface: Configure bitrate and FD parameters
  - get_bus_statistics: Monitor bus statistics

[v0.1.0]: https://github.com/dclavijo/mcp-canbus/releases/tag/v0.1.0
