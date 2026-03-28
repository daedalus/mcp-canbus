from unittest.mock import MagicMock

import pytest

from canbus_mcp._server import (
    _frame_to_dict,
    configure_interface,
    get_bus_statistics,
    get_interface_info,
    list_interfaces,
    read_frame,
    write_frame,
)


class TestListInterfaces:
    """Tests for list_interfaces tool."""

    def test_list_interfaces_returns_list(self, mock_can_interface):
        """Should return a list of interface names."""
        mock_can_interface.detect_available_interfaces.return_value = ["can0", "vcan0"]
        result = list_interfaces()
        assert result == ["can0", "vcan0"]

    def test_list_interfaces_empty_raises(self, mock_can_interface):
        """Should raise RuntimeError when no interfaces found."""
        mock_can_interface.detect_available_interfaces.return_value = []
        with pytest.raises(RuntimeError, match="No CAN interfaces found"):
            list_interfaces()


class TestGetInterfaceInfo:
    """Tests for get_interface_info tool."""

    def test_get_interface_info_success(self, mock_can_interface, mock_bus):
        """Should return interface info dictionary."""
        mock_can_interface.Bus.return_value = mock_bus
        result = get_interface_info("vcan0")
        assert result["name"] == "vcan0"
        assert result["channel"] == "vcan0"
        assert result["bitrate"] == 500000
        mock_bus.shutdown.assert_called_once()

    def test_get_interface_info_not_found(self, mock_can_interface, mock_can):
        """Should raise ValueError for non-existent interface."""
        mock_can_interface.detect_available_interfaces.return_value = ["can0"]
        mock_can_interface.Bus.side_effect = mock_can.CanError("Interface not found")
        with pytest.raises(ValueError, match="not accessible"):
            get_interface_info("nonexistent")


class TestReadFrame:
    """Tests for read_frame tool."""

    def test_read_frame_success(self, mock_can_interface, mock_bus, sample_frame):
        """Should return frame data when received."""
        mock_can_interface.Bus.return_value = mock_bus
        mock_bus.recheck.return_value = sample_frame
        result = read_frame("vcan0")
        assert result["arbitration_id"] == 0x123
        assert result["data"] == [0x11, 0x22, 0x33, 0x44]
        mock_bus.shutdown.assert_called_once()

    def test_read_frame_timeout(self, mock_can_interface, mock_bus):
        """Should raise TimeoutError when no frame received."""
        mock_can_interface.Bus.return_value = mock_bus
        mock_bus.recheck.return_value = None
        with pytest.raises(TimeoutError, match="No CAN frame received"):
            read_frame("vcan0", timeout=0.1)

    def test_read_frame_invalid_timeout(self, mock_can_interface):
        """Should raise ValueError for invalid timeout."""
        with pytest.raises(ValueError, match="positive number"):
            read_frame("vcan0", timeout=0)


class TestWriteFrame:
    """Tests for write_frame tool."""

    def test_write_frame_standard_id_success(self, mock_can_interface, mock_bus):
        """Should write frame with standard ID successfully."""
        mock_can_interface.Bus.return_value = mock_bus
        result = write_frame("vcan0", arbitration_id=0x123, data=[0x11, 0x22])
        assert result is True
        mock_bus.send.assert_called_once()

    def test_write_frame_extended_id_success(self, mock_can_interface, mock_bus):
        """Should write frame with extended ID successfully."""
        mock_can_interface.Bus.return_value = mock_bus
        result = write_frame(
            "vcan0",
            arbitration_id=0x1FFFFFFF,
            data=[0x11],
            is_extended_id=True,
        )
        assert result is True

    def test_write_frame_invalid_standard_id(self):
        """Should raise ValueError for out-of-range standard ID."""
        with pytest.raises(ValueError, match="out of range"):
            write_frame("vcan0", arbitration_id=0xFFF, data=[0x11])

    def test_write_frame_invalid_extended_id(self):
        """Should raise ValueError for out-of-range extended ID."""
        with pytest.raises(ValueError, match="out of range"):
            write_frame(
                "vcan0",
                arbitration_id=0x2FFFFFFF,
                data=[0x11],
                is_extended_id=True,
            )

    def test_write_frame_data_too_large_classic(self):
        """Should raise ValueError for data exceeding classic CAN limit."""
        with pytest.raises(ValueError, match="too large"):
            write_frame("vcan0", arbitration_id=0x123, data=list(range(9)))

    def test_write_frame_data_too_large_fd(self):
        """Should raise ValueError for data exceeding CAN-FD limit."""
        with pytest.raises(ValueError, match="too large"):
            write_frame(
                "vcan0",
                arbitration_id=0x123,
                data=list(range(65)),
                is_fd=True,
            )

    def test_write_frame_invalid_data_bytes(self):
        """Should raise ValueError for non-byte data values."""
        with pytest.raises(ValueError, match="0-255"):
            write_frame("vcan0", arbitration_id=0x123, data=[256])

    def test_write_frame_bitrate_switch_without_fd(self):
        """Should raise ValueError when bitrate_switch without is_fd."""
        with pytest.raises(ValueError, match="requires is_fd"):
            write_frame(
                "vcan0",
                arbitration_id=0x123,
                data=[0x11],
                bitrate_switch=True,
            )


class TestConfigureInterface:
    """Tests for configure_interface tool."""

    def test_configure_interface_success(self, mock_can_interface, mock_bus):
        """Should configure interface successfully."""
        mock_can_interface.Bus.return_value = mock_bus
        result = configure_interface("vcan0", bitrate=500000)
        assert result is True
        mock_bus.shutdown.assert_called_once()

    def test_configure_interface_invalid_bitrate(self, mock_can_interface):
        """Should raise ValueError for invalid bitrate."""
        with pytest.raises(ValueError, match="Invalid bitrate"):
            configure_interface("vcan0", bitrate=50000000)

    def test_configure_interface_invalid_fd_bitrate(self, mock_can_interface):
        """Should raise ValueError for invalid FD bitrate."""
        with pytest.raises(ValueError, match="Invalid FD bitrate"):
            configure_interface("vcan0", fd_bitrate=10000000)


class TestGetBusStatistics:
    """Tests for get_bus_statistics tool."""

    def test_get_bus_statistics_success(self, mock_can_interface, mock_bus):
        """Should return bus statistics."""
        mock_can_interface.Bus.return_value = mock_bus
        mock_stats = MagicMock()
        mock_stats.tx_frames = 100
        mock_stats.rx_frames = 200
        mock_stats.tx_errors = 1
        mock_stats.rx_errors = 2
        mock_stats.bus_errors = 0
        mock_bus.stats = mock_stats
        result = get_bus_statistics("vcan0")
        assert result["tx_frames"] == 100
        assert result["rx_frames"] == 200
        assert result["tx_errors"] == 1
        assert result["rx_errors"] == 2


class TestFrameToDict:
    """Tests for _frame_to_dict helper."""

    def test_frame_to_dict(self, sample_frame):
        """Should convert frame to dictionary correctly."""
        result = _frame_to_dict(sample_frame)
        assert result["arbitration_id"] == 0x123
        assert result["data"] == [0x11, 0x22, 0x33, 0x44]
        assert result["is_extended_id"] is False
        assert result["is_fd"] is False
        assert result["timestamp"] == 1234567890.123
