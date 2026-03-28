from unittest.mock import MagicMock, patch

import pytest


class CanError(Exception):
    pass


@pytest.fixture
def mock_can():
    """Mock the can module."""
    with patch("canbus_mcp._server.can") as mock:
        mock.CanError = CanError
        yield mock


@pytest.fixture
def mock_can_interface(mock_can):
    """Mock the can.interface module."""
    return mock_can.interface


@pytest.fixture
def mock_bus():
    """Create a mock CAN bus."""
    bus = MagicMock()
    bus.channel_info = "vcan0"
    bus.bitrate = 500000
    bus.fd_bitrate = None
    bus.is_fd = False
    bus.listen_only = False
    bus.state = MagicMock()
    bus.state.name = "ACTIVE"
    return bus


@pytest.fixture
def sample_frame():
    """Create a sample CAN frame."""
    frame = MagicMock()
    frame.arbitration_id = 0x123
    frame.data = bytes([0x11, 0x22, 0x33, 0x44])
    frame.is_extended_id = False
    frame.is_fd = False
    frame.is_remote_frame = False
    frame.bitrate_switch = False
    frame.error_state_indicator = False
    frame.timestamp = 1234567890.123
    return frame
