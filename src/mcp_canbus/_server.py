from typing import Any

import can
import fastmcp

mcp = fastmcp.FastMCP("mcp-canbus")


def _validate_interface(interface: str) -> None:
    """Validate that the interface exists and is accessible."""
    available = can.interface.detect_available_interfaces()
    if interface not in available:
        raise ValueError(
            f"Interface '{interface}' not found. Available interfaces: {available}"
        )


def _frame_to_dict(frame: can.Message) -> dict[str, Any]:
    """Convert a CAN frame to a dictionary representation."""
    return {
        "arbitration_id": frame.arbitration_id,
        "data": list(frame.data),
        "is_extended_id": frame.is_extended_id,
        "is_fd": frame.is_fd,
        "is_remote_transmission": frame.is_remote_frame,
        "bitrate_switch": frame.bitrate_switch,
        "error_state_indicator": frame.error_state_indicator,
        "timestamp": frame.timestamp,
    }


def _get_interface_state(bus: can.BusABC) -> str:
    """Get the current state of the CAN interface."""
    try:
        state = bus.state
        if state == can.bus.BusState.ACTIVE:
            return "active"
        elif state == can.bus.BusState.PASSIVE:
            return "passive"
        elif state == can.bus.BusState.BUS_OFF:
            return "bus-off"
        return "unknown"
    except Exception:
        return "unknown"


@mcp.tool()
def list_interfaces() -> list[str]:
    """List all available CAN interfaces on the system.

    Returns:
        List of available CAN interface names (e.g., ["vcan0", "can0"]).

    Raises:
        RuntimeError: If no interfaces are found or detection fails.
    """
    try:
        interfaces = can.interface.detect_available_interfaces()
        if not interfaces:
            raise RuntimeError(
                "No CAN interfaces found. Ensure the CAN drivers are loaded "
                "(e.g., 'sudo modprobe vcan' for virtual CAN)."
            )
        return interfaces
    except Exception as e:
        raise RuntimeError(f"Failed to detect CAN interfaces: {e}")


@mcp.tool()
def get_interface_info(interface: str) -> dict[str, Any]:
    """Get detailed information about a specific CAN interface.

    Args:
        interface: The name of the CAN interface (e.g., "can0", "vcan0").

    Returns:
        Dictionary containing interface details:
        - name: Interface name
        - channel: Channel identifier
        - state: Bus state (active, passive, bus-off)
        - bitrate: Current bitrate
        - fd_bitrate: CAN-FD data bitrate (if configured)
        - is_fd: Whether CAN-FD is enabled
        - is_listening: Listen-only mode status

    Raises:
        ValueError: If the interface is not found.
    """
    try:
        bus = can.interface.Bus(bustype="socketcan", channel=interface)
        try:
            info = {
                "name": interface,
                "channel": bus.channel_info,
                "state": _get_interface_state(bus),
                "bitrate": getattr(bus, "bitrate", 0),
                "fd_bitrate": getattr(bus, "fd_bitrate", None),
                "is_fd": getattr(bus, "is_fd", False),
                "is_listening": getattr(bus, "listen_only", False),
            }
            return info
        finally:
            bus.shutdown()
    except can.CanError as e:
        raise ValueError(
            f"Interface '{interface}' not accessible: {e}. "
            f"Available interfaces: {can.interface.detect_available_interfaces()}"
        )


@mcp.tool()
def read_frame(interface: str, timeout: float = 1.0) -> dict[str, Any]:
    """Read a single CAN frame from an interface.

    Args:
        interface: The name of the CAN interface to read from.
        timeout: Maximum time to wait for a frame in seconds (default: 1.0).

    Returns:
        Dictionary representing the CAN frame:
        - arbitration_id: CAN arbitration ID (11-bit or 29-bit)
        - data: List of byte values (0-64 bytes for CAN-FD)
        - is_extended_id: True for 29-bit extended ID
        - is_fd: True for CAN-FD frame
        - is_remote_transmission: True for RTR frame
        - bitrate_switch: CAN-FD high speed flag
        - error_state_indicator: CAN-FD error state flag
        - timestamp: Reception timestamp in seconds

    Raises:
        ValueError: If the interface is invalid.
        TimeoutError: If no frame is received within the timeout period.
    """
    if timeout <= 0:
        raise ValueError("Timeout must be a positive number")

    try:
        bus = can.interface.Bus(bustype="socketcan", channel=interface)
        try:
            frame = bus.recheck(timeout=timeout)
            if frame is None:
                raise TimeoutError(
                    f"No CAN frame received on {interface} within {timeout}s"
                )
            return _frame_to_dict(frame)
        finally:
            bus.shutdown()
    except TimeoutError:
        raise
    except can.CanError as e:
        raise ValueError(f"Failed to read from {interface}: {e}")


