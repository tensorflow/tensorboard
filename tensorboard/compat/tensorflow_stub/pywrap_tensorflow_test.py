# Copyright 2026 The TensorFlow Authors. All Rights Reserved.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
# ==============================================================================
"""Tests for the CRC-32C functions of the TensorFlow stub."""

import os
from unittest import mock

from tensorboard import test as tb_test
from tensorboard.compat.tensorflow_stub import pywrap_tensorflow

# CRC-32C test vectors from RFC 3720, section B.4, and the standard check value.
_VECTORS = [
    (b"", 0x00000000),
    (b"123456789", 0xE3069283),
    (bytes(32), 0x8A9136AA),
    (b"\xff" * 32, 0x62A8AB43),
    (bytes(range(32)), 0x46DD794E),
    (bytes(range(31, -1, -1)), 0x113FDB5C),
]


def _pure_python():
    """Patch the stub to use its pure-Python CRC-32C implementation."""
    return mock.patch.object(pywrap_tensorflow, "_google_crc32c", None)


class Crc32cTest(tb_test.TestCase):
    def test_pure_python_matches_test_vectors(self):
        with _pure_python():
            for data, expected in _VECTORS:
                self.assertEqual(pywrap_tensorflow.crc32c(data), expected)

    def test_matches_test_vectors(self):
        # With the C implementation when `google-crc32c` is installed.
        for data, expected in _VECTORS:
            self.assertEqual(pywrap_tensorflow.crc32c(data), expected)

    def test_c_implementation_matches_pure_python(self):
        if pywrap_tensorflow._google_crc32c is None:
            self.skipTest("google-crc32c (with its C extension) not installed")
        for size in (0, 1, 7, 8, 9, 63, 64, 65, 1000, 4096 + 3):
            data = os.urandom(size)
            with _pure_python():
                expected = pywrap_tensorflow.crc32c(data)
            for view in (data, bytearray(data), memoryview(data)):
                self.assertEqual(pywrap_tensorflow.crc32c(view), expected)
            self.assertEqual(
                pywrap_tensorflow.masked_crc32c(data),
                pywrap_tensorflow.u32(
                    ((expected >> 15) | pywrap_tensorflow.u32(expected << 17))
                    + 0xA282EAD8
                ),
            )

    def test_iterable_of_ints(self):
        # Inputs other than bytes-like objects use the pure-Python code.
        self.assertEqual(
            pywrap_tensorflow.crc32c(list(b"123456789")), 0xE3069283
        )


if __name__ == "__main__":
    tb_test.main()
