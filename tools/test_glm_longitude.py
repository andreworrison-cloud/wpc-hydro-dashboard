"""Valid dateline lightning must not invalidate a GOES-West CONUS slot."""
from pathlib import Path
import sys
import unittest

import numpy as np
import xarray as xr

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fetch_glm_mosaic import map_events_to_flashes


def lightning_dataset(latitudes, longitudes, *, flash_quality=None, group_quality=None):
    """One event and group per flash, with explicit LCFA parent relationships."""
    count = len(latitudes)
    identifiers = np.arange(1, count + 1, dtype=np.int64)
    return xr.Dataset({
        "event_lat": ("events", np.asarray(latitudes, dtype=np.float64)),
        "event_lon": ("events", np.asarray(longitudes, dtype=np.float64)),
        "event_parent_group_id": ("events", identifiers),
        "group_id": ("groups", identifiers),
        "group_parent_flash_id": ("groups", identifiers),
        "flash_id": ("flashes", identifiers),
        "group_quality_flag": (
            "groups", np.zeros(count, dtype=np.int16) if group_quality is None else group_quality
        ),
        "flash_quality_flag": (
            "flashes", np.zeros(count, dtype=np.int16) if flash_quality is None else flash_quality
        ),
    })


class GLMLongitudeTests(unittest.TestCase):
    def test_real_packed_goes18_dateline_event_is_valid_and_outside_conus(self):
        # Observed in NOAA LCFA G18 2026-12-09 17:42:00--17:42:20Z:
        # s20263431742000_e20263431742200_c20263431742215.nc.
        dataset = lightning_dataset([0.0], [0.0])
        dataset["event_lat"] = xr.DataArray(
            np.array([-15419], dtype=np.int16), dims="events",
            attrs={"_Unsigned": "true", "scale_factor": np.float32(0.00203128),
                   "add_offset": np.float32(-66.56)},
        )
        dataset["event_lon"] = xr.DataArray(
            np.array([8261], dtype=np.int16), dims="events",
            attrs={"_Unsigned": "true", "scale_factor": np.float32(0.00203128),
                   "add_offset": np.float32(-203.56)},
        )
        lat, lon, flash_ids, good_flashes = map_events_to_flashes(dataset)
        np.testing.assert_allclose(lat, [35.24166], atol=0.00002)
        np.testing.assert_allclose(lon, [173.2204062], atol=0.00002)
        np.testing.assert_array_equal(flash_ids, [1])
        self.assertEqual(good_flashes, 1)
        self.assertFalse(np.any((lon >= -130) & (lon < -60)))

    def test_mixed_dateline_and_conus_events_retain_all_good_flashes(self):
        dataset = lightning_dataset([35, 34, 36], [-186.78, -100.125, 260.0])
        lat, lon, flash_ids, good_flashes = map_events_to_flashes(dataset)
        np.testing.assert_allclose(lon, [173.22, -100.125, -100.0])
        np.testing.assert_array_equal(flash_ids, [1, 2, 3])
        self.assertEqual(good_flashes, 3)
        self.assertEqual(np.count_nonzero((lon >= -130) & (lon < -60)), 2)

    def test_in_range_coordinates_are_unchanged(self):
        latitudes = [35.123456789, -20.5, 45, 0]
        longitudes = [-100.123456789, -176.21, 180.0, -180.0]
        lat, lon, _, _ = map_events_to_flashes(lightning_dataset(latitudes, longitudes))
        np.testing.assert_array_equal(lat, latitudes)
        np.testing.assert_array_equal(lon, longitudes)

    def test_quality_flags_still_exclude_bad_flashes_and_groups(self):
        dataset = lightning_dataset(
            [35, 35, 35], [-186.78, -186.78, -186.78],
            flash_quality=[0, 1, 0], group_quality=[0, 0, 1],
        )
        _, lon, flash_ids, good_flashes = map_events_to_flashes(dataset)
        np.testing.assert_allclose(lon, [173.22])
        np.testing.assert_array_equal(flash_ids, [1])
        self.assertEqual(good_flashes, 2)

    def test_corrupt_and_nonfinite_coordinates_still_fail(self):
        for latitude, longitude in [(35, 721), (35, -721), (95, -186.78),
                                    (35, np.inf), (35, np.nan), (np.nan, -100)]:
            with self.subTest(latitude=latitude, longitude=longitude):
                with self.assertRaisesRegex(ValueError, "outside geographic ranges"):
                    map_events_to_flashes(lightning_dataset([latitude], [longitude]))

    def test_empty_lightning_file_remains_usable(self):
        lat, lon, flash_ids, good_flashes = map_events_to_flashes(lightning_dataset([], []))
        self.assertEqual((lat.size, lon.size, flash_ids.size, good_flashes), (0, 0, 0, 0))


if __name__ == "__main__":
    unittest.main(verbosity=2)