@mcp.tool()
def write_frame(
    interface: str,
    arbitration_id: int,
    data: list[int],
    is_extended_id: bool = False,
    is_fd: bool = False,
    is_remote_transmission: bool = False,
    bitrate_switch: bool = False,
) -> bool:
    """Write a CAN frame to an interface.

    Args:
        interface: The name of the CAN interface to write to.
        arbitration_id: CAN arbitration ID (11-bit: 0-0x7FF, 29-bit: 0-0x1FFFFFFF).
        data: CAN data payload as list of integers (0-255 each).
            Classic CAN: max 8 bytes, CAN-FD: max 64 bytes.
        is_extended_id: Use 29-bit extended ID (default: False).
        is_fd: Use CAN-FD frame format (default: False).
        is_remote_transmission: Send as RTR frame (default: False).
        bitrate_switch: Use higher bitrate for CAN-FD data phase (default: False).

    Returns:
        True if the frame was written successfully.

    Raises:
        ValueError: If parameters are invalid (bad ID range, data size, etc.).
        RuntimeError: If the write operation fails.
    """
    max_id = 0x1FFFFFFF if is_extended_id else 0x7FF
    if not 0 <= arbitration_id <= max_id:
        raise ValueError(
            f"Arbitration ID {arbitration_id} out of range. "
            f"Valid range for {'extended' if is_extended_id else 'standard'} ID: 0-{max_id:#x}"
        )

    max_data = 64 if is_fd else 8
    if len(data) > max_data:
        raise ValueError(
            f"Data payload too large ({len(data)} bytes). "
            f"Maximum for {'CAN-FD' if is_fd else 'classic CAN'}: {max_data} bytes"
        )

    if not all(0 <= byte <= 255 for byte in data):
        raise ValueError("Data must contain only integers in range 0-255")

    if bitrate_switch and not is_fd:
        raise ValueError("bitrate_switch requires is_fd=True")

    try:
        msg = can.Message(
            arbitration_id=arbitration_id,
            data=data,
            is_extended_id=is_extended_id,
            is_fd=is_fd,
            is_remote_frame=is_remote_transmission,
            bitrate_switch=bitrate_switch,
        )
        bus = can.interface.Bus(bustype="socketcan", channel=interface)
        try:
            bus.send(msg)
            return True
        finally:
            bus.shutdown()
    except can.CanError as e:
        raise RuntimeError(f"Failed to write to {interface}: {e}")


@mcp.tool()
def configure_interface(
    interface: str,
    bitrate: int | None = None,
    fd_bitrate: int | None = None,
    receive_own_messages: bool = False,
) -> bool:
    """Configure CAN interface parameters.

    Args:
        interface: The name of the CAN interface to configure.
        bitrate: CAN bitrate in bps (e.g., 500000 for 500 kbps).
            Valid range: 10000-1000000 for classic CAN.
        fd_bitrate: CAN-FD data phase bitrate in bps.
            Valid range: up to 8000000 for CAN-FD.
        receive_own_messages: Echo sent messages back (default: False).

    Returns:
        True if configuration was applied successfully.

    Raises:
        ValueError: If the interface is not found or parameters are invalid.
    """
    if bitrate is not None:
        if not 10000 <= bitrate <= 1000000:
            raise ValueError(
                f"Invalid bitrate {bitrate}. Valid range: 10000-1000000 bps"
            )

    if fd_bitrate is not None:
        if not 10000 <= fd_bitrate <= 8000000:
            raise ValueError(
                f"Invalid FD bitrate {fd_bitrate}. Valid range: 10000-8000000 bps"
            )

    try:
        bus = can.interface.Bus(
            bustype="socketcan",
            channel=interface,
            bitrate=bitrate,
            fd_bitrate=fd_bitrate,
            receive_own_messages=receive_own_messages,
        )
        bus.shutdown()
        return True
    except can.CanError as e:
        raise ValueError(
            f"Failed to configure {interface}: {e}. "
            f"Ensure interface exists and is not in use."
        )


@mcp.tool()
def get_bus_statistics(interface: str) -> dict[str, int]:
    """Get bus statistics for a CAN interface.

    Args:
        interface: The name of the CAN interface.

    Returns:
        Dictionary containing bus statistics:
        - tx_frames: Number of transmitted frames
        - rx_frames: Number of received frames
        - tx_errors: Number of transmit errors
        - rx_errors: Number of receive errors
        - bus_errors: Number of bus errors
        - bus_state: Current bus state (active, passive, bus-off)

    Raises:
        ValueError: If the interface is not found.
    """
    try:
        bus = can.interface.Bus(bustype="socketcan", channel=interface)
        try:
            stats: dict[str, int | str] = {
                "tx_frames": 0,
                "rx_frames": 0,
                "tx_errors": 0,
                "rx_errors": 0,
                "bus_errors": 0,
                "bus_state": _get_interface_state(bus),
            }

            if hasattr(bus, "stats"):
                bus_stats = bus.stats
                stats["tx_frames"] = getattr(bus_stats, "tx_frames", 0)
                stats["rx_frames"] = getattr(bus_stats, "rx_frames", 0)
                stats["tx_errors"] = getattr(bus_stats, "tx_errors", 0)
                stats["rx_errors"] = getattr(bus_stats, "rx_errors", 0)
                stats["bus_errors"] = getattr(bus_stats, "bus_errors", 0)

            return stats  # type: ignore[return-value]
        finally:
            bus.shutdown()
    except can.CanError as e:
        raise ValueError(f"Failed to get statistics for {interface}: {e}")
